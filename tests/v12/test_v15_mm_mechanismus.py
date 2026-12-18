"""v15 (2026-12-17): Memmingen mechanism tables (M1-M5), no solver. Synthetic hours for the arithmetic, the real runs for the reconciliation."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v15_mm_mechanismus as mm  # noqa: E402

P = mm.plant_params(yaml.safe_load(mm.CFG.read_text(encoding="utf-8")))
COLS = ["Q_demand_total_MW", "Q_loss_total_MW", "Q_gasboiler_MW", "Q_chp_MW", "Q_hp_total_MW", "Q_ek_MW", "Q_storage_charge_MW", "Q_storage_discharge_MW",
        "Q_biomass_MW", "P_chp_el_MW", "P_sell_MW", "P_buy_MW", "P_hp_el_MW", "F_chp_gas_MW", "F_gasboiler_MW", "F_biomass_MW", "ef_grid_kg_MWh",
        "lambda_buy_eur_MWh"]


def frame(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows).fillna(0.0)               # a column named in some hours only is 0 in the others
    for c in COLS:
        if c not in df:
            df[c] = 0.0
    return df


def test_plant_data_come_from_the_configuration():
    assert P["boiler_minload_MW"] == pytest.approx(13.0 * 0.1) and P["bio_cap"] == pytest.approx(3.3)
    assert P["c_boiler_fc"] == pytest.approx((58.6 + 0.2 * 100) / 0.90) and P["c_bio_fc"] == pytest.approx((20.0 + 0.02 * 100) / 0.85)
    assert P["c_boiler"] - P["c_bio"] == pytest.approx(P["c_boiler_fc"] + 1.1 - P["c_bio_fc"] - 1.65)


def test_boiler_heat_splits_into_shortfall_and_minimum_load_overhang():
    # hour 1: need 4.0 MW, biomass at 2.7, boiler at its minimum 1.3 -> shortfall 0.7, overhang 0.6; hour 2: boiler off
    h = frame([dict(Q_demand_total_MW=3.7, Q_loss_total_MW=0.3, Q_gasboiler_MW=1.3, Q_biomass_MW=2.7),
               dict(Q_demand_total_MW=2.0, Q_loss_total_MW=0.3, Q_biomass_MW=2.3)])
    s, o, at_min = mm.shortfall_overhang(h, P)
    assert (s, o, at_min) == (pytest.approx(0.7), pytest.approx(0.6), 1)
    assert s + o == pytest.approx(h["Q_gasboiler_MW"].sum())
    ph = mm.phys(h, P)
    assert ph["hours_need_over_bio"] == 1 and ph["energy_over_bio_MWh"] == pytest.approx(0.7) and ph["boiler_hours"] == 1


def test_discharge_and_other_sources_reduce_the_shortfall():
    h = frame([dict(Q_demand_total_MW=3.7, Q_loss_total_MW=0.3, Q_gasboiler_MW=1.3, Q_biomass_MW=2.7, Q_storage_discharge_MW=0.2)])
    s, o, _ = mm.shortfall_overhang(h, P)
    assert s == pytest.approx(0.5) and s + o == pytest.approx(1.3)


def test_quartile_split_conserves_the_total():
    price = np.arange(100.0)
    x = np.linspace(0.0, 1.0, 100)
    q = mm.quartile_split(price, x)
    assert len(q) == 4 and sum(q) == pytest.approx(x.sum()) and q[0] < q[3]


def row(**costs):
    d = {f"cost_{k}_EUR": str(v) for k, v in costs.items()}
    d["UB_EUR"] = str(sum(costs.values()))
    return d


def test_cost_rows_reconcile_exactly_and_count_every_column_once():
    ref = frame([dict(F_gasboiler_MW=2.0, F_biomass_MW=3.0, F_chp_gas_MW=0.2, P_buy_MW=0.01, ef_grid_kg_MWh=300.0)])
    st = frame([dict(F_gasboiler_MW=0.5, F_biomass_MW=4.0, F_chp_gas_MW=0.2, P_buy_MW=0.02, ef_grid_kg_MWh=300.0)])
    r0 = row(Fuel_cost=2.0 * 58.6 + 3.0 * 20 + 0.2 * 58.6, CO2_cost=(2.2 * 200 + 3 * 20) * 0.1 + 0.01 * 300 * 0.1, Capex_cost=0.0, Pressure_slack_cost=5.0)
    r1 = row(Fuel_cost=0.5 * 58.6 + 4.0 * 20 + 0.2 * 58.6, CO2_cost=(0.7 * 200 + 4 * 20) * 0.1 + 0.02 * 300 * 0.1, Capex_cost=30.0, Pressure_slack_cost=6.0, Zusatz_cost=1.0)
    c = mm.cost_table(r0, r1, ref, st, P)
    d_ub = float(r0["UB_EUR"]) - float(r1["UB_EUR"])
    assert mm.rows_sum(c) == pytest.approx(d_ub)                                   # the unnamed columns (Pressure_slack, Zusatz) are counted once, in 'other'
    assert c["other"] == pytest.approx(-1.0 - 1.0)
    assert abs(c["fuel_split_residual"]) < 1e-9                                   # the plant-class split reproduces the fuel and CO2 rows
    assert mm.rows_sum(c, exclude=mm.INVEST_ROWS) == pytest.approx(d_ub + 30.0)    # B = rows without the store investment


@pytest.mark.skipif(not (ROOT / "output" / "v14" / "stufe1" / "MM" / "MM-HK0-WP0-T14-hub" / "year").exists(), reason="Memmingen result files not on this machine")
def test_real_runs_reconcile_and_b_lies_in_the_certified_interval():
    rows = mm.build(mm.load_runs(), P, mm.load_end())
    ok = [r for r in rows if not r["pending"]]
    assert len(ok) == 6
    for r in ok:
        assert r["sum_rows"] == pytest.approx(r["d_tac"], abs=1.0)
        assert r["B_lo"] - 1.0 <= r["B_pt"] <= r["B_hi"] + 1.0
        assert abs(r["costs"]["fuel_split_residual"]) < 1000.0                    # < 1 kEUR/a of the fuel and CO2 rows left unexplained by the class split
        s, o = r["phys_ref"]["shortfall_MWh"], r["phys_ref"]["overhang_MWh"]
        assert s + o == pytest.approx(r["phys_ref"]["boiler_MWh"])


def test_minimum_load_facts_count_hours_months_and_starts():
    # hour 1 (Jan): boiler at its minimum 1.3 MW, need 3.6 -> rest 0.3 < 1.3 ; hour 2 (Jan): boiler off ; hour 3 (Jan): boiler on at 2.0 (rest 2.0) ; hour 4 (Jul): off
    h = frame([dict(Q_demand_total_MW=3.4, Q_loss_total_MW=0.2, Q_gasboiler_MW=1.3, Q_biomass_MW=2.3),
               dict(Q_demand_total_MW=2.0, Q_loss_total_MW=0.2, Q_biomass_MW=2.2),
               dict(Q_demand_total_MW=5.0, Q_loss_total_MW=0.3, Q_gasboiler_MW=2.0, Q_biomass_MW=3.3),
               dict(Q_demand_total_MW=1.0, Q_loss_total_MW=0.1, Q_biomass_MW=1.1)])
    h["timestamp"] = pd.to_datetime(["2025-01-01 00:00", "2025-01-01 01:00", "2025-01-01 02:00", "2025-07-01 00:00"])
    f = mm.minlast_facts(h, P)
    assert f["hours_on"] == 2 and f["hours_at_min"] == 1 and f["hours_rest_below_min"] == 1 and f["starts"] == 2
    assert f["hours_at_min_summer"] == 0 and f["months_on"][0] == 2 and sum(f["months_on"]) == 2 and f["boiler_MWh"] == pytest.approx(3.3)


def test_fuel_gain_split_adds_up_to_the_measured_gain():
    ref = {"shortfall_MWh": 300.0, "overhang_MWh": 400.0, "boiler_MWh": 700.0, "biomass_MWh": 13000.0, "charge_MWh": 0.0}
    t = {"shortfall_MWh": 0.0, "overhang_MWh": 0.0, "boiler_MWh": 0.0, "biomass_MWh": 13000.0 + 700.0 + 50.0, "charge_MWh": 350.0, "discharge_MWh": 300.0}
    g = mm.fuel_gain_split({"phys_ref": ref, "phys_t": t}, P)
    assert g["peak"] + g["over"] + g["loss"] + g["rest"] == pytest.approx(g["total"])
    assert g["over"] / g["peak"] == pytest.approx(400.0 / 300.0)
    assert g["loss"] == pytest.approx(-(350.0 - 300.0) / 300.0 * P["c_bio_fc"])
