import numpy as np

from packages.process_modeling.model_selection import (
    assert_no_group_leakage,
    group_cv_splits,
)


def test_group_cv_no_leakage():
    groups = np.asarray(["A", "A", "B", "B", "C", "C", "D", "D"])
    splitter, _ = group_cv_splits(groups, 4)
    splits = list(splitter.split(np.zeros((len(groups), 1)), groups, groups))
    assert_no_group_leakage(splits, groups)
    for train, test in splits:
        assert set(groups[train]).isdisjoint(groups[test])
