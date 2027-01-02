# Architecture and extension guide

The wheel contains the Python package, versioned resources, report templates and Streamlit implementation. Repository-level examples, notebooks, tests, manuscript and documentation are available in the source distribution and project archive.

| Component | Contract |
| --- | --- |
| `io.py` | Read local tables, preserve source metadata in DataFrame attributes and profile without permanent type inference. Export protected spreadsheets. |
| `config.py` | Merge typed section defaults, YAML and overrides. Validate before executing. |
| `preprocessing/` | Resolve column labels, status markers, taxonomy, dimensions, numbers, dates and candidate links. |
| `validation/` | Build an eligibility mask per condition. Reduce failures and retain skipped outcomes beside row issues. |
| `geo.py`, `features.py` | Perform declared spatial joins and row-level ratios or lagged series. |
| `missing.py`, `anomaly.py` | Fit group statistics, optional scikit-learn estimators and contextual screens. |
| `quality.py` | Count eligible checks and compute weighted dimensions with sensitivity scenarios. |
| `pipeline.py`, `result.py`, `provenance.py` | Coordinate execution, source restoration, decisions and event history. |
| `reporting/`, `privacy.py` | Render local evidence, ZIP manifests and controlled separate table reductions. |
| `synthetic.py`, `benchmarks.py` | Generate fictional observations and keep truth isolated from preprocessing. |
| `app/`, `cli.py` | Collect settings, display results and call the same Python functions. |

## Execution model

A pipeline builder updates its validated policy. Calls enable or tune stages. Order is fixed by the engine. A run reloads or copies the table, assigns positional IDs after resolving source headers, applies reviewed source decisions, prepares deterministic readings and obtains spatial and duplicate evidence. Initial rules and quality use this interpreted population. Decisions trigger a pre-decision baseline. Exclusions and imputation are explicit, followed by revalidation. Optional anomaly flags and features are attached before the final review list and score are produced.

The Result keeps the original separately from the processed frame. Cell updates record before and after values. Derived columns and schema changes also have stage or column events. Run metadata stores hashes, timing, environment and skips. A Python extension must be shipped independently of the serialised policy.

## Extension points

Add material aliases in project YAML. Add a new material in a versioned taxonomy and test ambiguous names across languages. For a domain rule, subclass `Rule`, return an aligned `RuleResult` and register the instance. For a built-in rule keep catalogue order and number aligned with the engine, test both eligible and ineligible data and regenerate the reference. Add ratios to `features.RATIOS` only with an explicit unit and defensible denominator. Use a separate GIS package for zone generation.

The Streamlit entry point bootstraps a per-session temporary directory and uses the session state proxy. Preview results remain separate until confirmed. Confirmation replaces dependent outputs, invalidates prepared downloads and appends a run summary. Reset clears the session. No shared cache holds uploaded frames.

Optional imports are resolved at use time. Pure table workflows avoid GIS, ML, Streamlit and PDF imports. Error messages direct the caller to the appropriate extra. The interface remains local by default.

## Optional unit scale review

After conversion and any explicitly configured exclusions and imputation, the pipeline passes the canonical table to `preprocessing.scale`. The review excludes imputed mass, uses source keys only within declared groups, computes leave-one-event-out references and broadcasts the evidence back to the original positions. The additional interval is only computed for short histories. A full ordering gives O(n log n) work per group with linear workspace. The review adds evidence columns and advisory findings. It leaves the 75 validation rules and the WDQS denominator intact. The preview, metadata and offline reports distinguish flagged, assessed and unassessed rows.

## Dated measurements and research checks

The configuration validates an optional register of non-overlapping inclusive intervals per instrument. The unit stage indexes declarations by ID and start date. It resolves the entered unit against the applicable interval before publishing any mass, using the same date convention as the date stage. The original, the ordinal in the saved declaration list and the status stay linked. The local app, CLI and Python API share that path. The comparison of peer readings is a separate step that can only use eligible converted masses.

Scripts under `benchmarks` read the frozen inputs and write results to a selected directory. The paper check uses new temporary directories and compares the reconstructed tables with tracked evidence. Model fitting and conversion run without access to the answer ledger. A separate build compiles the manuscript. Neither process sends data to the journal.

The `populations` module accepts a wide table and a common physical basis for two measurements. It records decision states in source order, then computes ratios of sums separately for each period. Python, `wdk coverage` and the local Quality Analysis view call this function directly. Reading a source table avoids silently substituting pipeline estimates for actual measurements. The research check independently replays the original long-form analysis.
