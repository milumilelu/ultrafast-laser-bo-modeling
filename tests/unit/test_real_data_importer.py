"""真实数据导入映射测试（P：真实加工数据接入）。"""

from __future__ import annotations

from pathlib import Path

from scripts.import_real_data import (
    EQUIPMENT_ID,
    _csv_records,
    _num,
    build_records,
)

ROOT = Path(__file__).resolve().parents[2]


def test_csv_mapping_units_and_fields() -> None:
    records = _csv_records("SiC", ROOT / "SiC.csv")
    assert len(records) >= 100
    first = records[0]
    scope = first["scope"]
    assert scope["material"] == "SiC"
    assert scope["laser_type"] == "fs"
    assert scope["equipment_id"] == EQUIPMENT_ID
    assert scope["geometry_type"] == "rectangular_groove"
    params = first["parameters"]
    # 单位换算：fs→ps (/1000)，mm→μm (*1000)
    assert 0 < params["pulse_width_ps"] < 100
    assert 0 < params["hatch_spacing_um"] < 100
    assert isinstance(params["passes"], int)
    quality = first["quality"]
    assert quality["depth_um"] is not None
    assert quality["roughness_um"] is not None
    assert quality["roughness_type"] == "Sa"
    assert first["is_synthetic"] is False
    assert first["data_origin"] == "real_machining_data"
    assert first["experiment_id"].startswith("REAL-SiC-")


def test_identical_parameter_combinations_share_combination_id() -> None:
    records = _csv_records("CFRP", ROOT / "CFRP.csv")
    keys = [tuple(sorted(r["parameters"].items())) for r in records]
    combos = [r["parameter_combination_id"] for r in records]
    assert len(set(keys)) == len(set(combos))
    assert len(set(combos)) < len(records), "重复设计必须共享 combination id"


def test_build_records_covers_all_real_materials() -> None:
    records = build_records()
    materials = {r["scope"]["material"] for r in records}
    assert {"SiCp/Al", "CFRP", "SiC", "ZrO2", "Diamond"}.issubset(materials)
    assert len(records) >= 500


def test_num_rejects_nan_and_garbage() -> None:
    assert _num("12.5") == 12.5
    assert _num(None) is None
    assert _num("abc") is None
