"""Exercise the frozen agency tables through the public workflow."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

import wastedatakit as w

spec = importlib.util.spec_from_file_location(
    "external_evaluation", Path("benchmarks/public_records.py")
)
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)


def test_annexure():
    d = w.load(ev.DATA / "india-state-tpd.csv")
    settings, r = ev.india(d)
    assert settings["observed_numeric"] == 105 and settings["unresolved"] == 3
    assert settings["issues"] == {"MISSING": 2, "WDK-009": 1}
    assert len(r.query("state=='Bihar' and kg_per_day!=kg_per_day")) == 2
    assert (
        r.query("state=='Kerala' and measurement_basis=='collected_tpd'").unit_status.item()
        == "compound"
    )
    assert (
        r.query("state=='Uttarakhand' and measurement_basis=='generated_tpd'").kg_per_day.item()
        == 1585000
    )


def test_no_compound_guess():
    assert w.parse_number("1,283 and 1,048 decentralized processing")["status"] == "compound"
    assert w.parse_number("1 kg 250 g")["status"] == "compound"
    assert w.parse_number("12 m3")["status"] == "ok"
    r = w.clean(pd.DataFrame({"quantity": ["10 kg and 5 kg"]}))
    assert pd.isna(r.cleaned_data.quantity_kg.iloc[0])


def test_registered_panel():
    data = w.load(ev.DATA / "nyc-district-month.csv")
    meta, df = ev.district_months(data)
    assert meta["retained_records"] == 1000 and len(df) == 944
    assert meta["districts"] == 59 and df.communitydistrict.eq("01").any()
    assert meta["omitted_from_forecast"] == {"2025-07-01": 56}
    assert df.groupby(ev.KEY).size().eq(16).all()
    with pytest.raises(ValueError, match="competing"):
        ev.district_months(pd.concat([data.head(1), data.head(1)], ignore_index=True))


def test_forecast_pairs():
    frame = pd.DataFrame(
        [
            {"test_key": str(i), "method": m, "error": e}
            for i, e in enumerate([-2, 0, 2])
            for m in ["a", "b"]
        ]
    )
    assert ev.summarise(frame).mae.tolist() == pytest.approx([4 / 3, 4 / 3])
    with pytest.raises(ValueError):
        ev.summarise(frame.iloc[1:])
