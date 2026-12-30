# WasteDataKit 0.1.0 · Verification record

A. M. Sanjeev · Local development build · 28 December 2026

## Decision

The package is suitable for local evaluation with the supplied examples. This is a development build. Production adoption, external research validity and publication readiness require further evidence. No repository, package or manuscript has been published.

## Execution record

| Linux x86-64 | Collected | Passed | Failed | Skipped | How verified |
| --- | ---: | ---: | ---: | ---: | --- |
| Python 3.11.18 | 201 | 201 | 0 | 0 | 199 tests plus both new batch tests in a separate run |
| Python 3.12.16 | 201 | 201 | 0 | 0 | Complete rerun with coverage |
| Python 3.13.5 | 201 | 201 | 0 | 0 | Complete run with coverage |

There are 201 distinct tests. The two coverage measurements below come from separate runs of the same tests. Each fraction gives covered statements over total statements in that scope. The non-web column includes all package code outside `wastedatakit/app/`, including CLI, benchmarks and reporting.

| Python | Whole package | Non-web package | Streamlit modules |
| --- | ---: | ---: | ---: |
| 3.12.16 | 90.48% (3,752/4,147) | 94.76% (2,967/3,131) | 77.26% (785/1,016) |
| 3.13.5 | 90.48% (3,752/4,147) | 94.76% (2,967/3,131) | 77.26% (785/1,016) |

- An earlier concurrent Python 3.12 run recorded 200 passes and a 90-second Streamlit AppTest timeout building the report ZIP. The unchanged test passed on the full rerun. Slow machines may need longer for PDF exports. The scikit-learn 1.10 runs emitted one compatibility warning about the experimental import retained for older versions of IterativeImputer.
- `verification/` contains per-module coverage and selected installed dependency versions. A null version indicates an absent distribution. These observations cover the wheel checks and test environments. Each stored experimental protocol records its own environment.
- Installed the wheel outside the source tree on all three Python versions and ran API and CLI checks. Checked the app, geometry and PDF in the full installations. The additional core-only 3.13 environment processed the case without the optional extensions and documented the omitted PDF.
- Browser checks included the example, the ten-row CSV and two compatible extracts. The combined view retained 20 rows. Verified all 18 file digests in the downloaded ZIP against its manifest. Separate Streamlit tests exercised review, revalidation, generation, the full navigation and workspace reset.
- Executed 36 Python blocks in README and manual examples. Open `site/index.html` in the full project ZIP for a local copy of the manual. The source distribution includes Markdown and the MkDocs settings.

- **75 built-in validation rules** are registered. Each ID has a triggering observation and a separate absent-prerequisite test. Checks involving declared categories, inventories, reporting dates, costs and thresholds require the corresponding settings.
- The supplied ten-row acceptance case retained 10 of 10 records. It preserved 001 and both readings of trip T001. It converted 12,000 g to 12 kg and two quintals to 200 kg, retained the missing and negative amounts, kept Wet and Biodegradable distinct, proposed Plastic for Plstic and detected the invalid February date.
- The illustrative 5,000 kg limit flagged the 98,000 kg observation. This threshold is specific to the example. The small reference groups do not establish a robust statistical baseline.
- Observed completeness stayed at 69/70. WDQS changed from 87.61 to 97.82. Standardisation rose from 41/98 to 96/98 assessed exposures. Only completeness, validity and standardisation were measurable, together representing 55% of configured weight. **Seven observations still require review.**
- Ruff lint and formatting, mypy and the strict MkDocs build passed. The manual has 41 Markdown pages, including the generated API, feature, schema, policy, taxonomy, unit and rule references. Citation metadata was validated with cffconvert.
- All five Python scripts and seven notebooks were exercised. Notebook cells ran with in-process IPython and isolated namespaces. The sandbox blocked a separate Jupyter kernel's socket binding. Real notebook outputs are included.

## Module status

“Working” below means that the identified local workflow ran. It does not imply field validation or exhaustive interface coverage. Remaining differences from the full product specification are recorded in the limitations column and `KNOWN_LIMITATIONS.md`.

