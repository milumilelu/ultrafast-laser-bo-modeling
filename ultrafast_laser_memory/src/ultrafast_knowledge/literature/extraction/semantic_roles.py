"""LLM 语义角色裁决：candidate mentions → semantic roles。

- 无 LLM / 无 Key：一律 abstain（role=unknown），不做规则猜测；
- LLM 输出经严格解析：非法 role → unknown；未提及的候选 → unknown；
- 返回的 role 只回写匹配的候选（按索引），杜绝凭空新增候选。
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from ultrafast_knowledge.literature.extraction.registry import LASER_ALIASES, PROCESS_ALIASES
from ultrafast_knowledge.literature.extraction.schemas import (
    MaterialMention,
    MaterialRole,
    ProcessMention,
    ProcessRole,
)

ROLE_PROMPT = """你是文献元数据抽取器。你的任务是判定给定论文中材料/工艺候选的语义角色，
以及补充激光体制、波长、脉宽、材料牌号、加工对象。严格遵守：

1. 只依据论文原文判定，禁止编造。
2. 不确定、论文未说明 → 一律输出 "unknown"（允许 unknown，禁止猜）。
3. material_roles 的 key 是候选索引（论文在输入中列出），只能使用给定索引，不能新增。
4. 角色枚举（材料）：primary_workpiece(本文主加工工件) / substrate(基体) / coating(涂层)
   / reinforcement(增强相/增强材料) / comparison_material(对比材料) / tool_material(工具材料)
   / background_only(仅背景提及，如参考文献、概述) / unknown
5. 角色枚举（工艺）：primary_process(本文主工艺) / pretreatment(预处理) / postprocess(后处理)
   / comparison_process(对比工艺) / background_only / unknown
6. laser_type: fs / ps / ns / uv / unknown（"ultrafast/超快"不含具体体制时 = unknown）
7. wavelength_nm: 数字或 null；pulse_width: {"value": 数字, "unit": "fs|ps|ns", "evidence": 原文} 或 null
8. material_grade: 材料牌号字典 {"<canonical_material_id>": "牌号原文"}，没有则为空对象 {}
9. geometry: lens / circular_hole / rectangular_groove / single_line / surface_texture /
   wafer / plate / sheet / film / unknown

