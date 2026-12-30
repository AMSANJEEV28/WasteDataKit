# Testing with agency records

Two independent public sources exercise calendar handling, code preservation and numerical parsing. Neither source has labels for erroneous observations. Precision and recall depend on the separate controlled simulator.

## What the Indian records test

[Parliamentary annexure 358](https://sansad.in/getFile/annex/267/AU358_HZOAc7.pdf?source=pqars) provides 2021–22 CPCB waste rates for 36 states and union territories. Three reported measures per jurisdiction give 108 opportunities. A separate parser removed grouping commas, accepted unsigned integer cells and compared the corresponding kilograms per day with pipeline output.

| Source or measure | Observation |
| --- | --- |
| Generation | 36 numeric rates |
| Collection | 34 numeric rates, one unreported cell and one qualified value |
| Processing | 35 numeric rates and one unreported cell |
| Uttarakhand | 1,585 tonnes per day generated, 1,452 collected and 1,050 processed |

All 105 numeric readings agreed within 0.00000001 kg/day. Two unreported values for Bihar remain unknown. A Kerala collection field contains two amounts and a processing note. The pipeline flags the compound field under WDK-009 and leaves it unresolved. The source rate denominator stays one day. A rate refers to the reporting year without equalling a yearly total.

## What the New York records test

The [NYC Open Data extract](https://data.cityofnewyork.us/d/ebb7-mvp5) contains 1,000 district-month rows. All 1,000 were retained in the quality check. A comparable forecast requires a balanced panel. The earliest month has only 56 of 59 districts in the download, leaving 944 rows in 16 complete months. Absence from that response gives no information about service delivery.

### Next-month refuse, by sanitation district

Use August, September and October 2026 as forecast origins. Hold a different borough out for each of five fits per origin. All training targets precede that origin. The held-out borough supplies only its own historical predictors at prediction time. Measurements of refuse stay in source tons per district-month, with no conversion to kg or extrapolation to citywide waste generation.

| Approach | Mean absolute error | Root mean square error | Mean signed error |
| --- | ---: | ---: | ---: |
| Repeat current measurement | 145.78 | 263.24 | +18.92 |
| Ridge using current measurement | 162.65 | 265.17 | +52.95 |
| Ridge with local history | 138.41 | 194.36 | −10.48 |
| Random forest with local history | 251.45 | 384.79 | +17.35 |

Each method has the same 177 test observations. The history set adds a one-period lag and the preceding three measurements’ mean and sample standard deviation. Scaling is fitted only on training rows for Ridge. The forest uses 64 trees, depth at most eight and seed 42. Bias is prediction minus observation. Inspect the individual folds before choosing a model. The small number of months and repeated districts limit generalisation. This comparison changes available predictors and model choice. It cannot isolate the effect of cleaning.

## Reproduction

From the source tree after installing the analysis extras, run the following command.

```bash
python benchmarks/public_records.py --output outputs/public-test
```

Compare `forecast.csv`, `held-out.csv`, `india-rates.csv` and `protocol.json` against `benchmarks/results/public/`. The supplied data directory includes attribution, extraction instructions and original-input digests. No public endpoint is called by the experiment.

## Stability across dates

Ridge with history had a lower mean absolute error than persistence on 7 of the 15 borough-by-origin comparisons. In the September-origin fold aggregated across districts, persistence had an MAE of 63.16 compared with 116.57 for Ridge with history. The overall mean alone obscures that reversal. The 15 folds overlap in time and refer to recurring districts, so they are not independent replications.
