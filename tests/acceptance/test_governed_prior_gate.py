from __future__ import annotations

import copy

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


def _optimization_request(scope, machine_bounds):
    return {
        "scope": scope,
        "machine_bounds": machine_bounds,
        "n_candidates": 200,
        "random_seed": 42,
    }


def test_optimization_rejects_direct_evidence_and_naked_prior(
    topic2_http, sic_fs_scope, machine_bounds, approved_range_evidence
):
    request = _optimization_request(sic_fs_scope, machine_bounds)
    direct = topic2_http.post(
        "/api/v1/optimization/recommend",
        json={**request, "evidence": [approved_range_evidence]},
    )
    assert direct.status_code == 422
    naked = topic2_http.post(
        "/api/v1/optimization/recommend",
        json={
            **request,
            "prior_spec": {
                "prior_spec_version": "e2p-prior-spec-v1",
                "range_preferences": [],
            },
        },
    )
    assert naked.status_code == 422


def test_server_issued_review_verified_artifact_enters_soft_prior(
    topic2_http, sic_fs_scope, machine_bounds, approved_range_evidence
):
    prepared = topic2_http.post(
        "/api/v1/e2p/prepare",
        json={
            "scope": sic_fs_scope,
            "data_profile": PROFILE,
            "evidence": [approved_range_evidence],
        },
    )
    assert prepared.status_code == 200
    artifact = prepared.json()["governed_prior_artifact"]
    assert artifact["artifact_id"].startswith("e2p-")
    assert artifact["review_ids"] == ["REV-TEST-001"]
    response = topic2_http.post(
        "/api/v1/optimization/recommend",
        json={
            **_optimization_request(sic_fs_scope, machine_bounds),
            "governed_prior_artifact": artifact,
        },
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["prior_spec"]["range_preferences"]
    assert result["governed_prior_artifact"]["artifact_id"] == artifact["artifact_id"]


def test_tampered_or_unverifiable_artifact_fails_closed(
    topic2_http,
    monkeypatch,
    sic_fs_scope,
    machine_bounds,
    approved_range_evidence,
):
    prepared = topic2_http.post(
        "/api/v1/e2p/prepare",
        json={
            "scope": sic_fs_scope,
            "data_profile": PROFILE,
            "evidence": [approved_range_evidence],
        },
    ).json()
    artifact = prepared["governed_prior_artifact"]
    tampered = copy.deepcopy(artifact)
    tampered["prior_spec"]["range_preferences"][0]["upper"] = 190.0
    response = topic2_http.post(
        "/api/v1/optimization/recommend",
        json={
            **_optimization_request(sic_fs_scope, machine_bounds),
            "governed_prior_artifact": tampered,
        },
    )
    assert response.status_code == 422
    monkeypatch.setattr(
        topic2_http.app.state.topic2_service, "approval_verifier", None
    )
    unavailable = topic2_http.post(
        "/api/v1/optimization/recommend",
        json={
            **_optimization_request(sic_fs_scope, machine_bounds),
            "governed_prior_artifact": artifact,
        },
    )
    assert unavailable.status_code == 422


def test_requested_gpr_model_artifact_is_loaded(
    topic2_http, sic_fs_scope, machine_bounds
):
    trained = topic2_http.post(
        "/api/v1/models/train",
        json={"scope": sic_fs_scope, "candidate_models": ["RSM", "GPR"]},
    )
    assert trained.status_code == 200, trained.text
    model_id = trained.json()["model_id"]
    response = topic2_http.post(
        "/api/v1/optimization/recommend",
        json={
            **_optimization_request(sic_fs_scope, machine_bounds),
            "model_id": model_id,
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["model_id"] == model_id
    assert response.json()["model_source"] == "persisted_model_artifact"


def test_model_policy_candidates_control_training(
    topic2_http, sic_fs_scope
):
    policy = topic2_http.post(
        "/api/v1/e2p/model-policy",
        json={"scope": sic_fs_scope, "data_profile": PROFILE, "evidence": []},
    ).json()
    trained = topic2_http.post(
        "/api/v1/models/train",
        json={
            "scope": sic_fs_scope,
            "model_policy_run_id": policy["run_id"],
            "candidate_models": policy["candidate_models"],
        },
    )
    assert trained.status_code == 200, trained.text
    run = topic2_http.get(f"/api/v1/runs/{trained.json()['run_id']}").json()
    assert (
        run["payload"]["runtime"]["configuration"]["model_policy_run_id"]
        == policy["run_id"]
    )
    assert set(run["payload"]["candidate_models"]) == set(policy["candidate_models"])
