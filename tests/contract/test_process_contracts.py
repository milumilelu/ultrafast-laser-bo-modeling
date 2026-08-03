import pytest
from pydantic import ValidationError

from packages.process_contracts.schemas import Evidence, ProcessQuality


def test_sa_and_ra_cannot_be_silently_untyped():
    with pytest.raises(ValidationError):
        ProcessQuality(roughness_um=1.2)


def test_llm_style_numeric_prior_fields_are_rejected():
    with pytest.raises(ValidationError):
        Evidence.model_validate(
            {
                "evidence_id": "E-BAD",
                "source_type": "literature",
                "claim_type": "parameter_direction",
                "parameter": "passes",
                "target": "depth_um",
                "claim": {"direction": "positive", "confidence": 0.83},
                "scope": {},
                "provenance": {"source_id": "TEST"},
                "review_status": "approved",
            }
        )
