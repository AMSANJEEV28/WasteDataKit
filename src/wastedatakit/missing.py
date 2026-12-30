"""Missingness and bounded, opt-in group imputation."""

import pandas as pd

from .config import STRATEGIES, Missing
from .exceptions import ConfigurationError
from .preprocessing.columns import SCHEMA
from .preprocessing.text import statuses
from .utils import ID, numbers, require, row_ids


def missing_profile(data: pd.DataFrame, markers=None, groups=None) -> dict:
    """Describe missingness, runs in input order and co-occurrence."""
    flags = pd.DataFrame({k: statuses(data[k], markers) for k in data})
    mask = flags.isin(["missing", "unknown", "below_limit", "not_collected"])
    counts = mask.astype("int64")
    by = {}
    for k in groups or [
        "village_name",
        "waste_category",
        "collection_date",
        "reporting_period_start",
    ]:
        if k in data:
            by[k] = 100 * (1 - mask.groupby(data[k], dropna=False).mean())
    runs = {
        k: int((s.groupby((~s).cumsum()).cumsum()).max()) if len(s) else 0 for k, s in mask.items()
    }
    return dict(
        total=int(counts.sum().sum()),
        percent=100 * counts.values.mean() if counts.size else None,
        columns=pd.DataFrame(
            dict(missing=counts.sum(), percent=mask.mean() * 100, longest_gap=pd.Series(runs))
        ),
        rows=counts.sum(axis=1),
        empty_rows=list(mask.index[mask.all(axis=1)]),
        empty_columns=list(mask.columns[mask.all()]),
        cooccurrence=counts.T @ counts,
        groups=by,
        statuses=flags,
        mask=mask,
    )


def _grouped(df, groups):
    if not groups:
        return [((), df)]
    return df.groupby(list(groups), dropna=True, sort=False, observed=True)


class GroupImputer:
    """Train-only statistics or multivariate models, with no cross-group fallback."""

    def __init__(
        self,
        column: str,
        strategy: str = "median",
        group_by=None,
        predictors=None,
        minimum_group_size: int = 5,
        constant=None,
        seed: int = 42,
        targets=None,
    ):
        self.column, self.strategy = column, strategy
        self.groups = group_by or []
        self.predictors = predictors or []
        self.minimum, self.constant, self.seed = minimum_group_size, constant, seed
        if column in SCHEMA["identifiers"] + ["latitude", "longitude", "geometry", ID] + list(
            targets or []
        ) or column.endswith("_id"):
            raise ConfigurationError(
                "Identifiers, coordinates and declared targets cannot be imputed."
            )
        if column in self.predictors or set(self.predictors) & set(targets or []):
            raise ConfigurationError("Exclude target fields from imputation predictors.")
        if strategy not in STRATEGIES:
            raise ConfigurationError("Unknown method.")
        if strategy == "constant" and constant is None:
            raise ConfigurationError("Supply a constant explicitly.")
        self.models: dict = {}
        self.support: dict = {}

    def fit(self, data: pd.DataFrame):
        self.models, self.support = {}, {}
        k = self.column
        for group, part in _grouped(data, self.groups):
            vals = part[k].dropna() if self.strategy == "mode" else numbers(part[k]).dropna()
            self.support[group] = len(vals)
            if self.strategy == "constant":
                self.models[group] = self.constant
            elif len(vals) < self.minimum:
                continue
            elif self.strategy in ("group_mean", "mean"):
                self.models[group] = vals.mean()
            elif self.strategy in ("group_median", "median"):
                self.models[group] = vals.median()
            elif self.strategy == "mode":
                self.models[group] = vals.mode().iloc[0]
            elif self.strategy in ("knn", "iterative", "regression"):
                if not self.predictors:
                    raise ConfigurationError("Choose non-target predictors.")
                require("sklearn", "ml")
                x = part[[k, *self.predictors]].apply(numbers)
                if x.isna().all().any():
                    continue
                if self.strategy == "regression":
                    from sklearn.linear_model import Ridge

                    train = x.dropna()
                    if len(train) < self.minimum:
                        continue
                    model = Ridge().fit(train[self.predictors], train[k])
                else:
                    from sklearn.impute import KNNImputer

                    if self.strategy == "iterative":
                        try:
                            from sklearn.impute import IterativeImputer
                        except ImportError:
                            from sklearn.experimental import enable_iterative_imputer  # noqa: F401
                            from sklearn.impute import IterativeImputer

                        model = IterativeImputer(random_state=self.seed)
                    else:
                        model = KNNImputer(n_neighbors=min(5, len(vals)))
                    model.fit(x)
                self.models[group] = model
            elif self.strategy != "flag":
                raise ConfigurationError("Use impute() for ordered operations.")
        return self

    def transform(self, data: pd.DataFrame) -> pd.DataFrame:
        out = data.copy()
        k = self.column
        if self.strategy != "mode":
            out[k] = numbers(out[k]).where(out[k].isna() | numbers(out[k]).notna(), out[k])
        for key, g in _grouped(data, self.groups):
            if key not in self.models:
                continue
            model = self.models[key]
            ix = g.index[g[k].isna()]
            if not len(ix):
                continue
            if self.strategy == "regression":
                valid = g.loc[ix, self.predictors].apply(numbers).dropna()
                if len(valid):
                    out.loc[valid.index, k] = model.predict(valid)
            elif self.strategy in ("knn", "iterative"):
                out.loc[ix, k] = model.transform(g.loc[ix, [k, *self.predictors]].apply(numbers))[
                    :, 0
                ]
            else:
                out.loc[ix, k] = model
        return out


