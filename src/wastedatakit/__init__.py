"""WasteDataKit public interface."""

from ._version import __version__ as __version__
from .anomaly import Detector, detect_anomalies
from .batch import load_many
from .config import Config
from .features import engineer
from .geo import aggregate_opz, geodesic, validate_geo
from .io import load, load_sheets, profile, sheets, write_table
from .missing import GroupImputer, impute, missing_profile
from .pipeline import Pipeline, clean, validate
from .populations import reporting_coverage
from .preprocessing.categories import standardize_categories
from .preprocessing.columns import standardize_columns
from .preprocessing.dates import parse_date
from .preprocessing.duplicates import detect_duplicates
from .preprocessing.scale import review_unit_scale
from .preprocessing.text import normalize_text
from .preprocessing.units import convert_units, convert_value, parse_number
from .quality import quality_score, sensitivity
from .synthetic import generate_synthetic, synthetic_geo

__all__ = [
    "Config",
    "Detector",
    "GroupImputer",
    "Pipeline",
    "aggregate_opz",
    "clean",
    "convert_units",
    "convert_value",
    "detect_anomalies",
    "detect_duplicates",
    "engineer",
    "generate_synthetic",
    "geodesic",
    "impute",
    "load",
    "load_many",
    "load_sheets",
    "missing_profile",
    "normalize_text",
    "parse_date",
    "parse_number",
    "profile",
    "quality_score",
    "reporting_coverage",
    "review_unit_scale",
    "sensitivity",
    "sheets",
    "standardize_categories",
    "standardize_columns",
    "synthetic_geo",
    "validate",
    "validate_geo",
    "write_table",
]
