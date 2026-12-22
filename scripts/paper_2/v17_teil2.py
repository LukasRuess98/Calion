"""v17.2 evaluation WITHOUT solver (author answer 2026-12-22, points 6-9): pump electricity and pressure limits, charge of the hub store from network water valued with the
real spread, evidence items. Reads finished result files only (dispatch_hourly.csv, pipe_state_hourly.parquet, full_solution_dump.json, geometry.csv), runs_v14.csv.

  6  per T0 run of DHN-A (measured, lowered supply, 40 degC and 35 degC return, WP0) and DHN-B (both levels): pump electricity [MWh/a] (pipes, transfer stations), its cost
     [kEUR/a] split into energy price and power price, hours with a binding pressure limit; the same quantities for the runs of Teil B (B1/B2/B4/B5 against their base
     points) and the effect of the transport capacity WITH and WITHOUT the change of the pump cost
  7  charge of the hub store from network water (DHN-A hub base points, WP0): the energy the charge exceeds the plants at the hub node (lower bound, v17 0.4) valued with
     the spread the network water really has in that hour (supply of the hour - reference return - 2 delta) instead of dT_TES; MWh/a less the store could have charged,
     and a range for the share of the operating value B that depends on it (stated assumptions)
  8  evidence items that need the result files (ground temperature of the pipe losses, consumer minimum temperature, effective h/d, DHN-B efficiencies)

Cost attribution (ex post, no re-optimisation): the model's electricity balance is  P_buy + generation = demand (incl. pump) + P_sell  (constraint_builder.py:31). In an hour with
P_buy = 0 one more MWh of pump load is one MWh less P_sell: price = sell price = max(day-ahead price, 0) (cost_calculator.py:57-63, no sell_* key in the configs, so spread/haircut/fee = 0, floor 0);
in an hour with P_buy > 0 it is one more MWh bought: day-ahead price + grid cost 61.6 EUR/MWh (cost_calculator.py:46-50, config grid.gridcost_eur_mwh). Power price: peak of P_buy with minus
without the pump load (never negative) x demand_charge_eur_per_mw_y 127,240 EUR/MW/a. An upper-level attribution, not a re-solve.

usage: python scripts/paper_2/v17_teil2.py [--only pumps,lines,charge,evidence]          (tests: tests/v12/test_v17_teil2.py)
Writes docs/paper_2/agent_reports/v17/tables/v17_2_*.csv / .md
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v17_eval as E  # noqa: E402
from v12_eval import Iv  # noqa: E402

ROOT = E.ROOT
OUT = E.OUT
GRID_COST = 61.6                    # EUR/MWh, Stadtbach_topo.yaml:885 and Memmingen_P2_base.yaml:620
DEMAND_CHARGE = 127240.0            # EUR/MW/a, Stadtbach_topo.yaml:890 and Memmingen_P2_base.yaml:624
DP_STATION = {"SB": 0.7, "MM": 0.6}      # bar, delta_p_min_consumer_bar per network (Stadtbach_topo.yaml:141, Memmingen_P2_base.yaml:75; thermal_node.py:469, :750)
NL = chr(10)
CFG = {"SB": ROOT / "configs" / "paper_2" / "Stadtbach_topo.yaml", "MM": ROOT / "configs" / "paper_2" / "Memmingen_P2_base.yaml"}

T0_SB = ("SB-HK0-WP0-T0-none", "SB-HK2-WP0-T0-none", "SB-HK2RL40-WP0-T0-none", "SB-HK2RL35-WP0-T0-none")
T0_MM = ("MM-HK0-WP0-T0-none", "MM-HK2-WP0-T0-none")
# Teil B: (label, base run, widened run)
TEIL_B = (("B1 measured, no store", "SB-HK0-WP0-T0-none", "SB-HK0-WP0-T0-none-FL"),
          ("B2 lowered supply, no store", "SB-HK2-WP0-T0-none", "SB-HK2-WP0-T0-none-FL"),
          ("B4 lowered supply, HP 8 MW, no store", "SB-HK2-WP8-T0-none", "SB-HK2-WP8-T0-none-FL"),
          ("B5 lowered supply, hub 146 MWh", "SB-HK2-WP0-T146-hub", "SB-HK2-WP0-T146-hub-FL"))


def net_of(rid: str) -> str:
    return "MM" if rid.startswith("MM") else "SB"


def lower(d: dict) -> dict:
    return {k.lower(): v for k, v in d.items()}


def setpoints(net: str) -> dict:
    """node -> pressure setpoint [bar] from the topology config (producer head cap = 2 x setpoint, network_manager.py:2288; default 10 bar)."""
    cfg = yaml.safe_load(open(CFG[net], encoding="utf-8"))
    nodes = (cfg.get("network") or {}).get("nodes") or cfg.get("nodes") or {}
    return {n: float(((v or {}).get("pressure") or {}).get("setpoint_bar", 10.0)) for n, v in nodes.items()}


# ───────────────────────────── 6: pump electricity and pressure limits ─────────────────────────────
def marginal_price(h: pd.DataFrame) -> np.ndarray:
    """EUR/MWh of one more MWh of electric load in each hour (see module doc)."""
    price = h["lambda_buy_eur_MWh"].to_numpy(dtype=float)          # the day-ahead series (sell and buy price are derived from it)
    buying = h["P_buy_MW"].to_numpy(dtype=float) > 1e-6
    return np.where(buying, price + GRID_COST, np.maximum(price, 0.0))


def pump_series(vars_: dict, h: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """(producer pump load per hour, transfer-station pump load per hour) [MW] from the dump (the model's own aggregated variables)."""
    n = len(h)
    prod, stat = np.zeros(n), np.zeros(n)
    for k, v in vars_.items():
        kl = k.lower()
        if kl.startswith("producer_") and kl.endswith("_p_pump"):
            prod += np.array([v[str(i + 1)] for i in range(n)])
        elif kl.startswith("station_") and kl.endswith("_p_pump"):
            stat += np.array([v[str(i + 1)] for i in range(n)])
    return prod, stat


def pressure_binding(vars_: dict, net: str, n: int) -> dict:
    """Hours with a binding pressure limit from the node pressure variables of the dump.
    station: P_supply - P_return >= delta_p_min_consumer_bar (SB 0.7, MM 0.6) at every consumer node (thermal_node.py:750; slack priced, Pressure_slack_cost);
    head: P_supply - P_return <= 2 x setpoint at every producer node (network_manager.py:2288)."""
    sp = setpoints(net)
    lv = lower(vars_)
    cons = sorted({k[len("station_"):-len("_p_pump")] for k in lv if k.startswith("station_") and k.endswith("_p_pump")})
    prods = sorted({k[len("producer_"):-len("_p_pump")] for k in lv if k.startswith("producer_") and k.endswith("_p_pump")})

    def diff(node: str) -> np.ndarray | None:
        a, b = lv.get(f"{node}_pressure_supply"), lv.get(f"{node}_pressure_return")
        if a is None or b is None:
            return None
        return np.array([a[str(i + 1)] - b[str(i + 1)] for i in range(n)])
    st_h, st_any = {}, np.zeros(n, dtype=bool)
    st_min = None
    for c in cons:
        d = diff(c)
        if d is None:
            continue
        bind = d <= DP_STATION[net] + 1e-3
        st_h[c] = int(bind.sum())
        st_any |= bind
        st_min = d.min() if st_min is None else min(st_min, d.min())
    hd_h, hd_any = {}, np.zeros(n, dtype=bool)
    for p in prods:
        d = diff(p)
        if d is None:
            continue
        cap = 2.0 * sp.get(p, 10.0)
        bind = d >= cap - 1e-3
        hd_h[p] = int(bind.sum())
        hd_any |= bind
    return {"station_nodes": len(st_h), "station_min_diff_bar": st_min, "station_bind_h_max": max(st_h.values(), default=0),
            "station_bind_nodes_ge1h": sum(1 for v in st_h.values() if v > 0), "station_bind_h_any": int(st_any.sum()),
            "head_nodes": len(hd_h), "head_bind_h_max": max(hd_h.values(), default=0), "head_bind_h_any": int(hd_any.sum()),
            "head_bind_by_node": {k: v for k, v in hd_h.items() if v > 0}}


def pump_row(runs: dict, rid: str, with_pressure: bool = True) -> dict | None:
    r = runs.get(rid)
    if not E.usable(r):
        return None
    d = E.run_dir(r)
    f = d / "full_solution_dump.json"
    if not f.exists():
        return None
    h = pd.read_csv(d / "dispatch_hourly.csv")
    n = len(h)
    vars_ = json.load(open(f, encoding="utf-8"))["vars"]
    prod, stat = pump_series(vars_, h)
    tot = prod + stat
    price = marginal_price(h)
    e_cost = float((tot * price).sum())
    pbuy = h["P_buy_MW"].to_numpy(dtype=float)
    peak_with, peak_wo = float(pbuy.max()), float(np.clip(pbuy - tot, 0, None).max())
    t = E.ev.tac_of(r)
    row = {"run": rid, "Netz": E.NET_LABEL[net_of(rid)], "Status": r["point_status"], "TAC_lo_kEUR": t.lb / 1e3, "TAC_hi_kEUR": t.ub / 1e3,
           "Pumpe_Leitungen_MWh_a": float(prod.sum()), "Pumpe_Stationen_MWh_a": float(stat.sum()), "Pumpe_gesamt_MWh_a": float(tot.sum()),
           "Pumpe_Spitze_MW": float(tot.max()), "Pumpe_Anteil_Jahreswaerme_pct": 100 * float(tot.sum()) / float(h["Q_demand_total_MW"].sum()),
           "Energiepreis_Kosten_kEUR_a": e_cost / 1e3, "mittlerer_Preis_EUR_MWh": e_cost / float(tot.sum()) if tot.sum() > 0 else None,
           "Netzbezug_Spitze_MW": peak_with, "Spitze_ohne_Pumpe_MW": peak_wo,
           "Leistungspreis_Kosten_kEUR_a": (peak_with - peak_wo) * DEMAND_CHARGE / 1e3,
           "Pumpkosten_gesamt_kEUR_a": e_cost / 1e3 + (peak_with - peak_wo) * DEMAND_CHARGE / 1e3,
           "Druck_Schlupfkosten_EUR": E.f_(r.get("cost_Pressure_slack_cost_EUR")), "Druck_Reg_Kosten_EUR": E.f_(r.get("cost_Pressure_reg_cost_EUR"))}
    if with_pressure:
        pb = pressure_binding(vars_, net_of(rid), n)
        row.update({"Stationsdruck_min_bar": pb["station_min_diff_bar"], "Station_bindend_h_max_je_Knoten": pb["station_bind_h_max"],
                    "Station_bindend_Knoten_ab_1h": pb["station_bind_nodes_ge1h"], "Station_bindend_h_irgendein_Knoten": pb["station_bind_h_any"],
                    "Erzeugerhub_bindend_h_max": pb["head_bind_h_max"], "Erzeugerhub_bindend_h_irgendein": pb["head_bind_h_any"],
                    "Erzeugerhub_bindend_Knoten": ", ".join(f"{k} {v}" for k, v in pb["head_bind_by_node"].items()) or "–"})
    return row


def teil_b_rows(rows: dict) -> list[dict]:
    """Effect of the transport capacity per pair (base against widened): TAC difference with and without the change of the pump cost [kEUR/a], positive = widening saves."""
    out = []
    for label, base, fl in TEIL_B:
        a, b = rows.get(base), rows.get(fl)
        if not (a and b):
            out.append({"Paar": label, "Status": "fehlt: " + ", ".join(x for x, y in ((base, a), (fl, b)) if not y)})
            continue
        d_tac = Iv(a["TAC_lo_kEUR"] - b["TAC_hi_kEUR"], a["TAC_hi_kEUR"] - b["TAC_lo_kEUR"])
        d_pump = a["Pumpkosten_gesamt_kEUR_a"] - b["Pumpkosten_gesamt_kEUR_a"]
        d_mwh = a["Pumpe_gesamt_MWh_a"] - b["Pumpe_gesamt_MWh_a"]
        ex = d_tac.shift(-d_pump)
        out.append({"Paar": label, "Status": "ok", "TAC_Differenz_lo_kEUR": d_tac.lo, "TAC_Differenz_hi_kEUR": d_tac.hi, "aufgeloest": d_tac.resolved,
                    "Pumpkosten_Basis_kEUR": a["Pumpkosten_gesamt_kEUR_a"], "Pumpkosten_weit_kEUR": b["Pumpkosten_gesamt_kEUR_a"], "Aenderung_Pumpkosten_kEUR": -d_pump,
                    "Aenderung_Pumpe_MWh": -d_mwh, "Effekt_ohne_Pumpkostenaenderung_lo_kEUR": ex.lo, "Effekt_ohne_Pumpkostenaenderung_hi_kEUR": ex.hi,
                    "Effekt_ohne_aufgeloest": ex.resolved,
                    "Basis_Erzeugerhub_bindend_h": a.get("Erzeugerhub_bindend_h_irgendein"), "weit_Erzeugerhub_bindend_h": b.get("Erzeugerhub_bindend_h_irgendein"),
                    "Basis_Station_bindend_h": a.get("Station_bindend_h_irgendein_Knoten"), "weit_Station_bindend_h": b.get("Station_bindend_h_irgendein_Knoten")})
    return out


FEED = {"ava_to_ost": "WI", "bmhkw_to_ost": "BCHP", "gtost_to_ost": "GT"}      # repo pipe ids of the three feed lines -> pseudonyms


def line_rows(runs: dict) -> list[dict]:
    """Hours at >= 99 % of the mass-flow limit per feed line and the annual network loss for every run of Teil B (v17.2 point 3: a line with >= 50 h in B2 is reported
    to Lukas, who decides on a rerun with factor 2.73)."""
    out = []
    for label, base, fl in TEIL_B:
        for rid in (base, fl):
            r = runs.get(rid)
            if not E.usable(r):
                continue
            d = E.run_dir(r)
            pipes = pd.read_csv(d / "pipes.csv").set_index("pipe_id")
            st = pd.read_parquet(d / "pipe_state_hourly.parquet")
            h = pd.read_csv(d / "dispatch_hourly.csv")
            row = {"Paar": label, "run": rid, "Status": r["point_status"]}
            anyh = None
            for pid, name in FEED.items():
                m = st[st.pipe_id == pid]["m_dot_kg_s"].abs().to_numpy()
                lim = float(pipes.loc[pid, "m_dot_max_kg_s"])
                sat = m >= 0.99 * lim
                row[name + "_h_ab_99pct"] = int(sat.sum())
                row[name + "_max_Auslastung_pct"] = 100 * float(m.max()) / lim
                anyh = sat if anyh is None else (anyh | sat)
            row["irgendeine_Leitung_h"] = int(anyh.sum())
            row["Netzverluste_GWh_a"] = float(h["Q_loss_total_MW"].sum()) / 1e3
            row["Verbraucherwaerme_GWh_a"] = float(h["Q_demand_total_MW"].sum()) / 1e3
            out.append(row)
    return out


# ───────────────────────────── 7: charge from network water, ex post ─────────────────────────────
def charge_rows(runs: dict) -> list[dict]:
    """For the three hub base points (WP0): the charge that exceeds the plants at the hub node (hkw + p2h_existing, lower bound of the network-water share, v17 0.4) is valued
    with the spread of the network water in that hour, dT_h = max(T_supply(t) - T_ref - 2 delta, 0), 2 delta = 6 K (95 - T_ref - 6 = dT_TES, geometric_storage / v14 A4), instead of dT_TES.
    Factor f(t) = min(1, dT_h / dT_TES): the credited energy is overstated by 1/f; the energy the store could have charged less is  sum exc(t) (1 - f(t))."""
    rows = []
    for hk in ("HK0", "HK2", "HK2RL35"):
        rid = f"SB-{hk}-WP0-T146-hub"
        ref = f"SB-{hk}-WP0-T0-none"
        r = runs.get(rid)
        if not E.usable(r):
            continue
        d = E.run_dir(r)
        h = E.hourly(r)
        a = pd.read_csv(d / "dispatch_per_asset.csv")
        info = E.ev.tes_info(r)
        dT = float(info["dT"])
        t_ref = 95.0 - 6.0 - dT                                   # reference return of the level (dT_TES = 95 - T_ref - 6)
        qc = h["Q_storage_charge_MW"].to_numpy(dtype=float)
        loc = (a["HKW_MW"] + a["P2H_MW"]).to_numpy(dtype=float)
        exc = np.clip(qc - loc, 0, None)
        ts = h["T_supply_C"].to_numpy(dtype=float)
        dth = np.clip(ts - t_ref - 6.0, 0, None)
        f = np.minimum(1.0, dth / dT)
        less = float((exc * (1 - f)).sum())
        pv = E.point_value(runs, rid, ref, "SB")
        share = less / float(qc.sum())
        rows.append({"Stufe": E.LEVEL_LABEL[hk], "Punkt": rid, "dT_TES_K": dT, "T_ref_Ruecklauf_C": t_ref, "Lade_MWh_a": float(qc.sum()),
                     "Ladung_ueber_Ortserzeugung_MWh_a": float(exc.sum()), "Anteil_pct": 100 * float(exc.sum()) / float(qc.sum()),
                     "Vorlauf_mittel_in_diesen_Stunden_C": float((ts * exc).sum() / exc.sum()) if exc.sum() > 0 else None,
                     "Spreizung_Netzwasser_mittel_K": float((dth * exc).sum() / exc.sum()) if exc.sum() > 0 else None,
                     "Stunden_mit_Faktor_unter_1": int(((exc > 0.01) & (f < 0.999)).sum()),
                     "weniger_ladbar_MWh_a": less, "weniger_ladbar_Anteil_der_Ladung_pct": 100 * share,
                     "B_lo_kEUR": pv["B"].lo / 1e3 if pv else None, "B_hi_kEUR": pv["B"].hi / 1e3 if pv else None,
                     "B_abhaengig_von_Netzwasserladung_lo_kEUR": 0.0,
                     "B_abhaengig_von_Netzwasserladung_hi_kEUR": pv["B"].hi / 1e3 * share if pv else None,
                     "B_anteilig_mitte_kEUR": 0.5 * (pv["B"].lo + pv["B"].hi) / 1e3 * share if pv else None})
    return rows


# ───────────────────────────── 8: evidence ─────────────────────────────
def ground_temperature_fit(runs: dict) -> dict:
    """Implied ground temperature of the network losses: Q_loss(t) = a T_s + b T_r + c T_out + d with the real outdoor series; if the pipes used the outdoor temperature,
    c = -(a + b) and d = 0; if they used a constant T_g, c = 0 and T_g = -d / (a + b). Measured level (the return varies, so the fit is not degenerate)."""
    x = pd.read_excel(ROOT / "data" / "Stadtbach" / "stadtbach_acron_combined_cleaned.xlsx")
    to = x["outdoor_temp_C"].to_numpy(dtype=float)
    r = runs["SB-HK0-WP0-T0-none"]
    h = E.hourly(r)
    n = len(h)
    y = h["Q_loss_total_MW"].to_numpy(dtype=float)
    A = np.column_stack([h["T_supply_C"], h["T_return_C"], to[:n], np.ones(n)])
    c = np.linalg.lstsq(A, y, rcond=None)[0]
    A2 = A[:, [0, 1, 3]]
    c2 = np.linalg.lstsq(A2, y, rcond=None)[0]
    r2 = lambda M, k: 1 - float(((y - M @ k) ** 2).sum() / ((y - y.mean()) ** 2).sum())   # noqa: E731
    return {"run": r["scenario_id"], "coef_Ts": c[0], "coef_Tr": c[1], "coef_Tout": c[2], "const": c[3], "R2_with_Tout": r2(A, c), "R2_without_Tout": r2(A2, c2),
            "T_ground_implied_C": -c2[2] / (c2[0] + c2[1]), "expected_coef_Tout_if_outdoor": -(c[0] + c[1])}


def consumer_min_temp_rows(runs: dict) -> list[dict]:
    out = []
    for rid in ("SB-HK0-WP0-T0-none", "SB-HK2-WP0-T0-none", "SB-HK2RL40-WP0-T0-none", "SB-HK2RL35-WP0-T0-none"):
        r = runs.get(rid)
        if not E.usable(r):
            continue
        h = E.hourly(r)
        ts = h["T_supply_C"].to_numpy(dtype=float)
        tf = h["T_supply_farend_C"].to_numpy(dtype=float)
        out.append({"run": rid, "T_supply_min_C": float(ts.min()), "T_supply_farend_min_C": float(tf.min()), "h_unter_70C": int((ts < 70.0 - 1e-6).sum()),
                    "h_farend_unter_70C": int((tf < 70.0 - 1e-6).sum())})
    return out


def geometry_rows(runs: dict) -> list[dict]:
    out = []
    for rid in ("SB-HK2-WP0-T146-hub", "MM-HK0-WP0-T14-hub"):
        r = runs.get(rid)
        if not r:
            continue
        g = pd.read_csv(E.run_dir(r) / "geometry.csv")
        row = g.iloc[0]
        out.append({"run": rid, "V_m3": float(row["V_TES_m3"]), "h_m": float(row["h_TES_m"]), "r_hd": float(row["r_hd"]), "n_tanks": int(row["n_tanks"]),
                    "d_m_from_V_h": float(np.sqrt(4 * row["V_TES_m3"] / (np.pi * row["h_TES_m"]))), "h_over_d_from_V_h": float(row["h_TES_m"] / np.sqrt(4 * row["V_TES_m3"] / (np.pi * row["h_TES_m"])))})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="pumps,lines,charge,evidence")
    a = ap.parse_args()
    parts = {s.strip() for s in a.only.split(",")}
    try:                                                          # CPU 32 is the only CPU outside the solver lanes
        import psutil
        psutil.Process().cpu_affinity([32])
    except Exception:
        pass
    runs = E.load_runs()
    OUT.mkdir(parents=True, exist_ok=True)
    if "pumps" in parts:
        rows = {}
        for rid in T0_SB + T0_MM + tuple(x for _, b, f in TEIL_B for x in (b, f)):
            if rid in rows:
                continue
            print("pump", rid, flush=True)
            r = pump_row(runs, rid)
            if r:
                rows[rid] = r
        t0 = [rows[r] for r in T0_SB + T0_MM if r in rows]
        E.write_table("v17_2_pumpen_t0", t0, "v17.2 Punkt 6: Pumpenstrom, Pumpkosten und bindende Druckgrenzen je T0-Lauf (ex post, Preis der Stunde)",
                      "Pumpenkosten = Energiepreis (Verkaufspreis max(Day-ahead, 0), wenn die Stunde ohne Netzbezug ist; sonst Day-ahead + 61,6 EUR/MWh Netzentgelt) + Leistungspreis "
                      "(Spitze Netzbezug mit minus ohne Pumpe, × 127.240 EUR/MW/a). Zuordnung nach dem Lauf, keine Neurechnung. Druckgrenzen: Station = P_VL − P_RL ≥ 0,7 bar, "
                      "Erzeuger = P_VL − P_RL ≤ 2 × Sollwert (aus den Knotendruckvariablen des Laufs).")
        tb_rows = [rows[x] for _, b, f in TEIL_B for x in (b, f) if x in rows]
        E.write_table("v17_2_pumpen_teil_b", tb_rows, "v17.2 Punkt 6: Pumpenstrom und Pumpkosten in den Läufen von Teil B (Basis und geweitete Einspeiseleitungen)")
        E.write_table("v17_2_teil_b_effekt", teil_b_rows(rows), "v17.2 Punkt 6: Effekt der Transportkapazität mit und ohne Änderung der Pumpkosten [kEUR/a]",
                      "Positiv = die geweiteten Einspeiseleitungen senken die Kosten. „Effekt ohne Pumpkostenänderung“ = TAC-Differenz minus (Pumpkosten Basis − Pumpkosten weit).")
    if "lines" in parts:
        E.write_table("v17_2_linienstunden", line_rows(runs), "v17.2 Punkt 3: Stunden mit Einspeiseleitung bei >= 99 % des Massenstromlimits und Netzverluste, Läufe von Teil B",
                      "Limit = m_dot_max_kg_s der jeweiligen Leitung im Lauf (in den -FL-Läufen mit Faktor 2,5 geweitet). Eine Leitung mit >= 50 h in B2 wird gemeldet (Entscheidung über 2,73).")
    if "charge" in parts:
        E.write_table("v17_2_ladung_netzwasser", charge_rows(runs), "v17.2 Punkt 7: Ladung des Hub-Speichers aus Netzwasser, bewertet mit der tatsächlichen Spreizung (ex post, nur Auswertung)",
                      "Annahme B-Spanne: untere Grenze 0 (die fehlende Netzwasserladung wird in anderen Stunden aus den Erzeugern am Hub nachgeholt, gleicher Wert), obere Grenze = B × Anteil "
                      "(Betriebswert proportional zur geladenen Energie). Mitte = Mittelpunkt von B × Anteil.")
    if "evidence" in parts:
        res = {"ground": ground_temperature_fit(runs), "consumer_min": consumer_min_temp_rows(runs), "geometry": geometry_rows(runs)}
        (OUT / "v17_2_belege.json").write_text(json.dumps(res, indent=1, default=float), encoding="utf-8")
        E.write_table("v17_2_belege_mindesttemperatur", res["consumer_min"], "v17.2 Punkt 8: Versorgungstemperatur gegen consumer_min_temp_c = 70 °C")
        E.write_table("v17_2_belege_geometrie", res["geometry"], "v17.2 Punkt 8: wirksames h/d des Speichers")
        print(json.dumps(res["ground"], indent=1, default=float))
    print("v17.2 tables written to", OUT)


if __name__ == "__main__":
    main()
