def test_fs_ps_records_exist(topic2_client):
    statistics = topic2_client.statistics()
    assert statistics["fs_record_count"] > 0
    assert statistics["ps_record_count"] > 0
