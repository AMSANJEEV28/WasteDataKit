# Contributing

Start with a reproducible failing example. Remove personal details, coordinates and operating records before sharing. For a scientific rule, include its scope, grain, units, formula, data prerequisites, valid exceptions, planned severity and evidence for any proposed limits. Distinguish a configurable local policy from a universal constraint.

Install the development extras in a virtual environment. Add an isolated test under tests/unit or tests/regression. A bug fix should fail the test on the earlier version. Run pytest, Ruff, mypy and the strict documentation build documented in the README. Avoid random order or time-dependent tests. Keep optional imports inside their execution paths.

For a taxonomy change, increment the taxonomy version, keep original scripts and record an ambiguity case. For a new experiment, document eligibility, train/test boundaries, leakage controls and random seeds. Rerun examples whose expected output changes.

Send a focused [pull request](https://github.com/AMSANJEEV28/WasteDataKit/pulls) to the main branch. Explain behaviour, scope and reproducibility impact. The maintainer reviews public contributions and decides compatibility changes. This development copy offers no response-time commitment.
