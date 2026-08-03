"""Smooth range preferences that never become hard constraints."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np

from packages.e2p.domain.evidence import EvidenceBundle
from packages.process_contracts.schemas import EvidenceClaimType

PRIOR_SPEC_VERSION = "e2p-soft-prior-v1"
STRENGTH_WEIGHT = {"strong": 1.0, "medium": 0.5, "weak": 0.25}


def compile_prior_spec(bundle: EvidenceBundle) -> dict:
    applicability = {item["evidence_id"]: item for item in bundle.applicability_results}
    preferences = []
    for item in bundle.accepted:
        if item.claim_type != EvidenceClaimType.RANGE_PREFERENCE or not item.parameter:
            continue
        level = str(applicability[item.evidence_id]["transfer_level"])
        preferences.append(
            {
                "evidence_id": item.evidence_id,
                "parameter": item.parameter,
                "lower": float(item.claim["lower"]),
                "upper": float(item.claim["upper"]),
                "strength": level,
                "fixed_weight": STRENGTH_WEIGHT[level],
            }
        )
    return {"prior_spec_version": PRIOR_SPEC_VERSION, "range_preferences": preferences}


def _smooth_range_penalty(values: np.ndarray, lower: float, upper: float) -> np.ndarray:
    width = max(upper - lower, np.finfo(float).eps)
    below = np.maximum(lower - values, 0) / width
    above = np.maximum(values - upper, 0) / width
    return -(below**2 + above**2)


def log_prior_score(
    candidates: Mapping[str, np.ndarray], prior_spec: dict
) -> np.ndarray:
    first = next(iter(candidates.values()))
    scores = np.zeros_like(np.asarray(first, dtype=float))
    for preference in prior_spec.get("range_preferences", []):
        values = np.asarray(candidates[preference["parameter"]], dtype=float)
        scores += float(preference["fixed_weight"]) * _smooth_range_penalty(
            values,
            float(preference["lower"]),
            float(preference["upper"]),
        )
    return scores


def decayed_evidence_weight(
    lambda_0: float, alpha: float, n_unique_designs: int
) -> float:
    return float(lambda_0 / (1 + alpha * n_unique_designs))
