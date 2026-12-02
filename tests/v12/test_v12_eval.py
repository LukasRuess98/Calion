"""v12_eval.py: sign of I_S (number example), S intervals against the author's numbers, annuity reconciliation,
v13.1: cost-row categories (residual = 0), validity of the used connection power, price variants, I_S independence of the
annuities, break-even price. No solver."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v12_eval as ev  # noqa: E402

needs_csv = pytest.mark.skipif(not ev.CSV_IN.exists(), reason="runs_v12.csv missing")


@pytest.fixture(scope="module")
def res():
    return ev.evaluate()


def _row(res, key, **kw):
    hits = [r for r in res[key] if all(r.get(k) == v for k, v in kw.items())]
    assert len(hits) == 1, (key, kw, len(hits))
    return hits[0]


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


def test_interaction_independent_of_annuities():
    """v13.1 B4: the annuity of the TES cancels in I_S if the T point and the WT point carry the same one;
    different annuities shift I_S by exactly delta_T - delta_WT."""
    t0, tw, tt, twt = ev.Tac(1001, 999), ev.Tac(901, 899), ev.Tac(951, 949), ev.Tac(801, 799)
    base = ev.interaction(t0, tw, tt, twt)
    for ann_run, ann_new in ((300.0, 100.0), (300.0, 900.0), (0.0, 55.5)):          # any repricing, same for both points
        iv = ev.interaction(t0, tw, ev.reprice(tt, ann_run, ann_new), ev.reprice(twt, ann_run, ann_new))
        assert (iv.lo, iv.hi) == pytest.approx((base.lo, base.hi))
    # different connection price per point: I_S moves by delta_T - delta_WT
    iv = ev.interaction(t0, tw, ev.reprice(tt, 300.0, 120.0), ev.reprice(twt, 300.0, 100.0))
    assert iv.lo == pytest.approx(base.lo + (-180.0) - (-200.0)) and iv.hi == pytest.approx(base.hi + 20.0)


@needs_csv
def test_saving_matches_author_numbers_sb_hk2():
    runs = ev.load_runs()
    t0 = ev.tac_of(runs["SB-HK2-WP8-T0-none"])
    hub = ev.saving(t0, ev.tac_of(runs["SB-HK2-WP8-T146-hub"]))
    src = ev.saving(t0, ev.tac_of(runs["SB-HK2-WP8-T146-source"]))
    # Lukas 2026-12-02: hub [-165; -121] kEUR, source [-249; -195] kEUR (as run = price variant i)
    # (author's figures are rounded/truncated to kEUR: -165.5 is written -165) -> compare within 1 kEUR
    for got, want in ((hub.lo, -165), (hub.hi, -121), (src.lo, -249), (src.hi, -195)):
        assert abs(got / 1e3 - want) < 1.0, (got, want)
    assert hub.resolved and src.resolved


@needs_csv
def test_annuity_reconciles_with_measured_cost_rows(res):
    """Model formula (tank + connection as run) * (ANF + om) == measured dCapex + dOM_fixed + dActivation of the runs (1 EUR)."""
    assert len(res["RECON"]) == 12, "12 solved TES points, each against its reference run"
    bad = [r for r in res["RECON"] if not r["ok"]]
    assert not bad, bad


@needs_csv
def test_every_cost_column_has_exactly_one_category_and_residual_is_zero(res):
    runs = ev.load_runs()
    assert ev.check_unclassified_cost_columns(runs) == []
    assert set(ev.CATEGORY_OF.values()) == {"invest_mixed", "betrieb", "strafe"}
    assert len(res["CAT"]) == 20
    for r in res["CAT"]:
        assert abs(r["Residuum_EUR"]) < 1e-3, r
        assert r["Strafe"] == pytest.approx(float(runs[r["id"]]["cost_Storage_cycling_cost_EUR"]))


@needs_csv
def test_investment_other_is_identical_between_tes_run_and_reference(res):
    """Investition sonst (HP, EK, pipes) must not change when only the TES is added (exactness of the Speicher/Anbindung split)."""
    byid = {r["id"]: r for r in res["CAT"]}
    n = 0
    for rid, r in byid.items():
        if "-T0-none" in rid:
            continue
        ref = byid[rid.split("-T")[0] + "-T0-none"]
        assert abs(r["Investition_sonst"] - ref["Investition_sonst"]) < 1.0, (rid, r["Investition_sonst"], ref["Investition_sonst"])
        n += 1
    assert n == 12


@needs_csv
def test_validity_of_used_connection_power(res):
    """v13.2 decision 1: validity bound = min(P/E x E, 51.8 MW x dT/15): SB-HK0 94.86 MW, SB-HK2 146 MW (line limit 151.95), MM 3.5 MW."""
    inv = {r["id"]: r for r in res["A2"]}
    # the two SB-HK0 hub points exceed 94.86 MW (130.7 / 131.3 MW; 71 / 66 h) -> invalid; everything else is valid
    expect_h = {"SB-HK0-WP0-T146-hub": 71, "SB-HK0-WP8-T146-hub": 66}
    for i, h in expect_h.items():
        assert not inv[i]["valid_within_bound"] and inv[i]["h_total_over_bound"] == h and inv[i]["bound_MW"] == pytest.approx(94.86)
        assert inv[i]["line_limit_dT_scaled_MW"] == pytest.approx(94.86) and inv[i]["dT_scenario_K"] == pytest.approx(27.47)
    for i, r in inv.items():
        if i not in expect_h:
            assert r["valid_within_bound"], i
    # SB-HK2 hubs (120.2 / 127.0 MW) are valid under the dT-scaled bound although they exceed the flat 51.8 MW of v13.1
    for i, peak in (("SB-HK2-WP0-T146-hub", 120.18), ("SB-HK2-WP8-T146-hub", 127.04)):
        assert inv[i]["valid_within_bound"] and not inv[i]["valid_vs_flat_51_8_(v13.1_rule)"]
        assert inv[i]["max_charge_plus_discharge_MW"] == pytest.approx(peak, abs=0.01)
        assert inv[i]["line_limit_dT_scaled_MW"] == pytest.approx(151.95) and inv[i]["bound_MW"] == pytest.approx(146.0)
        assert inv[i]["margin_MW"] > 0
    assert inv["SB-HK2-WP8-T146-source"]["max_charge_plus_discharge_MW"] == pytest.approx(42.33, abs=0.01)
    assert all(r["line_limit_dT_scaled_MW"] is None and r["bound_MW"] == pytest.approx(3.5) for r in res["A2"] if r["network"] == "MM")
    # invalid points are not repriced
    for r in res["E"]:
        if not r["valid"] and r["variant"] != "i":
            assert r["S_T_lo"] is None and r["A_conn_EUR"] is None


@needs_csv
def test_sb_hk2_hub_is_priced_at_used_peak_and_at_the_dT_scaled_limit(res):
    """v13.2 B: (ii) connection at the used peak 120.2 / 127.0 MW, (iii) at the dT-scaled line limit 151.95 MW; B is the same."""
    for w, peak in ((0, 120.18), (8, 127.04)):
        rows = {r["variant"]: r for r in res["E"] if (r["network"], r["HK"], r["site"], r["WP_MW"]) == ("SB", "HK2", "hub", w)}
        assert rows["ii"]["valid"] and rows["iii"]["valid"] and rows["ii"]["S_T_lo"] is not None
        assert rows["ii"]["P_priced_MW"] == pytest.approx(peak, abs=0.01) and rows["iii"]["P_priced_MW"] == pytest.approx(151.95)
        assert rows["ii"]["S_T_lo"] > rows["iii"]["S_T_lo"]                      # the larger connection costs more
        assert rows["ii"]["A_tank_EUR"] == pytest.approx(rows["iii"]["A_tank_EUR"])


@needs_csv
def test_site_comparison_sb(res):
    """v13.2 B: HK0 cannot be decided (hub point invalid until the re-solve); HK2: intervals separated -> source higher."""
    site = {r["HK"]: r for r in res["SITE"]}
    assert set(site) == {"HK0", "HK2"} and all(r["network"] == "SB" and r["WP_MW"] == 8 for r in site.values())
    assert not site["HK0"]["hub_valid"] and site["HK0"]["verdict"].startswith("nicht entscheidbar")
    h = site["HK2"]
    assert h["hub_valid"] and h["source_valid"]
    overlap = max(h["S_T_hub_lo"], h["S_T_source_lo"]) <= min(h["S_T_hub_hi"], h["S_T_source_hi"])
    assert overlap == h["intervals_overlap"]
    assert h["verdict"] == ("nicht getrennt" if overlap else "Quelle höher")
    assert h["diff_hub_minus_source_hi"] < 0                                            # the sharper difference interval also excludes 0


@needs_csv
def test_price_variants_consistent_and_B_is_price_independent(res):
    keys = {(r["network"], r["HK"], r["site"], r["WP_MW"]) for r in res["E"]}
    assert len(keys) == 16
    for kk in keys:
        rows = {r["variant"]: r for r in res["E"] if (r["network"], r["HK"], r["site"], r["WP_MW"]) == kk}
        for v in ("ii", "iii"):                                                # same operation -> same B
            assert rows[v]["B_lo"] == pytest.approx(rows["i"]["B_lo"]) and rows[v]["B_hi"] == pytest.approx(rows["i"]["B_hi"])
        for v, r in rows.items():
            if r["S_T_lo"] is not None:                                        # S_T + A_tank + A_conn == B
                assert r["S_T_lo"] + r["A_tank_EUR"] + r["A_conn_EUR"] == pytest.approx(r["B_lo"], abs=1e-6)
                assert r["S_T_hi"] + r["A_tank_EUR"] + r["A_conn_EUR"] == pytest.approx(r["B_hi"], abs=1e-6)
        if rows["ii"]["valid"] and not rows["ii"]["corner"]:
            assert rows["ii"]["P_priced_MW"] == pytest.approx(rows["ii"]["P_used_max_MW"])
            assert rows["ii"]["P_priced_MW"] <= rows["iii"]["P_priced_MW"] + 1e-9          # used peak <= bound
    # degressive tank is cheaper than the legacy tank at every stage (A1)
    assert all(r["tank_degressive_EUR"] < r["tank_legacy_EUR"] for r in res["A1"])


@needs_csv
def test_cycling_penalty_column_and_point_without_penalty(res):
    for r in res["E"]:
        if r["variant"] == "ii" and r["valid"] and r["S_T_pt_with_penalty_EUR"] is not None:
            assert r["S_T_pt_without_penalty_EUR"] == pytest.approx(r["S_T_pt_with_penalty_EUR"] + r["Strafe_EUR"])
            assert r["S_T_lo"] - 2e5 <= r["S_T_pt_with_penalty_EUR"] <= r["S_T_hi"] + 2e5   # point lies near its certified interval
    sb_src = _row(res, "E", network="SB", HK="HK2", site="source", WP_MW=8, variant="ii")
    assert sb_src["Strafe_EUR"] == pytest.approx(45221.5, abs=0.1)


@needs_csv
def test_interaction_variants_match_annuity_differences(res):
    """dI_S(ii) == delta_T - delta_WT of the connection/tank annuities of the T and WT rows; 0 where both carry the same connection."""
    for r in res["I"]:
        if r["dI_S_ii_EUR"] is None:
            assert not r["valid"]
            continue
        net, hk, s, w, e = r["network"], r["HK"], r["site"], r["WP_MW"], r["TES_MWh"]

        def ann(ww, v):
            x = _row(res, "E", network=net, HK=hk, site=s, WP_MW=ww, variant=v)
            return x["A_tank_EUR"] + x["A_conn_EUR"]
        want = (ann(0, "ii") - ann(0, "i")) - (ann(w, "ii") - ann(w, "i"))
        assert r["dI_S_ii_EUR"] == pytest.approx(want, abs=1e-6)
        if s == "source":                                                      # analytic corner carries the WT design -> exactly 0
            assert abs(r["dI_S_ii_EUR"]) < 1e-6
            assert r["verdict"] == "strukturell"
    sb_hub = {r["HK"]: r for r in res["I"] if r["network"] == "SB" and r["site"] == "hub"}
    assert not sb_hub["HK0"]["valid"] and sb_hub["HK2"]["valid"] and sb_hub["HK2"]["dI_S_ii_EUR"] is not None


def test_breakeven_formula_matches_S_zero():
    b = ev.Iv(100.0, 140.0)
    be = ev.breakeven_tank_price(b, 20.0, 0.07, 100.0)
    # at the break-even price, tank annuity (price * V * f) + A_conn == B  ->  S_T = 0
    assert be.lo * 100.0 * 0.07 + 20.0 == pytest.approx(b.lo) and be.hi * 100.0 * 0.07 + 20.0 == pytest.approx(b.hi)


@needs_csv
def test_interaction_only_from_points_with_equal_connection_power(res):
    """v13.2 (author): I_S is formed only from points with the same cap_p; with equal cap_p tank and connection annuities cancel
    (I_S main == I_S (i)); an invalid point or unequal cap_p gives no I_S."""
    for r in res["I"]:
        assert r["equal_cap"] == (abs(r["cap_p_T_MW"] - r["cap_p_WT_MW"]) < 1e-6)
        if r["valid"] and r["equal_cap"]:
            assert (r["I_S_main_lo"], r["I_S_main_hi"]) == (r["I_S_i_lo"], r["I_S_i_hi"])
            assert r["verdict"] in ("strukturell", "Komplemente", "Substitute", "nicht aufgelöst")
        else:
            assert r["I_S_main_lo"] is None and r["I_S_main_hi"] is None
            assert r["verdict"].startswith(("ungültig", "nicht gebildet"))
    hk2 = _row(res, "I", network="SB", HK="HK2", site="hub")
    assert hk2["equal_cap"] and hk2["cap_p_T_MW"] == pytest.approx(146.0)             # the existing HK2 hubs share the cap of 146 MW
    assert not _row(res, "I", network="SB", HK="HK0", site="hub")["valid"]            # invalid until the C1 re-solve is in


@needs_csv
def test_site_ranking_vs_connection_price(res):
    """E8: hub vs source at SB / HK2 / WP8 for the documented price range; at 28.2 kEUR/MW the S_T of the E table is reproduced; the
    hub value falls with the price faster than the source value (it uses the larger peak)."""
    rk = {(r["HK"], r["price_EUR_per_MW"]): r for r in res["RANK"] if r["network"] == "SB"}
    assert {p for (_, p) in rk} == set(ev.CONN_PRICES) and {h for (h, _) in rk} == {"HK0", "HK2"}
    for p in ev.CONN_PRICES:
        assert not rk[("HK0", p)]["hub_valid"] and rk[("HK0", p)]["verdict"].startswith("nicht entscheidbar")
    base = {s: _row(res, "E", network="SB", HK="HK2", site=s, WP_MW=8, variant="ii") for s in ("hub", "source")}
    at = {s: rk[("HK2", 28200.0)] for s in ("hub", "source")}
    assert at["hub"]["S_T_hub_lo"] == pytest.approx(base["hub"]["S_T_lo"], abs=1.0)
    assert at["hub"]["S_T_source_lo"] == pytest.approx(base["source"]["S_T_lo"], abs=1.0)
    hub = [rk[("HK2", p)] for p in sorted(ev.CONN_PRICES)]
    assert all(a["S_T_hub_lo"] > b["S_T_hub_lo"] for a, b in zip(hub, hub[1:]))
    drop_hub = hub[0]["S_T_hub_lo"] - hub[-1]["S_T_hub_lo"]
    drop_src = hub[0]["S_T_source_lo"] - hub[-1]["S_T_source_lo"]
    assert drop_hub / drop_src == pytest.approx(hub[0]["P_used_hub_MW"] / hub[0]["P_used_source_MW"], rel=1e-9)
