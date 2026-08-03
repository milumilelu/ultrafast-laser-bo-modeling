from pathlib import Path

from fastapi.testclient import TestClient

from apps.topic2_backend.api.app import create_app
from apps.topic2_backend.settings import Settings


def test_swagger_and_health(tmp_path):
    settings = Settings(
        database_path=tmp_path / "topic2.db",
        fixture_path=Path("data/test_fixture/topic2_experiments_v1.csv").resolve(),
        artifact_dir=tmp_path / "artifacts",
        report_dir=tmp_path / "reports",
    )
    with TestClient(create_app(settings)) as topic2_http:
        assert topic2_http.get("/docs").status_code == 200
        response = topic2_http.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json()["version"] == "topic2-backend-v1.0-test"
