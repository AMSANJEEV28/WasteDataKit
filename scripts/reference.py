"""Generate the catalogue and Python examples from installed WasteDataKit resources."""

import inspect
import subprocess
import sys
from pathlib import Path

import wastedatakit as w
from wastedatakit.features import RATIOS
from wastedatakit.result import Result
from wastedatakit.utils import RES, read_yaml
from wastedatakit.validation.engine import CATALOG

DOCS = Path("docs")


def save(name, lines):
    (DOCS / (name + ".md")).write_text("\n\n".join(lines) + "\n", encoding="utf8")


def code(text, language="python"):
    return "```" + language + "\n" + text.strip() + "\n```"


def table(headers, rows):
    return "\n".join(
        "| " + " | ".join(str(v).replace("|", "\\|") for v in row) + " |"
        for row in [headers, ["---"] * len(headers), *rows]
    )


def catalogue():
    lines = [
        "# Validation rule reference",
        "The catalogue is ordered by the built-in rule IDs. Prerequisites include policy declarations where necessary. Unit and grain descriptions refer to comparable observations. Review the actual evaluated count and skip reason for your run. Each individual check can contribute to its stated dimension only when the denominator is positive.",
    ]
    section = ""
    for i, r in enumerate(CATALOG, 1):
        assert r["rule_id"] == f"WDK-{i:03d}"
        if r["scope"] != section:
            section = r["scope"]
            lines.append(f"## {section}")
        lines.extend(
            [
                f"### {r['rule_id']} · {r['name']}",
                f"**{r['severity'].title()}** · {r['dimension']} · version {r['version']}",
                f"Required inputs include `{r['required']}`. Scope covers {r['grain']}. Unit context is {r['units']}.",
                r["logic"],
                r["recommendation"],
            ]
        )
    save("rules", lines)
    schema = read_yaml(RES / "schema.yaml")
    fields = [
        "# Canonical dataset schema",
        "Each source may supply a subset. Recognised columns have a role for parsing, grouping, checking or reporting. Unmapped fields remain available. Keep IDs as text. The generated `wdk_row_id` is separate from the source. Quantity suffixes such as `_kg`, `_l`, `_km` and `_min` declare dimensions. A generic quantity requires a unit, and its accounting basis must be supplied independently.",
    ]
    for kind, cols in schema.items():
        fields.extend(["## " + kind.title(), ", ".join("`" + k + "`" for k in cols)])
    fields += [
        "## Built-in aliases",
        "Use a project alias list for local forms after checking their semantics.",
        table(
            ["Canonical field", "Examples"],
            [(k, ", ".join(v)) for k, v in read_yaml(RES / "column_aliases.yaml").items()],
        ),
    ]
    save("schema", fields)
    taxonomy = read_yaml(RES / "waste_taxonomy.yaml")
    save(
        "taxonomy",
        [
            "# Waste taxonomy",
            f"The research dictionary is version {taxonomy['version']}. Material, stream, physical state, source, handling, recyclability, contamination and segregation remain independent attributes. A Plastic match says nothing about a local recycling pathway.",
            "## Material hierarchy",
            table(
                ["Material", "Subcategories"],
                [
                    (k, ", ".join(v) or "No fixed subcategories")
                    for k, v in taxonomy["materials"].items()
                ],
            ),
            "## Separate streams",
            table(
                ["Stream", "Source forms"],
                [(k, ", ".join(v)) for k, v in taxonomy["streams"].items()],
            ),
            "## Hindi and Tamil aliases",
            table(
                ["Original", "Material or subtype"],
                read_yaml(RES / "multilingual_aliases.yaml").items(),
            ),
            "## Review and extend",
            "Exact dictionary and approved aliases can assign a material. Phrase and fuzzy evidence can require review. Keep original descriptions and see `category_match_method`, `category_similarity_score`, `category_suggestion` and `category_review_required`. A similarity score measures spelling, independent of regulatory classification.",
            "For verified spellings add `categories.aliases`. To replace the hierarchy use a versioned local file under `categories.taxonomy` or inline `categories.custom` as shown below. A custom dictionary replaces the bundled materials. Every alias must target a listed material or subtype.",
            code(
                'categories:\n  custom:\n    version: "local-1"\n    materials:\n      Plastic: [PET]\n    aliases:\n      Bottle grade PET: PET',
                "yaml",
            ),
        ],
    )
    units = read_yaml(RES / "units.yaml")
    save(
        "units",
        [
            "# Unit conversion",
            "`wdk.convert_value` multiplies by the source factor and divides by the target factor within a dimension. The table gives the factor to the base unit. Unit aliases are case-folded. A local, finite conversion dictionary keeps the accepted vocabulary auditable.",
            table(
                ["Base", "Unit", "Factor", "Accepted names"],
                [
                    (base, k, v[0], ", ".join(v[1:]))
                    for base, g in units.items()
                    for k, v in g.items()
                ],
            ),
            "## Conflicting declarations",
            "Generic quantities use the explicit field, inline label or detected header. Competing factors default to `conflict`. Select `units.conflict_action` as field, inline or header only when a data owner confirms precedence. A sole named waste mass in kg with a conflicting unit field receives a review flag. A project default applies only when explicitly supplied. Declare `ton` as metric, short or long, and `gallon` as US or imperial if applicable.",
            "The pipeline writes `quantity_kg` for comparable mass and `quantity_l` for volume, with original measurement fields and a status. Kilograms carry no collection or generation assumption. Preserve ranges as unresolved. Estimates and uncertain values require separate review.",
            "The optional `units.allowed_source_units` list restricts accepted source units for a generic quantity. An empty list permits all recognised units. For example, `[kg, g]` accepts gram and kilogram aliases. A listed unit must be unambiguous. A conflicting unit keeps its original input, produces no derived mass and is flagged by WDK-007. A compound input such as `1 kg 250 g` remains unresolved under WDK-009. The policy cannot detect an erroneous value that uses an allowed label.",
            "## Optional retrospective unit review",
            "In Cleaning Studio expand Reporting calendar and source unit checks. Choose the fields under Compare unit scales within. In YAML, `units.scale_group_by` is an empty list by default. A non-empty list enables the review. Select a single comparable observation grain, geography, measurement basis, period length and material. Multiple records of the same event can distort support. Resolve duplicates first.",
            "For each positive, directly converted mass x, the reference m is the median of all other eligible masses with identical grouping fields. The result reports `scale_reference_n`, `scale_median_kg`, `scale_ratio` and `scale_status`. Review when x/m lies in [F/T, F×T] or [1/(F×T), T/F]. F is the configured factor and T is its multiplicative tolerance. Defaults are F = 1000, T = 2 and eight other observations. At least two peers are required, with 1 ≤ T < F. The method withholds assessments for missing groups, inadequate support, unrepresentable ratios, estimates and nonpositive or unusable quantities.",
            "The formula suggests a scale discrepancy. It does not identify the correct label. It can miss systematic errors affecting a whole group and flag genuine exceptional events. It uses past and future peers for retrospective review. Keep these fields out of predictive models. The pipeline prohibits this option with forecasting imputation. Review Centre displays `UNIT-SCALE` findings separately from the 75 domain checks. WDQS is unchanged by this advisory step.",
            code(
                "units:\n  scale_group_by: [village_name, waste_category_standardized]\n  scale_minimum_peers: 8\n  scale_factor: 1000\n  scale_tolerance: 2",
                "yaml",
            ),
            "## Short histories and repeated events",
            "Read the [worked example and paired evaluation](short-history.md) before opting in. Declare `units.scale_event_keys` to count each distinct source event once per group. Set `units.scale_sparse_minimum_peers` to a lower minimum of at least four for a stability check. Both options are off by default.",
            code(Path("examples/short-history.yaml").read_text(encoding="utf8"), "yaml"),
            "## Density and counts",
            "If instruments have documented units and dates, see [dated weighing records](instruments.md). If the evidence comes from other trips, see [short collection histories](short-history.md).",
            "An explicit conversion can use `allow_density_conversion: true` with a positive `density` in kg/L or a `material_density_kg_per_l` column. Supply `density_source`. Estimated mass is volume in litres times density. The optional absolute density uncertainty propagates as absolute litres times uncertainty, assuming fixed volume. A configured `factors_kg` entry such as a measured kg per container is an estimate. The operator must verify the applicability and source of any factor.",
        ],
    )
    save(
        "features",
        [
            "# Feature engineering",
            "Pass canonical data with one observation grain to `wdk.engineer`. It returns a new frame and a dictionary including formula, source requirements and skip reasons. A missing input, non-positive denominator, invalid period or existing output name can withhold a result. Use `features.rename` to resolve naming conflicts. Never combine unlike currencies or sum overlapping recovery stages.",
            "## Ratios",
            table(
                ["Feature", "Formula", "Unit"],
                [
                    (k, f"{scale} × {a} / ({' × '.join(b.split())})", unit)
                    for k, (a, b, unit, scale) in RATIOS.items()
                ],
            ),
            "For utilisation outside a single-trip grain, capacity is multiplied by trip count. Use a currency field for financial indicators. Use `features.denominators` to replace a single mass denominator with a comparable kg column. Make sure all numerators and denominators refer to the same scope.",
            "## Calendar and series",
            "`reporting_days` is inclusive end minus start plus one, or an explicit duration. `year`, `month`, `quarter`, `day`, `weekday` (Monday is zero), `weekend`, `iso_week` and `season` use UTC. Supply a month mapping for seasons and an explicit `accessibility` dictionary for `accessibility_category`.",
            "The ordered series shifts by one before computing `lag`, `rolling_mean`, `rolling_std`, `previous_change` and `percent_change`. A change on row t compares the previous two observations. Set `series`, `time_column`, `group_by` and `window`. Repeated or missing group times require review. Use spatial helpers for distance and OPZ totals.",
        ],
    )
    save(
        "configuration",
        [
            "# Configuration",
            "See [dated weighing records](instruments.md) for the optional source register and [short histories](short-history.md) for comparison groups.",
            "Use `wdk config init` to create a template. Package defaults are merged with a local YAML file, then explicit Python section arguments, then run or interface overrides. Dictionaries merge recursively and lists replace earlier lists. Use only the relevant sections in a project policy.",
            "Paths in local YAML are interpreted relative to the working directory. Inline dictionaries and uploaded geometry are used in the web workspace. Unknown keys, incompatible thresholds and nonpositive weight totals are rejected. Loader settings affect a file at import time. Re-import after changing them. Avoid row decisions in templates for new sources.",
            "## Complete defaults",
            code(w.Config().yaml(), "yaml"),
            "## Project policy used for the ten-row example",
            code(Path("examples/acceptance.yaml").read_text(), "yaml"),
        ],
    )
    defaults = read_yaml(RES / "default_config.yaml")
    assert w.Config.resolve(defaults) == w.Config()


