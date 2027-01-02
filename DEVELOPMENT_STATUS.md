# Development log · 0.2.0.dev3

## Reusable reporting populations · 2 January 2027

The public study exposed a portability issue. A script fixed to 36 jurisdictions could not answer the same question for another register. The [wide-table comparison](docs/reporting-coverage.md) now works across distinct periods and arbitrary reporting populations in Python, the CLI and the local application. The original study scripts and results remain unchanged. The paper check verifies the new method against both outcomes. A regression also guards conversions that overflow only in the requested unit.

- The full Linux Python 3.12.16 run passed all 316 tests with 91.52% statement coverage. The built wheel worked outside the source checkout.
- Twenty new cases passed on Linux Python 3.11, 3.12 and 3.13. They cover the two public outcomes, missing generation, excluded estimates, duplicate keys, multiple periods, arithmetic invariants, conversion limits and app selection changes. The default marker list now includes the source's “Not provided” label.
- The dev3 manual contains 42 executable Python blocks. The strict documentation build, CFF validation, Ruff and Mypy checks passed. All four reference workflows reproduced the saved tables.
- The [dev3 snapshot](VERIFICATION.md#hosted-verification-for-3a803e8) passed distribution installation, hosted Docker, fresh notebook kernels, nine Python and operating system combinations and the Open Journals preview. A Windows dependency warning prompted a move to the UCRT64 Pango runtime. Use the [current workflow history](https://github.com/AMSANJEEV28/WasteDataKit/actions) to verify subsequent changes. Automated success cannot attest to human review or development over time.
- The next author task is to review the paper and evidence, verify the underlying decisions and document any corrections. Keep the reporting population, source and unit definitions with each research use. See [publication preparation](paper/publication_checklist.md).

## Previous build · 0.2.0.dev2

## Dated recording rules and research evidence · 2 January 2027

The optional register now checks the entered measurement against the declared instrument and date. An old unit change or missing policy can invalidate an assessment. The [instrument study](docs/instruments.md) includes those failure cases. The [reporting population study](docs/reporting-coverage.md) retains the unresolved entries in an Indian public table.

- Linux Python 3.12.16 passed 296 tests, zero failed and zero skipped, in 259.88 seconds with coverage enabled. The run executed 4,216 of 4,619 package statements (91.28%). The 29 focused cases also passed separately on Linux Python 3.11.18 and 3.13.5.
- All 40 Python documentation examples ran locally and the seven notebooks ran in isolated IPython namespaces. The local environment prevented TCP kernel startup. The Documentation workflow runs separate kernels on GitHub.
- Recomputed ten tables across four studies. See [reproduction details](REPRODUCIBILITY.md) and the [journal review record](paper/publication_checklist.md). The paper compiled with Pandoc and XeLaTeX locally. The Open Journals build runs on GitHub.
- Consult [hosted runs](https://github.com/AMSANJEEV28/WasteDataKit/actions) for the specific revision before relying on any matrix, PDF or container result. This is a development snapshot.
- Next, review source attribution, assumptions and unassessed observations with the author. Test whether changing reporting definitions affect comparisons across years. Record genuine research-driven maintenance publicly. Human validation, a sufficient public history and a journal decision remain outstanding.

## Short collection histories · 1 January 2027

The first 0.2.0 development build adds an optional comparison for small groups. [The walkthrough](docs/short-history.md) includes the example, assumptions, counts and failure cases. The scale check stays off unless the analyst selects comparison groups. Reliable event keys are required for the new option. It never changes a source measurement. The public sample interface and its default policies are unchanged.

- Linux Python 3.12.16 passed all 267 tests with no failures or skips. The coverage run took 277.42 seconds and executed 4,046 of 4,450 statements in the package (90.92%). The scale module executed all 123 statements. Statement coverage does not measure scientific accuracy.
- The 39 focused tests passed on Linux Python 3.11.18 and 3.13.5. These were separate from the [hosted matrix](https://github.com/AMSANJEEV28/WasteDataKit/actions). Ruff, Mypy, strict MkDocs and all 39 Python documentation blocks passed locally.
- A local wheel installed outside the checkout produced a five-page report for the eleven-row example. The original ten-row example retained ten rows and seven open findings. Simulated benchmark outputs reproduced byte for byte on rerun, including all 60 comparisons against the earlier row-based policies on the 30 registers.
- All 210 group-wide wrong labels escaped relative detection. Next, evaluate separately declared instrument units against uniform labelling mistakes and legitimate mixed-unit controls. Keep any unverified source assumptions out of automatic cleaning. No release, upload to PyPI or journal submission is implied by this build.

## Previous build · 0.1.0

1. Initialised a new src-layout project and copied the ten-row acceptance fixture verbatim.
2. Foundation test passed on Python 3.12, including restoration and protected CSV export.
3. Deterministic pipeline and acceptance test passed. The 75-rule catalogue loads, WDQS and sensitivity are implemented. Empty frames have no score. Full rule verification follows.
4. Implemented grouped statistical and ML screening and 13 optional estimation methods. Forward-fill testing exposed an incorrect fixture assumption about minimum past observations. Added a regression check for abstention.
5. GIS, topology, distance and feature tests passed, including 11 fictional zones. 21 tests passed in total.
6. All eight synthetic smoke experiments executed. The benchmark tracks abstention and incorrect changes. Optimised duplicate comparisons ahead of larger runs.
7. Rendered and inspected the offline HTML and A4 PDF. Exported evidence tables and a redaction-aware audit.
8. The Streamlit navigation test passed on the complete sidebar. A local headless Chromium run loaded the synthetic example and uploaded the acceptance CSV. A missing-data grouped header collision was corrected. Real screenshots are included with the guide.
9. The 41-page manual, notebooks, verified examples, release workflows, deployment files, citation metadata and paper draft are in place. The browser retained all 20 rows from two compatible delimited extracts. The download passed digest verification.
10. All 201 distinct tests passed on Linux Python 3.11, 3.12 and 3.13. Python 3.11 used two batches. On 3.12 the concurrent run had one report timeout. The unchanged full rerun passed with 90.48% (3,752/4,147) statement coverage across the package. Static analysis, strict documentation and out-of-tree wheel checks passed. See [the prior evidence](verification/baseline-0.1.0.md) for versions, warning details, benchmark measurements and commands.

## Previous candidate · 0.1.1rc1

Phase 10 local verification has run on the private 0.1.1rc1 candidate. The source ZIP includes the offline manual at `site/index.html`, local build artifacts and a separate Git bundle. The [verification record](VERIFICATION.md) records 231 passes on each of three Linux Python versions and 90.58% whole-package statement coverage on 3.12.16.

1. Ran the extended nine-combination protocol on the earlier baseline and found that all 585 plausible wrong unit names escaped label validation.
2. Added explicit source-unit policies, month and fiscal period handling and gap detection. Kept compound measurements unresolved. Corrected the density uncertainty output and handled scikit-learn version differences.
3. Added opt-in leave-one-out group medians for scale review in the library, policy and app. On two extra synthetic seeds, 291 of 390 injected wrong labels were flagged. There were two false flags. No automatic changes were made by the screen.
4. Added tests on two public registers and a time-ordered, held-out borough study. Replayed both public and unit experiments. The seven notebooks and five examples ran. The 42-page guide covers interpretation and reproduction.
5. Verified the wheel outside the repository in three full environments and one core-only environment. Docker configuration parsed. A live daemon, native macOS and Windows tests, independent field labels, and the [open extensions](KNOWN_LIMITATIONS.md) remain outstanding.

## Public development

The [public Streamlit demo](https://wastedatakit.streamlit.app/) opened without sign-in. Confirming the example correction for record 006 reduced the review count from seven to six while retaining all ten rows. The [backup on ChatGPT Sites](https://wastedatakit.novelauk512.chatgpt.site) displays earlier saved runs. Its review controls and ZIP download were checked in a browser. Independent usability testing remains open.

Browser testing could not confirm the original embedded file downloads on Community Cloud. The [demo](demo/) now uses Streamlit download buttons. In a local browser test, the downloaded PDF and CSV matched the copies inside the ZIP byte for byte. Its run ID matched the corrected example on screen.

With the first three sample tests included, the local Linux Python 3.12.16 run passed 234 tests. Coverage measured 3,932 of 4,341 statements in `src/wastedatakit` (91% rounded). This excludes demo JavaScript and the entry point outside the package. The earlier candidate verification covers its own snapshot.

The [source repository](https://github.com/AMSANJEEV28/WasteDataKit) starts from the verified 0.1.1rc1 candidate. The earlier ZIP contained prebuilt artifacts. From a checkout, use `python -m build` for packages and `mkdocs build --strict` for the offline manual.

Check [hosted workflows](https://github.com/AMSANJEEV28/WasteDataKit/actions) for current test results. Follow up on platform-specific failures and the [known limitations](KNOWN_LIMITATIONS.md). Priorities include documenting independently verified research use and measuring missed unit errors in representative data. Keep confidential registers and annotations outside Git. PyPI publication, archiving and journal submission are separate decisions.
