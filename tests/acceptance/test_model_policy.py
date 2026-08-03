def test_model_policy_changes_with_approved_evidence(topic2_client, sic_fs_scope):
    profile = {
        "n_samples": 7,
        "n_unique_designs": 7,
        "n_features": 5,
        "replicate_ratio": 0,
        "missing_rate": 0,
        "batch_count": 2,
        "equipment_count": 1,
        "coverage_score": 1,
    }
    without = topic2_client.model_policy(
        {"scope": sic_fs_scope, "data_profile": profile, "evidence": []}
    )
    direction = {
        "evidence_id": "E-DIRECTION-001",
        "source_type": "literature",
        "claim_type": "parameter_direction",
        "parameter": "frequency_kHz",
        "target": "depth_um",
        "claim": {"direction": "positive"},
        "scope": {
            "material": "SiC",
            "laser_type": "fs",
            "geometry_type": "rectangular_groove",
            "target": "depth_um",
        },
        "provenance": {"source_id": "TEST", "review_id": "TEST-REVIEW"},
        "review_status": "approved",
    }
    with_evidence = topic2_client.model_policy(
        {"scope": sic_fs_scope, "data_profile": profile, "evidence": [direction]}
    )
    assert len(without["candidate_models"]) == 4
    assert without["requirements"]["interpretability_preferred"] is False
    assert with_evidence["requirements"]["interpretability_preferred"] is True
    assert with_evidence["preferred_models"][0] == "RSM"
