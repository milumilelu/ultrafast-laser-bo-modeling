from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from apps.topic2_backend.api.app import _agent_review_is_approved, create_app
from apps.topic2_backend.settings import Settings


@pytest.fixture
def topic2_http(tmp_path):
    settings = Settings(
        database_path=tmp_path / "topic2.db",
        fixture_path=Path("data/test_fixture/topic2_experiments_v1.csv").resolve(),
        artifact_dir=tmp_path / "artifacts",
        report_dir=tmp_path / "reports",
    )
    with TestClient(create_app(settings)) as client:
        yield client


def test_task_context_versions_are_server_owned_and_immutable(topic2_http):
    path = "/api/v1/task-contexts/TASK-OWNERSHIP/versions/1"
    snapshot = {
        "task_context_id": "TASK-OWNERSHIP",
        "version": 1,
        "material": "SiC",
    }
    assert topic2_http.put(path, json=snapshot).status_code == 200
    assert topic2_http.get("/api/v1/task-contexts/TASK-OWNERSHIP").json() == snapshot

    conflicting = {**snapshot, "material": "Al2O3"}
    response = topic2_http.put(path, json=conflicting)
    assert response.status_code == 422
    assert "immutable" in response.text


def test_observations_are_append_only_facts(topic2_http):
    observation = {
        "observation_id": "OBS-OWNERSHIP-1",
        "task_id": "TASK-OWNERSHIP:v1",
        "observation_type": "measurement",
        "facts": {"depth_um": 12.3},
    }
    assert topic2_http.post("/api/v1/process-observations", json=observation).status_code == 200

    response = topic2_http.post(
        "/api/v1/process-observations",
        json={**observation, "facts": {"depth_um": 99.9}},
    )
    assert response.status_code == 422
    assert "immutable" in response.text


def test_workflow_state_machine_requires_scoped_approval(topic2_http):
    create = {
        "workflow_id": "WF-OWNERSHIP-1",
        "task_id": "TASK-OWNERSHIP:v1",
        "phase": "trial",
        "operation": "create",
        "data": {"measurement_plan": {"metric": "depth_um"}},
    }
    prepared = topic2_http.post(
        "/api/v1/process-workflows/commands", json=create
    )
    assert prepared.status_code == 200
    assert prepared.json()["state"] == "prepared"

    unapproved = topic2_http.post(
        "/api/v1/process-workflows/commands",
        json={**create, "operation": "start", "expected_version": 1},
    )
    assert unapproved.status_code == 422
    assert "human approval" in unapproved.text

    started = topic2_http.post(
        "/api/v1/process-workflows/commands",
        json={
            **create,
            "operation": "start",
            "expected_version": 1,
            "human_approved": True,
        },
    )
    assert started.status_code == 200
    assert started.json()["state"] == "running"
    assert len(started.json()["events"]) == 2


def test_topic2_verifies_live_review_at_agent_boundary(monkeypatch):
    def accepted(*args, **kwargs):
        request = httpx.Request("GET", str(args[0]))
        return httpx.Response(
            200,
            request=request,
            json={"review_status": "accepted_as_literature_evidence"},
        )

    monkeypatch.setattr(httpx, "get", accepted)
    assert _agent_review_is_approved("review/with unsafe chars") is True

    def rejected(*args, **kwargs):
        request = httpx.Request("GET", str(args[0]))
        return httpx.Response(
            200, request=request, json={"review_status": "pending_review"}
        )

    monkeypatch.setattr(httpx, "get", rejected)
    assert _agent_review_is_approved("REV-PENDING") is False
