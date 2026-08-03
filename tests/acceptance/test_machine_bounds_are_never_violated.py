def test_machine_bounds_are_never_violated(
    topic2_client, sic_fs_scope, machine_bounds, approved_range_evidence
):
    result = topic2_client.recommend(
        {
            "scope": sic_fs_scope,
            "machine_bounds": machine_bounds,
            "evidence": [approved_range_evidence],
            "n_candidates": 200,
            "random_seed": 42,
        }
    )
    for parameter, value in result["recommended_parameters"].items():
        assert (
            machine_bounds[parameter]["lower"]
            <= value
            <= machine_bounds[parameter]["upper"]
        )
