class ModelLoadError(RuntimeError):
    """Raised when a required model artifact cannot be loaded."""


class PredictionError(RuntimeError):
    """Raised when the prediction workflow fails."""


class ValidationError(ValueError):
    """Raised when domain input validation fails."""
