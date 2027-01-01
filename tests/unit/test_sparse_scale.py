"""Scale comparisons must count events and abstain when evidence is unstable."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import wastedatakit as w
from wastedatakit.exceptions import ConfigurationError
from wastedatakit.preprocessing.scale import _references

GROUP = ["village_name"]
OPTIONS = {"event_keys": ["trip_id"], "sparse_minimum_peers": 4}


def table(mass):
    return pd.DataFrame(
        {
            "quantity_kg": mass,
            "village_name": "A",
            "unit_status": "converted",
            "trip_id": [f"T{i:02}" for i in range(len(mass))],
        }
    )


@settings(max_examples=40, deadline=None)
@given(st.lists(st.integers(1, 500), min_size=5, max_size=13))
def test_bounds_equal_exhaustive_omissions(values):
    x = np.asarray(values, dtype=float)
    middle, lower, upper = _references(x, True)
    for i in range(len(x)):
        peers = np.delete(x, i)
        medians = [np.median(np.delete(peers, j)) for j in range(len(peers))]
        assert middle[i] == np.median(peers)
        assert lower[i] == min(medians)
        assert upper[i] == max(medians)


@pytest.mark.parametrize(
    ("mass", "expected"),
    [
        (12000, "review high"),
        (0.012, "review low"),
        (12, "checked"),
        (6000, "review high"),
        (0.006, "review low"),
        (24000, "review high"),
        (24001, "checked"),
        (0.024, "review low"),
        (0.0241, "checked"),
    ],
)
def test_inclusive_limits(mass, expected):
    source = table([12] * 4 + [mass])
    assert w.review_unit_scale(source, GROUP).scale_status.eq("insufficient peers").all()
    d = w.review_unit_scale(source, GROUP, **OPTIONS)
    assert d.scale_status.iloc[-1] == expected
    assert d.scale_reference_n.eq(4).all()
    assert d.scale_median_low_kg.iloc[-1] == d.scale_median_high_kg.iloc[-1] == 12
    assert "scale_status" not in source


def test_borderline_intervals_and_dense_support():
    d = table([8, 9, 11, 13, 5000])
    assert w.review_unit_scale(d, GROUP, 4).scale_status.iloc[-1] == "review high"
    r = w.review_unit_scale(d, GROUP, **OPTIONS).iloc[-1]
    assert r.scale_status == "unstable reference"
    assert (r.scale_median_low_kg, r.scale_median_kg, r.scale_median_high_kg) == (9, 10, 11)
    d = table([8, 9, 11, 13, 5400])
    assert w.review_unit_scale(d, GROUP, 4).scale_status.iloc[-1] == "review high"
    assert w.review_unit_scale(d, GROUP, **OPTIONS).scale_status.iloc[-1] == "unstable reference"
    d = table([10] * 8 + [10000])
    basic = w.review_unit_scale(d, GROUP)
    guarded = w.review_unit_scale(d, GROUP, **OPTIONS)
    pd.testing.assert_frame_equal(basic, guarded[basic.columns])
    assert guarded.scale_median_low_kg.isna().all()


def test_copies_do_not_supply_history_or_distort_medians():
    d = table([9, 11, 12, 13, 12000])
    d = pd.concat([d, d.iloc[[4, 4, 2, 2, 2]]])
    frozen = d.copy()
    out = w.review_unit_scale(d, GROUP, **OPTIONS)
    pd.testing.assert_frame_equal(d, frozen)
    assert out.index.equals(d.index)
    assert out.scale_reference_n.eq(4).all()
    assert out.scale_status.eq("review high").sum() == 3
    assert out.scale_median_kg.loc[4].eq(11.5).all()
    shuffled = w.review_unit_scale(d.sample(frac=1, random_state=73), GROUP, **OPTIONS)
    pd.testing.assert_frame_equal(out.sort_index(), shuffled.sort_index())
    too_few = w.review_unit_scale(d.drop(index=1), GROUP, **OPTIONS)
    assert too_few.scale_status.eq("insufficient peers").all()


def test_conflicting_and_missing_events_do_not_vote():
    d = table([10, 11, 12, 13, 12000, 9, 8, 7])
    d.loc[5, "trip_id"] = d.loc[1, "trip_id"]
    d.loc[6, "trip_id"] = "  "
    d.loc[7, "trip_id"] = pd.NA
    result = w.review_unit_scale(d, GROUP, **OPTIONS)
    assert result.scale_status.iloc[[1, 5]].eq("conflicting event").all()
    assert result.scale_status.iloc[[6, 7]].eq("missing event key").all()
    assert result.scale_reference_n.iloc[4] == 3
    assert result.scale_status.iloc[4] == "insufficient peers"
    assert result.scale_median_kg.isna().all()


def test_composite_keys_and_support_are_local():
    d = table([11, 12, 13, 14, 12000])
    d["ticket"] = ["a", "b", "a", "b", "c"]
    d["route"] = [1, 1, 2, 2, 2]
    other = d.assign(village_name="B", quantity_kg=500)
    both = pd.concat([d, other], ignore_index=True)
    r = w.review_unit_scale(both, GROUP, event_keys=["route", "ticket"], sparse_minimum_peers=4)
    assert r.scale_reference_n.eq(4).all()
    assert r.scale_status.eq("review high").sum() == 1
    assert r.scale_median_kg.iloc[-1] == 500
    d["quantity_kg_imputed"] = [False, True, False, False, False]
    assert w.review_unit_scale(d, GROUP, **OPTIONS).scale_status.iloc[-1] == "insufficient peers"


@pytest.mark.parametrize("missing", ["village_name", "trip_id"])
def test_missing_columns_and_empty_tables(missing):
    d = table([1] * 8).drop(columns=missing)
    out = w.review_unit_scale(d, GROUP, **OPTIONS)
    expected = "missing group" if missing in GROUP else "missing event key"
    assert out.scale_status.eq(expected).all()
    assert w.review_unit_scale(d.iloc[:0], GROUP, **OPTIONS).empty
    raw = pd.DataFrame({"village": ["A"], "quantity": [1], "unit": ["kg"]})
    r = w.clean(raw, units={"scale_group_by": GROUP, "scale_event_keys": ["trip_id"]})
    assert any("event key" in m for m in r.run_metadata["skips"])


@pytest.mark.parametrize(
    "keys,minimum",
    [
        ([], 4),
        (["trip_id"], 3),
        (["trip_id"], 8),
        (["trip_id"], 9),
        (["wdk_row_id"], 4),
        (["village_name"], 4),
        ([""], 4),
        (["  "], 4),
        (["trip_id", "trip_id"], 4),
    ],
)
def test_invalid_short_history_policy(keys, minimum):
    with pytest.raises(ConfigurationError):
        w.review_unit_scale(table([9]), GROUP, event_keys=keys, sparse_minimum_peers=minimum)
    with pytest.raises(ConfigurationError):
        w.Config.resolve(
            units=dict(
                scale_group_by=GROUP, scale_event_keys=keys, scale_sparse_minimum_peers=minimum
            )
        )


def test_policy_roundtrip_and_review(tmp_path):
    source = Path("datasets/examples/short-history.csv")
    cfg = w.Config.resolve("examples/short-history.yaml")
    policy = tmp_path / "saved.yaml"
    policy.write_text(cfg.yaml(), encoding="utf8")
    r = w.Pipeline.from_yaml(policy).run(source)
    assert r.run_metadata["unit_scale_status"] == {
        "checked": 9,
        "review high": 1,
        "unstable reference": 1,
    }
    assert r.cleaned_data.scale_reference_n.eq(4).all()
    assert r.cleaned_data.quantity_kg.iloc[5] == 12000
    assert r.cleaned_data.record_id.iloc[5] == "006"
    assert r.quality_score == w.clean(source).quality_score
    pd.testing.assert_frame_equal(r.restore(), w.load(source))
    issues = r.unresolved_issues.query('rule_id=="UNIT-SCALE"')
    assert issues.wdk_row_id.tolist() == ["WDK-000006"]
    assert "4 other distinct events" in issues.message.iloc[0]
    assert "stability" in issues.method.iloc[0]
    assert "scale_median_low_kg" in set(r.audit_log.output_column)
    assert (
        w.clean(
            source,
            cfg,
            decisions=[dict(row_id="WDK-000006", action="exception", rule_id="UNIT-SCALE")],
        )
        .unresolved_issues.rule_id.ne("UNIT-SCALE")
        .all()
    )


def test_uniform_scale_error_is_not_identifiable():
    for mass in (0.012, 12, 12000):
        r = w.review_unit_scale(table([mass] * 6), GROUP, **OPTIONS)
        assert r.scale_status.eq("checked").all()
        assert r.scale_ratio.eq(1).all()
