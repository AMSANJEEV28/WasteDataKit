"""Self-contained HTML, optional paged PDF and manifested evidence bundles."""

import tempfile
import zipfile
from pathlib import Path

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

from ..exceptions import ExportError, OptionalDependencyError
from ..io import write_table
from ..utils import digest, dump, require


def render(result) -> str:
    r = result
    m = r.run_metadata
    issues = r.unresolved_issues
    rules = r.validation_results.rules
    findings = []
    for rid, count in issues.rule_id.value_counts().items():
        found = rules[rules.rule_id == rid]
        findings.append(
            (
                rid,
                found.scope.iloc[0] if len(found) else "Review",
                found.name.iloc[0]
                if len(found) and rid.startswith("WDK-")
                else "Check issue table",
                count,
            )
        )
    d = r.cleaned_data
    details = [
        (
            "Rule execution",
            f"{int(rules.evaluated.sum())} evaluated checks, {(rules.status == 'skipped').sum()} skipped rules, {(rules.status == 'evaluation error').sum()} evaluation errors",
        ),
        (
            "Duplicate candidates",
            str(r.duplicates.group_id.nunique()) + " groups"
            if len(r.duplicates)
            else "No candidate groups recorded",
        ),
        ("Exclusions", len(r.excluded_records)),
        (
            "Unit handling",
            str(d.unit_status.value_counts().to_dict()) if "unit_status" in d else "Not assessed",
        ),
        (
            "Material matching",
            str(d.category_match_method.value_counts().to_dict())
            if "category_match_method" in d
            else "Not assessed",
        ),
        (
            "Anomaly methods",
            ", ".join(r.config.anomaly.methods) + f" · {(r.anomalies.executed > 0).sum()} assessed"
            if len(r.anomalies)
            else "Not assessed",
        ),
        (
            "Features",
            int((r.feature_metadata.status == "computed").sum())
            if len(r.feature_metadata)
            else "Not requested",
        ),
        (
            "Transformations",
            f"{m['applied_changes']} cell events, {len(r.imputed_values)} imputations",
        ),
    ]
    if "instrument_status" in m:
        summary = ", ".join(
            f"{key} ({count})" for key, count in sorted(m["instrument_status"].items())
        )
        details.append(
            (
                "Dated instrument checks",
                (summary or "No readings") + ". Verify the source convention before acting.",
            )
        )
    if "unit_scale_review" in m:
        review = m["unit_scale_review"]
        reasons = ", ".join(
            f"{status} ({count})"
            for status, count in sorted(m["unit_scale_status"].items())
            if status not in ("checked", "review low", "review high")
        )
        details.append(
            (
                "Unit scale review",
                f"{review['assessed_rows']} rows assessed, {review['flagged_rows']} flagged before "
                f"review, {review['unassessed_rows']} unassessed."
                + (f" Reasons include {reasons}." if reasons else "")
                + " Check source evidence before changing any unit.",
            )
        )
    for scope in ["Time", "Measurement", "Geography", "Operations", "Material balance"]:
        subset = rules[rules.scope == scope]
        details.append(
            (scope, f"{subset.failed.sum()} failed of {subset.evaluated.sum()} evaluated checks")
        )
    reproducibility = [
        ("Run ID", m["run_id"]),
        ("Started (UTC)", m["started"]),
        ("Duration", f"{m['duration_seconds']:.3f} s"),
        ("Python", m["environment"]["python"].split()[0]),
        ("Seed", m["seed"]),
        ("Taxonomy / rules", f"{m['taxonomy_version']} / {m['rule_version']}"),
        ("Date convention", str(r.config.dates.dayfirst)),
        ("Source SHA-256", m["input_sha256"]),
        ("Config SHA-256", m["configuration_sha256"]),
        ("Sequence", " → ".join(m["sequence"])),
        ("Libraries", ", ".join(f"{k} {v}" for k, v in m["environment"]["dependencies"].items())),
    ]
    plots = []
    if r.config.report.include_charts:
        from .charts import charts

        try:
            plots = charts(r)
        except OptionalDependencyError:
            m["skips"].append("Install report extra for static charts.")
    env = Environment(
        loader=FileSystemLoader(Path(__file__).parent), autoescape=select_autoescape(["html"])
    )
    return env.get_template("report.html").render(
        title=m["source"]["name"]
        if r.config.report.include_sensitive_values
        else r.config.general.name,
        meta=m,
        summary=r.summary(),
        critical=int(issues.severity.eq("critical").sum()),
        before=r.quality_before,
        after=r.quality_after,
        comparable=r.compare()["comparable"],
        fmt=lambda v: "—" if v is None else f"{v:.2f}",
        details=details,
        missing=sum(f["missing"] for f in m["profile"]["fields"].values()),
        severity=" · ".join(f"{k.title()} {v}" for k, v in issues.severity.value_counts().items())
        or "None",
        findings=findings,
        reproducibility=reproducibility,
        plots=plots,
    )


def report(result, path, overwrite=False, html=None) -> Path:
    p = Path(path)
    if p.exists() and not overwrite:
        raise ExportError("Choose a new report filename.")
    p.parent.mkdir(exist_ok=True, parents=True)
    body = html or render(result)
    if p.suffix == ".html":
        p.write_text(body, encoding="utf8")
    elif p.suffix == ".pdf":
        require("weasyprint", "report").HTML(string=body).write_pdf(p)
    else:
        raise ExportError("Reports support .html or .pdf.")
    return p


