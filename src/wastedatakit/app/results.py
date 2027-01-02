"""Quality comparison, human review and explicit downloads."""

import io
import tempfile
import zipfile
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import wastedatakit as w
from wastedatakit.app.common import (
    S,
    bar,
    csv_download,
    dimensions,
    display,
    fmt,
    issue_note,
    plot,
    process,
    propose,
    strip,
    yaml_config,
)
from wastedatakit.exceptions import WasteDataKitError
from wastedatakit.populations import BASIS
from wastedatakit.privacy import privatize
from wastedatakit.reporting import tables
from wastedatakit.utils import ID, dump


def reporting_populations():
    """Use the original uploaded table. Recompute whenever a selection changes."""
    with st.expander("Compare reporting populations"):
        st.write(
            "Choose an original table with one row per area and period. Exclude totals and use the same unit for both measures. This comparison uses source values before cleaning."
        )
        fields = list(S.raw.columns)
        if len(fields) < 4:
            st.info("Supply an area, a period, generation and an outcome in separate columns.")
            return
        form_id = "pop_" + S.r.run_metadata["run_id"]
        params: dict[str, str] = {}
        left, right = st.columns(2)
        for place, field, label in [
            (left, "entity", "Reporting area"),
            (right, "period", "Reporting period"),
            (left, "generated", "Generation field"),
            (right, "outcome", "Outcome field"),
        ]:
            selected = place.selectbox(label, fields, index=None, key=form_id + field)
            if selected is not None:
                params[field] = selected
        unit = st.selectbox("Shared unit", BASIS, index=None, key=form_id + "unit")
        if unit is None or len(params) != 4:
            return
        if not st.checkbox("Compare the selected source fields", key=form_id + "compare"):
            return
        try:
            totals, rows = w.reporting_coverage(S.raw, **params, unit=unit, general=S.cfg.general)
        except (WasteDataKitError, ValueError) as exc:
            st.warning(str(exc))
            return
        st.caption(
            "Matched percentages use only areas with both measures. The all-area comparison keeps the same numerator. It is unavailable when any area lacks valid generation. Review omissions before interpreting the difference."
        )
        display(totals)
        csv_download(totals, "population-summary.csv")
        st.write("Excluded rows", int((~rows.paired).sum()))
        if (~rows.paired).any():
            display(rows.loc[~rows.paired])
        st.caption("The full ledger contains source values and area identifiers. Keep it private.")
        csv_download(rows, "population-ledger.csv")


def quality():
    r = S.r
    reporting_populations()
    first, last = r.quality_before, r.quality_after
    if not last:
        st.info("Enable quality scoring in Cleaning Studio.")
        return
    diff = last["score"] - first["score"] if None not in (last["score"], first["score"]) else None
    strip(
        [
            ("Source WDQS", fmt(first["score"])),
            ("Processed WDQS", fmt(last["score"])),
            ("Point change", fmt(diff)),
            ("Retained %", fmt(last["retained_pct"])),
            ("Weight assessed %", fmt(last["weight_coverage_pct"])),
        ]
    )
    issue_note(r)
    if not r.compare()["comparable"]:
        st.warning("Population or dimension coverage changed. Scores may not be comparable.")
    dimensions(r)
    display(tables(r)["quality_dimensions"])
    st.write(
        "Observed completeness",
        fmt(last["observed_completeness"]),
        "% · Analytical completeness",
        fmt(last["analytical_completeness"]),
        "%",
    )
    st.caption(
        "WDQS is the weighted mean of measurable dimensions. Missing dimensions have no weight. High scores do not guarantee correctness."
    )
    with st.expander("Recalculate group scores"):
        group = st.selectbox(
            "Group by", ["village_name", "waste_category", "collection_date", *list(S.raw.columns)]
        )
        if st.button("Calculate per group"):
            source = w.standardize_columns(S.raw, S.cfg.columns)
            source[ID] = [f"WDK-{i + 1:06}" for i in range(len(source))]
            if group not in source:
                st.warning("Choose a mapped source field.")
                return
            if source[group].nunique() > 50:
                st.warning("Choose a group with at most 50 values.")
                return
            rows = []
            for name, part in source.groupby(group):
                cfg = S.cfg.model_copy(deep=True)
                cfg.decisions = []
                cfg.decision_source_sha256 = None
                idx = list(part[ID])
                for d in S.cfg.decisions:
                    if d["row_id"] in idx:
                        cfg.decisions.append(
                            {**d, "row_id": f"WDK-{idx.index(d['row_id']) + 1:06}"}
                        )
                result = w.clean(S.raw.iloc[[int(k[4:]) - 1 for k in idx]], cfg)
                rows.append({"group": name, **result.summary()})
            S.group_quality = pd.DataFrame(rows)
        if "group_quality" in S:
            display(S.group_quality)
    st.subheader("Weight sensitivity")
    weights = {}
    for i, (k, v) in enumerate(S.cfg.quality.weights.items()):
        if i % 3 == 0:
            cols = st.columns(3)
        weights[k] = cols[i % 3].number_input(
            k.replace("_", " ").title(), 0.0, value=float(v), step=0.05
        )
    sen = w.sensitivity(
        last, custom=weights, bands=S.cfg.quality.bands, seed=S.cfg.general.random_seed
    )
    bar(pd.Series(sen["scenarios"]).head(6).dropna(), "Weight scenarios", "WDQS")
    if last["score"] is not None:
        plot(
            px.histogram(
                x=sen["samples"],
                labels={"x": "WDQS"},
                title="500 Dirichlet weight draws",
                color_discrete_sequence=["#087F8C"],
            )
        )
    st.write("Band frequencies", sen["bands"])
    if st.button("Preview new weights", type="primary"):
        propose({"quality": {"weights": weights}})


