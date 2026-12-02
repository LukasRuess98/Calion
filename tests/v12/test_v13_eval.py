"""v13.2 Teil D evaluation (no solver): parity of the generic single-point value with the E table, interval helpers, balance gate,
as-run tank price for v13 runs. The v13 result tables themselves are built after the runs."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "paper_2"))
import v12_eval as ev  # noqa: E402
import v13_eval as v13  # noqa: E402
from v12_eval import Iv  # noqa: E402

needs_csv = pytest.mark.skipif(not ev.CSV_IN.exists(), reason="runs_v12.csv missing")


@pytest.fixture(scope="module")
def runs():
    return ev.load_runs(False)


@pytest.fixture(scope="module")
def res():
    return ev.evaluate(False)


def test_share_interval():
    assert v13.share_interval(Iv(0.5, 0.7), Iv(1.0, 2.0)) == Iv(0.25, 0.7)
    assert v13.share_interval(Iv(-0.2, 0.4), Iv(1.0, 2.0)) == Iv(-0.2, 0.4)
    assert v13.share_interval(Iv(0.1, 0.2), Iv(-1.0, 2.0)) is None                  # denominator may be <= 0 -> no share


def test_diff_tac_is_certified_interval():
    d = v13.diff_tac(ev.Tac(110, 108), ev.Tac(101, 99))                              # (108-101 ; 110-99)
    assert (d.lo, d.hi) == (7, 11)


def test_v13_run_detection_and_balance_gate():
    assert ev.is_v13_run({"source_dir": "output/v13/stufe1/SB/x"}) and ev.is_v13_run({"source_dir": r"output\v13\stufe1\SB\x"})
    assert not ev.is_v13_run({"source_dir": "output/v12/stufe1/SB/x"}) and not ev.is_v13_run(None)
    runs = {"a": {"source_dir": "output/v13/a", "balance_status": "ok"}, "b": {"source_dir": "output/v13/b", "balance_status": "FAIL"},
            "c": {"source_dir": "output/v12/c", "balance_status": "FAIL"}}
    assert v13.balance_gate(runs, ["a", "b", "c", "zz"]) == ["b"]                    # only v13 runs are gated; missing ids ignored


def test_as_run_tank_price_follows_the_run_origin():
    parts_legacy = {"f": 0.07, "tank_legacy": 1000.0, "tank_degr": 400.0, "conn_run": 50.0, "tank_asrun": 1000.0}
    parts_v13 = dict(parts_legacy, tank_asrun=400.0)
    assert ev.annuities("i", parts_legacy, 28200.0, 0.0, 0.0) == pytest.approx((70.0, 3.5))
    assert ev.annuities("i", parts_v13, 28200.0, 0.0, 0.0) == pytest.approx((28.0, 3.5))            # v13 run: the objective already charged the degressive tank
    assert ev.annuities("ii", parts_legacy, 28200.0, 2.0, 0.0)[0] == pytest.approx(28.0)           # variant ii always degressive


@needs_csv
def test_value_point_equals_the_E_table(runs, res):
    """value_point (used for C3 and HK2-RL) reproduces variant (ii) of evaluate() for the solved source points."""
    for hk in ("HK0", "HK2"):
        v = ev.value_point(runs, f"SB-{hk}-WP8-T146-source", f"SB-{hk}-WP8-T0-none", "SB")
        e = next(r for r in res["E"] if (r["network"], r["HK"], r["site"], r["WP_MW"], r["variant"]) == ("SB", hk, "source", 8, "ii"))
        assert v["S_T"].lo == pytest.approx(e["S_T_lo"], abs=1e-6) and v["S_T"].hi == pytest.approx(e["S_T_hi"], abs=1e-6)
        assert v["B"].lo == pytest.approx(e["B_lo"], abs=1e-6)
        assert v["breakeven_tank"].lo == pytest.approx(e["breakeven_tank_EUR_per_m3_lo"], rel=1e-9)
        assert v["S_T_pt_without_penalty"] == pytest.approx(e["S_T_pt_without_penalty_EUR"], abs=1e-6)
        assert v["P_used_MW"] == pytest.approx(e["P_used_max_MW"]) and v["valid"] and v["asrun_tank"] == "legacy"


@needs_csv
def test_value_point_price_sweep_moves_both_bounds_by_the_connection_annuity(runs):
    a = ev.value_point(runs, "SB-HK2-WP8-T146-source", "SB-HK2-WP8-T0-none", "SB", 28200.0)
    b = ev.value_point(runs, "SB-HK2-WP8-T146-source", "SB-HK2-WP8-T0-none", "SB", 8800.0)
    d = (28200.0 - 8800.0) * a["P_used_MW"] * a["f"]
    assert b["S_T"].lo - a["S_T"].lo == pytest.approx(d, rel=1e-9) and b["S_T"].hi - a["S_T"].hi == pytest.approx(d, rel=1e-9)
    assert b["B"].lo == pytest.approx(a["B"].lo)                                     # B is price independent


@needs_csv
def test_rl_table_reference_columns_and_hk2_disadvantage(runs):
    rows = {r["HK"]: r for r in v13.rl_rows(runs)}
    assert rows["HK2RL40"]["status"] == "noch nicht gerechnet" or rows["HK2RL40"]["status"] == "ok"
    d = rows["HK2"]
    assert d["d_vs_HK0_lo"] == pytest.approx(1.427e6, rel=2e-3) and d["d_vs_HK0_hi"] == pytest.approx(1.485e6, rel=2e-3)    # "+1,43 bis +1,48 M€/a"
    assert 0.95 < d["share_of_HK2_disadvantage_lo"] < 1.0 < d["share_of_HK2_disadvantage_hi"] < 1.06
    assert rows["HK0"]["AVA_GWh_WP0"] > rows["HK2"]["AVA_GWh_WP0"]                   # the HK2 curve throttles the cheap AVA heat


@needs_csv
def test_site_pair_missing_point_is_none_and_present_pair_matches_E8(runs, res):
    assert v13.site_pair(runs, "nope", "SB-HK2-WP8-T146-source", "SB-HK2-WP8-T0-none", None) is None
    p = v13.site_pair(runs, "SB-HK2-WP8-T146-hub", "SB-HK2-WP8-T146-source", "SB-HK2-WP8-T0-none", 28200.0)
    e8 = next(r for r in res["RANK"] if (r["HK"], r["price_EUR_per_MW"]) == ("HK2", 28200.0))
    assert p["hub"]["S_T"].lo == pytest.approx(e8["S_T_hub_lo"], abs=1e-6) and p["src"]["S_T"].hi == pytest.approx(e8["S_T_source_hi"], abs=1e-6)
    assert (p["diff"].lo, p["diff"].hi) == (pytest.approx(e8["diff_hub_minus_source_lo"], abs=1e-6), pytest.approx(e8["diff_hub_minus_source_hi"], abs=1e-6))
