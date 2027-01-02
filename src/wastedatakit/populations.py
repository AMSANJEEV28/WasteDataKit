"""Measurement-specific reporting populations for jurisdiction-period tables."""

import math
import re

import numpy as np
import pandas as pd

from .config import General
from .exceptions import ConfigurationError, InvalidUnitError
from .preprocessing.text import statuses
from .preprocessing.units import parse_number

BASIS = ("kg/day", "tonne/day", "kg/period", "tonne/period")
_HINTS = {
    "tpd": "tonne/day",
    "tonnes_per_day": "tonne/day",
    "tonne_per_day": "tonne/day",
    "tonne_day": "tonne/day",
    "kg_day": "kg/day",
    "tonne": "tonne/period",
    "kg_per_day": "kg/day",
    "kg": "kg/period",
    "tonnes": "tonne/period",
}
_SUMMARY = [
    "period",
    "entity_field",
    "period_field",
    "generation_field",
    "outcome_field",
    "unit",
    "rows",
    "reporters",
    "generation_reporters",
    "paired_outcome",
    "paired_generation",
    "all_generation",
    "paired_pct",
    "mixed_population_pct",
    "change_pp",
]


def _measure(data, column, general):
    """Keep measurements separate from period keys, flags and non-numeric annotations."""
    states = statuses(data[column], general.markers).tolist()
    flags = column + "_imputed"
    if flags in data:
        mask = data[flags].astype("string").str.strip().str.casefold().fillna("")
        if not mask.isin(["true", "false", "1", "0"]).all():
            raise ConfigurationError(f"Use complete true/false indicators in {flags}.")
        for idx in np.flatnonzero(mask.isin(["true", "1"])):
            states[idx] = "imputed"
    values = np.full(len(data), np.nan)
    for i, raw in enumerate(data[column]):
        if states[i] not in ("observed", "confirmed_zero"):
            continue
        if isinstance(raw, (bool, np.bool_)):
            states[i] = "invalid"
            continue
        parsed = parse_number(raw, general.decimal, general.thousands)
        if parsed["status"] != "ok":
            states[i] = parsed["status"]
        elif parsed["unit"] or parsed["currency"]:
            states[i] = "annotated"
        elif parsed["value"] < 0:
            states[i] = "negative"
        else:
            values[i] = parsed["value"]
            states[i] = "observed"
    return values, states


def _total(series):
    try:
        return math.fsum(series)
    except OverflowError as exc:
        raise ValueError("Totals exceed the numeric range. Check units and magnitudes.") from exc


def _pct(numerator, denominator):
    pct = numerator / denominator * 100
    if not math.isfinite(pct):
        raise ValueError("Ratio exceeds the numeric range. Check the denominator.")
    return pct


def reporting_coverage(
    data: pd.DataFrame,
    *,
    entity: str,
    period: str,
    generated: str,
    outcome: str,
    unit: str,
    general: General | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compare two denominators for a single outcome. Return a summary and row ledger.

    Supply a wide table with a unique entity and period per row. Identify generation
    and one outcome by their column names and declare their shared unit as kg/day,
    tonne/day, kg/period or tonne/period. The optional General policy sets number
    separators and missing markers. Bare nonnegative measurements are eligible.
    Generation must be positive. Imputed cells with WDK indicators are withheld.
    A ratio using all rows is reported only when every row has valid generation.
    No missing outcome is filled. Ratios can exceed 100%. See the reporting coverage
    guide for assumptions, exclusion reasons and the treatment of absent entities.

    Raises ConfigurationError on ambiguous columns, duplicate keys or missing IDs,
    InvalidUnitError on incompatible declarations and ValueError on numeric overflow.
    """
    cols = [entity, period, generated, outcome]
    if len(set(cols)) != 4 or not data.columns.is_unique or not set(cols) <= set(data):
        raise ConfigurationError(
            "Choose four distinct, present fields in a table with unique headers."
        )
    if unit not in BASIS:
        raise InvalidUnitError("Specify a common mass basis of " + ", ".join(BASIS) + ".")
    for name in [generated, outcome]:
        field = re.sub("[^a-z0-9]+", "_", name.casefold()).strip("_")
        if (
            field.split("_")[-1] in {"g", "lb", "l", "litres", "volume", "pct", "percent"}
            or "%" in name
        ):
            raise InvalidUnitError("Standardise both fields to the declared mass basis first.")
        for suffix, expected in _HINTS.items():
            if (field == suffix or field.endswith("_" + suffix)) and unit != expected:
                raise InvalidUnitError(f"Review the declared basis. {name} suggests {expected}.")
    policy = general or General()
    if policy.decimal == policy.thousands:
        raise ConfigurationError("Use distinct decimal and thousands separators.")
    raw = data.reset_index(drop=True)
    ledger = pd.DataFrame({"source_position": np.arange(1, len(raw) + 1)})
    for role, key in [("entity", entity), ("period", period)]:
        labels = raw[key].astype("string").str.strip()
        if not statuses(raw[key], policy.markers).isin(["observed", "confirmed_zero"]).all():
            raise ConfigurationError("Provide nonempty entity and period keys on every row.")
        ledger[role + "_source"] = raw[key]
        ledger[role] = labels
    if ledger.duplicated(["entity", "period"]).any():
        raise ConfigurationError(
            "Resolve repeated entity-period keys before comparing populations."
        )
    if ledger.entity.str.casefold().isin(["total", "grand total", "subtotal"]).any():
        raise ConfigurationError(
            "Remove aggregate rows from the analysis copy and preserve the source."
        )
    ledger["unit"] = unit
    for role, key in [("generation", generated), ("outcome", outcome)]:
        ledger[role + "_source"] = raw[key]
        ledger[role], ledger[role + "_status"] = _measure(raw, key, policy)
    zero = ledger.generation.eq(0)
    ledger.loc[zero, "generation_status"] = "zero denominator"
    ledger["paired"] = ledger.generation.gt(0) & ledger.outcome.notna()
    summaries = []
    for stamp, group in ledger.groupby("period", sort=False):
        paired = group.loc[group.paired]
        available = int(group.generation.gt(0).sum())
        total = _total(group.generation) if available == len(group) else None
        top = _total(paired.outcome) if len(paired) else None
        bottom = _total(paired.generation) if len(paired) else None
        ratio = _pct(top, bottom) if bottom is not None else None
        diagnostic = _pct(top, total) if total is not None and top is not None else None
        change = ratio - diagnostic if diagnostic is not None else None
        summaries.append(
            [
                stamp,
                entity,
                period,
                generated,
                outcome,
                unit,
                len(group),
                len(paired),
                available,
                top,
                bottom,
                total,
                ratio,
                diagnostic,
                change,
            ]
        )
    return pd.DataFrame(summaries, columns=_SUMMARY), ledger
