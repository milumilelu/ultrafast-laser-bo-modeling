import numpy as np

from packages.e2p.application.soft_prior import decayed_evidence_weight, log_prior_score


def test_soft_prior_is_nonzero_outside_and_decays_with_data():
    spec = {
        "range_preferences": [
            {"parameter": "x", "lower": 2.0, "upper": 4.0, "fixed_weight": 1.0}
        ]
    }
    scores = log_prior_score({"x": np.asarray([1.0, 3.0, 6.0])}, spec)
    assert scores[1] == 0
    assert scores[0] < 0 and scores[2] < scores[0]
    assert decayed_evidence_weight(0.2, 0.1, 100) < decayed_evidence_weight(0.2, 0.1, 1)
