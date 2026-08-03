def test_run_traceability(topic2_client, sic_fs_scope, machine_bounds):
    result = topic2_client.recommend(
        {
            "scope": sic_fs_scope,
            "machine_bounds": machine_bounds,
            "evidence": [],
            "n_candidates": 100,
            "random_seed": 42,
        }
    )
    run = topic2_client._request("GET", f"/api/v1/e2p/runs/{result['run_id']}")
    manifest = run["payload"]
    required = {
        "dataset_version",
        "dataset_hash",
        "n_samples",
        "n_unique_designs",
        "model_policy_version",
        "selected_model",
        "model_version",
        "evidence_candidates",
        "applicability_results",
        "prior_spec_version",
        "optimization_method",
        "optimization_config",
        "recommended_parameters",
        "runtime",
    }
    assert required.issubset(manifest)
    assert manifest["runtime"]["seed"] == 42
    assert manifest["runtime"]["git_commit"]
    assert len(manifest["dataset_hash"]) == 64
