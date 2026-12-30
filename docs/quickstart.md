# Quickstart

Run this from the repository root in a fresh session. Choose an unused export path.

```python
import wastedatakit as wdk

data = wdk.load("datasets/examples/acceptance.csv")
print(wdk.profile(data)["fields"]["record_id"])
result = wdk.clean(data, "examples/acceptance.yaml")
print(result.summary())
print(result.unresolved_issues[["wdk_row_id", "rule_id"]])
result.export_bundle("outputs/acceptance.zip")
```

The supplied policy declares day-first dates, title casing and a local 5,000 kg review threshold. All ten input rows remain. Seven have open findings. Inspect records 001 and 002 together. Their shared trip, date, place, material and equivalent 12 kg support review. The later 12 kg trip stays distinct.

| Observation | Outcome |
| --- | --- |
| 004 | The negative measurement remains visible and flagged. Wet describes a stream. |
| 005 | A missing measurement stays missing. Biodegradable is a separate stream. |
| 006 | Plstic receives a Plastic suggestion. Confirmation is required. |
| 007 | The declared maximum triggers review. The material group is too small for IQR. |
| 009 | 31 February remains unresolved. |
| 010 | Two quintals convert to 200 kg. |

Open `examples/output/quality_report.html` to examine the bundled run. Observed completeness is 69/70 throughout. The WDQS changes from 87.61 to 97.82 because formatting coverage changes. Only three dimensions are measurable, carrying 55% of the proposed weight.

For a CLI replay run `wdk clean datasets/examples/acceptance.csv --config examples/acceptance.yaml --output outputs/cli.zip`. The script `examples/basic_usage.py` tests a complete import and export.
