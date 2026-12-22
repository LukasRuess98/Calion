"""v17.2 short report (scripts/paper_2/v17_teil2.py): marginal electricity price, pump series from the dump, binding pressure limits. No solver, no campaign file."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v17_teil2 as T  # noqa: E402


def dump_var(values):
    """the dump stores an hourly series as {"1": v1, "2": v2, ...}"""
    return {str(i + 1): float(v) for i, v in enumerate(values)}


def test_network_from_run_id():
    assert T.net_of("SB-HK2-WP0-T0-none") == "SB"
    assert T.net_of("MM-HK0-WP0-T2.7-hub") == "MM"
    assert T.net_of("SB-HK0-WP0-T0-none-FL") == "SB"


def test_lower_makes_keys_case_insensitive():
    assert T.lower({"Producer_HKW_P_pump": 1, "Station_J_1_p_pump": 2}) == {"producer_hkw_p_pump": 1, "station_j_1_p_pump": 2}


def test_marginal_price_adds_grid_cost_only_when_buying_and_floors_selling_at_zero():
    h = pd.DataFrame({"lambda_buy_eur_MWh": [50.0, 50.0, -20.0, -20.0], "P_buy_MW": [3.0, 0.0, 3.0, 0.0]})
    m = T.marginal_price(h)
    assert m[0] == pytest.approx(50.0 + T.GRID_COST)         # buying: day-ahead price plus grid fee
    assert m[1] == pytest.approx(50.0)                        # selling: the price itself (one MWh less sold)
    assert m[2] == pytest.approx(-20.0 + T.GRID_COST)         # buying at a negative price still pays the grid fee
    assert m[3] == 0.0                                        # selling at a negative price is floored at zero


def test_pump_series_adds_all_producers_and_all_stations_separately():
    n = 3
    v = {"Producer_A_P_pump": dump_var([1, 2, 3]), "producer_B_p_pump": dump_var([0.5, 0.5, 0.5]),
         "Station_x_P_pump": dump_var([0.1, 0.1, 0.1]), "station_y_p_pump": dump_var([0.2, 0.0, 0.2]),
         "producer_A_pressure_supply": dump_var([5, 5, 5])}                    # not a pump variable, must be ignored
    prod, stat = T.pump_series(v, pd.DataFrame(index=range(n)))
    assert prod.tolist() == pytest.approx([1.5, 2.5, 3.5])
    assert stat.tolist() == pytest.approx([0.3, 0.1, 0.3])


def test_pressure_binding_counts_hours_at_the_station_minimum_and_the_producer_head_cap(monkeypatch):
    monkeypatch.setattr(T, "setpoints", lambda net: {"hkw": 10.0})              # head cap = 2 x setpoint = 20 bar
    n = 4
    v = {"station_c1_p_pump": dump_var([0] * n), "producer_hkw_p_pump": dump_var([0] * n),
         # consumer c1: supply - return = 0.7 (binding), 0.7, 2.0, 5.0  -> 2 binding hours
         "c1_pressure_supply": dump_var([5.7, 5.7, 7.0, 10.0]), "c1_pressure_return": dump_var([5.0, 5.0, 5.0, 5.0]),
         # producer hkw: 20 (binding), 12, 20, 20 -> 3 binding hours
         "hkw_pressure_supply": dump_var([25, 17, 25, 25]), "hkw_pressure_return": dump_var([5, 5, 5, 5])}
    r = T.pressure_binding(v, "SB", n)
    assert r["station_nodes"] == 1 and r["station_bind_h_max"] == 2 and r["station_bind_h_any"] == 2
    assert r["station_min_diff_bar"] == pytest.approx(0.7)
    assert r["head_nodes"] == 1 and r["head_bind_h_max"] == 3 and r["head_bind_by_node"] == {"hkw": 3}


def test_station_minimum_is_network_specific(monkeypatch):
    """DHN-B's transfer-station minimum is 0.6 bar (Memmingen_P2_base.yaml:75), DHN-A's 0.7 bar: a differential of 0.65 bar binds at DHN-A only."""
    monkeypatch.setattr(T, "setpoints", lambda net: {})
    v = {"station_c1_p_pump": dump_var([0, 0]), "c1_pressure_supply": dump_var([5.65, 5.65]), "c1_pressure_return": dump_var([5.0, 5.0])}
    assert T.pressure_binding(v, "SB", 2)["station_bind_h_any"] == 2          # 0.65 <= 0.7: binding at DHN-A
    assert T.pressure_binding(v, "MM", 2)["station_bind_h_any"] == 0          # 0.65 > 0.6: not binding at DHN-B


def test_pressure_binding_without_pressure_variables_reports_zero_hours(monkeypatch):
    monkeypatch.setattr(T, "setpoints", lambda net: {})
    r = T.pressure_binding({"station_c1_p_pump": dump_var([0, 0])}, "MM", 2)
    assert r["station_nodes"] == 0 and r["station_bind_h_any"] == 0 and r["head_bind_h_any"] == 0


def test_teil_b_pairs_follow_the_v14_naming():
    for label, base, widened in T.TEIL_B:
        assert widened == base + "-FL"
        assert base.startswith("SB-")
