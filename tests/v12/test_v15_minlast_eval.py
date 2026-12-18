"""v15 (2026-12-18): evaluation of the gas boiler minimum load 0 % sensitivity, no solver."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v15_minlast_eval as ml  # noqa: E402


def test_share_of_the_base_value_that_hangs_on_the_minimum_load():
    s = ml.share_interval({"S_T_lo": 8.0, "S_T_hi": 10.0}, {"S_T_lo": 1.0, "S_T_hi": 2.0})
    assert s == pytest.approx((0.75, 0.9))                          # corners: (8-2)/8, (8-1)/8, (10-2)/10, (10-1)/10 -> min 0.75, max 0.9
    assert ml.share_interval({"S_T_lo": -1.0, "S_T_hi": 3.0}, {"S_T_lo": 0.0, "S_T_hi": 1.0}) is None   # base value not certainly positive


def test_pending_variant_rows_are_listed_not_invented():
    md = ml.markdown([{"HK": "HK0", "variant": "minlast0", "missing": ["MM-HK0-WP0-T0-none-minlast0"]}])
    assert "ausstehend" in md and "MM-HK0-WP0-T0-none-minlast0" in md


def test_the_variant_is_registered_in_the_sens_evaluation():
    import v15_sens_eval as se
    assert se.VARIANTS == ("base", "plus30", "minus30") and se.EXPECTED_GWH["minlast0"] == se.EXPECTED_GWH["base"]
    runs, missing = se.variant_runs({"MM-HK0-WP0-T0-none-minlast0": {"x": 1}}, "HK0", "minlast0")
    assert runs["MM-HK0-WP0-T0-none"]["variant_run_id"] == "MM-HK0-WP0-T0-none-minlast0" and missing == ["MM-HK0-WP0-T14-hub-minlast0"]
