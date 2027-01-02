# Command line

Install the local package and activate its environment. Run these examples from the repository root, choosing fresh output locations for repeat runs. The portable alternative is `python -m wastedatakit`.

```bash
wdk --help
wdk --version
wdk config init --output outputs/defaults.yaml
wdk --json profile datasets/examples/acceptance.csv
wdk validate datasets/examples/acceptance.csv --config examples/acceptance.yaml
wdk clean datasets/examples/acceptance.csv --config examples/acceptance.yaml --output outputs/process
wdk coverage datasets/public/india-state-tpd.csv --entity state --period financial_year --generated generated_tpd --outcome collected_tpd --unit tonne/day --json
wdk quality datasets/examples/acceptance.csv --config examples/acceptance.yaml
wdk anomalies datasets/synthetic/synthetic_corrupted.csv --method iqr
wdk report datasets/examples/acceptance.csv --format html --output outputs/summary.html
wdk generate --rows 1000 --villages 10 --seed 42 --output outputs/generated
wdk benchmark --config benchmarks/quick.yaml --output outputs/quick
wdk app
```

Use `--json`, `--quiet` or `--verbose` before the subcommand. Diagnostic messages use standard error. Use `--help` on any subcommand to list options. A clean output with a ZIP suffix produces a bundle. `--raw` includes raw data and unredacted history. Existing files require interactive confirmation or explicit `--force` where supported. Benchmarks require a new directory.

The [coverage command](reporting-coverage.md) reads a wide source table directly. It uses the input and number settings from an optional `--config` file. It reports aggregates by default. Use `--show-rows` only when it is safe to include the original values and identifiers in the output.

| Exit | Meaning |
| ---: | --- |
| 0 | Command finished. Findings may still exist. |
| 1 | `validate --fail-on-error` found a critical or error issue or evaluation failure. Unexpected execution errors can also return 1. |
| 2 | Argument, policy or data error |
| 3 | Export or operating system error |
| 4 | Missing optional dependency |

The app process runs until the server stops and can return its own status. For unattended studies save standard output as JSON and keep the complete manifest.
