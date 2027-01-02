# Configuration

See [dated weighing records](instruments.md) for the optional source register and [short histories](short-history.md) for comparison groups.

Use `wdk config init` to create a template. Package defaults are merged with a local YAML file, then explicit Python section arguments, then run or interface overrides. Dictionaries merge recursively and lists replace earlier lists. Use only the relevant sections in a project policy.

Paths in local YAML are interpreted relative to the working directory. Inline dictionaries and uploaded geometry are used in the web workspace. Unknown keys, incompatible thresholds and nonpositive weight totals are rejected. Loader settings affect a file at import time. Re-import after changing them. Avoid row decisions in templates for new sources.

## Complete defaults

```yaml
general:
  random_seed: 42
  observation_grain: unspecified
  preserve_original: true
  name: Waste management analysis
  title_case: false
  normalize_text: true
  numerical: true
  decimal: .
  thousands: ','
  markers:
    missing:
    - ''
    - N/A
    - 'NULL'
    - Not Available
    - Not provided
    - Missing
    - --
    - NA
    - NaN
    unknown:
    - Unknown
    not_applicable:
    - Not applicable
    not_collected:
    - Not collected
    below_limit:
    - Below measurement limit
input:
  encoding: auto
  fallback: null
  delimiter: auto
  header_row: 0
  sheet: 0
  recover: false
  max_mb: 100
  archive_mb: 200
  chunksize: null
columns:
  auto_detect: true
  fuzzy_matching: true
  fuzzy_review_threshold: 80.0
  fuzzy_high_threshold: 95.0
  aliases: {}
  mapping: {}
  exclude: []
  coalesce: {}
  header_units: {}
categories:
  enabled: true
  taxonomy: default
  custom: {}
  aliases: {}
  rejected: []
  column: waste_category
  phrase_matching: true
  fuzzy_threshold: 78.0
units:
  enabled: true
  quantity: waste_quantity
  unit: quantity_unit
  target_mass_unit: kg
  target_volume_unit: liter
  default_unit: null
  allowed_source_units: []
  instrument_register: null
  scale_group_by: []
  scale_minimum_peers: 8
  scale_event_keys: []
  scale_sparse_minimum_peers: null
  scale_factor: 1000.0
  scale_tolerance: 2.0
  conflict_action: flag
  allow_density_conversion: false
  density: null
  density_source: null
  uncertainty: null
  factors_kg: {}
  ton: null
  gallon: null
dates:
  enabled: true
  dayfirst: null
  reference_date: null
  excel_serial: false
  timezone: null
  period_column: null
  period_kind: month
  year_start_month: 1
  check_period_gaps: false
  interval_days: null
  group_by: []
missing:
  strategy: flag
  fields: {}
  group_by: []
  predictors: []
  column: null
  minimum_group_size: 5
  max_gap: 3
  constant: null
  time_column: collection_date
  forecasting: false
  targets: []
duplicates:
  enabled: true
  mode: semantic
  action: flag
  keys: []
  fields: []
  block_by: []
  tolerance: 0.01
  similarity: 90.0
  max_block: 150
  seconds: 3600.0
  metres: 50.0
anomaly:
  enabled: false
  methods:
  - iqr
  - modified_zscore
  column: waste_quantity
  features: []
  group_by: []
  minimum_group_size: 8
  iqr_multiplier: 1.5
  z_threshold: 3.5
  minimum: null
  maximum: null
  vote: 0.5
  estimators: 100
  max_samples: auto
  contamination: auto
  neighbours: 20
  metric: euclidean
  scale: true
  eps: 0.5
  min_samples: 5
validation:
  enabled: true
  disabled: []
  required: []
  material_balance_tolerance_kg: 0.1
  composition_tolerance_percent: 1.0
  cost_tolerance: 0.01
  max_speed: null
  max_people_per_household: null
  max_daily_generation: null
  composition: []
  masses: []
  costs: []
  matched_balance: false
  matched_revenue: false
  exclusive_households: false
  admin_parents: {}
  stream_materials: {}
  zero_review: false
  require_basis: false
  reporting_key: []
geo:
  enabled: true
  source_crs: null
  boundary: null
  zones: null
  tolerance_m: 0.0
  include_boundary: true
  precision: null
features:
  enabled: false
  names: []
  group_by: []
  days: null
  denominators: {}
  rename: {}
  seasons: {}
  accessibility: {}
  window: 3
  time_column: collection_date
  series: waste_collected_kg
quality:
  enabled: true
  weights:
    completeness: 0.25
    validity: 0.2
    consistency: 0.2
    uniqueness: 0.15
    standardisation: 0.1
    geospatial_validity: 0.1
  bands:
    '90': High measured quality
    '75': Generally good
    '60': Review recommended
    '40': Substantial issues
    '0': Extensive review required
report:
  html: true
  pdf: true
  include_charts: true
  include_sensitive_values: false
export:
  csv: true
  excel: true
  json_data: true
  include_audit_log: true
decision_source_sha256: null
decisions: []
```

## Project policy used for the ten-row example

```yaml
general:
  name: Ten-row acceptance fixture
  title_case: true
  observation_grain: trip_category
dates:
  dayfirst: true
anomaly:
  enabled: true
  methods: [threshold, iqr]
  maximum: 5000
  group_by: [waste_category_standardized]
  minimum_group_size: 8
```
