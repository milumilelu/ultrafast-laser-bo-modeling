"""Gold RAG benchmark 数据文件 schema 校验。"""

from __future__ import annotations

from scripts.run_rag_benchmark import BENCHMARK_PATH, load_benchmark

REQUIRED_FIELDS = {
    "query",
    "filters",
    "gold_paper_id",
    "gold_chunk_ids",
    "expected_material_id",
    "expected_process_type",
    "expected_authority",
}


def test_benchmark_file_exists_and_is_valid_jsonl() -> None:
    assert BENCHMARK_PATH.exists()
    items = load_benchmark(BENCHMARK_PATH)
    assert len(items) >= 10, "至少 10 条代表性问题"
    for item in items:
        assert set(REQUIRED_FIELDS).issubset(item), sorted(REQUIRED_FIELDS - set(item))
        assert isinstance(item["filters"], dict)
        assert isinstance(item["gold_chunk_ids"], list)
        assert item["query"].strip()


def test_benchmark_covers_cfrp_synonyms() -> None:
    items = load_benchmark(BENCHMARK_PATH)
    queries = " | ".join(item["query"] for item in items)
    assert "CFRP" in queries or "carbon fiber" in queries or "碳纤维" in queries
    assert any(
        item["expected_material_id"] == "CFRP" for item in items
    ), "benchmark 必须覆盖 CFRP 语义归一"


def test_benchmark_contains_no_answer_case() -> None:
    items = load_benchmark(BENCHMARK_PATH)
    assert any(item.get("expect_no_result") for item in items)
