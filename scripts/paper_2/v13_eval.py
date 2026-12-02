"""v13.2 Teil D evaluation (NO SOLVER): the re-solves of Stufe 1d laid over the Stufe-1c results.

Reads docs/paper_2/agent_reports/v12/runs_v12.csv + docs/paper_2/agent_reports/v13/runs_v13.csv (v13 rows replace v12 rows with the same
id) and the runs' own result files. Writes docs/paper_2/agent_reports/v13/tables/:

  endtabelle.md / *.csv     the whole v12 evaluation (v12_eval.evaluate(v13=True)): variant (ii) leads, the cycling penalty and the
                            point estimate WITHOUT it are own columns (E1); SB-HK0 hubs are the C1 re-solves (cap_p 94.86 MW);
                            I_S at the hubs only from points with equal connection power
  c3_gleiche_anbindung.md   C3: hub and source at the SAME connection power (cap_p = used peak of the source point), plus the ranking
                            of all site candidates over the documented connection price range
  hk2rl.md                  C2: TAC WP0-T0 per return level against HK0 / HK2, AVA heat, storage value and break-even tank price per level
  penalty_sensitivity.md    appendix: S_T with and without the 2 EUR/MWh cycling penalty (point estimates)
  eta_sensitivity.md        eta_strat = 0.75 / 0.85 / 0.90 / 0.95: volume, tank price, S_T and break-even price in EUR/m3 (no solver)

Gate: every v13 run used must carry balance_status == ok (R(t) closed), otherwise the evaluation stops.
usage: python scripts/paper_2/v13_eval.py     (tests: tests/v12/test_v13_eval.py)
"""
from __future__ import annotations

import csv
import math
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v12_eval as ev  # noqa: E402
from v12_eval import Iv, k, iv_k  # noqa: E402

ROOT, OUT = ev.ROOT, ev.OUT_V13
C3 = {"HK2": ("SB-HK2-WP8-T146-hub-cap42", "SB-HK2-WP8-T146-hub", "SB-HK2-WP8-T146-source", "SB-HK2-WP8-T0-none"),
      "HK0": ("SB-HK0-WP8-T146-hub-cap25", "SB-HK0-WP8-T146-hub", "SB-HK0-WP8-T146-source", "SB-HK0-WP8-T0-none")}
RL_LEVELS = (("HK0", "HK0 (Messung)"), ("HK2", "HK2 (RL 45)"), ("HK2RL40", "HK2-RL40"), ("HK2RL35", "HK2-RL35"))
ID_BAL = "balance_status"
# eta_strat sensitivity (author 2026-12-03): 0.75 / 0.85 (model value) / 0.95; 0.90 added as the ONLY documented anchor: DEA catalogue
# "Technology Data for Energy Storage", ch. 141 (Large hot water tanks), p. 57: "in practice, only approximately 90 % of the storage
# capacity can be used"; footnote 14 / table: 55 K and 90 % availability (5,000 m3 -> 288 MWh). 0.85 itself is NOT in the catalogue.
ETA_LEVELS = (0.75, 0.85, 0.90, 0.95)
ETA_RUN = 0.85
HEAT_VALUE_BOUND_EUR_PER_MWh = 100.0      # assumption (not a model parameter) used only to bound the standing-loss side effect
# DEA "Technology Data - Energy storage" v0011, ch. 141 (TTES), p. 62: specific CAPEX P = a * V^b [EUR/m3], valid 900-12,000 m3
# (atmospheric tank + civil works + consultancy; excludes technical building, pumps, heat exchangers, pipes, grid connection)
DEA_A, DEA_B, DEA_RANGE_M3 = 3055.0, -0.309, (900.0, 12000.0)
POINT_ID = re.compile(r"^(SB|MM)-(HK\w+?)-WP(\d+)-T(\d+)-(hub|source)(-cap\d+)?$")


def balance_gate(runs: dict, ids) -> list[str]:
    """Ids of v13 runs that are NOT balance-ok (R(t) closed); the caller decides (main stops)."""
    return [i for i in ids if i in runs and ev.is_v13_run(runs[i]) and runs[i].get(ID_BAL) != "ok"]


def share_interval(num: Iv, den: Iv) -> Iv | None:
    """num/den for a strictly positive denominator interval (share of the HK2 disadvantage that remains); None if den may be <= 0."""
    if den.lo <= 0:
        return None
    lo = num.lo / den.hi if num.lo >= 0 else num.lo / den.lo
    hi = num.hi / den.lo if num.hi >= 0 else num.hi / den.hi
    return Iv(lo, hi)


