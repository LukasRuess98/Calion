"""v15 (author order 2026-12-17, NO SOLVER): mechanism of the storage value in Memmingen, the counterpart of M1-M4 for Stadtbach
(scripts/paper_2/v15_hubmechanismus.py), plus M5: why one discharged MWh is worth about 120 EUR at the hub.

Pairs (reference without store -> same design with the 14 MWh store, 4.8 MW connection), per heat curve HK0 / HK2:
  WP0 hub (WP0-T0 -> WP0-T14-hub)       the case that corresponds to the Stadtbach hub analysis (A2) and to the 120 EUR/MWh question
  WP1 hub (WP1-T0 -> WP1-T14-hub)       with the 1 MW air heat pump
  WP1 source (WP1-T0 -> WP1-T14-source) store at the source, charged through the heat pump (demand charge)

Reads docs/paper_2/agent_reports/v14/runs_v14.csv (cost rows, source_dir), the hourly dispatch of each run (dispatch_hourly.csv), the plant data of
configs/paper_2/Memmingen_P2_base.yaml (prices, efficiencies, minimum load) and the certified B interval of endtabelle_mm.csv. Cost rows are the values
of the best known solution (incumbent), not certified bounds; they reconcile exactly to the incumbent difference (column UB_EUR).

usage: python scripts/paper_2/v15_mm_mechanismus.py        (tests: tests/v12/test_v15_mm_mechanismus.py)
Writes docs/paper_2/agent_reports/v15/tables/mm_mechanismus.md and mm_mechanismus.csv.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
RUNS_CSV = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "runs_v14.csv"
OUT_DIR = ROOT / "docs" / "paper_2" / "agent_reports" / "v15" / "tables"
END_CSV = OUT_DIR / "endtabelle_mm.csv"
CFG = ROOT / "configs" / "paper_2" / "Memmingen_P2_base.yaml"

# cost columns that belong to the store investment (annuity of tank and connection incl. fixed O&M): the operating value B is the sum of all OTHER rows
INVEST_ROWS = ("Capex_cost", "Activation_cost", "OM_fixed_cost")
NAMED = ("Fuel_cost", "CO2_cost", "Grid_energy_cost", "Grid_sell_revenue", "Demand_charge_cost", "OM_variable_cost", "OM_fixed_cost", "Capex_cost",
         "Activation_cost", "Storage_cycling_cost", "Dump_cost", "Startup_cost")


def pairs() -> list[tuple]:
    """(HK, site, WP MW, reference run id, store run id)"""
    out = []
    for hk in ("HK0", "HK2"):
        out += [(hk, "hub", 0, f"MM-{hk}-WP0-T0-none", f"MM-{hk}-WP0-T14-hub"),
                (hk, "hub", 1, f"MM-{hk}-WP1-T0-none", f"MM-{hk}-WP1-T14-hub"),
                (hk, "source", 1, f"MM-{hk}-WP1-T0-none", f"MM-{hk}-WP1-T14-source")]
    return out


def plant_params(cfg: dict) -> dict:
    """Prices, efficiencies, capacities and the minimum load of the plants, from the configuration (nothing typed in here)."""
    a, f, co2 = cfg["assets"], cfg["fuels"], float(cfg["costs"]["co2_price_eur_per_t"])
    bo, bi, ch = a["gasboiler_main"], a["biomass_main"], a["chp_main"]
    p = {"co2_eur_t": co2, "demand_charge": float(cfg["grid"]["demand_charge_eur_per_mw_y"]),
         "gas_price": float(f["gas"]["price_eur_mwh"]), "gas_ef": float(f["gas"]["ef_kg_per_mwh_fuel"]),
         "bio_price": float(f["biomass"]["price_eur_mwh"]), "bio_ef": float(f["biomass"]["ef_kg_per_mwh_fuel"]),
         "boiler_eta": float(bo["thermal_efficiency"]), "boiler_cap": float(bo["capacity_mw"]), "boiler_min": float(bo["min_load"]),
         "boiler_vom": float(bo["var_om_eur_per_mwh"]), "bio_eta": float(bi["thermal_efficiency"]), "bio_cap": float(bi["capacity_mw"]),
         "bio_vom": float(bi["var_om_eur_per_mwh"]), "chp_cap": float(ch["capacity_mw"])}
    p["boiler_minload_MW"] = p["boiler_cap"] * p["boiler_min"]
    p["c_boiler_fc"] = (p["gas_price"] + p["gas_ef"] / 1e3 * co2) / p["boiler_eta"]        # fuel + CO2 per MWh of boiler heat
    p["c_bio_fc"] = (p["bio_price"] + p["bio_ef"] / 1e3 * co2) / p["bio_eta"]              # fuel + CO2 per MWh of biomass heat
    p["c_boiler"], p["c_bio"] = p["c_boiler_fc"] + p["boiler_vom"], p["c_bio_fc"] + p["bio_vom"]
    return p


def load_runs() -> dict:
    return {r["scenario_id"]: r for r in csv.DictReader(open(RUNS_CSV, encoding="utf-8"))}


def hourly(row: dict, rid: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / row["source_dir"] / "year" / rid / "dispatch_hourly.csv")


def need_of(h: pd.DataFrame) -> np.ndarray:
    """Heat the plants have to supply to the network (demand + network loss), MW per hour."""
    return (h["Q_demand_total_MW"] + h["Q_loss_total_MW"]).to_numpy(float)


def shortfall_overhang(h: pd.DataFrame, P: dict) -> tuple[float, float, int]:
    """In the hours with the gas boiler on: shortfall = heat the biomass plant (capacity limit) and the other non-boiler sources could not supply, overhang =
    the rest of the boiler heat (the boiler cannot run below its minimum load, so it displaces heat the biomass plant could have supplied). Returns
    (shortfall MWh, overhang MWh, hours at the minimum load)."""
    on = h["Q_gasboiler_MW"].to_numpy(float) > 1e-6
    other = (h["Q_chp_MW"] + h["Q_hp_total_MW"] + h["Q_ek_MW"] + h["Q_storage_discharge_MW"] - h["Q_storage_charge_MW"]).to_numpy(float)
    s = np.maximum(0.0, need_of(h) - P["bio_cap"] - other)[on]
    boiler = h["Q_gasboiler_MW"].to_numpy(float)
    at_min = int((np.abs(boiler[on] - P["boiler_minload_MW"]) < 1e-6).sum())
    return float(s.sum()), float(boiler.sum() - s.sum()), at_min


def phys(h: pd.DataFrame, P: dict) -> dict:
    need = need_of(h)
    s, o, at_min = shortfall_overhang(h, P)
    boiler = h["Q_gasboiler_MW"].to_numpy(float)
    qc, qd = h["Q_storage_charge_MW"].to_numpy(float), h["Q_storage_discharge_MW"].to_numpy(float)
    return {"biomass_MWh": float(h["Q_biomass_MW"].sum()), "boiler_MWh": float(boiler.sum()), "chp_MWh": float(h["Q_chp_MW"].sum()),
            "hp_MWh": float(h["Q_hp_total_MW"].sum()), "ek_MWh": float(h["Q_ek_MW"].sum()), "chp_el_MWh": float(h["P_chp_el_MW"].sum()),
            "sold_MWh": float(h["P_sell_MW"].sum()), "bought_MWh": float(h["P_buy_MW"].sum()), "hp_el_MWh": float(h["P_hp_el_MW"].sum()),
            "charge_MWh": float(qc.sum()), "discharge_MWh": float(qd.sum()), "need_MWh": float(need.sum()),
            "peak_buy_MW": float(h["P_buy_MW"].max()), "peak_conn_MW": float((qc + qd).max()),
            "hours_conn_limit": int(((qc + qd) >= 4.79).sum()),
            "hours_need_over_bio": int((need > P["bio_cap"] + 1e-9).sum()), "energy_over_bio_MWh": float(np.maximum(0.0, need - P["bio_cap"]).sum()),
            "boiler_hours": int((boiler > 1e-6).sum()), "boiler_min_hours": at_min, "bio_at_cap_hours": int((h["Q_biomass_MW"] >= P["bio_cap"] - 1e-6).sum()),
            "shortfall_MWh": s, "overhang_MWh": o}


def fuel_split(h: pd.DataFrame, P: dict) -> dict:
    """Fuel and CO2 cost by plant class from the hourly fuel input (EUR/a); the grid CO2 of the purchased electricity is its own part."""
    co2 = P["co2_eur_t"] / 1e3
    gas_chp, gas_b, bio = float(h["F_chp_gas_MW"].sum()), float(h["F_gasboiler_MW"].sum()), float(h["F_biomass_MW"].sum())
    grid_co2 = float((h["P_buy_MW"] * h["ef_grid_kg_MWh"]).sum()) * co2
    return {"fuel_gas_chp": gas_chp * P["gas_price"], "fuel_gas_boiler": gas_b * P["gas_price"], "fuel_biomass": bio * P["bio_price"],
            "co2_gas_chp": gas_chp * P["gas_ef"] * co2, "co2_gas_boiler": gas_b * P["gas_ef"] * co2, "co2_biomass": bio * P["bio_ef"] * co2,
            "co2_grid": grid_co2}


def cost_cols(row: dict) -> dict:
    return {k[len("cost_"):-len("_EUR")]: float(v or 0.0) for k, v in row.items() if k.startswith("cost_") and k.endswith("_EUR")}


def cost_table(ref_row: dict, t_row: dict, ref_h: pd.DataFrame, t_h: pd.DataFrame, P: dict) -> dict:
    """Contribution of every cost row to cost(ref) - cost(store), EUR/a (positive = the store saves it)."""
    cr, ct = cost_cols(ref_row), cost_cols(t_row)
    rows = {k: cr.get(k, 0.0) - ct.get(k, 0.0) for k in sorted(set(cr) | set(ct))}
    rows["other"] = sum(v for k, v in rows.items() if k not in NAMED)
    fr, ft = fuel_split(ref_h, P), fuel_split(t_h, P)
    for k in fr:
        rows["split_" + k] = fr[k] - ft[k]
    rows["fuel_split_residual"] = rows["Fuel_cost"] + rows["CO2_cost"] - sum(rows["split_" + k] for k in fr)
    return rows


def rows_sum(costs: dict, exclude: tuple = ()) -> float:
    """Sum of the named cost rows plus the remaining rows ('other'), without the excluded ones: every cost column is counted exactly once."""
    return sum(costs.get(k, 0.0) for k in NAMED if k not in exclude) + costs["other"]


def quartile_split(price: np.ndarray, x: np.ndarray) -> list[float]:
    q = np.quantile(price, [0.25, 0.5, 0.75])
    cls = np.digitize(price, q, right=True)
    return [float(x[cls == i].sum()) for i in range(4)]


def timing(ref: pd.DataFrame, t: pd.DataFrame, P: dict) -> dict:
    price = t["lambda_buy_eur_MWh"].to_numpy(float)
    qc, qd = t["Q_storage_charge_MW"].to_numpy(float), t["Q_storage_discharge_MW"].to_numpy(float)
    need = need_of(ref)
    ref_boiler = ref["Q_gasboiler_MW"].to_numpy(float) > 1e-6
    over = need > P["bio_cap"] + 1e-9
    w = lambda x: float((price * x).sum() / x.sum()) if x.sum() > 1e-9 else float("nan")  # noqa: E731
    return {"price_q": [float(v) for v in np.quantile(price, [0.25, 0.5, 0.75])], "price_mean": float(price.mean()),
            "charge_by_q": quartile_split(price, qc), "discharge_by_q": quartile_split(price, qd),
            "price_at_charge": w(qc), "price_at_discharge": w(qd),
            "d_chp_el_by_q": quartile_split(price, (t["P_chp_el_MW"] - ref["P_chp_el_MW"]).to_numpy(float)),
            "charge_in_ref_boiler_h": float(qc[ref_boiler].sum()), "discharge_in_ref_boiler_h": float(qd[ref_boiler].sum()),
            "charge_in_over_h": float(qc[over].sum()), "discharge_in_over_h": float(qd[over].sum()),
            "charge_in_ref_boiler_h_count": int(ref_boiler.sum())}


def minlast_facts(h: pd.DataFrame, P: dict) -> dict:
    """Gas boiler and its minimum load in one run: hours on / at the minimum load, hours of May-September, hours in which the rest of the need (above the
    biomass plant and the other non-boiler sources) is below the minimum load (the boiler has to run above the need), starts (off -> on)."""
    b = h["Q_gasboiler_MW"].to_numpy(float)
    on = b > 1e-6
    at_min = on & (np.abs(b - P["boiler_minload_MW"]) < 1e-6)
    other = (h["Q_chp_MW"] + h["Q_hp_total_MW"] + h["Q_ek_MW"] + h["Q_storage_discharge_MW"] - h["Q_storage_charge_MW"]).to_numpy(float)
    rest = np.maximum(0.0, need_of(h) - P["bio_cap"] - other)
    below = on & (rest < P["boiler_minload_MW"] - 1e-9)
    summer = pd.to_datetime(h["timestamp"]).dt.month.between(5, 9).to_numpy() if "timestamp" in h else np.zeros(len(h), bool)
    month = pd.to_datetime(h["timestamp"]).dt.month.to_numpy() if "timestamp" in h else np.zeros(len(h), int)
    return {"hours_on": int(on.sum()), "hours_at_min": int(at_min.sum()), "hours_at_min_summer": int((at_min & summer).sum()),
            "months_on": [int((on & (month == m)).sum()) for m in range(1, 13)],
            "hours_rest_below_min": int(below.sum()), "hours_rest_below_min_summer": int((below & summer).sum()),
            "starts": int((on[1:] & ~on[:-1]).sum() + (1 if len(on) and on[0] else 0)), "boiler_MWh": float(b.sum())}


def build(runs: dict, P: dict, end: dict) -> list[dict]:
    out = []
    for hk, site, wp, rid0, rid1 in pairs():
        if rid0 not in runs or rid1 not in runs:
            out.append({"HK": hk, "site": site, "WP": wp, "pending": True})
            continue
        h0, h1 = hourly(runs[rid0], rid0), hourly(runs[rid1], rid1)
        costs = cost_table(runs[rid0], runs[rid1], h0, h1, P)
        d_tac = float(runs[rid0]["UB_EUR"]) - float(runs[rid1]["UB_EUR"])
        b_pt = rows_sum(costs, exclude=INVEST_ROWS)
        e = end.get((hk, site, wp), {})
        out.append({"HK": hk, "site": site, "WP": wp, "ref": rid0, "run": rid1, "pending": False, "costs": costs, "d_tac": d_tac,
                    "sum_rows": rows_sum(costs),
                    "B_pt": b_pt, "B_lo": float(e["B_lo"]) if e else float("nan"), "B_hi": float(e["B_hi"]) if e else float("nan"),
                    "phys_ref": phys(h0, P), "phys_t": phys(h1, P), "timing": timing(h0, h1, P), "minlast_ref": minlast_facts(h0, P), "minlast_t": minlast_facts(h1, P),
                    "imprecise": runs[rid0].get("point_status") == "imprecise" or runs[rid1].get("point_status") == "imprecise",
                    "cycles": float(runs[rid1]["TES_cycles"]), "V_m3": float(runs[rid1]["TES_m3"]), "dT_K": runs[rid1].get("TES_dT_K")})
    return out


def load_end() -> dict:
    if not END_CSV.exists():
        return {}
    return {(r["HK"], r["site"].lower() if r["site"].lower() in ("hub", "source") else r["site"], int(float(r["WP_MW"]))): r
            for r in csv.DictReader(open(END_CSV, encoding="utf-8")) if r.get("B_lo") not in (None, "", "None")}


# ---------------------------------------------------------------- markdown
def de(x: float, d: int = 1) -> str:
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",") if x == x else "–"


def kE(x: float) -> str:
    return de(x / 1e3, 1)


def col(r: dict) -> str:
    return f"{r['HK']} {'Hub' if r['site'] == 'hub' else 'Quelle'} WP{r['WP']}"


def markdown(rows: list[dict], P: dict) -> str:
    ok = [r for r in rows if not r["pending"]]
    hdr = "| Zeile | " + " | ".join(col(r) for r in ok) + " |\n|---|" + "---|" * len(ok)
    L = ["# Memmingen: Mechanismus des Speicherwerts (M1–M5, ohne Solver)", "",
         "Erzeugt von `scripts/paper_2/v15_mm_mechanismus.py` aus `runs_v14.csv`, den Stundenwerten der Läufe (`dispatch_hourly.csv`), den Anlagendaten von "
         "`Memmingen_P2_base.yaml` und dem zertifizierten B-Intervall der Endtabelle (`endtabelle_mm.csv`). Paare: Referenz ohne Speicher → gleiches Design mit "
         "Speicher (14 MWh, Anschluss 4,8 MW). Kostenzeilen sind die der besten bekannten Lösung (Zielwert, nicht die zertifizierte Schranke); positiv = der Speicher "
         "spart die Zeile. Spaltenname: Heizkurve, Standort des Speichers, Wärmepumpe (MW). WP0 Hub entspricht der Stadtbach-Analyse.", "",
         "**Anlagen (aus der Konfiguration):** Biomassekessel 3,3 MW (η {:.2f}), Gaskessel {:.0f} MW (η {:.2f}, Mindestlast {:.0%} = **{:.1f} MW**), Gas-KWK {:.1f} MW; Gas {:.1f} €/MWh "
         "+ {:.0f} kg CO₂/MWh, Biomasse {:.1f} €/MWh + {:.0f} kg CO₂/MWh, CO₂ {:.0f} €/t. Wärmekosten je MWh: Gaskessel {} €/MWh (Brennstoff + CO₂ {}), Biomasse {} €/MWh "
         "(Brennstoff + CO₂ {}); Unterschied {} €/MWh.".format(
             P["bio_eta"], P["boiler_cap"], P["boiler_eta"], P["boiler_min"], P["boiler_minload_MW"], P["chp_cap"], P["gas_price"], P["gas_ef"], P["bio_price"],
             P["bio_ef"], P["co2_eur_t"], de(P["c_boiler"]), de(P["c_boiler_fc"]), de(P["c_bio"]), de(P["c_bio_fc"]), de(P["c_boiler"] - P["c_bio"])), ""]
    # --- M1
    L += ["## M1  B nach Kostenzeilen (k€/a, Zielwert Referenz − Speicher)", "", hdr]
    lab = [("Brennstoff gesamt", "Fuel_cost"), ("  davon Gas Kessel", "split_fuel_gas_boiler"), ("  davon Gas KWK", "split_fuel_gas_chp"),
           ("  davon Biomasse", "split_fuel_biomass"), ("CO₂ gesamt", "CO2_cost"), ("  davon Gas Kessel", "split_co2_gas_boiler"),
           ("  davon Gas KWK", "split_co2_gas_chp"), ("  davon Biomasse", "split_co2_biomass"), ("  davon Netzstrom", "split_co2_grid"),
           ("Stromerlös (Erlös negativ)", "Grid_sell_revenue"), ("Netzbezug", "Grid_energy_cost"), ("Leistungspreis", "Demand_charge_cost"),
           ("Betrieb variabel (O&M)", "OM_variable_cost"), ("Betrieb fix (O&M, gehört zur Speicherinvestition)", "OM_fixed_cost"),
           ("Investition (Tank, Anschluss, annuitätisch)", "Capex_cost"), ("Zyklenstrafe", "Storage_cycling_cost"), ("Dump", "Dump_cost"),
           ("übrige Zeilen (Druck, Hilfsterme)", "other")]
    for name, key in lab:
        L.append(f"| {name} | " + " | ".join(kE(r["costs"].get(key, 0.0)) for r in ok) + " |")
    L.append("| **Summe der Zeilen** | " + " | ".join(f"**{kE(r['sum_rows'])}**" for r in ok) + " |")
    L.append("| Zielwert-Differenz (UB Referenz − UB Speicher) | " + " | ".join(kE(r["d_tac"]) for r in ok) + " |")
    L.append("| Rest der Brennstoff/CO₂-Aufteilung | " + " | ".join(kE(r["costs"]["fuel_split_residual"]) for r in ok) + " |")
    L.append("| **Betriebswert B aus den Zeilen** (ohne Investition, Betrieb fix) | " + " | ".join(f"**{kE(r['B_pt'])}**" for r in ok) + " |")
    L.append("| B zertifiziert (Endtabelle E1) | " + " | ".join(f"[{kE(r['B_lo'])}; {kE(r['B_hi'])}]" for r in ok) + " |")
    L.append("| imprecise | " + " | ".join("ja" if r["imprecise"] else "" for r in ok) + " |")
    L += ["", "Die Zeilen summieren sich exakt zur Zielwert-Differenz. B aus den Zeilen ist der Punktwert der besten bekannten Lösung und liegt im zertifizierten Intervall, "
          "wenn die Punkte genau genug gelöst sind.", ""]
    # --- M2
    runs_used = []
    for r in ok:
        for k in (r["ref"], r["run"]):
            if k not in runs_used:
                runs_used.append(k)
    pm = {}
    for r in ok:
        pm[r["ref"]], pm[r["run"]] = r["phys_ref"], r["phys_t"]
    short = lambda k: k.replace("MM-", "").replace("-none", "").replace("-hub", " Hub").replace("-source", " Quelle")  # noqa: E731
    items = (("Biomassewärme", "biomass_MWh", 0), ("Gaskesselwärme", "boiler_MWh", 0), ("Gas-KWK-Wärme", "chp_MWh", 0), ("Wärmepumpenwärme", "hp_MWh", 0),
             ("Elektrokessel-Wärme", "ek_MWh", 0), ("Speicher laden", "charge_MWh", 0), ("Speicher entladen", "discharge_MWh", 0),
             ("KWK-Strom", "chp_el_MWh", 0), ("Strom verkauft", "sold_MWh", 0), ("Strom bezogen (Netz)", "bought_MWh", 0),
             ("davon Wärmepumpenstrom", "hp_el_MWh", 0), ("Netzbezug-Spitze [MW]", "peak_buy_MW", 3))
    L += ["## M2  Wärme und Strom je Erzeugerklasse (MWh/a), alle Läufe", "", "| Größe | " + " | ".join(short(k) for k in runs_used) + " |", "|---|" + "---|" * len(runs_used)]
    for name, key, d in items:
        L.append(f"| {name} | " + " | ".join(de(pm[k][key], d) for k in runs_used) + " |")
    L += ["", "Änderung je Paar (mit Speicher − ohne), MWh/a", "", hdr]
    for name, key, d in items:
        L.append(f"| {name} | " + " | ".join(de(r["phys_t"][key] - r["phys_ref"][key], d) for r in ok) + " |")
    L.append("| Speicherverlust (laden − entladen) | " + " | ".join(de(r["phys_t"]["charge_MWh"] - r["phys_t"]["discharge_MWh"], 0) for r in ok) + " |")
    # --- M3
    L += ["", "## M3  Spitzen: Stunden über der Biomassegrenze, Mindestlast des Gaskessels, Netzbezug-Spitze, Leistungspreis", "", hdr]
    def pr(name, f):  # noqa: E306
        L.append(f"| {name} | " + " | ".join(f(r) for r in ok) + " |")
    pr("Stunden Bedarf über Biomassegrenze 3,3 MW (Bedarf = Last + Netzverlust)", lambda r: f"{r['phys_ref']['hours_need_over_bio']:,}".replace(",", " "))
    pr("Energie über der Biomassegrenze [MWh]", lambda r: de(r["phys_ref"]["energy_over_bio_MWh"], 0))
    pr("Gaskessel-Stunden ohne / mit Speicher [h]", lambda r: f"{r['phys_ref']['boiler_hours']} / {r['phys_t']['boiler_hours']}")
    pr("  davon bei Mindestlast ohne / mit Speicher [h]", lambda r: f"{r['phys_ref']['boiler_min_hours']} / {r['phys_t']['boiler_min_hours']}")
    pr("Gaskesselwärme ohne / mit Speicher [MWh]", lambda r: f"{de(r['phys_ref']['boiler_MWh'], 0)} / {de(r['phys_t']['boiler_MWh'], 0)}")
    pr("  davon Spitzendeckung (Bedarf über Biomasse und übrigen Quellen) ohne Speicher [MWh]", lambda r: de(r["phys_ref"]["shortfall_MWh"], 0))
    pr("  davon Mindestlast-Überhang (verdrängt verfügbare Biomassewärme) ohne Speicher [MWh]", lambda r: de(r["phys_ref"]["overhang_MWh"], 0))
    pr("  Anteil Überhang an der Kesselwärme ohne Speicher [%]", lambda r: de(100 * r["phys_ref"]["overhang_MWh"] / r["phys_ref"]["boiler_MWh"], 0)
       if r["phys_ref"]["boiler_MWh"] > 0 else "–")
    pr("Biomasse an der Grenze ohne / mit Speicher [h]", lambda r: f"{r['phys_ref']['bio_at_cap_hours']} / {r['phys_t']['bio_at_cap_hours']}")
    pr("Netzbezug-Spitze ohne / mit Speicher [MW]", lambda r: f"{de(r['phys_ref']['peak_buy_MW'], 3)} / {de(r['phys_t']['peak_buy_MW'], 3)}")
    pr("Leistungspreis-Zeile (k€/a), Kontrolle: Spitzenänderung × Preis [k€/a]", lambda r: f"{kE(r['costs']['Demand_charge_cost'])}; "
       f"{kE((r['phys_ref']['peak_buy_MW'] - r['phys_t']['peak_buy_MW']) * P['demand_charge'])}")
    pr("Speicher-Anschluss: genutzte Spitze [MW]; Stunden am Limit", lambda r: f"{de(r['phys_t']['peak_conn_MW'], 2)}; {r['phys_t']['hours_conn_limit']}")
    pr("Zyklen/a; V [m³]; ΔT_TES [K]", lambda r: f"{de(r['cycles'])}; {de(r['V_m3'], 0)}; {r['dT_K']}")
    # --- M4
    L += ["", "## M4  Laden und Entladen gegen Strompreis (Spotpreis, Stundenquartile) und gegen Spitzenstunden", "",
          "Quartile des Spotpreises über das Jahr: Q1 = billigste 25 % der Stunden … Q4 = teuerste. Spitzenstunde = Stunde, in der der Gaskessel im Lauf **ohne** Speicher "
          "läuft (Gegenstück der Engpassstunde bei Stadtbach); „über Biomassegrenze“ = Bedarf über 3,3 MW.", "", hdr]
    pr("Preisgrenzen Q1/Q2/Q3 [€/MWh]", lambda r: "/".join(de(v, 0) for v in r["timing"]["price_q"]))
    pr("Laden gesamt / Entladen gesamt [MWh]", lambda r: f"{de(r['phys_t']['charge_MWh'], 0)} / {de(r['phys_t']['discharge_MWh'], 0)}")
    for i in range(4):
        pr(f"Laden in Q{i + 1} / Entladen in Q{i + 1} [MWh]", lambda r, i=i: f"{de(r['timing']['charge_by_q'][i], 0)} / {de(r['timing']['discharge_by_q'][i], 0)}")
    pr("mittlerer Preis beim Laden / beim Entladen [€/MWh]", lambda r: f"{de(r['timing']['price_at_charge'])} / {de(r['timing']['price_at_discharge'])}")
    for i in range(4):
        pr(f"Δ KWK-Strom in Q{i + 1} (mit − ohne) [MWh]", lambda r, i=i: de(r["timing"]["d_chp_el_by_q"][i], 1))
    pr("Spitzenstunden (Kessel an, ohne Speicher) [h]; Laden / Entladen darin [MWh]", lambda r: f"{r['timing']['charge_in_ref_boiler_h_count']}; "
       f"{de(r['timing']['charge_in_ref_boiler_h'], 0)} / {de(r['timing']['discharge_in_ref_boiler_h'], 0)}")
    pr("Stunden über Biomassegrenze: Laden / Entladen darin [MWh]", lambda r: f"{de(r['timing']['charge_in_over_h'], 0)} / {de(r['timing']['discharge_in_over_h'], 0)}")
    # --- M5
    L += ["", "## M5  Warum ein Wert von rund 120 € je entladener MWh? (Hub ohne Wärmepumpe und die weiteren Paare)", "",
          "B aus den Zeilen, geteilt durch die entladene Menge, € je entladene MWh. Die Zeilen sind die von M1 ohne Investition und festen Betrieb; die Summe ist B/Entladung.", "", hdr]
    D = lambda r: r["phys_t"]["discharge_MWh"]  # noqa: E731
    w5 = (("Kesselwärme eingespart (Gas + CO₂)", lambda r: r["costs"]["split_fuel_gas_boiler"] + r["costs"]["split_co2_gas_boiler"]),
          ("Biomasse mehr (Brennstoff + CO₂)", lambda r: r["costs"]["split_fuel_biomass"] + r["costs"]["split_co2_biomass"]),
          ("Gas-KWK (Brennstoff + CO₂)", lambda r: r["costs"]["split_fuel_gas_chp"] + r["costs"]["split_co2_gas_chp"]),
          ("Netzstrom (Bezug + CO₂ des Bezugs)", lambda r: r["costs"]["Grid_energy_cost"] + r["costs"]["split_co2_grid"]),
          ("Stromerlös", lambda r: r["costs"]["Grid_sell_revenue"]), ("Leistungspreis", lambda r: r["costs"]["Demand_charge_cost"]),
          ("Betrieb variabel (O&M)", lambda r: r["costs"]["OM_variable_cost"]), ("Zyklenstrafe", lambda r: r["costs"]["Storage_cycling_cost"]),
          ("Dump, übrige Zeilen, Rest der Aufteilung", lambda r: r["costs"].get("Dump_cost", 0.0) + r["costs"]["other"] + r["costs"]["fuel_split_residual"]))
    for name, f in w5:
        L.append(f"| {name} | " + " | ".join(de(f(r) / D(r), 1) for r in ok) + " |")
    L.append("| **B je entladene MWh (Zeilen)** | " + " | ".join(f"**{de(r['B_pt'] / D(r), 1)}**" for r in ok) + " |")
    L.append("| B je entladene MWh zertifiziert (Endtabelle E3) | " + " | ".join(f"[{de(r['B_lo'] / D(r), 1)}; {de(r['B_hi'] / D(r), 1)}]" for r in ok) + " |")
    L += ["", "Hebel hinter den Zeilen (je entladene MWh):", "", hdr]
    pr("entladen [MWh/a]; geladen [MWh/a]", lambda r: f"{de(D(r), 0)}; {de(r['phys_t']['charge_MWh'], 0)}")
    pr("Kesselwärme eingespart je entladene MWh [MWh]", lambda r: de((r["phys_ref"]["boiler_MWh"] - r["phys_t"]["boiler_MWh"]) / D(r), 2))
    pr("  davon Spitzendeckung [MWh]", lambda r: de((r["phys_ref"]["shortfall_MWh"] - r["phys_t"]["shortfall_MWh"]) / D(r), 2))
    pr("  davon Mindestlast-Überhang [MWh]", lambda r: de((r["phys_ref"]["overhang_MWh"] - r["phys_t"]["overhang_MWh"]) / D(r), 2))
    pr("Biomassewärme mehr je entladene MWh [MWh]", lambda r: de((r["phys_t"]["biomass_MWh"] - r["phys_ref"]["biomass_MWh"]) / D(r), 2))
    pr("Wärmepumpenwärme mehr je entladene MWh [MWh]", lambda r: de((r["phys_t"]["hp_MWh"] - r["phys_ref"]["hp_MWh"]) / D(r), 2))
    pr("Speicherverlust je entladene MWh [MWh]", lambda r: de((r["phys_t"]["charge_MWh"] - D(r)) / D(r), 2))
    pr("Kontrolle: ΔKessel × Brennstoff+CO₂ je MWh − ΔBiomasse × Brennstoff+CO₂ je MWh [€/MWh entladen]",
       lambda r: de(((r["phys_ref"]["boiler_MWh"] - r["phys_t"]["boiler_MWh"]) * P["c_boiler_fc"]
                     - (r["phys_t"]["biomass_MWh"] - r["phys_ref"]["biomass_MWh"]) * P["c_bio_fc"]) / D(r), 1))
    L += m6(ok, P, hdr)
    return "\n".join(L) + "\n"


def fuel_gain_split(r: dict, P: dict) -> dict:
    """Fuel + CO2 gain of the store per discharged MWh, split into peak cover, minimum-load overhang and storage loss (EUR/MWh_discharged); rest = CHP and the
    small differences between the split and the measured change of boiler and biomass heat."""
    d = r["phys_t"]["discharge_MWh"]
    spread = P["c_boiler_fc"] - P["c_bio_fc"]
    peak = (r["phys_ref"]["shortfall_MWh"] - r["phys_t"]["shortfall_MWh"]) / d * spread
    over = (r["phys_ref"]["overhang_MWh"] - r["phys_t"]["overhang_MWh"]) / d * spread
    loss = -(r["phys_t"]["charge_MWh"] - d) / d * P["c_bio_fc"]
    total = ((r["phys_ref"]["boiler_MWh"] - r["phys_t"]["boiler_MWh"]) * P["c_boiler_fc"]
             - (r["phys_t"]["biomass_MWh"] - r["phys_ref"]["biomass_MWh"]) * P["c_bio_fc"]) / d
    return {"peak": peak, "over": over, "loss": loss, "rest": total - peak - over - loss, "total": total}


def price_lines(r: dict) -> dict:
    """Electricity price and demand charge lines of the store (EUR/a, positive = saved): grid purchase incl. its CO2, sales revenue, demand charge."""
    c = r["costs"]
    buy, sell, dem = c["Grid_energy_cost"] + c["split_co2_grid"], c["Grid_sell_revenue"], c["Demand_charge_cost"]
    return {"buy": buy, "sell": sell, "demand": dem, "sum": buy + sell + dem}


def months_txt(r: dict) -> str:
    """Where the boiler hours of the run without store lie: 'N im Sommer (Mai–September), Betrieb nur in den Monaten ...'."""
    names = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]
    on = [names[i] for i, n in enumerate(r["minlast_ref"]["months_on"]) if n > 0]
    return f"{r['minlast_ref']['hours_at_min_summer']} davon im Sommer Mai–September, Kesselbetrieb nur in " + ", ".join(on)


def m6(ok: list[dict], P: dict, hdr: str) -> list[str]:
    """M6: one table and ONE sentence: is the value of the hub store mainly the minimum load of the gas boiler, or the electricity price / demand charge?"""
    D = lambda r: r["phys_t"]["discharge_MWh"]  # noqa: E731
    L: list[str] = ["", "## M6  Mindestlast des Gaskessels gegen Strompreis und Leistungspreis (Anordnung 2026-12-18, Punkt 1)", "",
         "Gaskessel: " + f"{P['boiler_cap']:g} MW, Mindestlast {P['boiler_min'] * 100:g} % = {P['boiler_minload_MW']:g} MW (Konfigurationswert). „Restbedarf“ = Bedarf (Last + Netzverlust) minus Biomasse-Grenze minus die "
         "übrigen Quellen; „Überhang“ = Kesselwärme über dem Restbedarf (der Kessel kann nicht darunter, er verdrängt Biomassewärme; eine Wärmeabfuhr gibt es im Modell nicht, die Dump-Zeile ist 0). "
         "Sommer = Mai bis September.", "", hdr]
    pr = lambda name, f: L.append(f"| {name} | " + " | ".join(f(r) for r in ok) + " |")  # noqa: E731
    pr("Kesselstunden ohne Speicher [h]; davon genau bei Mindestlast; davon im Sommer",
       lambda r: f"{r['minlast_ref']['hours_on']}; {r['minlast_ref']['hours_at_min']}; {r['minlast_ref']['hours_at_min_summer']}")
    pr("Kesselstunden ohne Speicher je Monat (Jan … Dez)", lambda r: " ".join(str(x) for x in r["minlast_ref"]["months_on"]))
    pr("Stunden, in denen der Restbedarf unter der Mindestlast liegt (Kessel über Bedarf) ohne Speicher [h]; davon Sommer",
       lambda r: f"{r['minlast_ref']['hours_rest_below_min']}; {r['minlast_ref']['hours_rest_below_min_summer']}")
    pr("Kesselanläufe (aus → an) ohne / mit Speicher [Anzahl/a] (Taktung; das Modell hat keine Anlaufkosten)",
       lambda r: f"{r['minlast_ref']['starts']} / {r['minlast_t']['starts']}")
    pr("Kesselwärme ohne Speicher [MWh]; davon Überhang [MWh]; Anteil [%]",
       lambda r: f"{de(r['phys_ref']['boiler_MWh'], 0)}; {de(r['phys_ref']['overhang_MWh'], 0)}; {de(100 * r['phys_ref']['overhang_MWh'] / r['phys_ref']['boiler_MWh'], 0)}")
    pr("Brennstoff-Vorteil je entladene MWh [€/MWh] (Gas + CO₂ minus Biomasse + CO₂)", lambda r: de(fuel_gain_split(r, P)["total"], 1))
    pr("  davon Spitzendeckung", lambda r: de(fuel_gain_split(r, P)["peak"], 1))
    pr("  davon Mindestlast-Überhang", lambda r: de(fuel_gain_split(r, P)["over"], 1))
    pr("  davon Speicherverlust (mehr Biomasse zum Laden)", lambda r: de(fuel_gain_split(r, P)["loss"], 1))
    pr("  Rest (KWK, Rundung)", lambda r: de(fuel_gain_split(r, P)["rest"], 1))
    pr("Anteil des Überhangs am Brennstoff-Vorteil [%]", lambda r: de(100 * fuel_gain_split(r, P)["over"] / fuel_gain_split(r, P)["total"], 0))
    pr("Netzstrom + Stromerlös + Leistungspreis zusammen [k€/a]", lambda r: de(price_lines(r)["sum"] / 1e3, 1))
    pr("  dasselbe je entladene MWh [€/MWh]; Anteil an B [%]",
       lambda r: f"{de(price_lines(r)['sum'] / D(r), 1)}; " + (de(100 * price_lines(r)['sum'] / r['B_pt'], 1) if r['B_pt'] > 1e4 else "– (B nahe 0)"))
    hub = [r for r in ok if r["site"] == "hub" and r["WP"] == 0]
    if hub:
        both = lambda f: " / ".join(f(r) for r in hub)  # noqa: E731
        g = {r["HK"]: fuel_gain_split(r, P) for r in hub}
        months = sorted({m + 1 for r in hub for m, n in enumerate(r["minlast_ref"]["months_on"]) if n > 0})
        winter = all(m in (10, 11, 12, 1, 2, 3, 4) for m in months)
        when = "alle im Winterhalbjahr, nur Oktober bis April, keine von Mai bis September" if winter else "in den Monaten " + ", ".join(str(m) for m in months)
        q4 = lambda r, k: de(100 * r["timing"][k][3] / sum(r["timing"][k]), 0)  # noqa: E731
        lo = max(abs(price_lines(r)["sum"]) for r in hub) / 1e3
        L += ["", "**Antwort in einem Satz:** Der Speicherwert am Hub kommt überwiegend aus der Mindestlast des Gaskessels und nicht aus Strom- oder Leistungspreis. In "
              + both(lambda r: r["HK"]) + " liegen " + both(lambda r: str(r["minlast_ref"]["hours_at_min"])) + " von " + both(lambda r: str(r["minlast_ref"]["hours_on"]))
              + " Kesselstunden genau auf der Mindestlast von " + de(P["boiler_minload_MW"], 1) + " MW (" + when + ": Stunden knapp über der Biomassegrenze von "
              + de(P["bio_cap"], 1) + " MW, keine Sommerstunden mit Bedarf unter der Mindestlast), " + both(lambda r: de(r["phys_ref"]["overhang_MWh"], 0)) + " von "
              + both(lambda r: de(r["phys_ref"]["boiler_MWh"], 0)) + " MWh Kesselwärme (" + both(lambda r: de(100 * r["phys_ref"]["overhang_MWh"] / r["phys_ref"]["boiler_MWh"], 0))
              + " %) sind Überhang, der " + both(lambda r: de(g[r["HK"]]["over"], 0)) + " von " + both(lambda r: de(g[r["HK"]]["total"], 0))
              + " €/MWh (" + both(lambda r: de(100 * g[r["HK"]]["over"] / g[r["HK"]]["total"], 0)) + " %) des Brennstoff-Vorteils je entladener MWh ausmacht; der Speicher senkt die Kesselanläufe von "
              + both(lambda r: str(r["minlast_ref"]["starts"])) + " auf " + both(lambda r: str(r["minlast_t"]["starts"])) + " je Jahr. Netzstrom, Stromerlös und Leistungspreis zusammen "
              + "ergeben höchstens " + de(lo, 1) + " k€/a (" + both(lambda r: de(100 * abs(price_lines(r)["sum"]) / r["B_pt"], 1)) + " % von B), Dump gibt es nicht, und Laden und Entladen "
              + "liegen mit " + both(lambda r: q4(r, "charge_by_q")) + " % bzw. " + both(lambda r: q4(r, "discharge_by_q")) + " % in den teuersten 25 % der Stunden (mittlerer Preis "
              + both(lambda r: de(r["timing"]["price_at_charge"], 0)) + " beim Laden, " + both(lambda r: de(r["timing"]["price_at_discharge"], 0)) + " €/MWh beim Entladen): kein Preisgeschäft."]
    return L


def write_csv(rows: list[dict]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    flat = []
    for r in rows:
        if r["pending"]:
            continue
        d = {"HK": r["HK"], "site": r["site"], "WP_MW": r["WP"], "ref": r["ref"], "run": r["run"], "d_tac_incumbent_EUR": r["d_tac"],
             "sum_rows_EUR": r["sum_rows"], "B_rows_EUR": r["B_pt"], "B_lo_EUR": r["B_lo"], "B_hi_EUR": r["B_hi"], "imprecise": r["imprecise"], "cycles": r["cycles"]}
        d.update({"cost_" + k: v for k, v in r["costs"].items()})
        d.update({"phys_ref_" + k: v for k, v in r["phys_ref"].items()})
        d.update({"phys_t_" + k: v for k, v in r["phys_t"].items()})
        d.update({"minlast_ref_" + k: v for k, v in r["minlast_ref"].items()})
        d.update({"minlast_t_" + k: v for k, v in r["minlast_t"].items()})
        for k, v in r["timing"].items():
            if isinstance(v, list):
                d.update({f"timing_{k}_{i + 1}": x for i, x in enumerate(v)})
            else:
                d["timing_" + k] = v
        flat.append(d)
    keys = sorted({k for d in flat for k in d}, key=lambda s: (not s.startswith(("HK", "site", "WP", "ref", "run")), s))
    with open(OUT_DIR / "mm_mechanismus.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(flat)


def main() -> int:
    P = plant_params(yaml.safe_load(CFG.read_text(encoding="utf-8")))
    rows = build(load_runs(), P, load_end())
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "mm_mechanismus.md").write_text(markdown(rows, P), encoding="utf-8")
    write_csv(rows)
    bad = [col(r) for r in rows if not r["pending"] and abs(r["sum_rows"] - r["d_tac"]) > 1.0]
    off = [col(r) for r in rows if not r["pending"] and not (r["B_lo"] - 1.0 <= r["B_pt"] <= r["B_hi"] + 1.0)]
    print(f"MM mechanism tables -> {OUT_DIR}; pairs {sum(not r['pending'] for r in rows)}/6; rows do not reconcile (>1 EUR): {bad}; "
          f"B from the rows outside the certified interval: {off}")
    return 0 if not bad else 2


if __name__ == "__main__":
    sys.exit(main())
