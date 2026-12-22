"""v17 Teil D (author order 2026-12-22, NO SOLVER): evaluation of the storage-size series (Teil A) and of the feeder-line causality runs (Teil B).

Everything is computed from runs_v14.csv (certified intervals [LB; UB] per run, only status ok / imprecise are shown) and from the result files of the
runs (hourly dispatch, pipe states). Differences of independent certified intervals are [a_lo - b_hi; a_hi - b_lo]; "resolved" = 0 outside.
Reference runs: the T0 points and the base hub points of v14/v15 (not recomputed). S_T = TAC_ref - TAC_T; B = S_T + A_tank + A_conn; main variant (ii)
(connection priced at the really used peak), exactly as v14_eval / v15_eval.

Tables (CSV + Markdown) in docs/paper_2/agent_reports/v17/tables/:
  D1 groessenreihe        size series per network and level (E, V, dT_TES, hours of mean load, B, A_tank, A_conn, S_T, break-even tank price, cycles, used peak, E/P, hours at limit,
                          hours SOC 100 % / 5 %, flag "leistungsbegrenzt")
  D2 grenzwerte           marginal values between neighbouring sizes straight from the TAC bounds (no T0), per MWh and per m3, resolution limit, flat optimum, economic window
  D3 teilabsicherung      TAC(lowered supply, E) - TAC(measured, E) per size against the disadvantage without a store
  D4 dhna_dhnb            DHN-A against DHN-B at equal hours of mean load (2 h, 4 h)
  D5 kostensensitivitaet  best grid element and break-even tank price at tank cost +-30 % and exponent 0.65 / 0.776 (ex post)
  D6 dhnb_ueberhang       DHN-B without store: overhang of the gas-boiler minimum load per day
  D7 teil_b               Teil B: TAC per run, disadvantage lowered - measured with and without bottleneck, share at the bottleneck, loss heat, hours >= 99 % per line

usage: python scripts/paper_2/v17_eval.py            (tests: tests/v12/test_v17_eval.py)
"""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v12_eval as ev  # noqa: E402
from v12_eval import Iv  # noqa: E402

ROOT = ev.ROOT
RUNS_CSV = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "runs_v14.csv"
OUT = ROOT / "docs" / "paper_2" / "agent_reports" / "v17" / "tables"
GEO = ev.GEO
OK_STATUS = ("ok", "imprecise")
NL = chr(10)
SAT = 0.99
ANN_CONN_EUR_MW = 28200.0

ev.is_v13_run = lambda r: str((r or {}).get("source_dir", "")).replace("\\", "/").startswith(("output/v13/", "output/v14/"))   # v14/v15 runs charge the degressive tank

# mean consumer load [MW] (no network losses; same balance boundary for both networks), v17 Teil 0.8
MEAN_LOAD_MW = {"SB": 73.099448, "MM": 1.340402}
NET_LABEL = {"SB": "DHN-A", "MM": "DHN-B"}
LEVEL_LABEL = {"HK0": "measured", "HK2": "lowered supply", "HK2RL35": "lowered supply, 35 °C return"}
# series: (network, level, base size [MWh], sizes in MWh)
SERIES = [("MM", "HK0", 14.0, (2.7, 5.4, 14.0, 26.8)), ("MM", "HK2", 14.0, (2.7, 5.4, 14.0, 26.8)),
          ("SB", "HK2", 146.0, (73.0, 146.0, 292.0, 585.0)), ("SB", "HK0", 146.0, (73.0, 146.0, 292.0, 585.0)),
          ("SB", "HK2RL35", 146.0, (146.0, 292.0, 585.0))]


def rid_tes(net: str, hk: str, e: float, wp: int = 0, suffix: str = "") -> str:
    return f"{net}-{hk}-WP{wp}-T{e:g}-hub{suffix}"


def rid_ref(net: str, hk: str, wp: int = 0) -> str:
    return f"{net}-{hk}-WP{wp}-T0-none"


def load_runs() -> dict[str, dict]:
    with open(RUNS_CSV, newline="", encoding="utf-8") as fh:
        return {r["scenario_id"]: r for r in csv.DictReader(fh)}