def diff_tac(a: ev.Tac, b: ev.Tac) -> Iv:
    """TAC_a - TAC_b as an interval from the certified bounds."""
    return Iv(a.lb - b.ub, a.ub - b.lb)


def asset_gwh(runs: dict, rid: str, col: str) -> float | None:
    """Annual energy [GWh] of one asset column of dispatch_per_asset.csv (hourly MW, dt = 1 h)."""
    r = runs.get(rid)
    if not r:
        return None
    f = ev.ROOT / r["source_dir"] / "year" / rid / "dispatch_per_asset.csv"
    if not f.exists():
        return None
    d = pd.read_csv(f, usecols=[col])
    return float(d[col].sum()) / 1e3


# ───────────────────────────── C3: sites at equal connection power ─────────────────────────────
def value_with_shift(runs: dict, tes_id: str, ref_id: str, price: float | None) -> dict:
    v = ev.value_point(runs, tes_id, ref_id, "SB", price)
    v["tac"] = ev.tac_of(runs[tes_id])
    v["shift"] = v["S_T"].lo - ev.saving(ev.tac_of(runs[ref_id]), v["tac"]).lo
    return v


def site_pair(runs: dict, hub_id: str, src_id: str, ref_id: str, price: float | None) -> dict | None:
    if not all(i in runs for i in (hub_id, src_id, ref_id)):
        return None
    h, s = value_with_shift(runs, hub_id, ref_id, price), value_with_shift(runs, src_id, ref_id, price)
    dif = Iv(s["tac"].lb - h["tac"].ub + h["shift"] - s["shift"], s["tac"].ub - h["tac"].lb + h["shift"] - s["shift"])
    overlap = max(h["S_T"].lo, s["S_T"].lo) <= min(h["S_T"].hi, s["S_T"].hi)
    # verdict: valid points only
    ok = h["valid"] and s["valid"]
    verdict = ("nicht entscheidbar (ungültiger Punkt)" if not ok else "nicht getrennt" if overlap else
               "Hub höher" if h["S_T"].lo > s["S_T"].hi else "Quelle höher")
    return {"hub": h, "src": s, "diff": dif, "overlap": overlap, "verdict": verdict,
            "diff_verdict": dif.verdict("Hub höher", "Quelle höher") if ok else ""}


def c3_rows(runs: dict) -> list[dict]:
    rows = []
    for hk, (cap_id, hub_id, src_id, ref_id) in C3.items():
        for label, hid in (("Hub bei gleicher Anschlussleistung (C3)", cap_id), ("Hub unbeschränkt (v12/C1)", hub_id)):
            pr = site_pair(runs, hid, src_id, ref_id, None)
            if pr is None:
                rows.append({"HK": hk, "hub_variant": label, "hub_id": hid, "status": "noch nicht gerechnet"})
                continue
            h, s = pr["hub"], pr["src"]
            rows.append({"HK": hk, "hub_variant": label, "hub_id": hid, "status": "ok",
                         "cap_p_hub_MW": h["P_asrun_MW"], "P_used_hub_MW": h["P_used_MW"], "P_used_source_MW": s["P_used_MW"],
                         "hub_valid": h["valid"], "S_T_hub_lo": h["S_T"].lo, "S_T_hub_hi": h["S_T"].hi,
                         "S_T_source_lo": s["S_T"].lo, "S_T_source_hi": s["S_T"].hi, "overlap": pr["overlap"], "verdict": pr["verdict"],
                         "diff_lo": pr["diff"].lo if h["valid"] and s["valid"] else None, "diff_hi": pr["diff"].hi if h["valid"] and s["valid"] else None,
                         "diff_verdict": pr["diff_verdict"],
                         "B_hub_lo": h["B"].lo, "B_hub_hi": h["B"].hi, "B_source_lo": s["B"].lo, "B_source_hi": s["B"].hi,
                         "A_conn_hub": h["A_conn"], "A_conn_source": s["A_conn"], "imprecise": h["imprecise"] or s["imprecise"],
                         "hub_pt_without_penalty": h["S_T_pt_without_penalty"], "source_pt_without_penalty": s["S_T_pt_without_penalty"],
                         "balance_ok": h["balance_ok"] and s["balance_ok"]})
    return rows


