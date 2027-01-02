# Python API

These examples use the installed package with all extras, from the repository root. Run this shared setup first.

```python
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd
import wastedatakit as wdk

raw = wdk.load("datasets/examples/acceptance.csv")
mapped = wdk.standardize_columns(raw)
result = wdk.clean(raw, "examples/acceptance.yaml")
processed = result.cleaned_data
```

## Argument conventions

`data` and `df` are pandas DataFrames unless a file path is allowed in the signature. Reader options use the input section. Pipeline and top-level cleaning config accepts a Config instance, YAML path, dictionary or None. Individual stages accept a typed section from `wastedatakit.config` or its keyword fields. See [all defaults](configuration.md). Group and feature lists contain column names. Seeds are integers. Methods are strings. Missing marker maps take lists of text per status. The parser input is a scalar, the date result is an ISO string or None paired with its status and numerical results use dictionaries.

Raised conditions include `DatasetLoadError` for unreadable tables, `ColumnMappingError` for ambiguous destinations, `ConfigurationError` or a Pydantic validation error for incompatible options, `InvalidUnitError` for unsupported dimensions, `SpatialValidationError` for invalid overlays, `OptionalDependencyError` for absent extras and `ExportError` for a refused output. Retain raw inputs and inspect skip reasons. Missing prerequisites can produce empty tables or unavailable assessments. See each topic for algorithm assumptions.

## Package exports

### Config

```text
wdk.Config(**sections)
```

Typed policy. Use Config.resolve for nested overrides and Config.yaml for serialization.

```python
cfg = wdk.Config.resolve("examples/acceptance.yaml")
```

### Detector

```text
wdk.Detector(method: str = 'isolation_forest', config: Anomaly | None = None, seed: int = 42)
```

Fitted Isolation Forest or novelty LOF. Use score only on new data for novelty LOF.

```python
model = wdk.Detector().fit([[1.0], [2.0], [3.0], [4.0]])
scores = model.score([[9.0]])
```

### GroupImputer

```text
wdk.GroupImputer(column: str, strategy: str = 'median', group_by=None, predictors=None, minimum_group_size: int = 5, constant=None, seed: int = 42, targets=None)
```

Train-only statistics or multivariate models, with no cross-group fallback.

```python
model = wdk.GroupImputer("population", minimum_group_size=2)
model.fit(pd.DataFrame({"population": [1, 3]}))
filled = model.transform(pd.DataFrame({"population": [None]}))
```

### Pipeline

```text
wdk.Pipeline(config=None, random_state: int | None = None, preserve_original: bool = True, **options)
```

Configure enabled stages fluently, then run against a preserved source.

```python
pipeline = wdk.Pipeline.from_yaml("examples/acceptance.yaml")
result = pipeline.run(raw)
```

### aggregate_opz

```text
wdk.aggregate_opz(data: DataFrame, mass: str, grain: str, by: str = 'assigned_opz_id') -> DataFrame
```

Aggregate an explicitly declared grain and kg field with review counts.

```python
totals = wdk.aggregate_opz(
    pd.DataFrame({"assigned_opz_id": ["A"], "quantity_kg": [12]}), "quantity_kg", "trip"
)
```

### clean

```text
wdk.clean(data: DataFrame | str | Path, config=None, **options) -> Result
```

Run the full configured pipeline from the source.

```python
result = wdk.clean(raw, "examples/acceptance.yaml")
```

### convert_units

```text
wdk.convert_units(data: DataFrame, quantity: str = 'waste_quantity', unit: str = 'quantity_unit', target: str = 'kg', config: Units | None = None, general: General | None = None, dates: Dates | None = None, **opts) -> DataFrame
```

Convert supported mass values, normalise volume separately and retain raw pairs.

```python
converted = wdk.convert_units(mapped)
```

### convert_value

```text
wdk.convert_value(value: float, unit: str, target: str = 'kg', **kwargs) -> float
```

Convert compatible dimensions or raise InvalidUnitError.

```python
assert wdk.convert_value(2, "quintals") == 200
```

### detect_anomalies

```text
wdk.detect_anomalies(data: DataFrame, column: str = 'waste_quantity', methods=None, group_by=None, seed: int = 42, config: Anomaly | None = None, **options) -> DataFrame
```

Screen within groups. Missing features and degenerate groups abstain explicitly.

```python
screen = wdk.detect_anomalies(processed, methods=["iqr"])
```

### detect_duplicates

