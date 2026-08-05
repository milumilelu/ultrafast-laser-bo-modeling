"""Relaxed material retrieval（模糊检索，审阅：死规则导致 AlSiC 检索不到）。

RAG 的 material 过滤不能是"死规则"：语料元数据标签不完整/不一致（如铝碳化硅
论文被标为 diamond），精确 canonical 匹配会漏掉真实相关文献。

策略（分级放宽，不降低治理）：
1. 带 material 过滤检索；
2. purpose_eligible 命中为 0 → 移除 material 过滤重查（语义查询文本仍含材料词）；
3. 结果携带 material_filter_relaxed 标记，来源适用性由下游 E2P applicability
   逐维判定（放宽检索 ≠ 放宽治理）。
"""

from __future__ import annotations

from typing import Any

from ultrafast_knowledge.rag.metadata_filter import enforce_purpose
from ultrafast_knowledge.rag.query_service import query_rag


def _purpose_eligible_count(pack: dict[str, Any], purpose: str) -> int:
    return sum(
        1
        for hit in pack.get("hits") or []
        if enforce_purpose(hit, purpose)
    )


def query_rag_relaxed(
    request: dict[str, Any],
    *,
    material_key: str = "material",
) -> dict[str, Any]:
    """material 过滤分级放宽的检索入口。

    严格过滤无 purpose_eligible 命中时自动放宽 material 过滤重查，
    返回结果带 retrieval_metadata.relaxed = {material_filter_relaxed: bool}。
    """
    purpose = request.get("purpose", "literature_background")
    filters = dict(request.get("filters") or {})
    material = filters.get(material_key)
    strict = query_rag({**request, "filters": filters})
    if material and _purpose_eligible_count(strict, purpose) == 0:
        relaxed_filters = {
            key: value for key, value in filters.items() if key != material_key
        }
        relaxed = query_rag({**request, "filters": relaxed_filters})
        metadata = dict(relaxed.get("retrieval_metadata") or {})
        metadata["relaxed"] = {
            "material_filter_relaxed": True,
            "strict_material": material,
            "reason": "strict material filter returned no purpose-eligible hits",
        }
        relaxed["retrieval_metadata"] = metadata
        return relaxed
    metadata = dict(strict.get("retrieval_metadata") or {})
    metadata["relaxed"] = {"material_filter_relaxed": False}
    strict["retrieval_metadata"] = metadata
    return strict
