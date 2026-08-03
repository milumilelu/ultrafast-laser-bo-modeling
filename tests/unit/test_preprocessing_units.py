"""单位换算：显式单位必须优先于数值启发式（P1-5）。"""

from __future__ import annotations

import pandas as pd
import pytest

from src.preprocessing import _unit_transform


def test_explicit_ps_unit_is_never_divided() -> None:
    series = pd.Series([100.0, 200.0, 300.0])
    result = _unit_transform("pulse_width_ps", "pulse_width_ps", series)
    assert list(result) == [100.0, 200.0, 300.0]


def test_explicit_fs_unit_is_divided() -> None:
    series = pd.Series([500.0, 8000.0])
    result = _unit_transform("脉宽fs", "pulse_width_ps", series)
    assert list(result) == [0.5, 8.0]


def test_unitless_high_median_still_uses_heuristic() -> None:
    # 无单位字段且中位数 > 50：按 fs 推断
    series = pd.Series([100.0, 200.0])
    result = _unit_transform("脉宽", "pulse_width_ps", series)
    assert list(result) == [0.1, 0.2]


def test_explicit_um_hatch_is_kept() -> None:
    series = pd.Series([4.0, 8.0])
    result = _unit_transform("hatch_spacing_um", "hatch_spacing_um", series)
    assert list(result) == [4.0, 8.0]


def test_explicit_mm_hatch_is_scaled() -> None:
    series = pd.Series([0.004, 0.008])
    result = _unit_transform("填充间距mm", "hatch_spacing_um", series)
    assert list(result) == [4.0, 8.0]
