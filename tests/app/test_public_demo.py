"""Keep public examples bounded, reproducible and separate from the local uploader."""

import csv
import io
import json
import zipfile
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from demo.study import analyse, exports, public_view


def test_worked_correction_keeps_raw_and_exports_the_same_run():
    source, confirmed = analyse("trips"), analyse("confirmed")
    pd.testing.assert_frame_equal(source.original_data, confirmed.restore())
    assert len(source.flagged_records) == 7 and len(confirmed.flagged_records) == 6
    for sample, run in (("trips", source), ("confirmed", confirmed)):
        view = public_view(run, sample)
        assert view["rows"][1]["raw"]["unit"] == "g"
        assert view["rows"][1]["clean"]["quantity"] == 12
        assert view["rows"][5]["raw"]["material"] == "Plstic"
        assert len(view["rows"]) == 10
        json.dumps(view, allow_nan=False)
    assert public_view(confirmed, "confirmed")["rows"][5]["clean"]["material"] == "Plastic"
    files = exports(confirmed)
    table = list(csv.DictReader(io.StringIO(files["cleaned.csv"].decode("utf-8-sig"))))
    assert table[5]["waste_category_standardized"] == "Plastic"
    with zipfile.ZipFile(io.BytesIO(files["results.zip"])) as bundle:
        assert bundle.testzip() is None
        prefix = "WasteDataKit_Output/"
        assert bundle.read(prefix + "cleaned_data.csv") == files["cleaned.csv"]
        assert bundle.read(prefix + "quality_report.pdf") == files["report.pdf"]
        assert json.loads(bundle.read(prefix + "run_metadata.json"))["run_id"] == view["run"]
        assert prefix + "original_raw.csv" not in bundle.namelist()


def test_village_sample_uses_stable_row_ids_and_separate_truth():
    result = analyse("villages")
    view = public_view(result, "villages")
    assert len(result.cleaned_data) > 250
    assert len({row["uid"] for row in view["rows"]}) == len(result.cleaned_data)
    assert view["summary"]["issues"] == sum(len(row["issues"]) for row in view["rows"])
    assert "error_type" not in result.original_data
    with pytest.raises(ValueError, match="built-in sample"):
        analyse("my-input.csv")


def test_public_launcher_isolated_from_private_workspace():
    app = AppTest.from_file(str(Path("demo/streamlit_app.py").resolve()), default_timeout=90).run()
    assert not app.exception and not app.error
    assert not app.get("file_uploader")
    assert "raw" not in app.session_state
    assert "board" in app.session_state


def test_public_download_dialog_uses_the_active_sample_once():
    app = AppTest.from_file(str(Path("demo/streamlit_app.py").resolve()), default_timeout=90)
    app.session_state["selection"] = "confirmed"
    app.session_state["pending_export"] = "confirmed"
    app.run()
    assert not app.exception and not app.error
    controls = app.get("download_button")
    assert {button.proto.label for button in controls} == {
        "Quality report · PDF",
        "Reproducibility bundle · ZIP",
        "Cleaned records · CSV",
        "Open findings · CSV",
        "Original register · CSV",
    }
    assert all(button.proto.ignore_rerun and button.proto.url for button in controls)
    backup = next(item.value for item in app.markdown if "Saved example" in item.value)
    assert "confirmed-report.pdf" in backup and "confirmed-results.zip" in backup
    assert "pending_export" not in app.session_state

    # A late request from a different register must not open the wrong downloads.
    app.session_state["pending_export"] = "villages"
    app.run()
    assert not app.exception and not app.error
    assert not app.get("download_button")