def usable(r: dict | None) -> bool:
    return bool(r) and r.get("point_status") in OK_STATUS and r.get("balance_status") == "ok"


def f_(x) -> float:
    return ev._f(x)


def k(x: float | None, d: int = 1) -> str:
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x / 1000:,.{d}f}".replace(",", " ")


def ivk(iv: Iv | None, d: int = 1) -> str:
    return "–" if iv is None else f"[{iv.lo / 1000:,.{d}f}; {iv.hi / 1000:,.{d}f}]".replace(",", " ")


def ivs(lo, hi, d: int = 2) -> str:
    return "–" if lo is None or hi is None else f"[{lo:,.{d}f}; {hi:,.{d}f}]".replace(",", " ")


# ───────────────────────────── one storage point ─────────────────────────────
def run_dir(r: dict) -> Path:
    return ROOT / r["source_dir"] / "year" / r["scenario_id"]


def hourly(r: dict) -> pd.DataFrame:
    return pd.read_csv(run_dir(r) / "dispatch_hourly.csv")


def point_value(runs: dict, tes_id: str, ref_id: str, net: str) -> dict | None:
    """Everything of D1 for one store point against its reference (main variant ii). None if a run is missing or not usable."""
    rt, rr = runs.get(tes_id), runs.get(ref_id)
    if not (usable(rt) and usable(rr)):
        return None
    info = ev.tes_info(rt)
    if info is None:
        return None
    ep = ev.econ_params(net, info["key"])
    parts = ev.tes_parts(info, ep, "degressive")
    pb = ev.p_bounds(info["p2e"], info["E"], ep["power_max_mw"], info["dT"])
    bound = min(pb["bound"], info["P"])                              # a run cannot use more than its fixed connection
    ps = ev.power_stats(info["qc"], info["qd"], bound)
    t_ref, t_a = ev.tac_of(rr), ev.tac_of(rt)
    ann_run = ev.annuities("i", parts, info["pcx"], 0.0, bound)
    s_i = ev.saving(t_ref, t_a)
    bet = ev.op_saving_B(s_i, *ann_run)
    a_t, a_c = ev.annuities("ii", parts, info["pcx"], ps["qsum_max"], pb["price_iii"])
    shift = sum(ann_run) - (a_t + a_c)
    s_ii = s_i.shift(shift)
    be = ev.breakeven_tank_price(bet, a_c, parts["f"], info["V"])
    h = hourly(rt)
    soc = h["SOC_MWh"].to_numpy(dtype=float)
    e = info["E"]
    tot = np.asarray(info["qc"]) + np.asarray(info["qd"])
    return {"id": tes_id, "ref_id": ref_id, "net": net, "E_MWh": e, "V_m3": info["V"], "N": info["N"], "dT_K": info["dT"], "P_MW": info["P"],
            "hours_mean_load": e / MEAN_LOAD_MW[net], "B": bet, "A_tank": a_t, "A_conn": a_c, "A_conn_asrun": ann_run[1], "A_tank_asrun": ann_run[0], "shift": shift,
            "S_T": s_ii, "S_T_i": s_i, "breakeven": be, "cycles": f_(rt["TES_cycles"]), "P_used_MW": ps["qsum_max"], "E_over_P_h": e / info["P"],
            "h_at_limit": int((tot >= info["P"] - 1e-6).sum()), "h_soc_full": int((soc >= e - 1e-6).sum()), "h_soc_min": int((soc <= 0.05 * e + 1e-6).sum()),
            "discharged_MWh": info["qd_sum"], "tank_eur_per_m3": parts["tank_degr"] / info["V"], "f": parts["f"],
            "tac_lb": t_a.lb, "tac_ub": t_a.ub, "tac_lb_ii": t_a.lb - shift, "tac_ub_ii": t_a.ub - shift, "imprecise": t_ref.imprecise or t_a.imprecise,
            "width_pct": f_(rt["width_pct"]), "status": rt["point_status"], "cycling_EUR": f_(rt["cost_Storage_cycling_cost_EUR"]) - f_(rr["cost_Storage_cycling_cost_EUR"]),
            "_info": info, "_parts": parts, "_ep": ep}


