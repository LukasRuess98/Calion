"""v12 evaluation tables (v13 first version 2026-12-02, rebuilt for v13.1 the same day) -- NO SOLVER.
Reads docs/paper_2/agent_reports/v12/runs_v12.csv and the runs' own result files (geometry.csv, scenario_meta.json,
dispatch_hourly.csv under <source_dir>/year/<id>/). Writes docs/paper_2/agent_reports/v12/tables/*.csv|md.

Definitions (v12_Bilanzfix.md Teil E; all intervals from the certified bounds of runs_v12.csv):
  TAC_A = objective of the fixed design A (operation + annualised CAPEX/O&M of the design); UB = incumbent, LB = bound.
  S_A  = TAC_ref - TAC_A,  ref = same design WITHOUT the asset (same HP, same HK stage)    S in [LB_ref - UB_A ; UB_ref - LB_A]
  I_S  = S_WT - S_W - S_T = TAC_W + TAC_T - TAC_0 - TAC_WT       I_S in [LB_W+LB_T-UB_0-UB_WT ; UB_W+UB_T-LB_0-LB_WT]
         (I_S > 0  <=>  complements).   "resolved" only if the interval does not contain 0.
  Analytic corner: WP = 0 with the TES at the source cannot charge (runner raises) -> TES unused,
         TAC = TAC(0,0) + annuity of the TES (both bounds). I_S there is STRUCTURAL.

v13.1 pricing (author order 2026-12-02): the Stufe-1c runs charged the tank with the legacy alpha*V+beta*N (1,200 EUR/m3 +
100 kEUR) and the connection with power_to_energy_ratio x E (SB 146 MW). Three price variants of the SAME operation:
  (i)   as run (legacy tank, connection as run)
  (ii)  MAIN variant for the paper: degressive tank + connection priced at the power the solution really uses
        (max over hours of Qc+Qd, because the model uses ONE shared port, Qc+Qd <= cap_p)
  (iii) degressive tank + connection at the dT-SCALED line limit (v13.2: SB-HK0 94.86 MW, SB-HK2 151.95 MW = 51.8 MW x dT/15;
        MM has no line limit -> its P/E x E bound 3.5 MW)
  A repricing is a constant shift of both bounds (operation unchanged). It is VALID only if the used power stays within
  the bound of the investable runs, min(P/E x E, dT-scaled line limit) (v13.2 decision 1: the line limits the MASS FLOW, so the
  limit scales with dT_TES; the flat 51.8 MW of v13.1 was an error); otherwise INVALID, not repriced (v13.1 A2.3).
  Cost split: A_tank = tank_raw x (ANF + om), A_conn = power_capex_eur_per_mw x P x (ANF + om); B = S_T + A_tank + A_conn
  (identical for all variants: operation only, includes the effect of the cycling penalty).
  Cycling penalty (2 EUR/MWh): no source (see REPORT_v13_1 A3) -> the certified interval WITH it is the main result,
  the point estimate WITHOUT it (UB - penalty of the solution) is reported next to it.

usage:  python scripts/paper_2/v12_eval.py            -> tables
        python scripts/paper_2/v12_eval.py --selftest -> unit tests (also tests/v12/test_v12_eval.py)
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_IN = ROOT / "docs" / "paper_2" / "agent_reports" / "v12" / "runs_v12.csv"
OUT = ROOT / "docs" / "paper_2" / "agent_reports" / "v12" / "tables"
CSV_V13 = ROOT / "docs" / "paper_2" / "agent_reports" / "v13" / "runs_v13.csv"      # v13.2 re-solves (C1/C3/C2), same columns as runs_v12.csv
OUT_V13 = ROOT / "docs" / "paper_2" / "agent_reports" / "v13" / "tables"
CFG = {"SB": ROOT / "configs" / "paper_2" / "Stadtbach_topo.yaml", "MM": ROOT / "configs" / "paper_2" / "Memmingen_P2_base.yaml"}
GEO = ROOT / "configs" / "paper_2" / "storage_geometry.yaml"
GRID = {"SB": {"w": 8, "e": 146}, "MM": {"w": 1, "e": 14}}      # HP size and TES size of the Stufe-1 grid
# connection prices [EUR/MW] of the documented range (storage_geometry.yaml power_capex_eur_per_mw header: 8.8 / 22.1 scale-rule values,
# 28.2 = AE2 bottom-up mid value = the price applied, 76.3 = HIGH anchor; v13.2 order: rank the sites as a function of this price)
CONN_PRICES = (8800.0, 22100.0, 28200.0, 76300.0)
SITES = ("hub", "source")
VARIANTS = ("i", "ii", "iii")
VARIANT_LABEL = {"i": "(i) wie gerechnet", "ii": "(ii) Tank degr. + Anbindung genutzt [Haupt]", "iii": "(iii) Tank degr. + Anbindung an ΔT-Grenze"}

# Every cost_* column of runs_v12.csv -> exactly one category (v13.1 B1). "invest_mixed" rows aggregate HP/EK/TES/pipe
# investment and are split by formula into Speicher / Anbindung / sonst (exact: reconciled against the reference run).
CATEGORY_OF = {
    "cost_Capex_cost_EUR": "invest_mixed", "cost_Activation_cost_EUR": "invest_mixed", "cost_OM_fixed_cost_EUR": "invest_mixed",
    "cost_Fuel_cost_EUR": "betrieb", "cost_Grid_energy_cost_EUR": "betrieb", "cost_Grid_sell_revenue_EUR": "betrieb",
    "cost_CO2_cost_EUR": "betrieb", "cost_Demand_charge_cost_EUR": "betrieb", "cost_OM_variable_cost_EUR": "betrieb",
    "cost_Startup_cost_EUR": "betrieb",
    "cost_Storage_cycling_cost_EUR": "strafe",
}
for _aux in ("cost_Dump_cost_EUR", "cost_Tie_breaker_cost_EUR", "cost_Storage_installation_cost_EUR", "cost_Terminal_value_EUR",
             "cost_Demand_slack_cost_EUR", "cost_Return_anchor_cost_EUR", "cost_Pressure_reg_cost_EUR", "cost_Lateral_tiebreak_cost_EUR",
             "cost_Pressure_slack_cost_EUR", "cost_CHP_dump_cost_EUR", "cost_SOC_boundary_value_EUR", "cost_Data_closure_epsilon_cost_EUR"):
    CATEGORY_OF[_aux] = "betrieb"      # model aux terms other than the cycling penalty (exact CSV column names)
CATEGORY_NOTE = {
    "invest_mixed": "Investition gemischt: HP+EK+TES+Rohr; TES-Anteil exakt nach Formel -> Speicher / Anbindung, Rest = sonst",
    "betrieb": "Betrieb (reale Betriebszeilen; Modell-Hilfsterme ausser Zyklenstrafe ebenfalls hier, i. d. R. 0)",
    "strafe": "Zyklenstrafe 2 EUR/MWh (Modellparameter ohne Quelle)",
}


# ───────────────────────────── pure functions (unit-tested) ─────────────────────────────
@dataclass(frozen=True)
class Iv:
    lo: float
    hi: float

    def __add__(self, o):
        return Iv(self.lo + o.lo, self.hi + o.hi) if isinstance(o, Iv) else Iv(self.lo + o, self.hi + o)

    def shift(self, c: float) -> "Iv":
        return Iv(self.lo + c, self.hi + c)

    def scale(self, c: float) -> "Iv":
        a, b = self.lo * c, self.hi * c
        return Iv(min(a, b), max(a, b))

    @property
    def resolved(self) -> bool:
        return not (self.lo <= 0.0 <= self.hi)

    def verdict(self, pos: str, neg: str) -> str:
        return pos if self.lo > 0 else neg if self.hi < 0 else "nicht aufgelöst"


@dataclass(frozen=True)
class Tac:
    ub: float
    lb: float
    source: str = "solved"          # solved | analytic
    imprecise: bool = False


def saving(t0: Tac, ta: Tac) -> Iv:
    """S_A = TAC_0 - TAC_A, positive = A is cheaper."""
    return Iv(t0.lb - ta.ub, t0.ub - ta.lb)


def interaction(t0: Tac, tw: Tac, tt: Tac, twt: Tac) -> Iv:
    """I_S = S_WT - S_W - S_T = TAC_W + TAC_T - TAC_0 - TAC_WT (I_S > 0 <=> complements)."""
    return Iv(tw.lb + tt.lb - t0.ub - twt.ub, tw.ub + tt.ub - t0.lb - twt.lb)


def anf(i: float, n: float) -> float:
    q = (1.0 + i) ** n
    return i * q / (q - 1.0)


def tank_raw_legacy(alpha: float, beta: float, v_m3: float, n_tanks: int) -> float:
    return alpha * v_m3 + beta * n_tanks


def tank_raw_degressive(c0: float, v0: float, b: float, v_m3: float, n_tanks: int) -> float:
    n = max(1, int(n_tanks))
    return n * c0 * ((v_m3 / n) / v0) ** b


def analytic_corner(t0: Tac, annuity: float) -> Tac:
    return Tac(t0.ub + annuity, t0.lb + annuity, "analytic", t0.imprecise)


def reprice(t: Tac, ann_run: float, ann_new: float) -> Tac:
    """Same operation, other investment annuity: both bounds move by the same constant (UB/LB stay valid)."""
    d = ann_new - ann_run
    return Tac(t.ub + d, t.lb + d, t.source, t.imprecise)


def op_saving_B(s_t: Iv, a_tank: float, a_conn: float) -> Iv:
    """B = S_T + A_tank + A_conn (operation only; independent of the price variant)."""
    return s_t.shift(a_tank + a_conn)


def breakeven_tank_price(b: Iv, a_conn: float, f: float, v_m3: float) -> Iv:
    """Tank price [EUR/m3] at which S_T = 0:  (B - A_conn) / (f * V)   (f = ANF + om)."""
    return Iv((b.lo - a_conn) / (f * v_m3), (b.hi - a_conn) / (f * v_m3))


def power_stats(qc, qd, limit_mw: float) -> dict:
    """Used connection power of a solution [MW] (hourly values, dt = 1 h)."""
    tot = [a + b for a, b in zip(qc, qd)]
    return {"qc_max": max(qc), "qd_max": max(qd), "qsum_max": max(tot),
            "h_over_qc": sum(1 for x in qc if x > limit_mw + 1e-9), "h_over_qd": sum(1 for x in qd if x > limit_mw + 1e-9),
            "h_over_sum": sum(1 for x in tot if x > limit_mw + 1e-9)}


def line_limit_mw(power_max_15k_mw: float | None, dt_k: float) -> float | None:
    """dT-scaled mass-flow limit of the connection line (v9 E2 rescale in scenario_runner, rounded to 2 decimals like the code)."""
    return round(power_max_15k_mw * dt_k / 15.0, 2) if power_max_15k_mw else None


def p_bounds(p2e: float, e_mwh: float, power_max_15k_mw: float | None, dt_k: float) -> dict:
    """Connection bounds of one TES stage: line limit (dT-scaled, None if the network has none), P/E x E, the effective bound the
    investable runs use (= validity bound) and the power at which variant (iii) prices the connection."""
    line, pe = line_limit_mw(power_max_15k_mw, dt_k), p2e * e_mwh
    eff = min(pe, line) if line else pe
    return {"line": line, "pe": pe, "bound": eff, "price_iii": line if line else eff}


# ───────────────────────────── data access ─────────────────────────────
def _f(x) -> float:
    return float(x) if x not in ("", None) else float("nan")


def load_runs(v13: bool = False) -> dict[str, dict]:
    """runs_v12.csv; with v13=True the rows of runs_v13.csv are laid over it (same id = the v13.2 re-solve replaces the invalid v12 run)."""
    with open(CSV_IN, newline="", encoding="utf-8") as fh:
        runs = {r["scenario_id"]: r for r in csv.DictReader(fh)}
    if v13 and CSV_V13.exists():
        with open(CSV_V13, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                runs[r["scenario_id"]] = r
    return runs


def is_v13_run(r: dict | None) -> bool:
    """True for a run solved after the A1 fix (the fixed tank is charged with the degressive curve in its objective)."""
    return bool(r) and str(r.get("source_dir", "")).replace("\\", "/").startswith("output/v13/")


def pid(net: str, hk: str, w: int, e: int, site: str) -> str:
    return f"{net}-{hk}-WP{w}-T0-none" if e == 0 else f"{net}-{hk}-WP{w}-T{e}-{site}"


def tac_of(r: dict) -> Tac:
    return Tac(_f(r["UB_EUR"]), _f(r["LB_EUR"]), "solved", r.get("point_status") == "imprecise")


def obj_main(r: dict) -> float:
    """Objective of the MAIN year run (the run whose cost rows are in runs_v12.csv); equals UB unless the best UB came from another run."""
    return _f(r["UB_main_run_EUR"]) if r.get("UB_main_run_EUR") not in ("", None) else _f(r["UB_EUR"])


def _find_key(d, key):
    if isinstance(d, dict):
        if key in d:
            return d[key]
        for v in d.values():
            r = _find_key(v, key)
            if r is not None:
                return r
    return None


def econ_params(net: str, tes_key: str) -> dict:
    import yaml
    cfg = yaml.safe_load(open(CFG[net], encoding="utf-8"))
    geo = yaml.safe_load(open(GEO, encoding="utf-8"))
    pa = ((geo.get("storage_geometry") or {}).get("per_asset") or {}).get(tes_key) or {}
    return {"i": float(cfg["investment"]["discount_rate"]), "n": float(cfg["assets"][tes_key]["lifetime_years"]),
            "om": float(_find_key(geo, "om_pct_of_capex_per_year")), "power_max_mw": float(pa["power_max_mw"]) if pa.get("power_max_mw") else None}


def tes_info(run: dict) -> dict | None:
    """Geometry, tank config and dispatch of one solved TES run (year dir of its source_dir)."""
    import pandas as pd
    d = ROOT / run["source_dir"] / "year" / run["scenario_id"]
    if not (d / "geometry.csv").exists():
        return None
    g = pd.read_csv(d / "geometry.csv").iloc[0]
    tc_all = json.load(open(d / "scenario_meta.json", encoding="utf-8"))["tank_config"]
    key, tc = next(iter(tc_all.items()))
    disp = pd.read_csv(d / "dispatch_hourly.csv", usecols=["Q_storage_charge_MW", "Q_storage_discharge_MW"])
    qc, qd = disp["Q_storage_charge_MW"].tolist(), disp["Q_storage_discharge_MW"].tolist()
    return {"key": key, "tc": tc, "V": float(g["V_TES_m3"]), "E": float(g["E_TES_max_MWh"]), "P": float(g["cap_power_MW"]),
            "pcx": float(g["power_capex_eur_per_mw"]), "N": int(g["n_tanks"]), "p2e": float(g["p2e_ratio"]),
            "qc": qc, "qd": qd, "qd_sum": float(sum(qd)), "qc_sum": float(sum(qc)), "dT": float(tc["delta_T_scenario_k"]),
            "r_hd": float(g["r_hd"]), "h_max_m": float(g["h_max_m"]) if "h_max_m" in g and g["h_max_m"] == g["h_max_m"] else None}


def tes_parts(info: dict, ep: dict, asrun: str = "legacy") -> dict:
    """asrun = tank price the objective of THIS run charged: "legacy" (Stufe 1c) or "degressive" (v13.2 runs, after the A1 fix)."""
    f = anf(ep["i"], ep["n"]) + ep["om"]
    tc = info["tc"]
    legacy = tank_raw_legacy(float(tc["alpha_tes_eur_per_m3"]), float(tc["beta_tes_eur"]), info["V"], info["N"])
    degr = tank_raw_degressive(float(tc["c0_eur"]), float(tc["v0_m3"]), float(tc["exponent_b"]), info["V"], info["N"])
    assert asrun in ("legacy", "degressive"), asrun
    return {"f": f, "tank_legacy": legacy, "tank_degr": degr, "conn_run": info["pcx"] * info["P"], "tank_asrun": legacy if asrun == "legacy" else degr}


def annuities(variant: str, parts: dict, pcx: float, p_used: float, p_lim: float) -> tuple[float, float]:
    """(A_tank, A_conn) of a price variant."""
    f = parts["f"]
    if variant == "i":
        return parts["tank_asrun"] * f, parts["conn_run"] * f
    return parts["tank_degr"] * f, pcx * (p_used if variant == "ii" else p_lim) * f


def value_point(runs: dict, tes_id: str, ref_id: str, net: str = "SB", conn_price: float | None = None) -> dict:
    """Storage value S_T of ONE TES point against its reference (the same HP design without the tank), main variant (ii): degressive
    tank + connection priced at the power the solution really uses. conn_price [EUR/MW] overrides the connection price (sweep).
    Same formulas as the E table of evaluate()."""
    rt, rr = runs[tes_id], runs[ref_id]
    info = tes_info(rt)
    ep = econ_params(net, info["key"])
    parts = tes_parts(info, ep, "degressive" if is_v13_run(rt) else "legacy")
    pb = p_bounds(info["p2e"], info["E"], ep["power_max_mw"], info["dT"])
    ps = power_stats(info["qc"], info["qd"], pb["bound"])
    base, a = tac_of(rr), tac_of(rt)
    ann_run = annuities("i", parts, info["pcx"], 0.0, pb["bound"])
    s_run = saving(base, a)
    bet = op_saving_B(s_run, *ann_run)
    pcx = info["pcx"] if conn_price is None else conn_price
    a_t, a_c = annuities("ii", parts, pcx, ps["qsum_max"], pb["price_iii"])
    shift = sum(ann_run) - (a_t + a_c)
    cyc = _f(rt["cost_Storage_cycling_cost_EUR"]) - _f(rr["cost_Storage_cycling_cost_EUR"])
    s_pt = (base.ub - a.ub) + shift
    be = breakeven_tank_price(bet, a_c, parts["f"], info["V"])
    return {"id": tes_id, "ref_id": ref_id, "S_T": s_run.shift(shift), "B": bet, "A_tank": a_t, "A_conn": a_c, "P_used_MW": ps["qsum_max"],
            "P_asrun_MW": info["P"], "bound_MW": pb["bound"], "valid": ps["qsum_max"] <= pb["bound"] + 1e-6, "V_m3": info["V"], "E_MWh": info["E"],
            "tank_EUR_per_m3": parts["tank_degr"] / info["V"], "breakeven_tank": be, "cycling_EUR": cyc, "S_T_pt_with_penalty": s_pt,
            "S_T_pt_without_penalty": s_pt + cyc, "f": parts["f"], "imprecise": base.imprecise or a.imprecise,
            "discharged_MWh": info["qd_sum"], "dT_K": info["dT"], "asrun_tank": "degressive" if is_v13_run(rt) else "legacy",
            "balance_ok": rt.get("balance_status") == "ok" and rr.get("balance_status") == "ok", "_info": info, "_parts": parts, "_ep": ep}


# ───────────────────────────── evaluation ─────────────────────────────
def evaluate(v13: bool = False) -> dict:
    runs = load_runs(v13)
    res = {"S": [], "I": [], "E": [], "A1": [], "A2": [], "D": [], "M": [], "CAT": [], "RECON": [], "SITE": [], "RANK": []}
    for net in ("SB", "MM"):
        w, e = GRID[net]["w"], GRID[net]["e"]
        for hk in ("HK0", "HK2"):
            R = lambda ww, ee, s="none": runs.get(pid(net, hk, ww, ee, s))
            t00 = tac_of(R(0, 0))
            tw = tac_of(R(w, 0))
            info = {s: tes_info(R(w, e, s)) for s in SITES}                       # design of this stage (WT runs)
            ep = econ_params(net, info["hub"]["key"])
            parts = {s: tes_parts(info[s], ep, "degressive" if is_v13_run(R(w, e, s)) else "legacy") for s in SITES}
            tcs = info["hub"]["tc"]
            # A1: tank price of the stage (V, N from the solved design)
            res["A1"].append({"network": net, "HK": hk, "TES_MWh": info["hub"]["E"], "V_m3": info["hub"]["V"], "N_tanks": info["hub"]["N"],
                              "dT_scenario_K": info["hub"]["dT"], "tank_legacy_EUR": parts["hub"]["tank_legacy"],
                              "legacy_EUR_per_m3": parts["hub"]["tank_legacy"] / info["hub"]["V"], "tank_degressive_EUR": parts["hub"]["tank_degr"],
                              "degressive_EUR_per_m3": parts["hub"]["tank_degr"] / info["hub"]["V"],
                              "ratio_legacy_to_degressive": parts["hub"]["tank_legacy"] / parts["hub"]["tank_degr"],
                              "c0_EUR": float(tcs["c0_eur"]), "v0_m3": float(tcs["v0_m3"]), "exponent_b": float(tcs["exponent_b"]),
                              "alpha_EUR_per_m3": float(tcs["alpha_tes_eur_per_m3"]), "beta_EUR": float(tcs["beta_tes_eur"]),
                              "ANF_plus_om": parts["hub"]["f"], "annuity_legacy_EUR": parts["hub"]["tank_legacy"] * parts["hub"]["f"],
                              "annuity_degressive_EUR": parts["hub"]["tank_degr"] * parts["hub"]["f"]})
            # A2: used connection power of every solved TES point
            plim, used, pb = {}, {}, {}
            for s in SITES:
                pb[s] = p_bounds(info[s]["p2e"], info[s]["E"], ep["power_max_mw"], info[s]["dT"])
                plim[s] = pb[s]["bound"]
            for ww in (0, w):
                for s in SITES:
                    r = R(ww, e, s)
                    if not r:
                        continue
                    inf = tes_info(r)
                    ps = power_stats(inf["qc"], inf["qd"], plim[s])
                    used[(ww, s)] = {**ps, "valid": ps["qsum_max"] <= plim[s] + 1e-6, "info": inf}
                    res["A2"].append({"network": net, "HK": hk, "WP_MW": ww, "site": s, "id": r["scenario_id"], "P_priced_as_run_MW": inf["P"],
                                      "max_charge_MW": ps["qc_max"], "max_discharge_MW": ps["qd_max"], "max_charge_plus_discharge_MW": ps["qsum_max"],
                                      "dT_scenario_K": inf["dT"], "line_limit_15K_MW": ep["power_max_mw"], "line_limit_dT_scaled_MW": pb[s]["line"],
                                      "PE_bound_MW": pb[s]["pe"], "bound_MW": plim[s], "margin_MW": plim[s] - ps["qsum_max"],
                                      "used_share_of_bound": ps["qsum_max"] / plim[s],
                                      "h_charge_over_bound": ps["h_over_qc"], "h_discharge_over_bound": ps["h_over_qd"],
                                      "h_total_over_bound": ps["h_over_sum"], "valid_within_bound": used[(ww, s)]["valid"],
                                      "valid_vs_flat_51_8_(v13.1_rule)": ps["qsum_max"] <= (ep["power_max_mw"] or float("inf")) + 1e-6,
                                      "discharged_MWh": inf["qd_sum"], "imprecise": tac_of(r).imprecise})
            # TAC of every point; analytic corner for WP = 0 at the source
            tacs = {(0, 0, "none"): t00, (w, 0, "none"): tw}
            for s in SITES:
                for ww in (0, w):
                    r = R(ww, e, s)
                    tacs[(ww, e, s)] = tac_of(r) if r else analytic_corner(
                        tacs[(ww, 0, "none")], sum(annuities("i", parts[s], info[s]["pcx"], 0.0, plim[s])))
            # T1 savings vs (0,0)
            for (ww, ee, s), t in tacs.items():
                if (ww, ee) == (0, 0):
                    continue
                iv = saving(t00, t)
                res["S"].append({"network": net, "HK": hk, "WP_MW": ww, "TES_MWh": ee, "site": s, "id": pid(net, hk, ww, ee, s), "source": t.source,
                                 "UB_EUR": t.ub, "LB_EUR": t.lb, "imprecise": t.imprecise, "S_lo": iv.lo, "S_hi": iv.hi, "resolved": iv.resolved,
                                 "verdict": iv.verdict("guenstiger", "teurer"), "note": "wie gerechnet (Preisvariante i)"})
            # Endtabelle (long format: point x price variant)
            def use_of(ww, s):
                """Used-power record of the point; the analytic corner carries the design of its paired WT point (same TES)."""
                return used.get((ww, s)) or used[(w, s)]
            for s in SITES:
                for ww in (0, w):
                    base, a = tacs[(ww, 0, "none")], tacs[(ww, e, s)]
                    ra, r0 = R(ww, e, s), R(ww, 0)
                    u = use_of(ww, s)
                    corner = ra is None
                    cyc = 0.0 if corner else _f(ra["cost_Storage_cycling_cost_EUR"]) - _f(r0["cost_Storage_cycling_cost_EUR"])
                    ann_run = annuities("i", parts[s], info[s]["pcx"], 0.0, plim[s])
                    s_run = saving(base, a)                                        # variant (i) = as run
                    bet = op_saving_B(s_run, *ann_run)
                    V, E = info[s]["V"], info[s]["E"]
                    pc = _f(ra["TES_cycles"]) if ra else 0.0
                    dsh = _f(ra["TES_direct_share"]) if ra else float("nan")
                    qd_sum = 0.0 if corner else u["info"]["qd_sum"]
                    for v in VARIANTS:
                        p_used = u["qsum_max"]                                    # the analytic corner carries its paired WT design
                        a_t, a_c = annuities(v, parts[s], info[s]["pcx"], p_used, pb[s]["price_iii"])
                        ok = u["valid"] or v == "i"
                        sv = s_run.shift(sum(ann_run) - (a_t + a_c))
                        be = breakeven_tank_price(bet, a_c, parts[s]["f"], V) if not corner else None
                        s_pt = (base.ub - a.ub) + (sum(ann_run) - (a_t + a_c))
                        res["E"].append({
                            "network": net, "HK": hk, "site": s, "WP_MW": ww, "TES_MWh": E, "V_m3": V, "N_tanks": info[s]["N"],
                            "id": pid(net, hk, ww, e, s), "ref_id": pid(net, hk, ww, 0, "none"), "variant": v, "variant_label": VARIANT_LABEL[v],
                            "status": ("analytische Ecke" if corner else "") + ("" if u["valid"] else "UNGÜLTIG (Spitze > Grenze)" if v != "i" else "wie gerechnet; ungültig nach A2.3"),
                            "valid": u["valid"], "imprecise": base.imprecise or a.imprecise, "corner": corner,
                            "P_priced_MW": ({"i": info[s]["P"], "ii": p_used, "iii": pb[s]["price_iii"]}[v]) if ok else None,
                            "P_bound_MW": plim[s], "P_line_dT_scaled_MW": pb[s]["line"],
                            "P_used_max_MW": None if corner else u["qsum_max"], "h_over_bound": None if corner else u["h_over_sum"],
                            "A_tank_EUR": a_t if ok else None, "A_conn_EUR": a_c if ok else None, "Strafe_EUR": cyc,
                            "B_lo": bet.lo, "B_hi": bet.hi, "S_T_lo": sv.lo if ok else None, "S_T_hi": sv.hi if ok else None,
                            "S_T_resolved": sv.resolved if ok else None,
                            "verdict": sv.verdict("Speicher lohnt", "Speicher lohnt nicht") if ok else "ungültig",
                            "S_T_pt_with_penalty_EUR": s_pt if ok else None, "S_T_pt_without_penalty_EUR": (s_pt + cyc) if ok else None,
                            "B_per_MWh_cap_lo": bet.lo / E, "B_per_MWh_cap_hi": bet.hi / E,
                            "B_per_MWh_discharged_lo": None if corner or qd_sum <= 0 else bet.lo / qd_sum,
                            "B_per_MWh_discharged_hi": None if corner or qd_sum <= 0 else bet.hi / qd_sum,
                            "discharged_MWh": None if corner else qd_sum,
                            "discharged_direct_MWh": None if corner else dsh * qd_sum, "discharged_preheat_MWh": None if corner else (1 - dsh) * qd_sum,
                            "cycles_per_a": None if corner else pc,
                            "breakeven_tank_EUR_per_m3_lo": be.lo if (be and ok) else None, "breakeven_tank_EUR_per_m3_hi": be.hi if (be and ok) else None,
                            "tank_price_EUR_per_m3": (parts[s]["tank_legacy"] if v == "i" else parts[s]["tank_degr"]) / V,
                            # decision aid for INVALID points only (NOT a result): an upper bound of S_T with the connection priced at the dT-scaled line limit
                            "upper_bound_S_T_at_bound_EUR": None if (u["valid"] or v != "iii" or corner) else
                            base.ub - (a.lb - sum(ann_run) + sum(annuities("iii", parts[s], info[s]["pcx"], 0.0, pb[s]["price_iii"]))),
                        })
                    # reconciliation of the model formula with the measured cost rows (solved points only)
                    if ra and r0:
                        meas = sum(_f(ra[c]) - _f(r0[c]) for c in ("cost_Capex_cost_EUR", "cost_OM_fixed_cost_EUR", "cost_Activation_cost_EUR"))
                        res["RECON"].append({"id": pid(net, hk, ww, e, s), "measured_dInvest_EUR": meas, "model_A_tank_plus_A_conn_EUR": sum(ann_run),
                                             "dev_EUR": meas - sum(ann_run), "ok": abs(meas - sum(ann_run)) < 1.0})
            # T2 interaction: variants (i)/(ii)/(iii); the structural source site reports S_T at WP = w instead
            for s in SITES:
                uT, uWT = use_of(0, s), use_of(w, s)
                tT, tWT = tacs[(0, e, s)], tacs[(w, e, s)]
                capT, capWT = info[s]["P"], info[s]["P"]
                if (0, s) in used:
                    capT = used[(0, s)]["info"]["P"]
                if (w, s) in used:
                    capWT = used[(w, s)]["info"]["P"]
                row = {"network": net, "HK": hk, "site": s, "WP_MW": w, "TES_MWh": e, "structural": s == "source",
                       "imprecise_point_involved": any(t.imprecise for t in (t00, tw, tT, tWT)),
                       "analytic_corner_used": tT.source == "analytic", "valid": uT["valid"] and uWT["valid"],
                       "cap_p_T_MW": capT, "cap_p_WT_MW": capWT, "equal_cap": abs(capT - capWT) < 1e-6}
                s_w, s_t, s_wt = saving(t00, tw), saving(t00, tT), saving(t00, tWT)
                row.update({"S_W_lo": s_w.lo, "S_W_hi": s_w.hi, "S_T_lo": s_t.lo, "S_T_hi": s_t.hi, "S_WT_lo": s_wt.lo, "S_WT_hi": s_wt.hi})
                iv_i = interaction(t00, tw, tT, tWT)
                for v in VARIANTS:
                    if v != "i" and not row["valid"]:
                        row[f"I_S_{v}_lo"] = row[f"I_S_{v}_hi"] = row[f"dI_S_{v}_EUR"] = None
                        continue
                    aT = sum(annuities(v, parts[s], info[s]["pcx"], uT["qsum_max"], pb[s]["price_iii"]))
                    aWT = sum(annuities(v, parts[s], info[s]["pcx"], uWT["qsum_max"], pb[s]["price_iii"]))
                    iv = interaction(t00, tw, reprice(tT, sum(annuities("i", parts[s], info[s]["pcx"], 0.0, plim[s])), aT),
                                     reprice(tWT, sum(annuities("i", parts[s], info[s]["pcx"], 0.0, plim[s])), aWT))
                    row[f"I_S_{v}_lo"], row[f"I_S_{v}_hi"], row[f"dI_S_{v}_EUR"] = iv.lo, iv.hi, iv.lo - iv_i.lo
                    if v == "i":
                        # v13.2 (author): I_S is formed ONLY from points with the SAME connection power (then tank and connection
                        # annuities cancel exactly); an invalid point or unequal cap_p gives no I_S
                        row["resolved"] = iv.resolved
                        if not row["valid"]:
                            row["verdict"] = "ungültig (Spitze über Grenze)"
                        elif not row["equal_cap"]:
                            row["verdict"] = "nicht gebildet (ungleiche Anschlussleistung)"
                        else:
                            row["verdict"] = "strukturell" if s == "source" else iv.verdict("Komplemente", "Substitute")
                        row["I_S_main_lo"], row["I_S_main_hi"] = (iv.lo, iv.hi) if (row["valid"] and row["equal_cap"]) else (None, None)
                row["S_T_at_WP_w_ii_lo"] = next((r["S_T_lo"] for r in res["E"] if r["id"] == pid(net, hk, w, e, s) and r["variant"] == "ii"), None)
                row["S_T_at_WP_w_ii_hi"] = next((r["S_T_hi"] for r in res["E"] if r["id"] == pid(net, hk, w, e, s) and r["variant"] == "ii"), None)
                res["I"].append(row)
            # v13.2 B: which site has the higher storage value at WP = w in the main variant (ii)? Overlapping intervals -> "nicht getrennt"
            if net == "SB":
                def s_ii(site):
                    uu = use_of(w, site)
                    a_t_, a_c_ = annuities("ii", parts[site], info[site]["pcx"], uu["qsum_max"], pb[site]["price_iii"])
                    ann_ = sum(annuities("i", parts[site], info[site]["pcx"], 0.0, plim[site]))
                    return saving(tacs[(w, 0, "none")], tacs[(w, e, site)]).shift(ann_ - (a_t_ + a_c_)), ann_ - (a_t_ + a_c_), uu["valid"]
                (ih, sh_h, vh), (isr, sh_s, vs) = s_ii("hub"), s_ii("source")
                row = {"network": net, "HK": hk, "WP_MW": w, "TES_MWh": e, "hub_valid": vh, "source_valid": vs,
                       "S_T_hub_lo": ih.lo if vh else None, "S_T_hub_hi": ih.hi if vh else None, "S_T_source_lo": isr.lo, "S_T_source_hi": isr.hi}
                if vh and vs:
                    dif = Iv(tacs[(w, e, "source")].lb - tacs[(w, e, "hub")].ub + sh_h - sh_s, tacs[(w, e, "source")].ub - tacs[(w, e, "hub")].lb + sh_h - sh_s)
                    overlap = max(ih.lo, isr.lo) <= min(ih.hi, isr.hi)
                    row.update({"intervals_overlap": overlap, "diff_hub_minus_source_lo": dif.lo, "diff_hub_minus_source_hi": dif.hi,
                                "verdict": "nicht getrennt" if overlap else ("Hub höher" if ih.lo > isr.hi else "Quelle höher"),
                                "diff_interval_verdict": dif.verdict("Hub höher", "Quelle höher"),
                                "imprecise_point_involved": any(t.imprecise for t in (tacs[(w, 0, "none")], tacs[(w, e, "hub")], tacs[(w, e, "source")]))})
                else:
                    row.update({"intervals_overlap": None, "diff_hub_minus_source_lo": None, "diff_hub_minus_source_hi": None,
                                "verdict": "nicht entscheidbar: Hub-Punkt ungültig (Neurechnung C1)" if not vh else "nicht entscheidbar: Quelle ungültig",
                                "diff_interval_verdict": "", "imprecise_point_involved": True})
                res["SITE"].append(row)
            # v13.2 B: rank hub vs source at WP = w as a function of the connection price (documented range)
            if net == "SB":
                for pr in CONN_PRICES:
                    cells = {}
                    for site in SITES:
                        uu = use_of(w, site)
                        a_t_ = parts[site]["tank_degr"] * parts[site]["f"]
                        a_c_ = pr * uu["qsum_max"] * parts[site]["f"]
                        ann_ = sum(annuities("i", parts[site], info[site]["pcx"], 0.0, plim[site]))
                        base_ = tacs[(w, 0, "none")]
                        cells[site] = {"S": saving(base_, tacs[(w, e, site)]).shift(ann_ - (a_t_ + a_c_)), "valid": uu["valid"], "shift": ann_ - (a_t_ + a_c_),
                                       "P": uu["qsum_max"]}
                    ch, cs = cells["hub"], cells["source"]
                    row = {"network": net, "HK": hk, "WP_MW": w, "price_EUR_per_MW": pr, "P_used_hub_MW": ch["P"], "P_used_source_MW": cs["P"],
                           "S_T_hub_lo": ch["S"].lo if ch["valid"] else None, "S_T_hub_hi": ch["S"].hi if ch["valid"] else None,
                           "S_T_source_lo": cs["S"].lo, "S_T_source_hi": cs["S"].hi, "hub_valid": ch["valid"]}
                    if ch["valid"]:
                        ov = max(ch["S"].lo, cs["S"].lo) <= min(ch["S"].hi, cs["S"].hi)
                        dif = Iv(tacs[(w, e, "source")].lb - tacs[(w, e, "hub")].ub + ch["shift"] - cs["shift"],
                                 tacs[(w, e, "source")].ub - tacs[(w, e, "hub")].lb + ch["shift"] - cs["shift"])
                        row.update({"intervals_overlap": ov, "verdict": "nicht getrennt" if ov else ("Hub höher" if ch["S"].lo > cs["S"].hi else "Quelle höher"),
                                    "diff_hub_minus_source_lo": dif.lo, "diff_hub_minus_source_hi": dif.hi,
                                    "diff_interval_verdict": dif.verdict("Hub höher", "Quelle höher")})
                    else:
                        row.update({"intervals_overlap": None, "verdict": "nicht entscheidbar: Hub-Punkt ungültig", "diff_hub_minus_source_lo": None,
                                    "diff_hub_minus_source_hi": None, "diff_interval_verdict": ""})
                    res["RANK"].append(row)
            # T4 discharge mode + T5 mechanism top 5 (solved TES points only)
            for (ww, ee, s), t in tacs.items():
                r = R(ww, ee, s) if ee else None
                if not r:
                    continue
                res["D"].append({"network": net, "HK": hk, "WP_MW": ww, "site": s, "TES_MWh": _f(r["TES_MWh"]), "TES_m3": _f(r["TES_m3"]), "TES_cycles": _f(r["TES_cycles"]),
                                 "TES_direct_share": _f(r["TES_direct_share"]), "TES_dT_K": _f(r["TES_dT_K"])})
                r0 = R(ww, 0)
                opex = [c for c, cat in CATEGORY_OF.items() if cat == "betrieb" and c in r]
                dl = sorted(((c, _f(r[c]) - _f(r0[c])) for c in opex), key=lambda x: -abs(x[1]))[:5]
                row = {"network": net, "HK": hk, "WP_MW": ww, "site": s, "note": "cost rows of the main year run (not the best-UB run); dCost = TES design minus (WP,T0)"}
                for kk, (c, v) in enumerate(dl, 1):
                    row[f"rank{kk}_row"], row[f"rank{kk}_dEUR"] = c.replace("cost_", "").replace("_cost_EUR", "").replace("_EUR", ""), v
                row["dOpex_sum_EUR"] = sum(_f(r[c]) - _f(r0[c]) for c in opex)
                res["M"].append(row)
            # cost-row category sums of every run of this stage (Residuum = 0 check)
            for ww in (0, w):
                for ee, s in [(0, "none")] + [(e, s) for s in SITES]:
                    r = R(ww, ee, s)
                    if not r:
                        continue
                    sums = {"betrieb": 0.0, "strafe": 0.0, "invest_mixed": 0.0}
                    for c, cat in CATEGORY_OF.items():
                        sums[cat] += _f(r[c])
                    if ee:
                        pr = parts[s]
                        a_tank_run, a_conn_run = annuities("i", pr, info[s]["pcx"], 0.0, plim[s])
                    else:
                        a_tank_run = a_conn_run = 0.0
                    row = {"id": r["scenario_id"], "Investition_Speicher": a_tank_run, "Investition_Anbindung": a_conn_run,
                           "Investition_sonst": sums["invest_mixed"] - a_tank_run - a_conn_run, "Betrieb": sums["betrieb"], "Strafe": sums["strafe"]}
                    row["Summe"] = sum(row[k] for k in ("Investition_Speicher", "Investition_Anbindung", "Investition_sonst", "Betrieb", "Strafe"))
                    row["Zielfunktion_Hauptlauf"] = obj_main(r)
                    row["Residuum_EUR"] = row["Summe"] - row["Zielfunktion_Hauptlauf"]
                    res["CAT"].append(row)
    return res


def check_unclassified_cost_columns(runs: dict[str, dict]) -> list[str]:
    cols = [c for c in next(iter(runs.values())).keys() if c.startswith("cost_")]
    return [c for c in cols if c not in CATEGORY_OF]


# ───────────────────────────── output ─────────────────────────────
def write_csv(name: str, rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def k(x) -> str:
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x / 1e3:,.1f}"


def iv_k(lo, hi) -> str:
    return "n/a" if lo is None or hi is None else f"[{k(lo)}; {k(hi)}]"


def n0(x) -> str:
    return "" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:,.0f}"


def markdown_tables(res: dict) -> str:
    L = ["# v12 Stufe 1c — Auswertungstabellen (ohne Solver, aus `runs_v12.csv`)\n",
         "Erzeugt von `scripts/paper_2/v12_eval.py`. k€/a, sofern nicht anders angegeben. Intervalle aus den zertifizierten Schranken (UB/LB); *aufgelöst* = Intervall enthält die 0 nicht; "
         "positiv = günstiger als ohne die Komponente. **Speicherwerte und Preisvarianten: siehe `endtabelle.md`** (v13.1); dieser Bericht enthält Einsparung S, Interaktion I_S, "
         "Entlademodus und Mechanismus.\n",
         "**Hinweise:** (1) Stufe 2 ist nicht gerechnet. (2) WP=0 mit TES an der Quelle ist ein analytischer Eckpunkt (TES nicht ladbar ohne WP). "
         "(3) *imprecise* = Breite über Toleranz (SB 0,10 %, MM 0,20 %); als ungenau akzeptiert, nicht neu gerechnet. (4) Tabelle 1 zeigt die Preisvariante (i) „wie gerechnet“ "
         "(alter Tankpreis, Anbindung 146 / 3,5 MW).\n"]
    L.append("## 1  Einsparung S gegen (0,0) derselben HK-Stufe (Preisvariante i)\n")
    L.append("| Netz | HK | WP [MW] | TES [MWh] | Standort | Quelle | S [k€/a] | Urteil | imprecise |\n|---|---|---|---|---|---|---|---|---|")
    for r in res["S"]:
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {r['TES_MWh']} | {r['site']} | {r['source']} | {iv_k(r['S_lo'], r['S_hi'])} | {r['verdict']} | {'ja' if r['imprecise'] else ''} |")
    L.append("\n## 4  Entlademodus und ΔT_TES (RQ1)\n")
    L.append("| Netz | HK | WP | Standort | TES [MWh] | Zyklen/a | Direktentladung | ΔT_TES [K] |\n|---|---|---|---|---|---|---|---|")
    for r in res["D"]:
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {r['site']} | {r['TES_MWh']:.0f} | {r['TES_cycles']:.1f} | {r['TES_direct_share']:.2f} | {r['TES_dT_K']:.1f} |")
    L.append("\n## 5  Mechanismus: größte Betriebskostenzeilen (Top 5, Δ = TES-Auslegung − gleiche WP ohne TES, k€/a)\n")
    L.append("| Netz | HK | WP | Standort | 1 | 2 | 3 | 4 | 5 | Σ Betrieb |\n|---|---|---|---|---|---|---|---|---|---|")
    for r in res["M"]:
        cells = " | ".join(f"{r[f'rank{i}_row']} {k(r[f'rank{i}_dEUR'])}" for i in range(1, 6))
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {r['site']} | {cells} | {k(r['dOpex_sum_EUR'])} |")
    return "\n".join(L) + "\n"


def markdown_endtabelle(res: dict) -> str:
    E = res["E"]
    L = ["# Endtabelle Stufe 1c (v13.1) — Speicherwert, Preisvarianten, Interaktion\n",
         "Erzeugt von `scripts/paper_2/v12_eval.py` (ohne Solver). Alle Werte k€/a als Intervall aus den zertifizierten Schranken, sofern nicht anders angegeben. "
         "Speicherwert **S_T = TAC_ref − TAC_T**, Referenz = gleiches Design ohne Speicher (gleiche WP, gleiche HK). **B = S_T + A_tank + A_conn** (Betriebseinsparung inkl. Wirkung der Zyklenstrafe; "
         "für alle Preisvarianten gleich, weil der Betrieb unverändert bleibt). *imprecise* = Punkt über Toleranz, als ungenau akzeptiert.\n",
         "**Preisvarianten:** (i) wie gerechnet (Tank 1.200 €/m³ + 100 k€, Anbindung 146 MW SB / 3,5 MW MM) · "
         "(ii) **Hauptvariante fürs Paper**: Tank degressiv, Anbindung = tatsächlich genutzte Höchstleistung max(Q_lade + Q_entlade) · "
         "(iii) Tank degressiv, Anbindung an der **ΔT-skalierten Leitungsgrenze** (51,8 MW · ΔT_TES/15 K: SB-HK0 94,86 MW, SB-HK2 151,95 MW; MM ohne Leitungsgrenze → P/E-Kopplung 3,5 MW). "
         "Neubepreisung = konstante Verschiebung beider Schranken (Betrieb unverändert). **Gültigkeit:** genutzte Spitze ≤ min(P/E · E, ΔT-skalierte Leitungsgrenze) — die Leitung begrenzt den Massenstrom, nicht die Wärmeleistung (v13.2 Entscheidung 1; die pauschalen 51,8 MW aus v13.1 waren falsch). "
         "Liegt die Spitze darüber, ist der Punkt unzulässig und wird nicht neu bepreist.\n",
         "**Zyklenstrafe:** 2 €/MWh ohne Quelle (Herkunft: REPORT_v13_1 A3). Hauptergebnis ist das Intervall **mit** Strafe; daneben je Punkt die Punktschätzung **ohne** Strafe = "
         "(UB_ref − UB_T) + Strafe — eine Punktschätzung auf Basis der besten bekannten Lösungen, keine Schranke.\n"]

    L.append("## E1  Hauptvariante (ii): Speicherwert und Aufteilung\n")
    L.append("| Netz | HK | Standort | WP | Status | A_tank | A_conn | Strafe | B (Betriebseinsparung) | **S_T** | Urteil | S_T ohne Strafe (Punkt) | imprecise |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in E:
        if r["variant"] != "ii":
            continue
        st = "ungültig (>Grenze)" if not r["valid"] else ("Ecke (analytisch)" if r["corner"] else "ok")
        L.append(f"| {r['network']} | {r['HK']} | {r['site']} | {r['WP_MW']} | {st} | {k(r['A_tank_EUR'])} | {k(r['A_conn_EUR'])} | {k(r['Strafe_EUR'])} | {iv_k(r['B_lo'], r['B_hi'])} | "
                 f"**{iv_k(r['S_T_lo'], r['S_T_hi'])}** | {r['verdict']} | {k(r['S_T_pt_without_penalty_EUR'])} | {'ja' if r['imprecise'] else ''} |")
    L.append("\n## E2  Drei Preisvarianten nebeneinander (Speicherwert S_T)\n")
    L.append("| Netz | HK | Standort | WP | genutzte Spitze [MW] | S_T (i) wie gerechnet | S_T (ii) **Haupt** | S_T (iii) Grenze | P (ii) / (iii) [MW] | imprecise |\n|---|---|---|---|---|---|---|---|---|---|")
    keys = []
    for r in E:
        kk = (r["network"], r["HK"], r["site"], r["WP_MW"])
        if kk not in keys:
            keys.append(kk)
    for kk in keys:
        rows = {r["variant"]: r for r in E if (r["network"], r["HK"], r["site"], r["WP_MW"]) == kk}
        r2, r3 = rows["ii"], rows["iii"]
        pm = "" if r2["P_used_max_MW"] is None else f"{r2['P_used_max_MW']:.1f}"
        pp = "n/a" if r2["P_priced_MW"] is None else f"{r2['P_priced_MW']:.1f} / {r3['P_priced_MW']:.2f}"
        L.append(f"| {kk[0]} | {kk[1]} | {kk[2]} | {kk[3]} | {pm}{'' if r2['valid'] else ' (ungültig)'} | {iv_k(rows['i']['S_T_lo'], rows['i']['S_T_hi'])} | **{iv_k(r2['S_T_lo'], r2['S_T_hi'])}** | "
                 f"{iv_k(r3['S_T_lo'], r3['S_T_hi'])} | {pp} | {'ja' if r2['imprecise'] else ''} |")
    L.append("\n## E3  Kennzahlen je Speicherpunkt (Hauptvariante ii)\n")
    L.append("| Netz | HK | Standort | WP | B/MWh Kap. [€/(MWh·a)] | B/MWh entladen [€/MWh] | entladen [MWh] | davon direkt / Vorwärmung [MWh] | Zyklen/a | Spitze [MW] | "
             "Break-even Tank [€/m³] | angesetzt degr. [€/m³] | (i) alt [€/m³] |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in E:
        if r["variant"] != "ii":
            continue
        a1 = next(x for x in res["A1"] if x["network"] == r["network"] and x["HK"] == r["HK"])
        be = "n/a" if r["breakeven_tank_EUR_per_m3_lo"] is None else f"[{r['breakeven_tank_EUR_per_m3_lo']:,.0f}; {r['breakeven_tank_EUR_per_m3_hi']:,.0f}]"
        bd = "n/a" if r["B_per_MWh_discharged_lo"] is None else f"[{r['B_per_MWh_discharged_lo']:.1f}; {r['B_per_MWh_discharged_hi']:.1f}]"
        dd = "" if r["discharged_MWh"] is None else f"{n0(r['discharged_direct_MWh'])} / {n0(r['discharged_preheat_MWh'])}"
        cyc = "" if r["cycles_per_a"] is None else "%.1f" % r["cycles_per_a"]
        pk = "" if r["P_used_max_MW"] is None else "%.1f" % r["P_used_max_MW"]
        bc = "n/a (Ecke)" if r["corner"] else f"[{r['B_per_MWh_cap_lo']:,.0f}; {r['B_per_MWh_cap_hi']:,.0f}]"
        L.append(f"| {r['network']} | {r['HK']} | {r['site']} | {r['WP_MW']} | {bc} | {bd} | {n0(r['discharged_MWh'])} | {dd} | "
                 f"{cyc} | {pk} | {be if r['valid'] else 'n/a (ungültig)'} | "
                 f"{a1['degressive_EUR_per_m3']:.0f} | {a1['legacy_EUR_per_m3']:.0f} |")
    L.append("\nBreak-even Tank = (B − A_conn) / ((ANF + O&M) · V): der Tankpreis, bei dem S_T = 0 wird (Anbindung wie in der Zeile; Strafe in B enthalten). "
             "Ein negativer Wert heißt: B deckt schon die Anbindung allein nicht. Die degressive Kurve ist für MM (V = 383–573 m³) 17–26× unterhalb des Ankervolumens "
             "(10.000 m³) ausgewertet (Exponent 0,7 extrapoliert).")
    L.append("\n## E4  Interaktionsterm I_S = S_WT − S_W − S_T (WP × TES)\n")
    L.append("I_S > 0: Komplemente, < 0: Substitute. Formel aus v12 Teil E2. **Unabhängig von A_tank und A_conn, solange T-Punkt und WT-Punkt dieselbe Stufe und Anbindung tragen** (die Annuitäten heben sich auf, "
             "Test `test_interaction_independent_of_annuities`). Wird die Anbindung je Punkt nach genutzter Spitze bepreist, verschiebt sich I_S um ΔI_S = A_conn(T) − A_conn(WT) (Spalte ΔI_S). "
             "**An der Quelle ist I_S strukturell** (Ecke (0,T) analytisch: ohne WP nicht ladbar); dort steht stattdessen der Speicherwert S_T bei vorhandener WP (Hauptvariante ii).\n")
    L.append("**Regel (v13.2):** I_S wird nur aus Punkten mit **gleicher Anschlussleistung** gebildet (identisches cap_p von T- und WT-Punkt; dann heben sich Tank- und Anschlussannuität exakt auf, "
             "also gilt I_S (i) = I_S bei jedem Preis). Ein ungültiger Punkt oder ungleiches cap_p liefert kein I_S; die Spalte „je Punkt bepreist (ii)“ ist nur Information.\n")
    L.append("| Netz | HK | Standort | cap_p T / WT [MW] | gleiche Anschlussleistung | **I_S (gleiche Anschlussleistung)** | Urteil | I_S je Punkt bepreist (ii) [Info] | ΔI_S (ii)−(i) | S_T bei WP=w (ii) | Hinweis |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res["I"]:
        note = []
        if not r["valid"]:
            note.append("ungültig: Spitze über Grenze; (i) nur zur Ansicht")
        if r["imprecise_point_involved"]:
            note.append("imprecise beteiligt")
        if r["analytic_corner_used"]:
            note.append("Ecke analytisch")
        L.append(f"| {r['network']} | {r['HK']} | {r['site']} | {r['cap_p_T_MW']:.1f} / {r['cap_p_WT_MW']:.1f} | {'ja' if r['equal_cap'] else 'nein'} | "
                 f"{iv_k(r['I_S_main_lo'], r['I_S_main_hi'])} | **{r['verdict']}** | {iv_k(r['I_S_ii_lo'], r['I_S_ii_hi'])} | "
                 f"{'n/a' if r['dI_S_ii_EUR'] is None else k(r['dI_S_ii_EUR'])} | "
                 f"{iv_k(r['S_T_at_WP_w_ii_lo'], r['S_T_at_WP_w_ii_hi'])} | {'; '.join(note)} |")
    L.append("\n## E6  Genutzte Spitze gegenüber der ΔT-skalierten Grenze (v13.2 B)\n")
    L.append("Spitze = max_t (Q_lade + Q_entlade) (ein gemeinsamer Anschluss, `Qc + Qd ≤ cap_p`). Leitungsgrenze = 51,8 MW · ΔT_TES / 15 K (nur SB); wirksame Grenze = min(P/E · E, Leitungsgrenze) — "
             "dort liegt die Auslegungsgrenze der investierbaren Läufe. Reserve = Grenze − Spitze.\n")
    L.append("| Netz | HK | WP | Standort | Spitze [MW] | ΔT_TES [K] | Leitungsgrenze ΔT-skaliert [MW] | P/E · E [MW] | wirksame Grenze [MW] | Reserve [MW] | Auslastung | h > Grenze | gültig | als gerechnet (cap_p) [MW] |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res["A2"]:
        ll = "–" if r["line_limit_dT_scaled_MW"] is None else f"{r['line_limit_dT_scaled_MW']:.2f}"
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {r['site']} | {r['max_charge_plus_discharge_MW']:.1f} | {r['dT_scenario_K']:.2f} | {ll} | {r['PE_bound_MW']:.1f} | "
                 f"{r['bound_MW']:.2f} | {r['margin_MW']:.1f} | {100 * r['used_share_of_bound']:.0f} % | {r['h_total_over_bound']} | {'ja' if r['valid_within_bound'] else '**NEIN**'} | {r['P_priced_as_run_MW']:.1f} |")
    L.append("\n## E7  Standortvergleich Hub gegen Quelle bei WP = w (Hauptvariante ii)\n")
    L.append("Urteil nach Auftrag v13.2 Teil B: überlappen die Intervalle von S_T(Hub) und S_T(Quelle), gilt „nicht getrennt“. Zusätzlich die schärfere Differenz S_T(Hub) − S_T(Quelle) = "
             "(TAC_Quelle − TAC_Hub) + Preisverschiebung — die gemeinsame Referenz (WP, T0) hebt sich dort auf; sie ersetzt das Urteil nicht, zeigt aber, ob die Überlappung nur von der Referenzbreite kommt.\n")
    L.append("| Netz | HK | WP | S_T Hub (ii) | S_T Quelle (ii) | Intervalle überlappen | Urteil | S_T(Hub) − S_T(Quelle) | Differenz-Urteil | imprecise |\n|---|---|---|---|---|---|---|---|---|---|")
    for r in res["SITE"]:
        ov = "" if r["intervals_overlap"] is None else ("ja" if r["intervals_overlap"] else "nein")
        dd = "n/a" if r["diff_hub_minus_source_lo"] is None else iv_k(r["diff_hub_minus_source_lo"], r["diff_hub_minus_source_hi"])
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {iv_k(r['S_T_hub_lo'], r['S_T_hub_hi']) if r['hub_valid'] else 'ungültig'} | {iv_k(r['S_T_source_lo'], r['S_T_source_hi'])} | {ov} | **{r['verdict']}** | "
                 f"{dd} | {r['diff_interval_verdict']} | {'ja' if r['imprecise_point_involved'] else ''} |")
    L.append("\n## E8  Rangfolge Hub gegen Quelle bei WP = w als Funktion des Anschlusspreises (v13.2)\n")
    L.append("Anschlusspreis [k€/MW] aus der dokumentierten Spanne (8,8 / 22,1 Skalenregel; **28,2 angesetzt**; 76,3 obere Verankerung). S_T je Standort mit Tank degressiv und Anschluss an der genutzten Spitze des Standorts "
             "(Spitze unverändert, nur der Preis variiert). Urteil: überlappen die Intervalle, „nicht getrennt“. Die letzte Spalte ist die schärfere Differenz über die gemeinsame Referenz.\n")
    L.append("| Netz | HK | WP | Preis [k€/MW] | Spitze Hub / Quelle [MW] | S_T Hub | S_T Quelle | Urteil | S_T(Hub) − S_T(Quelle) |\n|---|---|---|---|---|---|---|---|---|")
    for r in res["RANK"]:
        hub = iv_k(r["S_T_hub_lo"], r["S_T_hub_hi"]) if r["hub_valid"] else "ungültig"
        dd = "n/a" if r["diff_hub_minus_source_lo"] is None else iv_k(r["diff_hub_minus_source_lo"], r["diff_hub_minus_source_hi"])
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {r['price_EUR_per_MW'] / 1e3:.1f} | {r['P_used_hub_MW']:.1f} / {r['P_used_source_MW']:.1f} | {hub} | "
                 f"{iv_k(r['S_T_source_lo'], r['S_T_source_hi'])} | **{r['verdict']}** | {dd} |")
    L.append("\n## E5  Zuordnung der Kostenzeilen (`cost_breakdown.json` → Kategorie)\n")
    L.append("| Zeile | Kategorie |\n|---|---|")
    for c, cat in CATEGORY_OF.items():
        L.append(f"| `{c.replace('cost_', '', 1)}` | {({'invest_mixed': 'Investition (Speicher / Anbindung / sonst, geteilt nach Formel)', 'betrieb': 'Betrieb', 'strafe': 'Strafe'})[cat]} |")
    L.append("\nInvestition Speicher = Tank (alt: α·V+β·N) × (ANF + O&M); Investition Anbindung = power_capex × P × (ANF + O&M); Investition sonst = Capex + Activation + O&M_fix − beide. "
             "Die Aufteilung ist exakt: ΔInvestition zwischen Speicherlauf und Referenz = A_tank + A_conn auf < 1 € (Test `test_annuity_reconciles_with_measured_cost_rows`).\n")
    L.append("**Residuum je Lauf** (Σ Kategorien − Zielfunktion des Hauptlaufs, €):\n")
    L.append("| Lauf | Inv. Speicher | Inv. Anbindung | Inv. sonst | Betrieb | Strafe | Σ | Zielfunktion | Residuum |\n|---|---|---|---|---|---|---|---|---|")
    for r in res["CAT"]:
        L.append(f"| {r['id']} | {n0(r['Investition_Speicher'])} | {n0(r['Investition_Anbindung'])} | {n0(r['Investition_sonst'])} | {n0(r['Betrieb'])} | {n0(r['Strafe'])} | "
                 f"{r['Summe']:,.2f} | {r['Zielfunktion_Hauptlauf']:,.2f} | {r['Residuum_EUR']:.2e} |")
    return "\n".join(L) + "\n"


# ───────────────────────────── self-test ─────────────────────────────
def selftest() -> None:
    """Number example with known values; fixes the sign of I_S (the v12.1 prompt had it inverted)."""
    t0, tw, tt, twt = Tac(101, 99), Tac(91, 89), Tac(96, 94), Tac(81, 79)       # TAC 100 / 90 / 95 / 80, +-1
    s_w, s_t, s_wt = saving(t0, tw), saving(t0, tt), saving(t0, twt)
    assert (s_w.lo, s_w.hi) == (8, 12) and (s_t.lo, s_t.hi) == (3, 7) and (s_wt.lo, s_wt.hi) == (18, 22)
    iv = interaction(t0, tw, tt, twt)                                            # true I_S = 20 - 10 - 5 = +5
    assert (iv.lo, iv.hi) == (1, 9) and iv.resolved and iv.verdict("K", "S") == "K"
    wrong = Iv(t0.lb + twt.lb - tw.ub - tt.ub, t0.ub + twt.ub - tw.lb - tt.lb)   # the inverted formula = interval of -I_S
    assert (wrong.lo, wrong.hi) == (-9, -1)
    sub = interaction(Tac(101, 99), Tac(91, 89), Tac(96, 94), Tac(91, 89))        # S_WT = 10 < S_W + S_T = 15 -> I_S = -5
    assert sub.verdict("K", "S") == "S"
    assert not Iv(-1, 2).resolved and Iv(1, 2).resolved and Iv(-3, -1).resolved
    assert abs(anf(0.05, 30) - 0.0650514) < 1e-6
    assert tank_raw_legacy(1200, 100000, 3452.2, 1) == 4242640.0
    assert abs(tank_raw_degressive(2.5e6, 1e4, 0.7, 3452.2, 1) - 1187700) < 2000
    c = analytic_corner(Tac(100, 98), 10)
    assert (c.ub, c.lb, c.source) == (110, 108, "analytic")
    # v13.1: repricing moves both bounds, B is price-independent, break-even inverts S_T = 0
    r = reprice(Tac(100, 98), 30, 10)
    assert (r.ub, r.lb) == (80, 78)
    s = Iv(-20, -10)                                               # S_T with annuities 30 + 5
    b = op_saving_B(s, 30, 5)
    assert (b.lo, b.hi) == (15, 25)
    assert op_saving_B(s.shift((30 + 5) - 10), 10, 0) == b         # repriced from annuity 35 to 10: S_T rises by 25, B unchanged
    be = breakeven_tank_price(b, 5, 0.07, 100)                     # (B - A_conn)/(f V)
    assert abs(be.lo - 10 / 7.0) < 1e-9 and abs(be.hi - 20 / 7.0) < 1e-9
    ps = power_stats([0.0, 60.0, 10.0], [5.0, 0.0, 45.0], 51.8)
    assert ps["qsum_max"] == 60.0 and ps["h_over_sum"] == 2 and ps["h_over_qc"] == 1 and ps["h_over_qd"] == 0
    # v13.2: dT-scaled line limit (51.8 MW x dT/15) and the effective bound min(P/E x E, line)
    assert line_limit_mw(51.8, 27.47) == 94.86 and line_limit_mw(51.8, 44.0) == 151.95 and line_limit_mw(None, 25.4) is None
    b0, b2, bm = p_bounds(1.0, 146, 51.8, 27.47), p_bounds(1.0, 146, 51.8, 44.0), p_bounds(0.25, 14, None, 25.4)
    assert (b0["bound"], b0["price_iii"]) == (94.86, 94.86)                        # HK0: the line binds
    assert (b2["bound"], b2["price_iii"], b2["pe"]) == (146.0, 151.95, 146.0)      # HK2: P/E binds the operation, (iii) prices the line limit
    assert (bm["line"], bm["bound"], bm["price_iii"]) == (None, 3.5, 3.5)
    print("selftest ok")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--v13", action="store_true", help="overlay runs_v13.csv (v13.2 re-solves) and write to docs/.../v13/tables")
    a = ap.parse_args()
    global OUT
    if a.v13:
        OUT = OUT_V13
    if a.selftest:
        selftest()
        return
    selftest()
    res = evaluate(a.v13)
    miss = check_unclassified_cost_columns(load_runs(a.v13))
    assert not miss, f"cost columns without category: {miss}"
    for name, key in (("t1_saving_S.csv", "S"), ("t2_interaction_IS.csv", "I"), ("t4_discharge_mode.csv", "D"), ("t5_mechanism_top5.csv", "M"),
                      ("a1_tank_price.csv", "A1"), ("a2_used_power.csv", "A2"), ("endtabelle.csv", "E"), ("cost_category_residuals.csv", "CAT"),
                      ("annuity_reconciliation.csv", "RECON"), ("standort_vergleich.csv", "SITE"),
                      ("standort_vs_anschlusspreis.csv", "RANK")):
        write_csv(name, res[key])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tables.md").write_text(markdown_tables(res), encoding="utf-8")
    (OUT / "endtabelle.md").write_text(markdown_endtabelle(res), encoding="utf-8")
    bad = [r for r in res["RECON"] if not r["ok"]]
    resid = max(abs(r["Residuum_EUR"]) for r in res["CAT"])
    print(f"tables written to {OUT}; reconciliation deviations: {len(bad)}; max |residual| category sum = {resid:.2e} EUR")
    for r in bad:
        print("  ABWEICHUNG", r["id"], r["dev_EUR"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