def ranking_rows(runs: dict) -> list[dict]:
    """All site candidates over the connection price range: source, unconstrained hub, equal-connection hub (C3). Each at its own used peak."""
    rows = []
    for hk, (cap_id, hub_id, src_id, ref_id) in C3.items():
        for pr in ev.CONN_PRICES:
            for label, hid in (("Hub unbeschränkt", hub_id), ("Hub gleiche Anbindung (C3)", cap_id)):
                p = site_pair(runs, hid, src_id, ref_id, pr)
                if p is None:
                    continue
                h, s = p["hub"], p["src"]
                rows.append({"HK": hk, "price_EUR_per_MW": pr, "hub_variant": label, "P_used_hub_MW": h["P_used_MW"], "P_used_source_MW": s["P_used_MW"],
                             "hub_valid": h["valid"], "S_T_hub_lo": h["S_T"].lo if h["valid"] else None, "S_T_hub_hi": h["S_T"].hi if h["valid"] else None,
                             "S_T_source_lo": s["S_T"].lo, "S_T_source_hi": s["S_T"].hi, "verdict": p["verdict"],
                             "diff_lo": p["diff"].lo if h["valid"] else None, "diff_hi": p["diff"].hi if h["valid"] else None, "diff_verdict": p["diff_verdict"]})
    return rows


# ───────────────────────────── C2: HK2-RL ─────────────────────────────
def rl_rows(runs: dict) -> list[dict]:
    rows = []
    t_hk0, t_hk2 = (ev.tac_of(runs[f"SB-{h}-WP0-T0-none"]) if f"SB-{h}-WP0-T0-none" in runs else None for h in ("HK0", "HK2"))
    dis2 = diff_tac(t_hk2, t_hk0) if t_hk0 and t_hk2 else None
    for hk, label in RL_LEVELS:
        i0, i8, it = (f"SB-{hk}-WP0-T0-none", f"SB-{hk}-WP8-T0-none", f"SB-{hk}-WP8-T146-source")
        row = {"level": label, "HK": hk}
        if i0 not in runs:
            row["status"] = "noch nicht gerechnet"
            rows.append(row)
            continue
        t0 = ev.tac_of(runs[i0])
        row.update({"status": "ok", "TAC_WP0_lo": t0.lb, "TAC_WP0_hi": t0.ub, "imprecise_WP0": t0.imprecise})
        if t_hk0:
            d0 = diff_tac(t0, t_hk0)
            row.update({"d_vs_HK0_lo": d0.lo, "d_vs_HK0_hi": d0.hi})
            if dis2 is not None:
                sh = share_interval(d0, dis2)
                row.update({"share_of_HK2_disadvantage_lo": sh.lo if sh else None, "share_of_HK2_disadvantage_hi": sh.hi if sh else None})
        if t_hk2:
            d2 = diff_tac(t0, t_hk2)
            row.update({"d_vs_HK2_lo": d2.lo, "d_vs_HK2_hi": d2.hi})
        r0 = runs[i0]
        row.update({"AVA_GWh_WP0": asset_gwh(runs, i0, "AVA_FEED_MW"), "boiler_th_GWh_WP0": ev._f(r0["boiler_th_MWh"]) / 1e3,
                    "CHP_th_GWh_WP0": ev._f(r0["CHP_th_MWh"]) / 1e3, "dump_GWh_WP0": ev._f(r0["dump_MWh"]) / 1e3})
        if i8 in runs:
            t8 = ev.tac_of(runs[i8])
            row.update({"TAC_WP8_lo": t8.lb, "TAC_WP8_hi": t8.ub, "AVA_GWh_WP8": asset_gwh(runs, i8, "AVA_FEED_MW")})
        if i8 in runs and it in runs:
            v = ev.value_point(runs, it, i8, "SB")
            row.update({"S_T_lo": v["S_T"].lo, "S_T_hi": v["S_T"].hi, "S_T_pt_without_penalty": v["S_T_pt_without_penalty"], "B_lo": v["B"].lo, "B_hi": v["B"].hi,
                        "A_tank": v["A_tank"], "A_conn": v["A_conn"], "P_used_MW": v["P_used_MW"], "bound_MW": v["bound_MW"], "valid": v["valid"],
                        "V_m3": v["V_m3"], "dT_K": v["dT_K"], "tank_EUR_per_m3": v["tank_EUR_per_m3"],
                        "breakeven_lo": v["breakeven_tank"].lo, "breakeven_hi": v["breakeven_tank"].hi, "imprecise_TES": v["imprecise"],
                        "discharged_GWh": v["discharged_MWh"] / 1e3, "balance_ok": v["balance_ok"]})
        rows.append(row)
    return rows