def series_points(runs: dict) -> dict:
    """{(net, hk): {E: point_value}} for every solved size of every series."""
    out = {}
    for net, hk, base, sizes in SERIES:
        d = {}
        for e in sizes:
            pv = point_value(runs, rid_tes(net, hk, e), rid_ref(net, hk), net)
            if pv:
                d[e] = pv
        out[(net, hk)] = d
    return out


# ───────────────────────────── D1 ─────────────────────────────
def d1_rows(P: dict) -> list[dict]:
    rows = []
    for (net, hk), d in P.items():
        base_h = next((v["h_at_limit"] for e, v in d.items() if e in (146.0, 14.0)), None)
        for e in sorted(d):
            v = d[e]
            rows.append({"Netz": NET_LABEL[net], "Stufe": LEVEL_LABEL[hk], "E_MWh": e, "V_m3": v["V_m3"], "dT_TES_K": v["dT_K"], "Stunden_mittlere_Last": v["hours_mean_load"],
                         "B_lo_kEUR": v["B"].lo / 1000, "B_hi_kEUR": v["B"].hi / 1000, "A_tank_kEUR": v["A_tank"] / 1000, "A_conn_kEUR": v["A_conn"] / 1000,
                         "S_T_lo_kEUR": v["S_T"].lo / 1000, "S_T_hi_kEUR": v["S_T"].hi / 1000, "S_T_aufgeloest": v["S_T"].resolved,
                         "Break_even_lo_EUR_m3": v["breakeven"].lo, "Break_even_hi_EUR_m3": v["breakeven"].hi, "Tankpreis_EUR_m3": v["tank_eur_per_m3"],
                         "Zyklen_a": v["cycles"], "genutzte_Spitze_MW": v["P_used_MW"], "Anschluss_MW": v["P_MW"], "E_zu_P_h": v["E_over_P_h"],
                         "h_am_Limit": v["h_at_limit"], "h_SOC_100": v["h_soc_full"], "h_SOC_5": v["h_soc_min"],
                         "leistungsbegrenzt": (v["h_at_limit"] > base_h) if (base_h is not None and e not in (146.0, 14.0)) else "Basispunkt",
                         "Status": v["status"], "Breite_pct": v["width_pct"]})
    return rows


# ───────────────────────────── D2 ─────────────────────────────
def d2_rows(P: dict) -> tuple[list[dict], list[dict]]:
    """Marginal values between neighbouring sizes: dS_T(E1->E2) = TAC(E1) - TAC(E2) from the TAC bounds of the two store runs (variant ii shift included),
    resolution limit w1 + w2; flat optimum and economic window per series."""
    pair_rows, win_rows = [], []
    for (net, hk), d in P.items():
        es = sorted(d)
        for e1, e2 in zip(es, es[1:]):
            a, b = d[e1], d[e2]
            lo, hi = a["tac_lb_ii"] - b["tac_ub_ii"], a["tac_ub_ii"] - b["tac_lb_ii"]
            dB_lo, dB_hi = b["B"].lo - a["B"].hi, b["B"].hi - a["B"].lo
            dA = b["A_tank"] - a["A_tank"]
            dE, dV = e2 - e1, b["V_m3"] - a["V_m3"]
            w = (a["tac_ub"] - a["tac_lb"]) + (b["tac_ub"] - b["tac_lb"])
            pair_rows.append({"Netz": NET_LABEL[net], "Stufe": LEVEL_LABEL[hk], "E1_MWh": e1, "E2_MWh": e2, "dS_T_lo_kEUR": lo / 1000, "dS_T_hi_kEUR": hi / 1000,
                              "aufgeloest": not (lo <= 0 <= hi), "Aufloesungsgrenze_kEUR": w / 1000, "dB_lo_kEUR": dB_lo / 1000, "dB_hi_kEUR": dB_hi / 1000,
                              "dB_je_MWh_lo_kEUR": dB_lo / dE / 1000, "dB_je_MWh_hi_kEUR": dB_hi / dE / 1000, "dA_tank_kEUR": dA / 1000, "dA_tank_je_MWh_kEUR": dA / dE / 1000,
                              "dB_je_m3_lo_EUR": dB_lo / dV, "dB_je_m3_hi_EUR": dB_hi / dV, "dA_tank_je_m3_EUR": dA / dV})
        if es:
            best = min(es, key=lambda e: 0.5 * (d[e]["tac_lb_ii"] + d[e]["tac_ub_ii"]))
            lo_b, hi_b = d[best]["tac_lb_ii"], d[best]["tac_ub_ii"]
            flat = [e for e in es if d[e]["tac_lb_ii"] <= hi_b and d[e]["tac_ub_ii"] >= lo_b]
            econ = [e for e in es if d[e]["S_T"].lo > 0]
            win_rows.append({"Netz": NET_LABEL[net], "Stufe": LEVEL_LABEL[hk], "beste_Groesse_MWh": best, "flaches_Optimum_von_MWh": min(flat), "flaches_Optimum_bis_MWh": max(flat),
                             "Groessen_im_Optimum": ", ".join(f"{e:g}" for e in flat), "wirtschaftlich_S_T_gt_0_MWh": ", ".join(f"{e:g}" for e in econ) or "keine aufgeloest",
                             "Groessen_ausgewertet": ", ".join(f"{e:g}" for e in es)})
    return pair_rows, win_rows


