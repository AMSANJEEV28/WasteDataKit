# Missing data

Profile the source with `wdk.missing_profile(data)` before cleaning. Inspect `columns`, `rows`, `groups`, `cooccurrence`, `statuses` and `mask`. Longest runs in this profile follow input order. Sort by a verified time key before describing a temporal gap.

Blank and configured missing tokens, unknown, structurally inapplicable, below-limit and uncollected statuses are separate. Zero stays present. In recognised identifier fields non-empty literal codes such as NA survive. A source status column ending in `_status_raw` explains converted markers. Observed completeness excludes structural cells and estimates are counted separately.

```yaml
missing:
  fields:
    waste_collected_kg: group_median
  group_by: [facility_id]
  minimum_group_size: 5
  max_gap: 2
  targets: [collection_cost]
```

| Policy | Appropriate use |
| --- | --- |
| flag | Default. Keep gaps and investigate. |
| constant | Specify a pre-agreed value explicitly. |
| mean, median, mode, group_mean, group_median | Estimate within groups with sufficient support. |
| ffill, bfill, linear, time | Use unique ISO times and bounded gaps. Linear depends on position. Time uses elapsed spacing. |
| knn, iterative, regression | Use the ML extra and relevant numerical predictors. Inspect estimates and support counts. |

The pipeline adds available village, material and grain boundaries. Missing group keys do not trigger a global fallback. Coordinates, identifiers and declared targets are protected. Specify predictors available at prediction time. Inspect `result.imputed_values` and the change indicators.

Batch estimation can see later observations. Use `forecasting: true` only with past forward fill or a predetermined constant. For learned methods use `GroupImputer.fit(train)` then `transform(test)` within each split, providing the grouping keys explicitly. Never use the test set to fit statistics.
