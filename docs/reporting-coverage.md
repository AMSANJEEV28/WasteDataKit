# How the reporting population changes a waste indicator

When some jurisdictions report generation but give no single value for collection, what changes if the denominator still includes them? This worked study isolates that choice. The numbers are diagnostic calculations on a published table. Consult the original publication for official totals.

## Evidence

The Indian Ministry of Environment, Forest and Climate Change supplied an annexure to [Rajya Sabha Unstarred Question 358](https://sansad.in/getFile/annex/267/AU358_HZOAc7.pdf?source=pqars) on 6 February 2025. See pages 3–4, including the 2021–22 generation, collection and processing columns. The [source transcription and checksums](https://github.com/AMSANJEEV28/WasteDataKit/tree/main/datasets/public) preserve the entries for 36 states and union territories. The published total is held out of the jurisdiction rows.

Each of the 108 observations refers to one jurisdiction, fiscal year and measurement basis. The unit is tonnes per day. The program converts the mass component to kilograms while keeping the daily denominator explicit. It compares interpreted magnitudes with a second calculation directly from the source strings. The equality check cannot detect a transcription error shared by both calculations.

Of the 108 entries, 105 contain a single numeric rate. Bihar records “Not provided” for collection and processing. Kerala's collection cell reads “1,283 and 1,048 decentralized processing”. Keep the complete text. Neither selecting one number nor adding them is justified by the cell alone.

## Hold one quantity fixed

For each outcome, sum the usable rates. First divide that sum by generation for exactly those jurisdictions with a usable outcome and generation. Next divide the **same sum** by all reported generation. Multiply each quotient by 100. These are ratios of sums. A simple average of jurisdiction percentages would answer a different question.

| Outcome | Reporters | Numerator (t/day) | Matched generation (t/day) | Matched ratio | Ratio using all generation | Gap (percentage points) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Collection | 34 of 36 | 155,166 | 161,892 | 95.85% | 91.09% | 4.75 |
| Processing | 35 of 36 | 91,511 | 165,364 | 55.34% | 53.72% | 1.62 |

All 36 jurisdictions together report generation of 170,339 t/day. Gaps use unrounded ratios. The mixed-population calculation shows how the denominator alone moves the result. It leaves missing observations unresolved. A matched calculation describes only the reporting subset, which may differ systematically from the rest.

The published collection total is 156,449 t/day. It exceeds the sum of unambiguous entries by 1,283 t/day. This matches one number in the qualified cell, but cannot establish the publisher's treatment of that cell. The published processing total is 91,511 t/day. Do not use this exercise to infer missing rates or rank jurisdictions.

## Reproduce offline

Install the project with its development extras, then run from the repository root and choose a fresh output directory.

```bash
python benchmarks/reporting_coverage.py --output outputs/coverage
python scripts/coverage_figure.py --summary outputs/coverage/summary.csv --output outputs/coverage/figure.png
python scripts/check_paper.py --replay
```

Review [the script](https://github.com/AMSANJEEV28/WasteDataKit/blob/main/benchmarks/reporting_coverage.py) and [the four evidence files](https://github.com/AMSANJEEV28/WasteDataKit/tree/main/benchmarks/results/reporting-coverage). Start with `unresolved.csv`, trace to `rates.csv`, then inspect `summary.csv` and the exact policy and fingerprints in `protocol.json`. The final command runs this analysis and three others in temporary directories. See also [the New York forecasting experiment](public-data.md).
