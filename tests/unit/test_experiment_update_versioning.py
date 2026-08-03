"""实验更新必须生成新的不可变数据集版本/哈希（P1-4）。"""

from __future__ import annotations

import pytest

from packages.process_data.repository import Topic2Repository
from packages.process_data.versioning import canonical_hash, dataset_identity


@pytest.fixture()
def repo(tmp_path):
    from packages.process_contracts.schemas import ExperimentRecord

    fixture = [
        ExperimentRecord.model_validate(
            {
                "experiment_id": f"E-{index}",
                "scope": {
                    "material": "SiC",
                    "laser_type": "fs",
                    "equipment_id": "EQ-TEST-FS",
                    "geometry_type": "rectangular_groove",
                    "target": "depth_um",
                },
                "parameters": {
                    "pulse_width_ps": 1.0,
                    "frequency_kHz": 10.0,
                    "hatch_spacing_um": 4.0,
                    "passes": 2,
                    "scan_speed_mm_s": 40.0,
                },
                "quality": {
                    "depth_um": 10.0 + index,
                    "roughness_um": 0.5 + index,
                    "roughness_type": "Sa",
                },
                "experiment_batch_id": "B1",
                "parameter_combination_id": f"D{index}",
                "source_file": "t.csv",
                "data_origin": "test",
            }
        )
        for index in range(3)
    ]
    repository = Topic2Repository(tmp_path / "t.db")
    repository.import_experiments(fixture, requested_version="fixture-v1")
    return repository


def test_update_creates_new_dataset_version_and_hash(repo):
    before = repo.latest_dataset()
    updated = repo.update_experiment("E-1", {"depth_um": 999.0})
    after = repo.latest_dataset()

    assert updated is not None
    assert updated["depth_um"] == 999.0
    assert after is not None and after["dataset_version"] != before["dataset_version"]
    assert after["dataset_hash"] != before["dataset_hash"]

    # 哈希必须与当前记录重新计算一致（可追溯性）
    rows = repo.list_experiments()
    _, digest = dataset_identity(rows, None)
    assert after["dataset_hash"] == digest


def test_update_with_unchanged_content_keeps_same_hash(repo):
    before = repo.latest_dataset()
    row = repo.list_experiments(material="SiC")[0]
    repo.update_experiment("E-1", {"measurement_method": row["measurement_method"]})
    after = repo.latest_dataset()
    # 内容未变 → 内容哈希不变（版本标签为内容派生，见 test_update_creates_new_dataset_version_and_hash）
    assert after["dataset_hash"] == before["dataset_hash"]


def test_update_rejects_invalid_types(repo):
    with pytest.raises(ValueError, match="numeric"):
        repo.update_experiment("E-1", {"depth_um": "not-a-number"})
    with pytest.raises(ValueError, match="roughness_type"):
        repo.update_experiment("E-1", {"roughness_type": "Rz"})


def test_update_rejects_roughness_without_type(repo):
    with pytest.raises(ValueError, match="roughness_type is required"):
        repo.update_experiment("E-1", {"roughness_um": 1.0, "roughness_type": None})


def test_update_is_atomic_on_validation_failure(repo):
    before = repo.latest_dataset()
    with pytest.raises(ValueError):
        repo.update_experiment("E-1", {"roughness_um": 1.0, "roughness_type": None})
    after = repo.latest_dataset()
    assert after["dataset_hash"] == before["dataset_hash"]
    assert repo.list_experiments()[0]["depth_um"] != 999.0
