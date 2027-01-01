# Measured development runs

The numbered experiments use synthetic data. The public study uses agency records. Filenames identify experiment settings. See each directory's protocol for its package versions. The top-level benchmark guide defines units, eligible populations and metrics. For release analyses, rerun on the exact reviewed build and keep all failures.

## Scale records

These are individual observations from the six `scale-` directories. Each run began with seed 42. Appending duplicate observations increased the measured population by five percent. Times include allocation instrumentation. Peak MB covers Python allocations only. CSV writing was timed independently of full cleaning. These timings preceded the final source replay and geographic safeguards.

| Generated records | Measured rows | Pipeline seconds | Rows per second | Traced peak MB | CSV seconds |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 105 | 2.61 | 40.26 | 2.82 | 0.03 |
| 1,000 | 1,050 | 4.24 | 247.88 | 6.52 | 0.19 |
| 5,000 | 5,250 | 9.86 | 532.23 | 26.08 | 1.03 |
| 10,000 | 10,500 | 16.99 | 618.14 | 49.47 | 1.89 |
| 50,000 | 52,500 | 71.83 | 730.92 | 242.30 | 8.97 |
| 100,000 | 105,000 | 141.58 | 741.63 | 482.62 | 17.29 |

## Error and model evaluations

`quick/raw.csv` contains one small run of A–H. `sweep/raw.csv` contains C–E for two sizes, two seeds and five rates. The following values are the arithmetic mean of defined F1 values for each method in sweep C. Valid exceptions can recur across cells of this design. Counts below refer to appearances across trials.

| Method | Mean F1 | Valid exceptional appearances flagged out of 50 |
| --- | ---: | ---: |
| IQR | 0.7822 | 31 |
| Standard Z | 0.4405 | 2 |
| Modified Z | 0.8966 | 30 |
| Isolation Forest | 0.4692 | 42 |
| Local Outlier Factor | 0.4990 | 44 |
| DBSCAN | 0.6885 | 4 |
| Ensemble | 0.7080 | 33 |

The sweep does not select a universal algorithm. Valid unusual events can create substantial review work. Reports of imputation error should retain the associated number scored and recovery coverage. Do not pool group-specific observations with overall observations. The default WDQS decreased across the five rates for each tested size, seed and spatial setting. Its relatively small movement despite the large parameter change warrants calibration.

The raw A–H examples, especially incorrect repairs and the weak downstream comparison, are retained in the distribution. The larger matrix is reported separately below.

## Extended baseline

The 0.1.0 execution in `extended/` used 500, 1,000 and 5,000 source records, seeds 7, 42 and 101, and rates of 1%, 3%, 5%, 10% and 20% where applicable. The 8,052 rows in the raw results include overlapping summaries, not 8,052 independent replications. Scale experiment F was measured separately at six sizes.

| Experiment | What the measurements show |
| --- | --- |
| A | Pooled field-event TP 12,546, FP 887, FN 714 and TN 180,853 over 195,000 opportunities. Precision 0.9340, recall 0.9462, F1 0.9400. Mean defined-type macro F1 across nine runs was 0.8595. All 585 incorrect unit labels were missed. |
| B | Of 4,937 altered quantity positions, 1,835 were recovered, 586 incorrectly changed and 2,516 unresolved. These positions can carry multiple corruptions. |
| C | Modified-Z mean F1 was 0.8891 across the grid. It flagged 542 of 775 appearances of valid exceptional events. Ensemble mean F1 was 0.8309. |
| D | Mean imputation covered every held-out position. Its unweighted mean of overall MAEs was 52.04 kg. Group median averaged 35.77 kg where defined, with a mean recovery coverage of 72.83%. Different denominators prevent a simple accuracy ranking. |
| E | Default mean WDQS with spatial data changed from 99.87 to 97.46 across the smallest and largest rate parameters. No increases were observed within the 18 size, seed and spatial combinations. |
| G | Mean test MAE over nine runs was 17.63 kg with minimal parsing, 17.64 generic, 16.61 deterministic WDK, 16.34 WDK with KNN and 16.50 on clean predictors. This direction differs from the original small smoke run. |
| H | Mean row-review F1 was 0.9013 with all steps and 0.5542 without validation. Removing duplicate checks alone did not move this particular row-level result. |

## Post hoc label review

The 0.1.1rc1 script compares matching input positions across three policies. The new seeds, 733 and 1409, were run separately from the development seeds. Results are under `unit-review/`. Two new seeds represent additional simulation, not external validation.

| Set | Method | TP | FP | FN | Assessed / positions |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | Supported unit check | 0 | 0 | 585 | 17,550 / 19,500 |
| Development | Declare kg only | 528 | 1,893 | 57 | 17,550 / 19,500 |
| Development | Peer median | 462 | 0 | 123 | 15,516 / 19,500 |
| Additional | Supported unit check | 0 | 0 | 390 | 11,700 / 13,000 |
| Additional | Declare kg only | 354 | 1,264 | 36 | 11,700 / 13,000 |
| Additional | Peer median | 291 | 2 | 99 | 10,384 / 13,000 |

Ordinary conversion accepts valid unit names. A kg-only policy creates substantial false review work in a source accepting grams. Retrospective peer review abstains on sparse or unresolved groups. Never assume an exceptional reading has the wrong unit.

The separate `public/` evaluation uses observed agency figures. See the [external data study](../../docs/public-data.md).

## Short histories · 0.2.0.dev1

[Study design](../README.md#short-collection-histories) · [Results](short-history/summary.csv) · [Per seed](short-history/by_seed.csv) · [Protocol](short-history/protocol.json)

The [short-history analysis](../../docs/short-history.md) reports improved coverage over the eight-row rule on small tables and the sensitivity cost of more conservative flags. In the group-wide stress case no injected group-wide unit mismatch was detected. These examples have synthetic labels, including the scenario based on dimensionless patterns from agency records.