# ───────────────────────────── eta_strat sensitivity (no solver) ─────────────────────────────
def surface_k(aspect_ratio: float) -> float:
    """Closed cylinder A = k(AR) V^(2/3), AR = h/d (same formula as calion's geometric_storage.surface_factor; parity tested)."""
    return math.pi * (aspect_ratio + 0.5) * (4.0 / (math.pi * aspect_ratio)) ** (2.0 / 3.0)


def standing_loss_mw(v_m3: float, r_hd: float, u_value: float, dt_loss_k: float) -> float:
    """Constant standing loss of the surface model, MW: U k(AR) V^(2/3) (T_store_mean - T_amb) / 1e6 (geometric_storage.py:566-570).
    T_store_mean - T_amb = (T_RL + dT_TES) - T_amb = t_store_max - 2 hx - t_amb = 79 K for every stage (dT_TES = t_max - T_RL - 2 hx)."""
    return u_value * surface_k(r_hd) * dt_loss_k * v_m3 ** (2.0 / 3.0) / 1e6


def unit_volume_m3(unit_tank_m3: float | None, h_max_m: float | None, r_hd: float) -> float | None:
    """Single-vessel volume cap: min(unit_tank_m3, pi h_max^3 / (4 r_hd^2)) (geometric_storage.py:216-224)."""
    caps = [x for x in (unit_tank_m3, math.pi * h_max_m ** 3 / (4.0 * r_hd ** 2) if h_max_m else None) if x]
    return min(caps) if caps else None


def dea_tank_eur(v_m3: float, n_tanks: int) -> tuple[float, bool]:
    """DEA TTES CAPEX (EUR) for n identical tanks of v_m3/n each, and whether the per-tank volume lies in the catalogue range."""
    n = max(1, int(n_tanks))
    v1 = v_m3 / n
    return n * v1 * DEA_A * v1 ** DEA_B, DEA_RANGE_M3[0] <= v1 <= DEA_RANGE_M3[1]


