"""Model construction, fitting and cross-validation."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from packages.process_contracts.schemas import CORE_PARAMETER_NAMES
from packages.process_modeling.model_registry import (
    build_model_specs as build_acceptance_model_specs,
)

from .evaluation import regression_metrics


@dataclass
class FitResult:
    """Container for one fitted model and its metadata."""

    material: str
    target: str
    model_name: str
    estimator: Any
    feature_columns: list[str]
    metrics: dict[str, float]
    predictions: pd.DataFrame
    process_type: str = "milling"


def build_model_specs(random_seed: int) -> dict[str, Any]:
    """Construct acceptance models from the shared registry plus legacy MLP."""
    specs = build_acceptance_model_specs(random_seed)
    specs["MLP"] = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            (
                "mlp",
                MLPRegressor(
                    hidden_layer_sizes=(32, 16),
                    max_iter=1500,
                    random_state=random_seed,
                    early_stopping=True,
                ),
            ),
        ]
    )
    return specs


def _cv_predictions(
    estimator: Any,
    x: pd.DataFrame,
    y: pd.Series,
    max_folds: int,
    random_seed: int,
    groups: pd.Series | None = None,
) -> tuple[np.ndarray, int]:
    """Generate Group-CV predictions without splitting repeated designs."""
    del random_seed  # GroupKFold is deterministic.
    group_values = (
        groups.astype(str)
        if groups is not None
        else x.astype(str).agg("|".join, axis=1)
    )
    folds = min(max_folds, int(group_values.nunique()))
    if folds < 2:
        return np.full(len(y), np.nan), 0
    cv = GroupKFold(n_splits=folds)
    return cross_val_predict(
        clone(estimator), x, y, cv=cv, groups=group_values, n_jobs=None
    ), folds


def fit_models_for_target(
    data: pd.DataFrame,
    material: str,
    target: str,
    feature_columns: list[str],
    random_seed: int,
    cv_max_folds: int,
    logger: logging.Logger,
    min_samples: int = 8,
    process_type: str = "milling",
) -> list[FitResult]:
    """Fit requested models for one process/material/target group."""
    target_values = pd.to_numeric(data[target], errors="coerce")
    subset = data.loc[target_values.notna() & data["valid_flag"].astype(bool)].copy()
    if not subset.empty:
        subset[target] = target_values.loc[subset.index]
    if len(subset) < min_samples:
        logger.warning(
            "Skipping %s / %s / %s: only %s valid samples; minimum is %s",
            process_type,
            material,
            target,
            len(subset),
            min_samples,
        )
        return []
    usable_features = [
        c for c in feature_columns if c in subset.columns and subset[c].notna().any()
    ]
    if not usable_features:
        logger.warning(
            "Skipping %s / %s / %s: no usable features", process_type, material, target
        )
        return []

    x = subset[usable_features]
    y = pd.to_numeric(subset[target], errors="coerce")
    group_columns = [name for name in CORE_PARAMETER_NAMES if name in subset.columns]
    if not group_columns:
        group_columns = usable_features
    groups = (
        subset["parameter_combination_id"].astype(str)
        if "parameter_combination_id" in subset.columns
        else subset[group_columns].astype(str).agg("|".join, axis=1)
    )
    specs = build_model_specs(random_seed)
    results: list[FitResult] = []
    for model_name, estimator in specs.items():
        try:
            cv_pred, folds = _cv_predictions(
                estimator, x, y, cv_max_folds, random_seed, groups
            )
            fitted = clone(estimator).fit(x, y)
            train_pred = fitted.predict(x)
            train_metrics = regression_metrics(y, train_pred)
            cv_metrics = (
                regression_metrics(y, cv_pred)
                if folds
                else {"MAE": np.nan, "RMSE": np.nan, "R2": np.nan}
            )
            metrics = {
                "MAE": train_metrics["MAE"],
                "RMSE": train_metrics["RMSE"],
                "R2": train_metrics["R2"],
                "CV_MAE": cv_metrics["MAE"],
                "CV_RMSE": cv_metrics["RMSE"],
                "CV_R2": cv_metrics["R2"],
                "n_samples": len(y),
                "n_features": len(usable_features),
                "cv_folds": int(folds),
            }
            pred_df = pd.DataFrame(
                {
                    "material": material,
                    "process_type": process_type,
                    "target": target,
                    "model": model_name,
                    "row_index": subset.index,
                    "y_true": y.to_numpy(),
                    "y_pred_train": train_pred,
                    "y_pred_cv": cv_pred,
                }
            )
            results.append(
                FitResult(
                    material,
                    target,
                    model_name,
                    fitted,
                    usable_features,
                    metrics,
                    pred_df,
                    process_type=process_type,
                )
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Skipping model %s for %s / %s / %s: %s",
                model_name,
                process_type,
                material,
                target,
                exc,
            )
    return results


def summarize_performance(results: list[FitResult]) -> pd.DataFrame:
    """Convert fitted model results to a performance table."""
    rows = []
    for result in results:
        row = {
            "process_type": result.process_type,
            "material": result.material,
            "target": result.target,
            "model": result.model_name,
        }
        row.update(result.metrics)
        rows.append(row)
    return pd.DataFrame(rows)


def select_best_models(
    results: list[FitResult],
) -> dict[tuple[str, str, str], FitResult]:
    """Select the best model for each process/material/target group by CV_RMSE."""
    best: dict[tuple[str, str, str], FitResult] = {}
    grouped: dict[tuple[str, str, str], list[FitResult]] = {}
    for result in results:
        grouped.setdefault(
            (result.process_type, result.material, result.target), []
        ).append(result)
    for key, items in grouped.items():
        candidates = [r for r in items if r.model_name != "MLP"] or items
        candidates = sorted(
            candidates,
            key=lambda r: (
                np.inf if pd.isna(r.metrics.get("CV_RMSE")) else r.metrics["CV_RMSE"],
                r.metrics["RMSE"],
            ),
        )
        best[key] = candidates[0]
    return best
