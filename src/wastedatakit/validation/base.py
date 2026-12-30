"""Explicit Python validation extensions. No string evaluation."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

import pandas as pd


@dataclass
class RuleResult:
    mask: pd.Series
    message: str

    @classmethod
    def from_mask(cls, mask: pd.Series, message: str):
        return cls(mask, message)


class Rule(ABC):
    rule_id: str
    required_columns: list[str] = []
    severity = "warning"
    dimension = "validity"
    version = "1"
    grains: tuple[str, ...] = ()

    @abstractmethod
    def evaluate(self, data: pd.DataFrame) -> RuleResult:
        """Return an index-aligned mask, True for failure and NA for unknown."""


@dataclass
class ValidationResult:
    rules: pd.DataFrame
    issues: pd.DataFrame

    def summary(self) -> dict:
        return {
            "outcomes": self.rules.status.value_counts().to_dict(),
            "issues": len(self.issues),
            "severity": self.issues.severity.value_counts().to_dict(),
        }

    def explain(self, rule_id: str) -> dict:
        return self.rules.set_index("rule_id").loc[rule_id].to_dict()
