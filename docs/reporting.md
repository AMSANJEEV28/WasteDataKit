# Reporting and exports

Use `result.export("outputs/run-01")` for a directory, or `result.export_bundle("outputs/run-01.zip")` for a compressed copy. Use a new destination. A replacement requires explicit permission and directories must be previous WDK exports containing only recognised files.

Start with `manifest.json`. It lists file digests and explains omitted tables. A run with no exclusions has no exclusion table. Look at `quality_summary.json` for the score calculation, `rule_results.csv` for eligibility and `unresolved_issues.csv` for individual review. Match `wdk_row_id` with the audit and flagged tables. Store `pipeline_config.yaml` alongside the source and any user-supplied layers.

Use `result.export_report("review.html")` for an escaped, self-contained report. Install reporting dependencies for embedded figures and `.pdf`. The PDF renderer uses A4 paged HTML and local fonts. A missing optional renderer may cause a PDF omission in a bundle. Check the manifest. `result.export_excel` writes a cleaned workbook. The default bundle provides a data dictionary in XLSX. `wdk.write_table` also writes JSON, Parquet and spatial formats for compatible data.

Raw mode includes the original table as CSV and unredacted change values. **Never open untrusted raw exports directly in a spreadsheet.** Standard CSV and XLSX mitigate formula interpretation. A protected CSV is a presentation format. Keep original files for exact reconstruction. Redacting audit values alone does not conceal the cleaned data or configuration.
