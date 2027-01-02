# Reproducibility

## Preserve the analysis

1. Save the source file, input byte digest, imported table digest, file settings, taxonomy, source CRS, boundaries, OPZ layers and field definitions in controlled storage. Keep the exact row order. Save a snapshot of any trusted custom rule code.
2. Record the package version and installed dependency versions. Run `python -m pip freeze` inside the dedicated environment and keep the reviewed output privately with your analysis. Record OS, locale, fonts and native GIS and rendering dependencies.
3. Begin with an explicit grain, calendar convention and fixed reference date if applicable. Save the resolved YAML, including the random seed and any analyst decisions. Record versions of user-supplied resources outside the run directory.
4. Export the result into a fresh directory. Verify file digests in `manifest.json`. Store raw originals separately. If a web layer is referenced by a session-specific temporary path, copy the layer and update the policy for the new location.
5. Re-run from the original using the resolved policy. Compare row IDs, interpreted measurements, unresolved issues, actual scoring denominators and excluded observations. Review the list of skipped checks before comparing headline WDQS.

## Repeat the fictional example

```bash
wdk clean datasets/examples/acceptance.csv --config examples/acceptance.yaml --output outputs/run-a
wdk clean datasets/examples/acceptance.csv --config outputs/run-a/pipeline_config.yaml --output outputs/run-b
wdk benchmark --config benchmarks/quick.yaml --output outputs/run-experiment
python scripts/run_notebooks.py --in-process
```

The repository contains a generated example in `examples/output`. Its raw option was explicitly enabled for the public test fixture. The default export redacts change values. For direct validation compare substantive rows and findings, not ZIP bytes. Run IDs, audit IDs, UTC timestamps, runtimes, container metadata and figure encodings can differ. Model scores may vary across numerical library builds.

Use the per-run protocol and raw tables in `benchmarks/results`. Report timing conditions and any failed or skipped run. Multiple seeds estimate sensitivity under a particular simulator. Field generalisation requires independent evidence.

## Replay the public data study

Use `python benchmarks/public_records.py --output outputs/public-check`. Compare the new tables against `benchmarks/results/public`, allowing numerical library differences. Inspect each held-out borough and target month. Verify that all last training target dates precede the predictor month. Observe the paired test keys across every method. `datasets/public/hashes.json` and `.gitattributes` preserve byte identity across operating systems. The source includes a reviewed extraction script for the Indian annexure. The NYC response is already frozen, so no network request is needed.

## Replay the unit experiment

Run `python benchmarks/unit_review.py --output outputs/unit-review` from the project directory and compare both CSVs with `benchmarks/results/unit-review`. Original and additional seeds are reported separately. Each source position belongs to one test population per policy. Repeating the experiment on the release candidate reproduced both tables byte for byte.

The public study also reproduced the rate file exactly. On replay, individual forecast values differed by at most 2.1 × 10⁻¹¹ source tons. Compare numerical output with a declared tolerance. The verification run used absolute tolerance 10⁻⁹ and zero relative tolerance.

To regenerate the two-page evidence note from the supplied results, install `python -m pip install "reportlab>=4"` and run `python scripts/evaluation_report.py evaluation-copy.pdf`. This supporting script uses ReportLab. Regular pipeline PDFs use WeasyPrint.

## Reproduce the paper and research evidence

Check out one exact commit, install the ML extra and run from the repository root. For the figure also install the report extra. No web access or credentials are needed for these studies once dependencies are available.

```bash
python scripts/check_paper.py --replay
python scripts/coverage_figure.py --output outputs/coverage.png
```

The first command checks the manuscript and compares the installed wide-table API with both sets of public ratios. It then recomputes the Indian reporting population, dated instrument experiment, short collection histories and public-record comparison. It runs each study under the active Python interpreter in fresh temporary output directories. The ten CSV tables must match their saved counterparts in order and values. New York forecast and holdout values allow a relative tolerance of 1e-8 and an absolute tolerance of 1e-7 for floating-point variation. District identifiers remain strings. Timings and run identifiers are outside the comparison. An unexpected difference is a reason to inspect inputs and software versions before updating any reference values. Confirm the figure's labels against the summary table even if the renderer changes.

The [paper workflow](https://github.com/AMSANJEEV28/WasteDataKit/actions/workflows/paper.yml) builds a preview with Open Journals. The pinned action uses the upstream Inara image, which can change. Retain the build log and image identifier for any submission candidate. A passing build checks the rendering and evidence, while authorship and eligibility require separate review.
