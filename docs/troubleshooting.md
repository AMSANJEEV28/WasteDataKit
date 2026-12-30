# Troubleshooting

| Symptom | Action |
| --- | --- |
| `wdk` is unavailable | Activate the environment and try `python -m wastedatakit --version`. Install from the directory containing pyproject.toml. |
| Input has one wide column | Set delimiter and zero-based header row explicitly. Check quoting in the source. |
| Missing leading zeros | Import CSV as text or preserve Excel number formats. Values already converted to integers can require a new source. |
| A header is unresolved | Inspect competing sources in Column Mapping. Confirm the intended name, amount and unit separately. |
| Mass column is empty | Check `unit_status`. A label, regional interpretation or sourced density may be missing. |
| All anomaly flags are blank | Inspect `skipped`. Verify group size, dispersion and comparable units. |
| Spatial overlay unavailable | Install the geo extra and declare the correct CRS. Inspect empty or invalid polygons and confirm the OPZ field. |
| A score is missing | Inspect denominators, available dimensions and positive weights. Empty data has no score. |
| PDF missing or Indic glyphs blank | Read the export manifest. Install Pango and suitable local fonts, then reopen a freshly generated PDF. |
| Saved choices rejected | Reopen the same ordered source or remove source-specific decisions and their digest from a policy copy. |
| Output exists | Use a fresh destination to preserve prior evidence. |
| Notebook kernel cannot open sockets | Run `python scripts/run_notebooks.py --in-process` from the repository root. |

When reporting a problem attach the smallest fictional example, version and sanitized configuration. Never include raw household identifiers.
