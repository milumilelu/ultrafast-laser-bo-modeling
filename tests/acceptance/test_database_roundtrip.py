def test_database_roundtrip(topic2_client):
    record = {
        "experiment_id": "T2-ROUNDTRIP-001",
        "scope": {
            "material": "AluminaTestOnly",
            "laser_type": "fs",
            "equipment_id": "EQ-TEST-FS",
            "geometry_type": "rectangular_groove",
            "target": "depth_um",
        },
        "parameters": {
            "pulse_width_ps": 0.5,
            "frequency_kHz": 20,
            "hatch_spacing_um": 4,
            "passes": 3,
            "scan_speed_mm_s": 50,
        },
        "quality": {
            "depth_um": 12.3,
            "roughness_um": 0.8,
            "roughness_type": "Sa",
            "measurement_device_id": "MEASURE-TEST",
            "measurement_method": "synthetic_acceptance",
        },
        "experiment_batch_id": "BATCH-ROUNDTRIP",
        "data_origin": "synthetic_test_fixture",
        "is_synthetic": True,
    }
    imported = topic2_client.import_experiments(
        {"records": [record], "dataset_version": "roundtrip-v1"}
    )
    assert imported["dataset_version"] == "roundtrip-v1"
    updated = topic2_client._request(
        "PUT", "/api/v1/experiments/T2-ROUNDTRIP-001", json={"depth_um": 13.1}
    )
    assert updated["depth_um"] == 13.1
    exported = topic2_client._client.get(
        "/api/v1/experiments/export", params={"material": "AluminaTestOnly"}
    )
    assert "T2-ROUNDTRIP-001" in exported.text
