"""Compile reviewed evidence without inventing statistical prior parameters."""

from __future__ import annotations

from packages.e2p.domain.evidence import EvidenceBundle
from packages.process_contracts.schemas import Evidence, TaskScope

from .applicability import assess_applicability


def compile_evidence(task: TaskScope, candidates: list[Evidence]) -> EvidenceBundle:
    bundle = EvidenceBundle(candidates=list(candidates))
    for item in candidates:
        applicability = assess_applicability(task, item.scope)
        bundle.applicability_results.append(
            {"evidence_id": item.evidence_id, **applicability}
        )
        if item.review_status != "approved":
            bundle.rejected.append(
                {
                    "evidence_id": item.evidence_id,
                    "reason": f"review_status_{item.review_status}",
                }
            )
        elif applicability["transfer_level"] == "none":
            bundle.rejected.append(
                {"evidence_id": item.evidence_id, "reason": "scope_incompatible"}
            )
        else:
            bundle.accepted.append(item)
    return bundle
