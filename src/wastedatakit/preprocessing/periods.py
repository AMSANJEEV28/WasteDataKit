"""Explicit reporting calendars for local registers and fiscal statistical releases."""

import re
from datetime import date, timedelta
from typing import Literal

import pandas as pd

from ..config import Dates
from ..exceptions import ConfigurationError

START = "reporting_period_start"
END = "reporting_period_end"


def period_bounds(
    label: object,
    kind: Literal["month", "quarter", "year"] = "month",
    start_month: int = 1,
) -> tuple[str | None, str | None, str]:
    """Return inclusive ISO start, end and status under an explicit calendar.

    Month labels YYYY-MM and YYYY / MM always use calendar months. Quarter
    and annual labels use the year the fiscal cycle starts. A supplied range
    must agree with the calendar. Invalid source labels stay unresolved.
    """
    if kind not in ("month", "quarter", "year") or not 1 <= start_month <= 12:
        raise ConfigurationError("Use month, quarter or year with a start month from 1 to 12.")
    if pd.isna(label) or not str(label).strip():
        return None, None, "missing"
    value = str(label).strip().upper()
    invalid = (None, None, "invalid")
    if kind == "month":
        m = re.fullmatch(r"(\d{4})\s*[-/]\s*(\d{1,2})", value)
        if not m or not 1 <= int(m[2]) <= 12:
            return invalid
        year, month = int(m[1]), int(m[2])
        width = 1
    else:
        m = re.fullmatch(r"(?:FY\s*)?(\d{4})(?:\s*[-/]\s*(\d{4}|\d{2}))?(?:\s*Q([1-4]))?", value)
        if not m or bool(m[3]) != (kind == "quarter"):
            return invalid
        year = int(m[1])
        if m[2] and m[2] != f"{year + int(start_month != 1):04d}"[-len(m[2]) :]:
            return invalid
        month = start_month + 3 * (int(m[3] or 1) - 1)
        width = 3 if kind == "quarter" else 12
    try:
        if year == 0:
            return invalid
        offset = month - 1
        first = date(year + offset // 12, 1 + offset % 12, 1)
        last = date(year + (offset + width) // 12, 1 + (offset + width) % 12, 1) - timedelta(days=1)
        return first.isoformat(), last.isoformat(), "ok"
    except (OverflowError, ValueError):
        return invalid


def expand_periods(frame: pd.DataFrame, cfg: Dates, audit) -> pd.DataFrame:
    """Attach derived bounds without replacing source dates or the original period."""
    key = cfg.period_column
    if not key or key not in frame:
        raise ConfigurationError("Choose an existing mapped period column or disable expansion.")
    if {START, END, "period_status"} & set(frame):
        raise ConfigurationError(
            "Period fields already exist. Keep them or expand a separate extract."
        )
    bounds = [period_bounds(x, cfg.period_kind, cfg.year_start_month) for x in frame[key]]
    result = frame.copy()
    result[[START, END, "period_status"]] = pd.DataFrame(
        bounds, columns=[START, END, "period_status"], index=frame.index
    )
    audit.stages.append("calendar")
    for rid, raw, (begin, end, status) in zip(frame.wdk_row_id, frame[key], bounds):
        if status == "ok":
            for dest, derived in ((START, begin), (END, end)):
                audit.event(
                    rid,
                    key,
                    dest,
                    "calendar",
                    raw,
                    derived,
                    f"{cfg.period_kind} bounds under declared reporting calendar",
                )
    return result
