# Catching unit mistakes in short registers

In a fictional plastic register, four other trips weigh **10, 11, 12 and 12 kg**. A new entry says **12,000 kg**. A copied slip also says 11,000 g for the same trip as the 11 kg reading. Should it count as a fifth comparison?

WasteDataKit can count that trip once, retain both source rows and flag the 12,000 kg entry for inspection. The person reviewing the register still needs the scale slip to decide whether the unit is wrong.

## Try the eleven-row example

From the source checkout, run the following command with the package installed. Select an empty destination.

```bash
wdk clean datasets/examples/short-history.csv --config examples/short-history.yaml --output outputs/slips
```

Or run the same analysis in Python.

```python
import wastedatakit as wdk

result = wdk.clean("datasets/examples/short-history.csv", "examples/short-history.yaml")
out = result.cleaned_data.set_index("record_id")
assert len(out) == 11
assert out.loc["006", "quantity_kg"] == 12000
assert out.loc["006", "scale_reference_n"] == 4
assert out.loc["006", "scale_status"] == "review high"
assert out.loc["011", "scale_status"] == "unstable reference"
print(result.run_metadata["unit_scale_review"])
```

| Row | Evidence | Result |
| --- | --- | --- |
| 002 and 005 | One northern trip, once in kg and once in g | Both rows remain. They give one reference mass. |
| 006 | The four other trips have a median of 11.5 kg. Leaving any one out gives a median between 11 and 12 kg. | The high flag survives every omission. Verify the source. |
| 011 | Four southern trips have a median of 10 kg. For 5,000 kg the ratio is exactly 500. The alternative medians of 9 to 11 kg put the ratio on both sides of the limit. | Unstable reference. Withhold a decision. |

The eleven source rows give ten assessed rows, including one high flag, and one unassessed row. These counts cover unit scale review only. Other checks can raise separate findings. The scale check leaves WDQS and the measurements untouched.

## Choose a defensible comparison

The [unit review](units.md) is off by default. Enable it only for a single observation grain, reporting duration, source basis and comparable material. The optional settings work through Python, YAML, the CLI and the [local workspace](web.md). The public phone demo remains a separate set of fixed samples.

1. Set `units.scale_group_by` to the comparison fields. The example uses village and standardised material.
2. Set `units.scale_event_keys` to the fields identifying one event *within* that group. A trip ID works in the example. Include another field when IDs restart each day. A row number cannot identify a copied slip. Confirm the source key independently of the amount.
3. Leave `units.scale_minimum_peers` at eight for ordinary comparisons. Set `units.scale_sparse_minimum_peers` to four to enable the additional test for four through seven other events. It must be at least four and below the ordinary minimum. A null value disables this extension.
4. In a table already passed through `convert_units`, use `review_unit_scale` with the equivalent `event_keys` and `sparse_minimum_peers` keyword arguments. Use the [API reference](api.md#review_unit_scale) for all parameters.

For each event, the reference excludes the event itself and all its copies. Within a group, positive eligible masses with one key count once if equal after conversion. Unequal masses for the same key are excluded from both the reference and the target set. The comparison uses exact equality. Check rounding and source precision. Blank or absent keys leave a row unassessed. A legitimate second collection must have its own event identity. A copied reading with a new ID can still distort the result.

With four to seven other events under this policy, compute the smallest and largest median after leaving out one more event. They occur when dropping the largest and smallest remaining readings respectively. Sorting once per group suffices. For mass x and bounds L and H, the possible ratio interval is [x/H, x/L]. The check requests review only if the full interval falls within a single high or low band. A partially overlapping interval gives `unstable reference`. An interval wholly outside both bands gives `checked`. With the example factor 1,000 and tolerance 2, the high band is [500, 2,000] and the low band is [0.0005, 0.002]. Endpoints are inclusive.

The bounds in `scale_median_low_kg` and `scale_median_high_kg` are sensitivity limits, not confidence intervals. They are empty for ordinary comparisons. Counts in the report describe source rows, so a flagged event with two copies can appear more than once. A missing group, missing key, conflicting event, inadequate history, unstable comparison or unusable measurement cannot establish a clean reading. Do not use these retrospective columns as forecasting features.

## Measured results for 0.2.0.dev1

Each comparison below uses the same inputs across methods. All unit errors are **deliberately simulated**. Only one original position per event contributes to the counts, including events on which the method abstained. Recall means detected errors divided by injected errors. A false flag is an alert on a position without an injected unit error.

### Ten simulated 500-row registers

| Method | Assessed out of 5,000 | Detected out of 150 | False flags |
| --- | ---: | ---: | ---: |
| Eight other rows | 2,144 | 57 (38.0%) | 0 |
| Four other rows | 4,136 | 116 (77.3%) | 0 |
| Four distinct events with stability check | 4,132 | 114 (76.0%) | 0 |

The stability test withheld four borderline comparisons, including two actual injections. Across the ten 1,000-row and ten 5,000-row registers, all methods gave the same counts. Combining the three sizes, the eight-row method caught 1,470 of 1,950 and the stability check caught 1,527. Each produced eight false flags. These 30 registers repeat an exploratory parameter comparison.

### Seasonal stress test

Ten further seeds produced 7,000 events with deliberately rare, legitimate small loads. Each group contained seven events. The eight-row minimum could assess none of them until copies were introduced.

| Method | Detected out of 210 | False flags | Unassessed events |
| --- | ---: | ---: | ---: |
| Four distinct events | 172 | 42 | 0 |
| Four distinct events with stability check | 153 | 20 | 79 |

The stability check traded 19 detections for 22 fewer false flags. When copied slips were added, both key-based methods retained their event-level decisions. In the corresponding control without injected errors, they still raised 46 and 21 false flags respectively. These are reasons to inspect source evidence and keep this feature optional.

**Known failure.** When entire groups carried the wrong unit, every method missed all 210 injected errors. A common multiplier cancels in the ratio. Check instrument metadata or another independent record for that failure mode.

### Stress test using public patterns

The [frozen monthly extract](public-data.md) supplied 118 blocks of eight dimensionless ratios. Each block was rescaled to a fictional 12 kg first observation. Both four-event methods found 28 of 28 injected changes, with no false flags, in this single test. The public source supplied patterns only. Neither the artificial masses nor the injected mistakes are observations about agency accuracy.

## Reproduce the study

```bash
python benchmarks/short_history.py --output outputs/short-history
```

Compare `summary.csv` and `by_seed.csv` with `benchmarks/results/short-history/`. The protocol records all seeds, the input and script digests and the software environment. [Benchmarking](benchmarking.md) describes the experimental controls and denominators. Reused profiles, related scenarios and copied rows must not be counted as independent trials. This study does not establish real-world accuracy.
