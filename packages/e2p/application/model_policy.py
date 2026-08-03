"""Rule-based E2P model policy; Group-CV remains the final authority."""

from __future__ import annotations

from packages.e2p.domain.evidence import EvidenceBundle
from packages.process_contracts.schemas import DataProfile, EvidenceClaimType, TaskScope
from packages.process_modeling.model_registry import ACCEPTANCE_MODELS

MODEL_POLICY_VERSION = "e2p-model-policy-v1"


def decide_model_policy(
    task: TaskScope,
    profile: DataProfile,
    bundle: EvidenceBundle,
    configured_candidates: list[str] | None = None,
) -> dict:
    candidates = configured_candidates or list(ACCEPTANCE_MODELS)
    unsupported = set(candidates).difference(ACCEPTANCE_MODELS)
    if unsupported:
        raise ValueError(
            f"model policy contains unsupported candidates: {sorted(unsupported)}"
        )
    preferred = (
        ["GPR", "RSM"]
        if profile.n_unique_designs < 30
        else ["RandomForest", "HistGradientBoosting", "GPR"]
    )
    reasons = ["low_dimensional_continuous_input", "bo_downstream"]
    if profile.n_unique_designs < 30:
        reasons.append("small_sample")
    else:
        reasons.append("moderate_or_large_sample")
    claim_types = {item.claim_type for item in bundle.accepted}
    interpretability = bool(
        claim_types.intersection(
            {
                EvidenceClaimType.PARAMETER_DIRECTION,
                EvidenceClaimType.RELATIVE_IMPORTANCE,
            }
        )
    )
    if interpretability:
        preferred = ["RSM", *[name for name in preferred if name != "RSM"]]
        reasons.append("interpretable_evidence_alignment")
    historical_preferences = [
        item.claim.get("model")
        for item in bundle.accepted
        if item.claim_type == EvidenceClaimType.HISTORICAL_MODEL
        and item.claim.get("model") in candidates
    ]
    if historical_preferences:
        preferred = list(dict.fromkeys([*historical_preferences, *preferred]))
        reasons.append("approved_historical_model_evidence")
    return {
        "model_policy_version": MODEL_POLICY_VERSION,
        "candidate_models": candidates,
        "preferred_models": preferred,
        "requirements": {
            "uncertainty_required": True,
            "interpretability_preferred": interpretability,
        },
        "reason_codes": reasons,
        "final_selection_rule": "Group-CV by RMSE, then MAE; policy does not select the final model",
        "scope": task.model_dump(mode="json"),
    }
