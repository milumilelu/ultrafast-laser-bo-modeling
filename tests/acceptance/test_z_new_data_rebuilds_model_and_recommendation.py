def test_new_data_rebuilds_model_and_recommendation(
    topic2_client, sic_fs_scope, machine_bounds
):
    before = topic2_client.train_model(
        {"scope": sic_fs_scope, "cv_folds": 3, "random_seed": 42}
    )
    feedback_record = {
        "experiment_id": "T2-SIC-FEEDBACK-001",
        "scope": sic_fs_scope,
        "parameters": {
            "pulse_width_ps": 1.5,
            "frequency_kHz": 75,
            "hatch_spacing_um": 3.5,
            "passes": 4,
            "scan_speed_mm_s": 45,
        },
        "quality": {
            "depth_um": 22.2,
            "roughness_um": 1.2,
            "roughness_type": "Sa",
            "measurement_device_id": "MEASURE-TEST",
            "measurement_method": "synthetic_acceptance_feedback",
        },
        "experiment_batch_id": "BATCH-SIC-FEEDBACK",
        "data_origin": "synthetic_test_fixture_feedback",
        "is_synthetic": True,
    }
    imported = topic2_client.import_experiments({"records": [feedback_record]})
    after = topic2_client.train_model(
        {"scope": sic_fs_scope, "cv_folds": 3, "random_seed": 42}
    )
    recommendation = topic2_client.recommend(
        {
            "scope": sic_fs_scope,
            "machine_bounds": machine_bounds,
            "evidence": [],
            "n_candidates": 100,
            "random_seed": 42,
        }
    )
    assert imported["dataset_version"] != before["dataset_version"]
    assert after["dataset_version"] == imported["dataset_version"]
    assert after["model_version"] != before["model_version"]
    assert recommendation["run_id"].startswith("bo-")
