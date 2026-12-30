"""Create a clean venv, install the local wheel and smoke-test without importing src."""

import argparse
import os
import subprocess
import tempfile
import venv
from pathlib import Path


def check(all_extras: bool) -> None:
    """Use pip in a temporary virtual environment. Installation may need internet access."""
    (wheel,) = Path("dist").glob("*.whl")
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
    source = Path("datasets/examples/acceptance.csv").resolve()
    policy = Path("examples/acceptance.yaml").resolve()
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        venv.create(root / "env", with_pip=True)
        bindir = root / "env" / ("Scripts" if os.name == "nt" else "bin")
        python = bindir / ("python.exe" if os.name == "nt" else "python")
        cli = bindir / ("wdk.exe" if os.name == "nt" else "wdk")

        def run(*args):
            subprocess.run(args, check=True, cwd=root, env=env)

        run(python, "-m", "pip", "install", str(wheel.resolve()) + ("[all]" if all_extras else ""))
        run(python, "-m", "pip", "check")
        run(cli, "--version")
        run(cli, "--json", "clean", source, "--config", policy, "--output", "test.zip")
        run(
            python,
            "-c",
            """import json,zipfile
import wastedatakit as w
from pathlib import Path
assert "site-packages" in w.__file__
assert (Path(w.__file__).parent/"app"/"main.py").is_file()
with zipfile.ZipFile("test.zip") as z:
    assert z.testzip() is None
    meta=json.loads(z.read("WasteDataKit_Output/run_metadata.json"))
    assert meta["output_rows"]==10 and meta["unresolved"]==7
    print("Verified installed version",meta["version"])
""",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="Include GIS, ML, app and reports.")
    check(parser.parse_args().all)
