"""批次3 回归：LLM Scientific Analyst（三 pass）+ Mock 降级 + 落库（文档 F2/F3、§9-16、§48）。"""

from __future__ import annotations

from ultrafast_knowledge.corpus.schemas import (
    CorpusSection,
    CorpusSource,
    EvidenceCorpusPack,
    RetrievalIntent,
    RetrievalTrace,
)
from ultrafast_knowledge.scientific.llm_analyst import LLMScientificAnalyst
from ultrafast_knowledge.scientific.mock_extractor import extract_with_mock
from ultrafast_knowledge.scientific.schemas import CandidateType, SemanticRole


class _FakeLLM:
    """模拟三 pass：Pass1 返回 JSON candidates，Pass2 known/unknown/conflicts，Pass3 issues。"""

    def __init__(self, pass1: dict, pass2: dict, pass3: dict):
        self.pass1 = pass1
        self.pass2 = pass2
        self.pass3 = pass3
        self.calls = []

    def chat(self, messages, **kwargs):
        self.calls.append(messages)
        prompt = messages[0]["content"]
        if "只做事实提取" in prompt:
            import json

            return {"content": json.dumps(self.pass1)}
        if "批判检查器" in prompt:
            import json

            return {"content": json.dumps(self.pass3)}
        import json

        return {"content": json.dumps(self.pass2)}


def _corpus(text: str = "scan speed 500 mm/s reduced depth; pulse width 350 fs") -> EvidenceCorpusPack:
    return EvidenceCorpusPack(
        corpus_pack_id="CP-T",
        task_context_id="TASK-T",
        task_scope={"material": "SiC", "laser_type": "fs"},
        retrieval_intents=[RetrievalIntent.PARAMETER_EFFECT],
        sources=[
            CorpusSource(
                source_id="S1",
                source_type="literature",
                paper_id="P-018",
                sections=[CorpusSection(section_type="results", page=7, chunk_ids=["C-1"], text=text)],
            )
        ],
        retrieval_trace=RetrievalTrace(retrieval_run_id="R-1", intents=[RetrievalIntent.PARAMETER_EFFECT]),
    )


def test_mock_extraction_produces_candidates_without_llm() -> None:
    pack = _corpus()
    knowledge = extract_with_mock(pack)
    assert knowledge.llm_model == "deterministic-mock"
    assert knowledge.source_corpus_pack_id == "CP-T"
    assert knowledge.candidates
    assert all(not candidate.llm_extraction for candidate in knowledge.candidates)
    # 语义角色保守标记为 experimental_condition（文档 §14：数值语义不可猜测）
    assert all(
        candidate.semantic_role == SemanticRole.EXPERIMENTAL_CONDITION
        for candidate in knowledge.candidates
    )
    assert knowledge.known
    assert knowledge.unknown  # 设备光学缺口必须输出


def test_mock_extraction_detects_unit_traps() -> None:
    pack = _corpus(text="pulse width 500 fs, other studies used 500 ps; radius vs diameter")
    knowledge = extract_with_mock(pack)
    assert any(conflict.topic in {"fs", "ps", "radius"} for conflict in knowledge.conflicts)


def test_llm_analyst_runs_three_passes() -> None:
    fake = _FakeLLM(
        pass1={
            "candidates": [
                {
                    "candidate_id": "KC-1",
                    "type": "parameter_effect",
                    "parameter": "scan_speed_mm_s",
                    "target": "depth_um",
                    "relation": "negative",
                    "semantic_role": "observed_relation",
                    "supporting_sources": [{"paper_id": "P-018", "page": 7, "chunk_ids": ["C-1"]}],
                }
            ]
        },
        pass2={
            "known": [{"claim": "speed negatively affects depth", "sources": [{"paper_id": "P-018"}]}],
            "unknown": [{"topic": "spot_radius", "description": "not verified"}],
            "conflicts": [],
        },
        pass3={"issues": [{"candidate_id": "KC-1", "code": "fs_ps_confusion", "message": "check fs vs ps", "severity": "warning"}]},
    )
    analyst = LLMScientificAnalyst(fake, model="fake-1")
    knowledge = analyst.analyze(_corpus())
    assert len(fake.calls) == 3  # 三 pass
    assert len(knowledge.candidates) == 1
    assert knowledge.candidates[0].type == CandidateType.PARAMETER_EFFECT
    assert knowledge.known[0].claim.startswith("speed negatively")
    assert knowledge.unknown[0].topic == "spot_radius"
    # critic 结果注入 extraction_notes
    assert any("fs vs ps" in note for note in knowledge.candidates[0].extraction_notes)


def test_llm_analyst_requires_sources_in_output() -> None:
    """无 supporting_sources 的候选由 validator 拒绝（文档 §18.5）。"""
    from ultrafast_knowledge.scientific.validator import DeterministicScientificValidator

    fake = _FakeLLM(
        pass1={
            "candidates": [
                {
                    "candidate_id": "KC-2",
                    "type": "parameter_value",
                    "parameter": "laser_power_W",
                    "value": 20.0,
                    "unit": "W",
                    "semantic_role": "experimental_condition",
                }
            ]
        },
        pass2={"known": [], "unknown": [], "conflicts": []},
        pass3={"issues": []},
    )
    knowledge = LLMScientificAnalyst(fake, model="fake-1").analyze(_corpus())
    result = DeterministicScientificValidator().validate(knowledge)
    assert result.rejected_candidates == ["KC-2"]
    assert any(issue.code == "missing_source" for issue in result.issues)


def test_service_degradation_flags_and_persists() -> None:
    from ultrafast_app.services.scientific_pipeline import ScientificAnalysisService

    # 用真实库中存在的 paper/chunk 构造语料，通过 source 校验
    from ultrafast_memory.db.session import get_connection

    with get_connection() as conn:
        paper_row = conn.execute(
            "SELECT paper_id FROM literature_paper WHERE material IS NOT NULL LIMIT 1"
        ).fetchone()
        chunk_row = conn.execute(
            "SELECT chunk_id FROM literature_chunk WHERE active=1 LIMIT 1"
        ).fetchone()
    assert paper_row and chunk_row
    paper_id, chunk_id = paper_row[0], chunk_row[0]
    pack = EvidenceCorpusPack(
        corpus_pack_id="CP-P",
        task_context_id="TASK-P",
        task_scope={"material": "SiC", "laser_type": "fs"},
        retrieval_intents=[RetrievalIntent.PARAMETER_EFFECT],
        sources=[
            CorpusSource(
                source_id="S1",
                source_type="literature",
                paper_id=paper_id,
                sections=[
                    CorpusSection(
                        section_type="results",
                        page=1,
                        chunk_ids=[chunk_id],
                        text="scan speed 500 mm/s reduced depth; pulse width 350 fs",
                    )
                ],
            )
        ],
        retrieval_trace=RetrievalTrace(retrieval_run_id="R-1", intents=[RetrievalIntent.PARAMETER_EFFECT]),
    )
    service = ScientificAnalysisService(client=None)
    assert service.degraded is True
    knowledge = service.analyze(pack)
    validation = service.validate(knowledge)
    outcome = service.persist(knowledge, validation)
    assert outcome["persisted_candidate_ids"]
    assert outcome["review_ids"]
    assert outcome["degraded"] is True
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM knowledge_candidate WHERE candidate_id=?",
            (outcome["persisted_candidate_ids"][0],),
        ).fetchone()
        assert row[0] == 1
