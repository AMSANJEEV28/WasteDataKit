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

For a 64-bit Windows installation using the [MSYS2 UCRT64 environment](https://www.msys2.org/docs/environments/), install [Pango for UCRT64](https://packages.msys2.org/package/mingw-w64-ucrt-x86_64-pango) in that shell.

```bash
pacman -S mingw-w64-ucrt-x86_64-pango
```

Then set the DLL directory in the PowerShell session used to run WasteDataKit. Adjust the folder if MSYS2 is installed outside its default location. Check that the renderer sees Pango before generating a report.

```powershell
$env:WEASYPRINT_DLL_DIRECTORIES = 'C:\msys64\ucrt64\bin'
python -m weasyprint --info
```

## Linux and macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
python -m pytest
wdk app
```

On Debian-based machines install `libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-noto-core` for PDF output. On macOS install Pango with Homebrew and ensure its libraries are discoverable. Install local fonts with Devanagari and Tamil coverage and inspect your PDF. Run `python -m weasyprint --info` to check the renderer. HTML is available without a native renderer.

## Smaller installations

| Install command from source | Use |
| --- | --- |
| `python -m pip install .` | Base API, CLI, statistical rules, XLSX, HTML |
| `python -m pip install ".[geo]"` | Local spatial joins and vector formats |
| `python -m pip install ".[ml]"` | Scikit-learn and SciPy |
| `python -m pip install ".[report,parquet]"` | Static charts, PDF and Parquet |
| `python -m pip install ".[app]"` | Streamlit, Plotly and analysis extras |
| `python -m pip install "dist/wastedatakit-0.2.0.dev3-py3-none-any.whl[all]"` | Optional local wheel after running `python -m build` with development dependencies |

The package name is proposed. These commands reference local code. With a wheel alone, use `wdk app`. With the source tree, `python -m streamlit run app/main.py` also works.

## Operating the service

Open `http://127.0.0.1:8501` and stop the terminal process with Ctrl+C. Use `wdk app --port 8502` when the default is busy. For a shared NGO computer, isolate operating system accounts and working directories, prepare a virtual environment per installation and export each run before closing the session.

The repository includes a non-root container with a health check and ephemeral temporary storage. Use `docker compose up --build` from the repository root. The host binding is loopback. Use `docker compose down` to stop. Check the Container verification run for your revision before deployment.

## Optional hosting

Build static documentation using `mkdocs build --strict`. Preview it with `mkdocs serve`. If authorised later, publish only `site/` to a documentation host such as GitHub Pages. Pages cannot execute the Python application.

### Sample workspace

The [live Streamlit demo](https://wastedatakit.streamlit.app/) runs the package on fictional registers. The [portable version](https://wastedatakit.novelauk512.chatgpt.site) displays saved runs. To run the Streamlit demo locally, install the PDF system libraries above, then run these commands from the repository root in a fresh Python 3.12 environment.

```bash
python -m pip install -r demo/requirements.txt
python -m streamlit run demo/streamlit_app.py --server.address 127.0.0.1
```

For [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), choose repository `AMSANJEEV28/WasteDataKit`, branch `main` and entry point `demo/streamlit_app.py`. Select Python 3.12 under **Advanced settings**. The examples need no secrets. [Python dependencies](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) are in `demo/requirements.txt`. Debian packages are in the root `packages.txt`. The example has a separate configuration in `demo/.streamlit/config.toml`. Keep `app/main.py` local for private records.

To rebuild the portable version, run the commands below from the same environment. Choose a new or empty output directory. Open `http://127.0.0.1:8080` and stop the preview with Ctrl+C.

```bash
python demo/build.py outputs/sample-site
python -m http.server 8080 --bind 127.0.0.1 --directory outputs/sample-site
```

The build processes the ten-row fixture, a copy with one simulated review decision, and a seeded synthetic village register. Each view and its files share a run ID. New builds have new run IDs and timestamps. Only the contents of the generated directory belong on a static host. The [sample guide](web.md#public-sample-workspace) explains what to check.

## Automated checks

The source ships with GitHub Actions workflows for supported Python versions on Linux, Windows and macOS. The **Container verification** workflow runs on changes to the Dockerfile, Compose file or workflow, and can also be started manually. It validates Compose, builds the image, waits for health, checks the process identity and exports a PDF from synthetic data. It has no publishing step. Check the [Actions history](https://github.com/AMSANJEEV28/WasteDataKit/actions) for hosted results. Use synthetic fixtures in public workflows.
