"""Dimension tables and explicit numerical parsing. No implicit density."""

import math
import re
from functools import lru_cache

import pandas as pd

from ..config import Dates, General, Units
from ..exceptions import InvalidUnitError
from ..utils import RES, read_yaml
from .text import normalize_text

UNITS = {
    str(a): (base, name, float(factor))
    for base, units in read_yaml(RES / "units.yaml").items()
    for name, (factor, *aliases) in units.items()
    for a in aliases
}
CURRENCY = {"₹": "INR", "€": "EUR", "£": "GBP", "$": "$"}


@lru_cache(maxsize=32)
def _numeric(decimal, thousands):
    d = re.escape(decimal)
    t = re.escape(thousands)
    grouped = rf"|\d{{1,3}}(?:{t}\d{{3}})+|\d{{1,2}}(?:{t}\d{{2}})+{t}\d{{3}}" if t else ""
    return re.compile(
        rf"([+-]?(?:(?:(?:\d+{grouped})(?:{d}\d*)?)|(?:{d}\d+))(?:[eE][+-]?\d+)?)(?:\s*([^\d\s+\-.,].*))?$"
    )


def parse_number(value, decimal: str = ".", thousands: str = ",") -> dict:
    """Return value, status, unit and currency. Percentages remain percentage points."""
    r: dict = dict(value=None, unit=None, currency=None, status="missing")
    if pd.isna(value):
        return r
    if isinstance(value, (int, float)):
        try:
            v = float(value)
        except OverflowError:
            v = math.inf
        return dict(
            r,
            value=v if math.isfinite(v) else None,
            status="ok" if math.isfinite(v) else "infinite",
        )
    s = normalize_text(str(value))
    if not s:
        return r
    if re.match(r"^[+\-]?(inf(inity)?|∞)$", s, re.IGNORECASE):
        return dict(r, status="infinite")
    if re.match(r"^[~≈]|^approx|^about\b|^around\b", s, re.IGNORECASE):
        return dict(r, status="approximate")
    if re.match(r"^[+-]?[\d.,]+\s*(?:[-–—]|to)\s*\d", s, re.IGNORECASE):
        return dict(r, status="range")
    if s[0] in CURRENCY:
        r["currency"] = CURRENCY[s[0]]
        s = s[1:].strip()
    m = _numeric(decimal, thousands).fullmatch(s)
    if not m:
        return dict(r, status="invalid")
    # Separate joined measurements from a single number with a unit, including m3.
    if m[2] and re.search(r"(?:^|\s)(?:and|plus|&|\+)\s*[+-]?\d|\s\d", m[2], re.I):
        return dict(r, status="compound")
    num = m[1].replace(thousands, "") if thousands else m[1]
    v = float(num.replace(decimal, "."))
    if not math.isfinite(v):
        return dict(r, status="infinite")
    return dict(r, value=v, unit=m[2], status="ok")


def lookup(unit, c):
    if pd.isna(unit):
        return None
    k = normalize_text(str(unit), "fold")
    if k in ("ton", "tons") and c.ton:
        return ("kg", c.ton, {"short": 907.18474, "long": 1016.0469088, "metric": 1000}[c.ton])
    if k in ("gal", "gallon", "gallons") and c.gallon:
        return ("liter", c.gallon, 3.785411784 if c.gallon == "US" else 4.54609)
    if k in c.factors_kg:
        return ("kg", k, c.factors_kg[k])
    return UNITS.get(k)


def convert_value(value: float, unit: str, target: str = "kg", **kwargs) -> float:
    """Convert compatible dimensions or raise InvalidUnitError."""
    c = Units(**kwargs)
    a, b = lookup(unit, c), lookup(target, c)
    if not a or not b or a[0] != b[0]:
        raise InvalidUnitError("Use recognised units of the same dimension.")
    try:
        v = float(value) * a[2] / b[2]
    except OverflowError as exc:
        raise InvalidUnitError("Conversion exceeds the numeric range.") from exc
    if not math.isfinite(v):
        raise InvalidUnitError("Conversion is not finite. Check the magnitude.")
    return v


