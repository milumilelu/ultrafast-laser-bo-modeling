"""Scientific Analysis 编排（Composition Root：真实 LLM ↔ Mock 降级自动切换）。

文档 §9、§48 降级策略：
- LLM 可用：LLMScientificAnalyst 三 pass 精读；
- LLM 不可用：DeterministicMockExtractor（llm_extraction=False），
  绝不伪造结构化知识；
- 两者产物都是 candidate，必须经 validator + review 后才可进入 E2P。
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from ultrafast_knowledge.corpus.schemas import EvidenceCorpusPack
from ultrafast_knowledge.scientific.llm_analyst import LLMScientificAnalyst
from ultrafast_knowledge.scientific.mock_extractor import extract_with_mock
from ultrafast_knowledge.scientific.schemas import (
    ScientificKnowledgeCandidate,
    ScientificKnowledgePack,
    ValidationResult,
)
from ultrafast_knowledge.scientific.validator import (
    DeterministicScientificValidator,
    default_source_checker,
)
from ultrafast_memory.core.ids import stable_id
from ultrafast_memory.db.session import get_connection
from ultrafast_memory.llm.factory import create_llm_client
from ultrafast_memory.llm.mock import MockLLMClient


def build_llm_client_or_none() -> Any:
    """真实 client（配置了 Key/Provider）或 None（→ Mock 降级）。"""
    try:
        client = create_llm_client()
        if isinstance(client, MockLLMClient):
            return None
        return client
    except Exception:  # noqa: BLE001 - 配置缺失按降级处理
        return None


class ScientificAnalysisService:
    def __init__(self, client: Any | None = None, connection: Any = None):
        self.client = client
        self.connection = connection or get_connection
        self.validator = DeterministicScientificValidator(
            source_checker=default_source_checker(self.connection)
        )
        self.analyst = None
        if client is not None:
            self.analyst = LLMScientificAnalyst(client)

    @property
    def degraded(self) -> bool:
        return self.analyst is None

    def analyze(self, pack: EvidenceCorpusPack) -> ScientificKnowledgePack:
        if self.analyst is not None:
            knowledge = self.analyst.analyze(pack)
        else:
            knowledge = extract_with_mock(pack)
        return knowledge

    def validate(self, knowledge: ScientificKnowledgePack) -> ValidationResult:
        return self.validator.validate(knowledge)

    def persist(
        self,
        knowledge: ScientificKnowledgePack,
        validation: ValidationResult,
    ) -> dict[str, Any]:
        """candidate 落库（knowledge_candidate）+ 审核任务（knowledge_review_task）。"""
        persisted: list[str] = []
        review_ids: list[str] = []
        with self.connection() as conn:
            for candidate in knowledge.candidates:
                if candidate.candidate_id in validation.rejected_candidates:
                    continue
                persisted.append(candidate.candidate_id)
                claim = self._render_claim(candidate)
                source_refs = [
                    {
                        "paper_id": ref.paper_id,
                        "page": ref.page,
                        "chunk_ids": ref.chunk_ids,
                        "knowledge_id": ref.knowledge_id,
                    }
                    for ref in candidate.supporting_sources
                ]
                conn.execute(
                    "INSERT OR IGNORE INTO knowledge_candidate "
                    "(candidate_id, source_id, claim, material, process_type, "
                    "parameter_json, condition_json, evidence_type, confidence, "
                    "status, review_status, risk_level, suggested_action) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        candidate.candidate_id,
                        source_refs[0].get("paper_id") if source_refs else None,
                        claim,
                        (candidate.conditions or {}).get("material_id"),
                        (candidate.conditions or {}).get("process_type"),
                        json.dumps(
                            {
                                "parameter": candidate.parameter,
                                "value": candidate.value,
                                "lower": candidate.lower,
                                "upper": candidate.upper,
                                "unit": candidate.unit,
                                "expression": candidate.expression,
                            },
                            ensure_ascii=False,
                        ),
                        json.dumps(candidate.conditions, ensure_ascii=False),
                        f"llm_extraction:{candidate.type.value}",
                        candidate.confidence,
                        "candidate",
                        "pending_review",
                        "medium",
                        json.dumps(
                            {
                                "sources": source_refs,
                                "semantic_role": candidate.semantic_role.value,
                                "llm_extraction": candidate.llm_extraction,
                                "extraction_notes": candidate.extraction_notes,
                            },
                            ensure_ascii=False,
                        ),
                    ),
                )
                review_id = stable_id("review", candidate.candidate_id, uuid.uuid4().hex)
                review_ids.append(review_id)
                conn.execute(
                    "INSERT OR IGNORE INTO knowledge_review_task "
                    "(review_id, candidate_id, review_status, priority, risk_level, "
                    "auto_suggestion) VALUES (?,?,?,?,?,?)",
                    (
                        review_id,
                        candidate.candidate_id,
                        "pending_review",
                        "normal",
                        "medium",
                        "scientific_analyst_extraction",
                    ),
                )
            conn.commit()
        return {
            "persisted_candidate_ids": persisted,
            "review_ids": review_ids,
            "rejected_candidate_ids": validation.rejected_candidates,
            "degraded": self.degraded,
        }

    @staticmethod
    def _render_claim(candidate: ScientificKnowledgeCandidate) -> str:
        parts = []
        if candidate.type.value:
            parts.append(f"[{candidate.type.value}]")
        if candidate.parameter:
            parts.append(candidate.parameter)
        value_parts = []
        if candidate.value is not None:
            value_parts.append(str(candidate.value))
        if candidate.lower is not None and candidate.upper is not None:
            value_parts.append(f"{candidate.lower}..{candidate.upper}")
        if value_parts and candidate.unit:
            value_parts[-1] = f"{value_parts[-1]} {candidate.unit}"
        if value_parts:
            parts.append("=" + " ".join(value_parts))
        if candidate.relation:
            parts.append(f"relation:{candidate.relation}")
        return " ".join(parts)
