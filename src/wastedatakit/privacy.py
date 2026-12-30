"""Explicit privacy reductions. Pseudonyms remain sensitive data."""

import hashlib
import hmac
import secrets

import pandas as pd


def privatize(
    data: pd.DataFrame,
    remove=(),
    identifiers=(),
    precision: int | None = None,
    key: bytes | None = None,
) -> pd.DataFrame:
    """Drop columns, pseudonymise selected IDs and optionally round coordinates."""
    out = data.drop(columns=list(remove)).copy()
    key = key or secrets.token_bytes(32)
    for col in identifiers:
        out[col] = out[col].map(
            lambda x: (
                hmac.new(key, (col + "|" + str(x)).encode(), hashlib.sha256).hexdigest()[:24]
                if pd.notna(x)
                else None
            )
        )
    if precision is not None:
        if "geometry" in out:
            raise ValueError("Remove exact geometry before reducing coordinate precision.")
        for k in ("latitude", "longitude"):
            if k in out:
                out[k] = pd.to_numeric(out[k], errors="raise").round(precision)
    out.attrs = {}
    return out