def eta_rows(runs: dict, etas=ETA_LEVELS) -> list[dict]:
    """Storage value S_T (main variant ii) and break-even tank price per eta_strat. eta changes the VOLUME for the same usable energy,
    V = E / (eta rho cp dT / 3.6e6), hence the tank price (degressive curve) and, at second order, the standing loss (surface ~ V^(2/3));
    B (operation) and the connection are taken from the solved run (eta = 0.85) unchanged. The loss side effect is reported, not included."""
    import yaml
    geo = yaml.safe_load(open(ev.GEO, encoding="utf-8"))
    t_amb = float(ev._find_key(geo, "t_amb_c"))
    rows = []
    for rid in sorted(runs):
        mt = POINT_ID.match(rid)
        if not mt or int(mt.group(4)) == 0:
            continue
        net, hk, wp, site = mt.group(1), mt.group(2), int(mt.group(3)), mt.group(5)
        ref = f"{net}-{hk}-WP{wp}-T0-none"
        if ref not in runs:
            continue
        try:
            v = ev.value_point(runs, rid, ref, net)
        except Exception:                       # point without solved result files
            continue
        if not v["valid"]:
            continue
        info, parts = v["_info"], v["_parts"]
        tc = info["tc"]
        assert abs(float(tc["eta_strat"]) - ETA_RUN) < 1e-12, (rid, tc["eta_strat"])
        f, e_usable = parts["f"], info["E"]
        unit = unit_volume_m3(float(tc.get("unit_tank_m3") or 0) or None, info["h_max_m"], info["r_hd"])
        dt_loss = float(tc["t_store_max_c"]) - 2.0 * float(tc["tes_hx_approach_k"]) - t_amb
        q_run = standing_loss_mw(info["V"], info["r_hd"], float(tc["u_value_w_m2k"]), dt_loss)
        for eta in etas:
            vol = info["V"] * ETA_RUN / eta
            n = max(1, math.ceil(vol / unit - 1e-9)) if unit else info["N"]
            tank = ev.tank_raw_degressive(float(tc["c0_eur"]), float(tc["v0_m3"]), float(tc["exponent_b"]), vol, n)
            a_tank = tank * f
            s_t = Iv(v["B"].lo - a_tank - v["A_conn"], v["B"].hi - a_tank - v["A_conn"])
            tank_dea, dea_ok = dea_tank_eur(vol, n)
            a_dea = tank_dea * f
            s_dea = Iv(v["B"].lo - a_dea - v["A_conn"], v["B"].hi - a_dea - v["A_conn"])
            be = ev.breakeven_tank_price(v["B"], v["A_conn"], f, vol)
            q = standing_loss_mw(vol, info["r_hd"], float(tc["u_value_w_m2k"]), dt_loss)
            d_loss = (q - q_run) * 8760.0
            rows.append({"id": rid, "network": net, "HK": hk, "site": site, "WP_MW": wp, "E_usable_MWh": e_usable, "dT_K": info["dT"], "eta": eta,
                         "V_m3": vol, "N_tanks": n, "tank_EUR_per_m3": tank / vol, "A_tank_EUR": a_tank, "A_conn_EUR": v["A_conn"],
                         "B_lo": v["B"].lo, "B_hi": v["B"].hi, "S_T_lo": s_t.lo, "S_T_hi": s_t.hi, "resolved": s_t.resolved,
                         "tank_dea_EUR_per_m3": tank_dea / vol, "A_tank_dea_EUR": a_dea, "S_T_dea_lo": s_dea.lo, "S_T_dea_hi": s_dea.hi,
                         "S_T_dea_resolved": s_dea.resolved, "dea_in_range": dea_ok,
                         "S_T_pt_without_penalty": v["S_T_pt_without_penalty"] + (v["A_tank"] - a_tank),
                         "breakeven_lo": be.lo, "breakeven_hi": be.hi, "loss_MW": q, "d_loss_MWh_per_a_vs_run": d_loss,
                         "d_loss_bound_EUR_per_a": abs(d_loss) * HEAT_VALUE_BOUND_EUR_PER_MWh, "imprecise": v["imprecise"],
                         "is_run_value": abs(eta - ETA_RUN) < 1e-12})
    return rows


# ───────────────────────────── markdown ─────────────────────────────
def m(x, d=1) -> str:
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:,.{d}f}"


