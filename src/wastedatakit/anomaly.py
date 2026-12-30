"""Robust statistical screening and optional scikit-learn models."""

import numpy as np
import pandas as pd

from .config import Anomaly
from .exceptions import ConfigurationError
from .utils import ID, numbers, require, row_ids


class Detector:
    """Fitted Isolation Forest or novelty LOF. Use score only on new data for novelty LOF."""

    def __init__(
        self, method: str = "isolation_forest", config: Anomaly | None = None, seed: int = 42
    ):
        self.method, self.config, self.seed = method, config or Anomaly(), seed

    def fit(self, x):
        require("sklearn", "ml")
        from sklearn.ensemble import IsolationForest
        from sklearn.neighbors import LocalOutlierFactor
        from sklearn.preprocessing import StandardScaler

        c = self.config
        self.scaler = StandardScaler().fit(x) if c.scale else None
        z = self.scaler.transform(x) if self.scaler else x
        if self.method == "isolation_forest":
            self.model = IsolationForest(
                n_estimators=c.estimators,
                max_samples=c.max_samples,
                contamination=c.contamination,
                random_state=self.seed,
                n_jobs=1,
            )
        elif self.method == "lof" and len(x) > c.neighbours:
            self.model = LocalOutlierFactor(
                n_neighbors=c.neighbours,
                metric=c.metric,
                contamination=c.contamination,
                novelty=True,
            )
        else:
            raise ConfigurationError("Use isolation_forest or lof with more rows than neighbours.")
        self.model.fit(z)
        return self

    def score(self, x):
        """Higher positive values are more unusual. These are not probabilities."""
        return -self.model.decision_function(self.scaler.transform(x) if self.scaler else x)


def _score(method, x, c, seed):
    values = x[:, 0]
    if method == "threshold":
        if c.minimum is None and c.maximum is None:
            return "no declared limits"
        lower = c.minimum if c.minimum is not None else -np.inf
        upper = c.maximum if c.maximum is not None else np.inf
        return np.maximum(values - upper, lower - values), 0.0, f"outside [{lower}, {upper}]"
    if len(x) < c.minimum_group_size:
        return "insufficient reference rows"
    med = np.median(values)
    if method == "iqr":
        a, b = np.quantile(values, [0.25, 0.75])
        if b == a:
            return "zero IQR"
        return (
            np.maximum(a - values, values - b) / (b - a),
            c.iqr_multiplier,
            f"fences {a - c.iqr_multiplier * (b - a):.4g} to {b + c.iqr_multiplier * (b - a):.4g}",
        )
    if method == "zscore":
        sigma = values.std()
        if not sigma:
            return "zero standard deviation"
        return np.abs(values - values.mean()) / sigma, c.z_threshold, f"|z| > {c.z_threshold}"
    if method in ("mad", "modified_zscore"):
        deviation = np.abs(values - med)
        mad = np.median(deviation)
        if not mad:
            return "zero MAD"
        return (
            deviation / mad * (0.6745 if method == "modified_zscore" else 1),
            c.z_threshold,
            f"{method} > {c.z_threshold}",
        )
    if np.all(np.ptp(x, axis=0) == 0):
        return "constant reference"
    require("sklearn", "ml")
    if method == "isolation_forest":
        return Detector(method, c, seed).fit(x).score(x), 0.0, "negative decision function > 0"
    from sklearn.preprocessing import StandardScaler

    z = StandardScaler().fit_transform(x) if c.scale else x
    if method == "lof":
        if len(x) <= c.neighbours:
            return "insufficient neighbours"
        from sklearn.neighbors import LocalOutlierFactor

        model = LocalOutlierFactor(
            n_neighbors=c.neighbours, contamination=c.contamination, metric=c.metric
        ).fit(z)
        return -model.negative_outlier_factor_, -model.offset_, f"LOF > {-model.offset_:.4g}"
    if len(z) < c.min_samples:
        return "insufficient density samples"
    if len(z) > 20000:
        return "DBSCAN memory guard, use smaller contextual groups"
    from sklearn.cluster import DBSCAN

    labels = DBSCAN(eps=c.eps, min_samples=c.min_samples, metric=c.metric).fit_predict(z)
    return (labels == -1).astype(float), 0.5, f"noise at eps={c.eps}"


