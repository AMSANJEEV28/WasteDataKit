"""Dated evidence for the units actually entered in a collection register."""

from bisect import bisect_right
from datetime import date

import pandas as pd

from ..config import Dates, Units
from ..exceptions import ConfigurationError
from ..utils import ID
from .dates import parse_date


def resolve_instruments(frame: pd.DataFrame, policy: Units, dates: Dates):
    """Resolve source dates and keys before any conversion. Output one decision per row."""
    from .units import lookup

    register = policy.instrument_register
    if register is None:
        return
    protected = {
        "quantity_original",
        "unit_original",
        "quantity_kg",
        "quantity_l",
        "unit_status",
        "unit_conflict",
        "density_used_kg_per_l",
        "instrument_status",
        "instrument_declaration",
    }
    if protected.intersection(frame):
        raise ConfigurationError(
            "Run instrument checks on original readings. Rename any competing output columns."
        )
    if not {register.id_column, register.date_column} <= set(frame):
        raise ConfigurationError(
            "Map the instrument ID and observation date columns before checking units."
        )
    intervals: dict[str, list] = {}
    for index, rule in enumerate(register.declarations, 1):
        units = {lookup(label, policy) for label in rule.units}
        intervals.setdefault(rule.instrument_id, []).append(
            (rule.valid_from, rule.valid_to, index, units)
        )
    starts = {}
    for key, entries in intervals.items():
        entries.sort()
        starts[key] = [entry[0] for entry in entries]
    # Never select a nearest declaration across a gap, or infer IDs from other rows.
    for key, stamp in zip(frame[register.id_column], frame[register.date_column]):
        if pd.isna(key) or not str(key).strip():
            yield "missing instrument", None, None
            continue
        key = str(key)
        if key not in intervals:
            yield "unknown instrument", None, None
            continue
        parsed, tag = parse_date(stamp, dates.dayfirst, dates.excel_serial, dates.timezone)
        if tag != "ok":
            yield tag + " date", None, None
            continue
        day = date.fromisoformat(parsed[:10])
        pos = bisect_right(starts[key], day) - 1
        if pos < 0 or intervals[key][pos][1] < day:
            yield "outside dates", None, None
            continue
        _, _, index, units = intervals[key][pos]
        yield "in scope", index, units


def record_instruments(frame, config, issues, meta):
    """Record coverage even when ordinary validation is disabled. Avoid duplicate alerts."""
    counts = frame.instrument_status.value_counts().to_dict()
    meta["instrument_status"] = counts
    flagged = {r[ID] for r in issues if r["rule_id"] in {"WDK-005", "WDK-006", "WDK-007"}}
    reg = config.units.instrument_register
    for row, state in zip(frame[ID], frame.instrument_status):
        if state in {"matched", "no reading", "unparsed reading"}:
            continue
        if state in {"unit mismatch", "unresolved unit"} and row in flagged:
            continue
        column = (
            reg.date_column
            if "date" in state
            else reg.id_column
            if "instrument" in state
            else config.units.unit
        )
        issues.append(
            {
                ID: row,
                "rule_id": "INSTRUMENT",
                "severity": "warning",
                "column": column,
                "message": f"Instrument check returned {state}. Converted mass withheld.",
                "method": "dated source declaration",
                "review_status": "open",
                "recommendation": "Verify the dated register convention and source slip before changing the record.",
            }
        )