# ───────────────────────────── D3 ─────────────────────────────
def d3_rows(runs: dict, P: dict) -> list[dict]:
    rows = []
    for net, hk_m, hk_l in (("SB", "HK0", "HK2"), ("MM", "HK0", "HK2")):
        base_m, base_l = runs.get(rid_ref(net, hk_m)), runs.get(rid_ref(net, hk_l))
        if not (usable(base_m) and usable(base_l)):
            continue
        t_m, t_l = ev.tac_of(base_m), ev.tac_of(base_l)
        no = Iv(t_l.lb - t_m.ub, t_l.ub - t_m.lb)
        rows.append({"Netz": NET_LABEL[net], "E_MWh": 0, "Nachteil_lowered_minus_measured_lo_kEUR": no.lo / 1000, "Nachteil_hi_kEUR": no.hi / 1000, "aufgeloest": no.resolved,
                     "Anteil_abgesichert_lo": None, "Anteil_abgesichert_hi": None})
        for e in sorted(set(P.get((net, hk_m), {})) & set(P.get((net, hk_l), {}))):
            a, b = P[(net, hk_l)][e], P[(net, hk_m)][e]
            iv = Iv(a["tac_lb_ii"] - b["tac_ub_ii"], a["tac_ub_ii"] - b["tac_lb_ii"])
            # share of the disadvantage without store that the store removes: (no - iv) / no, interval by corner values
            if no.lo > 0:
                s_lo, s_hi = (no.lo - iv.hi) / no.lo, (no.hi - iv.lo) / no.lo
                s_lo, s_hi = min(s_lo, (no.hi - iv.hi) / no.hi), max(s_hi, (no.hi - iv.lo) / no.hi)
            else:
                s_lo = s_hi = None
            rows.append({"Netz": NET_LABEL[net], "E_MWh": e, "Nachteil_lowered_minus_measured_lo_kEUR": iv.lo / 1000, "Nachteil_hi_kEUR": iv.hi / 1000, "aufgeloest": iv.resolved,
                         "Anteil_abgesichert_lo": s_lo, "Anteil_abgesichert_hi": s_hi})
    return rows


