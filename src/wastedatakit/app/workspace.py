"""Import, inspect and map source observations."""

import pandas as pd
import streamlit as st
import yaml

import wastedatakit as w
from wastedatakit.app.common import (
    S,
    bar,
    buttons,
    choose_row,
    dimensions,
    display,
    file,
    fmt,
    install,
    issue_note,
    propose,
    strip,
)
from wastedatakit.preprocessing.columns import CANONICAL
from wastedatakit.utils import ID, parse_yaml


def overview():
    if "r" not in S:
        st.html(
            """<div class="wdk-guide"><strong>From collection records to a traceable dataset</strong><div class="wdk-flow"><div><b>01 &nbsp; Inspect</b>Check fields, units and reporting periods.</div><div><b>02 &nbsp; Prepare</b>Preview conversions and material mappings.</div><div><b>03 &nbsp; Review</b>Investigate repeated trips and unusual values.</div><div><b>04 &nbsp; Export</b>Keep your data, evidence and settings together.</div></div></div>"""
        )
        a, b, c = st.columns(3)
        if a.button(
            "Upload a dataset", icon=":material/upload_file:", type="primary", width="stretch"
        ):
            S.page = "Import Data"
            st.rerun()
        if b.button("Explore a synthetic example", width="stretch"):
            sample = w.generate_synthetic(250, n_villages=3)
            install(
                sample.corrupted,
                "Synthetic example · 250 source rows",
                w.Config.resolve(
                    general={"observation_grain": "village_day_category"},
                    geo={"source_crs": "EPSG:4326"},
                    duplicates={"keys": ["record_id"]},
                ),
            )
        if c.button("Generate a dataset", width="stretch"):
            S.page = "Synthetic Data Generator"
            st.rerun()
        st.subheader("Before you import")
        st.write(
            "Keep a source copy. Declare what each row represents and choose a date convention when dates are ambiguous. Unknown units and suggested duplicates stay available for review."
        )
        st.caption(
            "Local processing · Session data expires when the session ends. Export your work before closing the browser."
        )
        return
    r = S.r
    st.markdown("#### Active dataset")
    st.text(S.name)
    strip(
        [
            ("Records", f"{len(r.cleaned_data):,}"),
            ("Source fields", len(S.raw.columns)),
            ("WDQS / 100", fmt(r.quality_score)),
            (
                "Missing cells",
                sum(v["missing"] for v in r.run_metadata["profile"]["fields"].values()),
            ),
            ("Duplicate groups", r.duplicates.group_id.nunique() if len(r.duplicates) else 0),
        ]
    )
    issue_note(r)
    buttons(
        [
            ("Review findings", "Review Centre"),
            ("Change processing", "Cleaning Studio"),
            ("Export results", "Reports and Export"),
        ]
    )
    a, b = st.columns([1.35, 1])
    with a, st.container(border=True):
        st.subheader("Measured quality")
        dimensions(r)
    with b, st.container(border=True):
        st.subheader("Latest run")
        st.progress(1.0, text=f"Completed in {r.run_metadata['duration_seconds']:.2f} seconds")
        st.write(" · ".join(r.run_metadata["sequence"]))
        st.caption("Configuration • " + r.run_metadata["configuration_sha256"][:12])
        st.write("Observation grain", r.config.general.observation_grain)
        st.write("Skipped rules", r.quality_after.get("skipped", "—"))
        for msg in r.run_metadata["skips"]:
            st.caption(msg)
    st.subheader("Recent runs in this session")
    display(pd.DataFrame(S.history[::-1]), 8)


