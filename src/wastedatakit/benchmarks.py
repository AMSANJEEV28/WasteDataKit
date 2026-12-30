"""Seeded synthetic experiments. Fit and score phases never receive the ledger."""

import os
import platform
import tempfile
import tracemalloc
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from .anomaly import detect_anomalies
from .config import METHODS
from .exceptions import ConfigurationError, ExportError
from .io import write_table
from .missing import impute
from .pipeline import clean
from .quality import sensitivity
from .synthetic import RATES, generate_synthetic
from .utils import ID, dump, environment, now, require

ZERO = dict.fromkeys(RATES, 0.0)
ALGORITHMS = [m for m in METHODS if m not in ("threshold", "mad")]


def ratio(x, y):
    return x / y if y else None


def metrics(truth, predictions, universe) -> dict:
    """Labels and predictions must have the same unit of analysis."""
    t, p, u = set(truth), set(predictions), set(universe)
    if (t | p) - u:
        raise ValueError("Labels or predictions outside the evaluation population.")
    tp, fp, fn, tn = len(t & p), len(p - t), len(t - p), len(u - (t | p))
    return dict(
        tp=tp,
        fp=fp,
        fn=fn,
        tn=tn,
        precision=ratio(tp, tp + fp),
        recall=ratio(tp, tp + fn),
        f1=ratio(2 * tp, 2 * tp + fp + fn),
        fpr=ratio(fp, tn + fp),
        fnr=ratio(fn, tp + fn),
        review_burden=ratio(len(p), len(u)),
    )


def _positions(ids):
    return {int(s.split("-")[-1]) - 1 for s in ids}


def detection(dataset):
    """Match declared rule-to-error pairs on original positions and duplicate groups."""
    r = clean(
        dataset.corrupted,
        geo={"source_crs": "EPSG:4326"},
        anomaly={"enabled": True, "methods": ["iqr"], "group_by": ["waste_category_standardized"]},
        duplicates={"keys": ["record_id"]},
    )
    n = len(dataset.clean)
    u = set(range(n))
    y = dataset.ground_truth
    d = r.cleaned_data.iloc[:n]
    events = r.audit_log
    issues = r.unresolved_issues
    pairs = {
        "coordinates": ["WDK-056", "WDK-057"],
        "logical": ["WDK-019", "WDK-022"],
        "date": ["WDK-026"],
        "spelling": ["WDK-011", "WDK-012"],
        "missing": ["MISSING"],
        "anomaly": ["ANOMALY"],
    }
    predicted = {
        k: _positions(issues.loc[issues.rule_id.isin(ids), ID]) & u for k, ids in pairs.items()
    }
    predicted["whitespace"] = (
        _positions(
            events.loc[
                events.source_column.eq("village_name") & events.operation.eq("text"),
                "source_row_id",
            ]
        )
        & u
    )
    predicted["case"] = set(d.index[d.waste_category.astype(str).str.isupper()]) & u
    predicted["representation"] = set(
        d.index[d.unit_original.eq("g") & d.unit_status.eq("converted")]
    )
    predicted["wrong_unit"] = set(d.index[d.unit_status.isin(["conflict", "unsupported"])])
    rec = []
    all_t, all_p, all_u = set(), set(), set()
    truth_rows = set()
    for k, p in predicted.items():
        t = set(y.loc[y.error_type.eq(k), "corrupted_row_id"]) & u
        truth_rows |= t
        rec.append(
            dict(
                experiment="A",
                scope="field event",
                method=k,
                **metrics(t, p, u),
                coverage=float(r.anomalies.iloc[:n].flagged.notna().mean())
                if k == "anomaly"
                else 1.0,
            )
        )
        all_t |= {(k, i) for i in t}
        all_p |= {(k, i) for i in p}
        all_u |= {(k, i) for i in u}
    rec.append(
        dict(experiment="A", scope="field event", method="micro", **metrics(all_t, all_p, all_u))
    )
    scores = [a["f1"] for a in rec[:-1] if a["f1"] is not None]
    rec.append(
        dict(
            experiment="A",
            scope="field event",
            method="macro",
            f1=np.mean(scores) if scores else None,
            defined_types=len(scores),
        )
    )
    rec.append(
        dict(
            experiment="A",
            scope="rows",
            method="any measured event",
            **metrics(truth_rows, set.union(*predicted.values()), u),
        )
    )
    groups = y.loc[y.error_type == "duplicate", "clean_row_id"]
    candidates = d.loc[d[ID].isin(r.duplicates.wdk_row_id), "record_id"]
    rec.append(
        dict(
            experiment="A",
            scope="record_id groups",
            method="duplicate",
            **metrics(groups, candidates, d.record_id),
        )
    )
    for col, final, kinds in [
        ("waste_category", "waste_category_standardized", ["spelling", "case"]),
        ("waste_quantity", "quantity_kg", ["representation", "wrong_unit", "missing", "anomaly"]),
        ("village_name", "village_name", ["whitespace"]),
    ]:
        ref = dataset.clean[col]
        raw = dataset.corrupted.iloc[:n].rename(columns={"Waste Qty": "waste_quantity"})[col]
        out = d[final]
        if col == "waste_quantity":
            equal = pd.Series(np.isclose(out.astype(float), ref, rtol=1e-9, equal_nan=False))
            attempted = d.unit_original.ne("kg") & out.notna()
        else:
            equal = out.eq(ref).fillna(False)
            attempted = out.notna() & out.ne(raw)
        events_ix = set(y.loc[y.error_type.isin(kinds), "corrupted_row_id"]) & u
        err = pd.Series(ref.index.isin(events_ix))
        attempted = attempted.fillna(False)
        correct = int((attempted & err & equal).sum())
        incorrect = int((attempted & err & ~equal).sum())
        rec.append(
            dict(
                experiment="B",
                scope="source cells",
                method=col,
                errors=len(events_ix),
                correct=correct,
                incorrect=incorrect,
                valid_changed=int((attempted & ~err).sum()),
                unresolved=int((err & ~attempted).sum()),
                false_correction_rate=ratio(incorrect, correct + incorrect),
                accuracy=ratio(correct, correct + incorrect),
                recovery=ratio(correct, len(events_ix)),
                coverage=ratio(correct + incorrect, len(events_ix)),
            )
        )
    return rec


