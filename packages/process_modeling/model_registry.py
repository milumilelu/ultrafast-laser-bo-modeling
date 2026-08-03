"""Single source of truth for Topic2 acceptance model construction."""

from __future__ import annotations

from typing import Any

from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

ACCEPTANCE_MODELS = ("RSM", "GPR", "RandomForest", "HistGradientBoosting")


def build_model(name: str, random_seed: int = 42) -> Any:
    if name == "RSM":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("poly", PolynomialFeatures(degree=2, include_bias=False)),
                ("ridge", Ridge(alpha=1.0)),
            ]
        )
    if name == "GPR":
        kernel = ConstantKernel(1.0, (1e-3, 1e3)) * Matern(
            length_scale=1.0, nu=2.5
        ) + WhiteKernel(
            noise_level=1e-3,
            noise_level_bounds=(1e-8, 1e1),
        )
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                (
                    "gpr",
                    GaussianProcessRegressor(
                        kernel=kernel,
                        normalize_y=True,
                        random_state=random_seed,
                        n_restarts_optimizer=0,
                    ),
                ),
            ]
        )
    if name == "RandomForest":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "rf",
                    RandomForestRegressor(
                        n_estimators=200,
                        min_samples_leaf=2,
                        random_state=random_seed,
                        n_jobs=1,
                    ),
                ),
            ]
        )
    if name == "HistGradientBoosting":
        return Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "boosting",
                    HistGradientBoostingRegressor(
                        max_iter=200,
                        learning_rate=0.05,
                        random_state=random_seed,
                    ),
                ),
            ]
        )
    raise KeyError(f"unknown model: {name}")


def build_model_specs(
    random_seed: int = 42, names: list[str] | tuple[str, ...] | None = None
) -> dict[str, Any]:
    selected = names or ACCEPTANCE_MODELS
    unknown = set(selected).difference(ACCEPTANCE_MODELS)
    if unknown:
        raise ValueError(f"unsupported acceptance models: {sorted(unknown)}")
    return {name: build_model(name, random_seed) for name in selected}


def supports_uncertainty(name: str) -> bool:
    return name == "GPR"
