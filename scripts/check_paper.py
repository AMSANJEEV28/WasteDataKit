"""Check this development manuscript and optionally reproduce its supporting studies.

A successful check covers repository evidence only. No code can certify authorship,
the duration of public access, research adoption or a journal decision.
"""

import argparse
import csv
import json
import re
import subprocess
import sys
import tempfile
import tomllib
from datetime import datetime
from hashlib import sha256
from math import isclose
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
RESULTS = ROOT / "benchmarks" / "results"
REQUIRED = (
    "Summary",
    "Statement of need",
    "State of the field",
    "Software design",
    "Research impact statement",
    "AI usage disclosure",
    "Acknowledgements",
    "References",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return path.read_text(encoding="utf-8")


def rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def manuscript():
    """Catch formatting, missing asset, citation and provenance errors before compilation."""
    text = read(PAPER / "paper.md")
    _, front, body = text.split("---\n", 2)
    metadata = yaml.safe_load(front)
    citation = yaml.safe_load(read(ROOT / "CITATION.cff"))
    package = tomllib.loads(read(ROOT / "pyproject.toml"))["project"]
    require(metadata["title"] == citation["title"], "Check title consistency.")
    require(
        package["version"] == citation["version"] and package["version"] in body,
        "Update manuscript and citation versions.",
    )
    require(
        citation["license"] == package["license"] == "MIT"
        and "MIT License" in read(ROOT / "LICENSE"),
        "Check software licence.",
    )
    datetime.strptime(metadata["date"], "%d %B %Y")
    affiliations = {str(x["index"]): x["name"] for x in metadata["affiliations"]}
    require(len(affiliations) == len(metadata["affiliations"]), "Use distinct affiliations.")
    require(
        [x["name"] for x in metadata["authors"]] == [x["name"] for x in package["authors"]],
        "Check paper and package authors.",
    )
    require(
        len(citation["authors"]) == len(metadata["authors"]),
        "Check the authors in CITATION.cff.",
    )
    for author, credited in zip(metadata["authors"], citation["authors"]):
        require(
            author["given-names"] == credited["given-names"]
            and author["surname"] == credited["family-names"]
            and affiliations.get(str(author["affiliation"])) == credited["affiliation"],
            "Check author spelling and affiliation in the paper and CITATION.cff.",
        )
        for key in str(author["affiliation"]).split(","):
            require(affiliations.get(key.strip(), "").strip(), "Unresolved affiliation.")
    require(tuple(re.findall(r"^# (.+)$", body, re.M)) == REQUIRED, "Review the paper headings.")
    sections = re.split(r"^# .+$", body, flags=re.M)
    require(all(x.strip() for x in sections[1:-1]), "Complete every manuscript section.")
    prose = re.sub(r"!\[.*?\]\(.*?\)\{.*?\}|\[@[^\]]+\]|^# .*$", "", body, flags=re.M)
    words = len(re.findall(r"\b\w+(?:[’.-]\w+)*\b", prose))
    require(750 <= words <= 1750, "Review the manuscript length.")
    bib = read(PAPER / metadata["bibliography"])
    keys = re.findall(r"^@\w+\{([^,]+),", bib, re.M)
    cited = set(re.findall(r"@([a-zA-Z0-9_-]+)", body))
    require(
        len(keys) == len(set(keys)) and set(keys) == cited,
        "Resolve unused, duplicate or missing reference keys.",
    )
    assets = re.findall(r"!\[.*?\]\(([^)]+)\)", body)
    require(assets and all((PAPER / a).is_file() for a in assets), "Restore the figure files.")
    require(
        set(re.findall(r"\\autoref\{([^}]+)\}", body)) == set(re.findall(r"\{#([^ }]+)", body)),
        "Check figure labels.",
    )
    for name, sha in json.loads(read(ROOT / "datasets/public/hashes.json")).items():
        require(
            sha256((ROOT / "datasets/public" / name).read_bytes()).hexdigest() == sha,
            "Frozen data changed.",
        )
    ledger = RESULTS / "reporting-coverage"
    protocol = json.loads(read(ledger / "protocol.json"))
    for name, sha in protocol["code_sha256"].items():
        require(
            sha256((ROOT / "benchmarks" / name).read_bytes()).hexdigest() == sha,
            "Reproduce the coverage study after editing scripts.",
        )
    collection, processing = rows(ledger / "summary.csv")
    rates = rows(ledger / "rates.csv")
    unresolved = rows(ledger / "unresolved.csv")
    values = [f"{float(collection[k]):.2f}%" for k in ("paired_pct", "mixed_population_pct")]
    require(all(v in body for v in values), "Paper ratios diverged from the reporting ledger.")
    require(
        f"{collection['reporters']} jurisdictions" in body
        and f"{len(rates)} daily rates" in body
        and str(len(rates) - len(unresolved)) + " contained" in body,
        "Review the paper populations.",
    )
    require(len(unresolved) == 3 and processing["reporters"] == "35", "Review unresolved inputs.")
    forecast = rows(RESULTS / "public/forecast.csv")
    require(
        len(forecast) == 4 and all(f"{item['n']} district-months" in body for item in forecast),
        "Review forecast populations.",
    )
    print(
        f"Paper checks passed for {package['version']} · approximately {words} prose words · {len(keys)} citations · {len(assets)} figure(s)"
    )
    print(
        "Independent checks of development history, research use and human authorship still apply."
    )


def replay():
    """Run on the installed package and compare against each published observation ledger."""
    import pandas as pd

    import wastedatakit as w

    require(
        w.__version__ == tomllib.loads(read(ROOT / "pyproject.toml"))["project"]["version"],
        "Install this revision before replay.",
    )
    # Also derive the paper figures directly from a wide source table with the
    # installed library. The original longitudinal study script remains separate.
    source = w.load(ROOT / "datasets/public/india-state-tpd.csv")
    for item in rows(RESULTS / "reporting-coverage/summary.csv"):
        totals, ledger = w.reporting_coverage(
            source,
            entity="state",
            period="financial_year",
            generated="generated_tpd",
            outcome=item["basis"],
            unit="tonne/day",
        )
        require(len(totals) == 1, "Check the financial year.")
        require(
            int(ledger.paired.sum()) == int(item["reporters"]),
            "Check the reporting population.",
        )
        for metric in ("paired_pct", "mixed_population_pct", "change_pp"):
            require(
                isclose(totals.iloc[0][metric], float(item[metric]), abs_tol=1e-8, rel_tol=0),
                "Reporting comparison changed for " + item["basis"],
            )
    print("Installed API matched both sets of reporting populations and ratios.")
    studies = {
        "reporting_coverage": ("reporting-coverage", ["summary", "rates", "unresolved"]),
        "instrument_study": ("instruments", ["by_seed", "summary"]),
        "short_history": ("short-history", ["by_seed", "summary"]),
        "public_records": ("public", ["forecast", "held-out", "india-rates"]),
    }
    with tempfile.TemporaryDirectory() as staging:
        for study, (folder, files) in studies.items():
            out = Path(staging) / folder
            args = [
                sys.executable,
                str(ROOT / "benchmarks" / (study + ".py")),
                "--output",
                str(out),
            ]
            subprocess.run(args, stdout=subprocess.DEVNULL, check=True)
            for stem in files:
                name = stem + ".csv"
                expected = RESULTS / folder / name
                generated = out / name
                if folder == "public" and stem != "india-rates":
                    # Preserve zero-padded identifiers. Allow round-off across numerical libraries.
                    dtypes = {"communitydistrict": str, "borough_id": str}
                    pd.testing.assert_frame_equal(
                        pd.read_csv(expected, dtype=dtypes),
                        pd.read_csv(generated, dtype=dtypes),
                        rtol=1e-8,
                        atol=1e-7,
                        check_exact=False,
                    )
                else:
                    require(
                        rows(expected) == rows(generated), "Investigate different values in " + name
                    )
            print(f"{study} matched {len(files)} tables.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--replay",
        action="store_true",
        help="Recompute all four analyses. Install the ml extra first.",
    )
    args = parser.parse_args()
    manuscript()
    if args.replay:
        replay()
