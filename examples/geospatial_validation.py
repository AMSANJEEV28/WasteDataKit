"""Illustrate zone boundaries and tied assignments."""

from pathlib import Path

import wastedatakit as wdk

p = Path("datasets/geospatial")
result = wdk.validate_geo(
    wdk.load(p / "survey.csv"),
    source_crs="EPSG:4326",
    boundary=p / "boundary.geojson",
    zones=p / "zones.geojson",
)
print(result.summary())
assert result.data.zone_status.eq("overlap").sum() == 1
