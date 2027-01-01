"""Deterministic execution order shared by the Python, CLI and web interfaces."""

from pathlib import Path
from time import perf_counter
from uuid import uuid4

import pandas as pd

from ._version import __version__
from .config import Config
from .exceptions import ConfigurationError
from .io import load, profile
from .preprocessing.categories import taxonomy
from .preprocessing.duplicates import detect_duplicates, retain
from .preprocessing.prepare import prepare
from .provenance import Audit
from .quality import assess
from .result import Result
from .utils import ID, digest, environment, now
from .validation import Rule, ValidationResult, evaluate
from .validation.engine import ISSUE_FIELDS


class Pipeline:
    """Configure enabled stages fluently, then run against a preserved source."""

    def __init__(
        self,
        config=None,
        random_state: int | None = None,
        preserve_original: bool = True,
        **options,
    ):
        if not preserve_original:
            raise ConfigurationError("The research pipeline always preserves its source.")
        if random_state is not None:
            options.setdefault("general", {})["random_seed"] = random_state
        self.config = Config.resolve(config, **options)
        self.rules: list[Rule] = []

    @classmethod
    def from_yaml(cls, path: str | Path, **kwargs) -> "Pipeline":
        """Read a local YAML policy and merge explicit section overrides."""
        return cls(config=path, **kwargs)

    def _set(self, section, **opts):
        self.config = Config.resolve(self.config, **{section: opts})
        return self

    def standardize_columns(self, **opts) -> "Pipeline":
        """Enable exact column matching with optional mapping overrides."""
        return self._set("columns", auto_detect=True, **opts)

    def normalize_text(self, **opts) -> "Pipeline":
        """Enable script-preserving normalisation for recognised text fields."""
        return self._set("general", normalize_text=True, **opts)

    def standardize_categories(self, **opts) -> "Pipeline":
        """Enable dictionary matches and fuzzy suggestions."""
        return self._set("categories", enabled=True, **opts)

    def convert_units(self, target="kg", **opts) -> "Pipeline":
        """Enable guarded mass and volume normalisation."""
        return self._set("units", enabled=True, target_mass_unit=target, **opts)

    def validate_dates(self, **opts) -> "Pipeline":
        """Enable calendar parsing and contextual temporal checks."""
        return self._set("dates", enabled=True, **opts)

    def detect_duplicates(self, **opts) -> "Pipeline":
        """Configure candidate linkage, retaining records by default."""
        return self._set("duplicates", enabled=True, **opts)

    def handle_missing(self, **opts) -> "Pipeline":
        """Configure optional per-field estimation and grouping."""
        return self._set("missing", **opts)

    def detect_outliers(self, method=None, **opts) -> "Pipeline":
        """Enable statistical or machine learning review flags."""
        if method:
            opts["methods"] = [method]
        return self._set("anomaly", enabled=True, **opts)

    def validate_domain_rules(self, **opts) -> "Pipeline":
        """Enable conditional checks with project-specific parameters."""
        return self._set("validation", enabled=True, **opts)

    def calculate_quality(self, **opts) -> "Pipeline":
        """Enable measured quality dimensions and the exploratory score."""
        return self._set("quality", enabled=True, **opts)

    def register(self, rule: Rule) -> "Pipeline":
        """Register a trusted Python rule for this pipeline."""
        if not isinstance(rule, Rule):
            raise ConfigurationError("Register an explicit Python Rule instance.")
        self.rules.append(rule)
        return self

    def run(self, data: pd.DataFrame | str | Path, **overrides) -> Result:
        """Evaluate from a source snapshot, applying validated section overrides."""
        start = perf_counter()
        c = Config.resolve(self.config, **overrides)
        raw = load(data, **c.input.model_dump())
        source_grain = raw.attrs["wdk"].get("observation_grain")
        if source_grain:
            if c.general.observation_grain not in ("unspecified", source_grain):
                raise ConfigurationError(
                    "The declared batch grain conflicts with the pipeline configuration."
                )
            c.general.observation_grain = source_grain
        source_digest = digest(raw.to_csv(index=True, lineterminator="\n").encode("utf8"))
        if c.decisions and c.decision_source_sha256 not in (None, source_digest):
            raise ConfigurationError(
                "These review decisions belong to a different input. Restore the exact table or clear decisions."
            )
        c.decision_source_sha256 = source_digest if c.decisions else None
        meta = dict(
            run_id=str(uuid4()),
            version=__version__,
            started=now(),
            original_rows=len(raw),
            source=raw.attrs["wdk"],
            seed=c.general.random_seed,
            observation_grain=c.general.observation_grain,
            environment=environment(),
            rule_version="0.1.1",
            taxonomy_version=str(taxonomy(c.categories)["version"]),
            configuration_sha256=digest(c.yaml().encode()),
            exported_outputs=[],
            skips=[],
        )
        meta["input_sha256"] = source_digest
        meta["profile"] = profile(raw, c.general.markers)
        audit = Audit(meta["run_id"], meta["configuration_sha256"])
        df, base, fields, mapping, diag = prepare(raw, c, audit)
        result = Result(raw, df, c, meta, column_mapping=mapping)
        if "category_match_method" in df:
            result.category_mapping = df[
                [
                    k
                    for k in df
                    if k.startswith(
                        ("waste_category_", "category_", "waste_subcategory_", "waste_stream_")
                    )
                ]
            ].drop_duplicates()
        elif c.categories.enabled:
            meta["skips"].append("No material column")
        if c.units.enabled and c.units.quantity not in df:
            meta["skips"].append("No generic quantity")
        if c.geo.enabled and (c.geo.boundary or c.geo.zones or "geometry" in df):
            from .geo import validate_geo

            result.spatial = validate_geo(df, **c.geo.model_dump(exclude={"enabled"}))
            old = df
            df = result.spatial.data
            audit.diff(old, df, "geography", "CRS-aware overlay and assignment")
            meta["spatial_history"] = result.spatial.history
        if c.duplicates.enabled:
            result.duplicates = detect_duplicates(df, c.duplicates, source_crs=c.geo.source_crs)
            audit.stages.append("duplicates")
        dup = result.duplicates if c.duplicates.enabled else None
        checks = evaluate(df, c, diagnostics=diag, duplicates=dup, custom=self.rules)
        before_frame = df.copy()
        for k in fields:
            before_frame[k] = base[k]
        before = assess(before_frame, fields, checks, c, before=True, mapping=mapping)
        if c.decisions:
            initial = Config.resolve(c, decisions=[])
            initial.duplicates.action = "flag"
            initial.missing.fields = {}
            initial.missing.strategy = "flag"
            comparison_pipeline = Pipeline(initial)
            comparison_pipeline.rules = self.rules.copy()
            before = comparison_pipeline.run(raw).quality_before
        result.quality_before = before
        removed = {}
        if c.duplicates.enabled and c.duplicates.action != "flag":
            _, removed = retain(df, result.duplicates, c.duplicates.action)
        removed.update(
            {d["row_id"]: d.get("retained") for d in c.decisions if d["action"] == "exclude"}
        )
        if removed:
            result.excluded_records = df[df[ID].isin(removed)].copy()
            result.excluded_records["retained_row_id"] = result.excluded_records[ID].map(removed)
            for rid, dest in removed.items():
                audit.event(
                    rid,
                    ID,
                    ID,
                    "exclusion",
                    rid,
                    dest,
                    "Approved exclusion or duplicate policy",
                    "manual",
                    "excluded",
                    output=dest,
                )
            if c.duplicates.action == "merge":
                out, _ = retain(df, result.duplicates, "merge")
                audit.diff(
                    df.loc[out.index],
                    out,
                    "merge",
                    "Explicitly merged nonconflicting source values",
                    "manual",
                )
                df.loc[out.index] = out
            keep = ~df[ID].isin(removed)
            df = df[keep].reset_index(drop=True)
            for section in diag.values():
                for k in section:
                    section[k] = section[k][keep].reset_index(drop=True)
            dup = (
                detect_duplicates(df, c.duplicates, source_crs=c.geo.source_crs)
                if c.duplicates.enabled
                else None
            )
        if c.missing.fields or c.missing.strategy != "flag":
            from .missing import impute

            old = df
            df, result.imputed_values = impute(df, c.missing, c.general.random_seed)
            audit.diff(old, df, "imputation", "Estimated from declared reference group", "estimate")
        if removed or len(result.imputed_values):
            checks = evaluate(df, c, diagnostics=diag, duplicates=dup, custom=self.rules)
        result.validation_results = checks
        issues = checks.issues.to_dict("records")
        if c.validation.enabled:
            audit.stages.append("validation")
        for k in fields:
            if k in c.validation.required:
                continue
            if k in (
                "waste_quantity",
                "waste_category",
                "waste_collected_kg",
                "waste_generated_kg",
                "collection_date",
                "population",
            ):
                absent = df[k].isna()
                if k + "_status_raw" in df:
                    absent &= df[k + "_status_raw"].ne("not_applicable")
                for rid in df.loc[absent, ID]:
                    issues.append(
                        dict(
                            wdk_row_id=rid,
                            rule_id="MISSING",
                            severity="information",
                            column=k,
                            message="Unobserved value. Check source status.",
                            method="missingness",
                            review_status="open",
                            recommendation="Keep unknown unless verified.",
                        )
                    )
        if c.units.instrument_register and c.units.quantity in df:
            from .preprocessing.instruments import record_instruments

            record_instruments(df, c, issues, meta)
        if c.units.enabled and c.units.scale_group_by:
            from .preprocessing.scale import append_scale_findings, review_unit_scale

            if c.units.quantity in df and {"quantity_kg", "unit_status"} <= set(df):
                old = df
                df = review_unit_scale(
                    df,
                    c.units.scale_group_by,
                    c.units.scale_minimum_peers,
                    c.units.scale_factor,
                    c.units.scale_tolerance,
                    event_keys=c.units.scale_event_keys,
                    sparse_minimum_peers=c.units.scale_sparse_minimum_peers,
                )
                audit.diff(
                    old,
                    df,
                    "unit_scale_review",
                    "Retrospective comparison with other positive readings",
                )
                append_scale_findings(
                    df,
                    issues,
                    keyed=bool(c.units.scale_event_keys),
                    sparse=c.units.scale_sparse_minimum_peers is not None,
                )
                counts = df.scale_status.value_counts().to_dict()
                meta["unit_scale_status"] = counts
                flagged = counts.get("review low", 0) + counts.get("review high", 0)
                compared = flagged + counts.get("checked", 0)
                meta["unit_scale_review"] = {
                    "flagged_rows": flagged,
                    "assessed_rows": compared,
                    "unassessed_rows": len(df) - compared,
                }
                if not set(c.units.scale_group_by) <= set(old):
                    meta["skips"].append("Unit scale review missing a declared comparison group")
                if not set(c.units.scale_event_keys) <= set(old):
                    meta["skips"].append("Unit scale review missing a declared event key")
            else:
                meta["skips"].append("Unit scale review requires a convertible quantity")
        if c.anomaly.enabled:
            from .anomaly import detect_anomalies

            a = detect_anomalies(df, config=c.anomaly, seed=c.general.random_seed)
            result.anomalies = a
            audit.stages.append("anomalies")
            for r in a[a.flagged.eq(True)].itertuples():
                issues.append(
                    dict(
                        wdk_row_id=r.wdk_row_id,
                        rule_id="ANOMALY",
                        severity="warning",
                        column=c.anomaly.column,
                        message=r.explanation,
                        method="ensemble",
                        review_status="open",
                        recommendation="Check for legitimate exceptional observations.",
                    )
                )
        if c.features.enabled:
            from .features import engineer

            old = df
            df, result.feature_metadata = engineer(
                df, c.features, grain=c.general.observation_grain
            )
            audit.diff(old, df, "features", "Declared indicators and lagged history")
        open_issues = pd.DataFrame(issues, columns=ISSUE_FIELDS)
        for d in c.decisions:
            mask = open_issues[ID].eq(d["row_id"]) & open_issues.rule_id.eq(d.get("rule_id"))
            if d["action"] in ("exception", "legitimate", "reject"):
                open_issues = open_issues[~mask]
            elif d["action"] in ("investigate", "error"):
                open_issues.loc[mask, "review_status"] = d["action"]
        result.unresolved_issues = open_issues
        if "_wdk_path" in raw.attrs:
            df.attrs["_wdk_path"] = raw.attrs["_wdk_path"]
        if "_wdk_paths" in raw.attrs:
            df.attrs["_wdk_paths"] = raw.attrs["_wdk_paths"]
        result.cleaned_data = df
        result.quality_after = assess(df, fields, checks, c, result.imputed_values, mapping=mapping)
        if c.quality.enabled:
            result.quality_after.update(
                original_observed_completeness=before["observed_completeness"],
                excluded=len(removed),
                retained_pct=100 * len(df) / len(raw) if len(raw) else None,
                critical_unresolved=int((open_issues.severity == "critical").sum()),
            )
            audit.stages.append("quality")
        result.audit_log = audit.frame()
        meta.update(
            finished=now(),
            duration_seconds=perf_counter() - start,
            output_rows=len(df),
            detected_issues=len(issues),
            unresolved=len(open_issues),
            audit_events=len(audit.rows),
            applied_changes=sum(
                r["source_row_id"] is not None and r["review_status"] == "applied"
                for r in audit.rows
            ),
            sequence=audit.stages,
            custom_rules=[r.rule_id for r in self.rules],
            configuration=c.model_dump(mode="json"),
        )
        return result


def clean(data: pd.DataFrame | str | Path, config=None, **options) -> Result:
    """Run the full configured pipeline from the source."""
    return Pipeline(config, **options).run(data)


def validate(data: pd.DataFrame | str | Path, config=None, rules=(), **options) -> ValidationResult:
    """Evaluate available rules after safe parsing, with explicit skipped checks."""
    p = Pipeline(config, **options)
    for rule in rules:
        p.register(rule)
    return p.run(data).validation_results