# ───────────────────────────── D4 ─────────────────────────────
def d4_rows(P: dict) -> list[dict]:
    """DHN-A against DHN-B at equal hours of mean load: 2 h (146 MWh / 2.7 MWh) and 4 h (292 MWh / 5.4 MWh), mean per MWh and per m3, P/P_mean, E/P, hours at limit."""
    rows = []
    pairs = (("2 h", {"SB": 146.0, "MM": 2.7}), ("4 h", {"SB": 292.0, "MM": 5.4}))
    for label, es in pairs:
        for net in ("SB", "MM"):
            for hk in ("HK0", "HK2"):
                v = P.get((net, hk), {}).get(es[net])
                if not v:
                    continue
                rows.append({"Stunden_mittlerer_Last": label, "Netz": NET_LABEL[net], "Stufe": LEVEL_LABEL[hk], "E_MWh": v["E_MWh"], "V_m3": v["V_m3"],
                             "B_je_MWh_lo_kEUR": v["B"].lo / v["E_MWh"] / 1000, "B_je_MWh_hi_kEUR": v["B"].hi / v["E_MWh"] / 1000,
                             "B_je_m3_lo_EUR": v["B"].lo / v["V_m3"], "B_je_m3_hi_EUR": v["B"].hi / v["V_m3"], "P_genutzt_zu_P_mittel": v["P_used_MW"] / MEAN_LOAD_MW[net],
                             "E_zu_P_h": v["E_over_P_h"], "h_am_Limit": v["h_at_limit"], "Anschluss_MW": v["P_MW"],
                             "Hinweis": "DHN-A leistungsbegrenzt" if net == "SB" else "DHN-B nicht leistungsbegrenzt"})
    return rows


# ───────────────────────────── D5 ─────────────────────────────
def d5_rows(P: dict) -> list[dict]:
    """Tank cost +-30 % and exponent 0.65 / 0.776 (storage_geometry.yaml:29-31): B is the certified operating value, only the tank annuity changes."""
    geo = __import__("yaml").safe_load(open(GEO, encoding="utf-8"))
    rows = []
    cases = [("Basis", 1.0, None), ("Tankkosten +30 %", 1.3, None), ("Tankkosten −30 %", 0.7, None), ("Exponent 0,65", 1.0, 0.65), ("Exponent 0,776", 1.0, 0.776)]
    for (net, hk), d in P.items():
        if not d:
            continue
        tc = next(iter(d.values()))["_info"]["tc"]
        c0, v0, b0 = float(tc["c0_eur"]), float(tc["v0_m3"]), float(tc["exponent_b"])
        for name, fac, expo in cases:
            res = {}
            for e, v in d.items():
                b_ = b0 if expo is None else expo
                tank = ev.tank_raw_degressive(c0 * fac, v0, b_, v["V_m3"], v["N"])
                a_t = tank * v["f"]
                s_t = v["B"].shift(-(a_t + v["A_conn"]))
                be = ev.breakeven_tank_price(v["B"], v["A_conn"], v["f"], v["V_m3"])
                res[e] = (s_t, a_t, be)
            best = max(res, key=lambda e: 0.5 * (res[e][0].lo + res[e][0].hi))
            rows.append({"Netz": NET_LABEL[net], "Stufe": LEVEL_LABEL[hk], "Fall": name, "bestes_Rasterglied_MWh": best, "S_T_lo_kEUR": res[best][0].lo / 1000, "S_T_hi_kEUR": res[best][0].hi / 1000,
                         "A_tank_kEUR": res[best][1] / 1000, "Break_even_Tankpreis_lo_EUR_m3": res[best][2].lo, "Break_even_Tankpreis_hi_EUR_m3": res[best][2].hi,
                         "wirtschaftlich_MWh": ", ".join(f"{e:g}" for e in sorted(res) if res[e][0].lo > 0) or "keine aufgeloest"})
    return rows


