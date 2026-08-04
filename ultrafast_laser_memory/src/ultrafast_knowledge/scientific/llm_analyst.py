"""LLM Scientific Analyst：CorpusPack → ScientificKnowledgePack（文档 §9-16）。

模块位于 Knowledge 科学分析层（文档 §9.1 的精神：属于 LLM 应用层，
不属于 E2P 数学核心）；LLM client 由 Composition Root 注入（依赖反转，
避免 Knowledge 包直接绑定具体 LLM 提供方）。三 pass：
    Pass 1 Extraction —— 只做事实提取（参数/值/单位/范围/目标/关系/公式/条件）
    Pass 2 Interpretation —— 语义角色/机理/最优/假设/条件/缺口/冲突
    Pass 3 Critic —— 仅对关键知识检查单位/fs-ps/平均功率-脉冲能量等陷阱
"""

from __future__ import annotations

import json
import re
from typing import Any, Protocol

from ultrafast_knowledge.corpus.schemas import EvidenceCorpusPack
from ultrafast_knowledge.scientific.schemas import (
    KnowledgeConflict,
    KnowledgeGap,
    KnowledgeSummary,
    ScientificKnowledgeCandidate,
    ScientificKnowledgePack,
)

PASS1_PROMPT = """你是超快激光加工领域的科学文献精读器。只做事实提取，不做评价。
从给定语料中提取全部科学事实，输出严格 JSON：
{"candidates": [{"type": "...", "parameter": "...", "target": "...", "value": 1.0,
"lower": 1.0, "upper": 2.0, "unit": "...", "property": "...", "expression": "...",
"name": "...", "relation": "...", "conditions": {...}, "semantic_role": "...",
"supporting_sources": [{"paper_id": "...", "page": 3, "chunk_ids": ["..."]}],
"extraction_notes": ["..."]}]}
type ∈ parameter_value|parameter_range|parameter_effect|relative_importance|interaction|
functional_shape|material_property|optical_property|threshold|formula|mechanism|
reported_optimum|experimental_condition|historical_pattern|historical_model
semantic_role ∈ experimental_condition|scanned_range|reported_optimum|observed_relation|
reported_result|control_value|property_constant|assumption
单位必须保留原文单位字符串；禁止自行换算。无法确定的语义角色填 experimental_condition。
"""

PASS2_PROMPT = """你是超快激光加工科学分析器。基于以下语料与提取结果，输出：
{"known": [{"claim": "...", "sources": [{"paper_id": "...", "page": 1}]}],
 "unknown": [{"topic": "...", "description": "...", "related_conditions": {}}],
 "conflicts": [{"topic": "...", "positions": [{"paper_id": "...", "page": 1, "claim": "..."}], "description": "..."}]}
只报告语料中实际出现的事实/缺口/冲突，不得编造。"""

PASS3_PROMPT = """你是科学批判检查器。逐条检查以下候选是否落入已知陷阱：
1. fs 与 ps 混淆；2. kHz 与 MHz 混淆；3. average power 与 pulse energy 混淆；
4. radius 与 diameter 混淆；5. 实验扫描范围被误判为最优范围；
6. 跨材料错误迁移；7. 缺少关键实验条件；8. citation 不支持 claim。
对每条问题输出：
{"issues": [{"candidate_id": "...", "code": "fs_ps_confusion", "message": "...", "severity": "warning"|"error"}]}
"""


class LLMClientLike(Protocol):
    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> dict: ...

# 语料渲染限制：防止超长输入导致 LLM 调用超时
SECTION_TEXT_LIMIT = 1500
MAX_CORPUS_CHARS = 20000


def _extract_json(text: str) -> dict[str, Any]:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("LLM returned no JSON object")
    return json.loads(match.group(0))


