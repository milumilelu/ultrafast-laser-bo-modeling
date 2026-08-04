"""Prior 编译的唯一权威：approved prior / EvidenceBundle → PriorSpec。

BO 只认识 PriorSpec；任何"知识→先验"的转换都必须经过本模块，
禁止在建模/BO 内部自行编译知识（approval_id / review_status / RAG chunk
均为 E2P 上游概念）。
"""

from __future__ import annotations

from typing import Any

from ultrafast_e2p.application.soft_prior import (
    PRIOR_SPEC_VERSION,
)
from ultrafast_e2p.application.soft_prior import (
    compile_prior_spec as compile_from_bundle,
)
from ultrafast_e2p.domain.evidence import EvidenceBundle

__all__ = ["PRIOR_SPEC_VERSION", "compile_from_approved_priors", "compile_from_bundle"]


def compile_from_approved_priors(
    bounds: dict[str, list[float]],
    priors: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[str], list[dict[str, Any]]]:
    """approved prior（治理对象）→ E2P PriorSpec。

    只编译与机器边界有交集的区间偏好；先验只影响候选排序，
    绝不删除合法机器空间（与 E2P Soft Prior 原则一致）。
    """
    preferences = []
    approval_ids: list[str] = []
    trace: list[dict[str, Any]] = []
    for prior in priors:
        approval_id = prior.get("approval_id")
        parameter = prior.get("parameter_name")
        if not approval_id:
            trace.append({"step": "knowledge_prior", "status": "ignored_unapproved"})
            continue
        if parameter not in bounds:
            trace.append(
                {
                    "step": "knowledge_prior",
                    "status": "ignored_unknown_parameter",
                    "approval_id": approval_id,
                }
            )
            continue
        try:
            lower = float(prior["lower_bound"])
            upper = float(prior["upper_bound"])
        except (KeyError, TypeError, ValueError):
            trace.append(
                {
                    "step": "knowledge_prior",
                    "status": "ignored_invalid",
                    "approval_id": approval_id,
                }
            )
            continue
        machine_lower, machine_upper = bounds[parameter]
        intersection = [max(machine_lower, lower), min(machine_upper, upper)]
        if intersection[0] > intersection[1]:
            trace.append(
                {
                    "step": "knowledge_prior",
                    "status": "ignored_outside_machine_bounds",
                    "approval_id": approval_id,
                    "parameter": parameter,
                }
            )
            continue
        # approval ≠ strength：审批只是权限门（permission），
        # 转移强度（epistemic confidence）必须独立提供；
        # 未提供时使用中性 medium（0.5），绝不默认 strong。
        strength = prior.get("transfer_strength") or "medium"
        weight = {"strong": 1.0, "medium": 0.5, "weak": 0.25}.get(strength, 0.5)
        preferences.append(
            {
                "claim_id": str(approval_id),
                "parameter": parameter,
                "lower": float(intersection[0]),
                "upper": float(intersection[1]),
                "strength": strength,
                "fixed_weight": weight,
                "semantic_role": "approved_prior",
            }
        )
        approval_ids.append(str(approval_id))
        trace.append(
            {
                "step": "knowledge_prior",
                "status": "applied_soft",
                "approval_id": approval_id,
                "parameter": parameter,
                "intersection": intersection,
            }
        )
    prior_spec = {
        "prior_spec_version": PRIOR_SPEC_VERSION,
        "range_preferences": preferences,
    }
    return prior_spec, approval_ids, trace


def compile_from_evidence(
    task: dict[str, Any], claims: list[Any]
) -> tuple[EvidenceBundle, dict[str, Any]]:
    """EvidenceClaim[] → EvidenceBundle → PriorSpec（完整治理链）。"""
    from ultrafast_e2p.application.evidence_compiler import compile_evidence

    bundle = compile_evidence(task, claims)
    return bundle, compile_from_bundle(bundle)
