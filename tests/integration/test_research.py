import json
import zipfile

import pandas as pd
import pytest
from pypdf import PdfReader

import wastedatakit as w
from wastedatakit.benchmarks import metrics, run_benchmarks
from wastedatakit.exceptions import ConfigurationError, ExportError
from wastedatakit.utils import digest


def test_benchmarks(tmp_path):
    assert metrics([1, 2], [1, 3], range(4))["f1"] == 0.5
    with pytest.raises(ValueError):
        metrics([1], [], [])
    output = tmp_path / "measurements"
    f = run_benchmarks(output=output)
    assert set(f.experiment) == set("ABCDEFGH")
    assert f[f.experiment == "G"].test_positions.nunique() == 1
    assert (output / "protocol.json").exists() and (output / "means.csv").exists()
    assert (output / "figures" / "anomaly.png").exists()
    with pytest.raises(ExportError):
        run_benchmarks(output=output)
    with pytest.raises(ConfigurationError):
        run_benchmarks(experiments="! ")


def test_synthetic(tmp_path):
    s = w.generate_synthetic(100, seed=32)
    s.export(tmp_path)
    assert len(w.load(tmp_path / "synthetic_corrupted.csv")) == 105
    assert "error_type" not in s.corrupted and "corrupted_row_id" not in s.corrupted
    assert not len(w.clean(s.clean, geo={"source_crs": "EPSG:4326"}).unresolved_issues)
    with pytest.raises(ExportError):
        s.export(tmp_path)
    with pytest.raises(ConfigurationError):
        w.generate_synthetic(100, 1, end="2025-01-01")
    with pytest.raises(ConfigurationError):
        w.generate_synthetic(100, rates={"missing": 1.25})
    with pytest.raises(ConfigurationError):
        w.generate_synthetic(100, grain="unknown")


def test_offline_outputs(tmp_path):
    r = w.Pipeline.from_yaml(
        "examples/acceptance.yaml", general={"name": "Review कागज காகிதம் <script>alert(1)</script>"}
    ).run("datasets/examples/acceptance.csv")
    target = r.export_bundle(tmp_path / "run.zip")
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        z.extractall(tmp_path)
    p = tmp_path / "WasteDataKit_Output"
    m = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
    assert "excluded_records" in m["omitted"]
    for name, val in m["files"].items():
        assert val == digest((p / name).read_bytes())
    report = (p / "quality_report.html").read_text(encoding="utf-8")
    assert "Review कागज காகிதம்" in report
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in report
    assert "<script>" not in report
    assert len(PdfReader(p / "quality_report.pdf").pages) >= 3
    events = json.loads((p / "transformation_log.json").read_text(encoding="utf-8"))
    assert events[0]["original_value"] == "[redacted]"
    unredacted = r.export_audit(tmp_path / "events.json", redact=False)
    assert json.loads(unredacted.read_text(encoding="utf-8"))[0]["original_value"] != "[redacted]"
    with pytest.raises(ExportError):
        r.export_bundle(target)
    with pytest.raises(ExportError):
        r.export(p)
    with pytest.raises(ExportError):
        r.export_report(p / "quality_report.pdf")
    with pytest.raises(ExportError):
        r.export_report(p / "quality_report.docx")
    with pytest.raises(ExportError):
        r.export_csv("datasets/examples/acceptance.csv", overwrite=True)
    with pytest.raises(ExportError):
        r.export_audit(unredacted)
    copy = w.Pipeline.from_yaml(p / "pipeline_config.yaml").run("datasets/examples/acceptance.csv")
    pd.testing.assert_frame_equal(copy.cleaned_data, r.cleaned_data)
    assert (
        copy.quality_score == r.quality_score
        and copy.run_metadata["run_id"] != r.run_metadata["run_id"]
    )


def test_review_and_exclusion(tmp_path):
    d = pd.DataFrame({"record_id": ["1", "1", "1", "1"], "population": [-1, -1, -1, -1]})
    r = w.clean(
        d,
        duplicates={"keys": ["record_id"], "mode": "key", "action": "last"},
        decisions=[
            {"row_id": "WDK-000004", "action": "correct", "column": "population", "value": 4}
        ],
    )
    assert r.quality_before["dimensions"]["uniqueness"] == 25
    assert r.quality_after["dimensions"]["uniqueness"] == 100 and not r.compare()["comparable"]
    assert len(r.excluded_records) == 3 and r.cleaned_data.population.iloc[0] == 4
    assert r.excluded_records.retained_row_id.eq("WDK-000004").all()
    assert r.restore().population.iloc[3] == -1 and r.audit_log.operation.eq("review").any()
    quick = w.clean(
        d,
        report={"pdf": False, "include_charts": False},
        decisions=[
            {"row_id": "WDK-000001", "action": "exception", "rule_id": "WDK-016"},
            {"row_id": "WDK-000002", "action": "investigate", "rule_id": "WDK-016"},
        ],
    )
    assert len(quick.unresolved_issues.query("rule_id=='WDK-016'")) == 3
    dest = quick.export(tmp_path / "review")
    quick.export(dest, overwrite=True, raw=True)
    assert (dest / "original_raw.csv").exists()
    with pytest.raises(ConfigurationError):
        w.clean(d, decisions=[{"row_id": "invalid", "action": "exclude"}])


def test_near_and_merge():
    d = pd.DataFrame(
        {
            "record_id": ["AA", "AA"],
            "village_name": ["Fiction", "Fictionn"],
            "waste_collected_kg": [10.0, 10.01],
            "block": ["B", "B"],
            "collection_date": ["2026-01-01"] * 2,
            "latitude": [28.0] * 2,
            "longitude": [76.0] * 2,
        }
    )
    assert len(w.detect_duplicates(d, mode="near", block_by=["block"])) == 2
    e = pd.DataFrame(
        {"record_id": ["1", "1"], "address": [None, "Main"], "remarks": ["clear", None]}
    )
    for action in ("first", "most_complete", "merge"):
        r = w.clean(e, duplicates={"mode": "key", "keys": ["record_id"], "action": action})
        assert len(r.cleaned_data) == 1
        if action == "merge":
            assert r.cleaned_data.address.iloc[0] == "Main"
    e["address"] = ["North", "South"]
    assert (
        len(
            w.clean(
                e, duplicates={"mode": "key", "keys": ["record_id"], "action": "merge"}
            ).cleaned_data
        )
        == 2
    )