def detect_anomalies(
    data: pd.DataFrame,
    column: str = "waste_quantity",
    methods=None,
    group_by=None,
    seed: int = 42,
    config: Anomaly | None = None,
    **options,
) -> pd.DataFrame:
    """Screen within groups. Missing features and degenerate groups abstain explicitly."""
    c = config or Anomaly(
        column=column,
        group_by=group_by or [],
        methods=methods or ["iqr", "modified_zscore"],
        **options,
    )
    df = data.reset_index(drop=True).copy()
    if ID not in df:
        df[ID] = row_ids(len(df))
    target = "quantity_kg" if c.column == "waste_quantity" and "quantity_kg" in df else c.column
    features = list(dict.fromkeys([target, *c.features]))
    missing = set([*features, *c.group_by]) - set(df)
    result = pd.DataFrame(
        {
            ID: df[ID],
            "executed": 0,
            "votes": 0,
            "flagged": pd.Series(pd.NA, dtype="boolean", index=df.index),
            "skipped": "",
            "explanation": "",
            "group": "",
            "reference_n": 0,
            "voting_threshold": c.vote,
        }
    )
    for m in c.methods:
        result[m + "_flag"] = pd.Series(pd.NA, dtype="boolean", index=df.index)
        result[m + "_score"] = np.nan
        result[m + "_threshold"] = ""
    if missing:
        result["skipped"] = "Missing columns: " + ", ".join(sorted(missing))
        result["explanation"] = result.skipped
        return result
    x = df[features].apply(numbers)
    result["observed"] = x[target]
    result["median"] = np.nan
    result["skipped"] = "missing feature or grouping value"
    result["explanation"] = "Unassessed"
    valid = x.dropna()
    groups = (
        valid.groupby([df.loc[valid.index, k] for k in c.group_by], sort=False, observed=True)
        if c.group_by
        else [("all", valid)]
    )
    for key, part in groups:
        ix = part.index
        median = part[target].median()
        skipped = []
        result.loc[ix, "reference_n"] = len(part)
        result.loc[ix, "group"] = str(key)
        result.loc[ix, "median"] = median
        for m in c.methods:
            try:
                scores = _score(m, part.to_numpy(), c, seed)
            except ValueError as e:
                scores = f"evaluation error {e}"
            if isinstance(scores, str):
                skipped.append(m + " " + scores)
                continue
            score, cutoff, description = scores
            result.loc[ix, m + "_score"] = score
            result.loc[ix, m + "_flag"] = score > cutoff
            result.loc[ix, m + "_threshold"] = description
            result.loc[ix, "votes"] += np.asarray(score > cutoff, dtype=int)
            result.loc[ix, "executed"] += 1
        result.loc[ix, "skipped"] = " | ".join(skipped)
    result["consensus"] = result.votes / result.executed.replace(0, np.nan)
    ok = result.executed > 0
    result.loc[ok, "flagged"] = result.loc[ok, "consensus"] >= c.vote
    result["explanation"] = [
        f"{target} {v:.5g} in {g}, median {med:.5g} across {n}. {a}/{b} methods flagged. Review context."
        if b
        else "Unassessed. " + s
        for v, g, med, n, a, b, s in zip(
            result.observed,
            result.group,
            result["median"],
            result.reference_n,
            result.votes,
            result.executed,
            result.skipped,
        )
    ]
    for m in c.methods:
        result[m + "_percentile"] = result.groupby("group")[m + "_score"].rank(pct=True) * 100
    return result
