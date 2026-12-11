"""v15 Teil A2 (author order 2026-12-11, NO SOLVER): mechanism of the storage value at the hub without a heat pump (WP0), HK0 / HK2 / HK2RL35.

For every pair (WP0-T0-none = reference without store, WP0-T146-hub = store at the hub, 50 MW connection) the operating value B is split
along the cost rows of the two runs (cost_breakdown.json via runs_v14.csv), the physical quantities behind the rows are shown (heat by
generator class, CHP electricity, dump, hours with a full feed line with and without the store) and charging / discharging is set against
the electricity-price quartiles and against the congested hours of the REFERENCE run.

Reads docs/paper_2/agent_reports/v14/runs_v14.csv and the result files of the runs; writes docs/paper_2/agent_reports/v15/tables/
hub_mechanismus.md / .csv. Cost rows are values of the best known solution (incumbent), not certified bounds: the certified interval of B
stays the one of the Endtabelle v14 (E1); the rows reconcile to the incumbent difference (column "Summe Zeilen" against "TAC-Differenz").

usage: python scripts/paper_2/v15_hubmechanismus.py        (tests: tests/v12/test_v15_hubmechanismus.py)
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v13_decomp as dc  # noqa: E402
import v14_eval as ev14  # noqa: E402  (also installs the degressive-tank hook of v12_eval)

ROOT = dc.ROOT
OUT_DIR = ROOT / "docs" / "paper_2" / "agent_reports" / "v15" / "tables"
PAIRS = (("HK0", "SB-HK0-WP0-T0-none", "SB-HK0-WP0-T146-hub"),
         ("HK2", "SB-HK2-WP0-T0-none", "SB-HK2-WP0-T146-hub"),
         ("HK2RL35", "SB-HK2RL35-WP0-T0-none", "SB-HK2RL35-WP0-T146-hub"))
GAS, BIO, WASTE = 58.6, 20.0, 10.0                 # EUR/MWh_fuel, configs/paper_2/Stadtbach_topo.yaml (fuels)
EF_GAS, EF_BIO, CO2_EUR_T = 200.0, 20.0, 100.0     # kg/MWh_fuel, EUR/t
REAL = ("Capex_cost_EUR", "Activation_cost_EUR", "Fuel_cost_EUR", "Grid_energy_cost_EUR", "Grid_sell_revenue_EUR", "CO2_cost_EUR",
        "Demand_charge_cost_EUR", "OM_fixed_cost_EUR", "OM_variable_cost_EUR", "Startup_cost_EUR")
AUX = ("Dump_cost_EUR", "Storage_cycling_cost_EUR", "CHP_dump_cost_EUR", "Storage_installation_cost_EUR", "Terminal_value_EUR",
       "Data_closure_epsilon_cost_EUR", "Tie_breaker_cost_EUR", "SOC_boundary_value_EUR")


def row_cost(run: dc.Run, col: str) -> float:
    return float(run.row.get("cost_" + col) or 0.0)


_DUMP: dict = {}


def dump_vars(run: dc.Run) -> dict:
    """The solution dump of a run (large); parsed once."""
    if run.dir not in _DUMP:
        _DUMP[run.dir] = dc.json.loads((run.dir / "full_solution_dump.json").read_text(encoding="utf-8"))["vars"]
    return _DUMP[run.dir]


def ds(run: dc.Run, name: str) -> np.ndarray:
    """One hourly variable of the solution dump."""
    v = dump_vars(run)[name]
    return np.asarray(list(v.values()) if isinstance(v, dict) else v, dtype=float)


def fuel_split(run: dc.Run) -> dict:
    """Fuel and CO2 cost by generator class from the hourly fuel inputs of the solution (MW_fuel): gas CHP (HKW, GT-Ost), gas boiler, biomass CHP,
    waste heat (AVA)."""
    gas_chp = float(ds(run, "HKW_fuel").sum() + ds(run, "GTOST_fuel").sum())
    gas_b = float(ds(run, "HWS_BOILER_fuel").sum() + ds(run, "HWW_BOILER_fuel").sum())
    bio = float(ds(run, "BMHKW_fuel").sum())
    ava = float(ds(run, "AVA_FEED_fuel").sum())
    return {"fuel_gas_chp": gas_chp * GAS, "fuel_gas_boiler": gas_b * GAS, "fuel_biomass": bio * BIO, "fuel_waste_heat": ava * WASTE,
            "co2_gas_chp": gas_chp * EF_GAS / 1e3 * CO2_EUR_T, "co2_gas_boiler": gas_b * EF_GAS / 1e3 * CO2_EUR_T,
            "co2_biomass": bio * EF_BIO / 1e3 * CO2_EUR_T}


def cost_table(ref: dc.Run, t: dc.Run) -> dict:
    """Contribution of every cost row to B = cost(ref) - cost(store), EUR/a (positive = the store saves it)."""
    rows = {}
    for c in REAL + AUX:
        rows[c.replace("_EUR", "")] = row_cost(ref, c) - row_cost(t, c)
    fr, ft = fuel_split(ref), fuel_split(t)
    for k_ in fr:
        rows["split_" + k_] = fr[k_] - ft[k_]
    rows["fuel_split_residual"] = (rows["Fuel_cost"] + rows["CO2_cost"]
                                   - sum(rows["split_" + k_] for k_ in fr))
    return rows


def physical(run: dc.Run) -> dict:
    h = run.h
    sat = run.saturated()
    lines = {p: int(sat[p].sum()) for p in dc.FEED_LINES}
    return {"AVA_GWh": run.gwh("AVA_FEED_MW"),
            "KWK_heat_GWh": run.gwh("HKW_MW") + run.gwh("GTOST_MW") + run.gwh("BMHKW_MW"),
            "HKW_GTOST_heat_GWh": run.gwh("HKW_MW") + run.gwh("GTOST_MW"), "BMHKW_heat_GWh": run.gwh("BMHKW_MW"),
            "boiler_heat_GWh": run.gwh("HWS_BOILER_MW") + run.gwh("HWW_BOILER_MW"), "P2H_heat_GWh": run.gwh("P2H_MW"),
            "CHP_el_GWh": float(sum(ds(run, a + "_Pel").sum() for a in ("HKW", "GTOST", "BMHKW"))) / 1e3, "el_sold_GWh": float(h["P_sell_MW"].sum()) / 1e3,
            "el_bought_GWh": float(h["P_buy_MW"].sum()) / 1e3,
            "dump_GWh": float(sum(float(np.sum(list(v.values()))) for k_, v in
                                  dump_vars(run).items()
                                  if k_.startswith("Q_dump_") and not k_.startswith("Q_dump_chp_") and isinstance(v, dict))) / 1e3,
            "sat_any_h": int(sat[list(dc.FEED_LINES)].any(axis=1).sum()), **{"sat_" + p: v for p, v in lines.items()}}


def quartile_split(price: np.ndarray, x: np.ndarray) -> list[float]:
    """x (GWh basis, MW per hour) summed per price quartile (1 = cheapest hours ... 4 = dearest), GWh."""
    q = np.quantile(price, [0.25, 0.5, 0.75])
    cls = np.digitize(price, q, right=True)
    return [float(x[cls == i].sum()) / 1e3 for i in range(4)]


def timing(ref: dc.Run, t: dc.Run) -> dict:
    h = t.h
    price = h["lambda_buy_eur_MWh"].to_numpy(float)
    qc, qd = h["Q_storage_charge_MW"].to_numpy(float), h["Q_storage_discharge_MW"].to_numpy(float)
    sat_ref = ref.saturated()[list(dc.FEED_LINES)].any(axis=1).to_numpy()
    sat_t = t.saturated()[list(dc.FEED_LINES)].any(axis=1).to_numpy()
    w = lambda x: float((price * x).sum() / x.sum()) if x.sum() > 1e-9 else float("nan")  # noqa: E731
    dchp = sum(ds(t, a + "_Pel") - ds(ref, a + "_Pel") for a in ("HKW", "GTOST", "BMHKW"))
    return {"price_mean": float(price.mean()), "price_q": [float(v) for v in np.quantile(price, [0.25, 0.5, 0.75])],
            "charge_by_q": quartile_split(price, qc), "discharge_by_q": quartile_split(price, qd),
            "price_at_charge": w(qc), "price_at_discharge": w(qd),
            "charge_GWh": float(qc.sum()) / 1e3, "discharge_GWh": float(qd.sum()) / 1e3,
            "charge_in_ref_sat_GWh": float(qc[sat_ref].sum()) / 1e3, "discharge_in_ref_sat_GWh": float(qd[sat_ref].sum()) / 1e3,
            "charge_in_own_sat_GWh": float(qc[sat_t].sum()) / 1e3, "discharge_in_own_sat_GWh": float(qd[sat_t].sum()) / 1e3,
            "ref_sat_hours": int(sat_ref.sum()), "own_sat_hours": int(sat_t.sum()),
            "d_chp_el_by_q": quartile_split(price, dchp), "P_used_MW": float((qc + qd).max()),
            "hours_limit": int(((qc + qd) >= 49.99).sum()), "price_spread_eur_mwh": w(qd) - w(qc)}


def build(runs: dict) -> list[dict]:
    out = []
    for hk, rid0, rid1 in PAIRS:
        if dc.run_dir(runs, rid0) is None or dc.run_dir(runs, rid1) is None:
            out.append({"HK": hk, "pending": True})
            continue
        ref, t = dc.Run(runs, rid0), dc.Run(runs, rid1)
        tac = ev14.ev.tac_of
        d_tac = (tac(ref.row).ub - tac(t.row).ub)                    # incumbent difference (UB = best known solution)
        costs = cost_table(ref, t)
        main_rows = ("Fuel_cost", "Grid_sell_revenue", "CO2_cost", "Grid_energy_cost", "OM_variable_cost", "OM_fixed_cost", "Capex_cost",
                     "Demand_charge_cost", "Startup_cost", "Activation_cost", "Dump_cost", "Storage_cycling_cost", "CHP_dump_cost",
                     "Storage_installation_cost", "Terminal_value", "Data_closure_epsilon_cost", "Tie_breaker_cost", "SOC_boundary_value")
        out.append({"HK": hk, "ref": rid0, "run": rid1, "pending": False, "d_tac_incumbent": d_tac, "costs": costs,
                    "sum_rows": sum(costs[k_] for k_ in main_rows), "phys_ref": physical(ref), "phys_t": physical(t),
                    "timing": timing(ref, t),
                    "imprecise": ref.row.get("point_status") == "imprecise" or t.row.get("point_status") == "imprecise",
                    "TES_MWh": float(t.row["TES_MWh"]), "dT_K": t.row.get("TES_dT_K"), "V_m3": t.row.get("TES_m3"),
                    "cycles": float(t.row["TES_cycles"])})
    return out


def kE(x: float) -> str:
    return f"{x / 1e3:,.1f}".replace(",", " ").replace(".", ",") if x == x else "–"


def n1(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",") if x == x else "–"


def markdown(rows: list[dict]) -> str:
    ok = [r for r in rows if not r["pending"]]
    L = ["# Hub-Mechanismus WP0 (Teil A2, v15): wodurch entsteht der Speicherwert am Hub?", "",
         "Erzeugt von `scripts/paper_2/v15_hubmechanismus.py` (ohne Solver) aus den Ergebnisdateien von `runs_v14.csv`. Paare: WP0-T0-none (ohne "
         "Speicher) gegen WP0-T146-hub (146 MWh, 50 MW Anschluss), je HK0 / HK2 / HK2RL35. Kostenzeilen sind die der besten bekannten Lösung "
         "(Zielwert, nicht die zertifizierte Schranke); das zertifizierte B-Intervall steht in der Endtabelle E1. Positiv = der Speicher spart "
         "die Zeile. Strom-Erlös: `Grid_sell_revenue` (negative Kosten), Verkauf der KWK-Elektrizität.", ""]
    L += ["## M1  B nach Kostenzeilen (k€/a, Zielwert ref − Speicher)", "",
          "| Zeile | " + " | ".join(r["HK"] for r in ok) + " |", "|---|" + "---|" * len(ok)]
    lab = [("Brennstoff gesamt (`Fuel_cost`)", "Fuel_cost"), ("  davon Gas KWK (HKW, GT-Ost)", "split_fuel_gas_chp"),
           ("  davon Gas Kessel", "split_fuel_gas_boiler"), ("  davon Biomasse (BMHKW)", "split_fuel_biomass"),
           ("  davon Abwärme AVA (10 €/MWh)", "split_fuel_waste_heat"), ("CO₂ gesamt", "CO2_cost"),
           ("  davon CO₂ Gas KWK", "split_co2_gas_chp"), ("  davon CO₂ Gas Kessel", "split_co2_gas_boiler"),
           ("KWK-Stromerlös (`Grid_sell_revenue`, Erlös negativ)", "Grid_sell_revenue"), ("Netzbezug", "Grid_energy_cost"),
           ("Betrieb variabel (O&M)", "OM_variable_cost"), ("Betrieb fix (O&M)", "OM_fixed_cost"),
           ("Investition (Tank + Anschluss, annuitätisch)", "Capex_cost"), ("Leistungspreis", "Demand_charge_cost"),
           ("Dump", "Dump_cost"), ("Zyklenstrafe (2 €/MWh)", "Storage_cycling_cost")]
    for name, key in lab:
        L.append(f"| {name} | " + " | ".join(kE(r["costs"][key]) for r in ok) + " |")
    L.append("| **Summe der Zeilen** | " + " | ".join(f"**{kE(r['sum_rows'])}**" for r in ok) + " |")
    L.append("| TAC-Differenz Zielwert (UB ref − UB Speicher) | " + " | ".join(kE(r["d_tac_incumbent"]) for r in ok) + " |")
    L.append("| Rest der Aufteilung Brennstoff/CO₂ (Gleichung, k€) | " + " | ".join(kE(r["costs"]["fuel_split_residual"]) for r in ok) + " |")
    L += ["", "Hinweis: Die Investitionszeile ist negativ (der Speicher kostet sie); B ist die Summe **ohne** diese Zeile plus die Zyklenstrafe-Wirkung, "
          "S_T = B − Tank − Anschluss ist die Summe **mit** ihr. Die Summe der Zeilen ist daher S_T (Zielwert) vor der Preisverschiebung der "
          "Varianten (ii); die Zeile „TAC-Differenz“ muss mit ihr übereinstimmen.", ""]

    L += ["## M2  Wärme und Strom je Erzeugerklasse, ohne und mit Speicher (GWh/a)", "",
          "| Größe | " + " | ".join(f"{r['HK']} ohne | {r['HK']} mit | Δ" for r in ok) + " |", "|---|" + "---|---|---|" * len(ok)]
    for name, key, d in (("AVA-Wärme", "AVA_GWh", 1), ("KWK-Wärme gesamt (HKW, GT-Ost, BMHKW)", "KWK_heat_GWh", 1),
                         ("  HKW + GT-Ost (Gas)", "HKW_GTOST_heat_GWh", 1), ("  BMHKW (Biomasse)", "BMHKW_heat_GWh", 1),
                         ("Gaskessel-Wärme", "boiler_heat_GWh", 1), ("P2H-Wärme", "P2H_heat_GWh", 1),
                         ("KWK-Strom", "CHP_el_GWh", 1), ("Strom verkauft", "el_sold_GWh", 1), ("Strom bezogen", "el_bought_GWh", 1),
                         ("Dump", "dump_GWh", 2)):
        L.append(f"| {name} | " + " | ".join(f"{n1(r['phys_ref'][key], d)} | {n1(r['phys_t'][key], d)} | {n1(r['phys_t'][key] - r['phys_ref'][key], d)}"
                                             for r in ok) + " |")
    L += ["", "## M3  Stunden mit voller Einspeiseleitung (≥ 99 % des Massenstromlimits) mit und ohne Speicher", "",
          "| Größe | " + " | ".join(f"{r['HK']} ohne | {r['HK']} mit" for r in ok) + " |", "|---|" + "---|---|" * len(ok)]
    for name, key in (("irgendeine der drei Leitungen", "sat_any_h"), ("AVA → Ost", "sat_ava_to_ost"), ("BMHKW → Ost", "sat_bmhkw_to_ost"),
                      ("GT-Ost → Ost", "sat_gtost_to_ost")):
        L.append(f"| {name} | " + " | ".join(f"{r['phys_ref'][key]:,} | {r['phys_t'][key]:,}".replace(",", " ") for r in ok) + " |")
    L += ["", "## M4  Laden und Entladen gegen Strompreis (Spotpreis `lambda_buy`, Stundenquartile) und gegen Engpassstunden", "",
          "Quartile des Preises über das Jahr: Q1 = billigste 25 % der Stunden … Q4 = teuerste. Engpassstunde = mindestens eine Einspeiseleitung "
          "im Lauf **ohne** Speicher bei ≥ 99 % (Referenz); „eigene“ = im Lauf mit Speicher.", "",
          "| Größe | " + " | ".join(r["HK"] for r in ok) + " |", "|---|" + "---|" * len(ok)]
    tm = lambda r, k_: r["timing"][k_]  # noqa: E731
    L.append("| Preisgrenzen Q1/Q2/Q3 [€/MWh] | " + " | ".join("/".join(n1(v, 0) for v in tm(r, "price_q")) for r in ok) + " |")
    L.append("| Laden gesamt / Entladen gesamt [GWh] | " + " | ".join(f"{n1(tm(r, 'charge_GWh'))} / {n1(tm(r, 'discharge_GWh'))}" for r in ok) + " |")
    for i in range(4):
        L.append(f"| Laden in Q{i + 1} / Entladen in Q{i + 1} [GWh] | " + " | ".join(
            f"{n1(tm(r, 'charge_by_q')[i])} / {n1(tm(r, 'discharge_by_q')[i])}" for r in ok) + " |")
    L.append("| mittlerer Preis beim Laden / beim Entladen [€/MWh] | " + " | ".join(
        f"{n1(tm(r, 'price_at_charge'))} / {n1(tm(r, 'price_at_discharge'))}" for r in ok) + " |")
    for i in range(4):
        L.append(f"| Δ KWK-Strom in Q{i + 1} (mit − ohne) [GWh] | " + " | ".join(n1(tm(r, "d_chp_el_by_q")[i], 2) for r in ok) + " |")
    L.append("| Engpassstunden der Referenz [h] | " + " | ".join(f"{tm(r, 'ref_sat_hours'):,}".replace(",", " ") for r in ok) + " |")
    L.append("| Laden / Entladen in Engpassstunden der Referenz [GWh] | " + " | ".join(
        f"{n1(tm(r, 'charge_in_ref_sat_GWh'))} / {n1(tm(r, 'discharge_in_ref_sat_GWh'))}" for r in ok) + " |")
    L.append("| Engpassstunden mit Speicher [h]; Laden / Entladen darin [GWh] | " + " | ".join(
        f"{tm(r, 'own_sat_hours'):,}".replace(",", " ") + f"; {n1(tm(r, 'charge_in_own_sat_GWh'))} / {n1(tm(r, 'discharge_in_own_sat_GWh'))}" for r in ok) + " |")
    L.append("| Stunden am 50-MW-Anschluss [h]; Spitze [MW] | " + " | ".join(
        f"{tm(r, 'hours_limit')}; {n1(tm(r, 'P_used_MW'))}" for r in ok) + " |")
    L.append("| Zyklen/a; ΔT_TES [K]; V [m³] | " + " | ".join(f"{n1(r['cycles'])}; {r['dT_K']}; {r['V_m3']}" for r in ok) + " |")
    return "\n".join(L) + "\n"


def write_csv(rows: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    flat = []
    for r in rows:
        if r["pending"]:
            continue
        d = {"HK": r["HK"], "ref": r["ref"], "run": r["run"], "d_tac_incumbent_EUR": r["d_tac_incumbent"], "sum_rows_EUR": r["sum_rows"],
             "imprecise": r["imprecise"], "cycles": r["cycles"]}
        d.update({"cost_" + k_: v for k_, v in r["costs"].items()})
        d.update({"phys_ref_" + k_: v for k_, v in r["phys_ref"].items()})
        d.update({"phys_t_" + k_: v for k_, v in r["phys_t"].items()})
        for k_, v in r["timing"].items():
            if isinstance(v, list):
                d.update({f"timing_{k_}_{i + 1}": x for i, x in enumerate(v)})
            else:
                d["timing_" + k_] = v
        flat.append(d)
    keys = sorted({k_ for d in flat for k_ in d}, key=lambda s: (not s.startswith(("HK", "ref", "run")), s))
    with open(OUT_DIR / "hub_mechanismus.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(flat)


def main() -> int:
    runs = ev14.load_v14()
    rows = build(runs)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "hub_mechanismus.md").write_text(markdown(rows), encoding="utf-8")
    write_csv(rows)
    bad = [r["HK"] for r in rows if not r["pending"] and abs(r["sum_rows"] - r["d_tac_incumbent"]) > 1.0]
    print(f"hub mechanism tables -> {OUT_DIR}; pairs {sum(not r['pending'] for r in rows)}/3; rows do not reconcile (>1 EUR): {bad}")
    return 0 if not bad else 2


if __name__ == "__main__":
    sys.exit(main())
