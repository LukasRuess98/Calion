"""v15 Teil D evaluation (no solver): network switch, cost-row mechanism, comparison rows, pending handling, and the MM paths on real data."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v12_eval as ev  # noqa: E402
import v14_eval as e14  # noqa: E402
import v15_eval as v15  # noqa: E402

HEAD = ("scenario_id", "source_dir", "balance_status", "wrg_unit_unconfirmed", "UB_EUR", "LB_EUR")


@pytest.fixture(autouse=True)
def restore_v14_state(monkeypatch):
    """v15_eval.use() switches module state of v14_eval; give every test the SB state back afterwards (test_v14_eval shares the process)."""
    for name in ("NET", "HPW", "E_TES", "PLANNED", "OUT", "wrg_flag", "CSV14"):
        monkeypatch.setattr(e14, name, getattr(e14, name))
    yield


def _csv(tmp_path, ids):
    p = tmp_path / "runs.csv"
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=HEAD)
        w.writeheader()
        for i in ids:
            w.writerow({"scenario_id": i, "source_dir": "x", "balance_status": "ok"})
    return p


def test_use_switches_the_network_and_back():
    c = v15.use("MM")
    assert (e14.NET, e14.HPW, e14.E_TES) == ("MM", 1, 14) and c["conn"] == 4.8
    assert len(e14.PLANNED) == 8 and ("HK2", "source", 0) in e14.PLANNED
    assert e14.pid("HK2", 1, "hub") == "MM-HK2-WP1-T14-hub" and e14.pid("HK0", 0) == "MM-HK0-WP0-T0-none"
    v15.use("SB")
    assert (e14.NET, e14.HPW, e14.E_TES) == ("SB", 8, 146) and e14.pid("HK2", 8, "hub") == "SB-HK2-WP8-T146-hub"


def test_mm_flag_rule_never_asks_for_the_waste_heat_unit():
    assert v15._wrg_mm({}, "MM-HK0-WP0-T0-none", 0) == "no_hp"
    assert v15._wrg_mm({}, "MM-HK0-WP1-T0-none", 1) == "air_source"
    assert v15._wrg_mm({"x": {"wrg_unit_unconfirmed": "air_source"}}, "x", 1) == "air_source"      # a run row's own flag wins
    v15.use("MM")
    assert e14.wrg_flag is v15._wrg_mm
    v15.use("SB")
    assert e14.wrg_flag is v15._WRG_SB


def test_load_keeps_only_the_standard_points_of_one_network(tmp_path, monkeypatch):
    ids = ["SB-HK2-WP8-T146-hub", "SB-HK2-WP0-T146-hub-mask", "SB-HK2-WP0-T146-hub-100MW", "MM-HK2-WP1-T14-hub", "MM-HK0-WP0-T0-none"]
    monkeypatch.setattr(e14, "CSV14", _csv(tmp_path, ids))
    v15.use("SB")
    assert set(e14.load_v14()) == {"SB-HK2-WP8-T146-hub"}
    v15.use("MM")
    assert set(e14.load_v14()) == {"MM-HK2-WP1-T14-hub", "MM-HK0-WP0-T0-none"}


def test_cost_delta_adds_up_to_the_objective_difference_even_with_an_unknown_row():
    zero = {"cost_" + c: "0" for _, cols in v15.GROUPS for c in cols}              # every known cost column is present in a real run row
    ref = {**zero, "UB_EUR": "1000000", "cost_Fuel_cost_EUR": "400000", "cost_Capex_cost_EUR": "100000", "cost_Grid_energy_cost_EUR": "450000", "cost_Strange_cost_EUR": "50000"}
    t = {**zero, "UB_EUR": "970000", "cost_Fuel_cost_EUR": "350000", "cost_Capex_cost_EUR": "130000", "cost_Grid_energy_cost_EUR": "440000", "cost_Strange_cost_EUR": "50000"}
    d = v15.cost_delta(ref, t)
    assert d["Brennstoff"] == pytest.approx(50.0) and d["Investition (Tank, Anschluss, Wärmepumpe; annuitätisch)"] == pytest.approx(-30.0)
    assert d["Netzbezug"] == pytest.approx(10.0) and d["übrige Zeilen"] == pytest.approx(0.0)
    assert d["Summe = UB_ref − UB_Speicher"] == pytest.approx(30.0) == pytest.approx(d["_check"])
    t["cost_Strange_cost_EUR"] = "20000"                                           # a row the groups do not know must not be lost
    d = v15.cost_delta(ref, t)
    assert d["übrige Zeilen"] == pytest.approx(30.0) and d["Summe = UB_ref − UB_Speicher"] == pytest.approx(60.0)


def test_per_mwh_divides_by_the_tank_energy():
    r = {"E_MWh": 14.0, "S_T_lo": 7000.0, "S_T_hi": 14000.0, "B_lo": 28000.0, "B_hi": 42000.0, "A_tank_EUR": 14000.0, "A_conn_EUR": 7000.0, "P_used_MW": 3.5,
         "cap_asrun_MW": 4.8, "TAC_ref_lo": 500000.0, "TAC_ref_hi": 510000.0, "h_at_cap": 0, "cycles_per_a": 19.0}
    p = v15.per_mwh(r)
    assert p["S_T_lo"] == pytest.approx(500.0) and p["B_hi"] == pytest.approx(3000.0) and p["A_tank"] == pytest.approx(1000.0)
    assert p["C_rate_used"] == pytest.approx(0.25) and p["C_rate_cap"] == pytest.approx(4.8 / 14.0)
    assert p["S_T_pct_TAC_lo"] == pytest.approx(100 * 7000 / 510000) and p["S_T_pct_TAC_hi"] == pytest.approx(100 * 14000 / 500000)


def test_nothing_solved_gives_pending_rows_and_tables_that_render(tmp_path, monkeypatch):
    monkeypatch.setattr(e14, "CSV14", _csv(tmp_path, []))
    sb, mm = v15.evaluate("SB"), v15.evaluate("MM")
    assert all(r["status"] == "ausstehend" for r in mm["rows"]) and len(mm["rows"]) == 8
    cmp_rows = v15.compare_rows(sb, mm)
    assert len(cmp_rows) == 8 and all(r["SB_status"] == "ausstehend" and r["MM_status"] == "ausstehend" for r in cmp_rows)
    v15.use("MM")
    md = v15.markdown_endtabelle_mm(mm)
    assert "ausstehend" in md and "E5" in md
    assert "ausstehend" in v15.markdown_sb_gegen_mm(cmp_rows)
    blocks = [v15.cost_rows(sb), v15.cost_rows(mm)]
    assert all(p["status"] == "ausstehend" for blk in blocks for p in blk)
    assert [p["point"] for p in blocks[1]] == [f"MM-{hk}-WP{w}-T14-{s}" for (hk, s, w) in v15.CFG["MM"]["PLANNED"] if not (s == "source" and w == 0)]
    assert "ausstehend" in v15.markdown_kostenzeilen(blocks)


def test_a2_table_without_the_runs_says_pending():
    md = v15.a2_markdown({"runs_all": {}})
    assert md.count("ausstehend") == 3 and "Maske gegen Vorwärmung" not in md


def _run(ub, lb, capex, **kw):
    return {"UB_EUR": str(ub), "LB_EUR": str(lb), "width_pct": "0.01", "TES_cycles": "200", "cost_Capex_cost_EUR": str(capex), "cost_Activation_cost_EUR": "0", **kw}


def test_a2_decomposes_the_100_mw_difference_into_investment_and_operation():
    runs = {"SB-HK2-WP0-T0-none": _run(1_000_000, 999_000, 0),
            "SB-HK2-WP0-T146-hub": _run(900_000, 899_000, 100_000),
            "SB-HK2-WP0-T146-hub-mask": _run(900_100, 899_100, 100_000),
            "SB-HK2-WP0-T146-hub-100MW": _run(940_000, 939_000, 190_000)}
    md = v15.a2_markdown({"runs_all": runs})
    assert "Unterschied +90.0 k€/a" in md                                   # 190 - 100 investment
    # TAC difference in [939-900, 940-899] = [39; 41] k€; minus 90 k€ investment = operating difference [-51; -49] -> saving [49; 51]
    assert "[49.0; 51.0] k€/a" in md and "wären mehr als 50 MW unwirtschaftlich" in md


needs_mm = pytest.mark.skipif(not e14.CSV14.exists() or not (ROOT / "output" / "v14" / "stufe1" / "MM").exists(), reason="MM results not on this machine")


@needs_mm
def test_real_mm_storage_point_if_solved():
    """The first solved Memmingen storage point must read through the Weg-A layout (year/<scenario_id>), use the 4.8 MW connection and close its split."""
    res = v15.evaluate("MM")
    solved = [r for r in res["rows"] if r["status"] != "ausstehend"]
    if not solved:
        pytest.skip("no Memmingen storage point solved yet")
    for r in solved:
        assert r["E_MWh"] == pytest.approx(14.0, abs=0.2) and r["cap_asrun_MW"] == pytest.approx(4.8)
        assert r["P_used_MW"] <= 4.8 + 1e-6 and r["A_conn_EUR"] <= r["A_conn_asrun_EUR"] + 1e-6      # used peak never above the connection
        assert r["B_lo"] - r["A_tank_EUR"] - r["A_conn_EUR"] == pytest.approx(r["S_T_lo"], abs=1.0)
        assert r["B_hi"] - r["A_tank_EUR"] - r["A_conn_EUR"] == pytest.approx(r["S_T_hi"], abs=1.0)
        assert r["wrg_unit_unconfirmed"] in ("air_source", "no_hp") and r["balance_ok"]
        if r.get("recon_dev_EUR") is not None:
            assert abs(r["recon_dev_EUR"]) < 1.0                                                    # measured investment change = model annuities
    cr = [p for p in v15.cost_rows(res) if p["status"] == "ok"]
    for p in cr:
        assert p["Summe = UB_ref − UB_Speicher"] == pytest.approx(p["_check"], abs=1e-3)           # the cost columns sum to UB_EUR (k EUR)
