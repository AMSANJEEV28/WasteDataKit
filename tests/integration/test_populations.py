"""The same outcomes and populations must be available from new and frozen tables."""

import json

import pandas as pd
import pytest
from hypothesis import given
from hypothesis import strategies as st
from typer.testing import CliRunner

import wastedatakit as w
from wastedatakit.cli import app
from wastedatakit.config import General
from wastedatakit.exceptions import ConfigurationError, InvalidUnitError

SOURCE = "datasets/public/india-state-tpd.csv"
PARAMS = dict(
    entity="state", period="year", generated="generated", outcome="collected", unit="kg/day"
)


def table():
    return pd.DataFrame(
        {
            "state": ["01", "02", "03", "01", "02"],
            "year": ["A", "A", "A", "B", "B"],
            "generated": [20, 30, 50, 20, 80],
            "collected": [15, 0, "Unknown", 25, None],
        },
        index=[3, 5, 7, 7, 8],
    )


@pytest.mark.parametrize("outcome", ["collected_tpd", "processed_tpd"])
def test_public_reporting(outcome):
    raw = w.load(SOURCE)
    summary, ledger = w.reporting_coverage(
        raw,
        entity="state",
        period="financial_year",
        generated="generated_tpd",
        outcome=outcome,
        unit="tonne/day",
    )
    reference = (
        pd.read_csv("benchmarks/results/reporting-coverage/summary.csv")
        .set_index("basis")
        .loc[outcome]
    )
    item = summary.iloc[0]
    for name in ("reporters", "rows", "paired_pct", "mixed_population_pct", "change_pp"):
        assert item[name] == pytest.approx(reference[name], abs=1e-8)
    assert item.paired_outcome == reference.observed_tpd
    assert item.paired_generation == reference.paired_generation_tpd
    assert item.all_generation == reference.all_generation_tpd
    assert ledger.paired.sum() == item.reporters
    bihar = ledger.loc[ledger.entity == "Bihar"].iloc[0]
    assert bihar.outcome_status == "missing" and bihar.outcome_source == "Not provided"
    if outcome == "collected_tpd":
        kerala = ledger.loc[ledger.entity == "Kerala"].iloc[0]
        assert kerala.outcome_status == "compound" and "1,048" in kerala.outcome_source


def test_one_row_per_entity_per_period():
    data = table()
    original = data.copy(deep=True)
    summary, rows = w.reporting_coverage(data, **PARAMS)
    pd.testing.assert_frame_equal(data, original)
    assert rows.source_position.tolist() == [1, 2, 3, 4, 5]
    assert rows.entity.tolist() == ["01", "02", "03", "01", "02"]
    assert summary.paired_pct.tolist() == [30, 125]
    assert summary.mixed_population_pct.tolist() == [15, 25]
    assert summary.reporters.tolist() == [2, 1]
    assert rows.outcome_status.tolist() == [
        "observed",
        "observed",
        "unknown",
        "observed",
        "missing",
    ]
    assert rows.paired.tolist() == [True, True, False, True, False]
    assert all(frame.empty for frame in w.reporting_coverage(data.iloc[:0], **PARAMS))


def test_unavailable_ratios():
    raw = table().assign(generated=[0, None, 10, 10, 5], collected=[0, 13, 5, -1, "~4"])
    summary, rows = w.reporting_coverage(raw, **PARAMS)
    assert summary.reporters.tolist() == [1, 0]
    assert summary.paired_pct.iloc[0] == 50
    assert summary.generation_reporters.tolist() == [1, 2]
    assert summary.mixed_population_pct.isna().all()
    assert pd.isna(summary.paired_pct.iloc[1]) and pd.isna(summary.paired_outcome.iloc[1])
    assert rows.generation_status.iloc[0] == "zero denominator"
    assert rows.outcome_status.iloc[3] == "negative"
    assert rows.outcome_status.iloc[4] == "approximate"