def review():
    r = S.r
    f = r.unresolved_issues.copy()
    if len(f):
        extra = [
            k for k in ["village_name", "waste_category", "collection_date"] if k in r.cleaned_data
        ]
        f = f.merge(r.cleaned_data[[ID, *extra]], on=ID, how="left")
        with st.expander("Filter findings", expanded=True):
            for i, k in enumerate(
                ["severity", "rule_id", "column", "review_status", "method", *extra]
            ):
                if i % 3 == 0:
                    cols = st.columns(3)
                selected = cols[i % 3].multiselect(
                    k.replace("_", " ").title(), list(f[k].dropna().astype(str).unique())[:500]
                )
                if selected:
                    f = f[f[k].astype(str).isin(selected)]
        display(f)
        csv_download(f, "pending.csv")
    if f.empty:
        st.info("No open findings in this selection.")
        return
    labels = {i: f"{x[ID]} · {x.rule_id} · {x.column}" for i, x in f.iterrows()}
    focus = S.pop("review_focus", None)
    start = next((n for n, i in enumerate(labels) if f.loc[i, ID] == focus), 0)
    index = st.selectbox(
        "Choose a finding", list(labels), format_func=lambda i: labels[i], index=start
    )
    row = f.loc[index]
    rid = row[ID]
    st.text(row.message)
    st.caption(row.recommendation)
    a, b = st.columns(2)
    with a:
        st.write("Source")
        display(r.original_data.iloc[[int(rid[4:]) - 1]].T.reset_index())
    with b:
        st.write("Processed")
        display(r.cleaned_data[r.cleaned_data[ID] == rid].T.reset_index())
    actions = {
        "Correct field": "correct",
        "Accept valid exception": "exception",
        "Reject suggestion": "reject",
        "Confirm error": "error",
        "Investigate": "investigate",
        "Exclude from analysis": "exclude",
    }
    choice = st.radio("Review decision", list(actions), horizontal=True)
    fields = [k for k in w.standardize_columns(S.raw, S.cfg.columns) if k != "geometry"]
    decision = dict(row_id=rid, rule_id=row.rule_id, action=actions[choice])
    if choice == "Correct field":
        if not fields:
            return
        column = st.selectbox(
            "Edit source field",
            fields,
            index=fields.index(row.column) if row.column in fields else 0,
        )
        value = st.text_input(
            "Replacement as recorded in the source unit", key="replacement" + rid + column
        )
        decision.update(column=column, value=value)
    decision["note"] = st.text_input("Evidence or review note")
    bulk = (
        st.checkbox("Apply status to filtered findings for this same rule")
        if decision["action"] in ("exception", "reject", "investigate", "error")
        else False
    )
    if st.button("Preview and revalidate", type="primary"):
        ids = f.loc[f.rule_id == row.rule_id, ID].unique() if bulk else [rid]
        propose({"decisions": [*S.cfg.decisions, *[dict(decision, row_id=x) for x in ids]]})