def importer():
    st.caption(
        "Load one table or combine compatible delimited extracts. Add optional study and OPZ layers below."
    )
    uploaded = st.file_uploader(
        "Select a data file",
        type=[
            "csv",
            "tsv",
            "txt",
            "xlsx",
            "json",
            "jsonl",
            "ndjson",
            "parquet",
            "geojson",
            "gpkg",
            "zip",
        ],
        key="upload" + str(S.get("upload_version", 0)),
    )
    if not uploaded:
        return
    st.text(f"{uploaded.name} · {uploaded.size:,} bytes")
    path = file(uploaded)
    a, b, c = st.columns(3)
    enc = a.selectbox("Encoding", ["auto", "utf-8-sig", "utf-16", "cp1252", "latin1"])
    sep = b.selectbox("Delimiter", ["auto", ",", ";", "|", "\t"])
    header = c.number_input("Header row from zero", 0, 1000, 0)
    sheet = st.selectbox("Workbook sheet", w.sheets(path)) if path.suffix == ".xlsx" else 0
    a, b = st.columns(2)
    dates = a.selectbox("Date convention", ["Flag ambiguity", "Day first", "Month first"])
    grain = b.selectbox(
        "Observation grain",
        [
            "unspecified",
            "village_day_category",
            "household_day",
            "village_day",
            "trip_category",
            "vehicle_trip",
            "mrf_batch",
            "survey_response",
            "geographical_observation",
            "opz",
            "monthly",
        ],
    )
    with st.expander("Source assumptions and spatial layers"):
        markers = st.text_input(
            "Missing markers, comma separated", "N/A,NULL,Not Available,Missing,--,NA,NaN"
        )
        default = st.text_input("Declared generic unit if absent")
        crs = st.text_input("Source CRS if known", placeholder="EPSG:4326")
        boundary = st.file_uploader("Study boundary", type=["geojson", "gpkg", "zip"])
        zones = st.file_uploader("OPZ polygons with opz_id", type=["geojson", "gpkg", "zip"])
        recover = st.checkbox("Quarantine malformed CSV lines and include them in the export")
    opts = dict(encoding=enc, delimiter=sep, header_row=header, sheet=sheet, recover=recover)
    more = (
        st.file_uploader(
            "Additional extracts with identical headings and grain",
            type=["csv", "tsv", "txt"],
            accept_multiple_files=True,
            key="additional" + str(S.get("upload_version", 0)),
        )
        if path.suffix in {".csv", ".tsv", ".txt"}
        else []
    )
    if more:
        if grain == "unspecified":
            st.warning("Declare the common observation grain before combining files.")
            return
        if not st.checkbox("I verified one grain and compatible units across all extracts"):
            return
        if sum(x.size for x in [uploaded, *more]) > 100 * 1024**2:
            st.error("Select a combined input of at most 100 MiB.")
            return
        raw = w.load_many([path, *[file(x) for x in more]], grain, **opts)
        for member, upload in zip(raw.attrs["wdk"]["members"], [uploaded, *more]):
            member["name"] = upload.name
    else:
        raw = w.load(path, **opts)
    n = st.slider("Preview rows", 5, 100, 10)
    display(raw, n)
    st.caption(f"{len(raw):,} rows · {len(raw.columns)} fields")
    with st.expander("Reader diagnostics and source types"):
        st.json({k: v for k, v in raw.attrs["wdk"].items() if k != "malformed"})
        display(raw.dtypes.astype(str).rename("type").reset_index())
        if raw.attrs["wdk"].get("malformed"):
            display(pd.DataFrame(raw.attrs["wdk"]["malformed"]))
    if st.button("Load dataset", type="primary"):
        layers = {
            k: str(file(v, k)) for k, v in {"boundary": boundary, "zones": zones}.items() if v
        }
        cfg = w.Config.resolve(
            S.cfg if "r" not in S else None,
            input=opts,
            general={
                "markers": {"missing": ["", *[m.strip() for m in markers.split(",")]]},
                "observation_grain": grain,
            },
            dates={
                "dayfirst": {"Flag ambiguity": None, "Day first": True, "Month first": False}[dates]
            },
            units={"default_unit": default or None},
            geo={"source_crs": crs or None, **layers},
        )
        install(
            raw, uploaded.name if not more else f"{len(more) + 1} compatible extracts", cfg, layers
        )
    if st.button("Cancel import"):
        S.upload_version = S.get("upload_version", 0) + 1
        S.page = "Overview"
        st.rerun()


