"""End-to-end replay of the fictional slips and the paired evaluation design."""

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import wastedatakit as w

spec = importlib.util.spec_from_file_location("short_study", Path("benchmarks/short_history.py"))
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def test_stable_report_and_export(tmp_path):
    r = w.clean(
        "datasets/examples/short-history.csv",
        "examples/short-history.yaml",
        report={"include_charts": False, "pdf": False},
    )
    dest = tmp_path / "evidence"
    r.export(dest)
    metadata = json.loads((dest / "run_metadata.json").read_text(encoding="utf-8"))
    assert metadata["unit_scale_review"] == {
        "flagged_rows": 1,
        "assessed_rows": 10,
        "unassessed_rows": 1,
    }
    page = (dest / "quality_report.html").read_text(encoding="utf-8")
    assert "10 rows assessed" in page and "unstable reference (1)" in page
    source = w.load("datasets/examples/short-history.csv")
    replay = w.clean(source, dest / "pipeline_config.yaml")
    pd.testing.assert_frame_equal(replay.cleaned_data, r.cleaned_data)
    assert len(replay.cleaned_data) == 11


def test_copies_change_neither_reference_nor_event_counts():
    control, errors, copies, systematic = study.seasonal(3101)
    assert not control[2] and len(errors[2]) == len(systematic[2]) == 21
    assert errors[2] == copies[2] and errors[3] == copies[3] == 700
    assert len(copies[1]) == 1000
    e = study.detect(errors[1])
    c = study.detect(copies[1])
    assert e["rows_8"].eq("insufficient peers").all()
    assert not c["rows_8"].eq("insufficient peers").any()
    for key in ("stable_4", "events_4"):
        pd.testing.assert_series_equal(e[key], c[key].iloc[:700])
    for row in study.evaluate(copies[0], 3101, *copies[1:]):
        assert row["tp"] + row["fn"] == 21
        assert row["fp"] + row["tn"] == 679
        assert row["flagged_rows"] >= row["tp"] + row["fp"]


def test_public_shape_check_has_no_source_units_or_free_truth(tmp_path, monkeypatch):
    pattern = study.profiles()
    assert pattern.shape == (118, 8)
    assert np.all(pattern[:, 0] == 1)
    register = study.register(pattern * 12)
    assert register.waste_quantity.iloc[::8].eq(12).all()
    assert list(register) == study.INPUT
    monkeypatch.setattr(study, "PANEL", tmp_path / study.PANEL.name)
    study.PANEL.write_text("unexpected input")
    with pytest.raises(ValueError, match="exact frozen"):
        study.profiles()


def test_small_study(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "REPLAY", {100: [2101]})
    monkeypatch.setattr(study, "STRESS", [])
    study.run(tmp_path / "first")
    summary = pd.read_csv(tmp_path / "first/summary.csv")
    control = summary[summary.case == "profile_control"]
    assert len(control) == 4 and control.recall.isna().all()
    assert summary.query("case=='profile_errors'").injected.eq(28).all()
    assert summary.query("case=='profile_errors' and policy=='rows_8'").assessed.item() == 0
    with pytest.raises(FileExistsError):
        study.run(tmp_path / "first")