```text
wdk.detect_duplicates(data: DataFrame, config: Duplicates | None = None, *, source_crs: str | None = None, **opts) -> DataFrame
```

Return one row per member and evidence group. Near matching requires blocking.

```python
evidence = wdk.detect_duplicates(processed)
```

### engineer

```text
wdk.engineer(data: DataFrame, config: Features | None = None, grain: str = 'unspecified', **opts) -> tuple[DataFrame, DataFrame]
```

Return a new frame and dictionary. Missing prerequisites produce a reason.

```python
enriched, dictionary = wdk.engineer(processed, names=["month"], grain="trip_category")
```

### generate_synthetic

```text
wdk.generate_synthetic(n_records: int = 1000, n_villages: int = 10, seed: int = 42, missing_rate: float | None = None, duplicate_rate: float | None = None, anomaly_rate: float | None = None, rates: dict | None = None, start: str = '2025-01-01', end: str | None = None, categories: list | None = None, households: int = 180, coverage: float = 0.85, kg_per_capita: float = 0.36, capacity: float = 250.0, spatial: bool = True, operational: bool = True, grain: str = 'village_day_category', exception_rate: float = 0.01) -> wastedatakit.synthetic.Synthetic
```

Generate coherent material-specific daily masses and controlled errors.

```python
sample = wdk.generate_synthetic(100, seed=42)
```

### geodesic

```text
wdk.geodesic(lon1, lat1, lon2, lat2)
```

WGS84 ellipsoidal straight-line distance in km, longitude first.

```python
distance_km = wdk.geodesic(0.0, 0.0, 1.0, 0.0)
```

### impute

```text
wdk.impute(data: DataFrame, config: Missing | None = None, seed: int = 42, **opts) -> tuple[DataFrame, DataFrame]
```

Fill eligible gaps only. Interpolation requires unique ordered periods.

```python
filled, events = wdk.impute(
    pd.DataFrame({"population": [1, 3, None]}),
    column="population",
    strategy="median",
    minimum_group_size=2,
)
```

### load

```text
wdk.load(source: str | Path | DataFrame, **options) -> DataFrame
```

Read a local table without numeric ID inference. Reader diagnostics live in attrs['wdk'].

```python
table = wdk.load("datasets/examples/acceptance.csv")
```

### load_many

```text
wdk.load_many(paths: list[str | Path], grain: str, **options) -> DataFrame
```

Append ordered CSV/TSV extracts of the same declared grain and exact schema.

Supply a non-empty list of local files and one verified observation grain.
Reader options apply to all files. Missing grain, inconsistent headers and
conflicting grain declarations raise SchemaConflictError. Aggregate size
limits apply before loading. The original row ranges are stored in attrs.

```python
parts = wdk.load_many(["datasets/examples/acceptance.csv"], grain="trip_category")
```

### load_sheets

```text
wdk.load_sheets(path: str | Path, **opts) -> dict[str, DataFrame]
```

Read each sheet independently to avoid combining observation grains.

```python
tables = wdk.load_sheets("examples/output/data_dictionary.xlsx")
```

### missing_profile

```text
wdk.missing_profile(data: DataFrame, markers=None, groups=None) -> dict
```

Describe missingness, runs in input order and co-occurrence.

```python
missing = wdk.missing_profile(raw)
```

### normalize_text

```text
wdk.normalize_text(value, case: str | None = None, punctuation: bool = False, compatibility: bool = False)
```

Normalise visible strings while preserving scripts and nonstrings.

```python
assert wdk.normalize_text("  कागज  ") == "कागज"
```

### parse_date

```text
wdk.parse_date(v, dayfirst: bool | None = None, excel_serial: bool = False, timezone: str | None = None, time_only: bool = False) -> tuple
```

Return ISO value and diagnostic. Leave invalid or ambiguous values unresolved.

```python
assert wdk.parse_date("04/05/2026", dayfirst=True)[0] == "2026-05-04"
```

### parse_number

```text
wdk.parse_number(value, decimal: str = '.', thousands: str = ',') -> dict
```

Return value, status, unit and currency. Percentages remain percentage points.

```python
assert wdk.parse_number("1,25,000")["value"] == 125000
```

### profile

```text
wdk.profile(df: DataFrame, markers: dict | None = None) -> dict
```

Compute column statistics without coercing source observations.

```python
summary = wdk.profile(raw)
```

### quality_score

```text
wdk.quality_score(data: DataFrame, config=None) -> dict
```

Evaluate canonical checks and report dimensions for the input population.