EXAMPLES = {
    "Config": 'cfg = wdk.Config.resolve("examples/acceptance.yaml")',
    "Detector": "model = wdk.Detector().fit([[1.0], [2.0], [3.0], [4.0]])\nscores = model.score([[9.0]])",
    "GroupImputer": 'model = wdk.GroupImputer("population", minimum_group_size=2)\nmodel.fit(pd.DataFrame({"population": [1, 3]}))\nfilled = model.transform(pd.DataFrame({"population": [None]}))',
    "Pipeline": 'pipeline = wdk.Pipeline.from_yaml("examples/acceptance.yaml")\nresult = pipeline.run(raw)',
    "aggregate_opz": 'totals = wdk.aggregate_opz(pd.DataFrame({"assigned_opz_id": ["A"], "quantity_kg": [12]}), "quantity_kg", "trip")',
    "clean": 'result = wdk.clean(raw, "examples/acceptance.yaml")',
    "convert_units": "converted = wdk.convert_units(mapped)",
    "convert_value": 'assert wdk.convert_value(2, "quintals") == 200',
    "detect_anomalies": 'screen = wdk.detect_anomalies(processed, methods=["iqr"])',
    "detect_duplicates": "evidence = wdk.detect_duplicates(processed)",
    "engineer": 'enriched, dictionary = wdk.engineer(processed, names=["month"], grain="trip_category")',
    "generate_synthetic": "sample = wdk.generate_synthetic(100, seed=42)",
    "geodesic": "distance_km = wdk.geodesic(0.0, 0.0, 1.0, 0.0)",
    "impute": 'filled, events = wdk.impute(pd.DataFrame({"population":[1, 3, None]}), column="population", strategy="median", minimum_group_size=2)',
    "load": 'table = wdk.load("datasets/examples/acceptance.csv")',
    "load_many": 'parts = wdk.load_many(["datasets/examples/acceptance.csv"], grain="trip_category")',
    "load_sheets": 'tables = wdk.load_sheets("examples/output/data_dictionary.xlsx")',
    "missing_profile": "missing = wdk.missing_profile(raw)",
    "normalize_text": 'assert wdk.normalize_text("  कागज  ") == "कागज"',
    "parse_date": 'assert wdk.parse_date("04/05/2026", dayfirst=True)[0] == "2026-05-04"',
    "parse_number": 'assert wdk.parse_number("1,25,000")["value"] == 125000',
    "profile": "summary = wdk.profile(raw)",
    "quality_score": "baseline = wdk.quality_score(raw)",
    "reporting_coverage": 'rates = wdk.load("datasets/public/india-state-tpd.csv")\nsummary, ledger = wdk.reporting_coverage(rates, entity="state", period="financial_year", generated="generated_tpd", outcome="collected_tpd", unit="tonne/day")\nassert summary.reporters.tolist() == [34]',
    "review_unit_scale": 'scale = wdk.review_unit_scale(processed, ["village_name"], minimum_peers=3)',
    "sensitivity": "scenarios = wdk.sensitivity(result.quality_after, draws=50)",
    "sheets": 'names = wdk.sheets("examples/output/data_dictionary.xlsx")',
    "standardize_categories": "materials = wdk.standardize_categories(mapped)",
    "standardize_columns": "canonical = wdk.standardize_columns(raw)",
    "synthetic_geo": 'with TemporaryDirectory() as tmp:\n    path = wdk.synthetic_geo(Path(tmp) / "map")',
    "validate": "checks = wdk.validate(raw)",
    "validate_geo": 'spatial = wdk.validate_geo(wdk.load("datasets/geospatial/survey.csv"), source_crs="EPSG:4326", zones="datasets/geospatial/zones.geojson")',
    "write_table": 'with TemporaryDirectory() as tmp:\n    output = wdk.write_table(processed, Path(tmp) / "records.csv")',
}


