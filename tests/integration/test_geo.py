import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.exceptions import SpatialValidationError
from wastedatakit.geo import geometry_review, nearest_facility, projected_distance, zone_topology
from wastedatakit.synthetic import synthetic_geo


def test_spatial(tmp_path):
    p = synthetic_geo(tmp_path)
    b, z = p / "boundary.geojson", p / "zones.geojson"
    data = w.load(p / "survey.csv")
    assert w.validate_geo(data, boundary=b).data.coordinate_status.eq("unknown CRS").all()
    r = w.validate_geo(data, boundary=b, zones=z, source_crs="EPSG:4326")
    assert r.data.boundary_status.tolist()[:3] == ["inside", "boundary", "outside"]
    assert r.data.zone_status.iloc[3] == "conflict" and r.data.zone_status.iloc[-1] == "overlap"
    assert len(w.load(z)) == 11 and zone_topology(z, b)["gap"].is_empty
    assert not zone_topology(z)["overlaps"]
    assert len(w.aggregate_opz(r.data.assign(test_kg=1), "test_kg", "point")) > 1
    assert geometry_review(w.load(z), True).valid.all()
    a = w.load(p / "collection_points.geojson")
    assert nearest_facility(a, p / "facilities.geojson", 32643).straight_km.min() > 0
    assert projected_distance(a, a, 32643).sum() == 0
    with pytest.raises(SpatialValidationError):
        projected_distance(a, a, 4326)
    assert 110 < w.geodesic(0, 0, 1, 0) < 112
    for ext in ["geojson", "gpkg"]:
        assert len(w.load(w.write_table(a, p / ("out." + ext)))) == 11
    report = w.clean(data, geo={"boundary": str(b), "zones": str(z), "source_crs": "EPSG:4326"})
    assert {"WDK-060", "WDK-064", "WDK-065"} <= set(report.unresolved_issues.rule_id)


def test_features():
    d = pd.DataFrame(
        {
            "waste_generated_kg": [10, 30, 20],
            "population": [5, 0, 5],
            "waste_collected_kg": [6, 5, 4],
            "collection_date": ["2026-01-03", "2026-01-02", "2026-01-01"],
        }
    )
    out, log = w.engineer(d, days=2, window=2)
    assert out.per_capita_daily_generation.iloc[0] == 1 and pd.isna(
        out.per_capita_daily_generation.iloc[1]
    )
    assert out.lag.iloc[0] == 5 and out.rolling_mean.iloc[0] == 4.5
    assert log.status.str.startswith("Missing").any()
