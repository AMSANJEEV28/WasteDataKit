from pathlib import Path

from streamlit.testing.v1 import AppTest

from wastedatakit.app.common import PAGES


def test_session():
    app = AppTest.from_file(str(Path("app/main.py").resolve()), default_timeout=55).run()
    assert not app.exception
    next(b for b in app.button if b.label == "Explore a synthetic example").click().run()
    assert not app.exception
    assert "r" in app.session_state
    run_id = app.session_state["r"].run_metadata["run_id"]
    for view in PAGES:
        app.button(key="nav" + view).click().run()
        assert not app.exception, view
        assert not app.error, (view, [e.value for e in app.error])
        assert app.session_state["r"].run_metadata["run_id"] == run_id
