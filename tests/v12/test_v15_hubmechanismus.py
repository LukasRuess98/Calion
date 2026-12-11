"""v15 Teil A2 (no solver): the cost-row split of the hub storage value reconciles with the objective difference, the price-quartile split
covers every charged / discharged MWh, and the full-feed-line hours of the reference equal those of the HK2-RL table."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v15_hubmechanismus as hm  # noqa: E402


@pytest.fixture(scope="module")
def rows():
    r = hm.build(hm.ev14.load_v14())
    assert all(not x["pending"] for x in r), "all three WP0 hub pairs are solved since 2026-12-11"
    return r


def test_cost_rows_reconcile_with_the_objective_difference(rows):
    for r in rows:
        assert abs(r["sum_rows"] - r["d_tac_incumbent"]) < 1.0, r["HK"]


def test_quartiles_cover_every_mwh(rows):
    for r in rows:
        t = r["timing"]
        assert sum(t["charge_by_q"]) == pytest.approx(t["charge_GWh"], rel=1e-9)
        assert sum(t["discharge_by_q"]) == pytest.approx(t["discharge_GWh"], rel=1e-9)
        assert t["P_used_MW"] <= 50.0 + 1e-6 and t["hours_limit"] > 0


def test_reference_congestion_hours_match_the_hk2rl_table(rows):
    want = {"HK0": 314, "HK2": 4554, "HK2RL35": 815}
    for r in rows:
        assert r["phys_ref"]["sat_any_h"] == want[r["HK"]]


def test_store_does_not_reduce_the_full_feed_line_hours(rows):
    """the finding of Teil A2: the hub store increases (never reduces) the hours with a full feed line"""
    for r in rows:
        assert r["phys_t"]["sat_any_h"] >= r["phys_ref"]["sat_any_h"]


def test_fuel_split_explains_the_fuel_and_co2_rows(rows):
    for r in rows:
        assert abs(r["costs"]["fuel_split_residual"]) < 0.1 * abs(r["d_tac_incumbent"]), r["HK"]
