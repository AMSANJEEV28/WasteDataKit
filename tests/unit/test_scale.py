import numpy as np
import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.exceptions import ConfigurationError
from wastedatakit.preprocessing.scale import _peer_median


@pytest.mark.parametrize("values", [[1, 2, 3], [2, 2, 3, 4], [100, 1, 2, 1, 1], [2, 3, 4, 2, 3, 4]])
def test_exclusion(values):
    expected = [np.median(values[:i] + values[i + 1 :]) for i in range(len(values))]
    assert np.allclose(_peer_median(np.array(values, dtype=float)), expected)


def measurements():
    return pd.DataFrame(
        {
            "village": ["A"] * 11 + ["B", "B", None],
            "quantity": [10] * 8 + [0.01, 10000, 0, 0.01, 0.01, 10],
            "unit": "kg",
        }
    )


def test_scale_and_review():
    d = measurements()
    base = w.clean(d)
    assert "scale_status" not in base.cleaned_data
    r = w.clean(d, units={"scale_group_by": ["village_name"]})
    assert r.quality_score == base.quality_score
    assert r.cleaned_data.scale_status.tolist() == ["checked"] * 8 + [
        "review low",
        "review high",
        "ineligible",
        "insufficient peers",
        "insufficient peers",
        "missing group",
    ]
    assert r.unresolved_issues.rule_id.eq("UNIT-SCALE").sum() == 2
    assert r.cleaned_data.quantity_kg.equals(base.cleaned_data.quantity_kg)
    pd.testing.assert_frame_equal(d, r.restore())
    assert r.run_metadata["unit_scale_status"]["review low"] == 1
    assert "unit_scale_review" in r.audit_log.operation.to_list()
    out = w.clean(
        d,
        r.config,
        decisions=[{"row_id": "WDK-000009", "action": "exception", "rule_id": "UNIT-SCALE"}],
    )
    assert out.unresolved_issues.rule_id.eq("UNIT-SCALE").sum() == 1


def test_peers_must_be_measured():
    frame = w.clean(measurements()).cleaned_data
    frame["quantity_kg_imputed"] = False
    frame.loc[1, "quantity_kg_imputed"] = True
    frame["unit_status"] = frame.unit_status.astype("string")
    frame.loc[0, "unit_status"] = "estimated"
    frame.index = [0] * len(frame)
    out = w.review_unit_scale(frame, ["village_name"])
    assert out.scale_status.iloc[:2].eq("ineligible").all()
    assert out.scale_status.iloc[2] == "insufficient peers"
    assert out.scale_reference_n.iloc[2] == 7
    assert out.index.equals(frame.index)
    with pytest.raises(ConfigurationError):
        w.review_unit_scale(out, ["village_name"])
    with pytest.raises(ConfigurationError):
        w.review_unit_scale(frame, [], 2)
    with pytest.raises(ConfigurationError):
        w.review_unit_scale(pd.DataFrame(), ["zone_id"])


def test_settings():
    for changes in (
        {"scale_tolerance": 1000},
        {"scale_minimum_peers": 1},
        {"scale_group_by": ["district", "district"]},
    ):
        with pytest.raises(ConfigurationError):
            w.Config.resolve(units={"scale_group_by": ["district"], **changes})
    with pytest.raises(ConfigurationError):
        w.clean(
            measurements(), units={"scale_group_by": ["district"]}, missing={"forecasting": True}
        )
    r = w.clean(measurements(), units={"scale_group_by": ["district"]})
    assert r.cleaned_data.scale_status.eq("missing group").sum() == 13
    assert any("comparison group" in s for s in r.run_metadata["skips"])
    s = w.clean(pd.DataFrame({"district": ["A"]}), units={"scale_group_by": ["district"]})
    assert any("convertible" in v for v in s.run_metadata["skips"])