class LLMScientificAnalyst:
    """三 pass 科学精读（真实 LLM 路径）。"""

    def __init__(
        self,
        client: LLMClientLike,
        *,
        model: str = "unknown",
        temperature: float = 0.1,
    ):
        self.client = client
        self.model = model
        self.temperature = temperature

    def analyze(self, pack: EvidenceCorpusPack) -> ScientificKnowledgePack:
        corpus_text = self._render_corpus(pack)
        pass1 = self._pass1(corpus_text)
        pass2 = self._pass2(corpus_text, pass1)
        pass3 = self._pass3(pass1)
        candidates = self._parse_candidates(pass1)
        self._apply_critic(candidates, pass3)
        return ScientificKnowledgePack(
            knowledge_pack_id=f"kp-llm-{pack.corpus_pack_id[-12:]}",
            source_corpus_pack_id=pack.corpus_pack_id,
            task_scope=pack.task_scope,
            candidates=candidates,
            known=[KnowledgeSummary(**item) for item in pass2.get("known", []) if isinstance(item, dict)],
            unknown=[KnowledgeGap(**item) for item in pass2.get("unknown", []) if isinstance(item, dict)],
            conflicts=[KnowledgeConflict(**item) for item in pass2.get("conflicts", []) if isinstance(item, dict)],
            llm_model=self.model,
            prompt_version="scientific-analyst-p1",
        )

    def _chat(self, prompt: str, corpus: str) -> dict[str, Any]:
        response = self.client.chat(
            [
                {"role": "system", "content": prompt},
                {"role": "user", "content": corpus},
            ],
            temperature=self.temperature,
            timeout=120,
        )
        content = str(response.get("content") or response.get("message") or "")
        return _extract_json(content)

    def _pass1(self, corpus: str) -> dict[str, Any]:
        return self._chat(PASS1_PROMPT, corpus)

    def _pass2(self, corpus: str, pass1: dict[str, Any]) -> dict[str, Any]:
        return self._chat(
            PASS2_PROMPT,
            corpus + "\n\nEXTRACTED:\n" + json.dumps(pass1, ensure_ascii=False),
        )

    def _pass3(self, pass1: dict[str, Any]) -> dict[str, Any]:
        return self._chat(PASS3_PROMPT, json.dumps(pass1, ensure_ascii=False))

    @staticmethod
    def _render_corpus(pack: EvidenceCorpusPack) -> str:
        """渲染语料为 LLM 输入：截断超长段落、控制总输入规模（避免超时）。"""
        blocks = []
        total = 0
        for source in pack.sources:
            header = f"=== SOURCE {source.source_id} paper={source.paper_id} title={source.title} ==="
            blocks.append(header)
            total += len(header)
            if total > MAX_CORPUS_CHARS:
                break
            for section in source.sections:
                text = str(section.text or "")[:SECTION_TEXT_LIMIT]
                block = f"[{section.section_type} p.{section.page}] {text}"
                blocks.append(block)
                total += len(block)
                if total > MAX_CORPUS_CHARS:
                    break
        return "\n\n".join(blocks)

    @staticmethod
    def _parse_candidates(pass1: dict[str, Any]) -> list[ScientificKnowledgeCandidate]:
        candidates = []
        for raw in pass1.get("candidates", []):
            if not isinstance(raw, dict):
                continue
            try:
                candidates.append(ScientificKnowledgeCandidate(**raw))
            except (TypeError, ValueError):
                continue
        return candidates

    @staticmethod
    def _apply_critic(
        candidates: list[ScientificKnowledgeCandidate], pass3: dict[str, Any]
    ) -> None:
        issues = pass3.get("issues", [])
        by_candidate: dict[str, list[str]] = {}
        for issue in issues:
            if not isinstance(issue, dict):
                continue
            candidate_id = str(issue.get("candidate_id") or "")
            if candidate_id:
                by_candidate.setdefault(candidate_id, []).append(str(issue.get("message") or issue.get("code") or "critic flag"))
        for candidate in candidates:
            notes = by_candidate.get(candidate.candidate_id, [])
            if notes:
                candidate.extraction_notes.extend(notes)
