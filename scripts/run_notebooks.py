"""Execute only the seven trusted project examples. Review changes before running."""

import argparse
import base64
import io
from pathlib import Path

import nbformat
from nbclient import NotebookClient


def local_cells(book):
    """Run in a fresh IPython namespace on hosts that disallow ZMQ sockets."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from IPython.core.interactiveshell import InteractiveShell
    from IPython.utils.capture import capture_output

    shell = InteractiveShell.instance()
    shell.reset(new_session=True)
    for cell in book.cells:
        if cell.cell_type != "code":
            continue
        cell.outputs = []
        with capture_output() as capture:
            result = shell.run_cell(cell.source, store_history=True)
        result.raise_error()
        cell.execution_count = result.execution_count
        if capture.stdout:
            cell.outputs.append(
                nbformat.v4.new_output("stream", name="stdout", text=capture.stdout)
            )
        if capture.stderr:
            cell.outputs.append(
                nbformat.v4.new_output("stream", name="stderr", text=capture.stderr)
            )
        for number in plt.get_fignums():
            image = io.BytesIO()
            plt.figure(number).savefig(image, format="png", bbox_inches="tight")
            cell.outputs.append(
                nbformat.v4.new_output(
                    "display_data", data={"image/png": base64.b64encode(image.getvalue()).decode()}
                )
            )
            plt.close(number)
    book.metadata["wdk_execution"] = "In-process IPython, isolated namespace per notebook"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--in-process", action="store_true")
    args = parser.parse_args()
    for path in sorted(Path("examples/notebooks").glob("*.ipynb")):
        print(path, flush=True)
        book = nbformat.read(path, as_version=4)
        if args.in_process:
            local_cells(book)
        else:
            NotebookClient(
                book,
                kernel_name="python3",
                timeout=180,
                resources={"metadata": {"path": str(path.parent.resolve())}},
            ).execute()
            book.metadata["wdk_execution"] = "Jupyter kernel"
        nbformat.validate(book)
        nbformat.write(book, path)