def signature(obj):
    return (
        str(inspect.signature(obj))
        .replace("pandas.core.frame.", "")
        .replace("pathlib.", "")
        .replace("wastedatakit.config.", "")
        .replace("wastedatakit.result.", "")
    )


def api():
    prelude = """from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd
import wastedatakit as wdk

raw = wdk.load("datasets/examples/acceptance.csv")
mapped = wdk.standardize_columns(raw)
result = wdk.clean(raw, "examples/acceptance.yaml")
processed = result.cleaned_data"""
    lines = [
        "# Python API",
        "These examples use the installed package with all extras, from the repository root. Run this shared setup first.",
        code(prelude),
        "## Argument conventions",
        "`data` and `df` are pandas DataFrames unless a file path is allowed in the signature. Reader options use the input section. Pipeline and top-level cleaning config accepts a Config instance, YAML path, dictionary or None. Individual stages accept a typed section from `wastedatakit.config` or its keyword fields. See [all defaults](configuration.md). Group and feature lists contain column names. Seeds are integers. Methods are strings. Missing marker maps take lists of text per status. The parser input is a scalar, the date result is an ISO string or None paired with its status and numerical results use dictionaries.",
        "Raised conditions include `DatasetLoadError` for unreadable tables, `ColumnMappingError` for ambiguous destinations, `ConfigurationError` or a Pydantic validation error for incompatible options, `InvalidUnitError` for unsupported dimensions, `SpatialValidationError` for invalid overlays, `OptionalDependencyError` for absent extras and `ExportError` for a refused output. Retain raw inputs and inspect skip reasons. Missing prerequisites can produce empty tables or unavailable assessments. See each topic for algorithm assumptions.",
        "## Package exports",
    ]
    assert set(EXAMPLES) == set(w.__all__)
    for name in w.__all__:
        obj = getattr(w, name)
        sig = signature(obj) if name != "Config" else "(**sections)"
        description = (
            (inspect.getdoc(obj) if name != "Config" else None)
            or "Typed policy. Use Config.resolve for nested overrides and Config.yaml for serialization."
        )
        lines.extend(
            [f"### {name}", code("wdk." + name + sig, "text"), description, code(EXAMPLES[name])]
        )
    for cls in [w.Pipeline, Result, w.GroupImputer, w.Detector]:
        lines.append("## " + cls.__name__ + " methods")
        for k in vars(cls):
            if k.startswith("_"):
                continue
            method = getattr(cls, k)
            if callable(method):
                lines.append(
                    "`"
                    + k
                    + signature(method)
                    + "`  \n"
                    + (
                        inspect.getdoc(method)
                        or "Fit the configured estimator on training data only. Returns the estimator."
                    )
                )
    lines += [
        "## Result fields",
        "Read `original_data` for a source copy and `cleaned_data` for the analysis table. `flagged_records` follows the current `unresolved_issues`. Review `excluded_records`, `duplicates`, `anomalies`, `audit_log`, `imputed_values`, `column_mapping`, `category_mapping`, `feature_metadata` and `validation_results`. `quality_before` and `quality_after` supply denominators. `quality_score` is optional. Save `run_metadata` and `config`. For a complete review workflow see `examples/advanced_pipeline.py`.",
        code(
            'print(result.summary())\nprint(result.explain_rule("WDK-026"))\nprint(result.explain_row("WDK-000009")["issues"])\nassert result.restore().equals(raw)'
        ),
    ]
    save("api", lines)


if __name__ == "__main__":
    catalogue()
    api()
    subprocess.run([sys.executable, "-m", "ruff", "format", "docs/api.md"], check=True)
