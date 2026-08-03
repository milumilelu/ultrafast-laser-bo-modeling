"""Deterministic Evidence scope applicability rules."""

from __future__ import annotations

from packages.process_contracts.schemas import EvidenceScope, TaskScope


def _match(task_value: str | None, evidence_value: str | None) -> bool | None:
    if evidence_value is None:
        return None
    return task_value == evidence_value


def assess_applicability(
    task: TaskScope, evidence: EvidenceScope
) -> dict[str, bool | str | None]:
    result: dict[str, bool | str | None] = {
        "material_match": _match(task.material, evidence.material),
        "laser_type_match": _match(task.laser_type, evidence.laser_type),
        "geometry_match": _match(task.geometry_type, evidence.geometry_type),
        "equipment_match": _match(task.equipment_id, evidence.equipment_id),
        "target_match": _match(task.target, evidence.target),
    }
    incompatible = any(
        result[key] is False
        for key in ("laser_type_match", "geometry_match", "target_match")
    )
    if incompatible:
        transfer = "none"
    elif all(
        result[key] is True
        for key in (
            "material_match",
            "laser_type_match",
            "geometry_match",
            "equipment_match",
            "target_match",
        )
    ):
        transfer = "strong"
    elif (
        result["material_match"] is True
        and result["laser_type_match"] is True
        and result["geometry_match"] is True
    ):
        transfer = "medium" if result["equipment_match"] is False else "strong"
    else:
        transfer = "weak"
    result["transfer_level"] = transfer
    return result
