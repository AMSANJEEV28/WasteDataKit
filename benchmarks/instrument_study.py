"""Paired synthetic stress test of declared scale units. Run from a clean venv."""

import argparse
import json
import platform
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

import wastedatakit as wdk

if __package__:
    from . import short_history as b
else:
    import short_history as b
GENERATOR = "d788cc43a33ce8f04972fcc2cf32c92bf1b81a1760a2b9666456b6f552daf883"
REGISTRY = {"platform": ["kg"], "bench": ["g"]}
COLUMNS = ["record_id", "waste_quantity", "quantity_unit", "instrument", "collection_date"]


def assess(records, policy, registry):
    """Keep the ground truth and group labels out of the conversion step."""
    if policy == "both_units":
        return wdk.convert_units(records, allowed_source_units=["kg", "g"])
    if policy == "kg_only":
        return wdk.convert_units(records, allowed_source_units=["kg"])
    if policy != "by_scale":
        raise ValueError(policy)
    declarations = [
        {
            "instrument_id": key,
            "units": values,
            "source": "Simulated register",
            "valid_from": "2026-01-01",
            "valid_to": "2026-12-31",
        }
        for key, values in registry.items()
    ]
    return wdk.convert_units(
        records, instrument_register={"id_column": "instrument", "declarations": declarations}
    )


def make_cases(base):
    """Define mixed-unit controls before injecting labelling mistakes."""
    source = base.copy()
    source["collection_date"] = "2026-05-01"
    source["instrument"] = np.where(np.arange(len(base)) // 7 % 2 == 0, "platform", "bench")
    bench = source.instrument.eq("bench")
    source.loc[bench, "quantity_unit"] = "g"
    source.loc[bench, "waste_quantity"] *= 1000
    yield "clean", source, REGISTRY, np.zeros(len(base), dtype=bool)
    wrong = source.copy()
    changed = (source.index >= 7) & (source.index < 28)
    wrong.loc[changed, "quantity_unit"] = np.where(bench[changed], "kg", "g")
    yield "wrong_labels", wrong, REGISTRY, changed
    unknown = wrong.copy()
    unknown.loc[7:13, "instrument"] = "unlisted"
    yield "missing_registration", unknown, REGISTRY, changed
    yield "outdated_registration", wrong, {**REGISTRY, "bench": ["kg"]}, changed


def run(out: Path):
    """Apply three policies to identical records before scoring."""
    source = Path(b.__file__)
    if sha256(source.read_bytes()).hexdigest() != GENERATOR:
        raise RuntimeError("Restore the versioned generator before comparing results.")
    trials = []
    for seed in b.STRESS:
        base = b.seasonal(seed)[0][1]
        assert len(base) == 700 and base.record_id.is_unique
        for case, frame, registry, errors in make_cases(base):
            for policy in ("both_units", "kg_only", "by_scale"):
                output = assess(frame[COLUMNS].copy(), policy, registry)
                assert output.record_id.equals(base.record_id)
                flags = output.unit_status.eq("conflict")
                unknown = output.unit_status.eq("unassessed")
                measured = output.unit_status.eq("converted")
                assert (flags | unknown | measured).all()
                assert output.loc[flags | unknown, "quantity_kg"].isna().all()
                original = base.waste_quantity.to_numpy()
                derived = pd.to_numeric(output.quantity_kg, errors="coerce").to_numpy(dtype=float)
                incorrect = measured & ~np.isclose(derived, original, rtol=1e-10, atol=1e-12)
                if policy == "by_scale" and case != "outdated_registration":
                    assert flags.equals((~unknown) & errors) and not incorrect.any()
                trials.append(
                    {
                        "seed": seed,
                        "case": case,
                        "policy": policy,
                        "records": len(frame),
                        "wrong_labels": errors.sum(),
                        "true_flags": (flags & errors).sum(),
                        "false_flags": (flags & ~errors).sum(),
                        "unflagged_errors": (errors & ~flags).sum(),
                        "unassessed": unknown.sum(),
                        "incorrect_mass_outputs": incorrect.sum(),
                    }
                )
    records = pd.DataFrame(trials)
    total = records.drop(columns="seed").groupby(["case", "policy"], sort=False).sum()
    out.mkdir(parents=True, exist_ok=False)
    records.to_csv(out / "by_seed.csv", index=False, lineterminator="\n")
    total.to_csv(out / "summary.csv", lineterminator="\n")
    protocol = {
        "policy": "Dated declarations apply to the recorded unit on 2026-05-01.",
        "generator_sha256": GENERATOR,
        "pilot_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "seeds": b.STRESS,
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "numpy": np.__version__,
        "wastedatakit": wdk.__version__,
        "registry": REGISTRY,
        "injection": "Reverse g and kg labels on zero-based rows 7 through 27 in three entire groups.",
        "unknown": "Use an unlisted scale key on rows 7 through 13.",
        "stale": "Incorrectly register bench as kg instead of g.",
    }
    (out / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    print(total.to_string())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    options = cli.parse_args()
    run(options.output)
