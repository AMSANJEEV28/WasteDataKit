"""Recoverable toolkit errors."""


class WasteDataKitError(Exception):
    """Base error for toolkit operations."""


class DatasetLoadError(WasteDataKitError):
    """Input could not be decoded. Check file type and reader settings."""


class UnsupportedFileTypeError(DatasetLoadError):
    """Select a supported tabular or geospatial file."""


class InvalidEncodingError(DatasetLoadError):
    """Specify a different encoding."""


class SchemaConflictError(WasteDataKitError):
    """Review columns and reserved field names."""


class ColumnMappingError(WasteDataKitError):
    """Supply a unique mapping or resolve a collision."""


class InvalidUnitError(WasteDataKitError):
    """Review dimensions or declare a regional mapping."""


class ConfigurationError(WasteDataKitError):
    """Correct the configuration before retrying."""


class InsufficientDataError(WasteDataKitError):
    """Supply more complete observations."""


class SpatialValidationError(WasteDataKitError):
    """Check CRS and geometry inputs."""


class ExportError(WasteDataKitError):
    """Check target path and export format."""


class OptionalDependencyError(WasteDataKitError):
    """Install the relevant extra."""
