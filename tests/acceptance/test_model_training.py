def test_model_training(topic2_client, sic_fs_scope):
    result = topic2_client.train_model(
        {"scope": sic_fs_scope, "cv_folds": 3, "random_seed": 42}
    )
    assert result["model_id"].startswith("model-")
    assert len(result["validation_metrics"]) == 4
    assert result["selected_model"] in result["validation_metrics"]
    assert all(
        metrics["n_unique_designs"] == 7
        for metrics in result["validation_metrics"].values()
    )
    assert result["cv_strategy"] == "GroupKFold(parameter_combination_id)"
