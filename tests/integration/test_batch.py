import pytest
from typer.testing import CliRunner

import wastedatakit as w
from wastedatakit.cli import app
from wastedatakit.exceptions import (
    ConfigurationError,
    DatasetLoadError,
    ExportError,
    SchemaConflictError,
)


def test_extracts(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.tsv"
    a.write_text("record_id,quantity,unit\n001,12000,g\n")
    b.write_text("record_id\tquantity\tunit\n002\t2\tq\n")
    d = w.load_many([a, b], "trip")
    r = w.clean(d)
    assert r.run_metadata["observation_grain"] == "trip"
    assert r.run_metadata["source"]["members"][1]["first_position"] == 1
    assert r.cleaned_data.quantity_kg.tolist() == [12.0, 200.0]
    assert r.original_data.record_id.tolist() == ["001", "002"]
    with pytest.raises(ExportError):
        r.export_csv(b, overwrite=True)
    with pytest.raises(ConfigurationError):
        w.clean(d, general={"observation_grain": "monthly"})
    policy = tmp_path / "p.yaml"
    policy.write_text("general: {observation_grain: trip}\nreport: {pdf: false, html: false}\n")
    run = CliRunner().invoke(
        app,
        [
            "clean",
            str(a),
            "--append-file",
            str(b),
            "--config",
            str(policy),
            "--output",
            str(tmp_path / "export"),
        ],
    )
    assert run.exit_code == 0, (run.output, run.exception)
    assert len(w.load(tmp_path / "export/cleaned_data.csv")) == 2


def test_batch_rejections(tmp_path):
    a = tmp_path / "a.csv"
    a.write_text("record_id,observation_grain\n001,trip\n")
    b = tmp_path / "b.csv"
    b.write_text("name\nvalue\n")
    for grain, paths in [("unspecified", [a]), ("monthly", [a]), ("trip", [a, b])]:
        with pytest.raises(SchemaConflictError):
            w.load_many(paths, grain)
    with pytest.raises(DatasetLoadError):
        w.load_many([tmp_path / "no.xls"], "trip")
