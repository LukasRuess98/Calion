"""v15 Teil D evaluation (author order 2026-12-11, NO SOLVER): Memmingen end table like Stadtbach, Stadtbach against Memmingen, mechanism by cost rows,
result of Teil A2 (hub mechanism, mask point, 100 MW point) as its own table.

Reads docs/paper_2/agent_reports/v14/runs_v14.csv (Stadtbach AND Memmingen rows; the queue writes both there) and the runs' own result files, uses the
functions of v14_eval.py with the network switched (NET, HPW = heat-pump MW of the HP points, E_TES = tank MWh): the split of the storage value
S_T = B - A_tank - A_conn, variant (ii) (connection priced at the really used peak), break-even tank price, I_S, hub against source are therefore computed
exactly as for Stadtbach. Writes into docs/paper_2/agent_reports/v15/tables/:

  endtabelle_mm.md / .csv          E1 (variant ii, split, break-even), E2 variant (i) as run, E3 key figures, E4 I_S at hub and source, E5 hub against source
  t2_interaction_IS_mm.csv         E4 as csv
  standort_vergleich_mm.csv        E5 as csv
  sb_gegen_mm.md / .csv            storage value per MWh capacity, Stadtbach against Memmingen (comparable points)
  kostenzeilen.md / .csv           WHAT the storage changes: cost rows ref -> storage point for every solved storage point of both networks
                                   (the rows add up exactly to the objective difference: the cost columns of the runs sum to UB_EUR)
  teil_a2_ergebnis.md              Teil A2 as its own table: hub mechanism WP0 (cost rows), mask against preheat, 100 MW against 50 MW

Rules: Memmingen points carry wrg_unit_unconfirmed = air_source (WP>0) / no_hp (WP0): the air heat pump uses no WRG series (v15 F2); points not solved
yet appear as "ausstehend" and are filled in by re-running this script.

usage: python scripts/paper_2/v15_eval.py        (tests: tests/v12/test_v15_eval.py)
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v12_eval as ev  # noqa: E402
import v14_eval as e14  # noqa: E402
from v12_eval import Iv, iv_k, k  # noqa: E402

ROOT = ev.ROOT
OUT = ROOT / "docs" / "paper_2" / "agent_reports" / "v15" / "tables"
SB_PLANNED = list(e14.PLANNED)
CFG = {"SB": {"NET": "SB", "HPW": 8, "E_TES": 146, "PLANNED": SB_PLANNED, "conn": 50.0, "name": "Stadtbach"},
       "MM": {"NET": "MM", "HPW": 1, "E_TES": 14, "conn": 4.8, "name": "Memmingen",
              "PLANNED": [(hk, s, w) for hk in ("HK0", "HK2") for s in ("hub", "source") for w in (0, 1)]}}
_WRG_SB = e14.wrg_flag


def _wrg_mm(runs: dict, rid: str, wp: int) -> str:
    """Memmingen: the air heat pump has no waste-heat series, so the WRG1Q unit question does not apply."""
    if rid in runs and runs[rid].get("wrg_unit_unconfirmed"):
        return runs[rid]["wrg_unit_unconfirmed"]
    return "no_hp" if not wp else "air_source"


def use(net: str) -> dict:
    """Switch v14_eval to one network (module state: NET, HPW, E_TES, PLANNED, OUT, flag rule)."""
    c = CFG[net]
    e14.NET, e14.HPW, e14.E_TES, e14.PLANNED = c["NET"], c["HPW"], c["E_TES"], c["PLANNED"]
    e14.wrg_flag = _wrg_mm if net == "MM" else _WRG_SB
    e14.OUT = OUT
    return c


def evaluate(net: str) -> dict:
    c = use(net)
    runs = e14.load_v14()
    bad = e14.balance_gate(runs)
    rows = e14.storage_rows(runs)
    return {"cfg": c, "runs": runs, "bad": bad, "rows": rows, "isr": e14.interaction_rows(runs, rows), "sr": e14.site_rows(runs, rows)}


# ───────────────────────────── cost rows (mechanism) ─────────────────────────────
GROUPS = [("Brennstoff", ("Fuel_cost_EUR",)), ("CO₂", ("CO2_cost_EUR",)), ("Netzbezug", ("Grid_energy_cost_EUR",)),
          ("Stromerlös (Erlös negativ)", ("Grid_sell_revenue_EUR",)), ("Leistungspreis", ("Demand_charge_cost_EUR",)),
          ("Betrieb variabel (O&M)", ("OM_variable_cost_EUR",)), ("Betrieb fix (O&M)", ("OM_fixed_cost_EUR",)),
          ("Investition (Tank, Anschluss, Wärmepumpe; annuitätisch)", ("Capex_cost_EUR", "Activation_cost_EUR")),
          ("Zyklenstrafe", ("Storage_cycling_cost_EUR",)), ("Anfahren", ("Startup_cost_EUR",)), ("Dump", ("Dump_cost_EUR",))]


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def cost_delta(ref: dict, t: dict) -> dict:
    """Saving by row (ref - storage, positive = the storage saves this row), k EUR; the rows add up to UB_ref - UB_T exactly."""
    out, used = {}, set()
    for label, cols in GROUPS:
        out[label] = sum(_f(ref["cost_" + c]) - _f(t["cost_" + c]) for c in cols) / 1e3
        used.update("cost_" + c for c in cols)
    rest = [c for c in ref if c.startswith("cost_") and c not in used]
    out["übrige Zeilen"] = sum(_f(ref[c]) - _f(t[c]) for c in rest) / 1e3
    out["Summe = UB_ref − UB_Speicher"] = sum(v for kk, v in out.items())
    out["_check"] = (_f(ref["UB_EUR"]) - _f(t["UB_EUR"])) / 1e3
    return out


def cost_rows(res: dict) -> list[dict]:
    """One column per solved storage point (ref = same design without storage)."""
    c, runs, out = res["cfg"], res["runs"], []
    for (hk, site, wp) in c["PLANNED"]:
        if site == "source" and wp == 0:
            continue                                   # analytic corner, no run
        use(c["NET"])
        tid, rid = e14.pid(hk, wp, site), e14.pid(hk, wp)
        if tid not in runs or rid not in runs:
            out.append({"net": c["NET"], "point": tid, "status": "ausstehend"})
            continue
        d = cost_delta(runs[rid], runs[tid])
        out.append({"net": c["NET"], "point": tid, "status": "ok", **d})
    return out


# ───────────────────────────── Stadtbach against Memmingen ─────────────────────────────
def per_mwh(r: dict) -> dict:
    E = r["E_MWh"]
    return {"S_T_lo": r["S_T_lo"] / E, "S_T_hi": r["S_T_hi"] / E, "B_lo": r["B_lo"] / E, "B_hi": r["B_hi"] / E,
            "A_tank": r["A_tank_EUR"] / E, "A_conn": r["A_conn_EUR"] / E, "P_used": r["P_used_MW"], "C_rate_used": r["P_used_MW"] / E,
            "cap": r["cap_asrun_MW"], "C_rate_cap": r["cap_asrun_MW"] / E, "S_T_pct_TAC_lo": 100 * r["S_T_lo"] / r["TAC_ref_hi"],
            "S_T_pct_TAC_hi": 100 * r["S_T_hi"] / r["TAC_ref_lo"], "E": E, "h_at_cap": r["h_at_cap"], "cycles": r["cycles_per_a"],
            "TAC_ref_M": 0.5 * (r["TAC_ref_lo"] + r["TAC_ref_hi"]) / 1e6}


def compare_rows(sb: dict, mm: dict) -> list[dict]:
    """Comparable points: same HK, same site, with / without heat pump (SB WP8 <-> MM WP1; WP0 <-> WP0)."""
    S = {(r["HK"], r["site"], r["WP_MW"]): r for r in sb["rows"]}
    M = {(r["HK"], r["site"], r["WP_MW"]): r for r in mm["rows"]}
    out = []
    for hk in ("HK0", "HK2"):
        for site in ("hub", "source"):
            for wp_label, ws, wm in (("ohne Wärmepumpe (WP0)", 0, 0), ("mit Wärmepumpe (SB 8 MW / MM 1 MW)", 8, 1)):
                s, m = S.get((hk, site, ws)), M.get((hk, site, wm))
                row = {"HK": hk, "site": site, "WP": wp_label}
                for tag, r in (("SB", s), ("MM", m)):
                    if r is None or r["status"] == "ausstehend":
                        row[tag + "_status"] = "ausstehend"
                        continue
                    row[tag + "_status"] = r["status"]
                    row.update({f"{tag}_{kk}": v for kk, v in per_mwh(r).items()})
                out.append(row)
    return out


# ───────────────────────────── markdown ─────────────────────────────
def markdown_endtabelle_mm(res: dict) -> str:
    rows, isr, sr = res["rows"], res["isr"], res["sr"]
    use("MM")
    L = ["# Endtabelle Memmingen (v15, Teil D) — Speicherwert, Aufteilung, Interaktion\n",
         "Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver) aus `runs_v14.csv`, mit denselben Formeln wie die Stadtbach-Endtabelle (`v14_eval.py`). "
         "Alle Werte k€/a als Intervall aus den zertifizierten Schranken, sofern nicht anders angegeben; **S_T = TAC_ref − TAC_T**, Referenz = gleiches Design ohne Speicher "
         "(gleiche Wärmepumpe, gleiche HK). **B = S_T + A_tank + A_conn**. Variante (ii) führt: Anschluss bepreist mit der tatsächlich genutzten Höchstleistung max(Q_lade + Q_entlade).\n",
         "**Memmingen-Besonderheiten (v15):** Speicher 14 MWh, **Anschluss fest 4,8 MW** für jeden Speicherpunkt (Hub und Quelle); Wärmepumpe 1 MW **Luft-Wasser** "
         "(COP nach Ruhnau et al. 2019, extrapoliert, keine Abwärmequelle, kein `wrg_unit_unconfirmed`-Thema: Kennzeichen `air_source`); neue Eingangsdatei mit gefüllten Lücken "
         "(Bericht Teil B), V_22/V_15 zu 19,1 % der Jahreswärme hochgerechnet. Methode: Weg A (Quellpunkte Weg AB), Toleranz 0,20 %. "
         "**Nicht vergleichbar mit Memmingen-Ergebnissen aus v12–v14** (anderes Modell).\n",
         e14.head_status(rows, isr) + "\n"]
    if res["bad"]:
        L.append(f"**Bilanz-Gate verletzt (balance_status ≠ ok):** {', '.join(res['bad'])}\n")
    L.append("## E1  Hauptvariante (ii): Speicherwert aufgeteilt in Betrieb, Tank und Anschluss\n")
    L.append("| HK | Standort | WP | Kennzeichen | Status | **Betrieb B** | Tank A_tank | Anschluss A_conn | **S_T (ii)** | Urteil | **S_T ohne Strafe (Punkt)** | Strafe | Break-even Tankpreis [€/m³] | angesetzt [€/m³] | imprecise |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] == "ausstehend":
            L.append(f"| {r['HK']} | {e14.storage_label(r)} | {r['WP_MW']} | {r['wrg_unit_unconfirmed']} | **ausstehend** ({r['pending']}) | – | – | – | – | – | – | – | – | – | – |")
            continue
        L.append(f"| {r['HK']} | {e14.storage_label(r)} | {r['WP_MW']} | {r['wrg_unit_unconfirmed']} | {r['status']} | {iv_k(r['B_lo'], r['B_hi'])} | {k(r['A_tank_EUR'])} | {k(r['A_conn_EUR'])} | "
                 f"**{iv_k(r['S_T_lo'], r['S_T_hi'])}** | {r['verdict']} | {k(r['S_T_pt_without_penalty_EUR'])} | {k(r['Strafe_EUR'])} | "
                 f"{'n/a (Ecke)' if r['corner'] else e14.iv_d(r['breakeven_lo'], r['breakeven_hi'])} | {e14.m(r['tank_EUR_per_m3'], 0)} | {'ja' if r['imprecise'] else ''} |")
    L.append("\n## E2  Variante (i) wie gerechnet neben (ii)\n")
    L.append("| HK | Standort | WP | Anschluss als gerechnet [MW] | genutzte Spitze [MW] | h am Limit | A_conn (i) | A_conn (ii) | S_T (i) wie gerechnet | **S_T (ii)** |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] == "ausstehend":
            L.append(f"| {r['HK']} | {e14.storage_label(r)} | {r['WP_MW']} | – | – | – | – | – | – | **ausstehend** ({r['pending']}) |")
            continue
        L.append(f"| {r['HK']} | {e14.storage_label(r)} | {r['WP_MW']} | {r['cap_asrun_MW']:.1f} | {r['P_used_MW']:.2f} | {'' if r['h_at_cap'] is None else r['h_at_cap']} | "
                 f"{k(r['A_conn_asrun_EUR'])} | {k(r['A_conn_EUR'])} | {iv_k(r['S_T_i_lo'], r['S_T_i_hi'])} | **{iv_k(r['S_T_lo'], r['S_T_hi'])}** |")
    L.append("\n## E3  Kennzahlen je Speicherpunkt (Hauptvariante ii)\n")
    L.append("Hinweis: „Direktanteil“ ist die Kennzahl der Läufe (`TES_direct_share`); sie ist am Hub nicht der Anteil der Entladung ohne Nachheizung (Fehler der Kennzahl, siehe Bericht Teil A, A2). "
             "Nicht als Mechanismusaussage lesen.\n")
    L.append("| HK | Standort | WP | V [m³] | ΔT_TES [K] | B/MWh Kap. [€/(MWh·a)] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | Direktanteil (Kennzahl) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        if r["status"] == "ausstehend":
            continue
        qd = r["discharged_MWh"]
        direct = "n/a" if r["direct_share"] is None else "%.2f" % r["direct_share"]
        L.append(f"| {r['HK']} | {e14.storage_label(r)} | {r['WP_MW']} | {e14.m(r['V_m3'], 0)} | {r['dT_K']:.2f} | {'n/a (Ecke)' if r['corner'] else e14.iv_d(r['B_lo'] / r['E_MWh'], r['B_hi'] / r['E_MWh'])} | "
                 f"{'n/a' if not qd else e14.iv_d(r['B_lo'] / qd, r['B_hi'] / qd, 1)} | {'n/a' if qd is None else e14.m(qd, 0)} | {'n/a' if r['cycles_per_a'] is None else e14.m(r['cycles_per_a'])} | {direct} |")
    L.append("\n## E4  Interaktionsterm I_S = S_WT − S_W − S_T (WP × Speicher), Hub und Quelle\n")
    L.append("I_S > 0: Komplemente, < 0: Substitute. Alle Speicherpunkte tragen denselben Anschluss (4,8 MW); dann heben sich Tank- und Anschlussannuität auf, I_S ist von der Preisvariante unabhängig. "
             "An der Quelle ist der WP0-Punkt die **analytische Ecke** (Tank ohne Wärmepumpe nicht ladbar): I_S ist dort **strukturell**.\n")
    L.append("| HK | Standort | Kennzeichen | Anschluss T / WT [MW] | **I_S (gleicher Anschluss)** | Urteil | je Punkt bepreist (ii) [Info] | ΔI_S | S_W | S_T (WP0) | S_WT | imprecise |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in isr:
        if r["status"] == "ausstehend":
            L.append(f"| {r['HK']} | {'Quelle' if r['site'] == 'source' else 'Hub'} | {r['wrg_unit_unconfirmed']} | – | **ausstehend** ({r['pending']}) | – | – | – | – | – | – | – |")
            continue
        L.append(f"| {r['HK']} | {'Quelle' if r['site'] == 'source' else 'Hub'} | {r['wrg_unit_unconfirmed']} | {r['cap_T_MW']:.1f} / {r['cap_WT_MW']:.1f} | **{iv_k(r['I_S_lo'], r['I_S_hi'])}** | "
                 f"**{r['verdict']}** | {iv_k(r['I_S_priced_ii_lo'], r['I_S_priced_ii_hi'])} | {k(r['dI_S_ii_EUR'])} | "
                 f"{iv_k(r['S_W_lo'], r['S_W_hi'])} | {iv_k(r['S_T_lo'], r['S_T_hi'])} | {iv_k(r['S_WT_lo'], r['S_WT_hi'])} | {'ja' if r['imprecise'] else ''} |")
    L.append("\n## E5  Hub gegen Quelle bei WP = 1 MW und gleichem Anschluss (4,8 MW)\n")
    L.append("Überlappen die Intervalle von S_T(Hub) und S_T(Quelle), gilt „nicht getrennt“; die letzte Spalte ist die schärfere Differenz S_T(Hub) − S_T(Quelle).\n")
    L.append("| HK | Kennzeichen | S_T Hub (ii) | S_T Quelle (ii) | Spitze Hub / Quelle [MW] | Intervalle überlappen | S_T(Hub) − S_T(Quelle) | Urteil | TAC Hub − TAC Quelle | imprecise |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in sr:
        if r["status"] == "ausstehend":
            L.append(f"| {r['HK']} | {r['wrg_unit_unconfirmed']} | **ausstehend** ({r['pending']}) | – | – | – | – | – | – | – |")
            continue
        L.append(f"| {r['HK']} | {r['wrg_unit_unconfirmed']} | {iv_k(r['S_T_hub_lo'], r['S_T_hub_hi'])} | {iv_k(r['S_T_source_lo'], r['S_T_source_hi'])} | {r['P_used_hub_MW']:.2f} / {r['P_used_source_MW']:.2f} | "
                 f"{'ja' if r['overlap'] else 'nein'} | {iv_k(r['diff_lo'], r['diff_hi'])} | **{r['diff_verdict']}** | {iv_k(r['TAC_hub_minus_source_lo'], r['TAC_hub_minus_source_hi'])} | {'ja' if r['imprecise'] else ''} |")
    return "\n".join(L) + "\n"


def _e(x, d=0) -> str:
    return "–" if x is None else f"{x:,.{d}f}"


def markdown_sb_gegen_mm(cmp_rows: list[dict]) -> str:
    L = ["# Stadtbach gegen Memmingen: Speicherwert je MWh Kapazität (v15, Teil D)\n",
         "Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver). Beide Netze: Variante (ii), Referenz = gleiches Design ohne Speicher. Stadtbach: 146 MWh, Anschluss 50 MW (C-Rate 0,34 1/h); "
         "Memmingen: 14 MWh, Anschluss 4,8 MW (C-Rate 0,34 1/h). Wärmepumpe: Stadtbach 8 MW mit Abwärmequelle (`wrg_unit_unconfirmed = yes`), Memmingen 1 MW Luft-Wasser (`air_source`). "
         "**Die Netze unterscheiden sich in Wärmebedarf, Erzeugern, Heizkurven, Eingangsdaten, Wärmepumpenart und Methode (Weg AB / Weg A);** der Vergleich zeigt Größenordnungen je MWh, keine Ursachen.\n",
         "| HK | Standort | Wärmepumpe | S_T SB [k€/a] | S_T MM [k€/a] | **S_T/E SB [€/(MWh·a)]** | **S_T/E MM [€/(MWh·a)]** | B/E SB | B/E MM | A_tank/E SB | A_tank/E MM | A_conn/E SB | A_conn/E MM | genutzte Spitze/E SB [1/h] | MM | S_T / TAC_ref SB [%] | MM [%] |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]

    def iv(r, tag, key, d=0, scale=1.0):
        if r.get(tag + "_status", "ausstehend") == "ausstehend":
            return "ausstehend"
        return f"[{r[f'{tag}_{key}_lo'] * scale:,.{d}f}; {r[f'{tag}_{key}_hi'] * scale:,.{d}f}]"

    def one(r, tag, key, d=0):
        return "ausstehend" if r.get(tag + "_status", "ausstehend") == "ausstehend" else _e(r[f"{tag}_{key}"], d)

    for r in cmp_rows:
        st = lambda tag: "ausstehend" if r.get(tag + "_status", "ausstehend") == "ausstehend" else f"[{r[tag + '_S_T_lo'] * r[tag + '_E'] / 1e3:,.0f}; {r[tag + '_S_T_hi'] * r[tag + '_E'] / 1e3:,.0f}]"
        L.append(f"| {r['HK']} | {'Hub' if r['site'] == 'hub' else 'Quelle'} | {r['WP']} | {st('SB')} | {st('MM')} | **{iv(r, 'SB', 'S_T', 0)}** | **{iv(r, 'MM', 'S_T', 0)}** | "
                 f"{iv(r, 'SB', 'B', 0)} | {iv(r, 'MM', 'B', 0)} | {one(r, 'SB', 'A_tank', 0)} | {one(r, 'MM', 'A_tank', 0)} | {one(r, 'SB', 'A_conn', 0)} | {one(r, 'MM', 'A_conn', 0)} | "
                 f"{one(r, 'SB', 'C_rate_used', 2)} | {one(r, 'MM', 'C_rate_used', 2)} | {iv(r, 'SB', 'S_T_pct_TAC', 2)} | {iv(r, 'MM', 'S_T_pct_TAC', 2)} |")
    return "\n".join(L) + "\n"


def markdown_kostenzeilen(blocks: list[list[dict]]) -> str:
    L = ["# Mechanismus nach Kostenzeilen: was der Speicher an Kosten verschiebt (v15, Teil D)\n",
         "Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver). Je Speicherpunkt: Ersparnis je Kostenzeile = Zeile(Referenz ohne Speicher) − Zeile(mit Speicher), **k€/a**, positiv = der Speicher spart diese Zeile. "
         "Die Zeilen summieren sich exakt zur Differenz der Zielwerte (obere Schranken, Spalte „Summe“; die Kostenspalten der Läufe summieren sich zu `UB_EUR`). "
         "Die Investitionszeile ist negativ (der Speicher kostet sie); der Speicherwert S_T der Endtabelle ist die Summe **mit** dieser Zeile, aber **nach** Abzug der im Lauf mitbezahlten Preisverschiebung der Variante (ii).\n"]
    for pts in blocks:
        done = [p for p in pts if p["status"] == "ok"]
        if not pts:
            continue
        L.append(f"## {pts[0]['net'] if pts else ''}\n")
        names = [p["point"] for p in pts]
        L.append("| Zeile | " + " | ".join(names) + " |")
        L.append("|---|" + "---|" * len(names))
        labels = [g[0] for g in GROUPS] + ["übrige Zeilen", "Summe = UB_ref − UB_Speicher"]
        for lab in labels:
            L.append(f"| {lab} | " + " | ".join("ausstehend" if p["status"] != "ok" else f"{p[lab]:,.1f}" for p in pts) + " |")
        if done:
            L.append("")
    return "\n".join(L) + "\n"


# ───────────────────────────── csv / main ─────────────────────────────
def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    flat = [{kk: (";".join(v) if isinstance(v, list) else v) for kk, v in r.items() if not isinstance(v, (Iv, dict))} for r in rows]
    keys = list(dict.fromkeys(kk for r in flat for kk in r))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(flat)


def a2_markdown(sb: dict) -> str:
    """Teil A2 as its own table: mask against preheat (value), 100 MW against 50 MW, and the hub mechanism by cost rows (WP0, 50 MW)."""
    runs = sb["runs_all"]
    L = ["# Teil A2 (v15): Hub-Mechanismus — Ergebnis in einer Tabelle\n",
         "Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver). Hub, WP0, 146 MWh, HK2 (Stadtbach). Weitere Tabellen des Mechanismus (Wärme je Erzeugerklasse, Engpassstunden, Preisquartile): `hub_mechanismus.md`.\n",
         "| Punkt | Entlademodus | Anschluss [MW] | UB [k€/a] | LB [k€/a] | Breite [%] | S_T gegen ohne Speicher (UB-Basis) [k€/a] | Zyklen/a |", "|---|---|---|---|---|---|---|---|"]
    ref = runs.get("SB-HK2-WP0-T0-none")
    for rid, mode, mw in (("SB-HK2-WP0-T146-hub", "Vorwärmung (Standard)", 50), ("SB-HK2-WP0-T146-hub-mask", "nur direkt (Maske, ≤ 92 °C)", 50),
                          ("SB-HK2-WP0-T146-hub-100MW", "Vorwärmung (Standard)", 100)):
        r = runs.get(rid)
        if not r or not ref:
            L.append(f"| {rid} | {mode} | {mw} | ausstehend | – | – | – | – |")
            continue
        ub, lb = _f(r["UB_EUR"]), _f(r["LB_EUR"])
        L.append(f"| {rid} | {mode} | {mw} | {ub / 1e3:,.1f} | {lb / 1e3:,.1f} | {_f(r['width_pct']):.3f} | {(_f(ref['UB_EUR']) - ub) / 1e3:,.1f} | {_f(r['TES_cycles']):.1f} |")
    h, m, w = runs.get("SB-HK2-WP0-T146-hub"), runs.get("SB-HK2-WP0-T146-hub-mask"), runs.get("SB-HK2-WP0-T146-hub-100MW")
    L.append("")
    if h and m:
        d = Iv(_f(m["LB_EUR"]) - _f(h["UB_EUR"]), _f(m["UB_EUR"]) - _f(h["LB_EUR"]))
        L.append(f"**Maske gegen Vorwärmung:** TAC(Maske) − TAC(Vorwärmung) liegt in [{d.lo / 1e3:,.1f}; {d.hi / 1e3:,.1f}] k€/a "
                 f"({'der Unterschied ist aufgelöst' if d.resolved else 'die 0 liegt im Intervall: kein messbarer Unterschied'}).")
    if h and w:
        d = Iv(_f(w["LB_EUR"]) - _f(h["UB_EUR"]), _f(w["UB_EUR"]) - _f(h["LB_EUR"]))
        L.append(f"**100 MW gegen 50 MW (Wert der 50-MW-Grenze):** TAC(100 MW) − TAC(50 MW) liegt in [{d.lo / 1e3:,.1f}; {d.hi / 1e3:,.1f}] k€/a "
                 f"({'aufgelöst' if d.resolved else 'die 0 liegt im Intervall'}); beide Punkte sind im Lauf mit demselben Tank und denselben Preisen bezahlt, der Anschluss des 100-MW-Punkts ist teurer.")
        inv = lambda r: _f(r["cost_Capex_cost_EUR"]) + _f(r["cost_Activation_cost_EUR"])
        dinv = inv(w) - inv(h)
        ops = Iv(d.lo - dinv, d.hi - dinv)                      # operating-cost difference 100 MW - 50 MW (TAC difference without the investment rows)
        L.append("")
        L.append(f"**Zerlegung:** Investition (Zeilen Capex und Aktivierung: Tank, Anschluss, Annuität) 50 MW {inv(h) / 1e3:,.1f}, 100 MW {inv(w) / 1e3:,.1f}, Unterschied {dinv / 1e3:+,.1f} k€/a; "
                 f"**Betriebsersparnis durch die zusätzlichen 50 MW** (Kosten ohne Investitionszeilen, 50 MW − 100 MW): [{-ops.hi / 1e3:,.1f}; {-ops.lo / 1e3:,.1f}] k€/a. "
                 f"{'Die zusätzlichen 50 MW Anschluss kosten mehr, als sie im Betrieb sparen: bei dem angesetzten Anschlusspreis wären mehr als 50 MW unwirtschaftlich (die Betriebszeile enthält die Betriebskosten fix, die mit der Investition steigen).' if -ops.hi < dinv else 'Die zusätzlichen 50 MW sparen im Betrieb mindestens so viel, wie sie kosten.' if -ops.lo > dinv else 'Betriebsersparnis und Anschlusskosten sind nicht getrennt.'}")
    L.append("")
    return "\n".join(L) + "\n"


def main() -> int:
    sb, mm = evaluate("SB"), evaluate("MM")
    cmp_rows = compare_rows(sb, mm)
    OUT.mkdir(parents=True, exist_ok=True)
    use("MM")
    (OUT / "endtabelle_mm.md").write_text(markdown_endtabelle_mm(mm), encoding="utf-8")
    write_csv("endtabelle_mm.csv", mm["rows"])
    write_csv("t2_interaction_IS_mm.csv", mm["isr"])
    write_csv("standort_vergleich_mm.csv", mm["sr"])
    (OUT / "sb_gegen_mm.md").write_text(markdown_sb_gegen_mm(cmp_rows), encoding="utf-8")
    write_csv("sb_gegen_mm.csv", cmp_rows)
    cr = [cost_rows(sb), cost_rows(mm)]
    (OUT / "kostenzeilen.md").write_text(markdown_kostenzeilen(cr), encoding="utf-8")
    write_csv("kostenzeilen.csv", [r for blk in cr for r in blk])
    with open(e14.CSV14, newline="", encoding="utf-8") as fh:
        allruns = {r["scenario_id"]: r for r in csv.DictReader(fh)}
    sb["runs_all"] = allruns
    (OUT / "teil_a2_ergebnis.md").write_text(a2_markdown(sb), encoding="utf-8")
    use("SB")
    solved = [r for r in mm["rows"] if r["status"] != "ausstehend"]
    badr = [r["id"] for r in mm["rows"] if r.get("recon_dev_EUR") is not None and abs(r["recon_dev_EUR"]) >= 1.0]
    print(f"v15 tables -> {OUT}; MM runs {len(mm['runs'])}, storage rows solved {len(solved)}/{len(mm['rows'])}; "
          f"pending {[r['id'] for r in mm['rows'] if r['status'] == 'ausstehend']}; balance gate {mm['bad']}; reconciliation deviations {badr}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
