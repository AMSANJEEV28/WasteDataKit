import pandas as pd
import pytest

import wastedatakit as w
from wastedatakit.anomaly import Detector, detect_anomalies
from wastedatakit.exceptions import ConfigurationError
from wastedatakit.missing import GroupImputer, impute


def test_threshold():
    r = (
        w.Pipeline()
        .detect_outliers(method="threshold", maximum=5000)
        .run("datasets/examples/acceptance.csv")
    )
    assert r.anomalies.flagged.sum() == 1
    assert r.anomalies.flagged.iloc[6]
    assert pd.isna(r.anomalies.flagged.iloc[4])


def test_missing():
    data = pd.DataFrame(
        {
            "population": [10, 12, 13, None, 100, 101, 102, None],
            "village_name": ["a"] * 4 + ["b"] * 4,
        }
    )
    r = w.clean(
        data, missing={"column": "population", "strategy": "group_median", "minimum_group_size": 3}
    )
    assert list(r.imputed_values.estimate) == [12, 101]
    assert r.quality_before["observed_completeness"] == r.quality_after["observed_completeness"]
    assert r.quality_after["analytical_completeness"] == 100
    with pytest.raises(ConfigurationError):
        GroupImputer("worker_id")


@pytest.mark.parametrize(
    "m",
    [
        "constant",
        "mode",
        "mean",
        "median",
        "group_mean",
        "group_median",
        "ffill",
        "bfill",
        "linear",
        "time",
        "knn",
        "iterative",
        "regression",
    ],
)
def test_imputers(m):
    data = pd.DataFrame(
        {
            "x": [10, 12, None, 14, 15, 17, 18],
            "p": list(range(7)),
            "collection_date": pd.date_range("2025-01-01", periods=7),
        }
    )
    out, log = impute(
        data, column="x", strategy=m, minimum_group_size=2, constant=12, predictors=["p"]
    )
    assert len(log) == 1 and out.x.notna().all()


def test_anomalies():
    x = pd.DataFrame({"a": list(range(30)) + [1000]})
    a = detect_anomalies(
        x, "a", ["zscore", "iqr", "modified_zscore", "mad", "isolation_forest", "lof", "dbscan"]
    )
    assert a.flagged.iloc[-1] and a.executed.min() == 7
    assert detect_anomalies(x.iloc[:2], "a").flagged.isna().all()
    assert detect_anomalies(pd.DataFrame({"a": [8] * 20}), "a").flagged.isna().all()
    for m in ("lof", "isolation_forest"):
        assert len(Detector(m).fit(x.iloc[:28]).score(x.iloc[28:])) == 3


def test_forward_fill_requires_past_support():
    data = pd.DataFrame(
        {
            "x": [10, 12, None, 14, 15, 17, 18],
            "collection_date": pd.date_range("2025-01-01", periods=7),
        }
    )
    out, log = impute(data, column="x", strategy="ffill", forecasting=True)
    assert log.empty and pd.isna(out.x.iloc[2])
    with pytest.raises(ConfigurationError):
        impute(data, column="x", strategy="bfill", forecasting=True)
