# Numerical cleaning

`wdk.parse_number` returns value, status, currency and any trailing unit. The default decimal mark is a dot and the grouping mark a comma. Set `general.decimal` and `general.thousands` together for other conventions. Both Indian and international grouping patterns are recognised. Invalid grouping, ranges, approximations and infinity remain review cases.

| Source | Parsed interpretation |
| --- | --- |
| 1,25,000 | 125000 |
| ₹1,250 | 1250 with INR |
| 1.2e3 | 1200 |
| 45% | 45 percentage points |
| 5–10 kg | range |
| approximately 20kg | approximate |
| -15 kg | signed measurement to validate |

A bare dollar sign stays ambiguous. A currency symbol does not establish exchange rates. Never add amounts across currencies. Make any currency conversion externally with an explicit source and reference date. Household and other count fields have integer checks. Preserve identifiers as text, including leading zeroes.
