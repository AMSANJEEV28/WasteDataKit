from pathlib import Path

from streamlit.testing.v1 import AppTest


def run():
    return AppTest.from_file(str(Path("app/main.py").resolve()), default_timeout=90).run()


def press(app, label):
    # Native font discovery and rendering can be slow under coverage on a busy CI host.
    wait_seconds = 240 if label in ("Build report and ZIP", "Run synthetic benchmark") else 90
    next(b for b in app.button if b.label == label).click().run(timeout=wait_seconds)
    assert not app.exception and not app.error, (label, [e.value for e in app.error])


def test_decision_cycle():
    a = run()
    press(a, "Explore a synthetic example")
    first = a.session_state["r"].run_metadata["run_id"]
    press(a, "Cleaning Studio")
    press(a, "Preview selected operations")
    assert a.session_state["r"].run_metadata["run_id"] == first
    press(a, "Discard preview")
    press(a, "Column Mapping")
    press(a, "Preview mapping")
    press(a, "Confirm this preview")
    assert a.session_state["r"].run_metadata["run_id"] != first
    press(a, "Review Centre")
    next(r for r in a.radio if r.label == "Review decision").set_value(
        "Accept valid exception"
    ).run()
    press(a, "Preview and revalidate")
    press(a, "Confirm this preview")
    assert a.session_state["r"].audit_log.operation.eq("review").any()
    press(a, "Anomaly Detection")
    press(a, "Run detection")
    assert len(a.session_state["r"].anomalies)
    press(a, "Reports and Export")
    press(a, "Build report and ZIP")
    assert a.session_state["bundle"][1].startswith(b"PK")
    press(a, "Clear session")
    assert "r" not in a.session_state


def test_generate_and_load():
    a = run()
    press(a, "Generate a dataset")
    press(a, "Generate fictional data")
    press(a, "Load corrupted records only")
    assert "error_type" not in a.session_state["raw"]
    press(a, "Validation Rules")
    press(a, "Preview checks")
    press(a, "Confirm this preview")
    press(a, "Quality Analysis")
    press(a, "Preview new weights")
    press(a, "Discard preview")
    press(a, "Configuration")
    press(a, "Validate and preview settings")
    press(a, "Confirm this preview")
    press(a, "Benchmarking")
    press(a, "Run synthetic benchmark")
    assert set(a.session_state["bench"].experiment) == set("ABC")
