"""Explore anomalies, local spatial layers and feature calculations."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import wastedatakit as w
from wastedatakit.app.common import S, csv_download, display, file, plot, process, propose, strip
from wastedatakit.config import METHODS
from wastedatakit.features import NAMES, RATIOS
from wastedatakit.utils import ID, numbers


def anomaly():
    r = S.r
    d = r.cleaned_data
    c = S.cfg.anomaly
    fields = [
        k
        for k in d
        if k != ID
        and not k.endswith("_id")
        and numbers(d[k]).notna().any()
        and str(d[k].dtype) != "bool"
    ]
    if not fields:
        st.info("No numerical measurements found.")
        return
    a, b = st.columns(2)
    target = a.selectbox(
        "Measurement", fields, index=fields.index(c.column) if c.column in fields else 0
    )
    methods = b.multiselect("Detection methods", METHODS, c.methods)
    groups = st.multiselect("Compare within", list(d), [k for k in c.group_by if k in d])
    more = st.multiselect(
        "Additional model features", fields, [k for k in c.features if k in fields]
    )
    with st.expander("Statistical and model parameters"):
        a, b = st.columns(2)
        size = a.number_input("Minimum group size", 2, 100000, c.minimum_group_size)
        seed = b.number_input("Seed", min_value=0, value=S.cfg.general.random_seed)
        k = a.number_input("IQR multiplier", min_value=0.01, value=c.iqr_multiplier)
        z = b.number_input("Z threshold", min_value=0.01, value=c.z_threshold)
        count = a.number_input("Isolation trees", 1, 1000, c.estimators)
        neighbours = b.number_input("LOF neighbours", 1, 10000, c.neighbours)
        eps = a.number_input("DBSCAN epsilon", min_value=0.01, value=c.eps)
        vote = b.slider("Voting fraction", 0.01, 1.0, c.vote)
        low = a.number_input("Lower bound", value=c.minimum)
        high = b.number_input("Upper bound", value=c.maximum)
    if st.button("Run detection", type="primary"):
        cfg = w.Config.resolve(
            S.cfg,
            general={"random_seed": seed},
            anomaly=dict(
                enabled=True,
                methods=methods,
                column=target,
                group_by=groups,
                features=more,
                minimum_group_size=size,
                iqr_multiplier=k,
                z_threshold=z,
                estimators=count,
                neighbours=neighbours,
                eps=eps,
                vote=vote,
                minimum=low,
                maximum=high,
            ),
        )
        process(cfg)
        st.rerun()
    a = r.anomalies
    if not len(a):
        st.caption("Enable detection to compare methods. No data will be removed.")
        return
    strip(
        [
            ("Assessed", a.executed.gt(0).sum()),
            ("Review", a.flagged.sum()),
            ("Unassessed", a.flagged.isna().sum()),
        ]
    )
    if "observed" not in a:
        display(a)
        return
    view = a.iloc[:2500].copy()
    view["decision"] = (
        view.flagged.map({True: "Review", False: "Below threshold"})
        .astype("string")
        .fillna("Unassessed")
    )
    st.caption(
        f"Charts show {len(view):,} of {len(a):,} records for {c.column}. Votes are not probabilities."
    )
    view["order"] = d.collection_date if "collection_date" in d else view.index
    plot(
        px.scatter(
            view,
            x="order",
            y="observed",
            color="decision",
            color_discrete_map={
                "Review": "#A86406",
                "Below threshold": "#145A45",
                "Unassessed": "#586A64",
            },
            hover_data=[ID, "group", "consensus"],
            labels={"observed": c.column, "order": "Date or record position"},
        )
    )
    left, right = st.columns(2)
    with left:
        plot(
            px.box(
                view,
                y="observed",
                color="decision",
                color_discrete_sequence=["#145a45", "#A86406", "#586A64"],
            )
        )
    with right:
        plot(px.histogram(view, x="observed", nbins=20, color_discrete_sequence=["#087F8C"]))
    display(a.sort_values("consensus", ascending=False))
    rid = st.selectbox(
        "Inspect observation", list(a.sort_values("consensus", ascending=False)[ID].head(500))
    )
    pos = int(a.index[a[ID] == rid][0])
    st.text(a.explanation.iloc[pos])
    display(d.iloc[max(0, pos - 2) : pos + 3])
    st.button(
        "Open Review Centre", on_click=lambda: S.update(page="Review Centre", review_focus=rid)
    )


def spatial():
    from wastedatakit.geo import table_crs

    r = S.r
    c = S.cfg.geo
    crs = st.text_input("Declared input CRS", c.source_crs or str(table_crs(S.raw) or ""))
    sources = {}
    for k, label in [("boundary", "Study boundary"), ("zones", "Operational planning zones")]:
        sources[k] = st.file_uploader(label, type=["geojson", "gpkg", "zip"], key="spatial_" + k)
    facilities = st.file_uploader("Optional facilities", type=["geojson", "gpkg", "zip"])
    tolerance = st.number_input("Boundary tolerance (m)", 0.0, value=c.tolerance_m)
    edges = st.checkbox("Include boundary points", c.include_boundary)
    if st.button("Validate layers", type="primary"):
        updates = {k: str(file(v, k)) for k, v in sources.items() if v}
        if facilities:
            S.layers["facilities"] = str(file(facilities, "facilities"))
        cfg = w.Config.resolve(
            S.cfg,
            geo=dict(
                enabled=True,
                source_crs=crs or None,
                tolerance_m=tolerance,
                include_boundary=edges,
                **updates,
            ),
        )
        process(cfg)
        S.layers.update(updates)
        st.rerun()
    d = r.cleaned_data
    if not {"latitude", "longitude"} <= set(d) and "geometry" not in d:
        st.info("Map latitude and longitude, or upload a point layer.")
        return
    if not table_crs(d, c.source_crs):
        st.warning("Declare a CRS to enable the local spatial explorer.")
        return
    geodata = r.spatial or w.validate_geo(d, source_crs=c.source_crs)
    st.json(geodata.summary())
    if geodata.points is None:
        return
    points = geodata.points.to_crs(4326)
    view = geodata.data.copy()
    view["X"] = points.geometry.x
    view["Y"] = points.geometry.y
    view["Review"] = (
        view[ID].isin(r.flagged_records[ID]).map({True: "Review", False: "No open flag"})
    )
    if st.checkbox("Only flagged observations"):
        view = view[view.Review == "Review"]
    if "assigned_opz_id" in view:
        zones = st.multiselect("Limit to zones", view.assigned_opz_id.dropna().unique())
        if zones:
            view = view[view.assigned_opz_id.isin(zones)]
    fig = go.Figure()
    for key, path in {
        "boundary": c.boundary,
        "zones": c.zones,
        "facilities": S.layers.get("facilities"),
    }.items():
        if path and st.checkbox("Show " + key, True):
            layer = w.load(path).to_crs(4326)
            for shape in layer.geometry:
                for g in getattr(shape, "geoms", [shape]):
                    if g.geom_type == "Polygon":
                        x, y = g.exterior.xy
                        fig.add_scatter(
                            x=list(x),
                            y=list(y),
                            mode="lines",
                            line=dict(width=1.5, color="#087F8C" if key == "zones" else "#0B3D32"),
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    elif g.geom_type == "Point":
                        fig.add_scatter(
                            x=[g.x],
                            y=[g.y],
                            mode="markers",
                            marker_symbol="square",
                            name="Facility",
                        )
    for name, part in view.head(5000).groupby("Review"):
        fig.add_scatter(
            x=part.X,
            y=part.Y,
            customdata=part[ID],
            mode="markers",
            name=name,
            marker=dict(color="#a86406" if name == "Review" else "#145a45", size=9),
            hovertemplate="%{customdata} · %{x}, %{y}",
        )
    fig.update_layout(xaxis_title="Longitude (°)", yaxis_title="Latitude (°)", dragmode="select")
    event = plot(fig, key=f"spatialmap{S.generation}", select=True)
    st.caption(
        "Offline WGS84 coordinate plot. Use the toolbar for pan, zoom and point selection. Up to 5,000 rows plotted. Missing and invalid points are listed below."
    )
    selected = [x.get("customdata") for x in event.selection.points if x.get("customdata")]
    if selected:
        view = view[view[ID].isin(selected)]
    display(view)
    csv_download(view, "selected_points.csv")
    st.write(geodata.history)


def features():
    r = S.r
    d = r.cleaned_data
    c = S.cfg.features
    selected = st.multiselect("Select indicators", NAMES, default=c.names)
    days = st.number_input("Declared days, zero uses reporting periods", 0.0, value=c.days or 0.0)
    group = st.multiselect("Time series groups", list(d), default=c.group_by)
    overrides = {}
    rename = {}
    for k in selected:
        with st.expander(k):
            if k in RATIOS and RATIOS[k][1].endswith("_kg"):
                default = RATIOS[k][1]
                choices = list(dict.fromkeys([default, *[col for col in d if col.endswith("_kg")]]))
                overrides[k] = st.selectbox("Denominator", choices, key="denom" + k)
            rename[k] = st.text_input("Output name", c.rename.get(k, k), key="name" + k)
    _, info = w.engineer(
        d,
        grain=S.cfg.general.observation_grain,
        days=days or None,
        group_by=group,
        denominators=overrides,
        rename=rename,
    )
    display(info)
    csv_download(info, "feature_dictionary.csv")
    if st.button("Preview indicators", type="primary", disabled=not selected):
        propose(
            {
                "features": dict(
                    enabled=True,
                    names=selected,
                    days=days or None,
                    group_by=group,
                    denominators=overrides,
                    rename=rename,
                )
            }
        )
    if len(r.feature_metadata):
        display(r.feature_metadata)
