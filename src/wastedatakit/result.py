"""Result object and source restoration."""

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .config import Config
from .exceptions import ExportError
from .geo import SpatialResult
from .io import write_table
from .utils import ID
from .validation.base import ValidationResult


@dataclass
class Result:
    _source: pd.DataFrame
    cleaned_data: pd.DataFrame
    config: Config
    run_metadata: dict
    validation_results: ValidationResult = field(
        default_factory=lambda: ValidationResult(pd.DataFrame(), pd.DataFrame())
    )
    quality_before: dict = field(default_factory=dict)
    quality_after: dict = field(default_factory=dict)
    audit_log: pd.DataFrame = field(default_factory=pd.DataFrame)
    column_mapping: pd.DataFrame = field(default_factory=pd.DataFrame)
    category_mapping: pd.DataFrame = field(default_factory=pd.DataFrame)
    duplicates: pd.DataFrame = field(default_factory=pd.DataFrame)
    anomalies: pd.DataFrame = field(default_factory=pd.DataFrame)
    feature_metadata: pd.DataFrame = field(default_factory=pd.DataFrame)
    unresolved_issues: pd.DataFrame = field(default_factory=pd.DataFrame)
    excluded_records: pd.DataFrame = field(default_factory=pd.DataFrame)
    imputed_values: pd.DataFrame = field(default_factory=pd.DataFrame)
    spatial: SpatialResult | None = None

    @property
    def original_data(self) -> pd.DataFrame:
        """Return a copy of the loaded table before mapping or corrections."""
        return self._source.copy(deep=True)

    def restore(self) -> pd.DataFrame:
        """Recover the original table in source row order."""
        return self.original_data

    @property
    def quality_score(self) -> float | None:
        """Return the processed WDQS or None when unavailable."""
        return self.quality_after.get("score")

    @property
    def flagged_records(self) -> pd.DataFrame:
        """Select retained records with at least one open issue."""
        return self.cleaned_data[self.cleaned_data[ID].isin(self.unresolved_issues.get(ID, []))]

    def summary(self) -> dict:
        """Return row counts, open findings and the processed score."""
        return dict(
            rows=len(self.cleaned_data),
            original_rows=len(self._source),
            flagged=len(self.flagged_records),
            issues=len(self.unresolved_issues),
            quality_score=self.quality_score,
        )

    def compare(self) -> dict:
        """Compare measured quality and flag changes to population or dimensions."""
        return {
            "before": self.quality_before,
            "after": self.quality_after,
            "excluded": len(self.excluded_records),
            "comparable": not len(self.excluded_records)
            and self.quality_before.get("applicable") == self.quality_after.get("applicable"),
        }

    def explain_row(self, row_id: str) -> dict:
        """Look up events, open issues and retained data by internal row ID."""
        return {
            k: x[x[col] == row_id]
            for k, x, col in [
                ("events", self.audit_log, "source_row_id"),
                ("issues", self.unresolved_issues, ID),
                ("data", self.cleaned_data, ID),
            ]
            if col in x
        }

    def explain_rule(self, rule_id: str) -> dict:
        """Return the rule definition and execution counts by ID."""
        return self.validation_results.explain(rule_id)

    def _protect(self, path):
        if str(Path(path).resolve()) in [
            self._source.attrs.get("_wdk_path"),
            *self._source.attrs.get("_wdk_paths", []),
        ]:
            raise ExportError("An output must never replace the source dataset.")

    def export_csv(self, path: str | Path, **opts) -> Path:
        """Save the current table with spreadsheet text protection by default."""
        self._protect(path)
        return write_table(self.cleaned_data, path, **opts)

    def export_excel(self, path: str | Path, **opts) -> Path:
        """Save the current table to an XLSX workbook."""
        self._protect(path)
        return write_table(self.cleaned_data, path, **opts)

    def export(self, directory: str | Path, **opts) -> Path:
        """Create a manifested evidence directory, omitting inapplicable tables."""
        from .reporting import export

        source = self._source.attrs.get("_wdk_path")
        if any(
            s and Path(s).parent == Path(directory).resolve()
            for s in [source, *self._source.attrs.get("_wdk_paths", [])]
        ):
            raise ExportError("Use a separate export directory to protect the source dataset.")
        return export(self, directory, **opts)

    def export_report(self, path: str | Path, **opts) -> Path:
        """Render the offline HTML or paged PDF selected by suffix."""
        from .reporting import report

        self._protect(path)
        return report(self, path, **opts)

    def export_audit(self, path: str | Path, redact=True) -> Path:
        """Save a JSON or tabular event log with optional value redaction."""
        from .reporting import audit

        return audit(self, path, redact)

    def export_bundle(self, path: str | Path, **opts) -> Path:
        """Create a ZIP containing the evidence directory."""
        from .reporting import bundle

        self._protect(path)
        return bundle(self, path, **opts)
