"""Render the two-page development evidence note from checked runs.

This auxiliary script needs ReportLab 4. It does not change package dependencies.
Run from the repository root after reviewing the underlying result tables.
"""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

OUT = Path("benchmarks/results")
W, H = A4
INK = "#142F28"
FOREST = "#145A45"
TEAL = "#087F8C"
MUTED = "#506960"
ORANGE = "#975400"
PALE = "#E9F4ED"
LINE = "#DAE5DF"
WIDTH = W - 88


def read_csv(name):
    with (OUT / name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def make_report(path):
    if path.exists():
        raise FileExistsError("Supply a new PDF path.")
    path.parent.mkdir(exist_ok=True, parents=True)
    c = Canvas(str(path), pagesize=A4)
    c.setTitle("WasteDataKit 0.1.1rc1 | Evaluation evidence")
    c.setSubject("Local software evaluation and simulation")
    c.setAuthor("WasteDataKit")

    def box(x, y, w, h, fill):
        c.setFillColor(HexColor(fill))
        c.rect(x, H - y - h, w, h, stroke=0, fill=1)

    def label(x, y, value, size=10, colour=INK, bold=False, right=False):
        c.setFillColor(HexColor(colour))
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        text = str(value)
        (c.drawRightString if right else c.drawString)(x, H - y, text)

    def para(y, text, size=11, width=WIDTH, colour=INK, x=44):
        lines = simpleSplit(text, "Helvetica", size, width)
        for line in lines:
            label(x, y, line, size, colour)
            y += size * 1.39
        return y

    def bar(y, w=WIDTH, x=44):
        box(x, y, w, 0.8, LINE)

    def start(number, title, subtitle):
        box(0, 0, W, H, "#FFFFFF")
        box(0, 0, W, 5, FOREST)
        for x, y in [(0, 0), (0, 8), (8, 8)]:
            box(44 + x, 32 + y, 6.5, 6.5, FOREST)
        c.setStrokeColor(HexColor(TEAL))
        c.setLineWidth(1.7)
        c.line(52, H - 34, 55, H - 37)
        c.line(55, H - 37, 61, H - 30)
        label(68, 44, "WasteDataKit", 14, FOREST, True)
        label(W - 44, 43, "PRIVATE EVALUATION     /     0.1.1rc1", 8.5, MUTED, True, True)
        bar(61)
        label(44, 90, number, 9.5, TEAL, True)
        label(44, 123, title, 25, INK, True)
        para(147, subtitle, 11.5, colour=MUTED)

    def end(i):
        bar(791)
        label(44, 811, "WasteDataKit    /    29 December 2026", 9, MUTED)
        label(W - 44, 811, f"{i}   /   2", 9, FOREST, True, True)
        c.showPage()

    def source(x, y, txt, href):
        label(x, y, txt, 9, FOREST, True)
        c.linkURL(
            href,
            (x, H - y - 2, x + c.stringWidth(txt, "Helvetica-Bold", 9), H - y + 10),
            relative=0,
        )

    def block(y, heading, txt):
        box(44, y, WIDTH, 81, PALE)
        box(44, y, 3, 81, FOREST)
        label(59, y + 19, heading, 11, FOREST, True)
        assert para(y + 38, txt, 10, WIDTH - 31, x=59) <= y + 83

    def table(y, headers, items, xs):
        box(44, y, WIDTH, 26, FOREST)
        for j, txt in enumerate(headers):
            label(xs[j], y + 17, txt, 9, "#FFFFFF", True, j > 0)
        for i, row in enumerate(items):
            top = y + 26 + 26 * i
            if i % 2 == 0:
                box(44, top, WIDTH, 26, "#F3F7F5")
            for j, col in enumerate(row):
                label(xs[j], top + 17, col, 10, INK, j == 0, j > 0)
            bar(top + 26)

    pub = json.loads((OUT / "public/protocol.json").read_text(encoding="utf8"))
    state = pub["india"]
    city = pub["nyc"]
    g = read_csv("public/forecast.csv")
    assert {row["n"] for row in g} == {"177"}
    rows = read_csv("public/held-out.csv")
    folds = {}
    for row in rows:
        assert row["last_training_target"] < row["origin"] < row["target_month"]
        folds.setdefault((row["origin"], row["borough_id"], row["method"]), []).append(
            abs(float(row["error"]))
        )
    wins = sum(
        mean(v) < mean(folds[(date, borough, "persistence")])
        for (date, borough, algo), v in folds.items()
        if algo == "ridge_history"
    )
    start(
        "01     /     PUBLIC RECORDS",
        "What the registers could support",
        "The two sources answer different questions. Indian rates test measurement handling. New York district records test calendar alignment and forecasting.",
    )
    label(44, 204, "India   /   2021–22 waste rates", 15, INK, True)
    for i, (value, name) in enumerate(
        [
            (state["source_rows"], "States and union territories"),
            (state["observed_numeric"], "Numeric rates matched"),
            (state["unresolved"], "Readings left open"),
        ]
    ):
        x = 44 + i * 174
        label(x, 242, str(value), 24, FOREST if i != 2 else ORANGE, True)
        label(x, 260, name, 9, MUTED)
    para(
        286,
        "All numeric rates matched a separate conversion from tonnes per day to kilograms per day. Two Bihar entries were unreported. One Kerala cell combined quantities with a processing note. The toolkit kept these three entries unresolved and retained the source text.",
        10.7,
    )
    bar(334)
    label(44, 362, "New York City   /   next-month refuse", 15, INK, True)
    para(
        385,
        f"All {city['source_rows']:,} source rows were retained. For forecasting, we used {city['complete_months']} full months across {city['districts']} districts. July 2025 had only 56 districts in the download and was excluded from the forecast panel. Each of 15 splits held out one borough and used earlier training targets.",
        10.7,
    )
    label(44, 451, "Mean absolute error in reported tons per district-month", 10.5, INK, True)
    label(W - 44, 451, "177 matched predictions", 9, MUTED, False, True)
    names = {
        "ridge_history": "Ridge with history",
        "ridge_current": "Ridge with current value",
        "persistence": "Repeat current value",
        "forest_history": "Forest with history",
    }
    for i, row in enumerate(sorted(g, key=lambda r: float(r["mae"]))):
        y = 468 + i * 30
        value = float(row["mae"])
        label(44, y + 11, names[row["method"]], 10)
        box(198, y, 291, 13, "#EEF3F0")
        box(198, y, 291 * value / 270, 13, FOREST if i == 0 else TEAL)
        label(W - 44, y + 11, f"{value:.2f}", 10, INK, True, True)
    block(
        604,
        "The pooled error hides changes across locations",
        f"Ridge with history beat repeating the current measurement in only {wins} of 15 borough and date comparisons. Different models and inputs were evaluated. The experiment cannot isolate the effect of preprocessing.",
    )
    label(44, 718, "Sources and scope", 10, INK, True)
    source(
        44,
        737,
        "Rajya Sabha question 358, annexure",
        "https://sansad.in/getFile/annex/267/AU358_HZOAc7.pdf?source=pqars",
    )
    source(
        236, 737, "NYC Open Data, DSNY monthly tonnage", "https://data.cityofnewyork.us/d/ebb7-mvp5"
    )
    para(
        756,
        "Both sources are aggregate public records. Neither provides independently verified error labels.",
        9.6,
        colour=MUTED,
    )
    end(1)
    start(
        "02     /     CONTROLLED SIMULATION",
        "When the unit label looks valid",
        "A recorded gram and a recorded kilogram can both be valid labels. An incorrect label can change the implied mass by a factor of 1,000 without triggering a unit error.",
    )
    totals = read_csv("unit-review/totals.csv")
    more = {r["method"]: r for r in totals if r["experiment"] == "additional"}
    label(44, 205, "Separate test on two additional simulator seeds", 15, INK, True)
    para(
        229,
        "The baseline missed all 585 label changes in the development runs. We then compared three policies on 13,000 source observations with 390 injected unit errors. Each detector saw the same records. The error ledger was reserved for scoring.",
        10.7,
    )
    rows = []
    for key, name in [
        ("standard", "Accepted unit names"),
        ("kg_only", "Require kilograms"),
        ("peers", "Compare with peers"),
    ]:
        v = more[key]
        rows.append([name, *[f"{int(v[x]):,}" for x in ("tp", "fp", "fn", "assessed")]])
    table(
        283,
        ["Review policy", "Caught", "False flags", "Missed", "Assessed"],
        rows,
        [54, 294, 381, 450, W - 54],
    )
    para(
        409,
        "Counts include missed errors on rows that could not be assessed. Requiring kilograms flagged valid gram records. The peer check abstained on sparse groups and unresolved measurements.",
        10.5,
        colour=MUTED,
    )
    label(44, 463, "How the optional check works", 15, INK, True)
    para(
        487,
        "Within a village and standardised material, compare a positive reading with the median of the other readings. Require at least eight peers. Flag ratios from 500 to 2,000, or their reciprocals. The check never replaces a mass or adds points to the quality score.",
        10.7,
    )
    block(
        548,
        "What an analyst should verify",
        "Check the original register, measurement scale and event context. A genuinely exceptional load can resemble a unit mistake. A whole group entered in the wrong unit can go unnoticed. Use this check for retrospective review only.",
    )
    label(44, 663, "Reproduce the comparison", 11, INK, True)
    para(
        684,
        "Run benchmarks/unit_review.py with a new output directory. The original three seeds informed the design. Additional seeds 733 and 1409 use the same simulator and cannot establish performance on real reporting mistakes.",
        10.5,
    )
    para(
        749,
        "The repository contains the input hashes, numerical comparisons, individual forecast errors, simulation settings and verification record.",
        9.8,
        colour=MUTED,
    )
    end(2)
    c.save()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf", type=Path)
    make_report(p.parse_args().pdf)
