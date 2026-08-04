"""确定性 Mock 降级抽取器（文档 §48：LLM 不可用时）。

无 LLM 时不伪造结构化知识：用确定性正则抽取数值观测，产出
llm_extraction=False 的 candidate（语义角色保守标记为 experimental_condition），
并如实输出 Known/Unknown/Conflicting 摘要。
"""

from __future__ import annotations

import re
import uuid

from ultrafast_knowledge.corpus.schemas import EvidenceCorpusPack
from ultrafast_knowledge.rag.parameter_recommendation import (
    _text_observations,
)
from ultrafast_knowledge.scientific.schemas import (
    CandidateType,
    KnowledgeConflict,
    KnowledgeGap,
    KnowledgeSummary,
    ScientificKnowledgeCandidate,
    ScientificKnowledgePack,
    SemanticRole,
    SourceRef,
)
from ultrafast_memory.core.ids import stable_id

# 文档 §51 陷阱检测（mock 不做数值语义，但可标记潜在混淆）
_UNIT_TRAPS = (
    (r"\bfs\b", r"\bps\b"),
    (r"\bkhz\b", r"\bmhz\b"),
    (r"\bradius\b", r"\bdiameter\b"),
)

# 上下文候选参数（Agent 抽取参数名 → (topic2 参数, 因子)）
_MOCK_PARAMETERS = (
    "laser_power_W",
    "frequency_kHz",
    "pulse_width_fs",
    "scan_speed_mm_s",
    "hatch_spacing_um",
    "passes",
)


class DeterministicMockExtractor:
    """确定性降级：CorpusPack → ScientificKnowledgePack（llm_extraction=False）。"""

    def analyze(self, pack: EvidenceCorpusPack) -> ScientificKnowledgePack:
        candidates: list[ScientificKnowledgeCandidate] = []
        known: list[KnowledgeSummary] = []
        unknown: list[KnowledgeGap] = []
        conflicts: list[KnowledgeConflict] = []
        parameter_observations: dict[str, list[tuple[float, str]]] = {}
        seen_papers = set()
        for source in pack.sources:
            paper_id = source.paper_id or source.source_id
            seen_papers.add(paper_id)
            for section in source.sections:
                text = section.text or ""
                page = section.page
                if not text:
                    continue
                for parameter in _MOCK_PARAMETERS:
                    for obs in _text_observations(text, parameter, f"{paper_id}:p.{page or '?'}"):
                        value = obs.get("value")
                        if not isinstance(value, (int, float)):
                            continue
                        observations = parameter_observations.setdefault(parameter, [])
                        observations.append((float(value), paper_id))
                        candidates.append(
                            ScientificKnowledgeCandidate(
                                candidate_id=stable_id("kc_mock", parameter, uuid.uuid4().hex),
                                type=CandidateType.PARAMETER_VALUE,
                                parameter=parameter,
                                value=float(value),
                                unit=obs.get("unit"),
                                conditions={
                                    "material_id": source.material_id,
                                    "process_type": source.process_type,
                                },
                                semantic_role=SemanticRole.EXPERIMENTAL_CONDITION,
                                supporting_sources=[
                                    SourceRef(
                                        paper_id=paper_id,
                                        page=page,
                                        chunk_ids=section.chunk_ids,
                                    )
                                ],
                                llm_extraction=False,
                            )
                        )
                self._detect_traps(text, paper_id, page, conflicts, unknown)
        for parameter, observations in parameter_observations.items():
            values = [value for value, _ in observations]
            papers = sorted({paper for _, paper in observations})
            known.append(
                KnowledgeSummary(
                    claim=(
                        f"{parameter}: {len(values)} numeric observations "
                        f"(range {min(values):.4g}..{max(values):.4g}) from {len(papers)} paper(s)"
                    ),
                    sources=[
                        SourceRef(paper_id=paper)
                        for paper in papers
                    ],
                )
            )
        if not (observations := parameter_observations):
            unknown.append(
                KnowledgeGap(
                    topic="parameter_values",
                    description="no extractable numeric parameter observations found in corpus",
                )
            )
        if seen_papers:
            unknown.append(
                KnowledgeGap(
                    topic="device_optics",
                    description="spot radius / beam profile not verified for this equipment",
                )
            )
        return ScientificKnowledgePack(
            knowledge_pack_id=stable_id("kp_mock", pack.corpus_pack_id, uuid.uuid4().hex),
            source_corpus_pack_id=pack.corpus_pack_id,
            task_scope=pack.task_scope,
            candidates=candidates,
            known=known,
            unknown=unknown,
            conflicts=conflicts,
            llm_model="deterministic-mock",
            prompt_version="mock-extractor-v1",
        )

    @staticmethod
    def _detect_traps(
        text: str,
        paper_id: str,
        page: int | None,
        conflicts: list[KnowledgeConflict],
        unknown: list[KnowledgeGap],
    ) -> None:
        lowered = text.lower()
        for left_pattern, right_pattern in _UNIT_TRAPS:
            left = re.search(left_pattern, lowered)
            right = re.search(right_pattern, lowered)
            if left and right:
                conflicts.append(
                    KnowledgeConflict(
                        topic=left_pattern.strip("\\b"),
                        positions=[
                            {
                                "paper_id": paper_id,
                                "page": page,
                                "left_term": left.group(0),
                                "right_term": right.group(0),
                            }
                        ],
                        description=(
                            "both unit/terminology variants appear in the same context; "
                            "LLM or reviewer must disambiguate"
                        ),
                    )
                )
                break


def extract_with_mock(pack: EvidenceCorpusPack) -> ScientificKnowledgePack:
    return DeterministicMockExtractor().analyze(pack)
