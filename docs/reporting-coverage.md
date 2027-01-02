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

## Compare a different reporting table

Prepare one row per reporting area and period, with separate generation and outcome columns. Use original, bare numbers in one common unit. Check the reporting boundary, eliminate overlaps and hold out agency totals. The function cannot discover an area that is missing from the input entirely. It can only count rows supplied. Join an expected area list beforehand if coverage of absent areas matters.

```python
import wastedatakit as wdk

source = wdk.load("datasets/public/india-state-tpd.csv")
summary, ledger = wdk.reporting_coverage(
    source,
    entity="state",
    period="financial_year",
    generated="generated_tpd",
    outcome="collected_tpd",
    unit="tonne/day",
)
assert summary.reporters.tolist() == [34]
assert round(summary.paired_pct.iloc[0], 2) == 95.85
assert ledger.loc[~ledger.paired, "entity"].tolist() == ["Bihar", "Kerala"]
```

The function returns a summary per period in source order and a row ledger with one-based source positions and both original readings. Each row retains its area and period text. Surrounding whitespace is ignored when matching keys. Use consistent spellings and calendar labels. Empty or repeated keys raise a configuration error. Common total labels are rejected. Other aggregations require your own checks.

Select a single outcome for each run. Allowed bases are `kg/day`, `tonne/day`, `kg/period` and `tonne/period`. The declaration applies to both columns. Some recognisable header conflicts are rejected. Mixed labels and conversions belong in source preparation. An optional `general` argument accepts a `wastedatakit.config.General` instance for decimal, thousands and marker settings.

A pair needs positive generation and a nonnegative outcome. An observed zero outcome counts. Missing, negative, nonfinite, annotated and compound cells are withheld. Named `<field>_imputed` flags must be complete booleans or 0/1 values. Flagged cells are withheld. Without such an indicator the software cannot identify an imputed number. When no pairs exist both percentages are unavailable. When generation is invalid for even one area, the all-area comparison and gap are unavailable for that period. No ratio is clipped at 100%.

In the full local application open **Quality Analysis → Compare reporting populations**. Select four original fields and one common unit, then confirm the comparison. Download the period summary or the ledger of source decisions. The ledger may contain identifiers. This diagnostic leaves the input table and WDQS unchanged.

## Reproduce offline

Install the project with its development extras, then run from the repository root and choose a fresh output directory.

```bash
python benchmarks/reporting_coverage.py --output outputs/coverage
python scripts/coverage_figure.py --summary outputs/coverage/summary.csv --output outputs/coverage/figure.png
python scripts/check_paper.py --replay
```

Review [the script](https://github.com/AMSANJEEV28/WasteDataKit/blob/main/benchmarks/reporting_coverage.py) and [the four evidence files](https://github.com/AMSANJEEV28/WasteDataKit/tree/main/benchmarks/results/reporting-coverage). Start with `unresolved.csv`, trace to `rates.csv`, then inspect `summary.csv` and the exact policy and fingerprints in `protocol.json`. The final command runs this analysis and three others in temporary directories. See also [the New York forecasting experiment](public-data.md).
