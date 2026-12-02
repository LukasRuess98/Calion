"""v12_eval.py: sign of I_S (number example), S intervals against the author's numbers, annuity reconciliation. No solver."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v12_eval as ev  # noqa: E402


def test_selftest_number_example_and_sign():
    ev.selftest()


def test_interaction_sign_complement_and_substitute():
    t0, tw, tt, twt = ev.Tac(101, 99), ev.Tac(91, 89), ev.Tac(96, 94), ev.Tac(81, 79)   # TAC 100/90/95/80: I_S = +5
    iv = ev.interaction(t0, tw, tt, twt)
    assert (iv.lo, iv.hi) == (1, 9)
    assert iv.verdict("Komplemente", "Substitute") == "Komplemente"
    # the inverted formula of the v12.1 prompt is the interval of -I_S
    inv = ev.Iv(t0.lb + twt.lb - tw.ub - tt.ub, t0.ub + twt.ub - tw.lb - tt.lb)
    assert (inv.lo, inv.hi) == (-9, -1)


@pytest.mark.skipif(not ev.CSV_IN.exists(), reason="runs_v12.csv missing")
def test_saving_matches_author_numbers_sb_hk2():
    runs = ev.load_runs()
    t0 = ev.tac_of(runs["SB-HK2-WP8-T0-none"])
    hub = ev.saving(t0, ev.tac_of(runs["SB-HK2-WP8-T146-hub"]))
    src = ev.saving(t0, ev.tac_of(runs["SB-HK2-WP8-T146-source"]))
    # Lukas 2026-12-02: hub [-165; -121] kEUR, source [-249; -195] kEUR
    # (author's figures are rounded/truncated to kEUR: -165.5 is written -165) -> compare within 1 kEUR
    for got, want in ((hub.lo, -165), (hub.hi, -121), (src.lo, -249), (src.hi, -195)):
        assert abs(got / 1e3 - want) < 1.0, (got, want)
    assert hub.resolved and src.resolved


@pytest.mark.skipif(not ev.CSV_IN.exists(), reason="runs_v12.csv missing")
def test_annuity_reconciles_with_measured_cost_rows():
    """Model formula (alpha*V + beta*N + power_capex*P) * (ANF + om) == measured dCapex + dOM_fixed of the runs (1 EUR)."""
    res = ev.evaluate()
    checked = [r for r in res["V"] if r["recon_ok"] is not None]
    assert checked, "no solved pair to reconcile"
    bad = [r for r in checked if not r["recon_ok"]]
    assert not bad, [r["recon_note"] for r in bad]


@pytest.mark.skipif(not ev.CSV_IN.exists(), reason="runs_v12.csv missing")
def test_value_split_is_consistent():
    res = ev.evaluate()
    for r in res["V"]:
        # S_T = Betriebseinsparung - annuities
        ann = r["Speicher_Annuitaet"] + r["Anbindungs_Annuitaet"]
        assert abs(r["Betriebseinsparung_lo"] - ann - r["S_T_lo"]) < 1e-6
        assert abs(r["Betriebseinsparung_hi"] - ann - r["S_T_hi"]) < 1e-6