# ───────────────────────────── D6 ─────────────────────────────
def d6_rows(runs: dict) -> list[dict]:
    """DHN-B without store: the gas boiler only runs when demand exceeds the biomass boiler (cap = its maximum output) and then not below its minimum load.
    needed_t = max(0, demand + loss - CHP - biomass cap) is the heat the boiler would have to supply at part load; the overhang is boiler output above that
    (it displaces the cheaper biomass heat). Energy and duration per day; the store that covers the boiler's whole need would have to carry the daily `needed` energy
    (charged from the biomass boiler in the hours before)."""
    rows = []
    for hk in ("HK0", "HK2"):
        r = runs.get(rid_ref("MM", hk))
        if not usable(r):
            continue
        h = hourly(r)
        gb = h["Q_gasboiler_MW"].to_numpy(dtype=float)
        bio_cap = float(h["Q_biomass_MW"].max())
        need = np.maximum(h["Q_demand_total_MW"].to_numpy(dtype=float) + h["Q_loss_total_MW"].to_numpy(dtype=float) - h["Q_chp_MW"].to_numpy(dtype=float) - bio_cap, 0.0)
        on = gb > 1e-6
        over = np.where(on, np.maximum(gb - need, 0.0), 0.0)
        days = np.arange(len(h)) // 24
        e_gb = pd.Series(gb).groupby(days).sum()
        e_over = pd.Series(over).groupby(days).sum()
        e_need = pd.Series(np.where(on, need, 0.0)).groupby(days).sum()
        dur = pd.Series(on).groupby(days).sum()
        used = e_gb > 1e-6
        rows.append({"Stufe": LEVEL_LABEL[hk], "Run": r["scenario_id"], "GB_Mindestlast_MW": float(gb[on].min()) if on.any() else None, "Biomasse_max_MW": bio_cap,
                     "GB_Energie_MWh_a": float(gb.sum()), "GB_Stunden_a": int(on.sum()), "Tage_mit_GB": int(used.sum()), "Ueberhang_MWh_a": float(over.sum()),
                     "Ueberhang_Anteil_der_GB_Energie": float(over.sum() / gb.sum()) if gb.sum() > 0 else None,
                     "Ueberhang_MWh_Tag_Mittel": float(e_over[used].mean()) if used.any() else 0.0, "Ueberhang_MWh_Tag_max": float(e_over.max()),
                     "Dauer_h_Tag_Mittel": float(dur[used].mean()) if used.any() else 0.0, "Dauer_h_Tag_max": int(dur.max()),
                     "Bedarf_der_GB_MWh_Tag_max": float(e_need.max()), "Bedarf_der_GB_MWh_Tag_P90": float(e_need[used].quantile(0.9)) if used.any() else 0.0})
    return rows


# ───────────────────────────── D7 (Teil B) ─────────────────────────────
FEED = ("ava_to_ost", "bmhkw_to_ost", "gtost_to_ost")
FEED_NAME = {"ava_to_ost": "WI", "bmhkw_to_ost": "BCHP", "gtost_to_ost": "GT"}


def line_hours(r: dict) -> dict:
    """hours >= 99 % of the mass-flow limit for ALL lines of the run (limit of the run's own pipes.csv)."""
    d = run_dir(r)
    pipes = pd.read_csv(d / "pipes.csv").set_index("pipe_id")
    st = pd.read_parquet(d / "pipe_state_hourly.parquet")
    out = {}
    for pid, g in st.groupby("pipe_id"):
        if pid not in pipes.index:                     # state rows of auxiliary pipe copies (e.g. "<id>_P") have no limit of their own
            continue
        lim = pipes.loc[pid, "m_dot_max_kg_s"]
        out[pid] = int((g["m_dot_kg_s"].abs() >= SAT * lim).sum()) if lim and lim == lim else 0
    return out


def teil_b_runs(runs: dict) -> dict:
    ids = {"B1": "SB-HK0-WP0-T0-none-FL", "B2": "SB-HK2-WP0-T0-none-FL", "B4": "SB-HK2-WP8-T0-none-FL", "B5": "SB-HK2-WP0-T146-hub-FL",
           "base_HK0_T0": "SB-HK0-WP0-T0-none", "base_HK2_T0": "SB-HK2-WP0-T0-none", "base_HK2_WP8": "SB-HK2-WP8-T0-none", "base_HK2_hub": "SB-HK2-WP0-T146-hub"}
    return {k_: runs.get(v) for k_, v in ids.items()}