def history():
    a = S.r.audit_log
    st.subheader("Processing runs")
    display(pd.DataFrame(S.history))
    stages = st.multiselect("Operations", list(a.operation.unique()))
    if stages:
        a = a[a.operation.isin(stages)]
    q = st.text_input("Search event, row, rule or field")
    if q:
        a = a[
            a.astype("string")
            .apply(lambda s: s.str.contains(q, case=False, regex=False, na=False))
            .any(axis=1)
        ]
    display(a)
    csv_download(a, "events_with_values.csv", "Download visible audit with source values")
    st.download_button("Save settings", yaml_config(), "pipeline.yaml")
    if st.button("Reset processing and preview from original source"):
        cfg = w.Config()
        process(cfg, True)
    csv_download(S.raw, "source_snapshot.csv", "Download protected source snapshot")
    if st.button("Run confirmed settings from source"):
        process(S.cfg)
        st.rerun()


def exports():
    r = S.r
    issue_note(r)
    st.write(
        "Select a dataset or prepare a complete local bundle. Configuration and review notes may contain sensitive data even when the audit is redacted."
    )
    options = {k: v for k, v in tables(r).items() if len(v)}
    if options:
        k = st.selectbox("Available table", list(options))
        display(options[k], 10)
        csv_download(options[k], k + ".csv")
    with st.expander("Minimise personal data in a separate CSV"):
        cols = list(r.cleaned_data)
        drop = st.multiselect("Omit names, phones or other fields", cols)
        aliases = st.multiselect("Pseudonymise identifiers", [k for k in cols if k not in drop])
        precision = (
            st.slider("Decimal places for coordinates", 0, 7, 3)
            if st.checkbox("Reduce coordinate precision")
            else None
        )
        st.caption(
            "Pseudonyms are session exports, not anonymous data. Exact geometry must be removed before rounding."
        )
        if st.button("Prepare reduced CSV"):
            frame = privatize(r.cleaned_data, drop, aliases, precision)
            csv_download(frame, "reduced.csv")
    formats = ["xlsx", "json", "parquet"]
    from wastedatakit.geo import embedded_crs

    if embedded_crs(r.cleaned_data) is not None:
        formats += ["gpkg", "geojson"]
    ext = st.selectbox("Alternative format", formats)
    if st.button("Create alternative export"):
        with tempfile.TemporaryDirectory() as temp:
            f = w.write_table(r.cleaned_data, Path(temp) / ("cleaned." + ext))
            st.download_button("Download " + ext.upper(), f.read_bytes(), f.name)
    st.download_button(
        "Resolved YAML without local layer paths", yaml_config(), "pipeline_config.yaml"
    )
    raw = st.checkbox("Include raw source CSV and unredacted audit values")
    if raw:
        st.warning("Raw CSV can contain spreadsheet formulas. Treat it as data only.")
    if st.button("Build report and ZIP", type="primary"):
        with (
            st.spinner("Rendering tables and offline figures…"),
            tempfile.TemporaryDirectory() as tmp,
        ):
            S.bundle = (raw, r.export_bundle(Path(tmp) / "output.zip", raw=raw).read_bytes())
    if "bundle" in S and S.bundle[0] == raw:
        data = S.bundle[1]
        st.download_button(
            "Download complete ZIP",
            data,
            "WasteDataKit_Output.zip",
            "application/zip",
            type="primary",
        )
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for fn in (
                "quality_report.html",
                "quality_report.pdf",
                "data_dictionary.xlsx",
                "transformation_log.json",
                "quality_summary.json",
            ):
                if "WasteDataKit_Output/" + fn in z.namelist():
                    st.download_button("Download " + fn, z.read("WasteDataKit_Output/" + fn), fn)
            st.json(z.read("WasteDataKit_Output/manifest.json").decode(), expanded=False)
            if "WasteDataKit_Output/quality_report.pdf" in z.namelist():
                st.caption("A4 report included. Open the downloaded PDF for print preview.")
    with st.expander("Quality report preview"):
        st.json(dump(r.compare()))
