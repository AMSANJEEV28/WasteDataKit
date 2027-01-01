"""Evidence-bound unit validation and deterministic replay."""

import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.exceptions import ConfigurationError

CSV = "datasets/examples/instruments.csv"
POLICY = "examples/instruments.yaml"


def settings():
    return w.Config.resolve(POLICY).model_dump(mode="json")["units"]["instrument_register"]


def test_dated_register(tmp_path):
    src = w.load(CSV)
    original = src.copy()
    r = w.clean(src, POLICY, report={"pdf": False, "include_charts": False})
    d = r.cleaned_data
    assert d.instrument_id.iloc[0] == "001"
    assert d.instrument_status.tolist() == [
        "matched",
        "matched",
        "unit mismatch",
        "matched",
        "unknown instrument",
        "outside dates",
        "ambiguous date",
        "unresolved unit",
    ]
    assert d.quantity_kg.dropna().tolist() == [12, 12, 11]
    assert d.unit_status.tolist() == [
        "converted",
        "converted",
        "conflict",
        "converted",
        "unassessed",
        "unassessed",
        "unassessed",
        "missing_unit",
    ]
    assert d.instrument_declaration.dropna().tolist() == [1, 2, 2, 3, 3]
    assert str(d.waste_quantity.iloc[2]) == "12000" and d.quantity_unit.iloc[2] == "kg"
    assert len(r.audit_log.query("operation=='instrument_check'")) == len(d)
    assert r.run_metadata["instrument_status"]["matched"] == 3
    assert r.unresolved_issues.rule_id.value_counts().to_dict() == {
        "INSTRUMENT": 3,
        "WDK-005": 1,
        "WDK-007": 1,
        "WDK-027": 1,
    }
    pd.testing.assert_frame_equal(original, src)
    pd.testing.assert_frame_equal(r.original_data, original)
    out = tmp_path / "bundle"
    r.export(out)
    page = (out / "quality_report.html").read_text(encoding="utf-8")
    assert "Dated instrument checks" in page and "unknown instrument (1)" in page
    pd.testing.assert_frame_equal(w.clean(src, out / "pipeline_config.yaml").cleaned_data, d)
    assert "instrument_status" not in w.clean(src).cleaned_data
    assert (
        r.run_metadata["version"] == r.run_metadata["environment"]["dependencies"]["wastedatakit"]
    )


def test_source_correction_recalculates():
    decision = {
        "row_id": "WDK-000003",
        "column": "quantity_unit",
        "value": "g",
        "action": "correct",
        "rule_id": "WDK-007",
    }
    result = w.clean(CSV, POLICY, decisions=[decision])
    assert result.original_data.unit.iloc[2] == "kg"
    assert result.cleaned_data.quantity_kg.iloc[2] == 12
    assert result.cleaned_data.instrument_status.iloc[2] == "matched"
    assert "WDK-007" not in set(result.unresolved_issues.rule_id)


@pytest.mark.parametrize(
    "change",
    [
        {"units": {"default_unit": "kg"}},
        {"units": {"factors_kg": {"bag": 12}}},
        {"units": {"conflict_action": "field"}},
        {"units": {"enabled": False}},
        {"units": {"allowed_source_units": ["kg"]}},
        {"dates": {"enabled": False}},
        {"missing": {"fields": {"quantity_kg": "median"}}},
        {"missing": {"strategy": "mean", "column": "waste_quantity"}},
        {"anomaly": {"enabled": True}},
        {"duplicates": {"action": "merge"}},
    ],
)
def test_combined_guards(change):
    with pytest.raises(ConfigurationError):
        w.Config.resolve(POLICY, **change)


@pytest.mark.parametrize(
    "entry",
    [
        {"valid_to": "2026-02-01"},
        {"valid_from": "2027-03-01"},
        {"source": " "},
        {"units": ["g", "grams"]},
        {"units": ["L"]},
        {"units": ["ton"]},
        {"instrument_id": "  "},
        {"valid_from": "2026-02-30"},
        {"valid_from": 0},
        {"units": []},
        {"instrument_id": 1},
    ],
)
def test_reject_bad_policy(entry):
    reg = settings()
    reg["declarations"][0].update(entry)
    with pytest.raises(ConfigurationError):
        w.Config.resolve(units={"instrument_register": reg})


def test_skip_and_approval_bounds():
    opts = {"instrument_register": settings()}
    src = pd.DataFrame(
        {
            "instrument_id": ["001"] * 5 + ["001", None, "1", "002"],
            "collection_date": [
                "2026-01-01",
                "2026-02-28",
                None,
                "31/02/2026",
                "2026-02-02",
                "2026-02-02",
                "2026-02-02",
                "2026-02-02",
                "2026-02-02",
            ],
            "waste_quantity": ["2 kg", "1000 grams", 4, 6, None, "5-10 kg", 7, 8, "3 kg"],
            "quantity_unit": ["kg", "g", "kg", "kg", "kg", "g", "kg", "kg", "g"],
        }
    )
    out = w.convert_units(src, **opts)
    assert out.instrument_status.tolist() == [
        "matched",
        "matched",
        "missing date",
        "invalid date",
        "no reading",
        "unparsed reading",
        "missing instrument",
        "unknown instrument",
        "unresolved unit",
    ]
    assert out.quantity_kg.dropna().tolist() == [2.0, 1.0]
    assert out.unit_status.iat[-1] == "conflict"
    assert w.convert_units(src.iloc[:0], **opts).empty
    with pytest.raises(ConfigurationError, match="original"):
        w.convert_units(out, **opts)
    with pytest.raises(ConfigurationError, match="Map"):
        w.convert_units(src.drop(columns="instrument_id"), **opts)
    r = w.clean(CSV, POLICY, validation={"enabled": False})
    assert r.unresolved_issues.query("rule_id=='INSTRUMENT'").wdk_row_id.nunique() == 5
    assert w.clean(pd.DataFrame({"other": ["kg"]}), POLICY).run_metadata["skips"]


def test_dates_and_timezone():
    d = w.load(CSV).iloc[:2].copy()
    d["collection_date"] = ["31/01/2026", "2026-01-31T20:00:00+00:00"]
    assert w.clean(
        d, POLICY, dates={"timezone": "Asia/Kolkata", "dayfirst": True}
    ).cleaned_data.instrument_declaration.tolist() == [1, 2]
    assert w.clean(d, POLICY).cleaned_data.instrument_status.iloc[1] == "unit mismatch"
    reg = settings()
    reg["date_column"] = reg["id_column"]
    with pytest.raises(ConfigurationError):
        w.Config.resolve(units={"instrument_register": reg})
