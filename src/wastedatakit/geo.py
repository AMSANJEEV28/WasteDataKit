"""Local CRS-aware operations. No coordinate is geocoded or sent to a service."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from .exceptions import SpatialValidationError
from .utils import ID, numbers, require, row_ids


@dataclass
class SpatialResult:
    data: pd.DataFrame
    history: list
    points: Any = None

    def summary(self) -> dict:
        return {
            k: self.data[k].value_counts(dropna=False).to_dict()
            for k in ("coordinate_status", "boundary_status", "zone_status")
            if k in self.data
        }


def embedded_crs(data: pd.DataFrame):
    """Read a geometry CRS without confusing a tabular crs column with metadata."""
    value = getattr(data, "crs", None)
    return None if isinstance(value, pd.Series) else value


def table_crs(data: pd.DataFrame, declared=None):
    """Resolve one homogeneous CRS or return no CRS, rejecting contrary declarations."""
    known = embedded_crs(data)
    labels = data["crs"].dropna().astype(str).unique() if "crs" in data else []
    if len(labels) > 1:
        raise SpatialValidationError("Split rows with different coordinate reference systems.")
    values = [str(x) for x in (known, declared, *labels) if x is not None and str(x).strip()]
    if len(set(values)) > 1:
        pyproj = require("pyproj", "geo")
        if any(pyproj.CRS(x) != pyproj.CRS(values[0]) for x in values[1:]):
            raise SpatialValidationError(
                "Declared CRS conflicts with source data. Transform explicitly."
            )
    if not known and not declared and "crs" in data and data["crs"].isna().any():
        return None
    return values[0] if values else None


def _layer(source):
    from .io import load

    layer = source.copy() if hasattr(source, "geometry") else load(source)
    if getattr(layer, "crs", None) is None:
        raise SpatialValidationError("Declare the polygon or facility CRS before overlay.")
    return layer


def geometry_review(layer, repair_preview: bool = False) -> pd.DataFrame:
    """Inspect invalidity and duplicates. Preview repairs without changing the source."""
    sh = require("shapely", "geo")
    s = layer.geometry
    result = pd.DataFrame(
        {
            "valid": s.is_valid,
            "empty": s.is_empty | s.isna(),
            "reason": sh.is_valid_reason(s.array),
            "type": s.geom_type,
            "duplicate": s.to_wkb().duplicated(keep=False),
        }
    )
    if repair_preview:
        result["repair_preview"] = s.make_valid()
    return result


def zone_topology(zones, boundary=None) -> dict:
    """Find positive-area overlaps and coverage gaps in native coordinates."""
    z = _layer(zones)
    hits = []
    for i, shape in enumerate(z.geometry):
        if shape is None or not shape.is_valid:
            continue
        for j in z.sindex.query(shape, predicate="intersects"):
            if (
                i < j
                and z.geometry.iloc[j].is_valid
                and shape.intersection(z.geometry.iloc[j]).area > 0
            ):
                hits.append((i, int(j)))
    gap = (
        _layer(boundary).to_crs(z.crs).geometry.union_all().difference(z.geometry.union_all())
        if boundary is not None
        else None
    )
    return {"overlaps": hits, "gap": gap}


def validate_geo(
    data: pd.DataFrame,
    latitude: str = "latitude",
    longitude: str = "longitude",
    source_crs=None,
    boundary=None,
    zones=None,
    tolerance_m: float = 0,
    include_boundary: bool = True,
    precision: int | None = None,
    zone_column: str = "opz_id",
) -> SpatialResult:
    """Classify local points against optional polygons without replacing assignments."""
    gpd = require("geopandas", "geo")
    sh = require("shapely", "geo")
    df = data.reset_index(drop=True).copy()
    if ID not in df:
        df[ID] = row_ids(len(df))
    crs = table_crs(data, source_crs)
    if not crs:
        df["coordinate_status"] = "unknown CRS"
        return SpatialResult(df, ["Overlay skipped. Declare source CRS."])
    crs = require("pyproj", "geo").CRS(crs)
    history = [f"Source {crs.to_string()}"]
    if "geometry" in df:
        points = gpd.GeoDataFrame(df.copy(), geometry="geometry", crs=crs)
        ok = points.is_valid & ~points.is_empty & points.geom_type.eq("Point")
        x, y = points.geometry.where(ok).x, points.geometry.where(ok).y
        df["geometry_valid"] = points.is_valid
        df["geometry_duplicate"] = points.geometry.to_wkb().duplicated(keep=False)
    elif {latitude, longitude} <= set(df):
        x, y = numbers(df[longitude]), numbers(df[latitude])
        ok = x.notna() & y.notna()
        points = gpd.GeoDataFrame({ID: df[ID]}, geometry=gpd.points_from_xy(x, y), crs=crs)
    else:
        raise SpatialValidationError("Provide geometry or a complete coordinate pair.")
    missing = x.isna() | y.isna()
    if crs.is_geographic:
        ok &= x.between(-180, 180) & y.between(-90, 90)
    df["coordinate_status"] = np.select(
        [missing, ~ok, (x == 0) & (y == 0)], ["missing", "invalid", "zero pair"], default="valid"
    )
    df["repeated_gps"] = pd.DataFrame({"x": x, "y": y}).duplicated(keep=False) & ok
    if precision is not None:
        df["low_precision"] = (x.round(precision - 1) == x) | (y.round(precision - 1) == y)
    if "village_name" in df:
        df["gps_admin_conflict"] = df.groupby([x, y]).village_name.transform("nunique") > 1
    p = points.loc[ok, [ID, "geometry"]].copy()
    if crs.is_geographic:
        if "latitude" not in df:
            df["latitude"] = y
        if "longitude" not in df:
            df["longitude"] = x
    for key, source in [("boundary", boundary), ("opz", zones)]:
        if source is None:
            continue
        layer = _layer(source)
        if (
            layer.empty
            or not layer.is_valid.all()
            or layer.is_empty.any()
            or not layer.geom_type.isin(["Polygon", "MultiPolygon"]).all()
        ):
            raise SpatialValidationError(
                "Use valid, non-empty polygons. Preview make_valid before applying changes."
            )
        history.append(f"{key}: {layer.crs} to {crs.to_string()}")
        layer = layer.to_crs(crs)
        if key == "boundary":
            shape = layer.geometry.union_all()
            inside = sh.contains(shape, p.geometry.array)
            on = sh.touches(shape, p.geometry.array)
            labels = pd.Series(
                np.select([inside, on], ["inside", "boundary"], default="outside"), index=p.index
            )
            if tolerance_m and len(p):
                metric = layer.estimate_utm_crs()
                if metric is None:
                    raise SpatialValidationError(
                        "Provide a study area within a suitable metric projection."
                    )
                dist = p.to_crs(metric).distance(layer.to_crs(metric).geometry.union_all())
                labels[(labels == "outside") & (dist <= tolerance_m)] = "tolerance"
                history.append(f"Boundary tolerance {tolerance_m} m in {metric}")
            df["boundary_status"] = labels.reindex(df.index, fill_value="missing")
            df["within_boundary"] = df.boundary_status.isin(
                ["inside", "tolerance"] + (["boundary"] if include_boundary else [])
            )
        else:
            if zone_column not in layer:
                raise SpatialValidationError(f"Supply polygon field {zone_column}.")
            right = layer[[zone_column, "geometry"]].rename(columns={zone_column: "_zone"})
            joined = gpd.sjoin(
                p, right, how="inner", predicate="intersects" if include_boundary else "within"
            )
            matches = joined.groupby(level=0)._zone.agg(lambda s: sorted(set(map(str, s))))
            matched = matches.reindex(df.index).map(lambda v: v if isinstance(v, list) else [])
            df["opz_matches"] = matched.map(" | ".join)
            df["assigned_opz_id"] = matched.map(lambda v: v[0] if len(v) == 1 else None)
            conflict = (
                (df[zone_column].notna() & df[zone_column].astype(str).ne(df.assigned_opz_id))
                if zone_column in df
                else pd.Series(False, index=df.index)
            )
            df["zone_status"] = np.select(
                [~ok, matched.str.len() == 0, matched.str.len() > 1, conflict],
                ["missing", "unassigned", "overlap", "conflict"],
                default="assigned",
            )
    return SpatialResult(df, history, p)


def geodesic(lon1, lat1, lon2, lat2):
    """WGS84 ellipsoidal straight-line distance in km, longitude first."""
    geod = require("pyproj", "geo").Geod(ellps="WGS84")
    return geod.inv(lon1, lat1, lon2, lat2)[2] / 1000


def projected_distance(a, b, metric_crs) -> pd.Series:
    """Pairwise planar distance in kilometres with a user-selected metre CRS."""
    crs = require("pyproj", "geo").CRS(metric_crs)
    if not crs.is_projected or crs.axis_info[0].unit_conversion_factor != 1:
        raise SpatialValidationError("Choose a projected CRS with metre units.")
    return _layer(a).to_crs(crs).distance(_layer(b).to_crs(crs), align=False) / 1000


def nearest_facility(points, facilities, metric_crs, route: Callable | None = None) -> pd.DataFrame:
    """Find nearest point by projected distance. Optional route callable is separate."""
    gpd = require("geopandas", "geo")
    crs = require("pyproj", "geo").CRS(metric_crs)
    if not crs.is_projected or crs.axis_info[0].unit_conversion_factor != 1:
        raise SpatialValidationError("Choose a local projected CRS in metres.")
    a, b = [_layer(layer).to_crs(crs) for layer in (points, facilities)]
    if b.empty:
        raise SpatialValidationError("Supply at least one facility.")
    b = b.reset_index(drop=True)
    b["facility_index"] = b.index
    out = gpd.sjoin_nearest(
        a, b[["geometry", "facility_index"]], how="left", distance_col="straight_m"
    )
    out["straight_km"] = out.straight_m / 1000
    if route:
        out["road_km"] = [
            route(p, b.geometry.iloc[int(i)]) for p, i in zip(out.geometry, out.facility_index)
        ]
    return out


def aggregate_opz(
    data: pd.DataFrame, mass: str, grain: str, by: str = "assigned_opz_id"
) -> pd.DataFrame:
    """Aggregate an explicitly declared grain and kg field with review counts."""
    if (
        not mass.endswith("_kg")
        or not grain
        or grain == "unspecified"
        or ("observation_grain" in data and not data.observation_grain.eq(grain).all())
    ):
        raise SpatialValidationError("Choose a kg field and a single explicit grain.")
    d = data.copy()
    d[mass] = numbers(d[mass])
    out = d.groupby(by, dropna=False)[mass].agg(
        records="size", observed="count", total_kg=lambda s: s.sum(min_count=1)
    )
    out["completeness_pct"] = 100 * out.observed / out.records
    if "zone_status" in d:
        out["zone_reviews"] = d.zone_status.ne("assigned").groupby(d[by], dropna=False).sum()
    return out.reset_index()
