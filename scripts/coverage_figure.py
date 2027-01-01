"""Draw the paper figure from computed values. Run from the repository root."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt


def draw(summary: Path, output: Path) -> None:
    """Use a common percentage scale and label both reporting populations directly."""
    with summary.open(encoding="utf-8", newline="") as handle:
        measures = list(csv.DictReader(handle))
    if [m["basis"] for m in measures] != ["collected_tpd", "processed_tpd"]:
        raise ValueError("Expected collection and processing in the frozen study order.")
    ink = "#17342F"
    muted = "#475962"
    teal = "#006750"
    amber = "#904606"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": ink})
    fig, ax = plt.subplots(figsize=(8, 3.35))
    fig.subplots_adjust(left=0.21, bottom=0.23, right=0.965, top=0.91)
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.5, 1.5)
    ax.set_xlabel("Reported rate as a share of generation (%)", labelpad=8, color=ink)
    ax.spines[:].set_visible(False)
    ax.set_xticks(range(0, 101, 20))
    ax.set_yticks([])
    ax.tick_params(axis="x", colors=muted, length=0, pad=4)
    ax.grid(axis="x", color="#D9E1DF", lw=0.7)
    for row, label, y in zip(measures, ["Collection", "Processing"], [1, 0]):
        a = float(row["mixed_population_pct"])
        b = float(row["paired_pct"])
        n = int(row["reporters"])
        ax.text(-25, y + 0.07, label, fontsize=12, weight="bold", clip_on=False)
        ax.text(-25, y - 0.17, f"{n} of 36 paired", fontsize=10, color=muted, clip_on=False)
        ax.plot([a, b], [y, y], color=muted, lw=2, zorder=3)
        ax.scatter([a], [y], marker="s", s=67, color=amber, zorder=5)
        ax.scatter([b], [y], marker="o", s=80, color=teal, zorder=5)
        ax.text(
            b, y + 0.14, f"Same {n} jurisdictions   {b:.2f}%", color=teal, weight="bold", ha="right"
        )
        ax.text(a, y - 0.27, f"All 36 in denominator   {a:.2f}%", color=amber, ha="right")
    fig.text(
        0.015,
        0.94,
        "Source   CPCB, India, 2021–22   /   State and union territory rates in tonnes per day",
        fontsize=10,
        color=muted,
    )
    output.parent.mkdir(exist_ok=True, parents=True)
    fig.savefig(output, dpi=230, metadata={"Software": "WasteDataKit"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--summary", type=Path, default=Path("benchmarks/results/reporting-coverage/summary.csv")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    draw(args.summary, args.output)
