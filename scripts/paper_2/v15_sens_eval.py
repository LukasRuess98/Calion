"""v15 (author order 2026-12-17, NO SOLVER): +-30 % sensitivity of the Memmingen hub value.

The profile-filled hours of the two consumers V_22 and V_15 (1.96 GWh of 11.74 GWh) are scaled by +30 % / -30 % (inputs_v15/mm/Import_Data_Memmingen_v15_plus30.csv /
_minus30.csv; annual heat 12.33 / 11.15 GWh). Per heat curve, the two points WP0-T0 (reference without store) and WP0-T14-hub (14 MWh, 4.8 MW) were solved for each
variant (run ids <base id>-plus30 / -minus30, queue `--release stage7`). The storage value S_T at the hub is evaluated with exactly the formulas of the end table
(variant (ii), certified bounds), once per variant, and set against the base value.

usage: python scripts/paper_2/v15_sens_eval.py        (tests: tests/v12/test_v15_sens_eval.py)
Writes docs/paper_2/agent_reports/v15/tables/mm_sens30.md and mm_sens30.csv.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v12_eval as ev  # noqa: E402
import v14_eval as e14  # noqa: E402
import v15_eval as v15  # noqa: E402

ROOT = v15.ROOT
OUT = v15.OUT
VARIANTS = ("base", "plus30", "minus30")
EXPECTED_GWH = {"base": 11.741, "plus30": 12.330, "minus30": 11.151, "minlast0": 11.741, "minlast25": 11.741}       # annual heat of the three input files (inputs_v15/mm/..._report.json)
LABEL = {"base": "Basis", "plus30": "+30 %", "minus30": "−30 %", "minlast0": "Kessel-Mindestlast 0 %", "minlast25": "Kessel-Mindestlast 25 %"}


def base_ids(hk: str) -> tuple[str, str]:
    return f"MM-{hk}-WP0-T0-none", f"MM-{hk}-WP0-T14-hub"


def variant_runs(allruns: dict, hk: str, var: str) -> tuple[dict, list[str]]:
    """The two points of one heat curve and variant under the base ids (so the formulas of the end table run unchanged); the second value lists missing run ids."""
    runs, missing = {}, []
    for bid in base_ids(hk):
        rid = bid if var == "base" else f"{bid}-{var}"
        if rid in allruns:
            runs[bid] = dict(allruns[rid], scenario_id=bid, variant_run_id=rid)
        else:
            missing.append(rid)
    return runs, missing


_TES_INFO = ev.tes_info


def _tes_info_variant(run: dict):
    """tes_info reads the run directory under the run's scenario_id; the variant rows carry the base id as key, so look under the real run id."""
    if run.get("variant_run_id"):
        run = dict(run, scenario_id=run["variant_run_id"])
    return _TES_INFO(run)


ev.tes_info = _tes_info_variant


def demand_gwh(row: dict) -> float:
    """Annual heat the plants had to supply (demand + network loss is NOT used: the demand series alone), from the run's hourly dispatch."""
    rid = row["variant_run_id"]
    h = pd.read_csv(ROOT / row["source_dir"] / "year" / rid / "dispatch_hourly.csv", usecols=["Q_demand_total_MW"])
    return float(h["Q_demand_total_MW"].sum()) / 1e3


def evaluate(variants: tuple | None = None) -> list[dict]:
    v15.use("MM")
    with open(e14.CSV14, newline="", encoding="utf-8") as fh:
        allruns = {r["scenario_id"]: r for r in csv.DictReader(fh)}
    out = []
    for hk in ("HK0", "HK2"):
        for var in (variants or VARIANTS):
            runs, missing = variant_runs(allruns, hk, var)
            if missing:
                out.append({"HK": hk, "variant": var, "status": "ausstehend", "missing": missing})
                continue
            r = e14.storage_row(runs, hk, "hub", 0)
            r.update({"HK": hk, "variant": var, "missing": [], "balance_ok": not e14.balance_gate(runs),
                      "annual_heat_GWh": demand_gwh(runs[base_ids(hk)[0]]),
                      "annual_heat_check": abs(demand_gwh(runs[base_ids(hk)[0]]) - EXPECTED_GWH[var]) <= 0.02})
            out.append(r)
    return out


