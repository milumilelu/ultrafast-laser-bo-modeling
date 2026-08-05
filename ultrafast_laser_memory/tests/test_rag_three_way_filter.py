from __future__ import annotations

from ultrafast_knowledge.rag.metadata_filter import (
    apply_metadata_filters_three_way,
    evidence_waterfall,
    match_tier,
    matches_filters_three_way,
    tier_for_hit,
)
from ultrafast_knowledge.rag.relaxed_query import _three_way_stats


def _hit(metadata: dict, review_status: str = "accepted") -> dict:

    return {
        "chunk_id": "c-1",
        "paper_id": "p-1",
        "metadata": metadata,
        "review_status": review_status,
    }


def test_match_tier_known_match_with_alias() -> None:
    assert match_tier("CFRP", "碳纤维复合板", "material") == "known_match"
    assert match_tier("碳纤维复合材料", "CFRP", "material") == "known_match"
    assert match_tier("femtosecond", "fs", "laser_type") == "known_match"


def test_match_tier_unknown_for_missing_metadata() -> None:
    assert match_tier(None, "CFRP", "material") == "unknown"
    assert match_tier("", "CFRP", "material") == "unknown"
    assert match_tier([], "CFRP", "material") == "unknown"
    assert match_tier("CFRP", None, "material") == "no_filter"


def test_match_tier_known_mismatch() -> None:
    assert match_tier("Diamond", "CFRP", "material") == "known_mismatch"
    assert match_tier("ps", "fs", "laser_type") == "known_mismatch"


def test_tier_for_hit_with_json_metadata() -> None:
    import json

    hit = {
        "chunk_id": "c-2",
        "paper_id": "p-2",
        "metadata_json": json.dumps({"material": "Diamond", "laser_type": "fs"}),
    }
    tiers = tier_for_hit(hit, {"material": "CFRP", "laser_type": "fs"})
    assert tiers == {"material": "known_mismatch", "laser_type": "known_match"}


def test_tier_for_hit_unknown_when_no_material_tag() -> None:
    hit = {"chunk_id": "c-3", "paper_id": "p-3", "metadata": {"laser_type": "fs"}}
    tiers = tier_for_hit(hit, {"material": "CFRP"})
    assert tiers == {"material": "unknown"}


def test_three_way_filter_keeps_unknown_drops_mismatch() -> None:
    hits = [
        _hit({"material": "CFRP"}, "accepted"),
        _hit({"material": "Diamond"}, "accepted"),
        _hit({"laser_type": "fs"}, "accepted"),
    ]
    kept, counts = apply_metadata_filters_three_way(hits, {"material": "CFRP"})
    assert {h["metadata"]["material"] for h in kept if "material" in h["metadata"]} == {"CFRP"}
    assert any("metadata_match_tiers" in hit for hit in kept)
    unknown_hit = next(h for h in kept if "material" not in h["metadata"])
    assert unknown_hit["metadata_match_tiers"] == {"material": "unknown"}
    assert counts == {"known_match": 1, "unknown": 1, "known_mismatch": 1, "no_filter": 0}


def test_three_way_rejects_reviewed_rejected() -> None:
    hits = [_hit({"material": "CFRP"}, "rejected")]
    kept, counts = apply_metadata_filters_three_way(hits, {"material": "CFRP"})
    assert kept == []
    assert counts["known_mismatch"] == 0


def test_matches_filters_three_way() -> None:
    assert matches_filters_three_way(_hit({"material": "CFRP"}), {"material": "CFRP"})
    assert matches_filters_three_way(_hit({"laser_type": "fs"}), {"material": "CFRP"})
    assert not matches_filters_three_way(_hit({"material": "Diamond"}), {"material": "CFRP"})
    assert matches_filters_three_way(_hit({"material": "CFRP"}), None)


def test_evidence_waterfall_reports_three_way_tiers() -> None:
    raw = [
        _hit({"material": "CFRP", "not_usable_for": ["direct_parameter_recommendation"]}, "accepted"),
        _hit({"material": "Diamond"}, "accepted"),
        _hit({"laser_type": "fs"}, "accepted"),
    ]
    waterfall = evidence_waterfall(raw, {"material": "CFRP"}, "literature_background")
    assert waterfall["scope_match"] == 2
    assert waterfall["three_way"] == {"known_match": 1, "unknown": 1, "known_mismatch": 1, "no_filter": 0}


def test_relaxed_three_way_stats() -> None:
    hits = [
        _hit({"material": "CFRP"}),
        _hit({"material": "Diamond"}),
        _hit({"laser_type": "fs"}),
        _hit({"material": "AlSiC", "laser_type": "fs"}),
    ]
    stats = _three_way_stats(hits, {"material": "CFRP"})
    assert stats == {"known_match": 1, "unknown": 1, "known_mismatch": 2, "no_filter": 0}
