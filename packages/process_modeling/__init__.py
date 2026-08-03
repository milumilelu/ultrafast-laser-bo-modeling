"""Model registry and deterministic Group-CV selection."""

from .model_registry import ACCEPTANCE_MODELS, build_model, build_model_specs
from .model_selection import ModelSelectionResult, group_cv_splits, select_model

__all__ = [
    "ACCEPTANCE_MODELS",
    "ModelSelectionResult",
    "build_model",
    "build_model_specs",
    "group_cv_splits",
    "select_model",
]
