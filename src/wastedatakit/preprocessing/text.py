"""Script-preserving Unicode and missing-status handling."""

import re
import unicodedata

import pandas as pd

from ..config import MARKERS


def normalize_text(
    value, case: str | None = None, punctuation: bool = False, compatibility: bool = False
):
    """Normalise visible strings while preserving scripts and nonstrings."""
    if not isinstance(value, str):
        return value
    x = unicodedata.normalize("NFKC" if compatibility else "NFC", value)
    x = re.sub("[\u200b\ufeff\u2060]", "", x)
    if punctuation:
        x = "".join(" " if unicodedata.category(c).startswith("P") else c for c in x)
    x = " ".join(x.split())
    return unicodedata.normalize(
        "NFC",
        {"lower": x.lower, "title": x.title, "fold": x.casefold, "upper": x.upper, None: lambda: x}[
            case
        ](),
    )


def statuses(s: pd.Series, markers: dict | None = None) -> pd.Series:
    lookup = {
        normalize_text(x, "fold"): key for key, vs in (markers or MARKERS).items() for x in vs
    }
    k = s.astype("string").str.strip().str.casefold()
    result = k.map(lookup).fillna("observed")
    if isinstance(s.name, str) and (
        s.name.endswith("_id") or s.name in {"administrative_code", "ward_number"}
    ):
        # Non-empty codes can legitimately spell NA, NULL or Unknown.
        result[:] = "observed"
    result.loc[k.isna() | k.eq("")] = "missing"
    result.loc[k.isin(["0", "0.0", "0.00"])] = "confirmed_zero"
    return result
