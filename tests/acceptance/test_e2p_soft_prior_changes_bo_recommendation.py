def test_e2p_soft_prior_changes_bo_recommendation(
    topic2_client, sic_fs_scope, machine_bounds, approved_range_evidence
):
    common = {
        "scope": sic_fs_scope,
        "machine_bounds": machine_bounds,
        "beta": 2,
        "lambda_0": 0.2,
        "alpha": 0.1,
        "n_candidates": 200,
        "random_seed": 42,
    }
    vanilla = topic2_client.recommend(common)
    prepared = topic2_client._request(
        "POST",
        "/api/v1/e2p/prepare",
        json={
            "scope": sic_fs_scope,
            "data_profile": {
                "n_samples": 12,
                "n_unique_designs": 12,
                "n_features": 5,
                "replicate_ratio": 0,
                "missing_rate": 0,
                "batch_count": 2,
                "equipment_count": 1,
                "coverage_score": 1,
            },
            "evidence": [approved_range_evidence],
        },
    )
    e2p = topic2_client.recommend(
        {
            **common,
            "governed_prior_artifact": prepared["governed_prior_artifact"],
        }
    )
    assert (
        vanilla["recommended_parameters"] == vanilla["vanilla_recommended_parameters"]
    )
    assert e2p["recommendation_changed_by_evidence"] is True
    assert e2p["recommended_parameters"] != vanilla["recommended_parameters"]
    assert e2p["prior_spec"]["range_preferences"][0]["strength"] == "strong"
