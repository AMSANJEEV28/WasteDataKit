"""Compare reporting populations in the 2021–22 CPCB table. No imputations."""

import argparse
import csv
import json
from pathlib import Path

import pandas as pd

import wastedatakit as w
from wastedatakit.utils import digest

if __package__:
    from .public_records import DATA, RATES, india
else:
    from public_records import DATA, RATES, india

# Separate transcription of the printed TOTAL row, page 4, tonnes per day.
PRINTED = {"generated_tpd": 170339, "collected_tpd": 156449, "processed_tpd": 91511}
SOURCE = "https://sansad.in/getFile/annex/267/AU358_HZOAc7.pdf?source=pqars"


def compare(rates: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Report ratios of sums on explicit populations, never an average of percentages."""
    axes = ["source_row", "state", "financial_year"]
    if rates[axes].isna().any().any() or rates.financial_year.nunique() != 1:
        raise ValueError("Use complete keys and one reporting year.")
    if rates.duplicated(["source_row", "measurement_basis"]).any():
        raise ValueError("Reconcile duplicate reporting keys before matching.")
    data = (
        rates.pivot(index=axes, columns="measurement_basis", values="kg_per_day").astype(float)
        / 1000
    )
    if (
        len(data) != 36
        or set(data) != set(RATES)
        or data.index.get_level_values("state").nunique() != 36
    ):
        raise ValueError("Use the frozen 36-jurisdiction table and the three published measures.")
    gen = data.generated_tpd
    if (
        gen.isna().any()
        or (gen <= 0).any()
        or (data < 0).any().any()
        or data.isin([float("inf")]).any().any()
    ):
        raise ValueError(
            "This analysis requires positive generation and finite nonnegative observations."
        )
    out = []
    for basis in RATES[1:]:
        paired = gen.notna() & data[basis].notna()
        if not paired.any():
            raise ValueError("No matched rates for " + basis)
        num = data.loc[paired, basis].sum()
        den = gen[paired].sum()
        all_gen = gen.sum()
        matched = 100 * num / den
        mixed = 100 * num / all_gen
        out.append(
            {
                "basis": basis,
                "reporters": int(paired.sum()),
                "rows": len(data),
                "observed_tpd": num,
                "paired_generation_tpd": den,
                "all_generation_tpd": all_gen,
                "paired_pct": matched,
                "mixed_population_pct": mixed,
                "change_pp": matched - mixed,
                "printed_tpd": PRINTED[basis],
                "printed_minus_numeric_tpd": PRINTED[basis] - num,
                "printed_ratio_pct": 100 * PRINTED[basis] / PRINTED["generated_tpd"],
            }
        )
    excluded = rates.loc[
        rates.kg_per_day.isna(), [*axes, "measurement_basis", "source_text", "unit_status"]
    ]
    return pd.DataFrame(out), excluded.copy()


def run(output: Path) -> None:
    """Write the population ledger, source transcription check and protocol offline."""
    source = DATA / "india-state-tpd.csv"
    sha = digest(source.read_bytes())
    if sha != json.loads((DATA / "hashes.json").read_text(encoding="utf-8"))[source.name]:
        raise ValueError("Restore the frozen annexure extract before running.")
    policy, rates = india(w.load(source))
    totals, excluded = compare(rates)
    # Independent check on the untouched CSV. Only bare integer cells are eligible.
    with source.open(encoding="utf-8-sig", newline="") as stream:
        raw = list(csv.DictReader(stream))
    parsed = {
        key: {
            row["source_row"]: int(v) for row in raw if (v := row[key].replace(",", "")).isdigit()
        }
        for key in RATES
    }
    if sum(parsed[RATES[0]].values()) != PRINTED[RATES[0]]:
        raise AssertionError("Check the generation total against the original print.")
    for r in totals.itertuples():
        values = parsed[r.basis]
        pair = sum(parsed[RATES[0]][key] for key in values)
        if (len(values), sum(values.values()), pair) != (
            r.reporters,
            r.observed_tpd,
            r.paired_generation_tpd,
        ):
            raise AssertionError("Pipeline and source-level arithmetic disagree.")
    output.mkdir(parents=True, exist_ok=False)
    for name, frame in [("summary", totals), ("unresolved", excluded), ("rates", rates)]:
        frame.to_csv(
            output / (name + ".csv"), index=False, lineterminator="\n", float_format="%.8f"
        )
    info = {
        "source": SOURCE,
        "pages": [3, 4],
        "financial_year": "2021-22",
        "source_sha256": sha,
        "package": w.__version__,
        "policy": policy["config"],
        "printed_totals_tpd": PRINTED,
        "population": "A jurisdiction must supply a single numeric rate for both variables.",
        "missing": "No substitution. The mixed-population ratio is a diagnostic only.",
        "code_sha256": {
            p.name: digest(p.read_bytes())
            for p in [Path(__file__), Path(__file__).with_name("public_records.py")]
        },
    }
    (output / "protocol.json").write_text(
        json.dumps(info, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(totals.to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
