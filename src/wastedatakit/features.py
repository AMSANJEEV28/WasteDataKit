"""Auditable ratios, calendar fields and past-only series features."""

import numpy as np
import pandas as pd

from .config import Features
from .exceptions import ConfigurationError
from .utils import numbers

# Each specification names its numerator, denominator, unit and scale.
RATIOS = {
    "per_capita_daily_generation": (
        "waste_generated_kg",
        "population reporting_days",
        "kg/person/day",
        1,
    ),
    "collected_per_household": (
        "waste_collected_kg",
        "households_served",
        "kg/served household",
        1,
    ),
    "collection_coverage": ("households_served", "household_count", "%", 100),
    "segregation_participation": ("households_segregating", "eligible_households", "%", 100),
    "generation_density": ("waste_generated_kg", "area_sq_km", "kg/km²/period", 1),
    "collected_per_trip": ("waste_collected_kg", "number_of_trips", "kg/trip", 1),
    "collected_per_worker_hour": (
        "waste_collected_kg",
        "number_of_workers operating_hours",
        "kg/worker-hour",
        1,
    ),
    "collected_per_km": ("waste_collected_kg", "distance_travelled_km", "kg/km", 1),
    "vehicle_utilisation": ("vehicle_load_kg", "vehicle_capacity_kg", "%", 100),
    "cost_per_kg": ("collection_cost", "waste_collected_kg", "currency/kg", 1),
    "cost_per_household": ("collection_cost", "households_served", "currency/household", 1),
    "km_per_household": ("distance_travelled_km", "households_served", "km/household", 1),
    "fuel_per_km": ("fuel_consumption_l", "distance_travelled_km", "L/km", 1),
    "energy_per_kg": ("electricity_consumption_kwh", "waste_processed_kg", "kWh/kg", 1),
    "minutes_per_household": ("collection_duration_min", "households_served", "min/household", 1),
    "households_per_worker": ("households_served", "number_of_workers", "households/worker", 1),
    "revenue_per_kg": ("user_fee_collected", "waste_collected_kg", "currency/kg", 1),
    "household_density": ("household_count", "area_sq_km", "households/km²", 1),
    "population_density": ("population", "area_sq_km", "people/km²", 1),
    "built_up_density": ("built_up_area_sq_km", "area_sq_km", "%", 100),
    **{
        k + "_rate": (v, "input_kg", "%", 100)
        for k, v in dict(
            recycling="waste_recycled_kg",
            recovery="waste_recovered_kg",
            rejection="waste_rejected_kg",
            diversion="diverted_kg",
        ).items()
    },
    **{
        k + "_fraction": (k + "_waste_kg", "total_mass_kg", "%", 100)
        for k in ["organic", "paper", "plastic", "glass", "metal", "residual"]
    },
}
CALENDAR = ["year", "month", "quarter", "day", "weekday", "weekend", "iso_week", "season"]
SERIES = ["lag", "rolling_mean", "rolling_std", "previous_change", "percent_change"]
NAMES = [*RATIOS, *CALENDAR, *SERIES, "reporting_days", "accessibility_category"]


