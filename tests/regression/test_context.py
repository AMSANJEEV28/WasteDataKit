import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.exceptions import SpatialValidationError


def test_no_angular_inference():
    d = pd.DataFrame({"latitude": [3000000], "longitude": [400000]})
    r = w.validate(d)
    assert r.explain("WDK-061")["failed"] == 1
    assert r.explain("WDK-056")["evaluated"] == 0
    p = d.assign(crs="EPSG:32643")
    assert w.validate(p).explain("WDK-056")["evaluated"] == 0
    assert w.validate_geo(p).data.coordinate_status.tolist() == ["valid"]
    with pytest.raises(SpatialValidationError):
        w.validate_geo(p, source_crs="EPSG:4326")


def test_reject_mixed_crs():
    d = pd.DataFrame({"latitude": [1, 2], "longitude": [1, 2], "crs": ["EPSG:32643", "EPSG:4326"]})
    with pytest.raises(SpatialValidationError):
        w.validate_geo(d)


def test_boundary_exclusion():
    d = pd.DataFrame({"boundary_status": ["boundary", "inside"], "within_boundary": [False, True]})
    assert w.validate(d).explain("WDK-060")["failed"] == 1


def test_near_uses_declared_distance():
    d = pd.DataFrame(
        {
            "latitude": [3000000, 3000001],
            "longitude": [400000, 400001],
            "village_name": ["a", "a"],
            "batch_id": ["1", "1"],
        }
    )
    opts = dict(mode="near", block_by=["batch_id"])
    assert w.detect_duplicates(d, **opts).empty
    assert len(w.detect_duplicates(d, source_crs="EPSG:32643", **opts)) == 2
    d["waste_collected_kg"] = ["bad", None]
    assert w.detect_duplicates(d, source_crs="EPSG:32643", **opts).empty


def test_one_digit_hour():
    assert w.parse_date("9:05:02", time_only=True) == ("09:05:02", "ok")
