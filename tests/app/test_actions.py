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


def test_short_history_preview_is_opt_in():
    import wastedatakit as w

    a = run()
    raw = w.load("datasets/examples/short-history.csv")
    a.session_state["raw"] = raw
    a.session_state["name"] = "Fictional slips"
    a.session_state["r"] = w.clean(raw)
    a.session_state["page"] = "Cleaning Studio"
    a.run()
    assert not a.exception and not a.error
    groups = next(x for x in a.multiselect if x.label == "Compare unit scales within")
    groups.set_value(["village_name", "waste_category_standardized"]).run()
    keys = next(x for x in a.multiselect if x.label.startswith("Fields identifying"))
    assert "wdk_row_id" not in keys.options
    keys.set_value(["trip_id"]).run()
    toggle = next(x for x in a.checkbox if x.label == "Check short histories")
    assert not toggle.value
    toggle.check().run()
    press(a, "Preview selected operations")
    assert "scale_status" not in a.session_state["r"].cleaned_data
    preview = a.session_state["preview"]
    assert preview.run_metadata["unit_scale_status"]["unstable reference"] == 1
    assert preview.cleaned_data.scale_status.iloc[5] == "review high"
    press(a, "Confirm this preview")
    assert a.session_state["cfg"].units.scale_sparse_minimum_peers == 4
    next(x for x in a.multiselect if x.label == "Compare unit scales within").set_value([]).run()
    press(a, "Preview selected operations")
    assert a.session_state["preview"].config.units.scale_event_keys == []
    assert "scale_status" not in a.session_state["preview"].cleaned_data


def test_instrument_register_preview():
    import yaml

    import wastedatakit as w

    a = run()
    raw = w.load("datasets/examples/instruments.csv")
    a.session_state["raw"] = raw
    a.session_state["name"] = "Fictional dated slips"
    a.session_state["r"] = w.clean(raw)
    a.session_state["page"] = "Cleaning Studio"
    a.run()
    toggle = next(x for x in a.checkbox if x.label == "Check recorded units by instrument")
    assert not toggle.value
    toggle.check().run()
    register = w.Config.resolve("examples/instruments.yaml").units.instrument_register
    editor = next(t for t in a.text_area if t.label == "Instrument register in YAML")
    editor.set_value(yaml.safe_dump(register.model_dump(mode="json"))).run()
    press(a, "Preview selected operations")
    assert "instrument_status" not in a.session_state["r"].cleaned_data
    assert a.session_state["preview"].run_metadata["instrument_status"]["matched"] == 3
    press(a, "Confirm this preview")
    assert a.session_state["cfg"].units.instrument_register == register
    assert a.session_state["r"].cleaned_data.instrument_status.iloc[2] == "unit mismatch"


def test_source_population_preview():
    import wastedatakit as w

    a = run()
    raw = w.load("datasets/public/india-state-tpd.csv")
    a.session_state["raw"] = raw
    a.session_state["name"] = "Public reporting rates"
    a.session_state["r"] = w.clean(raw)
    a.session_state["page"] = "Quality Analysis"
    a.run()
    for label, field in [
        ("Reporting area", "state"),
        ("Reporting period", "financial_year"),
        ("Generation field", "generated_tpd"),
        ("Outcome field", "collected_tpd"),
        ("Shared unit", "tonne/day"),
    ]:
        next(s for s in a.selectbox if s.label == label).set_value(field)
    a.run()
    next(c for c in a.checkbox if c.label == "Compare the selected source fields").check().run()
    assert not a.exception and not a.error
    assert any("reporters" in d.value and d.value["reporters"].iloc[0] == 34 for d in a.dataframe)
    next(s for s in a.selectbox if s.label == "Outcome field").set_value("processed_tpd").run()
    assert any("reporters" in d.value and d.value["reporters"].iloc[0] == 35 for d in a.dataframe)
    next(s for s in a.selectbox if s.label == "Shared unit").set_value("kg/period").run()
    assert any("basis" in warning.value for warning in a.warning)
    assert not any("reporters" in d.value for d in a.dataframe)