```python
baseline = wdk.quality_score(raw)
```

### reporting_coverage

```text
wdk.reporting_coverage(data: DataFrame, *, entity: str, period: str, generated: str, outcome: str, unit: str, general: General | None = None) -> tuple[DataFrame, DataFrame]
```

Compare two denominators for a single outcome. Return a summary and row ledger.

Supply a wide table with a unique entity and period per row. Identify generation
and one outcome by their column names and declare their shared unit as kg/day,
tonne/day, kg/period or tonne/period. The optional General policy sets number
separators and missing markers. Bare nonnegative measurements are eligible.
Generation must be positive. Imputed cells with WDK indicators are withheld.
A ratio using all rows is reported only when every row has valid generation.
No missing outcome is filled. Ratios can exceed 100%. See the reporting coverage
guide for assumptions, exclusion reasons and the treatment of absent entities.

Raises ConfigurationError on ambiguous columns, duplicate keys or missing IDs,
InvalidUnitError on incompatible declarations and ValueError on numeric overflow.

```python
rates = wdk.load("datasets/public/india-state-tpd.csv")
summary, ledger = wdk.reporting_coverage(
    rates,
    entity="state",
    period="financial_year",
    generated="generated_tpd",
    outcome="collected_tpd",
    unit="tonne/day",
)
assert summary.reporters.tolist() == [34]
```

### review_unit_scale

```text
wdk.review_unit_scale(data: DataFrame, group_by: list[str], minimum_peers: int = 8, factor: float = 1000.0, tolerance: float = 2.0, *, event_keys: list[str] | None = None, sparse_minimum_peers: int | None = None) -> DataFrame
```

Append retrospective mass comparisons to a copy of convert_units output.

Declare comparable groups in group_by. The reference excludes the target.
With event_keys, identical measurements of one event count once per group.
A missing key or conflicting masses with one key prevent comparison.
With sparse_minimum_peers (at least four, below minimum_peers), also test
smaller groups of distinct events. Their median bounds reflect omission of
any one other event. A ratio interval wholly within factor or its inverse
up to the tolerance multiplier prompts review. Crossing a limit abstains.

Returns peer count, median kg, ratio, status and optional median bounds.
Raises ConfigurationError for unsafe settings or output collisions. This
never replaces readings. Keep retrospective evidence out of forecasting.

```python
scale = wdk.review_unit_scale(processed, ["village_name"], minimum_peers=3)
```

### sensitivity

```text
wdk.sensitivity(quality: dict, draws: int = 500, seed: int = 42, alpha=None, custom: dict | None = None, perturbation: float = 0.2, bands=None) -> dict
```

Compare weights. Dirichlet draws quantify weight sensitivity, not measurement error.

```python
scenarios = wdk.sensitivity(result.quality_after, draws=50)
```

### sheets

```text
wdk.sheets(path: str | Path, archive_mb: int = 200) -> list[str]
```

List workbook sheet names without evaluating cell formulas.

```python
names = wdk.sheets("examples/output/data_dictionary.xlsx")
```

### standardize_categories

```text
wdk.standardize_categories(data: DataFrame, column: str = 'waste_category', taxonomy: str = 'default', config: Categories | None = None, **opts) -> DataFrame
```

Append dictionary results and advisory suggestions. Never replace raw descriptions.

```python
materials = wdk.standardize_categories(mapped)
```

### standardize_columns

```text
wdk.standardize_columns(data: DataFrame, config: Columns | None = None, **options) -> DataFrame
```

Rename exact and confirmed sources, retaining competing values.

```python
canonical = wdk.standardize_columns(raw)
```

### synthetic_geo

```text
wdk.synthetic_geo(directory: str | Path) -> Path
```

Write fictional polygons, facilities and survey points as WGS84 GeoJSON.

```python
with TemporaryDirectory() as tmp:
    path = wdk.synthetic_geo(Path(tmp) / "map")
```

### validate

```text
wdk.validate(data: DataFrame | str | Path, config=None, rules=(), **options) -> wastedatakit.validation.base.ValidationResult
```

Evaluate available rules after safe parsing, with explicit skipped checks.

```python
checks = wdk.validate(raw)
```

### validate_geo

```text
wdk.validate_geo(data: DataFrame, latitude: str = 'latitude', longitude: str = 'longitude', source_crs=None, boundary=None, zones=None, tolerance_m: float = 0, include_boundary: bool = True, precision: int | None = None, zone_column: str = 'opz_id') -> wastedatakit.geo.SpatialResult
```

