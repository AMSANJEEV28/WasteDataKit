"""Retrospective evidence for possible scale changes in comparable mass readings."""

import math
from numbers import Real

import numpy as np
import pandas as pd

from ..exceptions import ConfigurationError
from ..utils import ID

FIELDS = ["scale_reference_n", "scale_median_kg", "scale_ratio", "scale_status"]
BOUNDS = ["scale_median_low_kg", "scale_median_high_kg"]


def check_scale_settings(groups, minimum, factor, tolerance, event_keys, sparse_minimum):
    """Validate the shared Python and project policy without looking at any records."""
    if (
        not isinstance(groups, list)
        or not groups
        or not isinstance(event_keys, list)
        or any(not isinstance(k, str) or not k.strip() for k in groups + event_keys)
        or len(set(groups + event_keys)) != len(groups + event_keys)
        or ID in event_keys
    ):
        raise ConfigurationError(
            "Use distinct, non-empty group and event fields. Use source event keys, not wdk_row_id."
        )
    if (
        type(minimum) is not int
        or minimum < 2
        or not all(
            isinstance(v, Real) and not isinstance(v, bool) and math.isfinite(v)
            for v in (factor, tolerance)
        )
        or not 1 <= tolerance < factor
        or not math.isfinite(factor * tolerance)
    ):
        raise ConfigurationError(
            "Choose at least two peers and finite scale limits with 1 ≤ tolerance < factor."
        )
    if sparse_minimum is not None and (
        type(sparse_minimum) is not int or not 4 <= sparse_minimum < minimum or not event_keys
    ):
        raise ConfigurationError(
            "For short histories, declare source event keys and a lower minimum of at least "
            "four, below the regular minimum."
        )