| Module | Implemented | Tested | Working | Limitations |
| --- | --- | --- | --- | --- |
| Dataset importer | Yes | Text, encoding, XLSX, JSON, Parquet, GIS, compatible batches | Yes | Batches accumulate in memory. One header row, no macro evaluation. |
| Column standardisation | Yes | Alias, fuzzy, collision and coalescing cases | Yes | Token and fuzzy proposals need confirmation. No learned matching model. |
| Waste taxonomy | Yes | English, Hindi, Tamil, subtypes and uncertainty | Yes | Finite project dictionary with no claim of regulatory compliance. |
| Unit conversion | Yes | Round trips, conflicts, mixed units, density | Yes | Explicit YAML factors. False yet plausible labels can mislead. No inferred container weights. |
| Missing data | Yes | Flags, estimation, ordered gaps, holdouts | Yes | Group and method safeguards can withhold estimates. No universal missingness mechanism. |
| Duplicate detection | Yes | Exact, key, semantic, blocked near and merge cases | Yes | Block cap and context requirements. Manual review remains necessary. |
| Domain validation | 75 IDs | Trigger and unavailable cases for every ID | Yes | Local thresholds and matching inventory boundaries must be declared. |
| Anomaly detection | Yes | IQR, Z, modified Z, MAD, thresholds, IF, LOF, DBSCAN and votes | Yes | Small or constant groups abstain. Scores are review evidence. |
| Geospatial validation | Yes | Eleven zones, CRS, topology, distance and edge cases | Yes | Existing polygons. No built-in routing or OPZ generation. |
| Feature engineering | Yes | Ratios, zero handling and temporal history | Yes | Review denominator scope, currency and row grain. Calendar features use UTC. |
| Quality assessment | Yes | Denominators, empty frames, estimates, weights and scenarios | Yes | Exploratory bands and weights await external calibration. |
| Reporting | Yes | HTML, A4 PDF, spreadsheets, manifests and ZIP | Yes | PDF requires native libraries and suitable fonts. Bundles can contain private data. |
| Synthetic generation | Yes | Seed replay, corruption events, clean relationships and geography | Yes | Two supported grains. Artificial profiles only. |
| Benchmarking | Yes | A–H quick, C–E sweep and F at six sizes | Yes | Larger protocol still open. One predictive model and time split. |
| CLI | Yes | Commands, JSON, exit codes and overwrite handling | Yes | Long runs are synchronous. Use new output locations. |
| Web application | Yes | 22 navigation views, decisions, synthetic load, browser upload and export | Yes | Current-session history. Some settings require YAML. No hosting or multi-user audit. |
| Documentation | Yes | Strict build and executable Python examples | Yes | Public Pages deployment is pending. |
| Packaging | Yes | Wheel, source distribution and isolated install checks | Yes | Namespace unconfirmed. Docker, Windows, macOS and remote workflows untested. |

## Measured synthetic experiments

The stored results are exploratory development evidence. Each run records configurations and environment details. See `benchmarks/README.md` for the matching rules and denominators. Performance on this simulator cannot be transferred directly to a real register.

| Experiment | Observed result | Interpretation |
| --- | --- | --- |
| A · Detection | 65 TP, 5 FP, 3 FN, 927 TN over 1,000 labelled event opportunities. Precision 0.9286, recall 0.9559, micro F1 0.9420, macro F1 0.8620. Five injected duplicate keys were identified. | Seed 42, 100 source observations, 10 event families. Includes harmless changes of representation and simulator-specific proxies. |
| B · Correction | 10/13 attempted quantity changes recovered the value. Three mislabelled quantities failed. Another 13 of 26 affected positions were unresolved. Material recovery was 14/22. | Quantity coverage 50%, recovery 38.46% and false correction rate 23.08% among attempted changes. |
| C · Anomalies | Mean modified-Z F1 was 0.8966 across the sweep. It flagged 30 of 50 valid exceptional appearances. IQR F1 was 0.7822, ensemble 0.7080 and Isolation Forest 0.4692. | Sizes 100 and 500, seeds 7 and 42, rates 1%, 3%, 5%, 10%, 20%. Repeated appearances are correlated. |
| D · Estimation | For the quick random mask of three known values, the mean baseline recovered all three with MAE 19.25 kg and RMSE 25.02 kg. | Use coverage and group results. Three hidden values are insufficient for choosing a method. |
| E · Sensitivity | With 500 records, seed 42 and spatial fields, default WDQS went from 99.86 at 1% to 97.44 at 20%. | The change is small. The default score remained high at the largest tested corruption setting. |
| F · Scale | 100,000 source rows plus 5,000 injected copies. Full default pipeline took 141.58 s, 741.63 rows/s and 482.62 MB traced peak. Separate CSV export took 17.29 s. | Linux x86-64, AMD EPYC 7763, nine logical CPUs visible. Traced Python allocations exclude native memory. Instrumented development run before final safeguards. |
| G · Prediction | Next-observation mass MAE was 13.963 kg minimal, 14.046 generic, 14.051 WDK, 16.931 WDK plus KNN and 17.567 clean reference. | Same 20 test positions and 60 training rows. No MAE improvement over the generic baseline in this small example. |
| H · Ablation | Full row-level review F1 0.8947. Disabling validation gave 0.5490. WDQS increased from 99.41 to 99.70 when validation was disabled. | Removing checks can make the reported score appear better while detecting fewer review cases. |

## Install and launch

Extract the source ZIP and enter the folder containing `pyproject.toml`. Use Python 3.11–3.13 for the tested range. Install Pango and fonts for PDF rendering. See `docs/installation.md` for platform guidance.

Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
wdk app
```

Linux and macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
wdk app
```

The wheel-only alternative is `python -m pip install "dist/wastedatakit-0.1.0-py3-none-any.whl[all]"`. Use `wdk app` and open `http://127.0.0.1:8501`. Repository users can also run `python -m streamlit run app/main.py`. The supplied container definition is started with `docker compose up --build` on a Docker host.

## Repeat verification

Use a development installation from the source root. Choose fresh output paths.

```bash
python -m pytest
python -m pytest --cov=wastedatakit --cov-report=term-missing --cov-report=json
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python scripts/reference.py
python scripts/check_docs.py
python scripts/run_notebooks.py --in-process
mkdocs build --strict
python -m build
python scripts/verify_artifacts.py
python scripts/verify_wheel_install.py
wdk --version
wdk clean datasets/examples/acceptance.csv --config examples/acceptance.yaml --output outputs/acceptance.zip
wdk benchmark --config benchmarks/quick.yaml --output outputs/quick
```

The wheel installation helper creates a temporary environment and downloads dependencies. Add `--all` for optional features. Separate local validation also exercises the installed application. A journal submission still needs public development, actual research use and human review. Consult `paper/publication_checklist.md`.
