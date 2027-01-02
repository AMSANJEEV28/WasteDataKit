# Verification record

## 0.2.0.dev3 · reporting population checks

| Local check | Observed result |
| --- | --- |
| Python 3.12.16 on Linux | 316 passed, 0 failed, 0 skipped in 204.15 seconds. Coverage was 4,358 of 4,762 statements (91.52%). |
| Population, application and conversion regressions | 20 passed on each of 3.11, 3.12 and 3.13. The 3.12 checks also ran again after expanding the missing marker list. |
| Outside the source checkout | Installed the wheel and reproduced 34 paired areas, 95.85% and 91.09% via the CLI. The ten-row acceptance fixture retained ten records with seven flags. |
| Research checks | The installed library agreed with the source-specific study on both outcomes. All ten reference tables matched under the documented tolerances. |
| Documentation and static checks | 42 executable blocks, strict MkDocs, CFF schema validation, Ruff and Mypy passed. The local manuscript resolved ten references and compiled to four pages. |

Run `python scripts/check_paper.py --replay` after installing the project with the ML extra. The installed API must reproduce the numbers of eligible areas and both denominator comparisons from the two public outcomes. The test suite includes property tests for ratios, abstentions, duplicate-key refusal, the CLI and switching outcomes in the local application. Use the [current validation jobs](https://github.com/AMSANJEEV28/WasteDataKit/actions/workflows/tests.yml) for exact revision-specific test counts.

## Hosted verification for 3a803e8

The [dev3 source](https://github.com/AMSANJEEV28/WasteDataKit/commit/3a803e86bc3344fcba2bccb02b53de9987fef491) passed all five workflows. Counts are per environment. Running the same cases on several platforms does not increase the distinct test count.

| Workflow | Observed evidence |
| --- | --- |
| [Validation](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53256386690) | 316 passed, 0 failed and 0 skipped on each of Windows, macOS and Ubuntu with Python 3.11, 3.12 and 3.13. Windows emitted an MSYS2 deprecation warning. |
| [Package](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53256386745) | Wheel and source archive verified. The hosted wheel matched every file in the local build. A separate install retained 10 example records and verified 19 file digests in the exported bundle. |
| [Documentation](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53256386668) | Strict manual, 42 Python blocks and seven notebooks executed in fresh kernels |
| [Docker](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53256386685) | Live health check, non-root application process, synthetic data and PDF export |
| [Manuscript and data](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53256386675) | Open Journals built four pages. The library matched both source outcomes. Four studies matched ten tables. The author, affiliation, figure, funding disclosure and reference list were visible in the rendered draft. |

The follow-up Windows workflow uses UCRT64 and verifies the Pango library location. The Python package and paper are unchanged. See the [current runs](https://github.com/AMSANJEEV28/WasteDataKit/actions/workflows/tests.yml) for verification after this infrastructure change.

## Hosted verification for a11bc91

The following results refer to the [exact dev2 source revision](https://github.com/AMSANJEEV28/WasteDataKit/commit/a11bc913fddd6906320f909c49f1306de4fcdc10). The links identify the evidence even after later development changes the default branch.

| Workflow | Result |
| --- | --- |
| [Validation](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53197592185) | All nine jobs passed, with 296 tests in each on Ubuntu, Windows and macOS under Python 3.11, 3.12 and 3.13 |
| [Build distributions](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53197592104) | Built the source and wheel, installed the wheel and ran an example outside the checkout |
| [Documentation](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53197592156) | Strict site build, 40 Python blocks and seven notebooks in separate Jupyter kernels passed |
| [Container](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53197592127) | Built and started Compose, reached Streamlit, checked the non-root user and PDF in the export bundle |
| [Paper and research](https://github.com/AMSANJEEV28/WasteDataKit/actions/runs/53197592112) | Four studies reproduced ten tables. Open Journals compiled a four-page article preview. The standard draft watermark and placeholder publication metadata are supplied by the renderer. |

The dev2 run emitted warnings for older GitHub action runtimes and a future Linux font subsetting dependency. The working revision updates the actions and installs that library explicitly.

## 0.2.0.dev2 · 2 January 2027

| Local check | Observed result |
| --- | --- |
| Python 3.12.16 on Linux, package and app | 296 passed, 0 failed, 0 skipped. 4,216 of 4,619 statements (91.28%). |
| New instrument and research tests on Linux | 29 passed on 3.11.18 and 29 on 3.13.5, also included in the full 3.12 run |
| Documentation and notebooks | 40 Python examples passed. Seven notebooks ran in IPython. Local kernel sockets were unavailable. |
| Manuscript and experiments | 10 citations resolved in the local rendering. Four studies matched ten saved result tables. |
| Citation metadata | CFF 1.2.0 schema validation passed. |

See the [development log](DEVELOPMENT_STATUS.md) and [hosted checks](https://github.com/AMSANJEEV28/WasteDataKit/actions). These test results do not measure field accuracy, confirm authorship or establish editorial eligibility.

---

# WasteDataKit 0.1.1rc1 · Verification record

A. M. Sanjeev · Private evaluation · 29 December 2026

This is a historical record of the local build before the source was shared on GitHub. Check [GitHub Actions](https://github.com/AMSANJEEV28/WasteDataKit/actions) separately for current runs.

## Decision at the time of testing

This candidate supports local evaluation. It has no public release, hosted repository, registered package or journal submission. Independent error labels, native testing beyond Linux and several advanced workflows remain open. See `IMPLEMENTATION_CHECKLIST.md` and `KNOWN_LIMITATIONS.md` in the archive.

## Execution record

The same 231 tests ran on each Linux x86-64 interpreter. Counts below refer to full test runs. Installed-wheel smoke checks are additional.

| Interpreter | Collected | Passed | Failed | Skipped | Time in seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Python 3.11.18 | 231 | 231 | 0 | 0 | 141.80 |
| Python 3.12.16 with coverage | 231 | 231 | 0 | 0 | 288.71 |
| Python 3.13.5 | 231 | 231 | 0 | 0 | 134.43 |

The coverage run on Python 3.12.16 recorded the following statement counts. The non-web group includes the CLI, research runner and reporting.

| Whole package | Outside the web app | Streamlit modules |
| --- | --- | --- |
| 90.58% (3,932/4,341) | 94.97% (3,133/3,299) | 76.68% (799/1,042) |

- `verification/` includes terminal summaries, per-module coverage, a historical baseline and selected installation versions. Null means a distribution was absent. Run protocols identify the versions used in experiments.
- Installed the wheel and ran the CLI and API outside the source tree on all three versions. The three full installations passed PDF, GIS and Streamlit checks. The separate core-only 3.13.5 installation exported without a PDF and recorded the omission. File digests were verified in all four ZIPs. An initial smoke-check expectation overlooked eight exact duplicate flags on eight identical inputs. The corrected check verifies those eight and the separate scale finding.
- A Chromium session exercised the candidate's upload and download flow. A pair of compatible extracts retained 20 records and the downloaded ZIP matched all 18 manifest hashes. Streamlit tests across all 22 views ran again after the optional scale check was added. Browser testing did not cover every control.
- Ruff lint and formatting, mypy, the strict documentation build and citation validation were checked locally. The installed-package tests include resource loading. The private ZIP includes `site/index.html` with the 42-page manual. The source distribution includes the Markdown and MkDocs settings.
- The README and manual had 38 executable Python examples checked. All five example scripts and seven notebooks ran. Notebook execution used isolated IPython namespaces in-process because independent Jupyter kernel sockets were unavailable.
- Compose v5.6.0 parsed the loopback-only configuration. The Docker service was inaccessible. Native macOS, Windows, hosted Actions and deployment remain unverified.

## Acceptance and rule checks

- **75 built-in validation rules** are registered. Each ID has a triggering observation and a separate absent-prerequisite test. Checks involving declared categories, inventories, reporting dates, costs and thresholds require the corresponding settings.
- The supplied ten-row acceptance case retained 10 of 10 records. It preserved 001 and both readings of trip T001. It converted 12,000 g to 12 kg and two quintals to 200 kg, retained the missing and negative amounts, kept Wet and Biodegradable distinct, proposed Plastic for Plstic and detected the invalid February date.
- The illustrative 5,000 kg limit flagged the 98,000 kg observation. This threshold is specific to the example. The small reference groups do not establish a robust statistical baseline.
- Observed completeness stayed at 69/70. WDQS changed from 87.61 to 97.82. Standardisation rose from 41/98 to 96/98 assessed exposures. Only completeness, validity and standardisation were measurable, together representing 55% of configured weight. **Seven observations still require review.**

- The optional `UNIT-SCALE` advisory is separate from the 75 numbered rules. It compares a positive mass with the median of other eligible peers, abstains on insufficient support and changes no observations or WDQS points.

## Module status

“Working” below means that the identified local workflow ran. It does not imply field validation or exhaustive interface coverage. Remaining differences from the full product specification are recorded in the limitations column and `KNOWN_LIMITATIONS.md`.

| Module | Implemented | Tested | Working | Limitations |
| --- | --- | --- | --- | --- |
| Dataset importer | Yes | Text, encoding, XLSX, JSON, Parquet, GIS, compatible batches | Yes | Batches accumulate in memory. One header row, no macro evaluation. |
| Column standardisation | Yes | Alias, fuzzy, collision and coalescing cases | Yes | Token and fuzzy proposals need confirmation. No learned matching model. |
| Waste taxonomy | Yes | English, Hindi, Tamil, subtypes and uncertainty | Yes | Finite project dictionary with no claim of regulatory compliance. |
| Unit conversion | Yes | Round trips, conflicts, compound values, allowed units, density, peer review | Yes | Explicit YAML factors. False yet plausible labels can mislead. No inferred container weights. |
| Missing data | Yes | Flags, estimation, ordered gaps, holdouts | Yes | Group and method safeguards can withhold estimates. No universal missingness mechanism. |
| Duplicate detection | Yes | Exact, key, semantic, blocked near and merge cases | Yes | Block cap and context requirements. Manual review remains necessary. |
| Domain validation | 75 IDs | Trigger and unavailable cases for every ID | Yes | Local thresholds and matching inventory boundaries must be declared. |
| Anomaly detection | Yes | IQR, Z, modified Z, MAD, thresholds, IF, LOF, DBSCAN and votes | Yes | Small or constant groups abstain. Scores are review evidence. |
| Geospatial validation | Yes | Eleven zones, CRS, topology, distance and edge cases | Yes | Existing polygons. No built-in routing or OPZ generation. |
| Feature engineering | Yes | Ratios, zero handling, fiscal periods and temporal history | Yes | Review denominator scope, currency and row grain. Calendar features use UTC. |
| Quality assessment | Yes | Denominators, empty frames, estimates, weights and scenarios | Yes | Exploratory bands and weights await external calibration. |
| Reporting | Yes | HTML, A4 PDF, spreadsheets, manifests and ZIP | Yes | PDF requires native libraries and suitable fonts. Bundles can contain private data. |
| Synthetic generation | Yes | Seed replay, corruption events, clean relationships and geography | Yes | Two supported grains. Artificial profiles only. |
| Benchmarking | Yes | A–H, extended runs, paired unit and public studies | Yes | Field error labels and external validity remain open. |
| CLI | Yes | Commands, JSON, exit codes and overwrite handling | Yes | Long runs are synchronous. Use new output locations. |
| Web application | Yes | 22 navigation views, decisions, synthetic load, browser upload and export | Yes | Current-session history. Some settings require YAML. No hosting or multi-user audit. |
| Documentation | Yes | Strict build and executable Python examples | Yes | Local manual only. Hosting requires authorisation. |
| Packaging | Yes | Wheel, source distribution and isolated install checks | Yes | Namespace unconfirmed. Live Docker, Windows, macOS and remote workflows untested. |

## Public agency records · 0.1.1rc1

The Indian 2021–22 study covers 36 states and union territories. Of 108 rates, 105 matched an independent unit conversion. Two unreported values and one compound entry stayed unresolved. All 1,000 New York City rows were retained in the data check. The forecast panel contained 944 observations from 16 complete months. At three origins across five held-out boroughs, the 177 matched forecasts gave pooled mean absolute errors of 138.41 reported tons for Ridge using history and 145.78 for persistence. The model beat persistence on only 7 of the 15 splits. These comparisons cannot isolate the effect of cleaning.

The rate file and both synthetic unit-review tables reproduced byte for byte. Repeated forecast values agreed within an absolute tolerance of 10⁻⁹ reported tons. See `datasets/public/README.md` and `docs/public-data.md` for sources and methods. These registers supply no independently adjudicated error labels.

## Extended baseline

The 0.1.0 execution in `extended/` used 500, 1,000 and 5,000 source records, seeds 7, 42 and 101, and rates of 1%, 3%, 5%, 10% and 20% where applicable. The 8,052 rows in the raw results include overlapping summaries, not 8,052 independent replications. Scale experiment F was measured separately at six sizes.

| Experiment | What the measurements show |
| --- | --- |
| A | Pooled field-event TP 12,546, FP 887, FN 714 and TN 180,853 over 195,000 opportunities. Precision 0.9340, recall 0.9462, F1 0.9400. Mean defined-type macro F1 across nine runs was 0.8595. All 585 incorrect unit labels were missed. |
| B | Of 4,937 altered quantity positions, 1,835 were recovered, 586 incorrectly changed and 2,516 unresolved. These positions can carry multiple corruptions. |
| C | Modified-Z mean F1 was 0.8891 across the grid. It flagged 542 of 775 appearances of valid exceptional events. Ensemble mean F1 was 0.8309. |
| D | Mean imputation covered every held-out position. Its unweighted mean of overall MAEs was 52.04 kg. Group median averaged 35.77 kg where defined, with a mean recovery coverage of 72.83%. Different denominators prevent a simple accuracy ranking. |
| E | Default mean WDQS with spatial data changed from 99.87 to 97.46 across the smallest and largest rate parameters. No increases were observed within the 18 size, seed and spatial combinations. |
| G | Mean test MAE over nine runs was 17.63 kg with minimal parsing, 17.64 generic, 16.61 deterministic WDK, 16.34 WDK with KNN and 16.50 on clean predictors. This direction differs from the original small smoke run. |
| H | Mean row-review F1 was 0.9013 with all steps and 0.5542 without validation. Removing duplicate checks alone did not move this particular row-level result. |

## Post hoc label review

The 0.1.1rc1 script compares matching input positions across three policies. The new seeds, 733 and 1409, were run separately from the development seeds. Results are under `unit-review/`. Two new seeds represent additional simulation, not external validation.

| Set | Method | TP | FP | FN | Assessed / positions |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | Supported unit check | 0 | 0 | 585 | 17,550 / 19,500 |
| Development | Declare kg only | 528 | 1,893 | 57 | 17,550 / 19,500 |
| Development | Peer median | 462 | 0 | 123 | 15,516 / 19,500 |
| Additional | Supported unit check | 0 | 0 | 390 | 11,700 / 13,000 |
| Additional | Declare kg only | 354 | 1,264 | 36 | 11,700 / 13,000 |
| Additional | Peer median | 291 | 2 | 99 | 10,384 / 13,000 |

Ordinary conversion accepts valid unit names. A kg-only policy creates substantial false review work in a source accepting grams. Retrospective peer review abstains on sparse or unresolved groups. Never assume an exceptional reading has the wrong unit.

The separate `public/` evaluation uses observed agency figures. See the external data study in `docs/public-data.md`.

## Historical development measurements · 0.1.0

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

The wheel-only alternative is `python -m pip install "dist/wastedatakit-0.1.1rc1-py3-none-any.whl[all]"`. Use `wdk app` and open `http://127.0.0.1:8501`. Repository users can also run `python -m streamlit run app/main.py`. The supplied container definition is started with `docker compose up --build` on a Docker host.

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
python benchmarks/public_records.py --output outputs/public-study
python benchmarks/unit_review.py --output outputs/unit-study
python benchmarks/run_benchmarks.py --config benchmarks/protocol.yaml --output outputs/extended
```

The wheel installation helper creates a temporary environment and downloads dependencies. Add `--all` for optional features. Separate local validation also exercises the installed application. A journal submission still needs public development, actual research use and human review. Consult `paper/publication_checklist.md`.
