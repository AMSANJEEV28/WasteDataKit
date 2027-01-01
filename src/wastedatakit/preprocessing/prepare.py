"""Prepare canonical analysis columns while retaining originals in the source snapshot."""

import numpy as np
import pandas as pd

from ..exceptions import ConfigurationError
from ..utils import ID, row_ids
from .categories import standardize_categories
from .columns import SCHEMA, standardize_columns
from .dates import parse_date
from .text import normalize_text, statuses
from .units import convert_units, parse_number


def prepare(raw, c, audit, decisions=True):
    df = standardize_columns(raw, c.columns).reset_index(drop=True)
    mapping = pd.DataFrame(
        df.attrs["mapping"],
        columns=[
            "original",
            "suggested",
            "method",
            "similarity",
            "unit",
            "status",
            "alternatives",
            "reason",
        ],
    )
    audit.stages.append("columns")
    for r in mapping.itertuples():
        if r.status == "excluded" or (r.status == "apply" and r.original != r.suggested):
            audit.event(
                None,
                r.original,
                r.suggested,
                "columns",
                r.original,
                r.suggested if r.status != "excluded" else None,
                r.method,
                "manual" if r.method == "manual" else "deterministic",
            )
    fields = list(df)
    df[ID] = row_ids(len(df))
    if decisions:
        for decision in c.decisions:
            rid = decision["row_id"]
            col = decision.get("column", "")
            action = decision["action"]
            mask = df[ID].eq(rid)
            if not mask.any() or col == ID:
                raise ConfigurationError("Invalid review row or reserved field.")
            old = df.loc[mask, col].iloc[0] if col in df else None
            if action == "correct":
                if col not in fields or col == "geometry":
                    raise ConfigurationError("Edit a source field before processing.")
                df[col] = df[col].astype(object)
                df.loc[mask, col] = decision["value"]
            audit.event(
                rid,
                col,
                col,
                "review",
                old,
                decision.get("value", old),
                decision.get("note", ""),
                "manual",
                action,
                decision.get("rule_id"),
            )
    base = df.copy()
    geo_names = {
        "country",
        "district",
        "state",
        "block",
        "gram_panchayat",
        "village_name",
        "ward_name",
        "locality",
    }
    for k in fields:
        if k == "geometry":
            continue
        s = df[k]
        if s.dtype.kind in "OUS":
            flags = statuses(s, c.general.markers)
            if k != "collection_status":
                mask = ~flags.isin(["observed", "confirmed_zero"])
                if mask.any():
                    df[k + "_status_raw"] = flags
                    df[k] = s.mask(mask)
            if c.general.normalize_text and k in geo_names | {
                "waste_category",
                "waste_stream",
                "quantity_unit",
                "collection_status",
                "measurement_basis",
            }:
                df[k] = df[k].map(
                    lambda v: normalize_text(
                        v, "title" if k in geo_names and c.general.title_case else None
                    )
                )
    audit.diff(base, df, "text", "Configured null codes and text formatting")
    diag: dict = {"numeric": {}, "dates": {}}
    if c.categories.enabled and c.categories.column in df:
        old = df
        df = standardize_categories(df, config=c.categories)
        df["waste_category_original"] = base[c.categories.column]
        audit.diff(old, df, "categories", "Versioned dictionary and review suggestions")
        for rid, x, y, m in zip(
            df[ID],
            df.waste_category_original,
            df.waste_category_standardized,
            df.category_match_method,
        ):
            if pd.notna(y) and str(x) != y:
                audit.event(
                    rid,
                    c.categories.column,
                    "waste_category_standardized",
                    "category_mapping",
                    x,
                    y,
                    "Exact material alias",
                    "manual" if m == "confirmed" else "dictionary",
                )
    if c.units.enabled and c.units.quantity in df:
        old = df
        df = convert_units(df, config=c.units, general=c.general, dates=c.dates)
        if c.units.instrument_register:
            audit.stages.append("instrument_check")
            for rid, label, state, ref in zip(
                df[ID], df.unit_original, df.instrument_status, df.instrument_declaration
            ):
                reason = (
                    "No applicable declaration"
                    if pd.isna(ref)
                    else f"Declaration {ref} in the run policy"
                )
                audit.event(
                    rid,
                    c.units.unit,
                    "instrument_status",
                    "instrument_check",
                    label,
                    state,
                    reason,
                    status="checked" if state == "matched" else "withheld",
                    rule="WDK-007" if state == "unit mismatch" else "INSTRUMENT",
                )
        diag["numeric"][c.units.quantity] = df.unit_status
        audit.diff(old, df, "unit_conversion", "Declared dimension and unit factor")
    if c.general.numerical:
        old = df.copy()
        for k in fields:
            if k not in SCHEMA["numeric"] or (c.units.enabled and k == c.units.quantity):
                continue
            series = df[k]
            if pd.api.types.is_numeric_dtype(series):
                s = pd.Series("ok", index=df.index)
                s[series.isna()] = "missing"
                s[series.isin([np.inf, -np.inf])] = "infinite"
            else:
                parsed = [parse_number(x, c.general.decimal, c.general.thousands) for x in series]
                s = pd.Series([p["status"] for p in parsed], index=df.index, dtype=object)
                currencies = pd.Series(
                    [p["currency"] for p in parsed], index=df.index, dtype=object
                )
                if currencies.notna().any():
                    df[k + "_currency"] = currencies
                    if "currency" not in df:
                        df["currency"] = currencies
                    else:
                        s.loc[
                            currencies.notna() & df.currency.notna() & df.currency.ne(currencies)
                        ] = "invalid_unit"
                        df["currency"] = df.currency.fillna(currencies)
                for i, p in enumerate(parsed):
                    if p["unit"] and not (
                        (p["unit"] == "%" and k.endswith("_percent"))
                        or k.endswith("_" + p["unit"].lower())
                    ):
                        s.iat[i] = "invalid_unit"
                    if (
                        p["currency"]
                        and k not in {"price_per_kg", "user_fee_collected", "recycling_revenue"}
                        and not k.endswith("_cost")
                    ):
                        s.iat[i] = "invalid_unit"
                df[k] = [
                    p["value"] if status == "ok" else original
                    for p, status, original in zip(parsed, s, series)
                ]
            if k in {
                "population",
                "number_of_workers",
                "commercial_establishments",
                "institutional_establishments",
            }:
                s.loc[(pd.to_numeric(df[k], errors="coerce") % 1).fillna(0) != 0] = "fractional"
            diag["numeric"][k] = s
        audit.diff(old, df, "numerical", "Declared decimal and grouping separators")
    if c.dates.enabled:
        if c.dates.period_column:
            from .periods import expand_periods

            df = expand_periods(df, c.dates, audit)
        old = df.copy()
        for k in sorted(set(fields) & set(SCHEMA["dates"])):
            parsed_dates = [
                parse_date(
                    x,
                    c.dates.dayfirst,
                    c.dates.excel_serial,
                    c.dates.timezone,
                    k in ("collection_time", "collection_start", "collection_end"),
                )
                for x in df[k]
            ]
            df[k] = [v if tag == "ok" else raw for (v, tag), raw in zip(parsed_dates, df[k])]
            diag["dates"][k] = pd.Series([s for _, s in parsed_dates], index=df.index, dtype=object)
        audit.diff(old, df, "dates", "Declared calendar or unambiguous dates only")
    return df, base, fields, mapping, diag
