# Implementation checklist · 0.2.0.dev3

Checked items have working code and a corresponding local test, build, example, review or measured run. The pending items distinguish partial implementations, operations requiring another environment and work that needs external evidence.

## Phases 1–2 · Data handling

- [x] Installable src-layout project, strict YAML sections, typed options, exception hierarchy, environment metadata, source digests and preserved snapshots.
- [x] CSV, TSV, UTF encodings, delimiter and header settings, quoted fields, malformed row quarantine, chunk batches, duplicate headings and empty rows.
- [x] Workbook sheets, formula awareness, ID padding, JSON, JSONL, Parquet, DataFrame, GeoDataFrame and local vector files including zipped Shapefile checks.
- [x] Compatible delimited batches with explicit grain, exact headings, ordered row segments and byte hashes. Tested via the API, CLI and browser.
- [x] Source profiling, completeness, distributions, numerical summaries, keys, date ranges and suspected data roles.
- [x] Semantic aliases, embedded units, collisions, coalescing evidence and manual declarations.
- [x] Script-preserving text, multiple null statuses, regional numbers, currency labels, dimension matching, density estimates, unresolved ranges, Gregorian dates, timezone handling and fixed reference dates.
- [x] Versioned editable taxonomy, Hindi, Tamil, English, material subtypes and separate streams. Uncertain matches require review.
- [x] Ten-row acceptance case, conservative defaults, linkage evidence, exclusions, explicit merge decisions, row history and protected export.
- [x] Explicit monthly and fiscal periods, gap checks, compound measurements, allowed source units and corrected density uncertainty output.
- [ ] Irregular fiscal calendars, interval-estimation policies, optional learned column semantics and deeper workbook fidelity remain outside this release.

## Phases 3–5 · Analysis

- [x] All 75 built-in checks, per-ID triggered fixtures and absent-input tests. Trusted extension API and explicit eligibility states.
- [x] Contextual household, trip, speed, temporal, cost, inventory, composition, hierarchy and spatial checks. Conditional thresholds remain off without evidence.
- [x] Six WDQS dimensions, availability and weights, observed versus estimated completeness, population warnings, sensitivity and ranking checks.
- [x] Flag only plus thirteen imputation strategies, fit and transform, gap and group restrictions, target safeguards, estimate logs and abstention.
- [x] Threshold, IQR, Z, modified Z, MAD, Isolation Forest, LOF, DBSCAN, grouped evaluation, novelty mode, explanations and voting.
- [x] Declared angular and projected CRSs, bounds, missing pairs, point overlays, tolerance, topology, reviewable geometry repairs, distance helpers and existing OPZ assignments.
- [x] Ratios, calendar variables, prior-period features, single-grain zone totals and feature dictionaries.
- [x] Optional unit scale review with group medians, abstention, exclusions and traceable source IDs. The review changes no measurements.
- [x] Dated recording conventions, invalid intervals, source conflicts, withheld results, direct conversion, audit and local app preview.
- [x] Short-history scale review with declared events, conflict handling, bounds, preview, evidence export and paired simulations.
- [ ] External measurement uncertainty calibration, broad local geographic evaluation and validation of score bands require independent evidence.

## Phases 6–8 · Experiments and product

- [x] Configurable fictional profiles, separate ledger, overlapping perturbations, valid exceptions, eleven fictional OPZs and edge cases.
- [x] A–H quick run, five-rate C–E sweep and six input-scale runs. Results include unsuccessful repairs and negative comparisons.
- [x] CSV, XLSX, JSON, Parquet, local geospatial export, protected display strings, raw option, HTML, A4 PDF, charts and a ZIP manifest.
- [x] CLI help, config, profile, validation, cleaning, scoring, anomalies, generation, reports and experiment commands.
- [x] Streamlit navigation across all 22 views, session state, source previews, pipeline confirmation, revalidation, quality, decisions and downloads. Tested using Streamlit AppTest and local browser checks.
- [x] YAML safety, path and archive limits, optional value redaction, precision reduction, pseudonyms and local session storage.
- [x] Extended baseline protocol at nine size and seed combinations. Paired unit study including two new seeds, public Indian rates, New York records, rolling temporal and held-out area evaluations. Replayed candidate studies.
- [ ] Independent adjudication of field errors, exhaustive interaction and assistive-technology tests, external security review and disk-backed processing.

## Phases 9–10 · Delivery

- [x] README, 45-page MkDocs manual, catalogue generation, configuration reference, Python and CLI usage, developer guidance and tested Python examples.
- [x] Seven executed notebooks in IPython and five standalone scripts.
- [x] Licence, CFF metadata, governance files, comparison notes, protocols, draft paper, AI disclosure and publication checklist.
- [x] Built local wheel and source distribution, installed outside the source tree, checked optional assets and reviewed example outputs.
- [x] Local testing, coverage, static analysis, strict documentation build and verification report.
- [x] Private Git handoff, container configuration validation and workflows without automatic publishing.
- [x] A prior public revision passed all nine Windows, macOS and Linux jobs and hosted sample download checks. Review each later commit independently.
- [x] Matched reporting populations, qualified cell preservation, dated instrument scenarios and a four-study replay against ten result tables.
- [x] Local manuscript compilation with resolved citations, figure, author affiliation and funding and conflict statement.
- [x] The [dev2 revision](https://github.com/AMSANJEEV28/WasteDataKit/commit/a11bc913fddd6906320f909c49f1306de4fcdc10) passed Open Journals compilation, live Docker verification, all seven separate notebook kernels and nine operating system and Python combinations on GitHub. Inspect the workflows for each subsequent revision.
- [x] Reusable reporting population comparison in the Python API, CLI and local application. Checked against both public outcomes and multi-period fixtures.
- [ ] Verify continuing public development beyond six months, actual research use, human authorship and the complete AI disclosure before submission.
- [ ] Confirm namespace and human author approval. Public source hosting is separate from a PyPI release, permanent archive and journal submission. Those steps are outstanding.
