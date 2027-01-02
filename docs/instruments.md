# Checking units against dated weighing records

A bench scale may display grams even when staff always enter kilograms in a register. Use a dated declaration only if a dated procedure or independently verified slip establishes which **unit was entered**. Keep a reference to that evidence. The default pipeline has no instrument policy.

## Try eight fictional readings

From a checkout, inspect the [CSV](https://github.com/AMSANJEEV28/WasteDataKit/blob/main/datasets/examples/instruments.csv) and [example policy](https://github.com/AMSANJEEV28/WasteDataKit/blob/main/examples/instruments.yaml). Instrument 001 switched from kilograms to grams on 1 February. Instrument 002 permits either.

```python
import wastedatakit as wdk

r = wdk.clean("datasets/examples/instruments.csv", "examples/instruments.yaml")
d = r.cleaned_data
print(d[["record_id", "instrument_status", "quantity_kg"]])
assert d.quantity_kg.dropna().tolist() == [12, 12, 11]
assert r.original_data.unit.iloc[2] == "kg"
assert r.run_metadata["instrument_status"]["matched"] == 3
```

```bash
wdk clean datasets/examples/instruments.csv --config examples/instruments.yaml --output outputs/register
```

| Records | Interpretation | Derived mass |
| --- | --- | --- |
| 001 and 002 | A valid kilogram entry followed by a valid gram entry | 12 kg each |
| 003 | The register expects g but the source says kg. WDK-007 asks for a check. | Withheld |
| 004 | The source says kg and either unit is permitted. | 11 kg |
| 005 to 007 | An unknown instrument, a date outside the declared range and an ambiguous date | Withheld |
| 008 | A missing unit stays unresolved even for a known instrument. | Withheld |

Read `instrument_declaration` as the one-based position in the resolved declarations list. Match it back to the saved YAML. Inspect `instrument_status`, `unit_status`, the audit events named `instrument_check` and the original value together. An unresolved result can indicate missing evidence even for a valid recording. Check the source before entering a correction. A confirmed change recomputes the derivation from the preserved original.

## Define a policy

```yaml
units:
  instrument_register:
    id_column: instrument_id
    date_column: collection_date
    declarations:
      - instrument_id: "001"
        valid_from: 2026-01-01
        valid_to: 2026-01-31
        units: [kg]
        source: register-A-revision-1
```

Use the column names after mapping and quote IDs with leading zeroes. Give each instrument non-overlapping inclusive calendar intervals. Declare the timezone and date convention when needed. Incomplete coverage withholds conversions. No nearest-date substitution is attempted. This policy checks mass units. Incompatible settings such as a default unit, a global restriction that excludes a declared unit or a precedence override raise a configuration error. Re-run from original readings to avoid output-name collisions. Use anonymous source codes since the resolved configuration is exported.

## What can go wrong

The [simulation](https://github.com/AMSANJEEV28/WasteDataKit/tree/main/benchmarks/results/instruments) assigns units by instrument and reverses labels on 210 of 7,000 synthetic records across ten seeds. Each scenario reuses the same underlying events. Correct declarations caught all 210 reversals by construction. With one registration missing, 140 reversals were flagged and 70 withheld without a verdict. A stale declaration gave 70 true flags, 3,360 false flags and 140 incorrect mass outputs. A rule allowing either unit everywhere missed all reversals.

These counts describe a stress test of the decision logic. They provide no estimate of field accuracy. If an entire group shares an incorrect label, the [relative scale comparison](short-history.md) can miss it too. Verify the written procedure before using either check and distinguish unassessed readings from accepted ones.

```bash
python benchmarks/instrument_study.py --output outputs/instrument-study
```
