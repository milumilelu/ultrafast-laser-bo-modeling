"""FastAPI routes for the independent Topic2 backend."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse

from apps.topic2_backend.service import Topic2Service
from apps.topic2_backend.settings import Settings
from packages.process_contracts.schemas import (
    EvidenceCompileRequest,
    ExperimentImportRequest,
    ModelPolicyRequest,
    ModelTrainRequest,
    OptimizationRequest,
    ParameterIdentificationRequest,
)


def _not_found(kind: str, identifier: str) -> HTTPException:
    return HTTPException(status_code=404, detail=f"{kind} not found: {identifier}")


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(
        title="Topic2 E2P-Lite Backend",
        version="topic2-backend-v1.0-test",
        description="Offline-capable process data, modeling, parameter identification and GP-UCB backend.",
    )
    service = Topic2Service(settings)
    app.state.topic2_service = service

    @app.exception_handler(ValueError)
    async def value_error_handler(_: Request, exc: ValueError):
        return PlainTextResponse(str(exc), status_code=422)

    @app.get("/api/v1/health")
    def health() -> dict[str, Any]:
        return {
            "status": "ok",
            "version": app.version,
            "agent_required": False,
            "llm_required": False,
            "internet_required": False,
            "database_path": str(service.settings.database_path),
        }

    @app.get("/api/v1/materials")
    def materials():
        return {"items": service.repository.materials()}

    @app.get("/api/v1/equipment")
    def equipment():
        return {"items": service.repository.equipment()}

    @app.get("/api/v1/experiments")
    def experiments(
        material: str | None = None,
        laser_type: str | None = None,
        equipment_id: str | None = None,
        geometry_type: str | None = None,
        target: str | None = None,
    ):
        return {
            "items": service.repository.list_experiments(
                material=material,
                laser_type=laser_type,
                equipment_id=equipment_id,
                geometry_type=geometry_type,
                target=target,
            )
        }

    @app.get("/api/v1/experiments/export", response_class=PlainTextResponse)
    def export_experiments(material: str | None = None, laser_type: str | None = None):
        return service.export_experiments_csv(material=material, laser_type=laser_type)

    @app.post("/api/v1/experiments/import")
    def import_experiments(request: ExperimentImportRequest):
        return service.import_experiments(request)

    @app.put("/api/v1/experiments/{experiment_id}")
    def update_experiment(experiment_id: str, changes: dict[str, Any]):
        result = service.repository.update_experiment(experiment_id, changes)
        if result is None:
            raise _not_found("experiment", experiment_id)
        return result

    @app.post("/api/v1/parameter-identification/run")
    def parameter_identification(request: ParameterIdentificationRequest):
        return service.parameter_identification(request)

    @app.get("/api/v1/parameter-identification/{run_id}")
    def get_parameter_identification(run_id: str):
        result = service.repository.run(run_id)
        if result is None or result["run_type"] != "parameter_identification":
            raise _not_found("parameter-identification run", run_id)
        return result

    @app.post("/api/v1/models/train")
    def train_model(request: ModelTrainRequest):
        return service.train_model(request, persist=True)

    @app.post("/api/v1/models/evaluate")
    def evaluate_model(request: ModelTrainRequest):
        return service.train_model(request, persist=False)

    @app.get("/api/v1/models")
    def models():
        return {"items": service.repository.models()}

    @app.get("/api/v1/models/{model_id}")
    def model(model_id: str):
        result = service.repository.models(model_id)
        if not result:
            raise _not_found("model", model_id)
        return result[0]

    @app.post("/api/v1/e2p/evidence/compile")
    def evidence_compile(request: EvidenceCompileRequest):
        return service.compile_evidence(request)

    @app.post("/api/v1/e2p/model-policy")
    def model_policy(request: ModelPolicyRequest):
        return service.model_policy(request)

    @app.get("/api/v1/e2p/runs/{run_id}")
    def e2p_run(run_id: str):
        result = service.repository.run(run_id)
        if result is None:
            raise _not_found("E2P run", run_id)
        return result

    @app.post("/api/v1/optimization/recommend")
    def recommend(request: OptimizationRequest):
        return service.recommend(request)

    @app.get("/api/v1/optimization/{run_id}")
    def optimization(run_id: str):
        result = service.repository.run(run_id)
        if result is None or result["run_type"] != "optimization":
            raise _not_found("optimization run", run_id)
        return result

    @app.get("/api/v1/database/statistics")
    def statistics():
        return service.repository.statistics()

    return app
