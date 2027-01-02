"""Render the same public samples as a portable site without a Python server."""

import json
import sys
from pathlib import Path

from study import HERE, LOGO, SAMPLES, analyse, exports, public_view


def build(target: Path) -> None:
    """Create new synthetic-only assets in an empty destination."""
    target.mkdir(parents=True, exist_ok=True)
    if any(target.iterdir()):
        raise FileExistsError("Build the public samples into an empty directory.")
    views = {}
    for sample in SAMPLES:
        result = analyse(sample)
        view = public_view(result, sample)
        view["files"] = {}
        for filename, content in exports(result).items():
            path = f"{sample}-{filename}"
            (target / path).write_bytes(content)
            view["files"][filename] = {"path": path}
        views[sample] = view
        print(sample, view["summary"], flush=True)
    (target / "runs.json").write_text(
        json.dumps(views, ensure_ascii=False, allow_nan=False, separators=(",", ":")),
        encoding="utf-8",
    )
    for name in ("index.html", "collection.svg", "standalone.js", "workspace.css", "workspace.js"):
        (target / name).write_bytes((HERE / name).read_bytes())
    (target / "logo.svg").write_text(LOGO, encoding="utf-8")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
