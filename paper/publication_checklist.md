# WasteDataKit journal preparation

**Author review draft · 2 January 2027 · 0.2.0.dev3**

The public development period is still too short for JOSS. This record separates the checks that can be rerun from the conclusions only the author or editors can make. Read the current [submission guidance](https://joss.readthedocs.io/en/latest/submitting.html), [paper format](https://joss.readthedocs.io/en/latest/paper.html) and [review criteria](https://joss.readthedocs.io/en/latest/review_criteria.html) again at submission.

[Open the verified dev3 build record](../VERIFICATION.md#hosted-verification-for-3a803e8) for the source revision, test matrix, reproduced tables, package checks and four-page article preview.

## Before considering submission

| Question | Evidence so far | Remaining decision or check |
| --- | --- | --- |
| Has the project been developed in public for more than six months? | [First source commit](https://github.com/AMSANJEEV28/WasteDataKit/commit/a6c745e6cf74714fdaa1c96535313e126e7f36c4) on 30 December 2026. | **Too early.** Reassess on or after 1 July 2027. Verify continued public visibility and inspect the [distribution and substance of work](https://github.com/AMSANJEEV28/WasteDataKit/commits/main/). Elapsed time alone is insufficient. |
| Is there substantive scientific software? | [Architecture](../ARCHITECTURE.md), [policy choices](../DECISIONS.md), [75 rules](../docs/rules.md), [Python API](../docs/api.md), [tests](../tests) and [scope limits](../KNOWN_LIMITATIONS.md). | Establish a stable, maintainable feature set and check edge cases against the intended claims. JOSS editors decide scope. |
| Is there actual research use? | [India reporting populations](../docs/reporting-coverage.md) and [New York forecasts](../docs/public-data.md) run on frozen public records. The two [unit studies](../benchmarks/README.md) test defined failure modes with controlled simulations. | Author to verify and interpret the analyses. Retain research uses, revisions resulting from real problems and any verifiable outside use. These examples establish no independent adoption or field accuracy. |
| Is development open and iterative? | [Change log](../CHANGELOG.md), [support and contribution process](../CONTRIBUTING.md), [licence](../LICENSE), [test runs](https://github.com/AMSANJEEV28/WasteDataKit/actions) and [manual](../docs/index.md). | Record genuine bug reports and decisions over time, including issues discovered by the maintainer. Outside participation is valuable. Never manufacture activity. |
| Can the manuscript be checked? | [Paper](paper.md), [references](paper.bib), [figure](figures/coverage.png), [methods](experimental_protocol.md), [citation file](../CITATION.cff) and [paper builds](https://github.com/AMSANJEEV28/WasteDataKit/actions/workflows/paper.yml). | Inspect the compiled PDF at the chosen revision. Check author details, source attribution, literature coverage and any changes to the evidence. |

## Author review

- [x] Use A. M. Sanjeev with the independent affiliation in India. No institutional sponsorship is asserted. The author confirmed no financial support for this software and no competing interests.
- [ ] Confirm the author list and contributions. Add only verified identifiers. Review data provenance and rights to redistribute the examples, software and manuscript. Confirm acceptance of the paper licence before submission.
- [ ] Trace an Indian source row to a derived rate. Check the unresolved cells and the choice of denominator. Inspect forecast splits and how the instrument simulation assigns labels. Review what the findings support and where they stop.
- [ ] Audit the complete history of AI assistance, including tools, available model versions and tasks across code, documentation, tests, studies and paper. The current disclosure describes known assistance. Resolve any missing history openly.
- [ ] Personally review, edit and validate all AI-assisted outputs and establish who made the core design decisions. Revise the disclosure only when it can accurately describe that work. Automated test results alone cannot support the required authorship confirmation.
- [ ] Use the author's own words in all journal conversations. The current JOSS AI policy permits translation as the exception for these exchanges.
- [ ] Confirm current journal policies, software maturity, public history and editorial fit. Submission is a separate author action.

## Check a specific revision

Install from the repository as described in the [manual](../docs/installation.md). Save the commit identifier with the results. Use a clean build directory for packaging. For the rendered paper, open a successful **Paper and research checks** run and download the **paper-draft** artifact. The corresponding workflow only builds a preview.

```bash
python scripts/check_paper.py --replay
python -m pytest --cov=wastedatakit
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python scripts/check_docs.py
mkdocs build --strict
python -m build
python scripts/verify_artifacts.py
```

The manuscript script checks structural consistency, keys, figure references, input hashes and selected quantitative claims. Replaying runs the four analyses in temporary directories. See [reproducibility](../REPRODUCIBILITY.md) for comparison tolerances. Confirm the full operating system matrix and the packaged install on the same revision.

## After successful review

Follow the editor's instructions for a tagged version and a permanent archive with a version-specific DOI. Report the exact version and archive DOI personally. Keep the software archive identifier separate from any journal article DOI. There is no journal submission, review outcome, DOI or public package release associated with this draft.
