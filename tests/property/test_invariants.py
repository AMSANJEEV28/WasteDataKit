import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

import wastedatakit as w
from wastedatakit.config import WEIGHTS
from wastedatakit.quality import weighted


@given(st.floats(min_value=-1e9, max_value=1e9, allow_nan=False, allow_infinity=False))
def test_physical_roundtrip(x):
    assert w.convert_value(w.convert_value(x, "kg", "g"), "g", "kg") == pytest.approx(
        x, abs=1e-10, rel=2e-15
    )


@given(st.text())
def test_text_idempotence(s):
    normal = w.normalize_text(s)
    assert normal == w.normalize_text(normal)


@given(
    st.lists(
        st.one_of(st.none(), st.floats(min_value=0, max_value=100, allow_nan=False)),
        min_size=6,
        max_size=6,
    )
)
def test_score_bounds(values):
    score, effective, _ = weighted(dict(zip(WEIGHTS, values)))
    if all(x is None for x in values):
        assert score is None
    else:
        assert 0 <= score <= 100
        assert sum(effective.values()) == pytest.approx(1)


@given(st.lists(st.integers(-99999, 99999), max_size=25))
@settings(max_examples=20, deadline=None)
def test_units_idempotent(xs):
    d = pd.DataFrame({"waste_quantity": xs, "quantity_unit": ["g"] * len(xs)})
    first = w.convert_units(d)
    second = w.convert_units(first)
    assert first.quantity_kg.tolist() == second.quantity_kg.tolist()
    assert d.waste_quantity.tolist() == xs


@given(st.integers(1, 100000))
@settings(max_examples=10, deadline=None)
def test_synthetic_repeats(seed):
    a = w.generate_synthetic(20, seed=seed)
    b = w.generate_synthetic(20, seed=seed)
    pd.testing.assert_frame_equal(a.corrupted, b.corrupted)
    pd.testing.assert_frame_equal(a.ground_truth, b.ground_truth)
