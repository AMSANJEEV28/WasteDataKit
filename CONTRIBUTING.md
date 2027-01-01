# Contributing

Start with a reproducible failing example. Remove personal details, coordinates and operating records before sharing. For a scientific rule, include its scope, grain, units, formula, data prerequisites, valid exceptions, planned severity and evidence for any proposed limits. Distinguish a configurable local policy from a universal constraint.

Install the development extras in a virtual environment. Add an isolated test under tests/unit or tests/regression. A bug fix should fail the test on the earlier version. Run pytest, Ruff, mypy and the strict documentation build documented in the README. Avoid random order or time-dependent tests. Keep optional imports inside their execution paths.

For a taxonomy change, increment the taxonomy version, keep original scripts and record an ambiguity case. For a new experiment, document eligibility, train/test boundaries, leakage controls and random seeds. Rerun examples whose expected output changes.

Send a focused [pull request](https://github.com/AMSANJEEV28/WasteDataKit/pulls) to the main branch. Explain behaviour, scope and reproducibility impact. The maintainer reviews public contributions and decides compatibility changes. This development copy offers no response-time commitment.

## Support and maintenance

Ask [a usage question](https://github.com/AMSANJEEV28/WasteDataKit/issues/new?template=usage.yml) with invented examples, or [report a reproducible problem](https://github.com/AMSANJEEV28/WasteDataKit/issues/new?template=bug_report.yml). Issues are public. Follow [the security policy](https://github.com/AMSANJEEV28/WasteDataKit/blob/main/SECURITY.md) for sensitive concerns and [the code of conduct](https://github.com/AMSANJEEV28/WasteDataKit/blob/main/CODE_OF_CONDUCT.md) in project discussions.

A. M. Sanjeev maintains the project. Proposed changes to an indicator should document who enters the numerator and denominator and why. Give risks to source preservation, privacy and numerical correctness priority over display changes. Discuss disputed interpretations in the issue with an explicit counterexample. Record the resolution and rationale in the repository. A configurable policy is preferable when two conventions are both legitimate.

The maintainer decides which changes to merge and when to issue a release. During development, output fields and settings can change. Record incompatible changes and migration steps in the change log, update the relevant versioned resources and re-run the affected examples. A release requires review of test results, package contents, installation, documentation, licences and any changes to reported evidence. A successful workflow never publishes a version automatically.
