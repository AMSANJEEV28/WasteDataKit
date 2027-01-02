"""A representable source mass may still overflow in a smaller target unit."""

import math

import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.exceptions import InvalidUnitError


def test_conversion_overflow_with_smaller_target():
    d = pd.DataFrame({"waste_quantity": ["1e308", "1.25"], "quantity_unit": ["kg", "kg"]})
    out = w.convert_units(d, target="mg")
    assert out.unit_status.tolist() == ["infinite", "converted"]
    assert out.waste_quantity.iloc[0] == "1e308"
    assert pd.isna(out.quantity_kg.iloc[0])
    assert out.quantity_kg.iloc[1] == 1.25
    with pytest.raises(InvalidUnitError):
        w.convert_value(10**500, "kg", "mg")


@pytest.mark.parametrize("factor", [0, -1, float("inf"), float("nan")])
def test_finite_physical_factors(factor):
    message = "positive" if math.isfinite(factor) else "finite_number"
    with pytest.raises(ValueError, match=message):
        w.convert_value(2, "kg", "bag", factors_kg={"bag": factor})
