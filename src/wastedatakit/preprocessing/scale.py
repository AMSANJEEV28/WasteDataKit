"""Retrospective evidence for possible scale changes in comparable mass readings."""

import math

import numpy as np
import pandas as pd

from ..exceptions import ConfigurationError
from ..utils import ID

FIELDS = ["scale_reference_n", "scale_median_kg", "scale_ratio", "scale_status"]


def _peer_median(values: np.ndarray) -> np.ndarray:
    """Compute exact medians excluding the row at each position in O(n log n)."""
    order = np.argsort(values, kind="stable")
    rank = np.empty(len(values), dtype=int)
    rank[order] = np.arange(len(values))
    sorted_values = values[order]
    left, right = (len(values) - 2) // 2, (len(values) - 1) // 2
    lower = sorted_values[left + (rank <= left).astype(int)]
    upper = sorted_values[right + (rank <= right).astype(int)]
    return lower + (upper - lower) / 2


def review_unit_scale(
    data: pd.DataFrame,
    group_by: list[str],
    minimum_peers: int = 8,
    factor: float = 1000.0,
    tolerance: float = 2.0,
) -> pd.DataFrame:
    """Append leave-one-out mass comparisons to a new table.

    Pass output from convert_units and explicit comparable grouping fields.
    Results include peer count, peer median kg, ratio and status. A ratio within
    a multiplicative tolerance of the factor or its inverse raises a suggestion.
    This retrospective check is unsuitable for forecasting features. It never
    replaces measurements. Invalid settings or output collisions raise
    ConfigurationError. Missing groups or unusable rows remain unassessed.
    """
    if (
        not isinstance(group_by, list)
        or not group_by
        or len(set(group_by)) != len(group_by)
        or not isinstance(minimum_peers, int)
        or minimum_peers < 2
        or not math.isfinite(factor)
        or not math.isfinite(tolerance)
        or not 1 <= tolerance < factor
    ):
        raise ConfigurationError(
            "Choose distinct groups, at least two peers and 1 ≤ tolerance < factor."
        )
    if set(FIELDS) & set(data):
        raise ConfigurationError("Scale results already exist. Run from the pre-screening table.")
    if not {"quantity_kg", "unit_status"}.issubset(data):
        raise ConfigurationError("Use convert_units before reviewing mass scales.")
    result = data.copy()
    frame = data.reset_index(drop=True)
    n = len(frame)
    status = np.full(n, "ineligible", dtype=object)
    count = np.zeros(n, dtype=int)
    median = np.full(n, np.nan)
    ratio = np.full(n, np.nan)
    x = pd.to_numeric(frame.quantity_kg, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
    eligible = (
        np.isfinite(x)
        & (x > 0)
        & frame.unit_status.eq("converted").fillna(False).to_numpy(dtype=bool)
    )
    for name in ("quantity_kg_imputed", "waste_quantity_imputed"):
        if name in frame:
            eligible &= ~frame[name].fillna(False).eq(True).to_numpy(dtype=bool)
    status[eligible] = "missing group"
    if set(group_by).issubset(frame):
        for k in group_by:
            eligible &= (
                frame[k].astype("string").str.strip().ne("").fillna(False).to_numpy(dtype=bool)
            )
        subset = frame.loc[eligible, group_by]
        for _, group in subset.groupby(group_by, observed=True, sort=False):
            positions = group.index.to_numpy(dtype=int)
            count[positions] = len(group) - 1
            if len(group) <= minimum_peers:
                status[positions] = "insufficient peers"
                continue
            reference = _peer_median(x[positions])
            median[positions] = reference
            with np.errstate(over="ignore", under="ignore"):
                r = x[positions] / reference
            ok = np.isfinite(r) & (r > 0)
            ratio[positions] = np.where(ok, r, np.nan)
            status[positions] = np.where(ok, "checked", "unrepresentable ratio")
            status[positions[ok & (r >= factor / tolerance) & (r <= factor * tolerance)]] = (
                "review high"
            )
            status[positions[ok & (r >= 1 / factor / tolerance) & (r <= tolerance / factor)]] = (
                "review low"
            )
    for col, values in zip(FIELDS, (count, median, ratio, status), strict=True):
        result[col] = values
    return result


def append_scale_findings(frame, issues):
    """Attach evidence to the review queue without changing assessed WDQS weight."""
    for _, row in frame[frame.scale_status.isin(["review high", "review low"])].iterrows():
        issues.append(
            dict(
                wdk_row_id=row[ID],
                rule_id="UNIT-SCALE",
                severity="warning",
                column="quantity_kg",
                method="peer median",
                review_status="open",
                message=f"{row.quantity_kg:.6g} kg is {row.scale_ratio:.5g} times the median of {int(row.scale_reference_n)} other readings ({row.scale_median_kg:.6g} kg).",
                recommendation="Check the source label, scale and exceptional events. No value has been replaced.",
            )
        )
