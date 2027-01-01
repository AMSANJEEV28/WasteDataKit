"""Shared safe serialization and dependency helpers."""

import hashlib
import importlib
import json
import platform
import sys
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from .exceptions import ConfigurationError, OptionalDependencyError

RES = Path(__file__).with_name("resources")
ID = "wdk_row_id"


def now() -> str:
    return datetime.now(UTC).isoformat()


def require(name: str, extra: str):
    try:
        return importlib.import_module(name)
    except (ImportError, OSError) as e:
        raise OptionalDependencyError(
            f"Install wastedatakit[{extra}] and native dependencies for {name}. {e}"
        ) from e


def environment() -> dict:
    packages = {}
    for k in [
        "wastedatakit",
        "pandas",
        "numpy",
        "scipy",
        "scikit-learn",
        "geopandas",
        "shapely",
        "pyproj",
        "rapidfuzz",
        "pyogrio",
        "streamlit",
        "plotly",
        "matplotlib",
        "weasyprint",
        "pydantic",
        "PyYAML",
        "openpyxl",
        "pyarrow",
        "jinja2",
        "typer",
    ]:
        try:
            packages[k] = version(k)
        except PackageNotFoundError:
            continue
    # Source checkouts can shadow a different installed distribution.
    from ._version import __version__

    packages["wastedatakit"] = __version__
    return dict(
        python=sys.version,
        platform=platform.platform(),
        cpu=platform.processor() or platform.machine(),
        dependencies=packages,
    )


def parse_yaml(text: str) -> dict:
    if len(text) > 2_000_000:
        raise ConfigurationError("YAML exceeds 2 MB. Split the configuration.")
    try:
        if any(isinstance(t, yaml.tokens.AliasToken) for t in yaml.scan(text)):
            raise ConfigurationError("Expand YAML anchors before use.")
        obj = yaml.safe_load(text)
        if not isinstance(obj, dict):
            raise ConfigurationError("Expected a YAML mapping.")
        return obj
    except (yaml.YAMLError, RecursionError) as e:
        raise ConfigurationError("Check YAML syntax and nesting.") from e


def read_yaml(path: Path | str) -> dict:
    return parse_yaml(Path(path).read_text(encoding="utf-8-sig"))


def scalar(x: Any) -> Any:
    if isinstance(x, (dict, list, tuple)):
        return json_safe(x)
    if x is None or pd.isna(x):
        return None
    if isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, float) and not np.isfinite(x):
        return str(x)
    if isinstance(x, (float, int, str, bool)):
        return x
    return str(x)


def json_safe(x: Any) -> Any:
    if isinstance(x, pd.DataFrame):
        return json_safe(x.to_dict("records"))
    if isinstance(x, dict):
        return {str(k): json_safe(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set, np.ndarray)):
        return [json_safe(v) for v in x]
    return scalar(x)


def dump(x: Any) -> str:
    return json.dumps(json_safe(x), ensure_ascii=False, indent=2, allow_nan=False)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def row_ids(n: int) -> list[str]:
    return [f"WDK-{i:06d}" for i in range(1, n + 1)]


def numbers(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce").astype(float).replace([np.inf, -np.inf], np.nan)


def merge(base: dict, changes: dict) -> dict:
    out = base.copy()
    for k, v in changes.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out