def _references(values: np.ndarray, limited: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Exclude each target. Optionally bound the median after one further deletion."""
    order = np.argsort(values, kind="stable")
    rank = np.empty(len(values), dtype=int)
    rank[order] = np.arange(len(values))
    ordered = values[order]

    def middle(n: int, shift: int = 0) -> np.ndarray:
        # Each peer index past the target needs to skip one slot in the sorted array.
        left, right = (n - 1) // 2 + shift, n // 2 + shift
        lo = ordered[left + (rank <= left)]
        hi = ordered[right + (rank <= right)]
        return lo + (hi - lo) / 2

    peers = len(values) - 1
    reference = middle(peers)
    if limited:
        # Deleting the largest/smallest peer gives the smallest/largest median.
        return reference, middle(peers - 1), middle(peers - 1, 1)
    return reference, reference, reference


def _peer_median(values: np.ndarray) -> np.ndarray:
    """Median of the other readings at each position, including ties."""
    return _references(values, False)[0]


def _classify(values, reference, lower, upper, factor, tolerance):
    """Require the complete ratio interval to support a single decision."""
    with np.errstate(over="ignore", under="ignore", divide="ignore"):
        ratio = values / reference
        low = values / upper
        high = values / lower
    result = np.full(len(values), "checked", dtype=object)
    for name, start, end in (
        ("review high", factor / tolerance, factor * tolerance),
        ("review low", 1 / factor / tolerance, tolerance / factor),
    ):
        overlaps = (high >= start) & (low <= end)
        result[overlaps] = "unstable reference"
        result[(low >= start) & (high <= end)] = name
    result[(low <= 0) | ~np.isfinite(high)] = "unrepresentable ratio"
    return np.where((ratio > 0) & np.isfinite(ratio), ratio, np.nan), result


def _present(frame, names):
    mask = np.ones(len(frame), dtype=bool)
    for name in names:
        if name not in frame:
            return np.zeros(len(frame), dtype=bool)
        mask &= frame[name].astype("string").str.strip().ne("").fillna(False).to_numpy(dtype=bool)
    return mask


def _event_index(frame, eligible, keys, x, status):
    """Map each usable source position to one vote per event, or abstain on disagreement."""
    keys_frame = frame.loc[eligible, keys]
    codes = keys_frame.groupby(keys, observed=True, sort=False).ngroup()
    masses = pd.Series(x[keys_frame.index], index=keys_frame.index)
    conflict = masses.groupby(codes, sort=False).transform("nunique").gt(1)
    status[codes.index[conflict]] = "conflicting event"
    valid = codes[~conflict]
    return valid.index.to_series().groupby(valid, sort=False).transform("min")


def review_unit_scale(
    data: pd.DataFrame,
    group_by: list[str],
    minimum_peers: int = 8,
    factor: float = 1000.0,
    tolerance: float = 2.0,
    *,
    event_keys: list[str] | None = None,
    sparse_minimum_peers: int | None = None,
) -> pd.DataFrame:
    """Append retrospective mass comparisons to a copy of convert_units output.

    Declare comparable groups in group_by. The reference excludes the target.
    With event_keys, identical measurements of one event count once per group.
    A missing key or conflicting masses with one key prevent comparison.
    With sparse_minimum_peers (at least four, below minimum_peers), also test
    smaller groups of distinct events. Their median bounds reflect omission of
    any one other event. A ratio interval wholly within factor or its inverse
    up to the tolerance multiplier prompts review. Crossing a limit abstains.

    Returns peer count, median kg, ratio, status and optional median bounds.
    Raises ConfigurationError for unsafe settings or output collisions. This
    never replaces readings. Keep retrospective evidence out of forecasting.
    """
    keys = [] if event_keys is None else event_keys
    check_scale_settings(group_by, minimum_peers, factor, tolerance, keys, sparse_minimum_peers)
    columns = FIELDS + (BOUNDS if sparse_minimum_peers is not None else [])
    if set(columns) & set(data):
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
    outputs = [count, median, ratio, status]
    if sparse_minimum_peers is not None:
        bounds = [np.full(n, np.nan), np.full(n, np.nan)]
        outputs.extend(bounds)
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
    eligible &= _present(frame, group_by)
    if keys:
        status[eligible] = "missing event key"
        eligible &= _present(frame, keys)
    representatives = None
    positions = np.flatnonzero(eligible)
    if keys and len(positions):
        representatives = _event_index(frame, eligible, group_by + keys, x, status)
        positions = representatives.unique()
    if len(positions):
        subset = frame.loc[positions, group_by]
        groups = subset.groupby(group_by, observed=True, sort=False)
        for _, group in groups:
            ix = group.index.to_numpy(dtype=int)
            peers = len(ix) - 1
            count[ix] = peers
            if peers < (sparse_minimum_peers or minimum_peers):
                status[ix] = "insufficient peers"
                continue
            limited = peers < minimum_peers
            if limited:
                ref, low, high = _references(x[ix], True)
                bounds[0][ix], bounds[1][ix] = low, high
            else:
                ref = low = high = _peer_median(x[ix])
            median[ix] = ref
            ratio[ix], status[ix] = _classify(x[ix], ref, low, high, factor, tolerance)
    for col, values in zip(columns, outputs, strict=True):
        if representatives is not None and len(representatives):
            values[representatives.index] = values[representatives.to_numpy(dtype=int)]
        result[col] = values
    return result


def append_scale_findings(frame, issues, *, keyed=False, sparse=False):
    """Attach evidence to the review queue without changing assessed WDQS weight."""
    for _, row in frame[frame.scale_status.isin(["review high", "review low"])].iterrows():
        limited = sparse and pd.notna(row.scale_median_low_kg)
        noun = "other distinct events" if keyed else "other readings"
        message = (
            f"{row.quantity_kg:.6g} kg is {row.scale_ratio:.5g} times the median of "
            f"{int(row.scale_reference_n)} {noun} ({row.scale_median_kg:.6g} kg)."
        )
        if limited:
            message += (
                " Short history. Omitting any one other event keeps the flag. "
                f"Peer medians range from {row.scale_median_low_kg:.6g} "
                f"to {row.scale_median_high_kg:.6g} kg."
            )
        issues.append(
            dict(
                wdk_row_id=row[ID],
                rule_id="UNIT-SCALE",
                severity="warning",
                column="quantity_kg",
                method="peer median with stability check" if limited else "peer median",
                review_status="open",
                message=message,
                recommendation="Check the source label, scale and exceptional events. No value has been replaced.",
            )
        )
