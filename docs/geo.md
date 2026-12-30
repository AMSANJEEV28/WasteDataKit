# Geospatial processing

Install the geo extra. See `examples/geospatial_validation.py` for a complete boundary and eleven-zone example. All layers in `datasets/geospatial` are fictional.

For geographic coordinates, longitude is x and latitude is y. Supply the verified `source_crs`. For tabular projected data explicitly name the easting and northing columns as the longitude and latitude arguments to `validate_geo`. Unknown CRS prevents overlay, distance-based matching and angular range checks. A named crs column must be homogeneous. Without a declaration, near matching requires exact coordinate equality when coordinates are present. A declaration conflicting with embedded geometry metadata is rejected. Check `SpatialResult.history` for transformations.

Inspect `coordinate_status`, `boundary_status`, `zone_status` and `assigned_opz_id`. Existing assignments stay available. Shared edges can match several polygons. Use `include_boundary` and `tolerance_m` to set the boundary policy. Review repeated points, precision and incompatible village names. A suspected reversal is never applied automatically.

| Operation in `wastedatakit.geo` | Interpretation |
| --- | --- |
| `geometry_review` | Inspect validity, empties and optional proposed repairs before editing. |
| `zone_topology` | Check overlap and gaps relative to a declared complete study area. |
| `geodesic` | WGS84 ellipsoidal kilometres, longitude first. |
| `projected_distance` | Pairwise kilometres in a suitable projected metre CRS. |
| `nearest_facility` | Nearest planar feature with optional separate routing callback. |
| `aggregate_opz` | Explicit kg total, coverage and zone reviews at a declared single grain. |

The explorer draws local coordinates without basemap requests. No road router is bundled. A callback is responsible for its own data handling and network behaviour. Protect coordinates. Inspect unassigned or conflicting records before using an aggregate for a later OPZ or MCDA analysis.
