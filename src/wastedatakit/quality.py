"""Exploratory quality scores with explicit denominators and uncertainty scenarios."""

import numpy as np
import pandas as pd

from .config import WEIGHTS, Config
from .exceptions import ConfigurationError
from .preprocessing.columns import CANONICAL, SCHEMA
from .preprocessing.text import statuses
from .utils import ID


def weighted(dimensions: dict, weights: dict = WEIGHTS) -> tuple:
    if (
        set(weights) != set(WEIGHTS)
        or any(v < 0 or not np.isfinite(v) for v in weights.values())
        or not sum(weights.values())
    ):
        raise ConfigurationError("Use nonnegative finite weights with positive total.")
    eligible = {k: v for k, v in weights.items() if dimensions.get(k) is not None}
    total = sum(eligible.values())
    effective = {k: v / total for k, v in eligible.items()} if total else {}
    return (
        (min(100.0, sum(dimensions[k] * v for k, v in effective.items())) if total else None),
        effective,
        100 * total / sum(weights.values()),
    )


def band(score, bands=None):
    if score is None:
        return "Unavailable"
    return next(
        v for k, v in sorted((bands or Config().quality.bands).items(), reverse=True) if score >= k
    )


def assess(df, fields, validation, config, imputed=None, before=False, mapping=None):
    if not config.quality.enabled:
        return {}
    counts = {}
    fields = [k for k in fields if k != ID and k in df]
    flags = {k: statuses(df[k], config.general.markers) for k in fields}
    for k in fields:
        if k + "_status_raw" in df:
            flags[k].loc[df[k + "_status_raw"].eq("not_applicable")] = "not_applicable"
    observed = sum(int(s.isin(["observed", "confirmed_zero"]).sum()) for s in flags.values())
    eligible = sum(int((s != "not_applicable").sum()) for s in flags.values())
    nimp = (
        0
        if imputed is None
        else int(imputed[imputed[ID].isin(df[ID]) & imputed.column.isin(fields)].shape[0])
        if len(imputed)
        else 0
    )
    nimp = min(observed, nimp)
    counts["completeness"] = (observed - nimp, eligible)
    rules = validation.rules
    for key in ("validity", "consistency", "geospatial_validity"):
        part = rules[rules.dimension == key]
        n = int(part.evaluated.sum())
        counts[key] = (n - int(part.failed.sum()), n)
    keys = config.duplicates.keys
    if keys and set(keys) <= set(df) and config.duplicates.enabled:
        valid = df[keys].dropna()
        counts["uniqueness"] = (len(valid) - int(valid.duplicated().sum()), len(valid))
    else:
        counts["uniqueness"] = (0, 0)
    good = total = 0
    if mapping is not None:
        for row in mapping.itertuples():
            if row.suggested in CANONICAL and row.status != "excluded":
                column = row.suggested if row.status == "apply" else row.original
                n = (
                    int(flags[column].isin(["observed", "confirmed_zero"]).sum())
                    if column in flags
                    else 0
                )
                total += n
                if row.original == row.suggested if before else row.status == "apply":
                    good += n
    for k in fields:
        mask = flags[k].isin(["observed", "confirmed_zero"])
        if k in SCHEMA["dates"]:
            valid = df[k].astype("string").str.match(r"^\d{4}-\d\d-\d\d(?:T|$)|^\d\d:\d\d")
        elif k == config.categories.column and "category_match_method" in df:
            valid = (
                df[k].eq(df.waste_category_standardized)
                if before
                else df.waste_category_standardized.notna() | df.waste_stream_standardized.notna()
            )
        elif k == config.units.quantity and "unit_status" in df:
            valid = df.unit_status.isin(["volume", "converted"])
            if before:
                valid = valid & df.unit_original.isin(["kg", "liter"])
        else:
            continue
        good += int((mask & valid).sum())
        total += int(mask.sum())
    counts["standardisation"] = (good, total)
    dims = {k: 100 * a / b if b else None for k, (a, b) in counts.items()}
    score, eff, coverage = weighted(dims, config.quality.weights)
    return dict(
        score=score,
        band=band(score, config.quality.bands),
        dimensions=dims,
        counts=counts,
        effective_weights=eff,
        applicable=[k for k, x in dims.items() if x is not None],
        unavailable=[k for k, x in dims.items() if x is None],
        weight_coverage_pct=coverage,
        observed_completeness=dims["completeness"],
        analytical_completeness=100 * observed / eligible if eligible else None,
        imputed_pct=100 * nimp / eligible if eligible else None,
        records=len(df),
        checks=int(rules.evaluated.sum()),
        skipped=int((rules.status == "skipped").sum()),
        unassessed_checks=int(rules.unassessed.sum()),
        critical=int((validation.issues.severity == "critical").sum()),
    )


def quality_score(data: pd.DataFrame, config=None) -> dict:
    """Evaluate canonical checks and report dimensions for the input population."""
    from .pipeline import clean

    return clean(data, config).quality_before


def sensitivity(
    quality: dict,
    draws: int = 500,
    seed: int = 42,
    alpha=None,
    custom: dict | None = None,
    perturbation: float = 0.2,
    bands=None,
) -> dict:
    """Compare weights. Dirichlet draws quantify weight sensitivity, not measurement error."""
    d = quality.get("dimensions", quality)
    scenarios = {"default": WEIGHTS, "equal": dict.fromkeys(WEIGHTS, 1.0)}
    for k in ["completeness", "validity", "geospatial_validity"]:
        scenarios[k + " dominant"] = dict(WEIGHTS, **{k: 1.0})
    if custom:
        scenarios["custom"] = custom
    for k, w in WEIGHTS.items():
        for sign in (-1, 1):
            scenarios[f"{k} {sign * perturbation:+.0%}"] = dict(
                WEIGHTS, **{k: w * (1 + sign * perturbation)}
            )
    rng = np.random.default_rng(seed)
    samples = rng.dirichlet(
        alpha if alpha is not None else np.array(list(WEIGHTS.values())) * 20, size=draws
    )
    scores = pd.Series([weighted(d, dict(zip(WEIGHTS, row)))[0] for row in samples], dtype=float)
    return dict(
        scenarios={k: weighted(d, w)[0] for k, w in scenarios.items()},
        samples=scores.tolist(),
        summary=scores.describe().to_dict(),
        bands=scores.map(lambda v: band(v if pd.notna(v) else None, bands))
        .value_counts(normalize=True)
        .to_dict(),
    )


def ranking_stability(datasets: dict, **kwargs) -> pd.DataFrame:
    """Rank comparable datasets under identical weight draws."""
    if (
        len(
            {
                tuple(sorted(k for k, x in q["dimensions"].items() if x is not None))
                for q in datasets.values()
            }
        )
        > 1
    ):
        raise ConfigurationError("Compare the same measured dimensions.")
    return (
        pd.DataFrame({k: sensitivity(q, **kwargs)["samples"] for k, q in datasets.items()})
        .rank(axis=1, ascending=False)
        .describe()
    )
