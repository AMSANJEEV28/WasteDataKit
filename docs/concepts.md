# Core concepts

**Source** is the table as read, including positional header disambiguation and reader diagnostics. Keep the original file, even after exporting the result. The pipeline operates on copies.

**Canonical field** is a stable analysis name. External columns can be preserved or mapped. A raw quantity never implies collected or generated mass on its own.

**Evidence** includes rule failures, low-confidence suggestions, skipped assessments and audit events. A flag calls for inspection. An observation may be exceptional and valid. An unassessed row has no positive evidence of validity.

**Decision** records an analyst action such as a correction or accepted exception. Source row IDs follow input order. Exported decisions are tied to the loaded table digest. Protect the configuration as carefully as the source.

**Score** describes only the eligible checks. Consult [WDQS](quality.md) before comparing sites. Keep a fixed observation grain, policy and population for comparisons.
