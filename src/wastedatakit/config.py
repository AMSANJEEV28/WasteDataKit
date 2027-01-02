"""Validated, serialisable run policies. Unknown options are errors."""

from datetime import date
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from .exceptions import ConfigurationError
from .utils import merge, read_yaml

WEIGHTS = dict(
    completeness=0.25,
    validity=0.2,
    consistency=0.2,
    uniqueness=0.15,
    standardisation=0.1,
    geospatial_validity=0.1,
)
MARKERS = {
    "missing": ["", "N/A", "NULL", "Not Available", "Not provided", "Missing", "--", "NA", "NaN"],
    "unknown": ["Unknown"],
    "not_applicable": ["Not applicable"],
    "not_collected": ["Not collected"],
    "below_limit": ["Below measurement limit"],
}
METHODS = [
    "threshold",
    "iqr",
    "zscore",
    "modified_zscore",
    "mad",
    "isolation_forest",
    "lof",
    "dbscan",
]
STRATEGIES = [
    "flag",
    "constant",
    "mean",
    "median",
    "mode",
    "group_mean",
    "group_median",
    "ffill",
    "bfill",
    "linear",
    "time",
    "knn",
    "iterative",
    "regression",
]


class Section(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class General(Section):
    random_seed: int = Field(42, ge=0, lt=2**32)
    observation_grain: str = "unspecified"
    preserve_original: Literal[True] = True
    name: str = "Waste management analysis"
    title_case: bool = False
    normalize_text: bool = True
    numerical: bool = True
    decimal: Literal[".", ","] = "."
    thousands: Literal[",", ".", " ", ""] = ","
    markers: dict[str, list[str]] = MARKERS


class Input(Section):
    encoding: str = "auto"
    fallback: str | None = None
    delimiter: Literal["auto", ",", ";", "|", "\t"] = "auto"
    header_row: int = Field(0, ge=0)
    sheet: str | int = 0
    recover: bool = False
    max_mb: int = Field(100, gt=0)
    archive_mb: int = Field(200, gt=0)
    chunksize: int | None = Field(None, gt=0)


class Columns(Section):
    auto_detect: bool = True
    fuzzy_matching: bool = True
    fuzzy_review_threshold: float = Field(80, ge=0, le=100)
    fuzzy_high_threshold: float = Field(95, ge=0, le=100)
    aliases: dict[str, list[str]] = {}
    mapping: dict[str, str] = {}
    exclude: list[str] = []
    coalesce: dict[str, list[str]] = {}
    header_units: dict[str, str] = {}


class Categories(Section):
    enabled: bool = True
    taxonomy: str = "default"
    custom: dict = {}
    aliases: dict[str, str] = {}
    rejected: list[str] = []
    column: str = "waste_category"
    phrase_matching: bool = True
    fuzzy_threshold: float = Field(78, ge=0, le=100)


class InstrumentDeclaration(Section):
    """A dated, sourced convention for the unit in a register, not a display default."""

    instrument_id: str = Field(min_length=1, max_length=256)
    valid_from: date
    valid_to: date
    units: list[str] = Field(min_length=1)
    source: str = Field(min_length=1, max_length=256)

    @field_validator("valid_from", "valid_to", mode="before")
    @classmethod
    def calendar_dates(cls, value):
        if type(value) is date:
            return value
        if isinstance(value, str) and len(value) == 10 and value[4] == "-" and value[7] == "-":
            return date.fromisoformat(value)
        raise ValueError("Use calendar dates in YYYY-MM-DD form for declaration limits.")

    @model_validator(mode="after")
    def valid_window(self):
        if (
            not self.source.strip()
            or not self.instrument_id.strip()
            or self.instrument_id != self.instrument_id.strip()
        ):
            raise ValueError("Supply an exact instrument ID and a nonblank source reference.")
        if self.valid_from > self.valid_to:
            raise ValueError("Check the declaration dates. Both endpoints are inclusive.")
        return self


class InstrumentRegister(Section):
    id_column: str = "instrument_id"
    date_column: str = "collection_date"
    declarations: list[InstrumentDeclaration] = Field(min_length=1)

    @model_validator(mode="after")
    def disjoint(self):
        previous: dict[str, date] = {}
        for item in sorted(self.declarations, key=lambda x: x.valid_from):
            end = previous.get(item.instrument_id)
            if end is not None and item.valid_from <= end:
                raise ValueError("Resolve overlapping declarations for the same instrument.")
            previous[item.instrument_id] = item.valid_to
        return self


class Units(Section):
    enabled: bool = True
    quantity: str = "waste_quantity"
    unit: str = "quantity_unit"
    target_mass_unit: Literal["kg"] = "kg"
    target_volume_unit: Literal["liter"] = "liter"
    default_unit: str | None = None
    allowed_source_units: list[str] = []
    instrument_register: InstrumentRegister | None = None
    scale_group_by: list[str] = []
    scale_minimum_peers: int = Field(8, ge=2)
    scale_event_keys: list[str] = []
    scale_sparse_minimum_peers: int | None = Field(None, ge=4)
    scale_factor: float = Field(1000.0, gt=1)
    scale_tolerance: float = Field(2.0, ge=1)
    conflict_action: Literal["flag", "header", "field", "inline"] = "flag"
    allow_density_conversion: bool = False
    density: float | None = Field(None, gt=0)
    density_source: str | None = None
    uncertainty: float | None = Field(None, ge=0)
    factors_kg: dict[str, float] = {}
    ton: Literal["metric", "short", "long"] | None = None
    gallon: Literal["US", "imperial"] | None = None

    @model_validator(mode="after")
    def trusted_units(self):
        if any(x <= 0 for x in self.factors_kg.values()):
            raise ValueError("Factors must be positive.")
        reg = self.instrument_register
        if reg is None:
            return self
        from .preprocessing.units import lookup

        fields = {reg.id_column, reg.date_column, self.unit, self.quantity}
        if len(fields) != 4 or any(not f.strip() or f == "wdk_row_id" for f in fields):
            raise ValueError("Declare distinct source columns for ID, date, quantity and unit.")
        if (
            not self.enabled
            or self.default_unit is not None
            or self.factors_kg
            or self.conflict_action != "flag"
        ):
            raise ValueError(
                "Instrument checks need unit conversion, explicit labels, flag-only conflicts and no custom factors."
            )
        allowed = {lookup(v, self) for v in self.allowed_source_units}
        for item in reg.declarations:
            labels = [lookup(u, self) for u in item.units]
            if any(not u or u[0] != "kg" or (allowed and u not in allowed) for u in labels):
                raise ValueError(
                    "Each declaration needs recognised mass units permitted by the project."
                )
            if len(set(labels)) != len(labels):
                raise ValueError("List distinct recorded units for an instrument.")
        return self


class Dates(Section):
    enabled: bool = True
    dayfirst: bool | None = None
    reference_date: date | None = None
    excel_serial: bool = False
    timezone: str | None = None
    period_column: str | None = None
    period_kind: Literal["month", "quarter", "year"] = "month"
    year_start_month: int = Field(1, ge=1, le=12)
    check_period_gaps: bool = False
    interval_days: int | None = Field(None, gt=0)
    group_by: list[str] = []


class Missing(Section):
    strategy: str = "flag"
    fields: dict[str, str] = {}
    group_by: list[str] = []
    predictors: list[str] = []
    column: str | None = None
    minimum_group_size: int = Field(5, ge=1)
    max_gap: int = Field(3, ge=1)
    constant: float | None = None
    time_column: str = "collection_date"
    forecasting: bool = False
    targets: list[str] = []


class Duplicates(Section):
    enabled: bool = True
    mode: Literal["semantic", "exact", "key", "near", "all"] = "semantic"
    action: Literal["flag", "first", "last", "most_complete", "merge"] = "flag"
    keys: list[str] = []
    fields: list[str] = []
    block_by: list[str] = []
    tolerance: float = Field(0.01, ge=0)
    similarity: float = Field(90, ge=0, le=100)
    max_block: int = Field(150, ge=2)
    seconds: float = Field(3600, ge=0)
    metres: float = Field(50, ge=0)


class Anomaly(Section):
    enabled: bool = False
    methods: list[str] = ["iqr", "modified_zscore"]
    column: str = "waste_quantity"
    features: list[str] = []
    group_by: list[str] = []
    minimum_group_size: int = Field(8, ge=2)
    iqr_multiplier: float = Field(1.5, gt=0)
    z_threshold: float = Field(3.5, gt=0)
    minimum: float | None = None
    maximum: float | None = None
    vote: float = Field(0.5, gt=0, le=1)
    estimators: int = Field(100, gt=0)
    max_samples: Literal["auto"] | int | float = "auto"
    contamination: Literal["auto"] | float = "auto"
    neighbours: int = Field(20, ge=1)
    metric: str = "euclidean"
    scale: bool = True
    eps: float = Field(0.5, gt=0)
    min_samples: int = Field(5, ge=2)


class Validation(Section):
    enabled: bool = True
    disabled: list[str] = []
    required: list[str] = []
    material_balance_tolerance_kg: float = Field(0.1, ge=0)
    composition_tolerance_percent: float = Field(1, ge=0)
    cost_tolerance: float = Field(0.01, ge=0)
    max_speed: float | None = Field(None, gt=0)
    max_people_per_household: float | None = Field(None, gt=0)
    max_daily_generation: float | None = Field(None, gt=0)
    composition: list[str] = []
    masses: list[str] = []
    costs: list[str] = []
    matched_balance: bool = False
    matched_revenue: bool = False
    exclusive_households: bool = False
    admin_parents: dict[str, str] = {}
    stream_materials: dict[str, list[str]] = {}
    zero_review: bool = False
    require_basis: bool = False
    reporting_key: list[str] = []


class Geo(Section):
    enabled: bool = True
    source_crs: str | None = None
    boundary: str | None = None
    zones: str | None = None
    tolerance_m: float = Field(0, ge=0)
    include_boundary: bool = True
    precision: int | None = Field(None, ge=0)


class Features(Section):
    enabled: bool = False
    names: list[str] = []
    group_by: list[str] = []
    days: float | None = Field(None, gt=0)
    denominators: dict[str, str] = {}
    rename: dict[str, str] = {}
    seasons: dict[int, str] = {}
    accessibility: dict[str, str] = {}
    window: int = Field(3, gt=0)
    time_column: str = "collection_date"
    series: str = "waste_collected_kg"


class Quality(Section):
    enabled: bool = True
    weights: dict[str, float] = WEIGHTS
    bands: dict[int, str] = {
        90: "High measured quality",
        75: "Generally good",
        60: "Review recommended",
        40: "Substantial issues",
        0: "Extensive review required",
    }


class Report(Section):
    html: bool = True
    pdf: bool = True
    include_charts: bool = True
    include_sensitive_values: bool = False


class Export(Section):
    csv: bool = True
    excel: bool = True
    json_data: bool = True
    include_audit_log: bool = True


class Config(Section):
    general: General = General()
    input: Input = Input()
    columns: Columns = Columns()
    categories: Categories = Categories()
    units: Units = Units()
    dates: Dates = Dates()
    missing: Missing = Missing()
    duplicates: Duplicates = Duplicates()
    anomaly: Anomaly = Anomaly()
    validation: Validation = Validation()
    geo: Geo = Geo()
    features: Features = Features()
    quality: Quality = Quality()
    report: Report = Report()
    export: Export = Export()
    decision_source_sha256: str | None = Field(None, pattern=r"^[0-9a-f]{64}$")
    decisions: list[dict] = []

    @model_validator(mode="after")
    def check(self):
        w = self.quality.weights
        if set(w) != set(WEIGHTS) or min(w.values()) < 0 or not sum(w.values()) > 0:
            raise ValueError("Supply all six nonnegative weights with positive total.")
        if 0 not in self.quality.bands:
            raise ValueError("Include a lower band of zero.")
        if self.general.decimal == self.general.thousands:
            raise ValueError("Separators must differ.")
        if self.columns.fuzzy_high_threshold < self.columns.fuzzy_review_threshold:
            raise ValueError("Invalid fuzzy thresholds.")
        a = self.anomaly
        if not a.methods or set(a.methods) - set(METHODS) or len(set(a.methods)) != len(a.methods):
            raise ValueError("Select distinct supported anomaly methods.")
        if a.contamination != "auto" and not 0 < a.contamination <= 0.5:
            raise ValueError("Contamination must be in (0,0.5].")
        if a.minimum is not None and a.maximum is not None and a.minimum > a.maximum:
            raise ValueError("Check anomaly bounds.")
        if self.units.allow_density_conversion and not self.units.density_source:
            raise ValueError("Declare density_source.")
        if set([self.missing.strategy, *self.missing.fields.values()]) - set(STRATEGIES):
            raise ValueError("Unknown imputation method.")
        if self.units.quantity == self.units.unit:
            raise ValueError("Use distinct quantity and unit fields.")
        if self.duplicates.mode == "key" and not self.duplicates.keys:
            raise ValueError("Declare a unique key.")
        if self.duplicates.mode in ("all", "near") and not self.duplicates.block_by:
            raise ValueError("Declare blocking fields.")
        if a.max_samples != "auto" and (
            a.max_samples <= 0 or (isinstance(a.max_samples, float) and a.max_samples > 1)
        ):
            raise ValueError("Use a positive sample count or fraction.")
        for d in self.decisions:
            if not isinstance(d.get("row_id"), str) or d.get("action") not in {
                "correct",
                "exclude",
                "investigate",
                "error",
                "exception",
                "legitimate",
                "reject",
            }:
                raise ValueError("Review decisions require a row key and recognised action.")
            if d["action"] == "correct" and ("value" not in d or "column" not in d):
                raise ValueError("A correction needs a field and value.")
        if self.dates.check_period_gaps and (
            not self.dates.period_column or self.dates.interval_days
        ):
            raise ValueError("For calendar gaps declare a period column and omit interval_days.")
        u = self.units
        if u.instrument_register:
            reg = u.instrument_register
            if not self.dates.enabled:
                raise ValueError("Enable date processing for dated instrument declarations.")
            protected = {
                u.quantity,
                u.unit,
                reg.id_column,
                reg.date_column,
                "quantity_kg",
                "quantity_l",
                "unit_status",
                "unit_original",
                "quantity_original",
                "instrument_status",
                "instrument_declaration",
            }
            edits = {k for k, v in self.missing.fields.items() if v != "flag"}
            if self.missing.strategy != "flag" and self.missing.column:
                edits.add(self.missing.column)
            if edits & protected or self.duplicates.action == "merge":
                raise ValueError(
                    "Keep instrument evidence unchanged. Avoid merging or imputing measurements and keys."
                )
            if self.anomaly.enabled and u.quantity in (
                self.anomaly.features or [self.anomaly.column]
            ):
                raise ValueError("Use quantity_kg for anomaly checks on instrument records.")
        if u.scale_group_by or u.scale_event_keys or u.scale_sparse_minimum_peers is not None:
            from .preprocessing.scale import check_scale_settings

            if self.missing.forecasting:
                raise ValueError("Unit scale review uses retrospective data only.")
            try:
                check_scale_settings(
                    u.scale_group_by,
                    u.scale_minimum_peers,
                    u.scale_factor,
                    u.scale_tolerance,
                    u.scale_event_keys,
                    u.scale_sparse_minimum_peers,
                )
            except ConfigurationError as exc:
                raise ValueError(str(exc)) from exc
        if self.units.allowed_source_units:
            from .preprocessing.units import lookup

            if any(not lookup(u, self.units) for u in self.units.allowed_source_units):
                raise ValueError("Specify recognised, unambiguous allowed_source_units.")
        if self.dates.timezone:
            try:
                ZoneInfo(self.dates.timezone)
            except KeyError:
                raise ValueError("Use an IANA timezone.")
        for p in [
            self.geo.boundary,
            self.geo.zones,
            self.categories.taxonomy if self.categories.taxonomy != "default" else None,
        ]:
            if p and not Path(p).is_file():
                raise ValueError(f"Supply an existing local path for {p}")
        return self

    def yaml(self) -> str:
        return yaml.safe_dump(self.model_dump(mode="json"), sort_keys=False, allow_unicode=True)

    @classmethod
    def resolve(cls, base=None, **changes):
        if isinstance(base, (str, Path)):
            base = read_yaml(base)
        if isinstance(base, BaseModel):
            base = base.model_dump(mode="json")
        try:
            return cls.model_validate(
                merge(merge(cls().model_dump(mode="json"), base or {}), changes)
            )
        except ValidationError as e:
            raise ConfigurationError(str(e)) from e