def engineer(
    data: pd.DataFrame, config: Features | None = None, grain: str = "unspecified", **opts
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return a new frame and dictionary. Missing prerequisites produce a reason."""
    c = config or Features(**opts)
    d = data.copy()
    info = []
    if "observation_grain" in d and (
        d.observation_grain.nunique() > 1
        or (grain != "unspecified" and not d.observation_grain.eq(grain).all())
    ):
        raise ConfigurationError("Split incompatible observation grains before engineering.")

    def dt(k):
        return pd.to_datetime(d[k], format="ISO8601", errors="coerce", utc=True)

    periods = ["reporting_period_start", "reporting_period_end"]
    bad_period = pd.Series(False, index=d.index)
    if set(periods) <= set(d):
        days = (dt(periods[1]) - dt(periods[0])).dt.days + 1
        bad_period = days.isna() | (days <= 0)
        if c.days is not None:
            bad_period |= days.ne(c.days)
    elif "reporting_days" in d:
        days = numbers(d.reporting_days)
    else:
        days = pd.Series(c.days, index=d.index, dtype=float)
    for name in c.names or NAMES:
        unit = "calendar"
        value = None
        reason = ""
        out = c.rename.get(name, name)
        if name in RATIOS:
            a, base, unit, scale = RATIOS[name]
            denom = c.denominators.get(name, base)
            if denom != base and (
                not base.endswith("_kg") or not denom.endswith("_kg") or len(denom.split()) != 1
            ):
                raise ConfigurationError(
                    "Override a mass denominator with one compatible kg column."
                )
            if name == "vehicle_utilisation" and grain not in {
                "trip",
                "vehicle_trip",
                "one_vehicle_per_trip",
            }:
                denom += " number_of_trips"
            need = [a, *denom.split()]
            if unit.startswith("currency"):
                need.append("currency")
            formula = f"{scale} × {a} / (" + " × ".join(denom.split()) + ")"
            if not set(need) - set(d) - {"reporting_days"}:
                value = numbers(d[a])
                value = value.where(value >= 0)
                for col in denom.split():
                    divisor = days if col == "reporting_days" else numbers(d[col])
                    value = value / divisor.where(divisor > 0)
                value = (value * scale).mask(bad_period)
                if "currency" in need:
                    value = value.where(d.currency.notna())
                if "reporting_days" in need and not days.notna().any():
                    reason = "Declare duration or valid period dates"
        elif name == "reporting_days":
            need = periods if c.days is None else []
            value = days.where(days > 0).mask(bad_period)
            formula, unit = "inclusive end − start + 1, or declared days", "day"
            if not days.notna().any():
                reason = "Declare duration or valid period dates"
        elif name == "accessibility_category":
            need = ["accessibility_score"]
            formula, unit = "configured accessibility lookup", "label"
            if not c.accessibility:
                reason = "Supply accessibility labels"
            elif need[0] in d:
                value = d[need[0]].astype(str).map(c.accessibility)
        elif name in CALENDAR:
            need = [c.time_column]
            formula = f"{name} of {c.time_column} in UTC"
            if need[0] in d:
                t = dt(need[0]).dt
                if name == "season" and not c.seasons:
                    reason = "Configure a month-to-season calendar"
                else:
                    value = {
                        "year": t.year,
                        "month": t.month,
                        "quarter": t.quarter,
                        "day": t.day,
                        "weekday": t.dayofweek,
                        "weekend": (t.dayofweek >= 5).where(t.dayofweek.notna()),
                        "iso_week": t.isocalendar().week,
                        "season": t.month.map(c.seasons),
                    }[name]
        elif name in SERIES:
            group = list(
                dict.fromkeys(
                    [*c.group_by, *[k for k in ["village_name", "waste_category"] if k in d]]
                )
            )
            need = [c.time_column, c.series, *group]
            formula = f"{name} on prior {c.series} in {group}, window {c.window}"
            unit = "%" if name == "percent_change" else c.series
            if set(need) <= set(d):
                temp = d[need].copy()
                temp["_t"] = dt(c.time_column)
                if temp["_t"].isna().any() or temp.duplicated([*group, "_t"]).any():
                    reason = "Resolve repeated or unknown time within group"
                else:
                    value = pd.Series(np.nan, index=d.index)
                    for _, g in temp.groupby(group, observed=True) if group else [(None, temp)]:
                        s = numbers(g.sort_values("_t")[c.series]).shift(1)
                        v = {
                            "lag": s,
                            "rolling_mean": s.rolling(c.window).mean(),
                            "rolling_std": s.rolling(c.window).std(),
                            "previous_change": s.diff(),
                            "percent_change": s.pct_change(fill_method=None) * 100,
                        }[name]
                        value.loc[v.index] = v
        else:
            raise ConfigurationError(f"Unknown feature {name}")
        if value is None and not reason:
            reason = "Missing " + ", ".join(sorted(set(need) - set(d)))
        if out in d:
            reason = "Output exists. Select a new name."
        if not reason and value is not None:
            d[out] = value.replace([np.inf, -np.inf], np.nan)
        info.append(
            dict(
                feature=out,
                required=", ".join(need),
                grain=grain,
                formula=formula,
                unit=unit,
                status=reason or "computed",
                unavailable=len(d) if reason else int(d[out].isna().sum()),
                limitations="Same reporting scope required. Unknown inputs or nonpositive denominators yield null.",
            )
        )
    return d, pd.DataFrame(info)
