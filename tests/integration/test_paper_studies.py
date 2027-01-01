"""Reproduce the matched-population calculation and instrument controls."""

import importlib
from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("benchmarks").resolve()))
    return importlib.import_module("reporting_coverage")


def test_reporting_groups(study, tmp_path):
    dest = tmp_path / "study"
    study.run(dest)
    for f in ["summary.csv", "unresolved.csv", "rates.csv"]:
        assert (dest / f).read_bytes() == (
            Path("benchmarks/results/reporting-coverage") / f
        ).read_bytes()
    with pytest.raises(FileExistsError):
        study.run(dest)
    summary = pd.read_csv(dest / "summary.csv")
    assert summary.reporters.tolist() == [34, 35]
    assert summary.observed_tpd.tolist() == [155166, 91511]
    assert summary.paired_generation_tpd.tolist() == [161892, 165364]
    assert summary.change_pp.round(2).tolist() == [4.75, 1.62]
    assert summary.printed_minus_numeric_tpd.tolist() == [1283, 0]
    assert pd.read_csv(dest / "unresolved.csv").state.tolist() == ["Bihar", "Kerala", "Bihar"]


def test_no_population_drift(study):
    raw = pd.read_csv("benchmarks/results/reporting-coverage/rates.csv")
    for altered in [
        pd.concat([raw, raw.iloc[:1]]),
        raw[raw.state != "Bihar"],
        raw.assign(financial_year=None),
        raw.assign(kg_per_day=0),
        raw.assign(kg_per_day=-1),
    ]:
        with pytest.raises(ValueError):
            study.compare(altered)


def test_instrument_scenarios(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path("benchmarks").resolve()))
    trial = importlib.import_module("instrument_study")
    monkeypatch.setattr(trial.b, "STRESS", [3101])
    trial.run(tmp_path / "study")
    actual = pd.read_csv(tmp_path / "study/by_seed.csv")
    expected = pd.read_csv("benchmarks/results/instruments/by_seed.csv")
    pd.testing.assert_frame_equal(actual, expected[expected.seed == 3101])
    registered = actual[actual.policy == "by_scale"].set_index("case")
    assert registered.true_flags.tolist() == [0, 21, 14, 7]
    assert registered.false_flags.tolist() == [0, 0, 0, 336]
    assert registered.unassessed.tolist() == [0, 0, 7, 0]
