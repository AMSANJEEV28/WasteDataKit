"""Public demo entry point. Run with streamlit run demo/streamlit_app.py."""

from threading import Lock

import streamlit as st
from streamlit.components.v2 import component
from study import HERE, LOGO, SAMPLES, analyse, exports, public_view

DOWNLOADS = {
    "report.pdf": ("Summary report · PDF", "application/pdf"),
    "results.zip": ("Full results · ZIP", "application/zip"),
    "cleaned.csv": ("Cleaned records · CSV", "text/csv"),
    "findings.csv": ("Issues to check · CSV", "text/csv"),
    "source.csv": ("Original records · CSV", "text/csv"),
}

st.set_page_config(
    page_title="WasteDataKit · Check waste records",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.html("""<style>
.stMainBlockContainer{padding:3.6rem 0 0;max-width:none}
[data-testid="stAppViewContainer"]{background:#f5f7f6}
</style>""")


@st.cache_data(max_entries=len(SAMPLES), show_spinner="Checking sample records…")
def snapshot(sample):
    data = analyse(sample)
    return data, public_view(data, sample)


@st.cache_resource
def report_lock():
    # Matplotlib PDF preparation uses process-wide font resources.
    return Lock()


@st.cache_data(max_entries=len(SAMPLES), show_spinner="Building the PDF and ZIP…")
def downloads(sample, run_id, _result):
    """Cache only the fixed examples, scoped to the run that supplied the tables."""
    with report_lock():
        return exports(_result)


@st.dialog("Download results")
def download_dialog(sample, view, result):
    register = "Village records" if sample == "villages" else "Waste pickups"
    st.write(f"**{register}** · All {view['summary']['rows']} sample records")
    if sample == "confirmed":
        st.caption("Includes the spelling fix for record 006.")
    st.caption("Choose PDF to read, CSV for a spreadsheet or ZIP for all results.")
    files = downloads(sample, view["run"], result)
    for name, (label, mime) in DOWNLOADS.items():
        if name not in files:
            st.caption(f"{label} unavailable. See the file list in the ZIP.")
            continue
        st.download_button(
            label,
            files[name],
            file_name=f"{sample}-{name}",
            mime=mime,
            key=f"{sample}-{name}",
            width="stretch",
            type="primary" if name == "report.pdf" else "secondary",
            on_click="ignore",
        )
    with st.expander("Trouble saving on your phone?"):
        st.write("Try opening this page in your phone's browser. Check the Downloads folder.")
        backup = f"https://wastedatakit.novelauk512.chatgpt.site/{sample}"
        st.markdown(
            f"Saved example on ChatGPT Sites · [PDF]({backup}-report.pdf) · "
            f"[ZIP]({backup}-results.zip)"
        )
        st.caption("These copies come from an earlier run with its own ID and timestamp.")
    with st.expander("About these files"):
        st.write(f"WasteDataKit {view['version']}")
        st.caption("Run ID")
        st.code(view["run"], language=None)
        st.caption("Input SHA-256")
        st.code(view["fingerprint"], language=None)


def select_sample():
    request = st.session_state.board.get("request")
    if not isinstance(request, str):
        return
    case, _, task = request.partition("/")
    if case in SAMPLES and task == "view":
        st.session_state.selection = case
    elif task == "export" and case == st.session_state.get("selection", "trips"):
        st.session_state.pending_export = case


sample = st.session_state.get("selection", "trips")
result, view = snapshot(sample)
board = component(
    "wdk_public_demo",
    html='<div id="study"></div>',
    css=(HERE / "workspace.css").read_text(encoding="utf-8"),
    js=(HERE / "workspace.js").read_text(encoding="utf-8"),
)
board(
    key="board",
    data={
        "view": view,
        "logo": LOGO,
        "scene": (HERE / "collection.svg").read_text(encoding="utf-8"),
    },
    on_request_change=select_sample,
)
if st.session_state.pop("pending_export", None) == sample:
    download_dialog(sample, view, result)
