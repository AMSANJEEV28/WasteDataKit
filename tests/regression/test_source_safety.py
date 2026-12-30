import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.exceptions import ConfigurationError, ExportError


def test_replay_guard():
    d = pd.DataFrame({"record_id": ["NA", "NULL", "001"], "population": [2, 9, 7]})
    result = w.clean(
        d, decisions=[dict(row_id="WDK-000002", column="population", action="correct", value=4)]
    )
    assert result.cleaned_data.record_id.tolist() == ["NA", "NULL", "001"]
    assert w.clean(d, result.config).cleaned_data.population.tolist() == [2, 4, 7]
    with pytest.raises(ConfigurationError, match="different input"):
        w.clean(d.iloc[::-1].reset_index(drop=True), result.config)


def test_derived_exports_protect_source(tmp_path):
    src = tmp_path / "sample.csv"
    src.write_text("record_id,quantity,unit\\n001,17,g\\n".replace("\\n", "\n"))
    d = w.clean(src)
    with pytest.raises(ExportError, match="protect"):
        d.export(tmp_path, overwrite=True)
    with pytest.raises(ExportError, match="replace"):
        d.export_report(src, overwrite=True)
    dest = tmp_path / "example.parquet"
    w.write_table(d.cleaned_data, dest)
    assert "_wdk_path" not in pd.read_parquet(dest).attrs


def test_declared_kg_conflicts():
    r = w.clean(pd.DataFrame({"waste_collected_kg": [310, 15], "unit": ["g", "KG"]}))
    assert r.explain_rule("WDK-007")["failed"] == 1
    assert r.cleaned_data.waste_collected_kg.tolist() == [310, 15]
