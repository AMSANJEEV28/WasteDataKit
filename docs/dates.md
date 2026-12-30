# Date handling

`wdk.parse_date("04/05/2026")` returns an unresolved ambiguous status. Set `dates.dayfirst: true` for 4 May, or false for 5 April, after checking the source convention. Values such as 13/01/2026 can be interpreted uniquely without that decision.

ISO dates, date-times with offsets, numeric dates with dots, hyphens or slashes, and named months under the active locale are supported. Use four-digit years. Parsed values use ISO strings. Time-only values are handled for collection start, end and time. Use an IANA time zone for time stamps. Ambiguous local clock changes need review. Keep explicit offsets when available.

Enable `dates.excel_serial` only for numeric cells known to use the Excel 1900 calendar. Day 60 is rejected. The workbook reader separately decodes Excel date cells. No current-date cutoff is inferred. Set a fixed `dates.reference_date`, for example `2026-01-31`, for future-date checks. Supply `dates.interval_days` and `dates.group_by` for interval checks. An end before a start may need full dates for a shift that crosses midnight. Do not treat a reporting gap as a failed collection.

## Calendar-labelled aggregates

For a monthly, quarterly or annual summary, select a mapped label field under **Cleaning Studio → Reporting calendar and source unit checks**. Alternatively, specify `dates.period_column`, `dates.period_kind` and `dates.year_start_month`. The month is an integer from 1 to 12. Date processing must be enabled. The chosen source label remains in the table, alongside `period_status` and the inclusive `reporting_period_start` and `reporting_period_end`. A collision with an existing output column stops expansion to protect the source.

| Mode | Example label | First month | Inclusive result |
| --- | --- | ---: | --- |
| month | 2024 / 02 | 1 | 2024-02-01 through 2024-02-29 |
| quarter | FY 2024 Q4 | 4 | 2025-01-01 through 2025-03-31 |
| year | 2021-22 | 4 | 2021-04-01 through 2022-03-31 |

A year or quarter uses the starting year of the declared cycle. Source year ranges must agree with its closing year. Calendar month numbers keep their ordinary meaning. A blank label remains missing. Invalid labels trigger WDK-030. For regularly recurring observations, enable `check_period_gaps` and specify the complete series key under `group_by` to check adjacent periods with WDK-031. A label with no valid neighbours is unassessed. Gaps beyond the first and last valid observations require an external reporting schedule. Do not combine this setting with `interval_days`.

```python
import pandas as pd
import wastedatakit as wdk

source = pd.DataFrame({"period": ["2023-24", "2025-26"], "district": ["A", "A"]})
result = wdk.clean(
    source,
    dates={
        "period_column": "period",
        "period_kind": "year",
        "year_start_month": 4,
        "check_period_gaps": True,
        "group_by": ["district"],
    },
)
assert result.cleaned_data.reporting_period_end.iloc[0] == "2024-03-31"
assert "WDK-031" in result.unresolved_issues.rule_id.to_list()
```
