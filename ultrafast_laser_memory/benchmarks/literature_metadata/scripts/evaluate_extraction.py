"""Literature Metadata Extraction 评测器（stdlib only）。

用法：
  python scripts/evaluate_extraction.py --gold gold/annotations.jsonl --pred <predictions.jsonl>
  python scripts/evaluate_extraction.py --schema-check <file.jsonl>

指标定义见 benchmarks/literature_metadata/README.md。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

MATERIAL_ROLES = {
    "primary_workpiece", "substrate", "coating", "reinforcement",
    "comparison_material", "tool_material", "background_only",
}
PROCESS_ROLES = {"primary_process", "pretreatment", "postprocess", "comparison_process", "background_only"}
CORE_FIELDS = ("primary_material", "material_grade", "primary_process", "laser_type", "wavelength_nm")

REQUIRED = ("paper_id", "primary_material", "primary_process", "laser_type")
OPTIONAL = {
    "title": str, "is_review": bool, "material_grade": dict, "wavelength_nm": (float, int, type(None)),
    "pulse_width": (dict, type(None)), "geometry": str, "material_mentions": list,
    "process_mentions": list, "evidence_page_primary_material": (int, type(None)), "notes": str,
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(path)
    records = []
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no} invalid JSON: {exc}") from exc
            if not isinstance(record, dict):
                raise TypeError(f"{path}:{line_no} expected JSON object")
            records.append(record)
    return records


def check_schema(record: dict[str, Any], path: str, line_no: int, *, allow_unknown_roles: bool = False) -> list[str]:
    errors = []
    for field in REQUIRED:
        if field not in record:
            errors.append(f"{path}:{line_no} missing required field '{field}'")
    for field, expected in OPTIONAL.items():
        value = record.get(field)
        if value is None or value == "" or value == [] or value == {}:
            continue
        if isinstance(expected, tuple):
            if not isinstance(value, expected):
                errors.append(f"{path}:{line_no} field '{field}' wrong type {type(value).__name__}")
        elif not isinstance(value, expected):
            errors.append(f"{path}:{line_no} field '{field}' wrong type {type(value).__name__}")
    if not isinstance(record.get("primary_material", []), list):
        errors.append(f"{path}:{line_no} primary_material must be a list")
    if not isinstance(record.get("material_grade", {}), dict):
        errors.append(f"{path}:{line_no} material_grade must be an object")
    if not isinstance(record.get("material_mentions", []), list):
        errors.append(f"{path}:{line_no} material_mentions must be a list")
    if not isinstance(record.get("process_mentions", []), list):
        errors.append(f"{path}:{line_no} process_mentions must be a list")
    for mention in record.get("material_mentions", []):
        if not isinstance(mention, dict):
            errors.append(f"{path}:{line_no} invalid material mention: {mention!r}")
            continue
        role_ok = mention.get("role") in MATERIAL_ROLES or (
            allow_unknown_roles and mention.get("role") == "unknown"
        )
        if not role_ok:
            errors.append(f"{path}:{line_no} invalid material mention role: {mention!r}")
        if not mention.get("canonical_material_id"):
            errors.append(f"{path}:{line_no} material mention missing canonical_material_id")
    for mention in record.get("process_mentions", []):
        if not isinstance(mention, dict):
            errors.append(f"{path}:{line_no} invalid process mention: {mention!r}")
            continue
        role_ok = mention.get("role") in PROCESS_ROLES or (
            allow_unknown_roles and mention.get("role") == "unknown"
        )
        if not role_ok:
            errors.append(f"{path}:{line_no} invalid process mention role: {mention!r}")
        if not mention.get("canonical_process_id"):
            errors.append(f"{path}:{line_no} process mention missing canonical_process_id")
    return errors


def schema_check(records: list[dict[str, Any]], path: Path, *, allow_unknown_roles: bool = False) -> list[str]:
    errors: list[str] = []
    for line_no, record in enumerate(records, start=1):
        errors.extend(check_schema(record, str(path), line_no, allow_unknown_roles=allow_unknown_roles))
    return errors


def _unknown(record: dict[str, Any], field: str) -> bool:
    value = record.get(field)
    if field == "primary_material":
        return not isinstance(value, list) or not value
    if field == "material_grade":
        return not isinstance(value, dict) or not value
    if field == "wavelength_nm":
        return value is None or value == "" or value == 0
    return value in (None, "")


def _materials(record: dict[str, Any]) -> set[str]:
    return {str(item) for item in record.get("primary_material") or [] if item}


def compute_metrics(gold: list[dict[str, Any]], pred: list[dict[str, Any]]) -> dict[str, Any]:
    pred_by_id = {record.get("paper_id"): record for record in pred}
    paired = [(g, pred_by_id.get(g.get("paper_id"), {})) for g in gold]

    exact_correct = exact_total = 0
    tp = fp = fn = 0
    grade_correct = grade_total = 0
    process_correct = process_total = 0
    laser_correct = laser_total = 0
    abstain_tp = abstain_pred_unknown = abstain_gold_unknown = 0
    missed_known = known_total = 0
    page_correct = page_total = 0

    for g, p in paired:
        gold_materials = _materials(g)
        pred_materials = _materials(p)
        if gold_materials:
            exact_total += 1
            if pred_materials == gold_materials:
                exact_correct += 1
            for item in pred_materials:
                if item in gold_materials:
                    tp += 1
                else:
                    fp += 1
            for item in gold_materials:
                if item not in pred_materials:
                    fn += 1
        grade = g.get("material_grade") or {}
        if isinstance(grade, dict) and grade:
            grade_total += 1
            pred_grade = (p.get("material_grade") or {})
            if isinstance(pred_grade, dict) and pred_grade == grade:
                grade_correct += 1
        for field in CORE_FIELDS:
            gold_unknown = _unknown(g, field)
            pred_unknown = _unknown(p, field)
            if gold_unknown:
                abstain_gold_unknown += 1
                if pred_unknown:
                    abstain_tp += 1
            else:
                known_total += 1
                if pred_unknown:
                    missed_known += 1
                if field == "primary_process" and not pred_unknown:
                    process_total += 1
                    if str(p.get("primary_process")) == str(g.get("primary_process")):
                        process_correct += 1
                elif field == "laser_type" and not pred_unknown:
                    laser_total += 1
                    if str(p.get("laser_type")) == str(g.get("laser_type")):
                        laser_correct += 1
            if pred_unknown:
                abstain_pred_unknown += 1
        gold_page = g.get("evidence_page_primary_material")
        if isinstance(gold_page, int):
            page_total += 1
            if _has_mention_on_page(p, "material_mentions", "canonical_material_id", gold_materials, gold_page):
                page_correct += 1

    def safe(ratio: float) -> float:
        return round(ratio, 4) if ratio else 0.0

    return {
        "papers": len(paired),
        "paired": sum(1 for _, p in paired if p),
        "material_exact_accuracy": safe(exact_correct / exact_total) if exact_total else None,
        "material_exact_total": exact_total,
        "material_multi_label_f1": safe(2 * tp / (2 * tp + fp + fn)) if (tp + fp + fn) else None,
        "material_multi_label_precision": safe(tp / (tp + fp)) if (tp + fp) else None,
        "material_multi_label_recall": safe(tp / (tp + fn)) if (tp + fn) else None,
        "material_grade_accuracy": safe(grade_correct / grade_total) if grade_total else None,
        "material_grade_total": grade_total,
        "process_accuracy": safe(process_correct / process_total) if process_total else None,
        "process_total": process_total,
        "laser_regime_accuracy": safe(laser_correct / laser_total) if laser_total else None,
        "laser_total": laser_total,
        "abstention_recall": safe(abstain_tp / abstain_gold_unknown) if abstain_gold_unknown else None,
        "abstention_precision": safe(abstain_tp / abstain_pred_unknown) if abstain_pred_unknown else None,
        "gold_unknown_fields": abstain_gold_unknown,
        "pred_unknown_fields": abstain_pred_unknown,
        "unknown_miss_rate": safe(missed_known / known_total) if known_total else None,
        "known_total": known_total,
        "evidence_page_accuracy": safe(page_correct / page_total) if page_total else None,
        "evidence_page_total": page_total,
    }


def _has_mention_on_page(
    record: dict[str, Any], mentions_key: str, id_key: str, expected_ids: set[str], page: int
) -> bool:
    for mention in record.get(mentions_key) or []:
        if not isinstance(mention, dict):
            continue
        if mention.get(id_key) in expected_ids and mention.get("page") == page:
            return True
    return False


def _format_table(metrics: dict[str, Any]) -> str:
    rows = [
        ("papers", "paired"),
        ("material_exact_accuracy", "material_exact_total"),
        ("material_multi_label_f1", None),
        ("material_multi_label_precision", None),
        ("material_multi_label_recall", None),
        ("material_grade_accuracy", "material_grade_total"),
        ("process_accuracy", "process_total"),
        ("laser_regime_accuracy", "laser_total"),
        ("abstention_recall", "gold_unknown_fields"),
        ("abstention_precision", "pred_unknown_fields"),
        ("unknown_miss_rate", "known_total"),
        ("evidence_page_accuracy", "evidence_page_total"),
    ]
    lines = [f"{'metric':32s} {'value':>10s}  n"]
    for name, count_key in rows:
        value = metrics.get(name)
        shown = "-" if value is None else f"{value:.4f}"
        count = f"({metrics.get(count_key)})" if count_key and metrics.get(count_key) is not None else ""
        lines.append(f"{name:32s} {shown:>10s}  {count}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Literature metadata extraction evaluator")
    parser.add_argument("--gold", type=Path, help="gold annotations JSONL")
    parser.add_argument("--pred", type=Path, help="predictions JSONL (same schema)")
    parser.add_argument("--schema-check", type=Path, help="validate a JSONL file only")
    parser.add_argument("--out", type=Path, default=None, help="write metrics JSON")
    args = parser.parse_args()
    if args.schema_check:
        records = load_jsonl(args.schema_check)
        errors = schema_check(records, args.schema_check)
        print(f"{args.schema_check}: {len(records)} records, {len(errors)} errors")
        for error in errors[:50]:
            print("  " + error)
        raise SystemExit(1 if errors else 0)
    if not args.gold:
        parser.error("--gold is required")
    gold = load_jsonl(args.gold)
    gold_errors = schema_check(gold, args.gold)
    if gold_errors:
        raise SystemExit("\n".join(gold_errors[:20]))
    if args.pred:
        pred = load_jsonl(args.pred)
        pred_errors = schema_check(pred, args.pred, allow_unknown_roles=True)
        if pred_errors:
            raise SystemExit("\n".join(pred_errors[:20]))
    else:
        pred = []
    metrics = compute_metrics(gold, pred)
    print(_format_table(metrics))
    if args.out:
        args.out.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
