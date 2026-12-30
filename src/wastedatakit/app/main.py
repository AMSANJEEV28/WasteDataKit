"""Installed Streamlit entry point."""

from html import escape

import streamlit as st

from wastedatakit.app import analysis, processing, results, tools, workspace
from wastedatakit.app.common import (
    GROUPS,
    HERE,
    ICONS,
    PAGES,
    S,
    goto,
    init,
    preview_panel,
    reset,
    yaml_config,
)
from wastedatakit.exceptions import WasteDataKitError

VIEWS = [
    workspace.overview,
    workspace.importer,
    workspace.explorer,
    workspace.mapping,
    processing.health,
    processing.studio,
    processing.categories,
    processing.rules,
    processing.missing,
    processing.duplicates,
    analysis.anomaly,
    analysis.spatial,
    analysis.features,
    results.quality,
    results.review,
    results.history,
    results.exports,
    tools.generator,
    tools.benchmarks,
    tools.configuration,
    tools.docs,
    tools.about,
]


def main():
    st.set_page_config(page_title="WasteDataKit", layout="wide", initial_sidebar_state="expanded")
    init()
    st.html("<style>" + (HERE / "style.css").read_text(encoding="utf8") + "</style>")
    group = next(k for k, v in GROUPS.items() if S.page in v)
    with st.sidebar:
        brand, text = st.columns([1, 4], vertical_alignment="center")
        brand.image(str(HERE / "logo.svg"), width=37)
        text.html('<div class="wdk-brand">WasteDataKit</div>')
        if "r" in S:
            st.html(
                '<div class="wdk-dot">'
                + escape(S.name[:35])
                + " · "
                + str(len(S.raw))
                + " rows</div>"
            )
        for key, names in GROUPS.items():
            st.html('<div class="wdk-group">' + key + "</div>")
            for name in names:
                st.button(
                    name,
                    key="nav" + name,
                    on_click=goto,
                    args=(name,),
                    width="stretch",
                    type="primary" if name == S.page else "secondary",
                    icon=":material/" + ICONS[PAGES.index(name)] + ":",
                )
        st.divider()
        st.download_button("Save configuration", yaml_config(), "config.yaml", key="navconfig")
        with st.expander("Reset workspace"):
            st.caption("This removes all session data. Save your results first.")
            st.button("Clear session", on_click=reset)
    title = "WasteDataKit" if S.page == "Overview" else S.page
    subtitle = (
        "Waste management data preprocessing and quality assessment."
        if S.page == "Overview"
        else "Local workspace · Session changes are temporary until exported."
    )
    st.html(
        f'<div class="wdk-crumb">{group} &nbsp; / &nbsp; {S.page}</div><div class="wdk-title">{title}</div><div class="wdk-muted">{subtitle}</div>'
    )
    if "r" not in S and S.page not in ["Overview", "Import Data", *GROUPS["Tools"]]:
        st.info("Load an observation table to use this section.")
        st.button("Go to Import Data", on_click=goto, args=("Import Data",))
        return
    try:
        VIEWS[PAGES.index(S.page)]()
        preview_panel()
    except (WasteDataKitError, ValueError, KeyError, OSError, TypeError) as exc:
        st.error(f"Check the selected data and settings. {str(exc)[:550]}")


if __name__ == "__main__":
    main()
