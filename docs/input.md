# Input formats and diagnostics

| Source | How to control it |
| --- | --- |
| CSV, TSV, delimited TXT | Automatic delimiter selection or comma, tab, pipe, semicolon. Set a zero-based header row and a verified encoding. |
| XLSX | Use `wdk.sheets(path)`, `wdk.load(path, sheet=0)` or `wdk.load_sheets(path)` for separate frames. |
| JSON and JSON Lines | Supply objects with consistent field names. Encode identifiers as strings. Default UTF-8 with optional BOM. |
| Parquet | Install the parquet extra. Preserve compatible Arrow types. |
| GeoJSON, GPKG, SHP | Install the geo extra. Supply one vector layer per import. |
| ZIP | A single Shapefile group containing matching SHP, SHX and DBF. Include PRJ for CRS and CPG for encoding. |
| DataFrame or GeoDataFrame | Pass directly. The reader takes a copy and retains CRS metadata. |

Delimited input preserves text, quoted delimiters and empty rows. UTF-8, UTF-8-SIG and BOM-marked UTF-16 are supported. Set `input.fallback` explicitly for a known legacy encoding. Header adjustments, malformed records, file hash and workbook observations are available in `data.attrs["wdk"]`. A malformed width raises an error unless `input.recover` is true. Quarantined lines are retained separately. Invalid quoting can still fail the read.

Use `wdk.profile(data)` for ranges, counts, frequent values, suspected keys and date coverage. Cleaning includes a source profile in `result.run_metadata["profile"]`. Inspect coverage before inferring chronology. The profiler cannot infer missing leading zeroes already lost upstream. Excel formula cells are never evaluated here. Preserve the workbook separately. An import does not reproduce macros, formatting, charts or formulas as a functioning workbook.

Use `wdk.load_many(paths, grain)` for ordered extracts with identical delimited headings and a shared declared grain. Confirm compatible units first. It appends rows without aggregation. The `members` metadata gives per-file hashes and zero-based half-open positions. Use `wdk clean` with a policy declaring the grain and repeat `--append-file` for each additional extract in order.

Limits default to 100 MiB for the input and 200 MiB expanded archive size, with 2,000 ZIP entries. CSV `chunksize` bounds intermediate batches. The final frame is resident in memory.
