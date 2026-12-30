# Duplicate detection

The default policy retains every row. A member can have evidence from more than one group. Inspect `group_id`, `matching_fields`, `conflicting_fields`, `suggested_retained` and `duplicate_type` before making a decision.

| Mode | Evidence |
| --- | --- |
| exact | Equal selected fields in the table supplied to the detector. Run directly on the raw table for source equality. |
| key | A declared complete key, such as record ID or a verified composite. |
| semantic | Exact checks plus equal standardised mass and available trip, batch or village-date context. |
| near | Pairwise checks within declared blocks, using text, mass tolerance and available time and position. |
| all | Combined methods, requiring blocking. |

For near matching set `duplicates.block_by`, for example `[facility_id, collection_date]`. Blocks over the default 150 entries are marked skipped. Define narrower blocks before proceeding. A shared collection point does not prove a repeated collection.

`flag` is the safe default. Explicit alternatives are `first`, `last`, `most_complete` or `merge`. Check discrepancies before any exclusion. The merge policy is conservative about conflicts. Manual decisions can retain an observation or record a proposed survivor for an exclusion. Compare `excluded_records` with `audit_log`. If records have been removed, compare scores only after addressing the population change.