def explorer():
    r = S.r
    original = st.radio("View", ["Processed", "Original"], horizontal=True) == "Original"
    d = r.original_data.reset_index(drop=True) if original else r.cleaned_data.copy()
    if original:
        from wastedatakit.utils import row_ids

        d[ID] = row_ids(len(d))
    if not len(d):
        st.info("No source rows.")
        return
    field = st.selectbox("Profile or filter a column", list(d))
    a, b = st.columns([1, 2])
    with a:
        info = w.profile(d[[field]])["fields"][field]
        st.json({k: v for k, v in info.items() if k != "top"})
    with b:
        if info["top"]:
            bar(pd.Series(info["top"]).head(10), "Most frequent values")
    with st.expander("Filter and arrange rows", expanded=True):
        left, right = st.columns(2)
        q = left.text_input("Search any field")
        if q:
            d = d[
                d.astype("string")
                .apply(lambda s: s.str.contains(q, regex=False, na=False, case=False))
                .any(axis=1)
            ]
        if right.checkbox("Flagged rows only"):
            d = d[d[ID].isin(r.flagged_records[ID])]
        if right.checkbox("Missing in selected field"):
            d = d[d[field].isna()]
        if info.get("numeric"):
            lo, hi = info["numeric"]["min"], info["numeric"]["max"]
            if hi > lo and left.checkbox("Filter range"):
                bounds = left.slider("Range", float(lo), float(hi), (float(lo), float(hi)))
                d = d[pd.to_numeric(d[field], errors="coerce").between(*bounds)]
        if "coverage" in info and right.checkbox("Filter dates"):
            dates = right.date_input(
                "Interval", value=tuple(pd.Timestamp(x).date() for x in info["coverage"])
            )
            if len(dates) == 2:
                d = d[
                    pd.to_datetime(
                        d[field], format="ISO8601", errors="coerce", utc=True
                    ).dt.date.between(*dates)
                ]
        cats = left.multiselect("Values", list(d[field].dropna().astype(str).unique())[:500])
        if cats:
            d = d[d[field].astype(str).isin(cats)]
        order = right.selectbox("Sort by", ["Source order", *list(d)])
        if order != "Source order":
            d = d.sort_values(
                order,
                ascending=not right.checkbox("Descending"),
                key=lambda x: x.astype("string") if x.dtype == "object" else x,
            )
        fields = st.multiselect("Visible fields", list(d), default=list(d)[:12])
    page = st.number_input("Page · 50 rows", 1, max(1, (len(d) + 49) // 50), 1)
    st.caption(f"{len(d):,} matching observations")
    part = d.iloc[(page - 1) * 50 : page * 50]
    display(part[fields])
    choose_row(part)


def mapping():
    m = S.r.column_mapping
    st.caption(
        "Only exact and confirmed matches apply. Review both sources of a conflict. The original snapshot is retained."
    )
    display(m)
    original = st.selectbox("Source column", list(S.raw))
    dest = st.selectbox(
        "Use as", ["Keep original", "Exclude from analysis", "Custom field", *CANONICAL]
    )
    if dest == "Custom field":
        dest = st.text_input("New field name")
    unit = st.text_input("Header unit override", S.cfg.columns.header_units.get(original, ""))
    if st.button("Preview mapping", type="primary"):
        cfg = S.cfg.model_dump()
        a = cfg["columns"]
        a["exclude"] = [k for k in a["exclude"] if k != original]
        a["mapping"].pop(original, None)
        if dest == "Exclude from analysis":
            a["exclude"].append(original)
        elif dest:
            a["mapping"][original] = original if dest == "Keep original" else dest
        if unit:
            a["header_units"][original] = unit
        from wastedatakit.app.common import process

        process(w.Config.model_validate(cfg), True)
    st.download_button(
        "Export mapping",
        yaml.safe_dump(S.cfg.columns.model_dump(), allow_unicode=True),
        "columns.yaml",
    )
    source = st.file_uploader("Import mapping", type=["yaml", "yml"])
    if source and st.button("Preview imported mapping"):
        propose({"columns": parse_yaml(source.getvalue().decode())})
    if st.button("Reset automatic suggestions"):
        from wastedatakit.app.common import process

        cfg = S.cfg.model_copy(deep=True)
        cfg.columns = w.Config().columns
        process(cfg, True)
