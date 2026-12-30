"""Calendar, policy and reversible conversion regressions."""

import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.exceptions import ConfigurationError
from wastedatakit.preprocessing.periods import period_bounds


@pytest.mark.parametrize(
    "period,kind,start,begin,end",
    [
        ("2024 / 02", "month", 1, "2024-02-01", "2024-02-29"),
        ("2025-12", "month", 1, "2025-12-01", "2025-12-31"),
        ("2021-22", "year", 4, "2021-04-01", "2022-03-31"),
        ("FY 2023/2024", "year", 4, "2023-04-01", "2024-03-31"),
        ("FY 2024 Q4", "quarter", 4, "2025-01-01", "2025-03-31"),
        ("2024 Q1", "quarter", 11, "2024-11-01", "2025-01-31"),
        ("2026", "year", 1, "2026-01-01", "2026-12-31"),
        ("1999-00", "year", 7, "1999-07-01", "2000-06-30"),
    ],
)
def test_bounds(period, kind, start, begin, end):
    assert period_bounds(period, kind, start) == (begin, end, "ok")


@pytest.mark.parametrize(
    "label,kind",
    [
        ("2020-22", "year"),
        ("2020-21", "month"),
        ("2000 Q0", "quarter"),
        ("0000-12", "month"),
        ("2019-04-25", "quarter"),
        ("2026", "quarter"),
        ("9999-12", "month"),
        ("2018 Q2", "year"),
    ],
)
def test_unsafe(label, kind):
    assert period_bounds(label, kind, 4) == (None, None, "invalid")


def test_explicit_period_pipeline(tmp_path):
    df = pd.DataFrame(
        {
            "month": ["2025-03", "2025-02", "2025-01", "broken", "2025-01", None],
            "zone_id": ["1", "2", "1", "1", "2", "2"],
        }
    )
    policy = {"period_column": "month", "check_period_gaps": True, "group_by": ["zone_id"]}
    r = w.clean(df, dates=policy)
    pd.testing.assert_frame_equal(df, r.original_data)
    assert r.cleaned_data.period_status.tolist() == ["ok", "ok", "ok", "invalid", "ok", "missing"]
    issues = r.unresolved_issues
    assert issues.loc[issues.rule_id.eq("WDK-031"), "wdk_row_id"].tolist() == ["WDK-000001"]
    assert issues.loc[issues.rule_id.eq("WDK-030"), "wdk_row_id"].tolist() == ["WDK-000004"]
    assert r.validation_results.rules.set_index("rule_id").loc["WDK-030", "evaluated"] == 5
    assert len(r.audit_log.query("operation == 'calendar'")) == 8
    y = tmp_path / "policy.yaml"
    y.write_text(r.config.yaml(), encoding="utf8")
    pd.testing.assert_frame_equal(w.clean(df, y).cleaned_data, r.cleaned_data)
    with pytest.raises(ConfigurationError):
        w.clean(r.cleaned_data, dates=policy)
    with pytest.raises(ConfigurationError):
        w.clean(df, dates={"period_column": "unavailable"})
    with pytest.raises(ConfigurationError):
        w.Config.resolve(dates={"check_period_gaps": True})
    with pytest.raises(ConfigurationError):
        period_bounds("2020", "year", 13)


def test_restrict_source_units():
    df = pd.DataFrame(
        {"quantity": ["1000", "1000", "1000", "1000"], "unit": ["g", "gm", "kg", "bags"]}
    )
    r = w.clean(df, units={"allowed_source_units": ["grams"]})
    d = r.cleaned_data
    assert d.unit_status.tolist() == ["converted", "converted", "conflict", "unsupported"]
    assert d.quantity_kg.iloc[:2].tolist() == [1, 1] and d.quantity_kg.iloc[2:].isna().all()
    assert d.waste_quantity.iloc[2] == "1000" and d.unit_conflict.iloc[2]
    assert r.unresolved_issues.query("rule_id=='WDK-007'").wdk_row_id.tolist() == ["WDK-000003"]
    with pytest.raises(ConfigurationError):
        w.clean(df, units={"allowed_source_units": ["ton"]})


def test_density_uncertainty_requires_estimate():
    data = pd.DataFrame(
        {
            "waste_quantity": [2, 3],
            "quantity_unit": ["L", "L"],
            "material_density_kg_per_l": [1.2, None],
        }
    )
    out = w.convert_units(
        data, allow_density_conversion=True, density_source="fictional", uncertainty=0.1
    )
    assert out.estimated_mass_uncertainty_kg[0] == pytest.approx(0.2)
    assert pd.isna(out.estimated_mass_uncertainty_kg[1])
