# Synthetic data

`wdk.generate_synthetic(1000, n_villages=10, seed=42)` returns an object with `clean`, `corrupted`, `ground_truth`, `config` and `metadata`. Its `export` method writes five files. Generate separate fictional map layers with `wdk.synthetic_geo`. No site in either generator is an actual survey location.

Choose village-day-category or trip-category rows. Set household level, coverage, kg per person, dates, categories, capacity and optional operational or spatial columns. Repeated rows can share denominators. Never add population across category rows. The simulator supplies artificial temporal and village variation. It does not estimate a local population distribution.

| Injection | Default fraction |
| --- | ---: |
| Missing, unit representation, extra whitespace | 0.10 each |
| Duplicates, logical inconsistencies | 0.05 each |
| Category spelling | 0.08 |
| Wrong unit label, measurement outlier | 0.03 each |
| Coordinate error, date error | 0.02 each |
| Mixed case | 0.15 |
| Column header variation | 0 |

Use `rates` with the keys listed in the saved YAML. Individual `missing_rate`, `duplicate_rate` and `anomaly_rate` arguments override those keys. Realised counts may differ due to rounding, eligibility and overlapping changes. The generator appends duplicates. A representation change preserves mass. A wrong label can change implied mass while remaining syntactically valid.

The ordered ledger stores source IDs, zero-based positions in the corrupted table, original and injected values, the intended response and seed. Preserve row order. Distinguish valid exceptional indices in metadata from injected errors. Keep all reference labels out of preprocessing.
