# Column mapping

Inspect `result.column_mapping`. It contains the original spelling, suggested field, method, similarity, inferred unit, status, alternatives and rationale. Canonical names and unique aliases use normalised case, Unicode, punctuation and camel-case boundaries. A token or approximate match requires confirmation. Defaults of 80 and 95 govern review and high-similarity suggestions. These are string scores.

```yaml
columns:
  mapping:
    Site: village_name
    Payload: waste_quantity
  header_units:
    Payload: kg
  aliases:
    ward_name: [service district name]
```

A Gram Panchayat may contain several villages. Map the fields separately. Where two columns compete, review both, rename the alternate to an independent source field, or explicitly exclude it. For complementary columns use `columns.coalesce: {village_name: [SiteA, SiteB]}`. Conflicting non-null entries remain unresolved. The source snapshot retains both. Resolve unit-bearing headers before converting a measurement.

Use `result.column_mapping.to_dict("records")` to inspect decisions programmatically. A reusable mapping belongs under `columns.mapping` in the exported YAML. Keep unreviewed fuzzy candidates out of that dictionary.