def d7_rows(runs: dict) -> tuple[list[dict], list[dict], list[dict]]:
    R = teil_b_runs(runs)
    tac = {k_: ev.tac_of(r) for k_, r in R.items() if usable(r)}
    run_rows = []
    for k_, r in R.items():
        if not usable(r):
            run_rows.append({"Lauf": k_, "id": (r or {}).get("scenario_id", "–"), "Status": "fehlt"})
            continue
        t = tac[k_]
        lh = line_hours(r)
        h = hourly(r)
        loss_gwh = float(h["Q_loss_total_MW"].sum()) / 1000
        main = lh.get("hkw_to_ost", 0)
        others = {p: n for p, n in lh.items() if n >= 50}
        run_rows.append({"Lauf": k_, "id": r["scenario_id"], "Status": r["point_status"], "TAC_lo_MEUR": t.lb / 1e6, "TAC_hi_MEUR": t.ub / 1e6, "Breite_pct": f_(r["width_pct"]),
                         "Verlustwaerme_GWh_a": loss_gwh, "h_99_hkw_to_ost": main, "h_99_WI": lh.get("ava_to_ost"), "h_99_BCHP": lh.get("bmhkw_to_ost"), "h_99_GT": lh.get("gtost_to_ost"),
                         "Leitungen_ab_50h": ", ".join(f"{p} {n}" for p, n in sorted(others.items(), key=lambda kv: -kv[1])) or "–"})
    pair_rows = []

    def diff(a, b):
        return Iv(tac[a].lb - tac[b].ub, tac[a].ub - tac[b].lb)

    if {"B2", "B1", "base_HK2_T0", "base_HK0_T0"} <= set(tac):
        nach_fl = diff("B2", "B1")                       # lowered - measured, lines widened (no bottleneck)
        nach_base = diff("base_HK2_T0", "base_HK0_T0")   # lowered - measured, as run (bottleneck)
        # the share at the bottleneck: (disadvantage with - without) / disadvantage with; interval over the corners (every corner value >0 required)
        if nach_base.lo > 0:
            cands = [(nb - nf) / nb for nb in (nach_base.lo, nach_base.hi) for nf in (nach_fl.lo, nach_fl.hi)]
            share = (min(cands), max(cands))
        else:
            share = (None, None)
        l_base = {k_: next((r["Verlustwaerme_GWh_a"] for r in run_rows if r["Lauf"] == k_), None) for k_ in ("base_HK0_T0", "base_HK2_T0", "B1", "B2")}
        pair_rows.append({"Groesse": "Nachteil lowered − measured (ohne Speicher, WP0)", "mit_Engpass_lo_kEUR": nach_base.lo / 1000, "mit_Engpass_hi_kEUR": nach_base.hi / 1000,
                          "ohne_Engpass_lo_kEUR": nach_fl.lo / 1000, "ohne_Engpass_hi_kEUR": nach_fl.hi / 1000, "Anteil_am_Engpass_lo": share[0], "Anteil_am_Engpass_hi": share[1],
                          "Verlustwaerme_measured_mit_GWh": l_base["base_HK0_T0"], "Verlustwaerme_lowered_mit_GWh": l_base["base_HK2_T0"],
                          "Verlustwaerme_measured_ohne_GWh": l_base["B1"], "Verlustwaerme_lowered_ohne_GWh": l_base["B2"]})
    value_rows = []
    for name, a_ref, a_obj, b_ref, b_obj in (("WP-Wert bei lowered supply (WP 8 MW, ohne Speicher)", "base_HK2_T0", "base_HK2_WP8", "B2", "B4"),
                                             ("Speicherwert bei lowered supply (Hub 146 MWh, WP0)", "base_HK2_T0", "base_HK2_hub", "B2", "B5")):
        if {a_ref, a_obj, b_ref, b_obj} <= set(tac):
            s_with = Iv(tac[a_ref].lb - tac[a_obj].ub, tac[a_ref].ub - tac[a_obj].lb)     # value with bottleneck
            s_wo = Iv(tac[b_ref].lb - tac[b_obj].ub, tac[b_ref].ub - tac[b_obj].lb)       # value without bottleneck
            value_rows.append({"Wert": name, "mit_Engpass_lo_kEUR": s_with.lo / 1000, "mit_Engpass_hi_kEUR": s_with.hi / 1000, "ohne_Engpass_lo_kEUR": s_wo.lo / 1000,
                               "ohne_Engpass_hi_kEUR": s_wo.hi / 1000, "mit_aufgeloest": s_with.resolved, "ohne_aufgeloest": s_wo.resolved})
    return run_rows, pair_rows, value_rows


