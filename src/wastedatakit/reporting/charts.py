"""Bounded embedded charts. Source values never leave the local process."""

import base64
import io

import pandas as pd

from ..preprocessing.text import statuses
from ..quality import sensitivity
from ..utils import numbers, require


def charts(r):
    require("matplotlib", "report")
    from matplotlib.colors import ListedColormap
    from matplotlib.figure import Figure

    out = []

    def chart(title, x, y, plot, n, source="Processed records"):
        fig = Figure(figsize=(6.25, 2.45), layout="constrained", facecolor="#ffffff")
        ax = fig.subplots()
        ax.grid(axis="y", color="#E1EBE6", linewidth=0.65)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#AAC2B8")
        ax.tick_params(labelsize=8, color="#B1C7BC")
        plot(ax)
        if x in ("Cells", "Records"):
            ax.xaxis.set_major_locator(
                __import__("matplotlib.ticker", fromlist=["MaxNLocator"]).MaxNLocator(integer=True)
            )
        ax.set_xlabel(x, fontsize=9)
        ax.set_ylabel(y, fontsize=9)
        stream = io.BytesIO()
        fig.savefig(stream, dpi=130, format="png")
        out.append(
            (
                title,
                source + " · n = " + str(n),
                base64.b64encode(stream.getvalue()).decode("ascii"),
            )
        )

    d = r.cleaned_data
    raw = r.original_data
    if raw.empty:
        return out
    mask = pd.DataFrame(
        {
            k: statuses(raw[k], r.config.general.markers).isin(
                ["missing", "unknown", "below_limit", "not_collected"]
            )
            for k in raw
        }
    )
    miss = mask.sum().sort_values(ascending=False)
    miss = miss[miss > 0].head(8)
    if len(miss):
        chart(
            "Missing values by field",
            "Cells",
            "Source field",
            lambda a: a.barh([str(k)[:25] for k in miss.index], miss, color="#087F8C"),
            len(raw),
            "Source records",
        )
        segment = mask[miss.index].iloc[:200]

        def heat(ax):
            ax.imshow(
                segment.T.astype(int),
                aspect="auto",
                interpolation="nearest",
                cmap=ListedColormap(["#e4eee9", "#A86406"]),
                vmin=0,
                vmax=1,
            )
            ax.set_yticks(range(len(miss)), [str(k)[:25] for k in miss.index])

        chart(
            "Missingness · amber indicates unobserved",
            "Row position from zero",
            "Source field",
            heat,
            len(segment),
            "First source rows",
        )
    for k, title in [
        ("waste_category_standardized", "Material assignments"),
        ("unit_status", "Measurement decisions"),
    ]:
        if k in d:
            freq = d[k].fillna("Unresolved").value_counts().head(10)
            chart(
                title,
                "Records",
                "Class",
                lambda ax: ax.barh([str(x)[:24] for x in freq.index], freq, color="#145A45"),
                len(d),
            )
    if r.quality_after.get("score") is not None:
        scores = sensitivity(r.quality_after, seed=r.config.general.random_seed)["samples"]
        chart(
            "Sensitivity to dimension weights",
            "WDQS / 100",
            "Draws",
            lambda a: a.hist(
                scores,
                bins=20,
                range=(0, 100) if max(scores) - min(scores) < 1e-8 else None,
                color="#087F8C",
            ),
            len(scores),
            "Dirichlet draws",
        )
    mass = next((k for k in ["quantity_kg", "waste_collected_kg"] if k in d), None)
    if mass:
        q = numbers(d[mass]).dropna()
        if len(q):
            chart(
                "Mass distribution",
                mass + " (kg)",
                "Records",
                lambda ax: ax.hist(q, bins=min(25, len(q)), color="#087F8C"),
                len(q),
            )
            chart(
                "Mass spread",
                "Mass (kg)",
                "",
                lambda ax: ax.boxplot(q, orientation="horizontal", tick_labels=["kg"]),
                len(q),
            )
            if len(r.anomalies):
                flags = r.anomalies.flagged.reindex(q.index).fillna(False)
                chart(
                    "Anomaly screening · amber indicates review",
                    "Row position from zero",
                    "Mass (kg)",
                    lambda ax: ax.scatter(
                        q.index, q, s=12, c=flags.map({True: "#A86406", False: "#087F8C"})
                    ),
                    len(q),
                )
            if "collection_date" in d:
                time = pd.to_datetime(
                    d.collection_date, format="ISO8601", errors="coerce", utc=True
                )
                seq = q.groupby(time).median()
                if len(seq) > 1:

                    def trend(ax):
                        ax.plot(seq.index, seq, color="#145A45", marker=".", ms=3)
                        ax.tick_params(axis="x", labelrotation=20)

                    chart(
                        "Median observed mass by date",
                        "Observation date (UTC)",
                        "Median (kg)",
                        trend,
                        len(seq),
                        "Dated periods",
                    )
    if r.config.report.include_sensitive_values and {"latitude", "longitude"} <= set(d):
        valid = d[["longitude", "latitude"]].apply(numbers).dropna()
        if len(valid):
            chart(
                "Location review · amber indicates flagged rows",
                "Longitude / X",
                "Latitude / Y",
                lambda ax: ax.scatter(
                    valid.longitude,
                    valid.latitude,
                    c=[
                        "#A86406" if i in r.flagged_records.index else "#087F8C"
                        for i in valid.index
                    ],
                ),
                len(valid),
            )
    return out