def de(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def iv(lo, hi, d=1, scale=1e3) -> str:
    return f"[{lo / scale:,.{d}f}; {hi / scale:,.{d}f}]".replace(",", " ").replace(".", ",")


def markdown(rows: list[dict]) -> str:
    L = ["# Memmingen: ±30 %-Empfindlichkeit der profilgefüllten Verbraucher (V_22, V_15) — Speicherwert am Hub", "",
         "Erzeugt von `scripts/paper_2/v15_sens_eval.py` (ohne Solver) aus `runs_v14.csv`. Hub, ohne Wärmepumpe (WP0), 14 MWh, Anschluss 4,8 MW, Weg A. In den Varianten sind nur die "
         "**profilgefüllten Stunden** von V_22 und V_15 (zusammen 1,96 GWh) mit 1,3 bzw. 0,7 skaliert, alles andere ist gleich; die Jahreswärme wird 12,33 bzw. 11,15 GWh (Basis 11,74 GWh, ±5,0 %). "
         "Je Variante sind das Referenzdesign ohne Speicher (WP0-T0) und der Speicherpunkt (WP0-T14-hub) neu gerechnet; S_T = TAC_ref − TAC_T mit denselben Formeln wie die Endtabelle "
         "(Variante ii, zertifizierte Schranken, k€/a).", ""]
    done = [r for r in rows if not r.get("missing")]
    L += ["## S1  Speicherwert am Hub je Variante", "",
          "| HK | Variante | Jahreswärme der Last [GWh] | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | Tank A_tank | Anschluss A_conn | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | genutzte Spitze [MW] | imprecise |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r.get("missing"):
            L.append(f"| {r['HK']} | {LABEL[r['variant']]} | – | – | **ausstehend** ({', '.join(r['missing'])}) | | | | | | | | | |")
            continue
        qd = r["discharged_MWh"]
        L.append(f"| {r['HK']} | {LABEL[r['variant']]} | {de(r['annual_heat_GWh'], 3)}{'' if r['annual_heat_check'] else ' (!)'} | {iv(r['TAC_ref_lo'], r['TAC_ref_hi'])} | **{iv(r['S_T_lo'], r['S_T_hi'])}** | "
                 f"{r['verdict']} | {iv(r['B_lo'], r['B_hi'])} | {de(r['A_tank_EUR'] / 1e3)} | {de(r['A_conn_EUR'] / 1e3)} | {iv(r['B_lo'] / qd, r['B_hi'] / qd, 1, 1)} | "
                 f"{de(qd, 0)} | {de(r['cycles_per_a'])} | {de(r['P_used_MW'], 2)} | {'ja' if r['imprecise'] else ''} |")
    L += ["", "## S2  Verschiebung gegen die Basis (S_T Variante − S_T Basis, k€/a)", "",
          "Die Differenz zweier unabhängig gerechneter Intervalle ist [lo − hi; hi − lo]; „aufgelöst“ heißt: 0 liegt nicht im Intervall.", "",
          "| HK | Variante | Jahreswärme gegen Basis [%] | ΔS_T [k€/a] | aufgelöst | Urteil bleibt wie Basis |", "|---|---|---|---|---|---|"]
    by = {(r["HK"], r["variant"]): r for r in done}
    for hk in ("HK0", "HK2"):
        b = by.get((hk, "base"))
        for var in ("plus30", "minus30"):
            r = by.get((hk, var))
            if b is None or r is None:
                L.append(f"| {hk} | {LABEL[var]} | – | **ausstehend** | | |")
                continue
            lo, hi = r["S_T_lo"] - b["S_T_hi"], r["S_T_hi"] - b["S_T_lo"]
            L.append(f"| {hk} | {LABEL[var]} | {de(100 * (r['annual_heat_GWh'] / b['annual_heat_GWh'] - 1))} | {iv(lo, hi)} | {'ja' if (lo > 0 or hi < 0) else 'nein'} | "
                     f"{'ja' if r['verdict'] == b['verdict'] else 'NEIN'} |")
    return "\n".join(L) + "\n"


def write_csv(rows: list[dict]) -> None:
    keys = ["HK", "variant", "status", "annual_heat_GWh", "annual_heat_check", "balance_ok", "TAC_ref_lo", "TAC_ref_hi", "TAC_lo", "TAC_hi", "S_T_lo", "S_T_hi", "verdict", "B_lo", "B_hi",
            "A_tank_EUR", "A_conn_EUR", "discharged_MWh", "cycles_per_a", "P_used_MW", "imprecise", "missing"]
    with open(OUT / "mm_sens30.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows({**r, "status": r.get("status", "ok"), "missing": ";".join(r.get("missing", []))} for r in rows)


def main() -> int:
    rows = evaluate()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mm_sens30.md").write_text(markdown(rows), encoding="utf-8")
    write_csv(rows)
    pend = [m for r in rows for m in r.get("missing", [])]
    bad = [f"{r['HK']} {r['variant']}" for r in rows if not r.get("missing") and not (r["annual_heat_check"] and r["balance_ok"])]
    print(f"MM +-30 % tables -> {OUT}; variant rows solved {sum(not r.get('missing') for r in rows)}/{len(rows)}; pending {pend}; heat or balance check failed {bad}")
    return 0 if not bad else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