# ───────────────────────────── output ─────────────────────────────
def write_table(name: str, rows: list[dict], title: str, note: str = "", fmt: dict | None = None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0].keys()) if rows else []
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c) for c in cols])
    md = [f"# {title}", ""]
    if rows:
        md += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        for r in rows:
            md.append("| " + " | ".join(_cell(r.get(c), (fmt or {}).get(c)) for c in cols) + " |")
    else:
        md.append("(noch keine ausgewerteten Punkte)")
    if note:
        md += ["", note]
    (OUT / f"{name}.md").write_text(NL.join(md) + NL, encoding="utf-8")


def _cell(v, d=None) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "–"
    if isinstance(v, bool):
        return "ja" if v else "nein"
    if isinstance(v, float):
        return f"{v:,.{2 if d is None else d}f}".replace(",", " ")
    return str(v)


def main() -> None:
    runs = load_runs()
    P = series_points(runs)
    write_table("groessenreihe", d1_rows(P), "v17 D1: Größenreihe je Netz und Stufe (Variante ii, Intervalle zertifiziert)",
                "B = Betriebswert, S_T = B − A_tank − A_conn. „leistungsbegrenzt“: Stunden am Anschlusslimit über denen des Basispunkts.")
    pairs, win = d2_rows(P)
    write_table("grenzwerte", pairs, "v17 D2: Grenzwerte zwischen Nachbargrößen (direkt aus den TAC-Schranken, ohne T0)",
                "ΔS_T(E₁→E₂) = [LB_TAC(E₁) − UB_TAC(E₂); UB_TAC(E₁) − LB_TAC(E₂)] (Variante ii); Auflösungsgrenze w₁ + w₂ = Summe der beiden Intervallbreiten.")
    write_table("groessenfenster", win, "v17 D2: flaches Optimum und wirtschaftliches Größenfenster")
    write_table("teilabsicherung_groesse", d3_rows(runs, P), "v17 D3: Teilabsicherung über der Größe (TAC lowered − TAC measured gegen den Nachteil ohne Speicher)")
    write_table("dhna_dhnb", d4_rows(P), "v17 D4: DHN-A gegen DHN-B bei gleichen Stunden mittlerer Last",
                "Einschränkung: DHN-A ist leistungsbegrenzt (Anschluss 50 MW, Stunden am Limit), DHN-B nicht.")
    write_table("kostensensitivitaet", d5_rows(P), "v17 D5: Kostensensitivität ex post (Tankkosten ±30 %, Exponent 0,65 / 0,776)",
                "Kostenkurve an beiden Enden extrapoliert: ≈ 197 €/m³ bei 22.156 m³ und ≈ 1.090 €/m³ bei 74 m³.")
    write_table("dhnb_ueberhang", d6_rows(runs), "v17 D6: DHN-B ohne Speicher, Überhang aus der Gaskessel-Mindestlast je Tag")
    run_rows, pair_rows, value_rows = d7_rows(runs)
    write_table("teil_b_laeufe", run_rows, "v17 D7: Teil B, Läufe (TAC, Verlustwärme, Stunden ≥ 99 % je Leitung)")
    write_table("teil_b_nachteil", pair_rows, "v17 D7: Teil B, Nachteil lowered supply − measured mit und ohne Engpass")
    write_table("teil_b_werte", value_rows, "v17 D7: Teil B, WP-Wert und Speicherwert mit und ohne Engpass")
    print("v17 evaluation written to", OUT)


if __name__ == "__main__":
    main()
