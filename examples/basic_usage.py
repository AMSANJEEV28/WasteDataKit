"""From the repository root, run python examples/basic_usage.py."""

from tempfile import TemporaryDirectory

import wastedatakit as wdk

data = wdk.load("datasets/examples/acceptance.csv")
result = wdk.clean(data, "examples/acceptance.yaml")
print(result.summary())
print(result.cleaned_data[["record_id", "quantity_kg", "category_suggestion"]])
with TemporaryDirectory() as out:
    result.export(out)
    assert wdk.load(f"{out}/cleaned_data.csv").record_id.iloc[0] == "001"
