"""Versioned material dictionaries, separate from collection streams."""

from functools import lru_cache

import pandas as pd
from rapidfuzz import fuzz, process

from ..config import Categories
from ..exceptions import ConfigurationError
from ..utils import RES, read_yaml
from .text import normalize_text


def taxonomy(config: Categories | None = None) -> dict:
    c = config or Categories()
    t = c.custom or read_yaml(
        RES / "waste_taxonomy.yaml" if c.taxonomy == "default" else c.taxonomy
    )
    if not t.get("version") or not isinstance(t.get("materials"), dict):
        raise ConfigurationError("Taxonomy requires version and materials.")
    return t


def classifier(c: Categories):
    t = taxonomy(c)

    def norm(x):
        return normalize_text(str(x), "fold", True)

    index: dict[str, set] = {}
    targets = {}

    def add(word, pair):
        index.setdefault(norm(word), set()).add(pair)

    for name, children in t["materials"].items():
        targets[name] = (name, None)
        add(name, (name, None))
        if not name.endswith("waste"):
            add(name + " waste", (name, None))
        for sub in children:
            targets[sub] = (name, sub)
            add(sub, (name, sub))
    lang = (
        read_yaml(RES / "multilingual_aliases.yaml")
        if not c.custom and c.taxonomy == "default"
        else {}
    )
    for alias, target in {**t.get("aliases", {}), **lang}.items():
        if target not in targets:
            raise ConfigurationError(f"Unknown alias destination {target}.")
        add(alias, targets[target])
    confirmed = {norm(a): b for a, b in c.aliases.items()}
    for a, b in confirmed.items():
        if b not in targets:
            raise ConfigurationError(f"Unknown confirmed material {b}.")
        index[a] = {targets[b]}
    rejected = {norm(a) for a in c.rejected}
    streams = {norm(a): stream for stream, words in t.get("streams", {}).items() for a in words}

    @lru_cache(maxsize=50000)
    def match(raw):
        k = norm(raw)
        if k in rejected:
            return None, None, "rejected", None, True, None, None
        if not k or k == "unknown":
            return None, None, "unknown", None, True, None, None
        if k in streams and k not in confirmed:
            return None, None, "stream", 100.0, False, None, streams[k]
        if k in index and len(index[k]) == 1:
            cat, sub = next(iter(index[k]))
            return (
                cat,
                sub,
                "confirmed" if k in confirmed else "dictionary",
                100.0,
                False,
                None,
                None,
            )
        hits = (
            {
                cat
                for word, pairs in index.items()
                if len(word) > 2 and " " + word + " " in " " + k + " "
                for cat, _ in pairs
            }
            if c.phrase_matching
            else set()
        )
        if hits:
            return (
                None,
                None,
                "ambiguous" if len(hits) > 1 else "phrase",
                None,
                True,
                " | ".join(sorted(hits)),
                None,
            )
        found = process.extractOne(
            k, index.keys(), scorer=fuzz.ratio, score_cutoff=c.fuzzy_threshold
        )
        if found:
            return (
                None,
                None,
                "fuzzy",
                round(found[1], 2),
                True,
                " | ".join(sorted({p[0] for p in index[found[0]]})),
                None,
            )
        return None, None, "unknown", None, True, None, None

    return match, str(t["version"])


FIELDS = [
    "waste_category_standardized",
    "waste_subcategory_standardized",
    "category_match_method",
    "category_similarity_score",
    "category_review_required",
    "category_suggestion",
    "waste_stream_standardized",
]


def standardize_categories(
    data: pd.DataFrame,
    column: str = "waste_category",
    taxonomy: str = "default",
    config: Categories | None = None,
    **opts,
) -> pd.DataFrame:
    """Append dictionary results and advisory suggestions. Never replace raw descriptions."""
    c = config or Categories(column=column, taxonomy=taxonomy, **opts)
    match, v = classifier(c)
    out = data.copy()
    if c.column not in out:
        return out
    if "waste_category_original" not in out:
        out["waste_category_original"] = out[c.column]
    rows = [
        match(str(x)) if not pd.isna(x) else (None, None, "missing", None, True, None, None)
        for x in out[c.column]
    ]
    out[FIELDS] = pd.DataFrame(rows, index=out.index, columns=FIELDS)
    out["category_taxonomy_version"] = v
    return out
