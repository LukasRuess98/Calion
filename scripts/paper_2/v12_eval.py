"""v12 evaluation tables (built 2026-12-02, v13) -- NO SOLVER. Reads docs/paper_2/agent_reports/v12/runs_v12.csv and the
runs' own result files (geometry.csv, scenario_meta.json, dispatch_hourly.csv under <source_dir>/year/<id>/).
Writes docs/paper_2/agent_reports/v12/tables/*.csv and tables.md.

Definitions (v12_Bilanzfix.md Teil E; all intervals from the certified bounds of runs_v12.csv):
  TAC_A = objective of the fixed design A (operation + annualised CAPEX/O&M of the design); UB = incumbent, LB = bound.
  S_A  = TAC_0 - TAC_A  vs the (0,0) point of the SAME network and HK stage      S_A in [LB_0 - UB_A ; UB_0 - LB_A]
         (positive = cheaper than without the asset)
  I_S  = S_WT - S_W - S_T = TAC_W + TAC_T - TAC_0 - TAC_WT        I_S in [LB_W+LB_T-UB_0-UB_WT ; UB_W+UB_T-LB_0-LB_WT]
         (I_S > 0  <=>  complements)
  "resolved" only if the interval does not contain 0 (Teil E, point 7).
  Analytic corner: WP = 0 with the TES at the source cannot charge (runner raises: S3 needs hp_mw > 0) -> TES unused,
         TAC = TAC(0,0) + annuity of the TES (both bounds).

Storage value split (v13): S_T = Betriebseinsparung - Speicher-Annuitaet - Anbindungs-Annuitaet, where
  Speicher-Annuitaet   = (alpha*V + beta*N) * (ANF + om)         tank, as the model charges it in the FIXED-design path
  Anbindungs-Annuitaet = power_capex_eur_per_mw * cap_power * (ANF + om)
  (geometric_storage.py:421 and :465-466; ANF(i, n) with i = investment.discount_rate, n = tes lifetime_years; om =
   om_pct_of_capex_per_year). The split is VERIFIED per pair against the measured rows cost_Capex + cost_OM_fixed of
   runs_v12.csv (column recon_ok).

Price probes (NOT part of the model result; operation unchanged, so exact for the tank term):
  (a) tank at the degressive curve N*c0*((V/N)/v0)^b instead of alpha*V + beta*N
  (b) Anbindung charged on the run's own peak TES power instead of cap_power (enclosure, see note in tables.md)

usage:  python scripts/paper_2/v12_eval.py            -> tables
        python scripts/paper_2/v12_eval.py --selftest -> unit tests (also tests/v12/test_v12_eval.py)
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_IN = ROOT / "docs" / "paper_2" / "agent_reports" / "v12" / "runs_v12.csv"
OUT = ROOT / "docs" / "paper_2" / "agent_reports" / "v12" / "tables"
CFG = {"SB": ROOT / "configs" / "paper_2" / "Stadtbach_topo.yaml", "MM": ROOT / "configs" / "paper_2" / "Memmingen_P2_base.yaml"}
GEO = ROOT / "configs" / "paper_2" / "storage_geometry.yaml"
NET_NAME = {"stadtbach": "SB", "memmingen": "MM"}
GRID = {"SB": {"w": 8, "e": 146}, "MM": {"w": 1, "e": 14}}      # HP size and TES size of the Stufe-1 grid
SITES = ("hub", "source")
OPEX_ROWS = ["cost_Fuel_cost_EUR", "cost_Grid_energy_cost_EUR", "cost_Grid_sell_revenue_EUR", "cost_CO2_cost_EUR",
             "cost_Demand_charge_cost_EUR", "cost_OM_variable_cost_EUR", "cost_Startup_cost_EUR"]   # real operating rows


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
        return pos if self.lo > 0 else neg if self.hi < 0 else "nicht aufgeloest"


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


# ───────────────────────────── data access ─────────────────────────────
def _f(x) -> float:
    return float(x) if x not in ("", None) else float("nan")


def load_runs() -> dict[str, dict]:
    with open(CSV_IN, newline="", encoding="utf-8") as fh:
        return {r["scenario_id"]: r for r in csv.DictReader(fh)}


def pid(net: str, hk: str, w: int, e: int, site: str) -> str:
    return f"{net}-{hk}-WP{w}-T0-none" if e == 0 else f"{net}-{hk}-WP{w}-T{e}-{site}"


def tac_of(r: dict) -> Tac:
    return Tac(_f(r["UB_EUR"]), _f(r["LB_EUR"]), "solved", r.get("point_status") == "imprecise")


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
    return {"i": float(cfg["investment"]["discount_rate"]), "n": float(cfg["assets"][tes_key]["lifetime_years"]),
            "om": float(_find_key(geo, "om_pct_of_capex_per_year"))}


def tes_info(run: dict) -> dict | None:
    """Geometry, tank config and dispatch peaks of one solved TES run (year dir of its source_dir)."""
    import pandas as pd
    d = ROOT / run["source_dir"] / "year" / run["scenario_id"]
    if not (d / "geometry.csv").exists():
        return None
    g = pd.read_csv(d / "geometry.csv").iloc[0]
    tc_all = json.load(open(d / "scenario_meta.json", encoding="utf-8"))["tank_config"]
    key, tc = next(iter(tc_all.items()))
    disp = pd.read_csv(d / "dispatch_hourly.csv", usecols=["Q_storage_charge_MW", "Q_storage_discharge_MW"])
    return {"key": key, "tc": tc, "V": float(g["V_TES_m3"]), "E": float(g["E_TES_max_MWh"]), "P": float(g["cap_power_MW"]),
            "pcx": float(g["power_capex_eur_per_mw"]), "N": int(g["n_tanks"]),
            "p_peak": float(max(disp["Q_storage_charge_MW"].max(), disp["Q_storage_discharge_MW"].max()))}


def tes_parts(info: dict, ep: dict) -> dict:
    f = anf(ep["i"], ep["n"]) + ep["om"]
    tc = info["tc"]
    legacy = tank_raw_legacy(float(tc["alpha_tes_eur_per_m3"]), float(tc["beta_tes_eur"]), info["V"], info["N"])
    degr = tank_raw_degressive(float(tc["c0_eur"]), float(tc["v0_m3"]), float(tc["exponent_b"]), info["V"], info["N"])
    used = degr if (tc.get("investable") and tc.get("cost_model") == "degressive") else legacy
    return {"f": f, "tank_raw": used, "tank_raw_degressive": degr, "conn_raw": info["pcx"] * info["P"],
            "conn_raw_peak": info["pcx"] * info["p_peak"], "ann_tank": used * f, "ann_conn": info["pcx"] * info["P"] * f,
            "ann_tank_degr": degr * f, "ann_conn_peak": info["pcx"] * info["p_peak"] * f,
            "tank_model": "alpha*V+beta*N (legacy; investable=False)" if used == legacy else "degressive"}


# ───────────────────────────── evaluation ─────────────────────────────
def evaluate() -> dict:
    runs = load_runs()
    res = {"S": [], "I": [], "V": [], "D": [], "M": [], "P": []}
    for net in ("SB", "MM"):
        w, e = GRID[net]["w"], GRID[net]["e"]
        for hk in ("HK0", "HK2"):
            R = lambda ww, ee, s="none": runs.get(pid(net, hk, ww, ee, s))
            t00 = tac_of(R(0, 0))
            tw = tac_of(R(w, 0))
            # geometry of this HK stage (same V, P for hub/source): from the solved WP>0 runs
            info = {s: tes_info(R(w, e, s)) for s in SITES}
            ep = econ_params(net, info["hub"]["key"])
            parts = {s: tes_parts(info[s], ep) for s in SITES}
            ann_total = {s: parts[s]["ann_tank"] + parts[s]["ann_conn"] for s in SITES}
            tacs = {(0, 0, "none"): t00, (w, 0, "none"): tw}
            for s in SITES:
                for ww in (0, w):
                    r = R(ww, e, s)
                    tacs[(ww, e, s)] = tac_of(r) if r else analytic_corner(tacs[(ww, 0, "none")], ann_total[s])
            # T1 savings vs (0,0)
            for (ww, ee, s), t in tacs.items():
                if (ww, ee) == (0, 0):
                    continue
                iv = saving(t00, t)
                res["S"].append({"network": net, "HK": hk, "WP_MW": ww, "TES_MWh": ee, "site": s, "id": pid(net, hk, ww, ee, s), "source": t.source,
                                 "UB_EUR": t.ub, "LB_EUR": t.lb, "imprecise": t.imprecise, "S_lo": iv.lo, "S_hi": iv.hi, "resolved": iv.resolved,
                                 "verdict": iv.verdict("guenstiger", "teurer")})
            # T2 interaction
            for s in SITES:
                s_w, s_t, s_wt = saving(t00, tw), saving(t00, tacs[(0, e, s)]), saving(t00, tacs[(w, e, s)])
                iv = interaction(t00, tw, tacs[(0, e, s)], tacs[(w, e, s)])
                inv = [tw, tacs[(0, e, s)], tacs[(w, e, s)], t00]
                res["I"].append({"network": net, "HK": hk, "site": s, "WP_MW": w, "TES_MWh": e, "S_W_lo": s_w.lo, "S_W_hi": s_w.hi, "S_T_lo": s_t.lo, "S_T_hi": s_t.hi,
                                 "S_WT_lo": s_wt.lo, "S_WT_hi": s_wt.hi, "I_S_lo": iv.lo, "I_S_hi": iv.hi, "resolved": iv.resolved,
                                 "verdict": iv.verdict("Komplemente", "Substitute"), "analytic_corner_used": tacs[(0, e, s)].source == "analytic",
                                 "imprecise_point_involved": any(t.imprecise for t in inv)})
            # T3 storage value with split (base HP = 0 and = w), T6 break-even and price probes
            for s in SITES:
                p = parts[s]
                for ww in (0, w):
                    base, a = tacs[(ww, 0, "none")], tacs[(ww, e, s)]
                    sv = saving(base, a)
                    bet = sv.shift(ann_total[s])                       # Betriebseinsparung = S_T + annuities (operation only)
                    recon_ok, recon_note = None, "analytic corner (no run)"
                    cyc = 0.0                                          # analytic corner: TES unused -> no cycling
                    ra, r0 = R(ww, e, s), R(ww, 0)
                    if ra and r0:
                        meas = (_f(ra["cost_Capex_cost_EUR"]) + _f(ra["cost_OM_fixed_cost_EUR"])) - (_f(r0["cost_Capex_cost_EUR"]) + _f(r0["cost_OM_fixed_cost_EUR"]))
                        recon_ok = abs(meas - ann_total[s]) < 1.0
                        recon_note = f"measured dCapex+dOM_fixed = {meas:,.1f}; model = {ann_total[s]:,.1f}"
                        cyc = _f(ra["cost_Storage_cycling_cost_EUR"]) - _f(r0["cost_Storage_cycling_cost_EUR"])
                    V, E = info[s]["V"], info[s]["E"]
                    res["V"].append({"network": net, "HK": hk, "site": s, "base_WP_MW": ww, "TES_MWh": E, "TES_m3": V,
                                     "S_T_lo": sv.lo, "S_T_hi": sv.hi, "resolved": sv.resolved, "verdict": sv.verdict("Speicher lohnt", "Speicher lohnt nicht"),
                                     "S_T_per_MWh_lo": sv.lo / E, "S_T_per_MWh_hi": sv.hi / E, "S_T_per_m3_lo": sv.lo / V, "S_T_per_m3_hi": sv.hi / V,
                                     "Betriebseinsparung_lo": bet.lo, "Betriebseinsparung_hi": bet.hi, "Speicher_Annuitaet": p["ann_tank"], "Anbindungs_Annuitaet": p["ann_conn"],
                                     "tank_cost_model": p["tank_model"], "P_priced_MW": info[s]["P"], "P_peak_run_MW": info[s]["p_peak"],
                                     "cycling_penalty_in_S_EUR": cyc, "recon_ok": recon_ok, "recon_note": recon_note, "imprecise_point_involved": base.imprecise or a.imprecise,
                                     "corner": a.source})
                    # break-even tank price alpha*: S = 0  <=>  B = (alpha*V + beta*N + conn_raw) * f
                    tc = info[s]["tc"]
                    be = lambda b: (b / p["f"] - float(tc["beta_tes_eur"]) * info[s]["N"] - p["conn_raw"]) / V
                    b_alpha = Iv(be(bet.lo), be(bet.hi))
                    d_a = p["ann_tank"] - p["ann_tank_degr"]
                    d_b = p["ann_conn"] - p["ann_conn_peak"]
                    s_a, s_ab = sv.shift(d_a), sv.shift(d_a + d_b)
                    res["P"].append({"network": net, "HK": hk, "site": s, "base_WP_MW": ww, "S_T_model_lo": sv.lo, "S_T_model_hi": sv.hi,
                                     "alpha_model_EUR_m3": float(tc["alpha_tes_eur_per_m3"]), "alpha_degressive_equiv_EUR_m3": p["tank_raw_degressive"] / V,
                                     "breakeven_alpha_lo_EUR_m3": b_alpha.lo, "breakeven_alpha_hi_EUR_m3": b_alpha.hi,
                                     "probe_a_dAnnuity_EUR": d_a, "S_T_probe_a_lo": s_a.lo, "S_T_probe_a_hi": s_a.hi,
                                     "probe_b_dAnnuity_EUR": d_b, "S_T_probe_ab_lo": s_ab.lo, "S_T_probe_ab_hi": s_ab.hi,
                                     "P_priced_MW": info[s]["P"], "P_peak_run_MW": info[s]["p_peak"], "cycling_penalty_in_S_EUR": cyc,
                                     "probe_ab_resolved": s_ab.resolved, "probe_ab_verdict": s_ab.verdict("Speicher lohnt", "Speicher lohnt nicht"),
                                     "note": "probe (a) exact (operation unchanged); probe (b) enclosure, not re-solved"})
            # T4 discharge mode + T5 mechanism top 5 (solved TES points only)
            for (ww, ee, s), t in tacs.items():
                r = R(ww, ee, s) if ee else None
                if not r:
                    continue
                res["D"].append({"network": net, "HK": hk, "WP_MW": ww, "site": s, "TES_MWh": _f(r["TES_MWh"]), "TES_m3": _f(r["TES_m3"]), "TES_cycles": _f(r["TES_cycles"]),
                                 "TES_direct_share": _f(r["TES_direct_share"]), "TES_dT_K": _f(r["TES_dT_K"])})
                r0 = R(ww, 0)
                dl = sorted(((c, _f(r[c]) - _f(r0[c])) for c in OPEX_ROWS), key=lambda x: -abs(x[1]))[:5]
                row = {"network": net, "HK": hk, "WP_MW": ww, "site": s, "note": "cost rows of the main year run (not the best-UB run); dCost = TES design minus (WP,T0)"}
                for k, (c, v) in enumerate(dl, 1):
                    row[f"rank{k}_row"], row[f"rank{k}_dEUR"] = c.replace("cost_", "").replace("_cost_EUR", "").replace("_EUR", ""), v
                row["dOpex_sum_EUR"] = sum(_f(r[c]) - _f(r0[c]) for c in OPEX_ROWS)
                res["M"].append(row)
    return res


# ───────────────────────────── output ─────────────────────────────
def write_csv(name: str, rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def k(x: float) -> str:
    return f"{x / 1e3:,.1f}"


def iv_k(lo: float, hi: float) -> str:
    return f"[{k(lo)}; {k(hi)}]"


def markdown(res: dict) -> str:
    L = ["# v12 Stufe 1c — Auswertungstabellen (ohne Solver, aus `runs_v12.csv`)\n",
         "Erzeugt von `scripts/paper_2/v12_eval.py`. Alle Werte in k€/a, sofern nicht anders angegeben. Intervalle aus den zertifizierten Schranken (UB/LB); "
         "*aufgelöst* = Intervall enthält die 0 nicht. Positiv = günstiger als ohne die Komponente.\n",
         "**Hinweise:** (1) Stufe 2 ist nicht gerechnet → Break-even-Speicherkosten nur als Stufe-1-Näherung für eine Größe (Tab. 6). "
         "(2) WP=0 mit TES an der Quelle ist ein analytischer Eckpunkt (TES nicht ladbar ohne WP). "
         "(3) *imprecise* = Breite über Toleranz (SB 0,10 %, MM 0,20 %); als ungenau akzeptiert, nicht neu gerechnet.\n"]
    L.append("## 1  Einsparung S gegen (0,0) derselben HK-Stufe\n")
    L.append("| Netz | HK | WP [MW] | TES [MWh] | Standort | Quelle | S [k€/a] | Urteil | imprecise |\n|---|---|---|---|---|---|---|---|---|")
    for r in res["S"]:
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {r['TES_MWh']} | {r['site']} | {r['source']} | {iv_k(r['S_lo'], r['S_hi'])} | {r['verdict']} | {'ja' if r['imprecise'] else ''} |")
    L.append("\n## 2  Interaktionsterm I_S = S_WT − S_W − S_T (WP × TES)\n")
    L.append("| Netz | HK | Standort | S_W | S_T (WP=0) | S_WT | **I_S** | Urteil | Eckpunkt analytisch | imprecise beteiligt |\n|---|---|---|---|---|---|---|---|---|---|")
    for r in res["I"]:
        L.append(f"| {r['network']} | {r['HK']} | {r['site']} | {iv_k(r['S_W_lo'], r['S_W_hi'])} | {iv_k(r['S_T_lo'], r['S_T_hi'])} | {iv_k(r['S_WT_lo'], r['S_WT_hi'])} | "
                 f"**{iv_k(r['I_S_lo'], r['I_S_hi'])}** | {r['verdict']} | {'ja' if r['analytic_corner_used'] else ''} | {'ja' if r['imprecise_point_involved'] else ''} |")
    L.append("\n*Hinweis:* An der Quelle ist I_S strukturell positiv: ohne WP ist der Speicher nicht ladbar (S_T = −Annuität), mit WP nutzbar. "
             "„Komplemente“ heißt dort „ohne WP wertlos“, nicht „WP und TES verstärken sich im Betrieb“.\n")
    L.append("\n## 3  Speicherwert je Standort und HK, aufgeteilt (Basis: WP wie angegeben)\n")
    L.append("Speicherwert S_T = Betriebseinsparung − Speicher-Annuität − Anbindungs-Annuität. Annuitäten exakt aus den Auslegungsdaten (Tank wie im Festauslegungs-Pfad bepreist), "
             "gegen die gemessenen Kostenzeilen abgeglichen (Spalte Abgleich: ok = Modellformel trifft ΔCapex + ΔO&M_fix der Läufe auf 1 € genau).\n\n"
             "**Zu lesen:** (i) Der Tank wird in den Festauslegungs-Läufen mit dem Altmodell α·V + β·N bepreist (1.200 €/m³ + 100 k€ je Tank), nicht mit der degressiven Kurve "
             "(`geometric_storage.py:317/407/421`, Auslegung `investable=False`); Tab. 6 zeigt, was die degressive Kurve ändert. "
             "(ii) Die Anbindung ist auf `power_to_energy_ratio × E` fest gesetzt (SB 146 MW, MM 3,5 MW; `scenario_runner.py:338-339`), nicht auf die 51,8 MW Einzelleitung der investierbaren Läufe. "
             "(iii) „darin Zyklenstrafe“: der Hilfsterm `Storage_cycling` (2 €/MWh, Entscheidung v12-M3: beibehalten) steckt in der Zielfunktion und senkt den Speicherwert um diesen Betrag "
             "(Hauptlauf, Punktwert; ohne Strafe läge der Wert mindestens so viel höher, die Obergrenze ist nicht bestimmt). "
             "(iv) Analytische Ecken (WP = 0, TES an der Quelle): Betriebsnutzen exakt 0; das Intervall ± Breite von TAC(0,0) ist konservativ.\n")
    L.append("| Netz | HK | Standort | WP-Basis | TES [MWh / m³] | Betriebseinsparung | − Speicher-Annuität | − Anbindungs-Annuität | = **Speicherwert** | Urteil | €/(MWh·a) | darin Zyklenstrafe | Abgleich |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res["V"]:
        ab = "ok" if r["recon_ok"] else ("ANALYTISCH" if r["recon_ok"] is None else "ABWEICHUNG")
        L.append(f"| {r['network']} | {r['HK']} | {r['site']} | {r['base_WP_MW']} | {r['TES_MWh']:.0f} / {r['TES_m3']:.0f} | {iv_k(r['Betriebseinsparung_lo'], r['Betriebseinsparung_hi'])} | "
                 f"{k(r['Speicher_Annuitaet'])} | {k(r['Anbindungs_Annuitaet'])} | **{iv_k(r['S_T_lo'], r['S_T_hi'])}** | {r['verdict']} | "
                 f"{iv_k(r['S_T_per_MWh_lo'] * 1e3, r['S_T_per_MWh_hi'] * 1e3)} | {k(r['cycling_penalty_in_S_EUR'])} | {ab} |")
    L.append("\n## 4  Entlademodus und ΔT_TES (RQ1)\n")
    L.append("| Netz | HK | WP | Standort | TES [MWh] | Zyklen/a | Direktentladung | ΔT_TES [K] |\n|---|---|---|---|---|---|---|---|")
    for r in res["D"]:
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {r['site']} | {r['TES_MWh']:.0f} | {r['TES_cycles']:.1f} | {r['TES_direct_share']:.2f} | {r['TES_dT_K']:.1f} |")
    L.append("\n## 5  Mechanismus: größte Betriebskostenzeilen (Top 5, Δ = TES-Auslegung − gleiche WP ohne TES, k€/a)\n")
    L.append("| Netz | HK | WP | Standort | 1 | 2 | 3 | 4 | 5 | Σ Betrieb |\n|---|---|---|---|---|---|---|---|---|---|")
    for r in res["M"]:
        cells = " | ".join(f"{r[f'rank{i}_row']} {k(r[f'rank{i}_dEUR'])}" for i in range(1, 6))
        L.append(f"| {r['network']} | {r['HK']} | {r['WP_MW']} | {r['site']} | {cells} | {k(r['dOpex_sum_EUR'])} |")
    L.append("\n## 6  Break-even-Tankpreis (Stufe 1, eine Größe) und Preisproben\n")
    L.append("Break-even α*: Tankpreis in €/m³ (α·V + β·N), bei dem S_T = 0 wird, Anbindung wie gerechnet. **Preisproben sind keine Modellergebnisse:** (a) Tank nach degressiver Kurve statt α·V+β·N "
             "(Betrieb unverändert → exakt); (b) zusätzlich Anbindung auf die Spitzenleistung des Laufs statt 146 MW bzw. 3,5 MW (Einschluss, nicht neu gelöst).\n")
    L.append("| Netz | HK | Standort | WP-Basis | S_T Modell | α Modell [€/m³] | α degr. äquiv. [€/m³] | **α\\* Break-even [€/m³]** | S_T Probe (a) | S_T Probe (a+b) | P bepreist / Spitze [MW] |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res["P"]:
        L.append(f"| {r['network']} | {r['HK']} | {r['site']} | {r['base_WP_MW']} | {iv_k(r['S_T_model_lo'], r['S_T_model_hi'])} | {r['alpha_model_EUR_m3']:.0f} | {r['alpha_degressive_equiv_EUR_m3']:.0f} | "
                 f"[{r['breakeven_alpha_lo_EUR_m3']:.0f}; {r['breakeven_alpha_hi_EUR_m3']:.0f}] | {iv_k(r['S_T_probe_a_lo'], r['S_T_probe_a_hi'])} | {iv_k(r['S_T_probe_ab_lo'], r['S_T_probe_ab_hi'])} | {r['P_priced_MW']:.1f} / {r['P_peak_run_MW']:.1f} |")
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
    print("selftest ok")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    selftest()
    res = evaluate()
    for name, key in (("t1_saving_S.csv", "S"), ("t2_interaction_IS.csv", "I"), ("t3_storage_value_split.csv", "V"), ("t4_discharge_mode.csv", "D"),
                      ("t5_mechanism_top5.csv", "M"), ("t6_breakeven_pricing_probes.csv", "P")):
        write_csv(name, res[key])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tables.md").write_text(markdown(res), encoding="utf-8")
    bad = [r for r in res["V"] if r["recon_ok"] is False]
    print(f"tables written to {OUT}; reconciliation deviations: {len(bad)}")
    for r in bad:
        print("  ABWEICHUNG", r["network"], r["HK"], r["site"], r["base_WP_MW"], r["recon_note"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
