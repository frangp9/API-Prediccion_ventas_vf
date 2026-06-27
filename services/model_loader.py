from __future__ import annotations

import json
import logging
import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib

from app.exceptions import ModelLoadError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CategoryArtifacts:
    """Artifacts exported by the notebook for one product category."""

    category: str
    model: Any
    scaler: Any
    config: dict[str, Any]


@dataclass(frozen=True)
class ModelRegistry:
    """In-memory registry of all category-specific models."""

    artifacts_by_category: dict[str, CategoryArtifacts]

    @property
    def categories(self) -> list[str]:
        return sorted(self.artifacts_by_category.keys())

    def get(self, category: str) -> CategoryArtifacts:
        try:
            return self.artifacts_by_category[category]
        except KeyError as exc:
            raise ModelLoadError(
                f"Category '{category}' is not loaded. Available: {', '.join(self.categories)}"
            ) from exc


class ModelLoader:
    """Load one Keras model, scaler and config per category exactly once."""

    REQUIRED_CATEGORY_DIRS = ("Gel", "Inyectables", "Tabletas")

    def __init__(self, model_base_dir: Path) -> None:
        self.model_base_dir = model_base_dir
        self._registry: ModelRegistry | None = None

    def load(self) -> ModelRegistry:
        """Load all category models or return cached registry."""

        if self._registry is not None:
            return self._registry

        if not self.model_base_dir.exists():
            raise ModelLoadError(
                f"Model base directory not found: {self.model_base_dir}. "
                "Run the notebook export cell and copy exported_models/ into models/."
            )

        logger.info("Loading category models from %s", self.model_base_dir)
        artifacts: dict[str, CategoryArtifacts] = {}
        for category in self.REQUIRED_CATEGORY_DIRS:
            category_dir = self.model_base_dir / category
            artifacts[category] = self._load_category(category, category_dir)

        self._registry = ModelRegistry(artifacts_by_category=artifacts)
        logger.info("Loaded category models: %s", ", ".join(self._registry.categories))
        return self._registry

    def is_loaded(self) -> bool:
        """Return whether models are already loaded."""

        return self._registry is not None

    def _load_category(self, category: str, category_dir: Path) -> CategoryArtifacts:
        model_path = category_dir / "model.keras"
        scaler_path = category_dir / "scaler.pkl"
        config_path = category_dir / "config.json"

        missing = [path for path in [model_path, scaler_path, config_path] if not path.exists()]
        if missing:
            raise ModelLoadError(
                f"Missing artifacts for category '{category}': "
                f"{', '.join(str(path) for path in missing)}"
            )

        config = self._load_config(config_path)
        scaler = self._load_scaler(scaler_path)
        model = self._load_keras_model(model_path)
        return CategoryArtifacts(category=category, model=model, scaler=scaler, config=config)

    @staticmethod
    def _load_config(path: Path) -> dict[str, Any]:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise ModelLoadError(f"Unable to load config {path}: {exc}") from exc

    @staticmethod
    def _load_scaler(path: Path) -> Any:
        try:
            return joblib.load(path)
        except Exception as exc:
            logger.warning("joblib could not load scaler %s, trying pickle: %s", path, exc)
            try:
                with path.open("rb") as file:
                    return pickle.load(file)
            except Exception as pickle_exc:
                raise ModelLoadError(f"Unable to load scaler {path}: {pickle_exc}") from pickle_exc

    @staticmethod
    def _load_keras_model(path: Path) -> Any:
        try:
            import tensorflow as tf

            return tf.keras.models.load_model(path)
        except Exception as exc:
            raise ModelLoadError(f"Unable to load Keras model {path}: {exc}") from exc
