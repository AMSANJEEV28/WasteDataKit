# Domain validation

Each rule carries an ID, severity, prerequisites, logic, scope and recommended review. See the [full catalogue](rules.md). Call `wdk.validate(data)` for validation alone and inspect both `rules` and `issues`. The full cleaning result also contains missingness and optional anomaly findings.

The engine distinguishes passed, failed, skipped, not applicable and evaluation error. Missing prerequisites lead to a skip. Complete columns with no eligible row can yield not applicable. Only evaluated checks contribute to validity and consistency. Some rules examine several fields per row.

## Set the accounting boundary

Enable `validation.matched_balance` only when input, output, opening stock, closing stock and losses refer to the same scope. Enable `matched_revenue` only for the same sold material, period and currency. List exhaustive material percentages, component masses and costs in `composition`, `masses` and `costs`. A partial composition cannot be tested as a full total.

Provide local speed and population thresholds only with a reason. Set `exclusive_households` only if the register actually defines the complete service population. Configure required fields via `validation.required` and track disabled rule IDs in `validation.disabled`.

## Trusted extensions

The executable example `examples/custom_validation.py` registers a Python subclass of `Rule` using `Pipeline.register`. Its `evaluate` method returns `RuleResult.from_mask` with aligned booleans. True means failure and a missing mask entry can withhold judgement. Ship extension code with a reproducibility package. YAML is limited to data and cannot supply executable conditions.
