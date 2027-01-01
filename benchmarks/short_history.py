"""Offline paired evaluation of sparse unit review with known perturbations."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import wastedatakit as w
from wastedatakit.benchmarks import metrics
from wastedatakit.utils import digest, dump, environment

BASE = Path(__file__).resolve().parents[1] / "datasets/public"
PANEL = BASE / "nyc-district-month.csv"
GROUP = ["village_name", "waste_category_standardized"]
INPUT = ["record_id", "village_name", "waste_category", "waste_quantity", "quantity_unit"]
POLICIES = {
    "rows_8": {"minimum_peers": 8},
    "rows_4": {"minimum_peers": 4},
    "events_4": {"minimum_peers": 4, "event_keys": ["record_id"]},
    "stable_4": {"minimum_peers": 8, "event_keys": ["record_id"], "sparse_minimum_peers": 4},
}
REPLAY = {
    n: list(range(start, start + 10)) for n, start in [(500, 2101), (1000, 2201), (5000, 2301)]
}
STRESS = list(range(3101, 3111))
PROFILE_SEED = 4101
ALERT = ["review high", "review low"]


def profiles():
    """Return dimensionless monthly patterns from the existing frozen DSNY extract."""
    hashes = json.loads((BASE / "hashes.json").read_text(encoding="utf-8"))
    if digest(PANEL.read_bytes()) != hashes[PANEL.name]:
        raise ValueError("Restore the exact frozen input listed in datasets/public/hashes.json.")
    df = pd.read_csv(PANEL, dtype=str)
    months = pd.to_datetime(df.month, format="%Y / %m")
    pivot = df.assign(period=months, amount=pd.to_numeric(df.refusetonscollected)).pivot(
        index=["borough_id", "communitydistrict"], columns="period", values="amount"
    )
    complete = pivot.dropna(axis=1)
    if complete.shape != (59, 16) or not complete.columns.equals(
        pd.date_range("2025-08-01", periods=16, freq="MS")
    ):
        raise ValueError("This study requires 16 contiguous complete months in 59 districts.")
    blocks = complete.to_numpy(dtype=float).reshape(-1, 8)
    if not np.isfinite(blocks).all() or (blocks <= 0).any():
        raise ValueError("Profiles need finite positive observations.")
    return blocks / blocks[:, :1]


def register(masses):
    """Construct fictional events in independent groups. All masses are simulated kg."""
    n, m = masses.shape
    return pd.DataFrame(
        {
            "record_id": [f"E{i:05d}" for i in range(n * m)],
            "village_name": np.repeat([f"Group {i:03d}" for i in range(n)], m),
            "waste_category": "Plastic",
            "waste_quantity": masses.ravel(),
            "quantity_unit": "kg",
        }
    )


def flip(table, positions):
    """Assign a false gram label to a known set without altering numerical amounts."""
    corrupted = table.copy()
    corrupted.loc[positions, "quantity_unit"] = "g"
    return corrupted, set(positions)


def seasonal(seed):
    """Deliberate stress cases. These rates have no empirical prevalence interpretation."""
    rng = np.random.default_rng(seed)
    phase = rng.uniform(0, 2 * np.pi, (100, 1))
    cycle = 1 + 0.45 * np.sin(phase + np.arange(7) * (2 * np.pi / 7))
    masses = 12 * cycle * rng.lognormal(0, 0.22, (100, 7))
    # A legitimate small load near the review boundary in every tenth group.
    masses[::10, 0] = 12 / 500
    base = register(masses)
    positions = rng.choice(np.flatnonzero(np.arange(len(base)) % 7 != 0), size=21, replace=False)
    dirty, truth = flip(base, positions)
    copies = pd.concat([dirty] + [dirty.iloc[::7]] * 3, ignore_index=True)
    uniform, group_truth = flip(base, np.arange(7, 28))
    return [
        ("seasonal_control", base, set(), len(base)),
        ("seasonal_errors", dirty, truth, len(base)),
        ("seasonal_copies", copies, truth, len(base)),
        ("whole_groups", uniform, group_truth, len(base)),
    ]


def detect(records):
    """Apply fixed policies before scoring. Only five columns cross this boundary."""
    source = records[INPUT].copy()
    source["village_name"] = source.village_name.str.strip()
    mass = w.convert_units(w.standardize_categories(source))
    return {
        label: w.review_unit_scale(mass, GROUP, factor=1000, tolerance=2, **kwargs).scale_status
        for label, kwargs in POLICIES.items()
    }


def evaluate(case, seed, table, truth, n):
    outcomes = detect(table)
    if not table.iloc[:n].record_id.is_unique:
        raise ValueError("Count one trial per original event.")
    for policy, status in outcomes.items():
        original = status.iloc[:n]
        alerts = original.isin(ALERT)
        assessed = alerts | original.eq("checked")
        yield dict(
            case=case,
            seed=seed,
            policy=policy,
            input_rows=len(table),
            events=n,
            injected=len(truth),
            assessed=int(assessed.sum()),
            unstable=int(original.eq("unstable reference").sum()),
            insufficient=int(original.eq("insufficient peers").sum()),
            unassessed_errors=int((~assessed & original.index.isin(truth)).sum()),
            flagged_rows=int(status.isin(ALERT).sum()),
            **metrics(truth, set(original.index[alerts]), range(n)),
        )


def experiments():
    for n, seeds in REPLAY.items():
        for seed in seeds:
            sample = w.generate_synthetic(n, seed=seed)
            ledger = sample.ground_truth
            truth = set(ledger.loc[ledger.error_type.eq("wrong_unit"), "corrupted_row_id"])
            yield from evaluate(f"generator_{n}", seed, sample.corrupted.iloc[:n], truth, n)
    for seed in STRESS:
        for name, table, truth, n in seasonal(seed):
            yield from evaluate(name, seed, table, truth, n)
    # These 12 kg starting values are arbitrary. There is no conversion of source tons.
    control = register(12 * profiles())
    yield from evaluate("profile_control", PROFILE_SEED, control, set(), len(control))
    rng = np.random.default_rng(PROFILE_SEED)
    dirty, truth = flip(control, rng.choice(len(control), 28, replace=False))
    yield from evaluate("profile_errors", PROFILE_SEED, dirty, truth, len(control))


def run(output):
    if output.exists():
        raise FileExistsError("Choose a fresh output directory.")
    raw = pd.DataFrame(experiments())
    counts = [
        "input_rows",
        "events",
        "injected",
        "assessed",
        "unstable",
        "insufficient",
        "unassessed_errors",
        "flagged_rows",
        "tp",
        "fp",
        "fn",
        "tn",
    ]
    total = raw.groupby(["case", "policy"], as_index=False, sort=False)[counts].sum()
    total["recall"] = total.tp / total.injected.replace(0, np.nan)
    total["precision"] = total.tp / (total.tp + total.fp).replace(0, np.nan)
    total["coverage"] = total.assessed / total.events
    total["false_positive_rate"] = total.fp / (total.tn + total.fp)
    assert (total.tp + total.fn == total.injected).all()
    assert (total.tp + total.fp + total.fn + total.tn == total.events).all()
    assert not raw.duplicated(["case", "seed", "policy"]).any()
    protocol = dict(
        version=w.__version__,
        environment=environment(),
        generator_seeds=REPLAY,
        stress_seeds=STRESS,
        profile_seed=PROFILE_SEED,
        profile_sha256=digest(PANEL.read_bytes()),
        policies=POLICIES,
        inputs=INPUT,
        group_by=GROUP,
        factor=1000,
        tolerance=2,
        source_script=digest(Path(__file__).read_text(encoding="utf8").encode("utf8")),
        trial="One original event. Appended copies enter the detector only.",
        scope="All labels are simulated. Profile ratios use 118 blocks of 8 complete months.",
    )
    output.mkdir(parents=True)
    raw.to_csv(output / "by_seed.csv", index=False, lineterminator="\n")
    total.to_csv(output / "summary.csv", index=False, lineterminator="\n")
    (output / "protocol.json").write_text(dump(protocol) + "\n", encoding="utf8")
    print(
        total[
            ["case", "policy", "events", "injected", "tp", "fp", "fn", "assessed", "unstable"]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
