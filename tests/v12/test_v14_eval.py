"""v14 Teil C evaluation (no solver): pending points, split of the storage value, I_S formula, wrg flag, old-versus-new grouping."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v12_eval as ev  # noqa: E402
import v14_eval as v14  # noqa: E402
from v12_eval import Iv  # noqa: E402

needs_v14 = pytest.mark.skipif(not v14.CSV14.exists() or not (ROOT / "output" / "v14").exists(), reason="v14 results not on this machine")


@pytest.fixture(scope="module")
def runs():
    return v14.load_v14()


@pytest.fixture(scope="module")
def rows(runs):
    return v14.storage_rows(runs)


def test_degressive_hook_covers_v13_and_v14_only():
    assert v14.is_degressive({"source_dir": "output/v14/stufe1/SB/x"}) and v14.is_degressive({"source_dir": r"output\v13\stufe1\SB\x"})
    assert not v14.is_degressive({"source_dir": "output/v12/stufe1/SB/x"}) and not v14.is_degressive(None)
    assert ev.is_v13_run({"source_dir": "output/v14/stufe1/SB/x"})            # the hook v12_eval prices the tank with


def test_wrg_flag_rule(monkeypatch, tmp_path):
    monkeypatch.setattr(v14, "WRG_CONFIRMED", tmp_path / "WRG_UNIT_CONFIRMED.txt")
    assert v14.wrg_flag({}, "SB-HK0-WP0-T0-none", 0) == "no_hp"
    assert v14.wrg_flag({}, "SB-HK0-WP8-T0-none", 8) == "yes"
    (tmp_path / "WRG_UNIT_CONFIRMED.txt").write_text("confirmed by the author", encoding="utf-8")
    assert v14.wrg_flag({}, "SB-HK0-WP8-T0-none", 8) == "confirmed" and v14.wrg_flag({}, "SB-HK0-WP0-T0-none", 0) == "no_hp"
    assert v14.wrg_flag({"x": {"wrg_unit_unconfirmed": "yes"}}, "x", 8) == "yes"       # a run row's own flag wins


def test_flag_agrees_with_runs_log():
    sys.path.insert(0, str(ROOT))
    from scripts.paper_2.v12 import runs_log
    for wp in (0, 8):
        assert v14.wrg_flag({}, "x", wp) == runs_log.wrg_unit_flag(wp, confirmed=v14.WRG_CONFIRMED.exists())


def test_missing_points_are_pending_not_errors():
    r = v14.storage_row({}, "HK2RL35", "hub", 8)
    assert r["status"] == "ausstehend" and "B5" in r["pending"] and r["wrg_unit_unconfirmed"] == ("confirmed" if v14.WRG_CONFIRMED.exists() else "yes")
    r0 = v14.storage_row({}, "HK2RL35", "hub", 0)
    assert r0["status"] == "ausstehend" and "B7" in r0["pending"] and r0["wrg_unit_unconfirmed"] == "no_hp"
    assert v14.storage_row({}, "HK0", "source", 8)["pending"].startswith("B3")
    assert v14.interaction_rows({}, [v14.storage_row({}, hk, s, w) for (hk, s, w) in v14.PLANNED])[0]["status"] == "ausstehend"


def test_pending_label_names_block():
    assert v14.pending_label(["SB-HK0-WP8-T146-source", "SB-X"]) == "B3 (SB-HK0-WP8-T146-source), SB-X"


def test_diff_interval_of_independent_intervals():
    d = v14.diff_iv(Iv(5.0, 9.0), Iv(1.0, 2.0))
    assert (d.lo, d.hi) == (3.0, 8.0)


@needs_v14
def test_every_solved_row_splits_exactly_and_reconciles(rows):
    solved = [r for r in rows if r["status"] != "ausstehend"]
    assert solved, "no solved storage row"
    for r in solved:
        assert r["S_T_lo"] == pytest.approx(r["B_lo"] - r["A_tank_EUR"] - r["A_conn_EUR"], abs=1e-6)
        assert r["S_T_hi"] == pytest.approx(r["B_hi"] - r["A_tank_EUR"] - r["A_conn_EUR"], abs=1e-6)
        assert r["balance_ok"] and r["valid"]
        if r.get("recon_dev_EUR") is not None:
            assert abs(r["recon_dev_EUR"]) < 1.0, r["id"]               # model annuity = measured investment rows
        assert r["cap_asrun_MW"] == pytest.approx(50.0)                 # A5: fixed connection of every v14 storage point
        assert r["P_used_MW"] <= r["cap_asrun_MW"] + 1e-6
        assert r["wrg_unit_unconfirmed"] == ("no_hp" if r["WP_MW"] == 0 else ("confirmed" if v14.WRG_CONFIRMED.exists() else "yes"))


@needs_v14
def test_tank_price_is_the_same_in_variants_i_and_ii(rows):
    for r in rows:
        if r["status"] != "ausstehend":
            assert r["A_tank_asrun_EUR"] == pytest.approx(r["A_tank_EUR"])        # v14 charges the degressive tank in the objective


@needs_v14
def test_corner_is_analytic_and_carries_paired_design(runs, rows):
    by = {(r["HK"], r["site"], r["WP_MW"]): r for r in rows}
    c, w = by[("HK2", "source", 0)], by[("HK2", "source", 8)]
    assert c["status"] == "analytische Ecke" and c["breakeven_lo"] is None and c["Strafe_EUR"] == 0.0
    assert c["P_used_MW"] == pytest.approx(w["P_used_MW"]) and c["A_conn_EUR"] == pytest.approx(w["A_conn_EUR"])
    t_ref = ev.tac_of(runs["SB-HK2-WP0-T0-none"])
    assert c["TAC_hi"] == pytest.approx(t_ref.ub + c["A_tank_asrun_EUR"] + c["A_conn_asrun_EUR"])


@needs_v14
def test_interaction_matches_the_formula_from_the_csv(runs, rows):
    isr = {(r["HK"], r["site"]): r for r in v14.interaction_rows(runs, rows)}
    r = isr[("HK2", "hub")]
    t = {k: ev.tac_of(runs[i]) for k, i in (("0", "SB-HK2-WP0-T0-none"), ("W", "SB-HK2-WP8-T0-none"),
                                             ("T", "SB-HK2-WP0-T146-hub"), ("WT", "SB-HK2-WP8-T146-hub"))}
    assert r["I_S_lo"] == pytest.approx(t["W"].lb + t["T"].lb - t["0"].ub - t["WT"].ub)
    assert r["I_S_hi"] == pytest.approx(t["W"].ub + t["T"].ub - t["0"].lb - t["WT"].lb)
    assert r["equal_cap"] and r["dI_S_ii_EUR"] == pytest.approx(0.0)
    assert isr[("HK2", "source")]["verdict"] == "strukturell"


@needs_v14
def test_site_difference_is_consistent_with_the_two_intervals(runs, rows):
    s = {r["HK"]: r for r in v14.site_rows(runs, rows)}["HK2"]
    # the sharper difference must lie inside the difference of the two stand-alone intervals
    assert s["diff_lo"] >= s["S_T_hub_lo"] - s["S_T_source_hi"] - 1e-6 and s["diff_hi"] <= s["S_T_hub_hi"] - s["S_T_source_lo"] + 1e-6


@needs_v14
def test_hk2rl_table_reads_all_eight_points(runs, rows):
    rl = v14.rl_table(runs, rows)
    assert rl["pending"] == [] and set(rl["cols"]) == set(v14.LEVELS)
    c = rl["cols"]["HK2"]
    assert c["status_WP0"] == "ok" and c["SCOP_WP0"] is None and c["SCOP_WP8"] == pytest.approx(float(runs["SB-HK2-WP8-T0-none"]["HP_SCOP"]))
    assert c["sat_any_WP0"] >= max(c["sat_ava_WP0"], c["sat_bmhkw_WP0"], c["sat_gtost_WP0"])
    assert rl["cols"]["HK2RL40"]["storage_planned"] is False and rl["cols"]["HK2RL35"]["storage_planned"] is True


@needs_v14
def test_old_new_heat_pump_value_uses_matching_pairs(runs, rows):
    """S_W of v13 in the comparison equals the v13 table (a mis-grouped pair gave nonsense once)."""
    rl = v14.rl_table(runs, rows)
    isr = v14.interaction_rows(runs, rows)
    res = v14.old_new(runs, rows, isr, rl)
    sw = {r["HK"]: r for r in res["derived"] if r["quantity"].startswith("Wärmepumpenwert")}
    with open(v14.V13_TABLES / "t2_interaction_IS.csv", newline="", encoding="utf-8") as fh:
        t2 = {(r["HK"], r["site"]): r for r in csv.DictReader(fh) if r["network"] == "SB"}
    assert sw["HK2"]["v13_lo"] == pytest.approx(float(t2[("HK2", "hub")]["S_W_lo"]), abs=1.0)
    assert sw["HK2"]["v13_hi"] == pytest.approx(float(t2[("HK2", "hub")]["S_W_hi"]), abs=1.0)
    assert sw["HK0"]["v13_lo"] == pytest.approx(float(t2[("HK0", "hub")]["S_W_lo"]), abs=1.0)
    ids = [r["id"] for r in res["tac"]]
    assert "SB-HK0-WP0-T146-source" not in ids and "SB-HK2-WP0-T146-source" not in ids           # analytic corners are not runs
    t0 = next(r for r in res["tac"] if r["id"] == "SB-HK0-WP0-T0-none")
    assert t0["wirkt"].startswith("nur Datenfix") and t0["wrg_unit_unconfirmed"] == "no_hp"