def anomaly_experiment(n, seed, rate, methods):
    s = generate_synthetic(n, seed=seed, n_villages=2, rates={**ZERO, "anomaly": rate})
    a = detect_anomalies(
        s.corrupted,
        "waste_quantity",
        methods,
        group_by=["waste_category"],
        seed=seed,
        neighbours=min(20, max(3, n // 10)),
    )
    truth = s.ground_truth.corrupted_row_id
    rows = []
    for m in [*methods, "ensemble"]:
        flags = a["flagged" if m == "ensemble" else m + "_flag"]
        ix = set(a.index[flags.eq(True)])
        exceptional = set(s.metadata["exceptional_indices"])
        rows.append(
            dict(
                experiment="C",
                method=m,
                rate=rate,
                realised_rate=len(truth) / n,
                **metrics(truth, ix, range(n)),
                coverage=flags.notna().mean(),
                valid_exception_flags=len(ix & exceptional),
                exceptional_count=len(exceptional),
            )
        )
    return rows


def _errors(y, p):
    error = np.asarray(p, dtype=float) - np.asarray(y, dtype=float)
    e = error[np.isfinite(error)]
    return dict(
        n_scored=len(e),
        coverage=ratio(len(e), len(error)),
        mae=np.abs(e).mean() if len(e) else None,
        rmse=np.sqrt((e**2).mean()) if len(e) else None,
        bias=e.mean() if len(e) else None,
    )


def imputation_experiment(n, seed, rate):
    s = generate_synthetic(n, n_villages=2, seed=seed, rates=ZERO)
    columns = [
        "waste_quantity",
        "village_name",
        "waste_category",
        "collection_date",
        "households_served",
        "population",
    ]
    d = s.clean[columns].copy()
    rng = np.random.default_rng(seed)
    k = round(rate * n)
    records = []
    for mechanism in ("random", "structured", "value-dependent"):
        if mechanism == "random":
            idx = rng.choice(n, k, replace=False)
        elif mechanism == "structured":
            idx = d.sort_values(["village_name", "collection_date"]).index[:k]
        else:
            idx = d.waste_quantity.nlargest(k).index
        masked = d.copy()
        masked.loc[idx, "waste_quantity"] = np.nan
        for m in ("mean", "median", "group_median", "linear", "knn", "iterative"):
            start = perf_counter()
            if m in ("mean", "median"):
                observed = masked.waste_quantity
                estimates = observed.fillna(getattr(observed, m)())
            else:
                recovered, _ = impute(
                    masked,
                    column="waste_quantity",
                    strategy=m,
                    minimum_group_size=3,
                    predictors=["households_served", "population"],
                    seed=seed,
                    max_gap=5,
                )
                estimates = recovered.waste_quantity
            seconds = perf_counter() - start
            for key in ("overall", "village_name", "waste_category"):
                groups = [("all", d.loc[idx])] if key == "overall" else d.loc[idx].groupby(key)
                for label, part in groups:
                    records.append(
                        dict(
                            experiment="D",
                            rate=rate,
                            mechanism=mechanism,
                            method=m,
                            scope=key,
                            group=label,
                            runtime=seconds,
                            **_errors(part.waste_quantity, estimates.loc[part.index]),
                        )
                    )
    return records


def downstream(n, seed):
    """Forecast the next category observation from current predictors with a time holdout."""
    require("sklearn", "ml")
    from sklearn.impute import KNNImputer, SimpleImputer
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    s = generate_synthetic(
        n,
        n_villages=2,
        seed=seed,
        rates={**ZERO, "missing": 0.12, "representation": 0.2, "case": 0.1},
    )
    ref = s.clean
    y = ref.groupby(["village_name", "waste_category"]).waste_quantity.shift(-1)
    time = ref.collection_date
    dates = sorted(time.unique())
    if len(dates) < 5:
        raise ConfigurationError("Use at least 50 rows for forecasting.")
    cutoff = dates[int(0.75 * len(dates))]
    next_time = time.groupby([ref.village_name, ref.waste_category]).shift(-1)
    train = (next_time < cutoff) & y.notna()
    test = (time >= cutoff) & y.notna()
    dirty = s.corrupted[
        ["waste_quantity", "quantity_unit", "waste_category", "population", "households_served"]
    ]
    clean_x = clean(dirty).cleaned_data
    result = []
    for method in ("minimal", "generic", "wdk", "wdk_knn", "reference"):
        source = ref if method == "reference" else dirty
        X = source[["population", "households_served"]].copy()
        X["mass"] = clean_x.quantity_kg if method.startswith("wdk") else source.waste_quantity
        cat = (
            clean_x.waste_category_standardized
            if method.startswith("wdk")
            else source.waste_category
        )
        train_x = pd.get_dummies(X.loc[train].assign(category=cat[train]), dtype=float)
        test_x = pd.get_dummies(X.loc[test].assign(category=cat[test]), dtype=float).reindex(
            columns=train_x.columns, fill_value=0
        )
        imputer = (
            KNNImputer(n_neighbors=5)
            if method == "wdk_knn"
            else SimpleImputer(strategy="constant", fill_value=0)
            if method == "minimal"
            else SimpleImputer(strategy="median")
        )
        model = make_pipeline(StandardScaler(), imputer, Ridge())
        model.fit(train_x, y[train])
        result.append(
            dict(
                experiment="G",
                method=method,
                cutoff=cutoff,
                training_rows=int(train.sum()),
                test_rows=int(test.sum()),
                test_positions=" ".join(map(str, ref.index[test])),
                **_errors(y[test], model.predict(test_x)),
            )
        )
    return result


def scalability(n, seed):
    d = generate_synthetic(n, seed=seed).corrupted
    from .io import profile
    from .preprocessing.categories import standardize_categories
    from .preprocessing.columns import standardize_columns
    from .preprocessing.units import convert_units

    records = []
    with tempfile.TemporaryDirectory() as folder:
        from collections.abc import Callable

        stages: list[tuple[str, Callable]] = [
            ("profile", profile),
            ("columns", standardize_columns),
            ("categories", standardize_categories),
            ("units", convert_units),
            ("pipeline", clean),
            ("export", lambda x: write_table(x, Path(folder) / "records.csv")),
        ]
        for name, operation in stages:
            own = not tracemalloc.is_tracing()
            if own:
                tracemalloc.start()
            start = perf_counter()
            try:
                operation(d)
                sec = perf_counter() - start
                records.append(
                    dict(
                        experiment="F",
                        method=name,
                        actual_rows=len(d),
                        runtime=sec,
                        rows_per_second=len(d) / sec,
                        peak_python_mb=tracemalloc.get_traced_memory()[1] / 1e6 if own else None,
                    )
                )
            finally:
                if own:
                    tracemalloc.stop()
    return records


def run_benchmarks(
    sizes=(100,),
    seeds=(42,),
    experiments="ABCDEFGH",
    rates=(0.03,),
    methods=None,
    output=None,
    progress=None,
) -> pd.DataFrame:
    """Run selected synthetic experiments and persist individual records and summaries."""
    methods = methods or ALGORITHMS
    if set(experiments) - set("ABCDEFGH") or not sizes or not seeds or not rates or min(sizes) < 1:
        raise ConfigurationError("Choose A–H and non-empty sizes, rates and seeds.")
    settings = dict(
        sizes=sizes,
        seeds=seeds,
        experiments=experiments,
        rates=rates,
        methods=methods,
        defaults=RATES,
        environment=environment(),
        cpu_count=os.cpu_count(),
        machine=platform.machine(),
        started=now(),
    )
    if output:
        p = Path(output)
        p.mkdir(parents=True, exist_ok=True)
        if any(p.iterdir()):
            raise ExportError("Choose a new benchmark directory.")
    rows = []
    for n in sizes:
        for seed in seeds:
            start = perf_counter()

            def append(entries):
                for row in entries:
                    rows.append(dict(size=n, seed=seed, **row))

            if progress:
                progress(f"Processing {n} source rows, seed {seed}")
            if set(experiments) & set("AB"):
                ab = detection(generate_synthetic(n, seed=seed))
                append([r for r in ab if r["experiment"] in experiments])
            for rate in rates:
                if "C" in experiments:
                    append(anomaly_experiment(n, seed, rate, methods))
                if "D" in experiments:
                    append(imputation_experiment(n, seed, rate))
                if "E" in experiments:
                    for spatial in [True, False]:
                        q = clean(
                            generate_synthetic(
                                n, seed=seed, rates={k: rate for k in RATES}, spatial=spatial
                            ).corrupted,
                            geo={"source_crs": "EPSG:4326"},
                        ).quality_after
                        sen = sensitivity(q, seed=seed)
                        append(
                            [
                                dict(experiment="E", method=k, rate=rate, spatial=spatial, score=v)
                                for k, v in sen["scenarios"].items()
                            ]
                        )
                        append(
                            [
                                dict(
                                    experiment="E",
                                    method="Dirichlet",
                                    rate=rate,
                                    spatial=spatial,
                                    **sen["summary"],
                                )
                            ]
                        )
            if "F" in experiments:
                append(scalability(n, seed))
            if "G" in experiments:
                append(downstream(n, seed))
            if "H" in experiments:
                sample = generate_synthetic(n, seed=seed)
                for key in (
                    "full",
                    "categories",
                    "units",
                    "validation",
                    "anomaly",
                    "duplicates",
                    "geo",
                ):
                    settings_h = {
                        "anomaly": {"enabled": True, "group_by": ["waste_category_standardized"]},
                        "geo": {"source_crs": "EPSG:4326"},
                    }
                    if key != "full":
                        settings_h[key] = {"enabled": False}
                    r = clean(sample.corrupted, **settings_h)
                    labels = set(
                        sample.ground_truth.loc[
                            ~sample.ground_truth.auto_justified, "corrupted_row_id"
                        ]
                    )
                    append(
                        [
                            dict(
                                experiment="H",
                                method=key,
                                score=r.quality_score,
                                issues=len(r.unresolved_issues),
                                **metrics(
                                    labels,
                                    _positions(r.flagged_records[ID]),
                                    range(len(sample.corrupted)),
                                ),
                            )
                        ]
                    )
            settings[f"seconds_{n}_{seed}"] = perf_counter() - start
    frame = pd.DataFrame(rows)
    if output:
        (p / "protocol.json").write_text(dump(settings), encoding="utf8")
        frame.to_csv(p / "raw.csv", index=False)
        keys = [
            k
            for k in [
                "experiment",
                "method",
                "size",
                "rate",
                "mechanism",
                "scope",
                "group",
                "spatial",
            ]
            if k in frame
        ]
        frame.groupby(keys, dropna=False).mean(numeric_only=True).reset_index().to_csv(
            p / "means.csv", index=False
        )
        if "f1" in frame:
            from matplotlib.figure import Figure

            subset = frame[frame.experiment == "C"]
            if len(subset):
                (p / "figures").mkdir()
                fig = Figure(figsize=(8, 4), layout="constrained")
                ax = fig.subplots()
                subset.groupby("method").f1.mean().plot.barh(ax=ax, color="#145A45")
                ax.set(
                    xlabel="Mean F1 across defined runs",
                    title="Injected magnitude errors · synthetic records",
                    xlim=(0, 1),
                )
                fig.savefig(p / "figures" / "anomaly.png")
    return frame
