# Installation and deployment

Use Python 3.11 or later. The most extensively exercised environment here is Python 3.12 on Linux. Extract the repository and open a terminal in the directory containing `pyproject.toml`. Install dependencies online once. Processing, local figures and the interface work from installed files.

## Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
python -m pytest
wdk app
```

If activation is restricted, call `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\wdk.exe` directly. PDF rendering requires Pango and related libraries. Follow the [WeasyPrint platform instructions](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) for MSYS2, DLL paths and verification.

## Linux and macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
python -m pytest
wdk app
```

On Debian-based machines install `libpango-1.0-0 libpangoft2-1.0-0 fonts-noto-core` for PDF output. On macOS install Pango with Homebrew and ensure its libraries are discoverable. Install local fonts with Devanagari and Tamil coverage and inspect your PDF. Run `python -m weasyprint --info` to check the renderer. HTML is available without a native renderer.

## Smaller installations

| Install command from source | Use |
| --- | --- |
| `python -m pip install .` | Base API, CLI, statistical rules, XLSX, HTML |
| `python -m pip install ".[geo]"` | Local spatial joins and vector formats |
| `python -m pip install ".[ml]"` | Scikit-learn and SciPy |
| `python -m pip install ".[report,parquet]"` | Static charts, PDF and Parquet |
| `python -m pip install ".[app]"` | Streamlit, Plotly and analysis extras |
| `python -m pip install "dist/wastedatakit-0.1.1rc1-py3-none-any.whl[all]"` | Optional local wheel after running `python -m build` with development dependencies |

The package name is proposed. These commands reference local code. With a wheel alone, use `wdk app`. With the source tree, `python -m streamlit run app/main.py` also works.

## Operating the service

Open `http://127.0.0.1:8501` and stop the terminal process with Ctrl+C. Use `wdk app --port 8502` when the default is busy. For a shared NGO computer, isolate operating system accounts and working directories, prepare a virtual environment per installation and export each run before closing the session.

The repository includes a non-root container with a health check and ephemeral temporary storage. Use `docker compose up --build` from the repository root. The host binding is loopback. Use `docker compose down` to stop. This recipe awaits a Docker runtime test.

## Optional hosting

Build static documentation using `mkdocs build --strict`. Preview it with `mkdocs serve`. If authorised later, publish only `site/` to a documentation host such as GitHub Pages. Pages cannot execute the Python application.

A separately operated Streamlit server requires the Python dependencies, system libraries and a data handling policy. Use `app/main.py` as entry point and install `.[app]` from this repository. On [Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) configure the dependency and Debian package files before deployment. Hosted uploads leave the local computer. Use fictional inputs until access control, storage and deletion have been reviewed.

## Automated checks

The source ships with GitHub Actions workflows for supported Python versions on Linux, Windows and macOS. The manual **Container verification** workflow validates Compose, builds the image, waits for health, checks the process identity and exports a PDF from synthetic data. It has no publishing step. Check the [Actions history](https://github.com/AMSANJEEV28/WasteDataKit/actions) for hosted results. Use synthetic fixtures in public workflows.
