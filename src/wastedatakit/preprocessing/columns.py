"""Conservative column matching. Fuzzy and token matches are advisory."""

import re

import pandas as pd
from rapidfuzz import fuzz, process

from ..config import Columns
from ..exceptions import ColumnMappingError
from ..utils import ID, RES, read_yaml
from .text import normalize_text

SCHEMA = read_yaml(RES / "schema.yaml")
CANONICAL: list[str] = sum(SCHEMA.values(), [])
ALIASES = read_yaml(RES / "column_aliases.yaml")


def key(s: str) -> str:
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", normalize_text(s, compatibility=True))
    return re.sub(r"[\W_]+", "_", text.casefold()).strip("_")


def match_columns(df: pd.DataFrame, config: Columns | None = None) -> pd.DataFrame:
    c = config or Columns()
    names = {k: [k] for k in CANONICAL}
    for src in (ALIASES, c.aliases):
        for canonical, words in src.items():
            for a in words:
                if canonical not in names.setdefault(key(a), []):
                    names[key(a)].append(canonical)
    rows = []
    for raw in df.columns:
        k = key(str(raw))
        match = re.search(
            r"_(kg|kgs|g|gm|grams|kilograms|tonne|quintal|mg|litres|liter|l|km|m|ml|lb|oz)$", k
        )
        unit = c.header_units.get(str(raw), match.group(1) if match else None)
        source = k if k in names or not match else k[: match.start()]
        choices = names.get(source, [])
        score = 100.0
        method = "canonical" if k in CANONICAL else "alias"
        status = "apply"
        reason = ""
        if raw in c.exclude:
            status, method = "excluded", "manual"
        elif raw in c.mapping:
            choices, method = [c.mapping[raw]], "manual"
        elif not c.auto_detect:
            choices, method = [raw], "unchanged"
        elif not choices:
            best = (
                process.extract(
                    k,
                    names.keys(),
                    scorer=fuzz.token_sort_ratio,
                    processor=lambda a: a.replace("_", " "),
                    limit=3,
                )
                if c.fuzzy_matching and k
                else []
            )
            score = best[0][1] if best else 0
            method = "token" if score == 100 else "fuzzy"
            choices = list(
                dict.fromkeys(names[a][0] for a, v, _ in best if v >= c.fuzzy_review_threshold)
            )
            status = (
                ("high suggestion" if score >= c.fuzzy_high_threshold else "review")
                if choices
                else "unmapped"
            )
            reason = "Manual confirmation required" if choices else "No strong match"
        elif len(choices) > 1:
            status, reason = "conflict", "Ambiguous alias"
        rows.append(
            dict(
                original=raw,
                suggested=choices[0] if choices else None,
                method=method,
                similarity=round(score, 2),
                unit=unit,
                status=status,
                alternatives=" | ".join(choices[1:]),
                reason=reason,
            )
        )
    result = pd.DataFrame(
        rows,
        columns=[
            "original",
            "suggested",
            "method",
            "similarity",
            "unit",
            "status",
            "alternatives",
            "reason",
        ],
    )
    for dest, group in result[result.status == "apply"].groupby("suggested"):
        if dest == ID and not (len(group) == 1 and group.original.iloc[0] == ID):
            raise ColumnMappingError("wdk_row_id is reserved.")
        if len(group) > 1:
            preferred = group[group.method == "manual"]
            idx = (
                group.index.difference(preferred.index)
                if len(preferred) == 1 and dest not in set(group.original) - set(preferred.original)
                else group.index
            )
            result.loc[idx, "status"] = "conflict"
            result.loc[idx, "reason"] = "Competing sources: " + ", ".join(group.original)
    return result


def standardize_columns(
    data: pd.DataFrame, config: Columns | None = None, **options
) -> pd.DataFrame:
    """Rename exact and confirmed sources, retaining competing values."""
    c = config or Columns(**options)
    from ..io import load

    df = load(data) if data.columns.duplicated().any() else data.copy()
    m = match_columns(df, c)
    out = df.drop(columns=c.exclude, errors="ignore")
    out = out.rename(
        columns={r.original: r.suggested for r in m.itertuples() if r.status == "apply"}
    )
    if out.columns.duplicated().any():
        raise ColumnMappingError(
            "The mapping would overwrite an existing column. Resolve the conflict first."
        )
    conflicts = {}
    for dest, cols in c.coalesce.items():
        if not cols or not set(cols) <= set(df) or (dest in out and dest not in cols):
            raise ColumnMappingError("Check coalescing sources and destination.")
        block = df[cols].replace(r"^\s*$", None, regex=True)
        mask = block.nunique(axis=1) > 1
        out[dest] = block.bfill(axis=1).iloc[:, 0].mask(mask)
        conflicts[dest] = list(map(int, mask.to_numpy().nonzero()[0]))
    out.attrs["mapping"] = m.to_dict("records")
    out.attrs["coalesce_conflicts"] = conflicts
    out.attrs["header_units"] = {
        r.suggested: r.unit for r in m.itertuples() if r.unit and r.status == "apply"
    }
    return out
