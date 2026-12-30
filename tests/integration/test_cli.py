import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import wastedatakit as w
from wastedatakit.cli import app
from wastedatakit.exceptions import OptionalDependencyError
from wastedatakit.utils import require

SOURCE = "datasets/examples/acceptance.csv"


def test_cli(tmp_path):
    runner = CliRunner()
    assert w.__version__ == runner.invoke(app, ["--version"]).output.strip()
    cfg = tmp_path / "config.yaml"
    assert runner.invoke(app, ["config", "init", "--output", str(cfg)]).exit_code == 0
    cfg.write_text("report:\n  include_charts: false\n  pdf: false\n")
    for key in ("profile", "validate", "quality", "anomalies"):
        r = runner.invoke(app, [key, SOURCE, "--json", "--config", str(cfg)])
        assert r.exit_code == 0, (r.output, r.exception)
        assert json.loads(r.stdout)
    assert runner.invoke(app, ["validate", SOURCE, "--fail-on-error"]).exit_code == 1
    assert runner.invoke(app, ["anomalies", SOURCE, "--method", "bad"]).exit_code == 2
    assert runner.invoke(app, ["profile", "missing.csv"]).exit_code == 2
    assert runner.invoke(app, ["--quiet", "quality", SOURCE]).output == ""
    dest = tmp_path / "run"
    cmd = ["clean", SOURCE, "--output", str(dest), "--config", str(cfg)]
    assert runner.invoke(app, cmd).exit_code == 0 and (dest / "manifest.json").exists()
    assert runner.invoke(app, cmd).exit_code == 3
    assert runner.invoke(app, [*cmd, "--force"]).exit_code == 0
    cmd[3] = str(tmp_path / "run.zip")
    assert runner.invoke(app, ["--verbose", *cmd]).exit_code == 0
    assert runner.invoke(app, ["clean", SOURCE, "--output", SOURCE]).exit_code == 3
    html = tmp_path / "report.html"
    assert (
        runner.invoke(
            app, ["report", SOURCE, "--output", str(html), "--config", str(cfg)]
        ).exit_code
        == 0
    )
    assert html.is_file()
    assert (
        runner.invoke(app, ["generate", "--rows", "20", "--output", str(tmp_path / "s")]).exit_code
        == 0
    )
    cfg.write_text("experiments: AB\nsizes: [50]\n")
    run = runner.invoke(app, ["benchmark", "--config", str(cfg), "--output", str(tmp_path / "b")])
    assert run.exit_code == 0, run.exception


def test_pipeline_builder():
    pipeline = (
        w.Pipeline(random_state=443)
        .standardize_columns()
        .normalize_text()
        .standardize_categories(column="waste_category", taxonomy="default")
        .convert_units(quantity="waste_quantity", unit="quantity_unit", target="kg")
        .validate_dates(dayfirst=True)
        .detect_duplicates(mode="semantic", action="flag")
        .handle_missing(strategy="flag")
        .detect_outliers(
            column="waste_quantity", method="iqr", group_by=["village_name", "waste_category"]
        )
        .validate_domain_rules()
        .calculate_quality()
    )
    r = pipeline.run(SOURCE)
    assert r.quality_score and r.anomalies.flagged.isna().all()
    assert pipeline.run(SOURCE).cleaned_data.equals(r.cleaned_data)
    assert r.run_metadata["seed"] == 443
    with pytest.raises(OptionalDependencyError):
        require("wdk_absent_extra", "geo")


def test_launch(monkeypatch):
    calls = []

    def start(command, env):
        calls.append(command)
        assert Path(command[4]).is_file() and "--browser.gatherUsageStats=false" in command
        return 0

    monkeypatch.setattr("subprocess.call", start)
    result = CliRunner().invoke(app, ["app", "--port", "8752"])
    assert result.exit_code == 0 and calls
