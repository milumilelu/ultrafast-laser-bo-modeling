def test_model_comparison_report(topic2_client, sic_fs_scope):
    result = topic2_client._request(
        "POST",
        "/api/v1/models/evaluate",
        json={"scope": sic_fs_scope, "cv_folds": 3, "random_seed": 42},
    )
    comparison = result["comparison"]
    assert comparison["baseline"]["model"] == "RSM"
    assert comparison["optimized"]["model"] == result["selected_model"]
    assert comparison["improved"] is True
    assert "same Group-CV" in comparison["comparison_basis"]
