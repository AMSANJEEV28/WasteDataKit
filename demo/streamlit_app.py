"""Public demo entry point. Run with streamlit run demo/streamlit_app.py."""

from threading import Lock

import streamlit as st
from streamlit.components.v2 import component
from study import HERE, LOGO, SAMPLES, analyse, inline_files, public_view

st.set_page_config(
    page_title="WasteDataKit · Sample workspace", layout="wide", initial_sidebar_state="collapsed"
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
    with report_lock():
        return inline_files(_result)


def select_sample():
    request = st.session_state.board.get("request")
    allowed = {f"{case}/{task}" for case in SAMPLES for task in ("view", "export")}
    if isinstance(request, str) and request in allowed:
        st.session_state.selection = request


sample, task = st.session_state.get("selection", "trips/view").split("/")
result, view = snapshot(sample)
if task == "export":
    view["files"] = downloads(sample, view["run"], result)
board = component(
    "wdk_public_demo",
    html='<div id="study"></div>',
    css=(HERE / "workspace.css").read_text(encoding="utf-8"),
    js=(HERE / "workspace.js").read_text(encoding="utf-8"),
)
board(key="board", data={"view": view, "logo": LOGO, "task": task}, on_request_change=select_sample)
