"""Compare contextual screening methods on fictional material quantities."""

import wastedatakit as wdk

data = wdk.generate_synthetic(500, seed=7).corrupted
d = wdk.clean(data).cleaned_data
out = wdk.detect_anomalies(
    d,
    methods=["iqr", "modified_zscore", "isolation_forest", "lof", "dbscan"],
    group_by=["waste_category_standardized"],
)
print(out[["executed", "votes", "consensus", "flagged", "skipped"]].head())
assert len(out) == len(data)