只输出一个 JSON 对象，不要输出任何其他文字。"""


def _build_input(paper_title: str, sections: list[dict[str, Any]], material_candidates: list[MaterialMention], process_candidates: list[ProcessMention]) -> str:
    parts: list[str] = []
    for index, mention in enumerate(material_candidates):
        parts.append(
            f"材料候选 [{index}]: canonical={mention.canonical_material_id} raw={mention.raw_text!r} "
            f"section={mention.section_type or 'unknown'} page={mention.page or '?'}"
        )
    for index, mention in enumerate(process_candidates):
        parts.append(
            f"工艺候选 [M{index}]: canonical={mention.canonical_process_id} raw={mention.raw_text!r} "
            f"section={mention.section_type or 'unknown'} page={mention.page or '?'}"
        )
    text_parts = []
    for section in sections[:24]:
        snippet = (section.get("text") or "").replace("\n", " ")[:1500]
        text_parts.append(f"[{section.get('section_type') or 'unknown'} p{section.get('page_start')}] {snippet}")
    joined_text = "\n\n".join(text_parts)
    return (
        f"论文标题: {paper_title or 'unknown'}\n\n"
        f"候选列表:\n" + "\n".join(parts) + f"\n\n论文正文（截断）:\n{joined_text}"
    )


def _parse_role_mapping(payload: dict[str, Any], keys: tuple[str, ...]) -> dict[int, str]:
    raw = payload.get(keys[0]) or {}
    mapping: dict[int, str] = {}
    if not isinstance(raw, dict):
        return mapping
    for key, value in raw.items():
        match = re.fullmatch(r"[M]?(\d+)", str(key))
        if match:
            mapping[int(match.group(1))] = str(value).strip().lower()
    return mapping


def apply_llm_roles(
    material_candidates: list[MaterialMention],
    process_candidates: list[ProcessMention],
    payload: dict[str, Any],
) -> dict[str, Any]:
    material_roles = _parse_role_mapping(payload, ("material_roles",))
    for index, mention in enumerate(material_candidates):
        role = material_roles.get(index, "unknown")
        if role == "unknown":
            continue
        if role in {str(item.value) for item in MaterialRole}:
            mention.role = MaterialRole(role)
            mention.extraction_method = "llm"
            mention.confidence = 0.85
    process_roles = _parse_role_mapping(payload, ("process_roles",))
    for index, mention in enumerate(process_candidates):
        role = process_roles.get(index, "unknown")
        if role == "unknown":
            continue
        if role in {str(item.value) for item in ProcessRole}:
            mention.role = ProcessRole(role)
            mention.extraction_method = "llm"
            mention.confidence = 0.85
    return payload


def _normalize_laser(value: Any) -> str:
    if value in (None, "", "unknown"):
        return ""
    return LASER_ALIASES.get(str(value).strip().lower(), "")


def _normalize_process(value: Any) -> str:
    if value in (None, "", "unknown"):
        return ""
    return PROCESS_ALIASES.get(str(value).strip().lower(), "")


def extract_llm_fields(payload: dict[str, Any]) -> dict[str, Any]:
    laser_type = _normalize_laser(payload.get("laser_type"))
    wavelength = payload.get("wavelength_nm")
    pulse_width = payload.get("pulse_width")
    grades = payload.get("material_grade") or {}
    geometry = str(payload.get("geometry") or "").strip().lower()
    fields: dict[str, Any] = {
        "laser_type": laser_type,
        "wavelength_nm": None,
        "pulse_width": None,
        "material_grade": {},
        "geometry": geometry if geometry and geometry != "unknown" else "",
    }
    if isinstance(wavelength, (int, float)) and not isinstance(wavelength, bool) and wavelength > 0:
        fields["wavelength_nm"] = float(wavelength)
    if isinstance(pulse_width, dict) and pulse_width.get("value") not in (None, ""):
        try:
            value = float(pulse_width["value"])
            unit = str(pulse_width.get("unit") or "").lower()
            if value > 0 and unit in {"fs", "ps", "ns"}:
                fields["pulse_width"] = {
                    "value": value,
                    "unit": unit,
                    "raw_evidence": str(pulse_width.get("evidence") or ""),
                }
        except (TypeError, ValueError):
            pass
    if isinstance(grades, dict):
        fields["material_grade"] = {str(k): str(v) for k, v in grades.items() if v}
    return fields


def run_llm_role_extraction(
    client: Any,
    *,
    paper_title: str,
    sections: list[dict[str, Any]],
    material_candidates: list[MaterialMention],
    process_candidates: list[ProcessMention],
    timeout_seconds: int = 90,
    max_attempts: int = 3,
) -> tuple[dict[str, Any], dict[str, int], str]:
    """调用 LLM 裁决角色与字段。

    返回 (payload, usage, error_info)：
    - payload: 解析成功的 JSON 对象；失败为 {}
    - usage: OpenAI 响应的 token usage（无则 {}）
    - error_info: 最后一次失败原因（异常类型 或 "unparseable response"）

    瞬时失败（限流/超时/输出截断）自动重试 max_attempts 次（指数退避）；
    重试耗尽后 abstain（允许 unknown，禁止猜），绝不使用 mock。
    """
    prompt = _build_input(paper_title, sections, material_candidates, process_candidates)
    last_error = ""
    usage: dict[str, int] = {}
    for attempt in range(max_attempts):
        try:
            response = client.chat(
                [
                    {"role": "system", "content": ROLE_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                timeout_seconds=timeout_seconds,
            )
            content = (response or {}).get("content") or ""
            raw = (response or {}).get("raw") or {}
            if isinstance(raw.get("usage"), dict):
                usage = {
                    key: int(raw["usage"][key])
                    for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                    if isinstance(raw["usage"].get(key), (int, float))
                }
            payload = _parse_json_object(content)
            if isinstance(payload, dict):
                return payload, usage, ""
            last_error = "unparseable response"
        except Exception as exc:  # noqa: BLE001 — 瞬时失败重试；耗尽后 abstain（允许 unknown，禁止猜）
            last_error = f"{type(exc).__name__}: {exc}"
        if attempt < max_attempts - 1:
            time.sleep(2 * (attempt + 1))
    return {}, usage, last_error


def _parse_json_object(content: str) -> dict[str, Any] | None:
    cleaned = content.strip()
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if not match:
        return None
    try:
        parsed = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None
