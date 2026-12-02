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

Gate: every v13 run used must carry balance_status == ok (R(t) closed), otherwise the evaluation stops.
usage: python scripts/paper_2/v13_eval.py     (tests: tests/v12/test_v13_eval.py)
"""
from __future__ import annotations

import csv
import math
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
