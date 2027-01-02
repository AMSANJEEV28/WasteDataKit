<img src="docs/assets/logo.svg" width="58" alt="WasteDataKit logo">

# WasteDataKit

**Transforming inconsistent waste management records into analysis-ready datasets.**

**[Try WasteDataKit on your phone](https://wastedatakit.streamlit.app/)** · Open the fictional trip register and choose **Try a correction**. You can compare the original and cleaned readings and download a PDF or ZIP. No login, installation or uploads are required.

The live Streamlit demo runs WasteDataKit on fixed examples. The [backup on ChatGPT Sites](https://wastedatakit.novelauk512.chatgpt.site) shows saved results. Use the [local application](docs/web.md#local-application) to process your own records.

WasteDataKit is an offline-first Python library, command-line tool and Streamlit application for researchers and practitioners working with solid waste records. Its development version is **0.2.0.dev3**. Install `wastedatakit` from this repository. The package is under evaluation and has no PyPI release.

[Quickstart](docs/quickstart.md) · [Local app](docs/web.md) · [Python API](docs/api.md) · [75 checks](docs/rules.md) · [Verification](DEVELOPMENT_STATUS.md) · [Limitations](KNOWN_LIMITATIONS.md)

![The local WasteDataKit workspace using fictional records](docs/assets/overview.png)

## Why this project exists

A field register reports 12 kg. A second sheet reports 12,000 g on the same trip. Standardising mass makes a comparison possible. Establishing whether the two entries represent a repeated record, a transfer or separate collections still requires context.

The project grew from the dissertation *AI–GIS Based Decision Support System for Sustainable Urban Waste Management* and planning questions in Ajitpur Gram Panchayat, Haridwar, Uttarakhand. The bundled example and geography are illustrative. They contain no asserted field measurements.

## Reproduce the paper

[Read the draft](paper/paper.md) · [Inspect the evidence](paper/publication_checklist.md) · [View the PDF builds and research checks](https://github.com/AMSANJEEV28/WasteDataKit/actions/workflows/paper.yml)

In a [study of Indian public records](docs/reporting-coverage.md), only 34 of 36 jurisdictions supplied a single numeric collection rate. Holding the numerator fixed, the ratio changes from 95.85% to 91.09% when generation in all 36 enters the denominator. The example shows why analysts need to report coverage alongside an indicator. The published government total has its own numerator.

To check the same indicator on your machine, run this from the checkout after installing the base library. The [walkthrough](docs/reporting-coverage.md) shows how to use your own table or the local interface.

```bash
wdk coverage datasets/public/india-state-tpd.csv --entity state --period financial_year --generated generated_tpd --outcome collected_tpd --unit tonne/day --json
```

After installation with the development extras, run `python scripts/check_paper.py --replay` from the repository root. This checks the paper and recomputes ten tables across four studies. The [dated instrument example](docs/instruments.md) also shows a failure mode. An outdated rule for the expected unit can generate thousands of false alarms in a simulation.

## Install locally

Use Python 3.11 or later. Clone the repository or extract the [source ZIP](https://github.com/AMSANJEEV28/WasteDataKit/archive/refs/heads/main.zip).

```bash
git clone https://github.com/AMSANJEEV28/WasteDataKit.git
cd WasteDataKit
```

From the directory containing `pyproject.toml`, create and activate a virtual environment. On Windows PowerShell use `python -m venv .venv` followed by `.\.venv\Scripts\Activate.ps1`. On Linux or macOS use `python3 -m venv .venv` followed by `source .venv/bin/activate`.

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[all,dev]"
wdk --version
wdk app
```

Open `http://127.0.0.1:8501`. Select **Explore a synthetic example** or upload `datasets/examples/acceptance.csv`. Stop the server with Ctrl+C. Other launch options are `python -m streamlit run app/main.py` or `docker compose up --build`. No remote service or API key is required.

For core functions use `python -m pip install .`. Extras include `geo`, `ml`, `parquet`, `report`, `app` and `all`. To build your own wheel and source distribution, run `python -m build` after installing the development dependencies. For PDF reports install Pango and fonts for the scripts you use. See the [platform instructions](docs/installation.md).

## Trace a collection

The first two observations of the ten-row fixture are shown here.

```csv
record_id,village,collection_date,waste_type,quantity,unit,trip_id
001,Ajitpur,12/01/2026,Plastic,12,kg,T001
002,ajitpur,12/01/2026,plastic waste,12000,g,T001
```

```python
import wastedatakit as wdk

data = wdk.load("datasets/examples/acceptance.csv")
result = wdk.clean(data, "examples/acceptance.yaml")
print(result.summary())
print(result.cleaned_data[["record_id", "quantity_kg"]].head(2))
assert result.restore().equals(data)
result.export_bundle("outputs/example.zip")
```

Actual output for the supplied policy follows.

```text
{'rows': 10, 'original_rows': 10, 'flagged': 7, 'issues': 7, 'quality_score': 97.81905025066119}
  record_id  quantity_kg
0       001         12.0
1       002         12.0
```

Both rows stay in the table. The workflow preserves the missing quantity, keeps −15 kg visible, suggests Plastic for Plstic and flags the impossible February date. The 98,000 kg review comes from an illustrative 5,000 kg bound in this policy. Its tiny group is insufficient for IQR screening. Two quintals become 200 kg. See the [executed report](examples/output/quality_report.pdf) and [rule evidence](examples/output/rule_results.csv).

The exploratory **Waste Data Quality Score** changes from 87.61 to 97.82, driven by standardisation. Only 55% of the configured weight is measurable. Seven rows still need review. Always inspect the findings, eligible denominators and retained population with the score.

## Command line

```bash
wdk --json profile datasets/examples/acceptance.csv
wdk validate datasets/examples/acceptance.csv --config examples/acceptance.yaml
wdk clean datasets/examples/acceptance.csv --config examples/acceptance.yaml --output outputs/review
wdk generate --rows 1000 --seed 42 --output outputs/simulation
wdk benchmark --config benchmarks/quick.yaml --output outputs/quick
```

See the [CLI guide](docs/cli.md) for JSON output, exit codes and overwrite controls. Keep a new output directory for every analysis.

## What the engine does

| Stage | Behaviour |
| --- | --- |
| Import and profile | CSV, TSV, XLSX, JSON, JSON Lines, Parquet, GeoJSON, GeoPackage, Shapefile and pandas or GeoPandas inputs. Quarantine malformed delimited rows on request. |
| Map and standardise | Resolve unambiguous headings, classify material in English, Hindi and Tamil, distinguish broad streams, preserve identifiers and require declared units and date conventions where needed. |
| Validate | Apply 75 contextual checks. Inspect skipped conditions, links, unit conflicts, inventory, capacity, household counts and geographic evidence. Register trusted Python extensions. |
| Estimate and screen | Flag-only defaults. Optional group estimates, bounded interpolation, IQR, Z, modified Z, MAD, thresholds, Isolation Forest, LOF, DBSCAN and ensemble votes. |
| Analyse spatial data | Validate declared CRS, test boundaries, inspect overlap and assign existing OPZ polygons. The synthetic demonstration includes eleven zones. |
| Derive and score | Use documented indicators and past-only series features. WDQS combines completeness, validity, consistency, declared-key uniqueness, standardisation and spatial validity over measured dimensions. |
| Review and export | Keep original snapshots, source IDs, resolved policy, audit, exclusions and decisions. Export protected spreadsheets, machine-readable tables, offline HTML, A4 PDF and a ZIP with file hashes. |

The [architecture](ARCHITECTURE.md) separates local readers, preprocessing, conditional validation and optional models from the user interfaces. `Pipeline` coordinates all stages and returns a `Result`. The Streamlit frontend and Typer CLI call the same code. Python examples and seven executed notebooks are under `examples/`. Build the [user manual](docs/index.md) with MkDocs.

## Checks against public records

The new [agency-record study](docs/public-data.md) includes 36 Indian state and union territory records from a parliamentary annexure and 1,000 NYC district-month observations. These sources have separate measurement definitions. The test preserves non-reports, keeps an annotated field unresolved and compares four forecast methods over the same held-out observations. The [frozen extracts and source notes](datasets/public/README.md) allow an offline replay.

```bash
python benchmarks/public_records.py --output outputs/agency-checks
```

In Cleaning Studio, use the reporting calendar for monthly or fiscal aggregates. Use `units.allowed_source_units` when the source register is constrained to specific units. Use the [issue tracker](https://github.com/AMSANJEEV28/WasteDataKit/issues) for reproducible problems. Share fictional examples and remove private records from logs and screenshots.

## Optional review of scale changes

A valid unit label can still be wrong. Use the [unit instructions](docs/units.md) to choose comparable records for retrospective review. For example, the following configuration compares observations within each village and standardised material. It requires at least eight other eligible readings. A scale flag requests a source check and never rewrites a measurement.

```yaml
units:
  scale_group_by: [village_name, waste_category_standardized]
  scale_minimum_peers: 8
  scale_factor: 1000
  scale_tolerance: 2
```

The [paired synthetic diagnostic](benchmarks/results/README.md) records false flags and missed errors. This option is off by default. Keep both the group and the reporting basis comparable. A genuine exceptional load can also produce a flag.

### Small registers and copied slips

The [eleven-row walkthrough and experimental results](docs/short-history.md) show when a flag survives removal of any one comparison event. The new option requires a declared event key. Copies remain visible but count only once. A borderline result is shown as unassessed. Both the original and short-history checks are optional.

```bash
wdk clean datasets/examples/short-history.csv --config examples/short-history.yaml --output outputs/slips
python benchmarks/short_history.py --output outputs/short-history
```

## Research use and verification

The [synthetic protocols](benchmarks/README.md) separate ground truth from detector inputs. The [results](benchmarks/results/) include a quick A–H run, a three-size and three-seed extended protocol, a separate unit-label study and timing runs up to 100,000 source rows. These results describe the simulator. The local test found failures under incorrect unit labels and no prediction MAE benefit for deterministic processing over the generic baseline in the small holdout.

```bash
python -m pytest
python -m pytest --cov=wastedatakit --cov-report=term-missing
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python scripts/reference.py
python scripts/check_docs.py
python scripts/run_notebooks.py --in-process
mkdocs build --strict
python -m build
```

Review [reproducibility](REPRODUCIBILITY.md), [known limitations](KNOWN_LIMITATIONS.md), [privacy](docs/privacy.md) and [development status](DEVELOPMENT_STATUS.md) before working with real records. Keep sensitive data out of version control. Please follow the [contribution guide](CONTRIBUTING.md) and [roadmap](ROADMAP.md).

## Attribution

**WasteDataKit: An Open-Source Python Toolkit for Standardisation, Validation and Preprocessing of Heterogeneous Solid Waste Management Data**  
A. M. Sanjeev · MIT [licence](LICENSE) · [Citation metadata](CITATION.cff) · [Authorship and development assistance](AUTHORS.md)

The [software paper](paper/paper.md) is a draft for author review. See the [literature review notes](paper/literature_review_notes.md), [research questions](paper/research_questions.md) and [experimental protocol](paper/experimental_protocol.md). The project has no assigned DOI or journal acceptance.
