"""Audit transformations independently of application logs."""

import pandas as pd

from .utils import ID, now, scalar


class Audit:
    def __init__(self, run_id: str, config_ref: str):
        self.run_id, self.config_ref = run_id, config_ref
        self.rows: list[dict] = []
        self.stages: list[str] = []

    def event(
        self,
        rid,
        source,
        dest,
        operation,
        old,
        new,
        reason,
        method="deterministic",
        status="applied",
        rule=None,
        output=None,
    ):
        self.rows.append(
            dict(
                event_id=len(self.rows) + 1,
                run_id=self.run_id,
                source_row_id=rid,
                output_row_id=output or rid,
                source_column=source,
                output_column=dest,
                operation=operation,
                rule_id=rule,
                original_value=scalar(old),
                transformed_value=scalar(new),
                reason=reason,
                method=method,
                review_status=status,
                decision_source="reviewer" if method == "manual" else "configuration",
                timestamp=now(),
                configuration_reference=self.config_ref,
            )
        )

    def diff(self, initial, final, operation, reason, method="deterministic"):
        self.stages.append(operation)
        for k in final:
            if k == ID or k == "geometry":
                continue
            if k not in initial:
                self.event(
                    None,
                    None,
                    k,
                    operation,
                    None,
                    None,
                    f"{reason}. Derived column for {len(final)} observations.",
                    method,
                )
                continue
            old, new = initial[k], final[k]
            if old.equals(new):
                continue
            change = (old.astype("string").ne(new.astype("string")).fillna(True)) & ~(
                old.isna() & new.isna()
            )
            for rid, a, b in zip(final.loc[change, ID], old[change], new[change]):
                self.event(rid, k, k, operation, a, b, reason, method)

    def frame(self):
        return pd.DataFrame(
            self.rows,
            columns=[
                "event_id",
                "run_id",
                "source_row_id",
                "output_row_id",
                "source_column",
                "output_column",
                "operation",
                "rule_id",
                "original_value",
                "transformed_value",
                "reason",
                "method",
                "review_status",
                "decision_source",
                "timestamp",
                "configuration_reference",
            ],
        )
