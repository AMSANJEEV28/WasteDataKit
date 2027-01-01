"""Small, closed set of public examples, shared by Streamlit and the portable viewer."""

from __future__ import annotations

import base64
import io
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd

import wastedatakit as wdk
from wastedatakit.io import spreadsheet
from wastedatakit.utils import ID, json_safe

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOGO = (ROOT / "src/wastedatakit/app/logo.svg").read_text(encoding="utf-8")
SAMPLES = ("trips", "confirmed", "villages")
FILES = {
    "source.csv": "text/csv",
    "cleaned.csv": "text/csv",
    "findings.csv": "text/csv",
    "report.pdf": "application/pdf",
    "results.zip": "application/zip",
}


def analyse(sample: str):
    """Run a fixed synthetic case. A browser value is never interpreted as a path."""
    if sample not in SAMPLES:
        raise ValueError("Choose a built-in sample.")
    if sample == "villages":
        table = wdk.generate_synthetic(250, seed=42, n_villages=3).corrupted
        return wdk.clean(
            table,
            general={
                "name": "Synthetic village register",
                "observation_grain": "village_day_category",
            },
            geo={"source_crs": "EPSG:4326"},
            duplicates={"keys": ["record_id"]},
        )

    raw = wdk.load(ROOT / "datasets/examples/acceptance.csv")
    config = wdk.Config.resolve(
        ROOT / "examples/acceptance.yaml",
        general={"name": "Fictional collection trips"},
    )
    result = wdk.clean(raw, config)
    if sample == "trips":
        return result
    # A simulated source confirmation, never an automatic correction.
    target = result.cleaned_data.loc[result.cleaned_data.record_id.eq("006")]
    if len(target) != 1 or target.category_suggestion.item() != "Plastic":
        raise ValueError("The example no longer matches the worked review.")
    return wdk.clean(
        raw,
        config,
        decisions=[
            {
                "row_id": target[ID].item(),
                "action": "correct",
                "column": "waste_category",
                "rule_id": "WDK-012",
                "value": "Plastic",
                "note": "Fictional source confirmation for the demonstration.",
            }
        ],
        decision_source_sha256=result.run_metadata["input_sha256"],
    )


def csv_bytes(table: pd.DataFrame) -> bytes:
    return spreadsheet(table).to_csv(index=False, lineterminator="\n").encode("utf-8-sig")


def public_view(result, sample: str) -> dict:
    """Present row-level evidence. Keep original positions even for repeated trip IDs."""
    source = result.original_data
    if len(source) != len(result.cleaned_data) or not source.record_id.reset_index(
        drop=True
    ).equals(result.cleaned_data.record_id.reset_index(drop=True)):
        raise ValueError("This demonstration requires the full original row order.")
    findings = defaultdict(list)
    for issue in result.unresolved_issues.to_dict("records"):
        findings[issue[ID]].append(
            {k: issue[k] for k in ("rule_id", "message", "severity", "column", "recommendation")}
        )
    changes = defaultdict(list)
    for event in result.audit_log.to_dict("records"):
        if event["source_row_id"] and event["operation"] in (
            "text",
            "unit_conversion",
            "dates",
            "category_mapping",
            "review",
        ):
            if event["output_column"] in (
                "village_name",
                "waste_quantity",
                "quantity_unit",
                "collection_date",
                "waste_category_standardized",
                "waste_category",
                "quantity_kg",
            ):
                changes[event["source_row_id"]].append(
                    {
                        "field": event["output_column"],
                        "reason": event["reason"],
                        "operation": event["operation"],
                        "before": event["original_value"],
                        "after": event["transformed_value"],
                    }
                )
    rows = []
    for raw, row in zip(
        source.to_dict("records"), result.cleaned_data.to_dict("records"), strict=True
    ):
        rid = row[ID]
        rows.append(
            {
                "uid": rid,
                "id": row["record_id"],
                "trip": row["trip_id"],
                "raw": {
                    "village": raw.get("village", raw.get("village_name")),
                    "material": raw.get("waste_type", raw.get("waste_category")),
                    "quantity": raw.get("quantity", raw.get("waste_quantity")),
                    "unit": raw.get("unit", raw.get("quantity_unit")),
                    "date": raw["collection_date"],
                },
                "clean": {
                    "village": row["village_name"],
                    "material": row["waste_category_standardized"],
                    "quantity": row["quantity_kg"],
                    "unit": "kg",
                    "date": row["collection_date"],
                },
                "context": {
                    k: raw[k]
                    for k in ("latitude", "longitude", "households_registered", "households_served")
                    if k in raw
                },
                "suggestion": row.get("category_suggestion"),
                "stream": row.get("waste_stream_standardized"),
                "issues": findings[rid],
                "changes": changes[rid],
            }
        )
    return json_safe(
        dict(
            sample=sample,
            rows=rows,
            summary=result.summary(),
            quality=result.compare(),
            version=wdk.__version__,
            run=result.run_metadata["run_id"],
            fingerprint=result.run_metadata["input_sha256"],
            configured_threshold=result.config.anomaly.maximum
            if result.config.anomaly.enabled
            else None,
        )
    )


def exports(result) -> dict[str, bytes]:
    """Package this exact run, with redacted audit and no raw spreadsheet in the ZIP."""
    with tempfile.TemporaryDirectory(prefix="wdk-public-") as folder:
        bundle = result.export_bundle(Path(folder) / "results.zip", raw=False).read_bytes()
    files = {"source.csv": csv_bytes(result.original_data), "results.zip": bundle}
    with zipfile.ZipFile(io.BytesIO(bundle)) as z:
        for short, original in (
            ("cleaned.csv", "cleaned_data.csv"),
            ("findings.csv", "unresolved_issues.csv"),
            ("report.pdf", "quality_report.pdf"),
        ):
            name = f"WasteDataKit_Output/{original}"
            if name in z.namelist():
                files[short] = z.read(name)
    return files


def inline_files(result) -> dict:
    return {
        key: {"content": base64.b64encode(data).decode("ascii"), "type": FILES[key]}
        for key, data in exports(result).items()
    }
