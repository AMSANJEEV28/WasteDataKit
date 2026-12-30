"""Vectorised conditional checks with explicit eligibility denominators."""

import numpy as np
import pandas as pd

from ..config import Config
from ..exceptions import ConfigurationError
from ..preprocessing.categories import classifier, taxonomy
from ..preprocessing.columns import SCHEMA
from ..utils import ID, RES, numbers, read_yaml, row_ids
from .base import ValidationResult

CATALOG = read_yaml(RES / "validation_rules.yaml")["rules"]
ISSUE_FIELDS = [
    ID,
    "rule_id",
    "severity",
    "column",
    "message",
    "recommendation",
    "method",
    "review_status",
]


def evaluate(
    data: pd.DataFrame, config: Config, *, diagnostics=None, duplicates=None, custom=()
) -> ValidationResult:
    df = data.reset_index(drop=True).copy()
    if ID not in df:
        df[ID] = row_ids(len(df))
    v = config.validation
    diag = diagnostics or {}
    index = df.index
    rules: dict[int, dict] = {
        i: dict(
            r,
            status="skipped",
            reason="Required fields or contextual declaration absent",
            evaluated=0,
            failed=0,
            unassessed=len(df),
            enabled=config.validation.enabled and r["rule_id"] not in v.disabled,
        )
        for i, r in enumerate(CATALOG, 1)
    }
    errors: list[dict] = []

    def has(*cols):
        return bool(cols) and set(cols) <= set(df)

    def num(k):
        if k not in cache:
            cache[k] = numbers(df[k])
        return cache[k]

    cache: dict = {}

    def check(i, cols, bad, eligible=None, reason=None):
        r = rules[i]
        if not r["enabled"]:
            return
        if eligible is None:
            eligible = df[cols].notna().all(axis=1)
        eligible = eligible.fillna(False)
        mask = eligible & bad.fillna(False)
        n = int(eligible.sum())
        count = int(mask.sum())
        r["evaluated"] += n
        r["failed"] += count
        r["unassessed"] = max(0, len(df) - r["evaluated"])
        r["status"] = "failed" if r["failed"] else "passed" if r["evaluated"] else "not applicable"
        r["reason"] = reason or (
            "Eligible values checked" if r["evaluated"] else "No complete applicable observations"
        )
        if count:
            errors.extend(
                {
                    ID: rid,
                    "rule_id": r["rule_id"],
                    "severity": r["severity"],
                    "column": ", ".join(cols),
                    "message": r["name"],
                    "recommendation": r["recommendation"],
                    "method": "rule",
                    "review_status": "open",
                }
                for rid in df.loc[mask, ID]
            )

    def numeric(i, fields, test, context=None):
        cols = fields.split()
        if has(*cols):
            vals = [num(k) for k in cols]
            ok = pd.concat(vals, axis=1).notna().all(axis=1)
            check(i, cols, test(*vals), ok if context is None else ok & context)

    allrows = pd.Series(True, index=index)

    def neg(a):
        return a < 0

    def gt(a, b):
        return a > b

    for i, k in {
        1: "waste_collected_kg",
        2: "waste_generated_kg",
        3: "waste_recycled_kg",
        4: "waste_disposed_kg",
        16: "population",
        29: "collection_duration_min",
        34: "distance_travelled_km",
        37: "fuel_consumption_l",
        39: "number_of_workers",
        67: "distance_to_mrf_km",
    }.items():
        numeric(i, k, neg)
    for k in (
        "waste_quantity",
        "waste_processed_kg",
        "waste_rejected_kg",
        "waste_volume_l",
        *[s for s in SCHEMA["numeric"] if s.endswith("_waste_kg")],
    ):
        numeric(9, k, neg)
    mass_fields = [
        k for k in df if k in SCHEMA["numeric"] and k.endswith("_kg") and k.startswith("waste_")
    ]
    if len(mass_fields) == 1 and not has(config.units.quantity) and has(config.units.unit):
        from ..preprocessing.units import lookup

        unit = config.units.unit
        field = mass_fields[0]
        seen = df[field].notna() & df[unit].notna()
        valid_kg = df[unit].map(lambda value: lookup(value, config.units) == ("kg", "kg", 1.0))
        check(7, [field, unit], ~valid_kg, seen)
    if has("unit_status"):
        for i, codes in [
            (5, ["missing_unit"]),
            (6, ["unsupported"]),
            (7, ["incompatible", "conflict"]),
        ]:
            check(
                i,
                [config.units.quantity, config.units.unit],
                df.unit_status.isin(codes),
                df.unit_status.isin(
                    [
                        "converted",
                        "estimated",
                        "volume",
                        "missing_unit",
                        "unsupported",
                        "incompatible",
                        "conflict",
                    ]
                ),
            )
    for k, status in diag.get("numeric", {}).items():
        s = status.reset_index(drop=True)
        check(8, [k], s == "infinite", s != "missing")
        check(
            9,
            [k],
            s.isin(["invalid", "range", "approximate", "compound", "invalid_unit", "fractional"]),
            s != "missing",
        )
    if v.max_daily_generation and has("reporting_days"):
        numeric(
            9,
            "waste_generated_kg reporting_days",
            lambda a, b: a > b * v.max_daily_generation,
            num("reporting_days") > 0,
        )
    if v.zero_review:
        for k in ("waste_quantity", "waste_collected_kg", "waste_generated_kg"):
            numeric(10, k, lambda a: a == 0)
    if has("category_match_method"):
        cat = df.category_match_method
        check(
            11, ["waste_category"], cat.isin(["unknown", "missing", "rejected"]), cat != "missing"
        )
        check(
            12,
            ["waste_category"],
            cat.isin(["fuzzy", "phrase", "ambiguous"]),
            ~cat.isin(["missing", "unknown", "rejected"]),
        )
    if has("waste_category_standardized", "waste_subcategory"):
        t = taxonomy(config.categories)["materials"]
        check(
            13,
            ["waste_category_standardized", "waste_subcategory"],
            pd.Series(
                [
                    b not in t.get(a, [])
                    for a, b in zip(df.waste_category_standardized, df.waste_subcategory)
                ],
                index=index,
                dtype=bool,
            ),
        )
    if has("material_type"):
        classify, _ = classifier(config.categories)
        check(14, ["material_type"], df.material_type.map(lambda x: classify(str(x))[4]))
    if has("waste_stream", "waste_category_standardized") and v.stream_materials:
        for stream, allowed in v.stream_materials.items():
            check(
                15,
                ["waste_stream", "waste_category_standardized"],
                ~df.waste_category_standardized.isin(allowed),
                (df.waste_stream == stream) & df.waste_category_standardized.notna(),
            )
    for k in (
        "household_count",
        "households_registered",
        "households_served",
        "households_missed",
        "households_segregating",
        "eligible_households",
    ):
        numeric(17, k, neg)
        numeric(18, k, lambda a: a % 1 != 0)
    numeric(19, "households_served households_registered", gt)
    numeric(
        20,
        "households_segregating "
        + ("eligible_households" if has("eligible_households") else "household_count"),
        gt,
    )
    numeric(21, "households_missed household_count", gt)
    numeric(22, "coverage_percent", lambda a: ~a.between(0, 100))
    if not has("coverage_percent"):
        numeric(22, "households_served household_count", lambda a, b: (a > b) | (a < 0))
    if v.exclusive_households:
        numeric(
            23, "households_served households_missed household_count", lambda a, b, c: a + b != c
        )
    if has("waste_generated_kg", "population"):
        check(
            24, ["population"], num("population").fillna(0) <= 0, num("waste_generated_kg").notna()
        )
    if v.max_people_per_household:
        numeric(25, "population household_count", lambda a, b: a > b * v.max_people_per_household)
    for k, status in diag.get("dates", {}).items():
        s = status.reset_index(drop=True)
        check(26, [k], s == "invalid", s != "missing")
        check(27, [k], s == "ambiguous", s != "missing")
        if config.dates.reference_date and k != "collection_time":
            val = df[k].astype("string")
            check(
                28,
                [k],
                val.str[:10] > config.dates.reference_date.isoformat(),
                (s == "ok") & val.str.match(r"^\d{4}-"),
            )
    for i, a, b in [
        (30, "reporting_period_start", "reporting_period_end"),
        (33, "collection_start", "collection_end"),
    ]:
        if has(a, b):
            x, y = [df[col].astype("string") for col in (a, b)]
            only = x.str.match(r"^\d\d:") & y.str.match(r"^\d\d:")
            dates = [
                pd.to_datetime(
                    s.mask(only, "2000-01-01T" + s), format="ISO8601", errors="coerce", utc=True
                )
                for s in (x, y)
            ]
            tz = r"(Z|[+-]\d\d:\d\d)$"
            mismatch = (
                x.str.extract(tz, expand=False).isna() != y.str.extract(tz, expand=False).isna()
            )
            check(
                i,
                [a, b],
                (dates[1] < dates[0]) | mismatch,
                dates[0].notna() & dates[1].notna(),
                "Review overnight shifts and timezone declarations." if i == 33 else None,
            )
    groups = config.dates.group_by
    dc = config.dates
    if dc.enabled and dc.period_column and has("period_status", "reporting_period_start"):
        check(
            30,
            [dc.period_column],
            df.period_status.eq("invalid"),
            df.period_status.eq("invalid"),
            "Check bounds and declared period format.",
        )
        if dc.check_period_gaps and has("reporting_period_start", *groups):
            start = df.reporting_period_start.astype("string")
            ordinal = (
                pd.to_numeric(start.str[:4]) * 12 + pd.to_numeric(start.str[5:7])
            ).sort_values()
            deltas = ordinal.groupby([df[k] for k in groups]).diff() if groups else ordinal.diff()
            width = {"month": 1, "quarter": 3, "year": 12}[dc.period_kind]
            check(
                31,
                [dc.period_column],
                deltas.ne(width),
                deltas.notna(),
                "Compare consecutive periods within each declared group.",
            )

    if config.dates.interval_days and has("collection_date", *groups):
        ts = pd.to_datetime(
            df.collection_date, format="ISO8601", errors="coerce", utc=True
        ).sort_values()
        gaps = (
            ts.groupby([df[k] for k in groups]).diff() if groups else ts.diff()
        ).dt.total_seconds() / 86400
        check(31, ["collection_date"], gaps != config.dates.interval_days, gaps.notna())
    if has(*v.reporting_key):
        check(32, v.reporting_key, df.duplicated(v.reporting_key, keep=False))
    grain = config.general.observation_grain
    if grain in {"vehicle_trip", "trip", "one_vehicle_per_trip"}:
        numeric(35, "vehicle_load_kg vehicle_capacity_kg", gt)
    elif has("number_of_trips"):
        numeric(
            35,
            "vehicle_load_kg vehicle_capacity_kg number_of_trips",
            lambda a, b, c: a > b * c,
            (num("number_of_trips") > 0) & (num("number_of_trips") % 1 == 0),
        )
    numeric(36, "vehicle_capacity_kg", lambda a: a <= 0)
    numeric(38, "number_of_trips", lambda a: (a < 0) | (a % 1 != 0))
    if has("waste_collected_kg", "collection_status"):
        check(
            40,
            ["waste_collected_kg", "collection_status"],
            (num("waste_collected_kg") > 0)
            & df.collection_status.astype(str)
            .str.lower()
            .isin(["failed", "cancelled", "no collection", "not collected"]),
        )
    numeric(41, "collection_duration_min waste_collected_kg", lambda a, b: (a == 0) & (b > 0))
    if v.max_speed and has("collection_duration_min"):
        numeric(
            42,
            "distance_travelled_km collection_duration_min",
            lambda a, b: a * 60 > b * v.max_speed,
            num("collection_duration_min") > 0,
        )
    tol = v.material_balance_tolerance_kg
    numeric(43, "vehicle_load_kg trip_load_sum_kg", lambda a, b: (a - b).abs() > tol)
    for k in v.composition or [
        k for k in df if k.endswith("_percent") and k not in ("coverage_percent", "slope_percent")
    ]:
        numeric(44, k, lambda a: ~a.between(0, 100))
    if v.composition:
        numeric(
            45,
            " ".join(v.composition),
            lambda *xs: abs(sum(xs) - 100) > v.composition_tolerance_percent,
        )
    if v.masses:
        numeric(46, "total_mass_kg " + " ".join(v.masses), lambda a, *xs: (a - sum(xs)).abs() > tol)
    if v.matched_balance:
        numeric(47, "waste_recycled_kg input_kg opening_stock_kg", lambda a, b, c: a > b + c + tol)
        numeric(
            48,
            "output_kg input_kg opening_stock_kg closing_stock_kg",
            lambda a, b, c, d: a > b + c - d + tol,
        )
        for i in [49, 50] if has("batch_id") else [50]:
            numeric(
                i,
                "input_kg opening_stock_kg output_kg closing_stock_kg losses_kg",
                lambda a, b, c, d, e: (a + b - c - d - e).abs() > tol,
                df.batch_id.notna() if i == 49 else None,
            )
    costs = [k for k in df if k.endswith("_cost")]
    for k in costs:
        numeric(51, k, neg)
    money = costs + [
        k for k in ("price_per_kg", "recycling_revenue", "user_fee_collected") if k in df
    ]
    if money:
        check(
            52,
            ["currency"],
            df.currency.isna() | df.currency.astype(str).str.strip().eq("")
            if has("currency")
            else allrows,
            df[money].notna().any(axis=1),
        )
    if has("currency", "revenue_currency"):
        check(53, ["currency", "revenue_currency"], df.currency != df.revenue_currency)
    if v.costs:
        numeric(
            54,
            "total_cost " + " ".join(v.costs),
            lambda a, *xs: (a - sum(xs)).abs() > v.cost_tolerance,
        )
    if v.matched_revenue and has("currency"):
        ok = df.currency.notna()
        if has("revenue_currency"):
            ok = ok & (df.currency == df.revenue_currency)
        numeric(
            55,
            "waste_recycled_kg price_per_kg recycling_revenue",
            lambda a, b, c: (a * b - c).abs() > v.cost_tolerance,
            ok,
        )
    if config.geo.enabled:
        spatial_checks(df, config, check, numeric, num, has, allrows)
    if duplicates is not None:
        for i, types in [(68, ["key"]), (69, ["exact"]), (70, ["semantic", "near"])]:
            if i == 68 and not has(*config.duplicates.keys):
                continue
            if i == 69 and config.duplicates.mode not in ("exact", "semantic", "all"):
                continue
            if i == 70 and (
                config.duplicates.mode not in ("semantic", "all", "near")
                or not set(df) & {"quantity_kg", "waste_collected_kg", "waste_generated_kg"}
            ):
                continue
            if i == 70 and not (
                set(df) & {"trip_id", "batch_id"}
                or has("village_name", "collection_date")
                or config.duplicates.block_by
            ):
                continue
            cols = config.duplicates.keys if i == 68 else [ID]
            check(i, cols, df[ID].isin(duplicates.loc[duplicates.duplicate_type.isin(types), ID]))
    for k in v.required:
        check(
            71,
            [k],
            df[k].isna() | df[k].astype(str).str.strip().eq("") if has(k) else allrows,
            allrows,
        )
    if any(r["status"] == "conflict" for r in df.attrs.get("mapping", [])) or df.attrs.get(
        "coalesce_conflicts"
    ):
        conflicts = [r["original"] for r in df.attrs["mapping"] if r["status"] == "conflict"]
        bad = allrows.copy() if conflicts else ~allrows
        for idx in df.attrs.get("coalesce_conflicts", {}).values():
            bad |= df.index.isin(idx)
        check(72, conflicts or ["schema"], bad, allrows)
    if v.admin_parents and has("village_name", "gram_panchayat"):
        expected = df.village_name.map(v.admin_parents)
        check(
            73,
            ["village_name", "gram_panchayat"],
            expected != df.gram_panchayat,
            expected.notna() & df.gram_panchayat.notna(),
        )
    if v.require_basis and has("waste_quantity"):
        check(
            74,
            ["measurement_basis"],
            df.measurement_basis.isna() if has("measurement_basis") else allrows,
            df.waste_quantity.notna(),
        )
    if has("observation_grain"):
        check(
            75,
            ["observation_grain"],
            df.observation_grain != grain
            if grain != "unspecified"
            else allrows & (df.observation_grain.nunique() > 1),
        )
    for i, rule in enumerate(custom, 76):
        if rule.rule_id in [r["rule_id"] for r in rules.values()]:
            raise ConfigurationError("Custom rule IDs must be unique.")
        rules[i] = dict(
            rule_id=rule.rule_id,
            name=rule.rule_id,
            severity=rule.severity,
            scope="Project",
            required=" ".join(rule.required_columns),
            dimension=rule.dimension,
            version=rule.version,
            enabled=v.enabled and rule.rule_id not in v.disabled,
            status="skipped",
            reason="Missing field or incompatible grain",
            evaluated=0,
            failed=0,
            unassessed=len(df),
            recommendation="Review with rule author.",
        )
        if (
            set(rule.required_columns) <= set(df)
            and (not rule.grains or grain in rule.grains)
            and rules[i]["enabled"]
        ):
            try:
                result = rule.evaluate(df.copy())
                if not result.mask.index.equals(index):
                    raise ValueError("Custom mask index differs.")
                rules[i]["name"] = result.message
                check(
                    i,
                    rule.required_columns,
                    result.mask,
                    df[rule.required_columns].notna().all(axis=1) & result.mask.notna(),
                )
            except Exception as e:
                rules[i].update(status="evaluation error", reason=str(e))
    for r in rules.values():
        if not r["enabled"]:
            r.update(status="skipped", reason="Disabled by configuration")
    return ValidationResult(
        pd.DataFrame(rules.values()), pd.DataFrame(errors, columns=ISSUE_FIELDS)
    )