def audit(r, path, redact=True):
    a = r.audit_log.copy()
    if redact:
        a[["original_value", "transformed_value", "reason"]] = "[redacted]"
    p = Path(path)
    if p.exists():
        raise ExportError("Choose a new audit path.")
    if p.suffix == ".json":
        p.write_text(dump(a), encoding="utf8")
    else:
        write_table(a, p)
    return p


def tables(r):
    return {
        "cleaned_data": r.cleaned_data,
        "flagged_records": r.flagged_records,
        "unresolved_issues": r.unresolved_issues,
        "excluded_records": r.excluded_records,
        "duplicate_groups": r.duplicates,
        "anomaly_results": r.anomalies,
        "imputed_values": r.imputed_values,
        "column_mapping": r.column_mapping,
        "category_mapping": r.category_mapping,
        "rule_results": r.validation_results.rules,
        "feature_dictionary": r.feature_metadata,
        "quality_dimensions": pd.DataFrame(
            {
                "source": r.quality_before.get("dimensions", {}),
                "processed": r.quality_after.get("dimensions", {}),
                "effective_weight": r.quality_after.get("effective_weights", {}),
            }
        )
        .rename_axis("dimension")
        .reset_index(),
        "malformed_lines": pd.DataFrame(r.run_metadata["source"].get("malformed", [])),
    }


def export(r, directory, overwrite=False, raw=False) -> Path:
    """Write a new bundle directory. Raw exports contain source values and require care."""
    p = Path(directory)
    if p.exists() and any(p.iterdir()):
        if not overwrite:
            raise ExportError(
                "Choose an empty directory or explicitly overwrite a previous WDK export."
            )
        if not (p / "manifest.json").is_file():
            raise ExportError("Will only replace recognised WDK output directories.")
        with tempfile.TemporaryDirectory(dir=p.parent) as tmp:
            staging = export(r, tmp, raw=raw)
            import json

            prior = json.loads((p / "manifest.json").read_text(encoding="utf8"))
            members = set(prior["files"]) | {"manifest.json"}
            if any(f.name not in members or not f.is_file() or f.is_symlink() for f in p.iterdir()):
                raise ExportError("Unrelated files present. Use a new folder.")
            for f in staging.iterdir():
                f.replace(p / f.name)
            for f in p.iterdir():
                if f.name in members and f.name not in r.run_metadata["exported_outputs"]:
                    f.unlink()
        return p
    p.mkdir(parents=True, exist_ok=True)
    omitted = {}
    cfg = r.config
    for name, frame in tables(r).items():
        if frame.empty:
            omitted[name] = "No applicable rows"
        elif cfg.export.csv:
            write_table(frame, p / (name + ".csv"))
        else:
            omitted[name] = "CSV disabled"
    if cfg.export.json_data:
        (p / "quality_summary.json").write_text(dump(r.compare()), encoding="utf8")
        write_table(r.cleaned_data, p / "cleaned_data.json")
    if cfg.export.excel:
        dictionary = pd.DataFrame(
            [
                dict(
                    field=k,
                    dtype=str(r.cleaned_data[k].dtype),
                    missing=int(r.cleaned_data[k].isna().sum()),
                    origin="source or mapped"
                    if k in set(r.column_mapping.suggested) | set(r.column_mapping.original)
                    else "derived",
                )
                for k in r.cleaned_data
            ]
        )
        write_table(dictionary, p / "data_dictionary.xlsx")
    if cfg.export.include_audit_log:
        audit(r, p / "transformation_log.json", not raw)
        audit(r, p / "transformation_log.csv", not raw)
    if raw:
        write_table(r.original_data, p / "original_raw.csv", raw=True)
    (p / "pipeline_config.yaml").write_text(cfg.yaml(), encoding="utf8")
    html = render(r) if cfg.report.html or cfg.report.pdf else None
    if cfg.report.html:
        report(r, p / "quality_report.html", html=html)
    if cfg.report.pdf:
        try:
            report(r, p / "quality_report.pdf", html=html)
        except OptionalDependencyError as e:
            omitted["quality_report.pdf"] = str(e)
    (p / "README.txt").write_text(
        "WasteDataKit research output. Review flagged rows before analysis.\nSpreadsheets escape formula-like text. JSON preserves data values.\nThis bundle can contain sensitive data, decisions and local configuration. Protect access.\nAudit values "
        + ("included. Do not open raw CSV in spreadsheet software." if raw else "redacted.")
        + "\nKeep the source file and referenced layers separately for reruns.",
        encoding="utf8",
    )
    r.run_metadata["exported_outputs"] = sorted(
        [f.name for f in p.iterdir()] + ["manifest.json", "run_metadata.json"]
    )
    meta = r.run_metadata.copy()
    if not raw:
        meta["profile"] = {
            **meta["profile"],
            "fields": {
                k: {m: x for m, x in v.items() if m != "top"}
                for k, v in meta["profile"]["fields"].items()
            },
        }
        meta["source"] = {k: v for k, v in meta["source"].items() if k != "malformed"}
    (p / "run_metadata.json").write_text(dump(meta), encoding="utf8")
    (p / "manifest.json").write_text(
        dump(
            {
                "files": {f.name: digest(f.read_bytes()) for f in sorted(p.iterdir())},
                "omitted": omitted,
                "raw": raw,
            }
        ),
        encoding="utf8",
    )
    return p


def bundle(r, path, overwrite=False, raw=False) -> Path:
    p = Path(path)
    if p.exists() and not overwrite:
        raise ExportError("Choose a new ZIP path.")
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = export(r, tmp, raw=raw)
        with zipfile.ZipFile(p, "w" if overwrite else "x", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(folder.iterdir()):
                z.write(f, "WasteDataKit_Output/" + f.name)
    return p
