"""Small session and rendering helpers. No uploaded data is cached globally."""

import io
import tempfile
import zipfile
from hashlib import sha256
from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import wastedatakit as w
from wastedatakit.exceptions import ConfigurationError
from wastedatakit.io import spreadsheet
from wastedatakit.utils import ID, merge, parse_yaml

S = st.session_state
HERE = Path(__file__).parent
COLORS = ["#145A45", "#087F8C", "#A86406", "#2865B5", "#C43D3D", "#586A64"]
GROUPS = {
    "Workspace": ["Overview", "Import Data", "Dataset Explorer", "Column Mapping"],
    "Processing": [
        "Data Health",
        "Cleaning Studio",
        "Waste Categories",
        "Validation Rules",
        "Missing Data",
        "Duplicates",
        "Anomaly Detection",
        "Spatial Validation",
        "Feature Engineering",
    ],
    "Results": [
        "Quality Analysis",
        "Review Centre",
        "Transformation History",
        "Reports and Export",
    ],
    "Tools": [
        "Synthetic Data Generator",
        "Benchmarking",
        "Configuration",
        "Documentation",
        "About",
    ],
}
ICONS = [
    "home",
    "upload_file",
    "table_chart",
    "view_column",
    "monitor_heart",
    "tune",
    "category",
    "rule",
    "grid_off",
    "content_copy",
    "scatter_plot",
    "map",
    "functions",
    "leaderboard",
    "fact_check",
    "history",
    "download",
    "science",
    "speed",
    "settings",
    "menu_book",
    "info",
]
PAGES = sum(GROUPS.values(), [])


def init():
    if "cfg" not in S:
        S.cfg = w.Config()
    if "page" not in S:
        S.page = PAGES[0]
    if "root" not in S:
        S.root = tempfile.TemporaryDirectory(prefix="wdk-")
    if "history" not in S:
        S.history = []
    if "layers" not in S:
        S.layers = {}
    if "generation" not in S:
        S.generation = 0


def goto(page):
    S.page = page
    S.pop("preview", None)


def reset():
    S.root.cleanup()
    S.clear()


def file(upload, stem="source"):
    suffix = Path(upload.name).suffix.lower()
    if suffix not in {
        ".csv",
        ".tsv",
        ".txt",
        ".xlsx",
        ".json",
        ".jsonl",
        ".ndjson",
        ".parquet",
        ".geojson",
        ".gpkg",
        ".zip",
    }:
        raise ConfigurationError("Unsupported file extension.")
    if upload.size > 100 * 1024**2:
        raise ConfigurationError("Upload is larger than 100 MB.")
    body = upload.getvalue()
    path = Path(S.root.name) / (stem + sha256(body).hexdigest() + suffix)
    if not path.exists():
        path.write_bytes(body)
    return path


def web_config(text):
    values = parse_yaml(text)
    if (
        not isinstance(values.get("geo", {}), dict)
        or any(values.get("geo", {}).get(k) for k in ["boundary", "zones"])
        or values.get("categories", {}).get("taxonomy", "default") != "default"
    ):
        raise ConfigurationError(
            "Use uploaded geometry and inline custom taxonomies. Remove local file paths."
        )
    return w.Config.resolve(values)


def yaml_config():
    return w.Config.resolve(S.cfg, geo={"boundary": None, "zones": None}).yaml()


def strip(items):
    parts = "".join(
        f"<div><span>{escape(str(k))}</span><strong>{escape(str(v))}</strong></div>"
        for k, v in items
    )
    st.html('<div class="wdk-strip">' + parts + "</div>")


def fmt(v):
    return "—" if v is None or pd.isna(v) else f"{v:,.2f}"


def display(df, limit=500):
    if df is None or df.empty:
        st.caption("No applicable records in this view.")
        return
    if len(df) > limit:
        st.caption(f"Showing the first {limit:,} of {len(df):,} rows. Exports use all rows.")
    a = pd.DataFrame(df.head(limit)).copy()
    a.columns = a.columns.map(str)
    for k in a:
        if str(a[k].dtype) in ("object", "geometry"):
            a[k] = a[k].astype("string")
    st.dataframe(a, hide_index=True, width="stretch", height=min(len(a) * 36 + 42, 460))


def plot(fig, key=None, select=False):
    fig.update_layout(
        margin=dict(t=35, r=20, b=20, l=10),
        height=315,
        paper_bgcolor="white",
        plot_bgcolor="white",
        font_color="#162B25",
        legend=dict(orientation="h", y=-0.25),
        colorway=COLORS,
    )
    fig.update_yaxes(gridcolor="#edf2ef")
    return st.plotly_chart(
        fig,
        width="stretch",
        key=key,
        on_select="rerun" if select else "ignore",
        config={"displaylogo": False, "scrollZoom": select},
    )


def bar(series, title, unit="Records"):
    if not len(series):
        return
    values = series.rename_axis("field").reset_index(name=unit)
    plot(
        px.bar(
            values,
            x=unit,
            y="field",
            orientation="h",
            title=title,
            color_discrete_sequence=COLORS,
            labels={"field": ""},
        )
    )


