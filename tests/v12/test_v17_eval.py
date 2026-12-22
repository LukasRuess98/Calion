"""v17 Teil D evaluation (scripts/paper_2/v17_eval.py): interval arithmetic of D2/D3/D4, D6 definition, line hours, table writer. No solver, no campaign file."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v17_eval as E  # noqa: E402
from v12_eval import Iv  # noqa: E402


def pv(e, v, tac_lb, tac_ub, b=(100e3, 120e3), a_tank=20e3, a_conn=5e3, shift=0.0, net="SB", p_used=40.0, h_lim=10):
    """a synthetic point_value() result with just the keys the table functions read."""
    s_t = Iv(b[0] - a_tank - a_conn - 0.0, b[1] - a_tank - a_conn)
    return {"E_MWh": e, "V_m3": v, "dT_K": 30.0, "hours_mean_load": e / E.MEAN_LOAD_MW[net], "B": Iv(*b), "A_tank": a_tank, "A_conn": a_conn,
            "S_T": s_t, "breakeven": Iv(200.0, 300.0), "tank_eur_per_m3": 300.0, "cycles": 100.0, "P_used_MW": p_used, "P_MW": 50.0, "E_over_P_h": e / 50.0,
            "h_at_limit": h_lim, "h_soc_full": 3, "h_soc_min": 4, "status": "ok", "width_pct": 0.05, "tac_lb": tac_lb, "tac_ub": tac_ub,
            "tac_lb_ii": tac_lb - shift, "tac_ub_ii": tac_ub - shift}


def test_ids_follow_the_v14_naming():
    assert E.rid_tes("SB", "HK2", 292.0) == "SB-HK2-WP0-T292-hub"
    assert E.rid_tes("MM", "HK0", 2.7) == "MM-HK0-WP0-T2.7-hub"
    assert E.rid_tes("SB", "HK2", 146.0, suffix="-FL") == "SB-HK2-WP0-T146-hub-FL"
    assert E.rid_ref("MM", "HK2") == "MM-HK2-WP0-T0-none"


def test_usable_needs_status_and_balance():
    assert E.usable({"point_status": "ok", "balance_status": "ok"})
    assert E.usable({"point_status": "imprecise", "balance_status": "ok"})
    assert not E.usable({"point_status": "failed", "balance_status": "ok"})
    assert not E.usable({"point_status": "ok", "balance_status": "open"})
    assert not E.usable(None)


def test_d2_difference_of_certified_intervals_and_resolution_limit():
    a = pv(73.0, 1700.0, tac_lb=1000.0, tac_ub=1010.0)
    b = pv(146.0, 3400.0, tac_lb=980.0, tac_ub=985.0, a_tank=35e3)
    pairs, win = E.d2_rows({("SB", "HK2"): {73.0: a, 146.0: b}})
    r = pairs[0]
    # dS_T = TAC(E1) - TAC(E2) = [lb1 - ub2; ub1 - lb2] = [15; 30] EUR -> 0.015 .. 0.030 kEUR
    assert r["dS_T_lo_kEUR"] == pytest.approx(15 / 1000)
    assert r["dS_T_hi_kEUR"] == pytest.approx(30 / 1000)
    assert r["aufgeloest"] is True
    assert r["Aufloesungsgrenze_kEUR"] == pytest.approx((10 + 5) / 1000)
    assert r["dA_tank_kEUR"] == pytest.approx(15.0)
    assert r["dB_je_MWh_lo_kEUR"] == pytest.approx((100e3 - 120e3) / 73.0 / 1000)
    assert win[0]["beste_Groesse_MWh"] == 146.0


def test_d2_overlapping_bounds_are_not_resolved_and_form_a_flat_optimum():
    a = pv(146.0, 3400.0, 1000.0, 1010.0)
    b = pv(292.0, 6800.0, 1005.0, 1020.0)
    c = pv(585.0, 13600.0, 1100.0, 1110.0)
    pairs, win = E.d2_rows({("SB", "HK0"): {146.0: a, 292.0: b, 585.0: c}})
    assert pairs[0]["aufgeloest"] is False
    assert pairs[1]["aufgeloest"] is True
    w = win[0]
    assert w["beste_Groesse_MWh"] == 146.0
    assert w["Groessen_im_Optimum"] == "146, 292"
    assert w["flaches_Optimum_bis_MWh"] == 292.0


def test_d2_variant_ii_shift_moves_both_bounds():
    a = pv(73.0, 1700.0, 1000.0, 1010.0, shift=-50.0)
    b = pv(146.0, 3400.0, 1000.0, 1010.0, shift=0.0)
    pairs, _ = E.d2_rows({("SB", "HK2"): {73.0: a, 146.0: b}})
    # TAC_ii(73) = 1050..1060, TAC_ii(146) = 1000..1010 -> dS_T = [40; 60]
    assert pairs[0]["dS_T_lo_kEUR"] == pytest.approx(40 / 1000)
    assert pairs[0]["dS_T_hi_kEUR"] == pytest.approx(60 / 1000)


def test_d4_equal_hours_pairs_only_use_matching_sizes():
    P = {("SB", "HK2"): {146.0: pv(146.0, 3400.0, 1.0, 2.0), 292.0: pv(292.0, 6800.0, 1.0, 2.0)},
         ("MM", "HK2"): {2.7: pv(2.7, 70.0, 1.0, 2.0, net="MM"), 5.4: pv(5.4, 140.0, 1.0, 2.0, net="MM"), 14.0: pv(14.0, 360.0, 1.0, 2.0, net="MM")}}
    rows = E.d4_rows(P)
    keys = {(r["Stunden_mittlerer_Last"], r["Netz"], r["E_MWh"]) for r in rows}
    assert keys == {("2 h", "DHN-A", 146.0), ("2 h", "DHN-B", 2.7), ("4 h", "DHN-A", 292.0), ("4 h", "DHN-B", 5.4)}
    assert all(r["Hinweis"].endswith("nicht leistungsbegrenzt") == (r["Netz"] == "DHN-B") for r in rows)


def test_d3_share_of_the_disadvantage_removed_by_the_store(monkeypatch):
    def fake_tac(r):
        return r["tac"]
    runs = {"SB-HK0-WP0-T0-none": {"point_status": "ok", "balance_status": "ok", "tac": E.ev.Tac(1010.0, 1000.0, "solved", False)},
            "SB-HK2-WP0-T0-none": {"point_status": "ok", "balance_status": "ok", "tac": E.ev.Tac(1110.0, 1100.0, "solved", False)}}
    monkeypatch.setattr(E.ev, "tac_of", fake_tac)
    P = {("SB", "HK0"): {146.0: pv(146.0, 3400.0, 990.0, 995.0)}, ("SB", "HK2"): {146.0: pv(146.0, 3400.0, 1040.0, 1045.0)}}
    rows = E.d3_rows(runs, P)
    assert rows[0]["E_MWh"] == 0 and rows[0]["Nachteil_lowered_minus_measured_lo_kEUR"] == pytest.approx(90 / 1000)
    r = rows[1]                       # [1040 - 995; 1045 - 990] = [45; 55]
    assert r["Nachteil_lowered_minus_measured_lo_kEUR"] == pytest.approx(45 / 1000)
    assert r["Anteil_abgesichert_lo"] is not None and r["Anteil_abgesichert_lo"] <= r["Anteil_abgesichert_hi"]
    assert 0.0 < r["Anteil_abgesichert_lo"] < 1.0


def test_d6_overhang_value(monkeypatch):
    n = 24
    gb = np.zeros(n)
    gb[2:5] = 1.3
    dem = np.full(n, 2.0)
    dem[2:5] = 4.3
    h = pd.DataFrame({"Q_gasboiler_MW": gb, "Q_biomass_MW": np.full(n, 3.3), "Q_demand_total_MW": dem, "Q_loss_total_MW": np.zeros(n), "Q_chp_MW": np.zeros(n)})
    monkeypatch.setattr(E, "hourly", lambda r: h)
    rows = E.d6_rows({"MM-HK0-WP0-T0-none": {"scenario_id": "MM-HK0-WP0-T0-none", "point_status": "ok", "balance_status": "ok"}})
    r = rows[0]
    assert r["Ueberhang_MWh_a"] == pytest.approx(0.9)            # (1.3 - 1.0) MW x 3 h
    assert r["Ueberhang_Anteil_der_GB_Energie"] == pytest.approx(0.9 / 3.9)
    assert r["Dauer_h_Tag_max"] == 3
    assert r["Bedarf_der_GB_MWh_Tag_max"] == pytest.approx(3.0)
    assert r["GB_Mindestlast_MW"] == pytest.approx(1.3)


def test_line_hours_counts_99_percent_of_the_runs_own_limit_and_skips_aux_pipes(tmp_path, monkeypatch):
    d = tmp_path / "out" / "year" / "X"
    d.mkdir(parents=True)
    pd.DataFrame({"pipe_id": ["a", "b"], "m_dot_max_kg_s": [100.0, 200.0]}).to_csv(d / "pipes.csv", index=False)
    st = pd.DataFrame({"pipe_id": ["a"] * 4 + ["b"] * 4 + ["a_P"] * 4, "m_dot_kg_s": [99.0, -99.5, 98.9, 50.0, 100.0, 10.0, 10.0, 10.0, 1.0, 1.0, 1.0, 1.0]})
    st.to_parquet(d / "pipe_state_hourly.parquet")
    monkeypatch.setattr(E, "ROOT", tmp_path)
    out = E.line_hours({"source_dir": "out", "scenario_id": "X"})
    assert out == {"a": 2, "b": 0}


def test_write_table_csv_and_markdown(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "OUT", tmp_path / "t")
    E.write_table("x", [{"a": 1.2345, "b": True, "c": None}], "Titel", "Hinweis")
    assert (tmp_path / "t" / "x.csv").read_text(encoding="utf-8").splitlines()[0] == "a,b,c"
    md = (tmp_path / "t" / "x.md").read_text(encoding="utf-8")
    assert "| 1.23 | ja | – |" in md and md.rstrip().endswith("Hinweis")
    E.write_table("leer", [], "Leer")
    assert "noch keine ausgewerteten Punkte" in (tmp_path / "t" / "leer.md").read_text(encoding="utf-8")
