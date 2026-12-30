"""Duplicate evidence and explicit retention policies."""

from difflib import SequenceMatcher
from itertools import combinations

import numpy as np
import pandas as pd

from ..config import Duplicates
from ..exceptions import ConfigurationError
from ..utils import ID, numbers, row_ids


def detect_duplicates(
    data: pd.DataFrame, config: Duplicates | None = None, *, source_crs: str | None = None, **opts
) -> pd.DataFrame:
    """Return one row per member and evidence group. Near matching requires blocking."""
    c = config or Duplicates(**opts)
    df = data.reset_index(drop=True).copy()
    if ID not in df:
        df[ID] = row_ids(len(df))
    rows = []
    serial = 0
    fields = c.fields or [
        k
        for k in df
        if k != ID
        and k not in ("geometry", "quantity_original", "unit_original", "waste_category_original")
    ]

    def add(indices, kind, keys, score=100, status="review"):
        nonlocal serial
        serial += 1
        sub = df.iloc[list(indices)]
        conflict = [k for k in fields if k in sub and sub[k].astype(str).nunique() > 1]
        keep = sub[ID].loc[sub[fields].notna().sum(axis=1).idxmax()]
        for rid in sub[ID]:
            rows.append(
                dict(
                    wdk_row_id=rid,
                    group_id=f"D{serial:05}",
                    duplicate_type=kind,
                    matching_fields=", ".join(keys),
                    conflicting_fields=", ".join(conflict),
                    similarity=score,
                    suggested_retained=keep,
                    review_status=status,
                )
            )

    def equal(frame, keys, kind, complete=True):
        if not keys or not set(keys) <= set(frame):
            return
        block = frame[keys]
        if complete:
            block = block.dropna()
        repeated = block[block.duplicated(keep=False)]
        if not len(repeated):
            return
        nonlocal serial
        labels = repeated.groupby(keys, dropna=False, sort=False).ngroup()
        compare = df.loc[repeated.index, fields].astype("string").fillna("<null>")
        conflicts = compare.groupby(labels).nunique().gt(1)
        winners = df.loc[repeated.index, fields].notna().sum(axis=1).groupby(labels).idxmax()
        descriptions = {
            i: ", ".join(conflicts.columns[mask])
            for i, mask in zip(conflicts.index, conflicts.to_numpy())
        }
        preferred = df.loc[winners, ID].to_numpy()
        key_text = ", ".join(keys)
        for rid, gid in zip(df.loc[repeated.index, ID], labels):
            rows.append(
                dict(
                    wdk_row_id=rid,
                    group_id=f"D{serial + gid + 1:05}",
                    duplicate_type=kind,
                    matching_fields=key_text,
                    conflicting_fields=descriptions[gid],
                    similarity=100,
                    suggested_retained=preferred[gid],
                    review_status="review",
                )
            )
        serial += len(conflicts)

    if c.mode in ("exact", "semantic", "all"):
        equal(df, fields, "exact", False)
    if c.keys:
        equal(df, c.keys, "key")
    if c.mode in ("semantic", "all"):
        d = df.copy()
        if "waste_category_standardized" in d:
            d["waste_category"] = d.waste_category_standardized
        if "village_name" in d:
            d["village_name"] = d.village_name.astype("string").str.casefold()
        qty = next(
            (k for k in ("quantity_kg", "waste_collected_kg", "waste_generated_kg") if k in d), None
        )
        context = [
            k
            for k in (
                "trip_id",
                "batch_id",
                "household_id",
                "vehicle_id",
                "facility_id",
                "village_name",
                "collection_date",
                "waste_category",
                "measurement_basis",
            )
            if k in d
        ]
        if qty and (
            "trip_id" in context
            or "batch_id" in context
            or {"village_name", "collection_date"} <= set(context)
        ):
            d[qty] = numbers(d[qty]).round(10)
            equal(d, [*context, qty], "semantic")
    if c.mode in ("near", "all"):
        if not c.block_by or not set(c.block_by) <= set(df):
            raise ConfigurationError("Set block_by to existing blocking columns for near matching.")
        spatial = {"latitude", "longitude"} <= set(df)
        if spatial:
            from ..geo import table_crs
            from ..utils import require

            crs = table_crs(df, source_crs)
            coordinates = df[["longitude", "latitude"]].apply(numbers)
            if crs:
                project = require("pyproj", "geo").Transformer.from_crs(crs, 4326, always_xy=True)
                coordinates["longitude"], coordinates["latitude"] = project.transform(
                    coordinates.longitude.to_numpy(), coordinates.latitude.to_numpy()
                )
            # Without a reference system we can only compare exact coordinate equality.
        for _, part in df.groupby(c.block_by, sort=False):
            if len(part) > c.max_block:
                add(part.index, "block_limit", c.block_by, 0, "skipped")
                continue
            for i, j in combinations(part.index, 2):
                a, b = df.loc[i], df.loc[j]
                if "trip_id" in df and (
                    pd.isna(a.trip_id) or pd.isna(b.trip_id) or a.trip_id != b.trip_id
                ):
                    continue
                scores = []
                for k in ("village_name", "waste_category"):
                    if k in df:
                        scores.append(
                            100
                            * SequenceMatcher(
                                None, str(a[k]).casefold(), str(b[k]).casefold()
                            ).ratio()
                            if pd.notna(a[k]) and pd.notna(b[k])
                            else 0
                        )
                q = next((k for k in ("quantity_kg", "waste_collected_kg") if k in df), None)
                if q:
                    amounts = numbers(pd.Series([a[q], b[q]]))
                    if not np.isclose(amounts.iloc[0], amounts.iloc[1], rtol=c.tolerance, atol=0):
                        continue
                if "collection_date" in df:
                    ts = pd.to_datetime(
                        [a.collection_date, b.collection_date],
                        errors="coerce",
                        utc=True,
                        format="ISO8601",
                    )
                    if ts.isna().any() or abs((ts[1] - ts[0]).total_seconds()) > c.seconds:
                        continue
                if spatial:
                    from ..geo import geodesic

                    first, second = coordinates.loc[i], coordinates.loc[j]
                    if first.isna().any() or second.isna().any():
                        continue
                    if crs:
                        dist = geodesic(*first, *second)
                        if not np.isfinite(dist) or dist * 1000 > c.metres:
                            continue
                    elif not first.equals(second):
                        continue
                if (scores or q) and min(scores or [100]) >= c.similarity:
                    add([i, j], "near", c.block_by, min(scores or [100]))
    return pd.DataFrame(
        rows,
        columns=[
            "wdk_row_id",
            "group_id",
            "duplicate_type",
            "matching_fields",
            "conflicting_fields",
            "similarity",
            "suggested_retained",
            "review_status",
        ],
    )


def retain(df, groups, action):
    out = df.copy()
    removed: dict = {}
    if action != "flag":
        for gid, g in groups[groups.review_status == "review"].groupby("group_id"):
            sub = out[out[ID].isin(g[ID]) & ~out[ID].isin(removed)]
            if len(sub) < 2:
                continue
            idx = sub.index[-1 if action == "last" else 0]
            if action == "most_complete":
                idx = sub.notna().sum(axis=1).idxmax()
            if action == "merge":
                if any(
                    sub[k].dropna().astype(str).nunique() > 1
                    for k in sub
                    if k != ID and not k.endswith("_status_raw")
                ):
                    continue
                for k in sub:
                    if pd.isna(out.at[idx, k]) and sub[k].notna().any():
                        out.at[idx, k] = sub[k].dropna().iloc[0]
            for rid in sub.drop(idx)[ID]:
                removed[rid] = out.at[idx, ID]
    return out[~out[ID].isin(removed)].copy(), removed