def csv_download(df, name, label=None, key=None):
    if len(df):
        st.download_button(
            label or "Download " + name,
            spreadsheet(df).to_csv(index=False).encode("utf-8-sig"),
            name,
            "text/csv",
            key=key,
        )


def archive(directory):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as z:
        for f in Path(directory).rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(directory))
    return stream.getvalue()


def commit(r):
    S.r = r
    S.cfg = r.config
    S.history.append(
        dict(run=r.run_metadata["run_id"], started=r.run_metadata["started"], **r.summary())
    )
    S.pop("preview", None)
    S.pop("bundle", None)
    S.pop("georesult", None)
    S.pop("group_quality", None)
    S.generation += 1


def process(cfg, preview=False):
    with st.spinner("Evaluating from the preserved source…"):
        r = w.clean(S.raw, cfg)
    if preview:
        S.preview = r
    else:
        commit(r)


def install(raw, name, cfg, layers=None):
    raw.attrs["wdk"] = {**raw.attrs.get("wdk", {}), "name": name}
    with st.spinner("Profiling and checking the dataset…"):
        r = w.clean(raw, cfg)
    S.raw = raw
    S.name = name
    S.layers = layers or {}
    S.history = []
    S.pop("bench", None)
    commit(r)
    goto("Overview")
    st.rerun()


def propose(changes, **kwargs):
    cfg = w.Config.resolve(S.cfg, **merge(changes, kwargs))
    process(cfg, True)


def preview_panel():
    if "preview" not in S:
        return
    r = S.preview
    with st.container(border=True):
        st.subheader("Proposed run")
        strip(
            [
                ("Rows", len(r.cleaned_data)),
                ("Review", len(r.flagged_records)),
                ("WDQS", fmt(r.quality_score)),
                ("Excluded", len(r.excluded_records)),
            ]
        )
        if "unit_scale_status" in r.run_metadata:
            counts = r.run_metadata["unit_scale_status"]
            review = r.run_metadata["unit_scale_review"]
            alerts = review["flagged_rows"]
            unknown = review["unassessed_rows"]
            st.write(f"**Unit review** · {alerts} flagged rows · {unknown} unassessed rows")
            with st.expander("Why could some readings be unassessed?"):
                st.caption(
                    "Unstable references cross a review limit when the reference changes. "
                    "Missing keys, conflicting event masses and too few other events also prevent comparison."
                )
                display(pd.DataFrame(counts.items(), columns=["Comparison status", "Rows"]))
                columns = [ID, "quantity_kg", "scale_reference_n", "scale_status"]
                if r.config.units.scale_sparse_minimum_peers is not None:
                    columns += ["scale_median_low_kg", "scale_median_high_kg"]
                display(r.cleaned_data.loc[r.cleaned_data.scale_status != "checked", columns], 60)
        display(
            r.audit_log[r.audit_log.source_row_id.notna()][
                [
                    "source_row_id",
                    "operation",
                    "source_column",
                    "original_value",
                    "transformed_value",
                    "reason",
                ]
            ],
            60,
        )
        if len(r.imputed_values):
            display(r.imputed_values, 80)
        if len(r.excluded_records):
            display(r.excluded_records, 40)
        if len(r.feature_metadata):
            display(r.feature_metadata)
        if st.button("Confirm this preview", type="primary"):
            commit(r)
            st.rerun()
        if st.button("Discard preview"):
            S.pop("preview")
            st.rerun()


def buttons(labels):
    for i, (col, (label, page)) in enumerate(zip(st.columns(len(labels)), labels)):
        col.button(
            label,
            on_click=goto,
            args=(page,),
            width="stretch",
            key="goto" + label,
            type="primary" if i == 0 else "secondary",
        )


def issue_note(r):
    n = len(r.unresolved_issues)
    critical = r.unresolved_issues.severity.eq("critical").sum()
    st.html(
        f'<div class="wdk-note">{critical} critical · {n} open findings across {len(r.flagged_records):,} rows. WDQS covers measured checks only.</div>'
    )
    if r.validation_results.rules.status.eq("evaluation error").any():
        st.error("A rule could not be evaluated. Inspect Validation Rules.")


def dimensions(r):
    from wastedatakit.reporting import tables

    frame = tables(r)["quality_dimensions"]
    if frame.empty:
        st.info("No available dimensions. Check quality settings and input fields.")
        return
    long = frame.melt(
        id_vars=["dimension"],
        value_vars=["source", "processed"],
        var_name="Stage",
        value_name="Score",
    )
    long["dimension"] = long.dimension.str.replace("_", " ").str.capitalize()
    plot(
        px.bar(
            long,
            x="Score",
            y="dimension",
            color="Stage",
            orientation="h",
            barmode="group",
            range_x=[0, 100],
            color_discrete_sequence=["#a6bdb4", "#145a45"],
            labels={"dimension": "", "Score": "Dimension score / 100"},
        )
    )


def choose_row(df, label="Inspect row"):
    if len(df):
        rid = st.selectbox(label, list(df[ID].unique())[:500])
        display(df[df[ID] == rid].T.reset_index().rename(columns={"index": "field"}))
        return rid
    return None
