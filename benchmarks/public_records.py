"""Offline compatibility study and time-ordered transfer experiment on public registers."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import wastedatakit as w
from wastedatakit.utils import digest, environment

DATA = Path(__file__).resolve().parents[1] / "datasets" / "public"
KEY = ["borough_id", "communitydistrict"]
MEASURE = "refusetonscollected"
RATES = ["generated_tpd", "collected_tpd", "processed_tpd"]


def india(table: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Evaluate rates separately. A quoted daily rate is not a full-year cumulative mass."""
    part = table.melt(
        id_vars=["source_row", "state", "financial_year"],
        value_vars=RATES,
        var_name="measurement_basis",
        value_name="waste_quantity",
    )
    # Only the numerator is converted. A source observation is a daily rate.
    part["quantity_unit"] = "tonne"
    part["rate_denominator"] = "day"
    policy = dict(
        dates={"period_column": "financial_year", "period_kind": "year", "year_start_month": 4},
        general={
            "observation_grain": "state_fiscal_year_measure_daily_rate",
            "markers": {"missing": ["", "Not provided"]},
        },
        units={"allowed_source_units": ["tonne"]},
        duplicates={"mode": "key", "keys": ["source_row", "measurement_basis"]},
    )
    result = w.clean(part, **policy)
    out = result.cleaned_data
    # Independent integer reference for the numeric cells in this source.
    reference = part.waste_quantity.astype("string").str.replace(",", "", regex=False)
    expected = (
        pd.to_numeric(reference.where(reference.str.fullmatch(r"\d+")), errors="coerce") * 1000
    )
    if not np.allclose(
        expected.astype(float), out.quantity_kg.astype(float), rtol=0, atol=1e-8, equal_nan=True
    ):
        raise AssertionError(
            "A reported rate changed or an unresolved source cell acquired a magnitude."
        )
    if len(out) != len(part) or not out.period_status.eq("ok").all():
        raise AssertionError("Unexpected population or reporting period.")
    checks = out[
        [
            "source_row",
            "state",
            "financial_year",
            "measurement_basis",
            "quantity_original",
            "unit_status",
        ]
    ].copy()
    checks["source_text"] = part["waste_quantity"]
    checks["kg_per_day"] = out["quantity_kg"]
    checks = checks.drop(columns="quantity_original")
    return dict(
        source_rows=len(table),
        measurements=len(part),
        observed_numeric=int(expected.notna().sum()),
        unresolved=int(expected.isna().sum()),
        issues=result.unresolved_issues.rule_id.value_counts().to_dict(),
        converted_by_basis=checks.groupby("measurement_basis").kg_per_day.count().to_dict(),
        config=policy,
        unit="kg per day",
    ), checks


