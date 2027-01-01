# Questions and evidence plan

| Question | Observable outcome | Evidence still required |
| --- | --- | --- |
| RQ1. Which waste-specific errors are detected and safely resolved? | A, B and H. Event, row and duplicate-group precision and recall, false corrections and abstention. | Independently adjudicated source records, acceptable alternatives and blinded disagreements. |
| RQ2. Which anomaly screens distinguish erroneous measurements from rare but legitimate collections? | C. Per-method coverage, F1, review load and flags on valid extremes. | Event logs and independent field review across seasons and villages. |
| RQ3. Does a multidimensional score track meaningful quality changes? | E. Score, coverage, denominator changes, rank reversals and sensitivity to weight choices. | Expert judgements and external calibration across comparable datasets. |
| RQ4. Can different analysts reproduce the same decisions? | Replay identical sources with a saved policy. Count discrepancies in values, skips, issued flags and lineage. | Independent installations, multiple operating systems and a user study. |
| RQ5. Does preprocessing improve downstream utility? | G. Common temporal holdout and model, measured MAE, bias and RMSE. Compare spatial assignments on the fictional grid. | Site-held-out forecasting and a separately verified spatial outcome. |

Predefine the analysis population and metrics before testing real records. A null or negative finding should remain in the report. Protect household data and obtain applicable permissions before field evaluation.

## What the public studies address

The [coverage analysis](../docs/reporting-coverage.md) isolates the denominator choice behind a reported ratio (RQ3 and RQ4). It does not validate the composite quality score. The [dated declarations](../docs/instruments.md) and [short histories](../docs/short-history.md) identify counterexamples to rules based only on unit compatibility or only on relative magnitudes (RQ1 and RQ2). The [New York holdouts](../docs/public-data.md) show which dates and districts are compared, while the effect of cleaning alone remains open (RQ5).