Classify local points against optional polygons without replacing assignments.

```python
spatial = wdk.validate_geo(
    wdk.load("datasets/geospatial/survey.csv"),
    source_crs="EPSG:4326",
    zones="datasets/geospatial/zones.geojson",
)
```

### write_table

```text
wdk.write_table(df: DataFrame, path: str | Path, raw: bool = False, overwrite: bool = False) -> Path
```

Export a table. CSV/XLSX default to protected cells. Existing files are refused.

```python
with TemporaryDirectory() as tmp:
    output = wdk.write_table(processed, Path(tmp) / "records.csv")
```

## Pipeline methods

`from_yaml(path: str | Path, **kwargs) -> 'Pipeline'`  
Read a local YAML policy and merge explicit section overrides.

`standardize_columns(self, **opts) -> 'Pipeline'`  
Enable exact column matching with optional mapping overrides.

`normalize_text(self, **opts) -> 'Pipeline'`  
Enable script-preserving normalisation for recognised text fields.

`standardize_categories(self, **opts) -> 'Pipeline'`  
Enable dictionary matches and fuzzy suggestions.

`convert_units(self, target='kg', **opts) -> 'Pipeline'`  
Enable guarded mass and volume normalisation.

`validate_dates(self, **opts) -> 'Pipeline'`  
Enable calendar parsing and contextual temporal checks.

`detect_duplicates(self, **opts) -> 'Pipeline'`  
Configure candidate linkage, retaining records by default.

`handle_missing(self, **opts) -> 'Pipeline'`  
Configure optional per-field estimation and grouping.

`detect_outliers(self, method=None, **opts) -> 'Pipeline'`  
Enable statistical or machine learning review flags.

`validate_domain_rules(self, **opts) -> 'Pipeline'`  
Enable conditional checks with project-specific parameters.

`calculate_quality(self, **opts) -> 'Pipeline'`  
Enable measured quality dimensions and the exploratory score.

`register(self, rule: wastedatakit.validation.base.Rule) -> 'Pipeline'`  
Register a trusted Python rule for this pipeline.

`run(self, data: DataFrame | str | Path, **overrides) -> Result`  
Evaluate from a source snapshot, applying validated section overrides.

## Result methods

`restore(self) -> DataFrame`  
Recover the original table in source row order.

`summary(self) -> dict`  
Return row counts, open findings and the processed score.

`compare(self) -> dict`  
Compare measured quality and flag changes to population or dimensions.

`explain_row(self, row_id: str) -> dict`  
Look up events, open issues and retained data by internal row ID.

`explain_rule(self, rule_id: str) -> dict`  
Return the rule definition and execution counts by ID.

`export_csv(self, path: str | Path, **opts) -> Path`  
Save the current table with spreadsheet text protection by default.

`export_excel(self, path: str | Path, **opts) -> Path`  
Save the current table to an XLSX workbook.

`export(self, directory: str | Path, **opts) -> Path`  
Create a manifested evidence directory, omitting inapplicable tables.

`export_report(self, path: str | Path, **opts) -> Path`  
Render the offline HTML or paged PDF selected by suffix.

`export_audit(self, path: str | Path, redact=True) -> Path`  
Save a JSON or tabular event log with optional value redaction.

`export_bundle(self, path: str | Path, **opts) -> Path`  
Create a ZIP containing the evidence directory.

## GroupImputer methods

`fit(self, data: DataFrame)`  
Fit the configured estimator on training data only. Returns the estimator.

`transform(self, data: DataFrame) -> DataFrame`  
Fit the configured estimator on training data only. Returns the estimator.

## Detector methods

`fit(self, x)`  
Fit the configured estimator on training data only. Returns the estimator.

`score(self, x)`  
Higher positive values are more unusual. These are not probabilities.

## Result fields

Read `original_data` for a source copy and `cleaned_data` for the analysis table. `flagged_records` follows the current `unresolved_issues`. Review `excluded_records`, `duplicates`, `anomalies`, `audit_log`, `imputed_values`, `column_mapping`, `category_mapping`, `feature_metadata` and `validation_results`. `quality_before` and `quality_after` supply denominators. `quality_score` is optional. Save `run_metadata` and `config`. For a complete review workflow see `examples/advanced_pipeline.py`.

```python
print(result.summary())
print(result.explain_rule("WDK-026"))
print(result.explain_row("WDK-000009")["issues"])
assert result.restore().equals(raw)
```
