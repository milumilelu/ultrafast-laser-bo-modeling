def test_parameter_identification(topic2_client, sic_fs_scope):
    result = topic2_client.identify_parameters(
        {
            "scope": sic_fs_scope,
            "methods": ["rsm_effect", "permutation_importance"],
            "random_seed": 42,
        }
    )
    assert result["run_id"].startswith("pi-")
    assert result["dataset_version"]
    assert len(result["results"]) == 5
    assert [item["rank"] for item in result["results"]] == [1, 2, 3, 4, 5]
    assert all(
        item["effect_direction"] in {"positive", "negative", "undetermined"}
        for item in result["results"]
    )
    assert "limited" in result["claim_boundary"].lower()
