def test_material_count_ge_7(topic2_client):
    statistics = topic2_client.statistics()
    assert statistics["material_count"] >= 7
    assert len(statistics["materials"]) >= 7
    assert statistics["synthetic_material_count"] >= 7
    assert statistics["verified_material_count"] == 0