def test_exclude_estimates_and_wrong_dimensions():
    raw = table().assign(
        collected=[9, True, "1 kg", "25%", "₹123"], collected_imputed=[1, 0, 0, 0, 0]
    )
    summary, rows = w.reporting_coverage(raw, **PARAMS)
    assert rows.outcome_status.tolist() == [
        "imputed",
        "invalid",
        "annotated",
        "annotated",
        "annotated",
    ]
    assert summary.paired_pct.isna().all()
    assert summary.change_pp.isna().all()
    with pytest.raises(ConfigurationError, match="indicators"):
        w.reporting_coverage(raw.assign(collected_imputed="maybe"), **PARAMS)


def test_numerical_locales():
    summary, _ = w.reporting_coverage(
        table().assign(collected=["1,50", 0, None, None, None]),
        general=General(decimal=",", thousands="."),
        **PARAMS,
    )
    assert summary.paired_outcome.iloc[0] == 1.5
    with pytest.raises(ConfigurationError, match="separators"):
        w.reporting_coverage(table(), general=General(decimal=","), **PARAMS)
    with pytest.raises(ValueError, match="Totals"):
        w.reporting_coverage(table().assign(generated=1e308), **PARAMS)
    with pytest.raises(ValueError, match="Ratio"):
        w.reporting_coverage(table().assign(generated=1e-295, collected=1e34), **PARAMS)


@pytest.mark.parametrize(
    "bad",
    [
        {"state": ["01", " 01 ", "03", "01", "02"]},
        {"year": None},
        {"state": " "},
        {"state": ["01", "02", "Total", "01", "02"]},
        {"year": "Unknown"},
    ],
)
def test_key_errors(bad):
    with pytest.raises(ConfigurationError):
        w.reporting_coverage(table().assign(**bad), **PARAMS)


def test_columns():
    for d in (table().drop(columns="state"), table().rename(columns={"generated": "collected"})):
        with pytest.raises(ConfigurationError):
            w.reporting_coverage(d, **PARAMS)
    with pytest.raises(InvalidUnitError):
        w.reporting_coverage(table(), **{**PARAMS, "unit": "litres"})
    for name in ("generated_kg", "generated_tpd", "generated_pct", "generated_l"):
        with pytest.raises(InvalidUnitError):
            w.reporting_coverage(
                table().rename(columns={"generated": name}), **{**PARAMS, "generated": name}
            )


def test_cli():
    args = [
        "coverage",
        SOURCE,
        "--entity",
        "state",
        "--period",
        "financial_year",
        "--generated",
        "generated_tpd",
        "--outcome",
        "collected_tpd",
        "--unit",
        "tonne/day",
        "--json",
    ]
    runner = CliRunner()
    result = runner.invoke(app, args)
    obj = json.loads(result.stdout)
    assert result.exit_code == 0 and obj["summary"][0]["reporters"] == 34 and "ledger" not in obj
    detail = runner.invoke(app, args + ["--show-rows"])
    assert len(json.loads(detail.stdout)["ledger"]) == 36
    assert runner.invoke(app, [*args[:-2], "kg/period", "--json"]).exit_code == 2


@given(
    st.lists(
        st.tuples(st.integers(1, 5000), st.one_of(st.none(), st.integers(0, 5000))),
        min_size=1,
        max_size=18,
    )
)
def test_population_invariants(values):
    raw = pd.DataFrame(values, columns=["generated", "collected"]).assign(
        state=range(len(values)), year=2020
    )
    totals, ledger = w.reporting_coverage(raw, **PARAMS)
    row = totals.iloc[0]
    paired = [(g, o) for g, o in values if o is not None]
    assert row.reporters == len(paired) == ledger.paired.sum()
    if paired:
        assert row.paired_pct == pytest.approx(
            100 * sum(o for g, o in paired) / sum(g for g, o in paired)
        )
        assert 0 <= row.mixed_population_pct <= row.paired_pct
    else:
        assert pd.isna(row.paired_pct) and pd.isna(row.mixed_population_pct)
