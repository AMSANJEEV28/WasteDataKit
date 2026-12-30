import pandas as pd

import wastedatakit as w


def test_acceptance():
    x = w.load("datasets/examples/acceptance.csv")
    initial = x.copy()
    r = w.clean(x, general={"title_case": True}, dates={"dayfirst": True})
    d = r.cleaned_data
    assert d.record_id.iloc[0] == "001" and len(d) == 10
    assert d.village_name.iloc[2] == "Ajitpur"
    assert d.quantity_kg.iloc[1] == 12 and d.quantity_kg.iloc[-1] == 200
    assert set(r.duplicates.wdk_row_id) == {"WDK-000001", "WDK-000002"}
    assert d.quantity_kg.iloc[3] == -15 and pd.isna(d.waste_quantity.iloc[4])
    assert d.category_suggestion.iloc[5] == "Plastic" and pd.isna(
        d.waste_category_standardized.iloc[5]
    )
    assert list(d.waste_stream_standardized[3:5]) == ["Wet", "Biodegradable"]
    assert set(r.unresolved_issues.rule_id) >= {
        "WDK-009",
        "WDK-026",
        "WDK-070",
        "WDK-012",
        "MISSING",
    }
    assert r.explain_rule("WDK-026")["failed"] == 1
    assert (
        not r.anomalies.size
        and r.explain_row("WDK-000002")["events"].operation.eq("unit_conversion").any()
    )
    pd.testing.assert_frame_equal(x, initial)
    pd.testing.assert_frame_equal(r.restore(), initial)
    assert len(r.validation_results.rules) == 75
    assert w.validate(x).explain("WDK-027")["failed"] == 2
