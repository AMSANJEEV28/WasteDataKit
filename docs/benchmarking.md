# Synthetic evaluation protocol

The runner in `wastedatakit.benchmarks` implements eight experiments with one shared configuration interface. Run commands in the source repository with the analysis, reporting and ML extras installed. Use a fresh directory for every run.

```bash
wdk benchmark --config benchmarks/quick.yaml --output outputs/quick
wdk benchmark --config benchmarks/sweep.yaml --output outputs/sweep
wdk benchmark --config benchmarks/scale.yaml --output outputs/scale
python benchmarks/run_benchmarks.py --config benchmarks/protocol.yaml --output outputs/extended
```

The first is a smoke test. The second sweeps five corruption levels at two sizes and seeds. The third traces Python memory at six sizes and can take several minutes. The last protocol was run for all nine combinations of size and seed using the 0.1.0 baseline. Use `protocol.json` for the environment and exact settings, `raw.csv` for individual observations and `means.csv` for descriptive summaries. Do not average all columns or scopes together. In particular, a seed average is not a new random seed. Figures use a separate directory.

## A · Detection

Generate a clean table and an ordered ledger. The input to cleaning is only the corrupted table. For non-duplicate events, define a trial as an error type paired with an original row position. Each simulated type has a known affected measurement or representation. Appended duplicates are evaluated separately by source record ID.

| Event | Evidence in the benchmark |
| --- | --- |
| Coordinate, logical, date | WDK-056/057, WDK-019/022 and WDK-026 respectively |
| Spelling, missing, anomaly | WDK-011/012, MISSING, contextual IQR flag |
| Whitespace, case | Village text event and uppercase material observation |
| Unit representation, incorrect label | Successful conversion from g, or a conflict or unsupported label respectively |

The upper-case proxy is specific to the simulator's vocabulary. Safe representations count as events here. A field event is not an independently adjudicated material error. Column renaming is outside these ten events. A row trial is the union of measured events per original position. Group trials compare candidate member keys to keys with injected duplicate copies.

Precision is TP divided by TP + FP. Recall is TP divided by TP + FN. F1 is 2TP divided by 2TP + FP + FN. Undefined denominators are left blank. Micro pools event pairs and macro averages defined per-type F1 scores. FPR and FNR use truth-negative and truth-positive denominators. Review burden is predicted positives divided by the evaluation population. Non-flags, including abstentions, are counted as no detection. Read anomaly coverage separately.

## B · Correction

Compare each altered source cell with its clean reference, counting each position once per output field despite overlapping injections. Text attempts require a changed, non-null output. Quantity attempts require a non-kg reported unit and a numeric mass. Mass equality uses a relative tolerance of 1e-9 with NumPy's default absolute tolerance. Report correct, incorrect, unresolved and changes outside labelled events. Accuracy uses attempts, coverage uses eligible altered cells and recovery uses all altered cells. Syntactically valid mislabelling can fool a deterministic converter.

## C · Anomalies

Use separate tables containing anomalous measurements and valid exceptions. Within material compare IQR, Z-score, modified Z, Isolation Forest, LOF, DBSCAN and a vote of the methods able to execute. Record the realised anomaly fraction, assessment coverage and exceptional observations flagged. Repeated seeds across rates can reuse underlying observations. Point estimates across these runs are descriptive.

## D · Missing values

Hide a known mass at random, in a contiguous block after village/date sorting or among the largest values. Compare global mean and median, grouped median, within-series linear interpolation, KNN and iterative estimation. The group methods respect village and material. Only finite recovered values enter the errors. Report recovery coverage, mean absolute error, square root of mean squared error and mean signed estimate minus reference. Scales are kg. Compare overall and within groups separately. Runtime is repeated on group rows. This is retrospective reconstruction.

## E · Weight sensitivity

Use the same proposed corruption fraction per event family. Overlap, integer rounding and availability affect the realised combined rate. Compute WDQS with and without spatial inputs, named scenarios, one-weight perturbations and Dirichlet draws. Compare within a seed, size and spatial setting. Report reversals and weak responses. A metric that stays near 100 under severe corruption deserves scrutiny.

## F · Scale

Generate input before timing. Profile the source, map columns, classify material, convert units, run the full default pipeline and write protected CSV as separate operations on the same source. Times are elapsed seconds. The peak is traced Python allocations in decimal MB. Total resident memory and some native allocations are outside this measurement. Instrumentation slows the run. Stage times are not additive.

## G · Downstream prediction

Forecast the next observed material mass per village and category with Ridge regression. Set a cutoff at the date three quarters of the way through the ordered distinct dates. Require the training target date to precede it and the test predictor date to meet or follow it. Discard rows without a following observation. Test positions are identical across variants. The simulator supplies reference outcomes to the evaluator. No future target or error ledger is used as a predictor.

Use current population, households served, current quantity and category. The minimal variant leaves units mixed and uses a constant for missing transformed values. The generic variant uses median filling. The deterministic variant standardises mass and category before median filling. The ML variant uses KNN. The clean reference is a comparator. Fit scaling, dummy vocabulary, imputation and Ridge using the training rows. Only one model family and temporal split are implemented.

## H · Ablation

Disable categories, units, validation, contextual anomalies, duplicates or geography one at a time. Compare row flags with ledger positions requiring review and record score and issue counts. Removing an upstream step can make a dependent step unavailable. A lower issue count alone cannot establish improvement.

## Interpretation

See the repository verification report for measured results. No experiment here establishes performance on genuine municipal records. Do not treat correlated repetitions as independent samples. Retain the raw protocol for negative and inconclusive results, too.

## Public agency study

For the separate analysis of two public registers use `python benchmarks/public_records.py --output outputs/public-study`. The input hashes are pinned. The [design and results](public-data.md) describe rate conversion, the incomplete month, withheld boroughs and time ordering. External source values never enter the synthetic experiments. The study estimates workflow compatibility and example forecast error, with no direct estimate of field cleaning accuracy.

## Unit labels after the baseline

Reproduce the follow-up with `python benchmarks/unit_review.py --output outputs/unit-review`. The comparison fixes the factor at 1,000 and tolerance at two, with eight other peers per village and standardised material. It includes all original positions in the detection denominator, omits injected copies and never passes the ledger to conversion or review. Only the four columns needed by the detector enter it. The label ledger is joined afterwards. Review signals include unknown outcomes as non-flags in recall. Precision is undefined if no flags exist. The declared-kg experiment deliberately tests an overly restrictive data contract in a mixed-unit dataset. Do not copy that policy into a project without evidence.

## Short collection histories

Use `python benchmarks/short_history.py --output outputs/short-history` for a paired comparison of row counts, event counts and median stability. It includes clean controls, small legitimate loads, copied slips, group-wide changes and ratios from a frozen public series. Labels are synthetic throughout. The [worked example](short-history.md) explains the measurements and the cases where the method fails. The repository's `benchmarks/README.md` specifies every scenario.