def convert_units(
    data: pd.DataFrame,
    quantity: str = "waste_quantity",
    unit: str = "quantity_unit",
    target: str = "kg",
    config: Units | None = None,
    general: General | None = None,
    dates: Dates | None = None,
    **opts,
) -> pd.DataFrame:
    """Convert supported mass values, normalise volume separately and retain raw pairs."""
    c = config or Units(quantity=quantity, unit=unit, **opts)
    g = general or General()
    q, u = c.quantity, c.unit
    df = data.copy()
    if q not in df:
        return df
    instrument_rows = []
    decisions = None
    if c.instrument_register:
        from .instruments import resolve_instruments

        # Evaluate against the original columns, including the empty-table schema.
        decisions = iter(list(resolve_instruments(df, c, dates or Dates())))
    dest = lookup(target, c)
    if not dest:
        raise InvalidUnitError("Choose a known target unit.")
    header = data.attrs.get("header_units", {}).get(q)
    if "quantity_original" not in df:
        df["quantity_original"] = df[q]
    if "unit_original" not in df:
        df["unit_original"] = df[u] if u in df else header
    done = df.get("unit_status", pd.Series(index=df.index, dtype=object))
    fields = df[u] if u in df else [None] * len(df)
    densities = (
        df["material_density_kg_per_l"] if "material_density_kg_per_l" in df else [None] * len(df)
    )
    result = []
    allowed = {lookup(x, c) for x in c.allowed_source_units}
    if None in allowed:
        raise InvalidUnitError("Choose recognised units for the source declaration.")
    for raw, field, density, prior in zip(df[q], fields, densities, done):
        parsed = parse_number(raw, g.decimal, g.thousands)
        status = parsed["status"]
        num = parsed["value"]
        sources = {
            "field": field,
            "inline": parsed["unit"],
            "header": None if prior in ("converted", "volume", "estimated") else header,
        }
        sources = {k: x for k, x in sources.items() if not pd.isna(x) and str(x).strip()}
        distinct = {lookup(v, c) or str(v) for v in sources.values()}
        choice = next(iter(sources.values()), c.default_unit)
        conflict = len(distinct) > 1
        if conflict:
            if c.conflict_action in sources:
                choice = sources[c.conflict_action]
            elif status == "ok":
                status = "conflict"
        src = lookup(choice, c)
        if decisions is not None:
            state, reference, permitted = next(decisions)
            if status == "missing":
                state = "no reading"
            elif status not in ("ok", "conflict"):
                state = "unparsed reading"
            elif permitted is None:
                if status == "ok" and src:
                    status = "unassessed"
            elif conflict or not src:
                state = "unresolved unit"
            elif src not in permitted:
                state, status, conflict = "unit mismatch", "conflict", True
            else:
                state = "matched"
            instrument_rows.append((state, reference))
        value, label, mass, vol, used = raw, field, None, None, None
        if status == "ok":
            if not choice:
                status = "missing_unit"
            elif not src:
                status = "unsupported"
            elif allowed and src not in allowed:
                status, conflict = "conflict", True
            elif parsed["currency"]:
                status = "incompatible"
            elif not math.isfinite(num * src[2]):
                status = "infinite"
            elif src[0] == dest[0] and not math.isfinite(num * src[2] / dest[2]):
                status = "infinite"
            elif src[0] == dest[0]:
                value, label, status = num * src[2] / dest[2], dest[1], "converted"
                if dest[0] == "kg":
                    mass = num * src[2]
                if dest[0] == "liter":
                    vol = num * src[2]
                if str(choice).casefold() in c.factors_kg:
                    status = "estimated"
            elif src[0] == "liter" and dest[0] == "kg":
                vol = num * src[2]
                value, label, status = vol, "liter", "volume"
                if c.allow_density_conversion:
                    try:
                        rho = float(str(density)) if not pd.isna(density) else (c.density or 0.0)
                    except (ValueError, TypeError):
                        rho = 0.0
                    if rho > 0 and math.isfinite(rho * vol):
                        mass, used, status = rho * vol, rho, "estimated"
            else:
                status = "incompatible"
        result.append((value, label, mass, vol, status, conflict, used))
    cols = [
        q,
        u,
        "quantity_kg",
        "quantity_l",
        "unit_status",
        "unit_conflict",
        "density_used_kg_per_l",
    ]
    df[cols] = pd.DataFrame(result, columns=cols, index=df.index)
    if decisions is not None:
        df["instrument_status"] = pd.Series(
            [d[0] for d in instrument_rows], index=df.index, dtype=object
        )
        df["instrument_declaration"] = pd.array([d[1] for d in instrument_rows], dtype="Int64")
    if c.allow_density_conversion:
        df["density_source"] = df.density_used_kg_per_l.map(
            lambda v: c.density_source if pd.notna(v) else None
        )
        if c.uncertainty is not None:
            df["estimated_mass_uncertainty_kg"] = (
                pd.to_numeric(df.quantity_l, errors="coerce")
                .where(df.density_used_kg_per_l.notna())
                .abs()
                * c.uncertainty
            )
    return df