def impute(
    data: pd.DataFrame, config: Missing | None = None, seed: int = 42, **opts
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Fill eligible gaps only. Interpolation requires unique ordered periods."""
    c = config or Missing(**opts)
    out = data.copy()
    fields = dict(c.fields)
    if c.strategy != "flag":
        if not c.column:
            raise ConfigurationError("Declare a column for imputation.")
        fields[c.column] = c.strategy
    groups = list(
        dict.fromkeys(
            [
                *c.group_by,
                *[g for g in ("village_name", "waste_category", "observation_grain") if g in data],
            ]
        )
    )
    if not set([*groups, *fields, *c.predictors]) <= set(data):
        raise ConfigurationError("Check imputation columns, grouping and predictors.")
    rid = out.get(ID, pd.Series(row_ids(len(out)), index=out.index))
    events = []
    for k, m in fields.items():
        if m == "flag":
            continue
        model = GroupImputer(
            k, m, groups, c.predictors, c.minimum_group_size, c.constant, seed, c.targets
        )
        if c.forecasting and m not in ("ffill", "constant"):
            raise ConfigurationError(
                "Forecasting supports past-only forward fill or a prespecified constant. Use fit on training data for learned methods."
            )
        if (
            k == "waste_quantity"
            and "quantity_unit" in out
            and out.quantity_unit.dropna().nunique() > 1
        ):
            raise ConfigurationError("Impute within a single compatible unit.")
        ordered = m in ("ffill", "bfill", "time", "linear")
        if ordered and c.time_column not in out:
            raise ConfigurationError("Specify an ordering column.")
        if not ordered:
            model.fit(data)
            proposed = model.transform(data)[k]
        else:
            proposed = numbers(out[k])
        changed = pd.Series(False, index=out.index)
        for group, g in _grouped(data, groups):
            if c.time_column in g:
                times = pd.to_datetime(
                    g[c.time_column], format="ISO8601", errors="coerce", utc=True
                )
                if ordered and (times.isna().any() or times.duplicated().any()):
                    raise ConfigurationError(
                        "Resolve missing, ambiguous or repeated group timestamps first."
                    )
                g = g.loc[times.sort_values().index]
            gap = g[k].isna()
            lengths = gap.groupby((~gap).cumsum()).transform("sum")
            ok = gap & (lengths <= c.max_gap)
            status = k + "_status_raw"
            if status in g:
                ok &= g[status].eq("missing")
            support = int(g[k].notna().sum())
            if ordered:
                s = numbers(g[k])
                if support < c.minimum_group_size:
                    continue
                if m == "ffill":
                    p = s.ffill(limit=c.max_gap)
                    ok = gap & (s.notna().cumsum() >= c.minimum_group_size) & p.notna()
                    if status in g:
                        ok &= g[status].eq("missing")
                elif m == "bfill":
                    p = s.bfill()
                elif m == "linear":
                    p = s.interpolate(limit_area="inside")
                else:
                    p = pd.Series(
                        s.to_numpy(), index=pd.DatetimeIndex(times.loc[g.index])
                    ).interpolate("time", limit_area="inside")
                    p.index = g.index
                proposed.loc[g.index] = p
            for ix in g.index[ok & proposed.loc[g.index].notna()]:
                changed.loc[ix] = True
                events.append(
                    dict(
                        wdk_row_id=rid.loc[ix],
                        column=k,
                        estimate=proposed.loc[ix],
                        method=m,
                        group=str(group),
                        support=int(g.loc[:ix, k].notna().sum()) if m == "ffill" else support,
                        fallback=None,
                        status="imputed",
                    )
                )
        out[k] = out[k].astype(object)
        out.loc[changed, k] = proposed[changed]
        out[k + "_imputed"] = changed
        if k == "waste_quantity" and "quantity_kg" in out:
            mask = changed & out.quantity_unit.eq("kg")
            out.loc[mask, "quantity_kg"] = out.loc[mask, k]
            out.loc[mask, "unit_status"] = "imputed"
    return out, pd.DataFrame(
        events,
        columns=[
            "wdk_row_id",
            "column",
            "estimate",
            "method",
            "group",
            "support",
            "fallback",
            "status",
        ],
    )