def district_months(table: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Retain source units and codes and isolate a complete consecutive period panel."""
    policy = dict(
        general={"observation_grain": "district_month"},
        dates={
            "period_column": "month",
            "period_kind": "month",
            "group_by": KEY,
            "check_period_gaps": True,
        },
        columns={"auto_detect": False},
        units={"enabled": False},
        duplicates={"mode": "key", "keys": [*KEY, "month"]},
        validation={"required": [*KEY, "month", MEASURE], "reporting_key": [*KEY, "month"]},
    )
    result = w.clean(table, **policy)
    d = result.cleaned_data
    if len(d) != len(table) or not d.period_status.eq("ok").all():
        raise ValueError("Unresolved reporting month or a changed population.")
    if (
        d[[*KEY, "month", MEASURE]].isna().any().any()
        or d.duplicated(KEY + ["reporting_period_start"]).any()
    ):
        raise ValueError(
            "Resolve absent measurements or competing district months before forecasting."
        )
    if not d[KEY].equals(table[KEY]):
        raise AssertionError("Source district identifiers changed.")
    counts = d.groupby("reporting_period_start").size()
    districts = len(d[KEY].drop_duplicates())
    complete = counts.index[counts.eq(districts)]
    panel = d[d.reporting_period_start.isin(complete)].copy()
    panel = panel.sort_values([*KEY, "reporting_period_start"]).reset_index(drop=True)
    if len(complete) < 9 or len(pd.date_range(complete.min(), complete.max(), freq="MS")) != len(
        complete
    ):
        raise ValueError(
            "At least nine contiguous complete months are needed for the three forecast cutoffs."
        )
    panel[MEASURE] = pd.to_numeric(panel[MEASURE], errors="raise")
    if not np.isfinite(panel[MEASURE]).all():
        raise ValueError("Unresolved district measurement.")
    return dict(
        source_rows=len(table),
        retained_records=len(d),
        districts=districts,
        complete_months=len(complete),
        start=complete.min(),
        end=complete.max(),
        forecast_panel_records=len(panel),
        omitted_from_forecast=counts[counts.ne(districts)].to_dict(),
        open_findings=result.unresolved_issues.rule_id.value_counts().to_dict(),
        missing_source_cells=table.isna().sum().astype(int).to_dict(),
        config=policy,
        unit="DSNY reported tons per district-month",
    ), panel


def forecast(panel: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    """Predict the next month using only observed history and held-out boroughs."""
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    order = [*KEY, "reporting_period_start"]
    panel = panel.sort_values(order).reset_index(drop=True)
    history, _ = w.engineer(
        panel,
        names=["lag", "rolling_mean", "rolling_std"],
        group_by=KEY,
        series=MEASURE,
        time_column="reporting_period_start",
        window=3,
    )
    # Outcome construction is confined to evaluation. Feature histories are shifted back.
    history["target_month"] = panel.groupby(KEY).reporting_period_start.shift(-1)
    history["target"] = panel.groupby(KEY)[MEASURE].shift(-1)
    history = history.dropna(subset=["target", "rolling_std", "lag", "rolling_mean"])
    predictors = [MEASURE, "lag", "rolling_mean", "rolling_std"]
    records = []
    for cutoff in sorted(history.reporting_period_start.unique())[-3:]:
        for borough in sorted(history.borough_id.unique()):
            train = history.loc[(history.target_month < cutoff) & (history.borough_id != borough)]
            test = history.loc[
                (history.reporting_period_start == cutoff) & (history.borough_id == borough)
            ]
            if train.empty or test.empty or train.target_month.max() >= cutoff:
                raise ValueError(
                    "Check that the requested space and time split has disjoint training data."
                )
            methods = {
                "persistence": (None, [MEASURE]),
                "ridge_current": (make_pipeline(StandardScaler(), Ridge()), [MEASURE]),
                "ridge_history": (make_pipeline(StandardScaler(), Ridge()), predictors),
                "forest_history": (
                    RandomForestRegressor(
                        n_estimators=64, max_depth=8, random_state=seed, n_jobs=1
                    ),
                    predictors,
                ),
            }
            for name, (model, cols) in methods.items():
                if model is None:
                    predicted = test[MEASURE].to_numpy()
                else:
                    model.fit(train[cols], train.target)
                    predicted = model.predict(test[cols])
                for (_, row), value in zip(test.iterrows(), predicted, strict=True):
                    records.append(
                        dict(
                            method=name,
                            borough_id=borough,
                            communitydistrict=row.communitydistrict,
                            origin=cutoff,
                            target_month=row.target_month,
                            training_rows=len(train),
                            last_training_target=train.target_month.max(),
                            test_key=row.wdk_row_id,
                            observed=row.target,
                            prediction=value,
                            error=value - row.target,
                        )
                    )
    return pd.DataFrame(records)


def summarise(records: pd.DataFrame) -> pd.DataFrame:
    """Summarise paired errors across observations, retaining split-level raw values."""
    if (
        records.duplicated(["method", "test_key"]).any()
        or records.groupby("test_key").size().nunique() != 1
    ):
        raise ValueError("Models must predict the same test observations exactly once.")
    return (
        records.groupby("method")
        .error.agg(
            n="size",
            mae=lambda x: x.abs().mean(),
            rmse=lambda x: np.sqrt((x**2).mean()),
            bias="mean",
        )
        .reset_index()
    )


def run(output: Path) -> None:
    """Recompute the bundled public checks without accessing any network service."""
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Choose an empty output directory.")
    files = [DATA / "india-state-tpd.csv", DATA / "nyc-district-month.csv"]
    inputs = {p.name: digest(p.read_bytes()) for p in files}
    if inputs != json.loads((DATA / "hashes.json").read_text(encoding="utf8")):
        raise ValueError("This script requires the frozen public extracts.")
    india_stats, rates = india(w.load(files[0]))
    city_stats, panel = district_months(w.load(files[1]))
    predictions = forecast(panel)
    summary = summarise(predictions)
    output.mkdir(parents=True, exist_ok=True)
    rates.to_csv(output / "india-rates.csv", index=False)
    predictions.to_csv(output / "held-out.csv", index=False)
    summary.to_csv(output / "forecast.csv", index=False)
    report = dict(
        india=india_stats,
        nyc=city_stats,
        input_sha256=inputs,
        package_version=w.__version__,
        seed=42,
        environment=environment(),
    )
    (output / "protocol.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    print(india_stats)
    print(city_stats)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