def spatial_checks(df, c, check, numeric, num, has, allrows):
    from ..geo import table_crs

    crs = table_crs(df, c.geo.source_crs)
    geographic = False
    if crs:
        from ..utils import require

        geographic = (
            require("pyproj", "geo").CRS(crs).is_geographic
            if str(crs).upper() not in ("EPSG:4326", "4326")
            else True
        )
    if has("latitude") or has("longitude") or has("geometry"):
        unknown = allrows & (not bool(crs))
        if has("crs") and not crs:
            unknown = df.crs.isna()
        check(61, ["crs"], unknown, allrows)
    if has("latitude") or has("longitude"):
        lat, lon = [
            num(k) if has(k) else pd.Series(np.nan, index=df.index)
            for k in ["latitude", "longitude"]
        ]
        for i, k, s, limit in [(56, "latitude", lat, 90), (57, "longitude", lon, 180)]:
            if has(k) and geographic:
                check(
                    i,
                    [k],
                    ~s.between(-limit, limit),
                    df[k].notna(),
                    "Angular ranges evaluated in a declared geographic CRS.",
                )
        pair = ["latitude", "longitude"]
        check(58, pair, lat.isna() | lon.isna(), allrows)
        if has(*pair):
            if geographic:
                check(59, pair, (lat.abs() > 90) & (lat.abs() <= 180) & (lon.abs() <= 90))
            check(
                65,
                pair,
                pd.DataFrame({"x": lon, "y": lat}).duplicated(keep=False),
                lat.notna() & lon.notna(),
            )
            check(66, pair, (lat == 0) & (lon == 0))
    if has("boundary_status"):
        check(
            60,
            ["boundary_status"],
            ~df.within_boundary if has("within_boundary") else df.boundary_status == "outside",
            df.boundary_status.isin(["inside", "outside", "boundary", "tolerance"]),
        )
    if has("geometry"):
        check(
            62,
            ["geometry"],
            df.geometry.map(
                lambda x: (
                    not getattr(x, "is_valid", False)
                    or getattr(x, "geom_type", "")
                    not in {
                        "Point",
                        "MultiPoint",
                        "Polygon",
                        "MultiPolygon",
                        "LineString",
                        "MultiLineString",
                    }
                )
            ),
        )
        check(63, ["geometry"], df.geometry.map(lambda x: getattr(x, "is_empty", True)), allrows)
    if has("zone_status"):
        check(
            64,
            ["zone_status"],
            df.zone_status.isin(["conflict", "unassigned", "overlap"]),
            df.zone_status != "missing",
        )