def c3_markdown(rows: list[dict], rank: list[dict]) -> str:
    L = ["# C3 — Standortvergleich bei gleicher Anschlussleistung (v13.2, Variante ii)\n",
         "Hub mit cap_p = genutzte Spitze des Quellpunkts, gegen die Quelle. k€/a. Tank degressiv, Anbindung an der genutzten Spitze des Punkts (28,2 k€/MW). "
         "Urteil: Überlappen die Intervalle, *nicht getrennt*; die letzte Spalte ist die schärfere Differenz über die gemeinsame Referenz (WP8-T0).\n",
         "| HK | Hub-Variante | cap_p Hub [MW] | Spitze Hub / Quelle [MW] | S_T Hub | S_T Quelle | Urteil | S_T(Hub) − S_T(Quelle) | Differenz-Urteil | B Hub | B Quelle | imprecise |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] != "ok":
            L.append(f"| {r['HK']} | {r['hub_variant']} (`{r['hub_id']}`) | – | – | – | – | **{r['status']}** | – | – | – | – | – |")
            continue
        L.append(f"| {r['HK']} | {r['hub_variant']} | {m(r['cap_p_hub_MW'], 2)} | {m(r['P_used_hub_MW'])} / {m(r['P_used_source_MW'])} | "
                 f"{iv_k(r['S_T_hub_lo'], r['S_T_hub_hi']) if r['hub_valid'] else 'ungültig'} | {iv_k(r['S_T_source_lo'], r['S_T_source_hi'])} | **{r['verdict']}** | "
                 f"{iv_k(r['diff_lo'], r['diff_hi'])} | {r['diff_verdict']} | {iv_k(r['B_hub_lo'], r['B_hub_hi'])} | {iv_k(r['B_source_lo'], r['B_source_hi'])} | "
                 f"{'ja' if r['imprecise'] else ''} |")
    L.append("\n## Rangfolge über den Anschlusspreis (alle Standortkandidaten, jeder an seiner genutzten Spitze)\n")
    L.append("| HK | Preis [k€/MW] | Hub-Variante | Spitze Hub / Quelle [MW] | S_T Hub | S_T Quelle | Urteil | S_T(Hub) − S_T(Quelle) | Differenz-Urteil |\n|---|---|---|---|---|---|---|---|---|")
    for r in rank:
        L.append(f"| {r['HK']} | {r['price_EUR_per_MW'] / 1e3:.1f} | {r['hub_variant']} | {m(r['P_used_hub_MW'])} / {m(r['P_used_source_MW'])} | "
                 f"{iv_k(r['S_T_hub_lo'], r['S_T_hub_hi']) if r['hub_valid'] else 'ungültig'} | {iv_k(r['S_T_source_lo'], r['S_T_source_hi'])} | **{r['verdict']}** | "
                 f"{iv_k(r['diff_lo'], r['diff_hi'])} | {r['diff_verdict']} |")
    return "\n".join(L) + "\n"


def rl_markdown(rows: list[dict]) -> str:
    L = ["# HK2-RL (konstanter Rücklauf 40 / 35 °C, Vorlauf = HK2-Heizkurve) — Ergebnis (v13.2 C2)\n",
         "M€/a bzw. GWh/a, Intervalle aus den zertifizierten Schranken. Der HK2-Nachteil ist TAC(HK2) − TAC(HK0) bei WP0-T0; „verbleibt“ ist der Anteil davon, der bei der jeweiligen "
         "Rücklaufstufe noch besteht.\n",
         "| Größe | " + " | ".join(r["level"] for r in rows) + " |", "|---|" + "---|" * len(rows)]
    def line(name, f):
        L.append(f"| {name} | " + " | ".join(("–" if r.get("status") != "ok" else f(r)) for r in rows) + " |")
    def iv_m(lo, hi):
        return "–" if lo is None or hi is None else f"[{lo / 1e6:,.3f}; {hi / 1e6:,.3f}]"
    line("TAC WP0-T0 [M€/a]", lambda r: iv_m(r["TAC_WP0_lo"], r["TAC_WP0_hi"]) + (" (imprecise)" if r["imprecise_WP0"] else ""))
    line("TAC − TAC(HK0) [M€/a]", lambda r: iv_m(r.get("d_vs_HK0_lo"), r.get("d_vs_HK0_hi")))
    line("TAC − TAC(HK2) [M€/a]", lambda r: iv_m(r.get("d_vs_HK2_lo"), r.get("d_vs_HK2_hi")))
    line("Anteil des HK2-Nachteils, der verbleibt", lambda r: "–" if r.get("share_of_HK2_disadvantage_lo") is None else
         f"[{100 * r['share_of_HK2_disadvantage_lo']:.0f} %; {100 * r['share_of_HK2_disadvantage_hi']:.0f} %]")
    line("AVA-Wärme WP0 [GWh/a]", lambda r: m(r.get("AVA_GWh_WP0")))
    line("AVA-Wärme WP8 [GWh/a]", lambda r: m(r.get("AVA_GWh_WP8")))
    line("Gaskessel WP0 [GWh/a]", lambda r: m(r.get("boiler_th_GWh_WP0")))
    line("Speicherwert S_T WP8, Quelle, (ii) [k€/a]", lambda r: iv_k(r.get("S_T_lo"), r.get("S_T_hi")))
    line("… Punktschätzung ohne Strafe [k€/a]", lambda r: k(r.get("S_T_pt_without_penalty")))
    line("Betriebseinsparung B [k€/a]", lambda r: iv_k(r.get("B_lo"), r.get("B_hi")))
    line("Break-even Tankpreis [€/m³]", lambda r: "–" if r.get("breakeven_lo") is None else f"[{r['breakeven_lo']:,.0f}; {r['breakeven_hi']:,.0f}]")
    line("angesetzter Tankpreis degr. [€/m³]", lambda r: m(r.get("tank_EUR_per_m3"), 0))
    line("Tankvolumen 146 MWh [m³] / ΔT_TES [K]", lambda r: "–" if r.get("V_m3") is None else f"{r['V_m3']:,.0f} / {r['dT_K']:.2f}")
    line("genutzte Spitze / Grenze [MW]", lambda r: "–" if r.get("P_used_MW") is None else f"{r['P_used_MW']:.1f} / {r['bound_MW']:.2f}")
    line("entladen [GWh/a]", lambda r: m(r.get("discharged_GWh")))
    return "\n".join(L) + "\n"


def penalty_markdown(res: dict) -> str:
    L = ["# Anhang: Zyklenstrafe 2 €/MWh — Speicherwert mit und ohne (Punktschätzung, Variante ii)\n",
         "Die Strafe bleibt in der Hauptrechnung (konservative Annahme, Entscheidung 5 des Autors). Die Punktschätzung ohne Strafe ist die Obergrenze für den Fall, dass sie entfällt; "
         "Intervalle der Hauptrechnung stehen in `endtabelle.md` E1. Keine Läufe ohne Strafe.\n",
         "| Netz | HK | Standort | WP | S_T mit Strafe (Punkt) | Strafe | **S_T ohne Strafe (Punkt)** | S_T Hauptintervall (certified) | imprecise |", "|---|---|---|---|---|---|---|---|---|"]
    for r in res["E"]:
        if r["variant"] != "ii" or r["corner"] or not r["valid"]:
            continue
        L.append(f"| {r['network']} | {r['HK']} | {r['site']} | {r['WP_MW']} | {k(r['S_T_pt_with_penalty_EUR'])} | {k(r['Strafe_EUR'])} | **{k(r['S_T_pt_without_penalty_EUR'])}** | "
                 f"{iv_k(r['S_T_lo'], r['S_T_hi'])} | {'ja' if r['imprecise'] else ''} |")
    return "\n".join(L) + "\n"


def eta_markdown(rows: list[dict], etas=ETA_LEVELS) -> str:
    L = ["# Sensitivität η_strat (ohne Solver): Speicherwert und Break-even-Tankpreis\n",
         "η_strat = nutzbarer Anteil von ρ·c_p·V·ΔT (Modellwert 0,85). Die nutzbare Energie ist fest (146 MWh bzw. 14 MWh), η ändert das **Volumen** V = E/(η·ρ·c_p·ΔT/3,6·10⁶) und damit den Tankpreis auf der degressiven Kurve. "
         "Betriebseinsparung B und Anbindung (genutzte Spitze, 28,2 k€/MW) bleiben die der gelösten Läufe. Variante (ii), k€/a bzw. €/m³; Intervalle aus den zertifizierten Schranken. "
         "**η = 0,90 ist der einzige dokumentierte Anker** (DEA-Katalog, Kap. 141, S. 57: „in practice, only approximately 90 % of the storage capacity can be used“); 0,85 steht dort nicht und gilt als Annahme. "
         "**Basis bleibt η = 0,85** (Autor, 2026-12-03; konservativ gegenüber 0,90: kleinerer nutzbarer Anteil, größerer Tank, höhere Kosten).\n",
         "**DEA-Tankpreis als Sensitivität:** Die Blöcke „Tankpreis Modell → DEA“ und „S_T mit DEA-Tankpreis“ ersetzen den degressiven Modellpreis durch die Potenzfunktion P = 3.055·V^−0,309 €/m³ des DEA-Katalogs (Kap. 141, S. 62, gültig 900–12.000 m³; Umfang: Tank, Fundament, Planung; ohne Technikgebäude, Pumpen, Wärmeübertrager, Rohre, Netzanschluss). "
         "Alles andere (B, Anbindung, Volumen) bleibt; der Break-even-Preis ist vom Preismodell unabhängig und ändert sich nicht.\n",
         "**Nebenwirkung auf den Betrieb (nicht eingerechnet):** die Standverluste des Oberflächenmodells wachsen mit V^(2/3), ein kleineres η (größeres V) erhöht sie leicht. Die Tabelle nennt die Verluständerung gegenüber dem gerechneten η = 0,85 "
         f"in MWh/a und eine Obergrenze ihres Wertes bei {HEAT_VALUE_BOUND_EUR_PER_MWh:.0f} €/MWh (Annahme, kein Modellparameter).\n"]
    pts = sorted({(r["network"], r["HK"], r["site"], r["WP_MW"], r["id"]) for r in rows})
    by = {(r["id"], r["eta"]): r for r in rows}
    hdr = "| Punkt | " + " | ".join(f"η {e:.2f}" for e in etas) + " |"
    sep = "|---|" + "---|" * len(etas)

    def block(title, f):
        L.append(f"\n**{title}**\n")
        L.append(hdr)
        L.append(sep)
        for (_, _, _, _, rid) in pts:
            L.append(f"| {rid} | " + " | ".join(f(by[(rid, e)]) if (rid, e) in by else "–" for e in etas) + " |")

    block("Volumen V [m³] / Tankpreis [€/m³]", lambda r: f"{r['V_m3']:,.0f} / {r['tank_EUR_per_m3']:,.0f}")
    block("Speicherwert S_T (ii) [k€/a]", lambda r: iv_k(r["S_T_lo"], r["S_T_hi"]) + ("" if r["resolved"] else " (nicht aufgelöst)"))
    block("Tankpreis Modell → DEA-Formel [€/m³] (* = Tankvolumen außerhalb 900–12.000 m³, extrapoliert)",
          lambda r: f"{r['tank_EUR_per_m3']:,.0f} → {r['tank_dea_EUR_per_m3']:,.0f}" + ("" if r["dea_in_range"] else " *"))
    block("Speicherwert S_T (ii) mit DEA-Tankpreis P = 3.055·V^−0,309 [k€/a]",
          lambda r: iv_k(r["S_T_dea_lo"], r["S_T_dea_hi"]) + ("" if r["S_T_dea_resolved"] else " (nicht aufgelöst)") + ("" if r["dea_in_range"] else " *"))
    block("Break-even Tankpreis [€/m³] (S_T = 0; negativ = auch ein kostenloser Tank trägt den Speicher nicht, B < Anbindungsannuität)",
          lambda r: f"[{r['breakeven_lo']:,.0f}; {r['breakeven_hi']:,.0f}]" + (" (< 0)" if r["breakeven_hi"] < 0 else ""))
    block("Änderung Standverlust gegenüber η = 0,85 [MWh/a] (in Klammern: Obergrenze k€/a)",
          lambda r: "0 (gerechnet)" if r["is_run_value"] else f"{r['d_loss_MWh_per_a_vs_run']:+,.1f} (≤ {r['d_loss_bound_EUR_per_a'] / 1e3:.2f})")
    return "\n".join(L) + "\n"


def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    keys = list(dict.fromkeys(kk for r in rows for kk in r))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    ev.OUT = OUT
    runs = ev.load_runs(True)
    v13_ids = [i for i, r in runs.items() if ev.is_v13_run(r)]
    bad = balance_gate(runs, v13_ids)
    if bad:
        print("STOP: v13 runs without balance_status == ok:", bad)
        return 2
    res = ev.evaluate(True)
    for name, key in (("t1_saving_S.csv", "S"), ("t2_interaction_IS.csv", "I"), ("a1_tank_price.csv", "A1"), ("a2_used_power.csv", "A2"),
                      ("endtabelle.csv", "E"), ("annuity_reconciliation.csv", "RECON"), ("standort_vergleich.csv", "SITE"),
                      ("standort_vs_anschlusspreis.csv", "RANK"), ("cost_category_residuals.csv", "CAT")):
        ev.write_csv(name, res[key])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "endtabelle.md").write_text(ev.markdown_endtabelle(res), encoding="utf-8")
    (OUT / "tables.md").write_text(ev.markdown_tables(res), encoding="utf-8")
    c3, rank, rl = c3_rows(runs), ranking_rows(runs), rl_rows(runs)
    write_csv("c3_gleiche_anbindung.csv", c3)
    write_csv("c3_rangfolge_anschlusspreis.csv", rank)
    write_csv("hk2rl.csv", rl)
    (OUT / "c3_gleiche_anbindung.md").write_text(c3_markdown(c3, rank), encoding="utf-8")
    (OUT / "hk2rl.md").write_text(rl_markdown(rl), encoding="utf-8")
    (OUT / "penalty_sensitivity.md").write_text(penalty_markdown(res), encoding="utf-8")
    eta = eta_rows(runs)
    write_csv("eta_sensitivity.csv", eta)
    (OUT / "eta_sensitivity.md").write_text(eta_markdown(eta), encoding="utf-8")
    badr = [r for r in res["RECON"] if not r["ok"]]
    resid = max(abs(r["Residuum_EUR"]) for r in res["CAT"])
    print(f"v13 tables -> {OUT}; v13 runs in use: {len(v13_ids)} ({sorted(v13_ids)}); balance gate ok; "
          f"reconciliation deviations {len(badr)}; max |category residual| {resid:.2e} EUR")
    for r in badr:
        print("  ABWEICHUNG", r["id"], r["dev_EUR"])
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
