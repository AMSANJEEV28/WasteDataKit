# Provenance and decisions

Each run records a UUID, UTC timestamps, elapsed time, source and output row counts, package and dependency versions, seed, resolved configuration, stage order and taxonomy and rule versions. A local file has a byte digest. A second SHA-256 digest covers the loaded table serialised with index and consistent line endings. Retain both for a file-based study. The table digest cannot confirm workbook formatting or every geospatial metadata detail.

Inspect `result.explain_row("WDK-000002")` for the current row, events and findings. Events describe source and output columns, values, method, reason and review state. Whole-column creations and renames can have a null row ID. Row exclusions carry a retained-row link where supplied. The event log records changes and decisions. The source snapshot, not inverse arithmetic, supports `result.restore()`.

```yaml
decisions:
  - row_id: WDK-000006
    action: correct
    column: waste_category
    value: Plastic
    note: Illustrative correction in the fictional fixture
```

These row positions are meaningful only for that exact input order. A policy saved after a decision records `decision_source_sha256`. Replay on a changed table is rejected. For a reusable template remove decisions and the digest together. Other actions include investigate, error, exception, legitimate, reject and exclude. Closing a review does not rewrite the rule history. Protect decision notes, working paths and exported evidence.
