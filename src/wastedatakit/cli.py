"""Typer entry point using the same run policies as the library."""

import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import typer
from rich.console import Console

from ._version import __version__
from .batch import load_many
from .benchmarks import run_benchmarks
from .config import METHODS, Config
from .exceptions import ExportError, OptionalDependencyError, WasteDataKitError
from .io import load, profile
from .pipeline import Pipeline
from .populations import reporting_coverage
from .synthetic import generate_synthetic
from .utils import dump, read_yaml, require

app = typer.Typer(
    help="Prepare and validate solid waste records offline.",
    no_args_is_help=True,
    pretty_exceptions_enable=False,
)
config_app = typer.Typer(help="Create a reusable policy file.")
app.add_typer(config_app, name="config")
console = Console(stderr=True)


def _version(value: bool):
    if value:
        typer.echo(__version__)
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", callback=_version, is_eager=True),
    quiet: bool = typer.Option(False, "--quiet", "-q"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
    json: bool = typer.Option(False, "--json"),
):
    ctx.obj = dict(quiet=quiet, verbose=verbose, json=json)


@contextmanager
def _run(ctx, as_json=False):
    opt = ctx.obj
    machine = as_json or opt["json"]

    def emit(x):
        if machine:
            typer.echo(dump(x))
        elif not opt["quiet"]:
            Console().print(x, markup=False)

    try:
        if opt["verbose"]:
            console.print(f"wdk {__version__} • {ctx.command.name}")
        if console.is_terminal and not machine and not opt["quiet"]:
            with console.status("Processing local records…"):
                yield emit
        else:
            yield emit
    except (WasteDataKitError, ValueError, OSError, KeyError) as e:
        code = (
            4
            if isinstance(e, OptionalDependencyError)
            else 3
            if isinstance(e, (ExportError, OSError))
            else 2
        )
        typer.echo(
            dump({"error": str(e), "code": code}) if machine else f"WDK error • {e}", err=True
        )
        raise typer.Exit(code) from e


def _confirm(path, force):
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        if not force and (
            not sys.stdin.isatty() or not typer.confirm(f"Replace previous outputs at {path}?")
        ):
            raise ExportError("Use a new output location or --force.")
        return True
    return False


@app.command("profile")
def inspect_file(ctx: typer.Context, file: Path, config: Path | None = None, json: bool = False):
    """Inspect fields, missingness and ranges."""
    with _run(ctx, json) as emit:
        c = Config.resolve(config)
        d = load(file, **c.input.model_dump())
        emit(profile(d, c.general.markers))


@app.command("coverage")
def coverage(
    ctx: typer.Context,
    file: Path,
    entity: str = typer.Option(..., help="Unique reporting entity within each period."),
    period: str = typer.Option(..., help="Column naming the reporting period."),
    generated: str = typer.Option(..., help="Generation column."),
    outcome: str = typer.Option(..., help="One outcome such as collection or processing."),
    unit: str = typer.Option(
        ..., help="Common basis: kg/day, tonne/day, kg/period or tonne/period."
    ),
    config: Path | None = None,
    json: bool = False,
    show_rows: bool = typer.Option(False, help="Include raw rows. Use only in trusted storage."),
):
    """Compare reporting populations in a wide source table, separately by period."""
    with _run(ctx, json) as emit:
        policy = Config.resolve(config)
        table = load(file, **policy.input.model_dump())
        summary, ledger = reporting_coverage(
            table,
            entity=entity,
            period=period,
            generated=generated,
            outcome=outcome,
            unit=unit,
            general=policy.general,
        )
        emit({"summary": summary, **({"ledger": ledger} if show_rows else {})})


@app.command("validate")
def check(
    ctx: typer.Context,
    file: Path,
    config: Path | None = None,
    json: bool = False,
    fail_on_error: bool = False,
):
    """Show findings and rule outcomes. Use --fail-on-error for CI."""
    with _run(ctx, json) as emit:
        validation = Pipeline(config).run(file).validation_results
        emit({**validation.summary(), "issues_table": validation.issues})
        if fail_on_error and (
            validation.issues.severity.isin(["critical", "error"]).any()
            or validation.rules.status.eq("evaluation error").any()
        ):
            raise typer.Exit(1)


