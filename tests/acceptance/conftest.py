from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from apps.topic2_backend.api.app import create_app
from apps.topic2_backend.settings import Settings
from packages.topic2_client import Topic2Client


@pytest.fixture(scope="session")
def topic2_http(tmp_path_factory: pytest.TempPathFactory):
    root = tmp_path_factory.mktemp("topic2-acceptance")
    settings = Settings(
        database_path=root / "topic2.db",
        fixture_path=Path("data/test_fixture/topic2_experiments_v1.csv").resolve(),
        artifact_dir=root / "artifacts",
        report_dir=root / "reports",
        auto_seed_fixture=True,
        random_seed=42,
        cv_folds=3,
    )
    app = create_app(settings)
    # Acceptance tests model an available governance repository. Production
    # without this verifier remains fail-closed for knowledge-backed BO.
    app.state.topic2_service.approval_verifier = lambda review_id: review_id.startswith(
        "REV-"
    )
    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="session")
def topic2_client(topic2_http):
    return Topic2Client(client=topic2_http)


@pytest.fixture
def sic_fs_scope() -> dict:
    return {
        "material": "SiC",
        "laser_type": "fs",
        "equipment_id": "EQ-TEST-FS",
        "laser_id": "LASER-TEST-FS",
        "machine_id": "MACHINE-TEST-A",
        "geometry_type": "rectangular_groove",
        "target": "depth_um",
    }


@pytest.fixture
def machine_bounds() -> dict:
    return {
        "pulse_width_ps": {"lower": 0.223, "upper": 2.0},
        "frequency_kHz": {"lower": 2.0, "upper": 200.0},
        "hatch_spacing_um": {"lower": 2.0, "upper": 8.0},
        "passes": {"lower": 1, "upper": 5},
        "scan_speed_mm_s": {"lower": 20.0, "upper": 80.0},
    }


@pytest.fixture
def approved_range_evidence() -> dict:
    return {
        "evidence_id": "E-ACCEPT-RANGE-001",
        "source_type": "literature",
        "claim_type": "range_preference",
        "parameter": "frequency_kHz",
        "target": "depth_um",
        "claim": {"lower": 5.0, "upper": 20.0},
        "scope": {
            "material": "SiC",
            "laser_type": "fs",
            "geometry_type": "rectangular_groove",
            "equipment_id": "EQ-TEST-FS",
            "target": "depth_um",
        },
        "provenance": {
            "source_id": "SYNTHETIC-ACCEPTANCE-EVIDENCE",
            "review_id": "REV-TEST-001",
        },
        "review_status": "approved",
        "version": "1",
    }
