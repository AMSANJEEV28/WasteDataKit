"""Post hoc diagnostic of a known synthetic failure, with separate new seeds."""

import argparse
import json
from pathlib import Path

import pandas as pd

import wastedatakit as w
from wastedatakit.benchmarks import metrics
from wastedatakit.utils import environment


def run(output: Path) -> pd.DataFrame:
    """Use only the measurement pair and two group fields for detection."""
    if output.exists() and any(output.iterdir()):
        raise FileExistsError("Use a new directory.")
    settings = dict(
        sizes=[500, 1000, 5000],
        development_seeds=[7, 42, 101],
        additional_seeds=[733, 1409],
        group_by=["village_name", "waste_category_standardized"],
        minimum_peers=8,
        factor=1000.0,
        tolerance=2.0,
    )
    rows = []
    for size in settings["sizes"]:
        for seed in settings["development_seeds"] + settings["additional_seeds"]:
            sample = w.generate_synthetic(size, seed=seed)
            # Keep only original positions. Appended duplicates would contaminate peer support.
            records = sample.corrupted.iloc[:size][
                ["village_name", "waste_category", "waste_quantity", "quantity_unit"]
            ].copy()
            records["village_name"] = records.village_name.str.strip()
            d = w.standardize_categories(records)
            mass = w.convert_units(d)
            limited = w.convert_units(d, allowed_source_units=["kg"])
            screened = w.review_unit_scale(
                mass,
                settings["group_by"],
                settings["minimum_peers"],
                settings["factor"],
                settings["tolerance"],
            )
            methods = {
                "standard": (
                    mass.unit_status.isin(["unsupported", "conflict"]),
                    mass.waste_quantity.notna(),
                ),
                "kg_only": (
                    limited.unit_status.isin(["unsupported", "conflict"]),
                    limited.waste_quantity.notna(),
                ),
                "peers": (
                    screened.scale_status.isin(["review high", "review low"]),
                    screened.scale_status.isin(["checked", "review high", "review low"]),
                ),
            }
            ledger = sample.ground_truth
            truth = set(ledger.loc[ledger.error_type == "wrong_unit", "corrupted_row_id"])
            legitimate = (
                set(ledger.loc[ledger.error_type == "representation", "corrupted_row_id"]) - truth
            )
            for method, (detected, eligible) in methods.items():
                found = set(detected.index[detected])
                rows.append(
                    dict(
                        size=size,
                        seed=seed,
                        experiment="development"
                        if seed in settings["development_seeds"]
                        else "additional",
                        method=method,
                        assessed=int(eligible.sum()),
                        legitimate_grams_flagged=len(legitimate & found),
                        **metrics(truth, found, range(size)),
                    )
                )
    results = pd.DataFrame(rows)
    output.mkdir(exist_ok=True, parents=True)
    results.to_csv(output / "raw.csv", index=False)
    merged = (
        results.groupby(["experiment", "method"])[
            ["size", "tp", "fp", "fn", "tn", "assessed", "legitimate_grams_flagged"]
        ]
        .sum()
        .reset_index()
    )
    merged["recall"] = merged.tp / (merged.tp + merged.fn)
    merged["precision"] = merged.tp / (merged.tp + merged.fp)
    merged["assessed_fraction"] = merged.assessed / merged["size"]
    merged.to_csv(output / "totals.csv", index=False)
    (output / "protocol.json").write_text(
        json.dumps(dict(**settings, version=w.__version__, environment=environment()), indent=2)
        + "\n",
        encoding="utf8",
    )
    return merged


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(run(parser.parse_args().output).to_string(index=False))
