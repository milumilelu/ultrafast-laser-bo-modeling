"""scope-capability：按材料/激光/设备/几何组合统计样本能力，指导 UI 门槛。"""

from __future__ import annotations


def test_scope_capability_counts_real_data(topic2_client):
    result = topic2_client._request(
        "GET",
        "/api/v1/scope-capability?material=SiC&laser_type=fs&equipment_id=EQ-TEST-FS&geometry_type=rectangular_groove",
    )
    assert result["n_samples"] > 0
    assert result["n_unique_designs"] >= 2
    assert result["meets_identification"] is True
    assert result["meets_modeling"] is True
    assert "depth_um" in result["targets"]
    assert "roughness_um" in result["targets"]


def test_scope_capability_reports_empty_combinations(topic2_client):
    result = topic2_client._request(
        "GET",
        "/api/v1/scope-capability?material=SiC&laser_type=fs&equipment_id=EQ-NOT-EXIST",
    )
    assert result["n_samples"] == 0
    assert result["meets_modeling"] is False
    assert result["meets_identification"] is False
    # 该激光下实际有数据的设备会被列出，供前端限制选择
    assert "EQ-TEST-FS" in result["available_equipment"]
    assert result["equipment_samples"]["EQ-TEST-FS"] > 0


def test_scope_capability_lists_geometries_of_combination(topic2_client):
    result = topic2_client._request(
        "GET",
        "/api/v1/scope-capability?material=SiC&laser_type=fs&equipment_id=EQ-TEST-FS",
    )
    assert "rectangular_groove" in result["available_geometries"]
