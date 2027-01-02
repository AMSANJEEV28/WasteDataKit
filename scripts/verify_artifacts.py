"""Check that the local delivery matches the source and the public example is intact."""

import hashlib
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from zipfile import ZipFile


def verify(directory: Path) -> None:
    """Verify hashes, payload membership and wheel installation without the source path."""
    (wheel,) = directory.glob("*.whl")
    (source,) = directory.glob("*.tar.gz")
    root = Path("src/wastedatakit")
    package_files = [p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    with ZipFile(wheel) as z:
        assert z.testzip() is None
        for p in package_files:
            assert p.read_bytes() == z.read(p.relative_to("src").as_posix()), p
    with tarfile.open(source, "r:gz") as tar:
        members = tar.getnames()
        for part in (
            "README.md",
            "CITATION.cff",
            "docs/api.md",
            "paper/paper.md",
            "paper/paper.bib",
            "paper/figures/anomaly.png",
            "paper/figures/coverage.png",
            "scripts/check_paper.py",
            "scripts/coverage_figure.py",
            "examples/instruments.yaml",
            "datasets/examples/instruments.csv",
            "docs/instruments.md",
            "docs/reporting-coverage.md",
            "benchmarks/instrument_study.py",
            "benchmarks/reporting_coverage.py",
            "benchmarks/results/reporting-coverage/summary.csv",
            "benchmarks/results/instruments/by_seed.csv",
            "paper/literature_review_notes.md",
            "paper/experimental_protocol.md",
            "paper/research_questions.md",
            "paper/publication_checklist.md",
            "examples/output/quality_report.pdf",
            "tests/regression/test_acceptance.py",
            "benchmarks/quick.yaml",
            "src/wastedatakit/app/main.py",
            "src/wastedatakit/populations.py",
            "tests/integration/test_populations.py",
            "datasets/public/india-state-tpd.csv",
        ):
            assert any(m.endswith("/" + part) for m in members), part
        assert not any("__pycache__" in name or "/.git/" in name for name in members)
    path = Path("examples/output")
    meta = json.loads((path / "manifest.json").read_text(encoding="utf8"))
    for name, digest in meta["files"].items():
        assert hashlib.sha256((path / name).read_bytes()).hexdigest() == digest, name
    assert len(list(Path("examples/notebooks").glob("*.ipynb"))) == 7
    for notebook in Path("examples/notebooks").glob("*.ipynb"):
        cells = json.loads(notebook.read_text(encoding="utf8"))["cells"]
        for c in cells:
            if c["cell_type"] == "code":
                assert c["execution_count"] is not None, notebook
                assert all(o["output_type"] != "error" for o in c["outputs"])
    # Check imports from a fresh extraction without network access or input files in cwd.
    with tempfile.TemporaryDirectory() as temp:
        with ZipFile(wheel) as z:
            z.extractall(temp)
        program = """import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import wastedatakit as w
assert Path(w.__file__).resolve().is_relative_to(Path.cwd())
r=w.clean(sys.argv[1],sys.argv[2])
assert r.summary()['flagged']==7 and len(r.validation_results.rules)==75
assert r.cleaned_data.record_id.iloc[0]=="001"
print('Wheel extraction',w.__version__,r.summary())"""
        subprocess.run(
            [
                sys.executable,
                "-I",
                "-c",
                program,
                str(Path("datasets/examples/acceptance.csv").resolve()),
                str(Path("examples/acceptance.yaml").resolve()),
            ],
            cwd=temp,
            check=True,
        )
    print("Source distribution, wheel, notebooks and evidence digests verified.")


if __name__ == "__main__":
    verify(Path("dist"))