@app.command()
def clean(
    ctx: typer.Context,
    file: Path,
    output: Path = Path("outputs"),
    config: Path | None = None,
    seed: int | None = None,
    json: bool = False,
    force: bool = False,
    bundle: bool = False,
    raw: bool = False,
    append_file: list[Path] | None = typer.Option(
        None,
        help="Additional same-schema delimited extract. Requires a common grain in the policy.",
    ),
):
    """Clean, audit and export to an empty directory or ZIP."""
    with _run(ctx, json) as emit:
        if file.resolve() == output.resolve():
            raise ExportError("Output cannot replace your source.")
        replace = _confirm(output, force)
        pipeline = Pipeline(config, random_state=seed)
        if append_file:
            batch = load_many(
                [file, *append_file],
                pipeline.config.general.observation_grain,
                **pipeline.config.input.model_dump(),
            )
            r = pipeline.run(batch)
        else:
            r = pipeline.run(file)
        if bundle or output.suffix == ".zip":
            r.export_bundle(output, overwrite=replace, raw=raw)
        else:
            r.export(output, overwrite=replace, raw=raw)
        emit({**r.summary(), "output": str(output), "skips": r.run_metadata["skips"]})


@app.command()
def quality(ctx: typer.Context, file: Path, config: Path | None = None, json: bool = False):
    """Compare measured dimensions before and after processing."""
    with _run(ctx, json) as emit:
        emit(Pipeline(config).run(file).compare())


@app.command()
def anomalies(
    ctx: typer.Context,
    file: Path,
    method: str = "iqr",
    column: str = "waste_quantity",
    config: Path | None = None,
    json: bool = False,
):
    """Screen a numerical column and list assessments."""
    with _run(ctx, json) as emit:
        if method not in METHODS:
            raise ValueError(f"Choose from {METHODS}")
        emit(
            Pipeline(config)
            .detect_outliers(method=method, column=column)
            .run(file)
            .anomalies.to_dict("records")
        )


@app.command()
def generate(
    ctx: typer.Context,
    rows: int = 1000,
    seed: int = 42,
    output: Path = Path("synthetic"),
    villages: int = 10,
    json: bool = False,
    force: bool = False,
):
    """Generate fictional source tables and a separate error ledger."""
    with _run(ctx, json) as emit:
        s = generate_synthetic(rows, villages, seed)
        s.export(output, overwrite=_confirm(output, force))
        emit(dict(output=str(output), generated=len(s.clean), injected=len(s.ground_truth)))


@app.command()
def benchmark(
    ctx: typer.Context,
    config: Path | None = None,
    output: Path = Path("benchmark-output"),
    json: bool = False,
):
    """Execute named synthetic experiments into a fresh directory."""
    with _run(ctx, json) as emit:
        opts = read_yaml(config) if config else {}
        if set(opts) - {"sizes", "seeds", "experiments", "rates", "methods"}:
            raise ValueError("Unknown benchmark option.")
        frame = run_benchmarks(**opts, output=output)
        emit(dict(output=str(output), records=frame.groupby("experiment").size().to_dict()))


@app.command()
def report(
    ctx: typer.Context,
    file: Path,
    format: str = "html",
    output: Path | None = None,
    config: Path | None = None,
    force: bool = False,
    json: bool = False,
):
    """Write an offline HTML or A4 PDF report."""
    with _run(ctx, json) as emit:
        dest = output or Path("quality_report." + format)
        if format not in {"pdf", "html"} or dest.resolve() == file.resolve():
            raise ValueError("Choose a distinct HTML or PDF output.")
        emit(str(Pipeline(config).run(file).export_report(dest, overwrite=_confirm(dest, force))))


@config_app.command("init")
def init(ctx: typer.Context, output: Path = Path("config.yaml"), force: bool = False):
    """Write the resolved package defaults."""
    with _run(ctx) as emit:
        _confirm(output, force)
        output.parent.mkdir(exist_ok=True, parents=True)
        output.write_text(Config().yaml(), encoding="utf8")
        emit(str(output))


@app.command("app")
def launch(ctx: typer.Context, port: int = typer.Option(8501, min=1, max=65535)):
    """Start the local Streamlit workspace on loopback."""
    with _run(ctx):
        require("streamlit", "app")
        main = Path(__file__).parent / "app" / "main.py"
        code = subprocess.call(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(main),
                "--server.address=127.0.0.1",
                f"--server.port={port}",
                "--browser.gatherUsageStats=false",
            ],
            env={**os.environ, "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false"},
        )
        if code:
            raise typer.Exit(code)
