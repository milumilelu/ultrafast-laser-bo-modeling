"""E2P-Lite 1.0 Definition of Done：十条验收测试。

1. pending Evidence 永远不能进入 PriorSpec
2. scope 不兼容 Evidence 必须 rejected
3. 不同设备 Evidence 降级为 weak/medium，不能伪装成 strong
4. EvidenceClaim → PriorSpec → E2P Run 完整可追溯（含文献页码/来源）
5. ModelPolicy 可改变候选集合，但不能直接决定 winner
6. 最终模型必须来自 Group-CV
7. E2P SearchPrior 可改变早期推荐点
8. 错误 SearchPrior 不能删除任何合法机器空间
9. 数据增加后 Prior 影响必须衰减
10. 数据与 Evidence 冲突时，其影响比单纯时间衰减更快下降
"""

from __future__ import annotations

import pytest

from packages.e2p.application.soft_prior import decayed_evidence_weight


def _range_evidence(material="SiC", equipment_id="EQ-TEST-FS", review_status="approved"):
    return {
        "evidence_id": "E-DOD-001",
        "source_type": "literature",
        "claim_type": "range_preference",
        "parameter": "frequency_kHz",
        "target": "depth_um",
        "claim": {"lower": 5.0, "upper": 20.0},
        "scope": {
            "material": material,
            "laser_type": "fs",
            "geometry_type": "rectangular_groove",
            "equipment_id": equipment_id,
            "target": "depth_um",
        },
        "provenance": {"source_id": "PAPER-042", "review_id": "REV-9"},
        "review_status": review_status,
        "version": "1",
    }


PROFILE = {
    "n_samples": 12,
    "n_unique_designs": 12,
    "n_features": 5,
    "replicate_ratio": 0,
    "missing_rate": 0,
    "batch_count": 2,
    "equipment_count": 1,
    "coverage_score": 1,
}


def _governed_artifact(topic2_client, scope, evidence):
    prepared = topic2_client._request(
        "POST",
        "/api/v1/e2p/prepare",
        json={"scope": scope, "data_profile": PROFILE, "evidence": [evidence]},
    )
    return prepared["governed_prior_artifact"]


@pytest.fixture()
def scope():
    return {
        "material": "SiC",
        "laser_type": "fs",
        "equipment_id": "EQ-TEST-FS",
        "geometry_type": "rectangular_groove",
        "target": "depth_um",
    }


def test_dod_01_pending_evidence_never_enters_prior_spec(topic2_client, scope):
    result = topic2_client._request(
        "POST", "/api/v1/e2p/prepare",
        json={"scope": scope, "data_profile": PROFILE, "evidence": [_range_evidence(review_status="pending")]},
    )
    assert result["evidence"]["accepted"] == []
    assert result["prior_spec"]["range_preferences"] == []


def test_dod_02_incompatible_scope_is_rejected(topic2_client, scope):
    evidence = _range_evidence(material="CFRP")
    result = topic2_client._request(
        "POST", "/api/v1/e2p/prepare",
        json={"scope": scope, "data_profile": PROFILE, "evidence": [evidence]},
    )
    assert result["evidence"]["rejected"][0]["evidence_id"] == "E-DOD-001"
    assert result["prior_spec"]["range_preferences"] == []


def test_dod_03_different_equipment_is_weak_not_strong(topic2_client, scope):
    evidence = _range_evidence(equipment_id="EQ-OTHER")
    result = topic2_client._request(
        "POST", "/api/v1/e2p/prepare",
        json={"scope": scope, "data_profile": PROFILE, "evidence": [evidence]},
    )
    applicability = result["applicability"][0]
    assert applicability["transfer_level"] in {"weak", "medium"}
    preference = result["prior_spec"]["range_preferences"][0]
    assert preference["fixed_weight"] < 1.0


def test_dod_04_evidence_traceable_through_prior_spec(topic2_client, scope):
    evidence = _range_evidence()
    result = topic2_client._request(
        "POST", "/api/v1/e2p/prepare",
        json={"scope": scope, "data_profile": PROFILE, "evidence": [evidence]},
    )
    assert result["e2p_run_id"].startswith("e2p-")
    preference = result["prior_spec"]["range_preferences"][0]
    assert preference["evidence_id"] == "E-DOD-001"
    run = topic2_client._request("GET", f"/api/v1/e2p/runs/{result['e2p_run_id']}")
    assert run["payload"]["evidence_accepted"] == ["E-DOD-001"]
    assert run["payload"]["model_policy"]["model_policy_version"]


