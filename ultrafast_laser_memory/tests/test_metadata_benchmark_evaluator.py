from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
EVALUATOR_PATH = REPO_ROOT / "benchmarks" / "literature_metadata" / "scripts" / "evaluate_extraction.py"


def _load_evaluator():
    spec = importlib.util.spec_from_file_location("literature_metadata_evaluator", EVALUATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


E = _load_evaluator()
check_schema = E.check_schema
compute_metrics = E.compute_metrics
load_jsonl = E.load_jsonl
schema_check = E.schema_check

GOLD = [
    {
        "paper_id": "p1",
        "title": "Diamond lens",
        "is_review": False,
        "primary_material": ["Diamond"],
        "material_grade": {"Diamond": "single crystal"},
        "primary_process": "micromachining",
        "laser_type": "fs",
        "wavelength_nm": 800,
        "pulse_width": {"value": 50, "unit": "fs", "evidence": "50 fs"},
        "geometry": "lens",
        "material_mentions": [{"raw_text": "diamond", "canonical_material_id": "Diamond", "role": "primary_workpiece", "page": 1}],
        "process_mentions": [{"raw_text": "micromachining", "canonical_process_id": "micromachining", "role": "primary_process", "page": 1}],
        "evidence_page_primary_material": 1,
        "notes": "",
    },
    {
        "paper_id": "p2",
        "title": "Unknown material paper",
        "is_review": False,
        "primary_material": [],
        "material_grade": {},
        "primary_process": "",
        "laser_type": "",
        "wavelength_nm": None,
        "pulse_width": None,
        "geometry": "",
        "material_mentions": [],
        "process_mentions": [],
        "evidence_page_primary_material": None,
        "notes": "abstention case",
    },
]


def test_schema_check_accepts_gold(tmp_path) -> None:
    path = tmp_path / "gold.jsonl"
    path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in GOLD), encoding="utf-8")
    assert schema_check(load_jsonl(path), path) == []


def test_schema_check_detects_bad_role(tmp_path) -> None:
    bad = [dict(GOLD[0], material_mentions=[{"raw_text": "diamond", "canonical_material_id": "Diamond", "role": "banana", "page": 1}])]
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps(bad[0], ensure_ascii=False), encoding="utf-8")
    errors = check_schema(bad[0], str(path), 1)
    assert any("invalid material mention role" in error for error in errors)


def test_schema_check_requires_primary_material_list(tmp_path) -> None:
    bad = dict(GOLD[0], primary_material="Diamond")
    errors = check_schema(bad, "f.jsonl", 1)
    assert any("primary_material must be a list" in error for error in errors)


def test_compute_metrics_perfect_prediction() -> None:
    perfect = [dict(GOLD[0]), dict(GOLD[1])]
    metrics = compute_metrics(GOLD, perfect)
    assert metrics["material_exact_accuracy"] == 1.0
    assert metrics["material_multi_label_f1"] == 1.0
    assert metrics["material_grade_accuracy"] == 1.0
    assert metrics["process_accuracy"] == 1.0
    assert metrics["laser_regime_accuracy"] == 1.0
    assert metrics["evidence_page_accuracy"] == 1.0


def test_compute_metrics_abstention_behavior() -> None:
    pred = [
        # p1: 猜错材料（gold=Diamond，pred=CFRP）
        dict(GOLD[0], primary_material=["CFRP"], material_grade={}, primary_process="", laser_type="", wavelength_nm=None, material_mentions=[]),
        # p2: 正确 abstain
        dict(GOLD[1]),
    ]
    metrics = compute_metrics(GOLD, pred)
    assert metrics["material_exact_accuracy"] == 0.0
    assert metrics["material_multi_label_f1"] == 0.0
    assert metrics["unknown_miss_rate"] == 0.8
    assert metrics["abstention_recall"] == 1.0
    assert metrics["abstention_precision"] > 0.0


def test_compute_metrics_abstain_misses_known() -> None:
    pred = [dict(GOLD[0], primary_material=[], primary_process="", laser_type=""), dict(GOLD[1])]
    metrics = compute_metrics(GOLD, pred)
    assert metrics["abstention_recall"] == 1.0
    assert metrics["unknown_miss_rate"] == 0.6
    assert metrics["material_multi_label_recall"] == 0.0


def test_compute_metrics_evidence_page_mismatch() -> None:
    pred = [
        dict(GOLD[0], material_mentions=[{"raw_text": "diamond", "canonical_material_id": "Diamond", "role": "primary_workpiece", "page": 2}]),
        dict(GOLD[1]),
    ]
    metrics = compute_metrics(GOLD, pred)
    assert metrics["evidence_page_accuracy"] == 0.0
    assert metrics["evidence_page_total"] == 1


def test_multi_label_f1_partial() -> None:
    gold = [dict(GOLD[0], primary_material=["Diamond", "SiC"])]
    pred = [dict(GOLD[0], primary_material=["Diamond"])]
    metrics = compute_metrics(gold, pred)
    assert metrics["material_multi_label_precision"] == 1.0
    assert metrics["material_multi_label_recall"] == 0.5
    assert metrics["material_multi_label_f1"] == pytest.approx(2 / 3, abs=1e-4)
