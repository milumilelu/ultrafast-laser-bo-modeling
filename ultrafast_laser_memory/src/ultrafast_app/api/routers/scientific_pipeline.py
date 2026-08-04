"""Scientific pipeline API（文档 §42.1-42.3）。

POST /api/v1/scientific-retrieval/build-corpus
POST /api/v1/scientific-analysis/analyze
POST /api/v1/scientific-analysis/validate
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ultrafast_knowledge.corpus.builder import ScientificCorpusBuilder
from ultrafast_knowledge.corpus.schemas import EvidenceCorpusPack, RetrievalIntent

router = APIRouter(prefix="/api/v1", tags=["scientific-pipeline"])


class BuildCorpusRequest(BaseModel):
    task_scope: dict[str, Any]
    task_context_id: str = "task-local"
    task_context_version: int = 1
    retrieval_intents: list[str] | None = None


class AnalyzeRequest(BaseModel):
    corpus_pack: EvidenceCorpusPack


class ValidateRequest(BaseModel):
    knowledge_pack: dict[str, Any]


@router.post("/scientific-retrieval/build-corpus")
def build_corpus(request: BuildCorpusRequest) -> dict[str, Any]:
    intents = None
    if request.retrieval_intents:
        intents = []
        for value in request.retrieval_intents:
            try:
                intents.append(RetrievalIntent(value))
            except ValueError as exc:
                raise HTTPException(
                    400, detail={"code": "invalid_intent", "message": str(exc)}
                ) from exc
    try:
        pack = ScientificCorpusBuilder().build(
            request.task_scope,
            task_context_id=request.task_context_id,
            task_context_version=request.task_context_version,
            intents=intents,
        )
    except ValueError as exc:
        raise HTTPException(
            400, detail={"code": "corpus_build_failed", "message": str(exc)}
        ) from exc
    return pack.model_dump(mode="json")


@router.post("/scientific-analysis/analyze")
def analyze_corpus(request: AnalyzeRequest) -> dict[str, Any]:
    from ultrafast_app.services.scientific_pipeline import (
        LLMNotConfiguredError,
        ScientificAnalysisService,
    )

    try:
        service = ScientificAnalysisService()
    except LLMNotConfiguredError as exc:
        raise HTTPException(
            503,
            detail={
                "code": "llm_not_configured",
                "message": str(exc),
                "hint": "Agent 侧边栏 → 配置 → 保存 API Key 并测试连接后重试",
            },
        ) from exc
    try:
        knowledge = service.analyze(request.corpus_pack)
    except ValueError as exc:
        raise HTTPException(
            400, detail={"code": "analysis_failed", "message": str(exc)}
        ) from exc
    return knowledge.model_dump(mode="json")


@router.post("/scientific-analysis/validate")
def validate_knowledge(request: ValidateRequest) -> dict[str, Any]:
    from ultrafast_app.services.scientific_pipeline import ScientificAnalysisService
    from ultrafast_knowledge.scientific.schemas import ScientificKnowledgePack

    try:
        pack = ScientificKnowledgePack.model_validate(request.knowledge_pack)
    except Exception as exc:
        raise HTTPException(
            400, detail={"code": "invalid_knowledge_pack", "message": str(exc)}
        ) from exc
    service = ScientificAnalysisService(client=None)
    result = service.validate(pack)
    return result.model_dump(mode="json")
