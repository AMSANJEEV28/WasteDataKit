"""Explicitly combine compatible delimited tables without aggregating observations."""

from pathlib import Path

import pandas as pd

from .config import Input
from .exceptions import DatasetLoadError, SchemaConflictError
from .io import load


def load_many(paths: list[str | Path], grain: str, **options) -> pd.DataFrame:
    """Append ordered CSV/TSV extracts of the same declared grain and exact schema.

    Supply a non-empty list of local files and one verified observation grain.
    Reader options apply to all files. Missing grain, inconsistent headers and
    conflicting grain declarations raise SchemaConflictError. Aggregate size
    limits apply before loading. The original row ranges are stored in attrs.
    """
    if not paths or not grain.strip() or grain == "unspecified":
        raise SchemaConflictError(
            "Choose at least one extract and an explicit common observation grain."
        )
    cfg = Input(**options)
    sources = [Path(f) for f in paths]
    if any(not f.is_file() or f.suffix.lower() not in {".csv", ".tsv", ".txt"} for f in sources):
        raise DatasetLoadError("Batch loading requires local CSV, TSV or delimited TXT extracts.")
    if sum(f.stat().st_size for f in sources) > cfg.max_mb * 1024**2:
        raise DatasetLoadError("Combined extracts exceed max_mb. Reduce the batch size.")
    frames: list[pd.DataFrame] = []
    members: list[dict] = []
    malformed: list[dict] = []
    n = 0
    for order, path in enumerate(sources, 1):
        frame = load(path, **options)
        meta = frame.attrs["wdk"]
        if frames and (
            list(frame) != list(frames[0]) or meta["source_columns"] != members[0]["source_columns"]
        ):
            raise SchemaConflictError(
                "Extract headings differ. Use the same ordered source columns."
            )
        if "observation_grain" in frame and not frame["observation_grain"].dropna().eq(grain).all():
            raise SchemaConflictError("Each extract must have the same declared observation grain.")
        members.append(
            dict(
                **{k: v for k, v in meta.items() if k != "malformed"},
                part=order,
                first_position=n,
                stop_position=n + len(frame),
            )
        )
        malformed.extend(dict(m, part=order) for m in meta["malformed"])
        n += len(frame)
        frame.attrs = {}
        frames.append(frame)
    result = pd.concat(frames, ignore_index=True)
    result.attrs["wdk"] = {
        "name": f"{len(frames)} compatible extracts",
        "source_columns": members[0]["source_columns"],
        "members": members,
        "observation_grain": grain,
        "malformed": malformed,
    }
    result.attrs["_wdk_paths"] = [str(p.resolve()) for p in sources]
    return result