def test_dod_05_model_policy_changes_candidates_but_not_winner(topic2_client, scope):
    without = topic2_client.model_policy({"scope": scope, "data_profile": PROFILE, "evidence": []})
    direction = {
        **_range_evidence(),
        "evidence_id": "E-DIR-2",
        "claim_type": "parameter_direction",
        "claim": {"direction": "positive"},
    }
    with_evidence = topic2_client.model_policy(
        {"scope": scope, "data_profile": PROFILE, "evidence": [direction]}
    )
    assert without["preferred_models"] != with_evidence["preferred_models"]
    assert with_evidence["preferred_models"][0] == "RSM"
    # policy 不含 winner 字段
    assert "selected_model" not in with_evidence


def test_dod_06_final_model_comes_from_group_cv(topic2_client, scope):
    training = topic2_client.train_model({"scope": scope})
    assert training["cv_strategy"].startswith("GroupKFold")
    assert training["validation_metrics"][training["selected_model"]]["cv_folds"] >= 2


def test_dod_07_search_prior_changes_early_recommendation(topic2_client, scope):
    common = {
        "scope": scope,
        "machine_bounds": {
            "pulse_width_ps": {"lower": 0.223, "upper": 2.0},
            "frequency_kHz": {"lower": 2.0, "upper": 200.0},
            "hatch_spacing_um": {"lower": 2.0, "upper": 8.0},
            "passes": {"lower": 1, "upper": 5},
            "scan_speed_mm_s": {"lower": 20.0, "upper": 80.0},
        },
        "n_candidates": 200,
        "random_seed": 42,
    }
    vanilla = topic2_client.recommend(common)
    artifact = _governed_artifact(topic2_client, scope, _range_evidence())
    e2p = topic2_client.recommend(
        {**common, "governed_prior_artifact": artifact}
    )
    assert e2p["recommendation_changed_by_evidence"] is True
    assert e2p["recommended_parameters"] != vanilla["recommended_parameters"]


def test_dod_08_wrong_prior_never_removes_machine_space(topic2_client, scope):
    common = {
        "scope": scope,
        "machine_bounds": {
            "pulse_width_ps": {"lower": 0.223, "upper": 2.0},
            "frequency_kHz": {"lower": 2.0, "upper": 200.0},
            "hatch_spacing_um": {"lower": 2.0, "upper": 8.0},
            "passes": {"lower": 1, "upper": 5},
            "scan_speed_mm_s": {"lower": 20.0, "upper": 80.0},
        },
        "n_candidates": 200,
        "random_seed": 42,
    }
    artifact = _governed_artifact(topic2_client, scope, _range_evidence())
    result = topic2_client.recommend(
        {**common, "governed_prior_artifact": artifact}
    )
    for name, bounds in common["machine_bounds"].items():
        lower, upper = bounds["lower"], bounds["upper"]
        value = result["recommended_parameters"][name]
        assert isinstance(value, (int, float)), f"{name}={value!r}"
        assert lower <= value <= upper


def test_dod_09_prior_influence_decays_with_data(topic2_client, scope):
    early = decayed_evidence_weight(0.2, 0.1, 5)
    late = decayed_evidence_weight(0.2, 0.1, 60)
    assert late < early


def test_dod_10_conflict_reduces_influence_faster_than_time_decay():
    """冲突证据的权重必须比单纯数据量衰减下降更快。"""
    from ultrafast_e2p.application.conflict import (
        apply_conflict_multiplier,
        compile_conflict_report,
    )

    spec = {
        "range_preferences": [
            {
                "claim_id": "E-CONF-1",
                "parameter": "frequency_kHz",
                "lower": 5.0,
                "upper": 20.0,
                "fixed_weight": 1.0,
                "strength": "strong",
            }
        ]
    }
    # 观测：好结果（深度大）全部出现在 prior 区间之外（>20 kHz）
    rows = [
        {"frequency_kHz": 8.0 + (index % 2) * 32.0, "depth_um": 5.0 + (index % 2) * 25.0}
        for index in range(20)
    ]
    report = compile_conflict_report(spec, rows, "depth_um", lower_is_better=False)
    assert report["overall"] == "conflicting"
    updated = apply_conflict_multiplier(spec, report)
    multiplier = updated["range_preferences"][0]["conflict_multiplier"]
    assert multiplier == 0.1
    # 同一观测数下，冲突证据的总影响力（λ_t × weight）必须比无冲突时额外下降 >50%
    time_decay = decayed_evidence_weight(0.2, 0.1, len(rows))
    effective_with_conflict = time_decay * updated["range_preferences"][0]["fixed_weight"]
    effective_without_conflict = time_decay * 1.0
    assert effective_with_conflict < effective_without_conflict * 0.5
