"""v16 tables and supplement (NO SOLVER): LaTeX (booktabs, no vertical rules) and CSV generated from the result tables, nothing typed in (R1).

Main text (manuscript numbers Table 2 to 4):  T1 parameters, T2 networks and generators, T3 all storage points.
Supplement:  S1 exchanger-cost sensitivity, S2 discharge mode and 100 MW connection, S3 values without the cycling penalty (point estimates), S4 full cost rows,
S5 interval width per run against tolerance, S6 DHN-B mechanism (boiler hours at minimum load, starts).
Intervals are rounded outward (v16.1 rule 3). Scenario codes never appear in the output (R5).
Output: results/paper2_figures/v16/tables/*.tex and *.csv.      usage: python scripts/paper_2/figures_v16/build_tables_v16.py
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _data_v16 as dv  # noqa: E402

OUT = dv.FIG_OUT / "tables"
NL = chr(10)
LEVEL = {"HK0": "measured", "HK2": "lowered supply, 45 °C return", "HK2RL40": "lowered supply, 40 °C return", "HK2RL35": "lowered supply, 35 °C return"}
NET = {"SB": "DHN-A", "MM": "DHN-B"}
SITE = {"none": "no store", "hub": "hub TES", "source": "HP-coupled TES"}
SUFFIX = {"minlast0": "boiler minimum load 0 %", "minlast25": "boiler minimum load 25 %", "plus30": "profile-filled demand +30 %", "minus30": "profile-filled demand −30 %",
          "100MW": "connection 100 MW", "mask": "direct discharge only (≤ 92 °C)", "FL": "feed-line factor 2.5"}


def rd(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8", encoding_errors="replace")


NNBSP = "\u202f"


def to_tex(cell: str) -> str:
    """plain unicode cell -> LaTeX."""
    s = str(cell)
    s = re.sub(r"([A-Za-z])_([A-Za-z0-9]+)", lambda m: m.group(1) + "$_{" + m.group(2) + "}$", s)
    for a, b in (("&", r"\&"), ("%", r"\%"), ("#", r"\#"), (NNBSP, r"\,"), (" °C", r"\,$^\circ$C"), ("°C", r"$^\circ$C"), ("−", "$-$"), ("≤", r"$\leq$"), ("³", "$^3$"), ("₂", "$_2$"),
                 ("€", r"\texteuro{}"), ("Δ", r"$\Delta$"), ("η", r"$\eta$"), ("·", r"$\cdot$")):
        s = s.replace(a, b)
    return s


def num(v: float, nd: int = 0, sign: bool = False) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "–"
    s = f"{abs(v):,.{nd}f}".replace(",", NNBSP)
    return ("−" if v < 0 and float(s.replace(NNBSP, "")) != 0 else ("+" if sign and v > 0 else "")) + s


def iv(lo: float, hi: float, nd: int = 0, sign: bool = False) -> str:
    """[lo; hi] rounded outward."""
    f = 10 ** nd
    lo, hi = math.floor(lo * f + 1e-9) / f, math.ceil(hi * f - 1e-9) / f
    return f"[{num(lo, nd, sign)}; {num(hi, nd, sign)}]"



def verdict_word(lo: float, hi: float) -> str:
    if lo > 0:
        return "pays (resolved)"
    if hi < 0:
        return "does not pay (resolved)"
    return "not resolved"


def describe(rid: str) -> str:
    m = re.match(r"^(SB|MM)-(HK\w+?)-WP(\d+)-T(\d+)-(none|hub|source)(?:-(\w+))?$", rid)
    net, hk, wp, t, site, suf = m.groups()
    parts = [NET[net], LEVEL[hk], "with HP" if int(wp) > 0 else "without HP", SITE[site]]
    if suf:
        parts.append(SUFFIX.get(suf, suf))
    return ", ".join(parts)


def write_table(name: str, header: list[str], rows: list[list[str]], colfmt: str, note: str = "", longtable: bool = False, small: bool = True) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([[str(c).replace(NNBSP, " ") for c in r] for r in rows], columns=[h.replace(NNBSP, " ") for h in header]).to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8")
    lines = []
    if small:
        lines.append(r"\begingroup\small\setlength{\tabcolsep}{3.5pt}")
    hdr = " & ".join(to_tex(h) for h in header) + r" \\"
    if longtable:
        lines += [r"\begin{longtable}{" + colfmt + "}", r"\toprule", hdr, r"\midrule", r"\endhead"]
    else:
        lines += [r"\begin{tabular}{" + colfmt + "}", r"\toprule", hdr, r"\midrule"]
    for r in rows:
        lines.append(" & ".join(to_tex(c) for c in r) + r" \\")
    lines += [r"\bottomrule", r"\end{longtable}" if longtable else r"\end{tabular}"]
    if note:
        lines.append(r"\par\smallskip\noindent{\footnotesize " + to_tex(note) + "}")
    if small:
        lines.append(r"\endgroup")
    (OUT / f"{name}.tex").write_text(chr(10).join(lines) + chr(10), encoding="utf-8")



def main() -> None:
    runs = dv.load_runs()                                                                  # R2
    endA = rd(dv.V14_TABLES / "endtabelle.csv")
    endB = rd(dv.V15_TABLES / "endtabelle_mm.csv")
    net = rd(dv.V16_TABLES / "netzgroessen.csv")
    cfgA = yaml.safe_load((dv.ROOT / "configs/paper_2/Stadtbach_topo.yaml").read_text(encoding="utf-8"))
    cfgB = yaml.safe_load((dv.ROOT / "configs/paper_2/Memmingen_P2_base.yaml").read_text(encoding="utf-8"))
    tesA, tesB = cfgA["assets"]["tes_sb"], cfgB["assets"]["tes_main"]

    # ── T1 parameters ─────────────────────────────────────────────────────────
    def hub(e, hk, wp=0):
        return e[(e.HK == hk) & (e.site == "hub") & (e.WP_MW == wp)].iloc[0]
    rows = []

    def add(group, name, a, b, src=""):
        rows.append([group, name, a, b, src])
    geoA = pd.read_csv(dv.run_dir("SB-HK0-WP0-T146-hub", runs) / "geometry.csv")
    geoB = pd.read_csv(dv.run_dir("MM-HK0-WP0-T14-hub", runs) / "geometry.csv")
    for gdf in (geoA, geoB):
        assert "r_hd" in gdf.columns
    add("Storage geometry", "Hub TES heat capacity [MWh]", num(hub(endA, "HK0").E_MWh), num(hub(endB, "HK0").E_MWh), "end tables")
    for hk in ("HK0", "HK2", "HK2RL35"):
        a, b = hub(endA, hk), (hub(endB, hk) if hk in ("HK0", "HK2") else None)
        add("Storage geometry", f"Volume, {LEVEL[hk]} [m³]", num(a.V_m3), num(b.V_m3) if b is not None else "–", "end tables")
    for hk in ("HK0", "HK2", "HK2RL35"):
        a, b = hub(endA, hk), (hub(endB, hk) if hk in ("HK0", "HK2") else None)
        add("Storage geometry", f"Usable temperature difference ΔT_TES, {LEVEL[hk]} [K]", num(a.dT_K, 1), num(b.dT_K, 1) if b is not None else "–", "end tables")
    add("Storage geometry", "Effective height-to-diameter ratio [-]", num(float(geoA.r_hd.iloc[0]), 1), num(float(geoB.r_hd.iloc[0]), 1), "geometry of the run")
    add("Storage geometry", "Charge / discharge efficiency [-]", f"{tesA['eff_charge']:.2f} / {tesA['eff_discharge']:.2f}", f"{tesB['eff_charge']:.2f} / {tesB['eff_discharge']:.2f}", "network configuration")
    add("Storage geometry", "Standing loss factor per hour [-]", f"{tesA['loss_hour']:.4f}", f"{tesB['loss_hour']:.4f}", "network configuration")
    add("Storage geometry", "Connection power [MW]", num(hub(endA, "HK0").cap_asrun_MW, 1), num(hub(endB, "HK0").cap_asrun_MW, 1), "end tables")
    for hk in ("HK0", "HK2", "HK2RL35"):
        a, b = hub(endA, hk), (hub(endB, hk) if hk in ("HK0", "HK2") else None)
        add("Cost", f"Tank price at this volume, {LEVEL[hk]} [€/m³]", num(a.tank_EUR_per_m3), num(b.tank_EUR_per_m3) if b is not None else "–", "end tables")
    add("Cost", "Cycling penalty [€/MWh]", num(tesA["cycling_cost_eur_per_mwh"], 1), num(tesB["cycling_cost_eur_per_mwh"], 1), "network configuration")
    add("Annuity", "Discount rate [-]", f"{cfgA['investment']['discount_rate']:.2f}", f"{cfgB['investment']['discount_rate']:.2f}", "network configuration")
    add("Annuity", "Lifetime of the store [a]", num(tesA["lifetime_years"]), num(tesB["lifetime_years"]), "network configuration")
    add("Annuity", "Annuity factor incl. fixed O&M share [1/a]", f"{hub(endA, 'HK0').f_annuity:.4f}", f"{hub(endB, 'HK0').f_annuity:.4f}", "end tables")
    hpA, hpB = cfgA["heat_pumps"]["cop"], cfgB["heat_pumps"]["cop"]
    hptA, hptB = cfgA["heat_pumps"]["types"]["standard"], cfgB["heat_pumps"]["types"]["standard"]
    add("Heat pump", "Size in the with-HP cases [MW]", num(endA[endA.WP_MW > 0].WP_MW.iloc[0]), num(endB[endB.WP_MW > 0].WP_MW.iloc[0]), "end tables")
    add("Heat pump", "Heat input of the HP", "waste heat", "ambient air", "network configuration")
    add("Heat pump", "Quality factor η / F_Q [-]", f"{hptA['eta']:.2f} / {hptA['FQ']:.2f}", f"{hptB['eta']:.2f} / {hptB['FQ']:.2f}", "network configuration")
    add("Heat pump", "COP model: ΔT / ΔT_pp [K]", f"{hpA['deltaT_K']:.0f} / {hpA['deltaTpp_K']:.0f}", f"{hpB['deltaT_K']:.0f} / {hpB['deltaTpp_K']:.0f}", "network configuration")
    for hk in ("HK0", "HK2", "HK2RL35"):
        a = runs.loc[f"SB-{hk}-WP8-T0-none", "HP_SCOP"]
        b = runs.loc[f"MM-{hk}-WP1-T0-none", "HP_SCOP"] if f"MM-{hk}-WP1-T0-none" in runs.index else float("nan")
        add("Heat pump", f"Seasonal COP, {LEVEL[hk]} [-]", num(float(a), 2), num(float(b), 2), "run table")
    add("Prices", "Gas / biomass price [€/MWh fuel]", f"{cfgA['fuels']['gas']['price_eur_mwh']:.1f} / {cfgA['fuels']['biomass']['price_eur_mwh']:.1f}", f"{cfgB['fuels']['gas']['price_eur_mwh']:.1f} / {cfgB['fuels']['biomass']['price_eur_mwh']:.1f}", "network configuration")
    add("Prices", "Waste heat [€/MWh]", num(cfgA["fuels"]["waste_heat"]["price_eur_mwh"], 1), "–", "network configuration")
    add("Prices", "CO₂ price [€/t]", num(cfgA["costs"]["co2_price_eur_per_t"]), num(cfgB["costs"]["co2_price_eur_per_t"]), "network configuration")
    add("Prices", "Grid fee [€/MWh] / demand charge [€/(MW·a)]", f"{cfgA['grid']['gridcost_eur_mwh']:.1f} / {cfgA['grid']['demand_charge_eur_per_mw_y']:,.0f}".replace(",", NNBSP),
        f"{cfgB['grid']['gridcost_eur_mwh']:.1f} / {cfgB['grid']['demand_charge_eur_per_mw_y']:,.0f}".replace(",", NNBSP), "network configuration")
    tol = {p_: sorted(set(float(x) for x in runs[runs.index.str.startswith(p_)].tolerance_pct.dropna())) for p_ in ("SB", "MM")}
    add("Certification", "Relative width tolerance of the interval [%]", ", ".join(f"{x:.2f}" for x in tol["SB"]), ", ".join(f"{x:.2f}" for x in tol["MM"]), "run table")
    add("Certification", "Operating year [h]", num(8760), num(8760), "")
    write_table("Table_2_parameters", ["Group", "Parameter", "DHN-A", "DHN-B"], [r[:4] for r in rows], "llrr",
                note="Origin of the values: end tables of the study, network configurations and run table; every value is read from these files.")

    # ── T2 networks and generators ───────────────────────────────────────────────
    def val(network, quantity, level="measured"):
        r = net[(net.network == network) & (net.quantity == quantity) & (net.level == level)] if "network" in net.columns else None
        return r
    nq = net.copy()
    nq["network"] = nq["net"]
    del nq["net"]
    net = nq

    def one(network, quantity, level):
        r = net[(net.network == network) & (net.quantity == quantity) & (net.level == level)]
        return float(r.value.iloc[0]) if len(r) else float("nan")
    rows2 = []
    for q, lab, nd, unit in (("nodes in model", "Nodes", 0, ""), ("pipes in model", "Pipes", 0, ""), ("independent loops of the model graph (0 = tree)", "Independent loops (0 = tree)", 0, ""),
                             ("consumer heat D_a [GWh/a]", "Consumer heat D_a [GWh/a]", 1, ""), ("network losses [GWh/a]", "Network losses, measured [GWh/a]", 1, ""),
                             ("peak consumer demand [MW]", "Peak consumer demand [MW]", 1, ""), ("P_peak incl. losses [MW]", "P_peak incl. losses, measured [MW]", 1, "")):
        lvl = "all" if q in ("nodes in model", "pipes in model", "independent loops of the model graph (0 = tree)") else "measured"
        rows2.append([lab, num(one("DHN-A", q, lvl), nd), num(one("DHN-B", q, lvl), nd)])
    gens = (("GCHP", "GCHP [MW]"), ("WI", "WI [MW]"), ("GT", "GT [MW]"), ("BCHP", "BCHP [MW]"), ("GB", "GB [MW]"), ("EB (existing)", "EB, existing [MW]"), ("BM (biomass)", "BM (biomass boiler) [MW]"), ("CHP", "CHP (gas engine) [MW]"))
    for tag, lab in gens:
        qa, qb = f"installed {tag} [MW]", f"installed {tag} [MW]"
        a, b = one("DHN-A", qa, "all"), one("DHN-B", qb, "all")
        pa = one("DHN-A", f"installed {tag} [% of P_peak incl. losses, measured]", "measured")
        pb = one("DHN-B", f"installed {tag} [% of P_peak incl. losses, measured]", "measured")
        if math.isnan(a) and math.isnan(b):
            continue
        rows2.append([lab, (num(a, 1) + f" ({num(pa, 1)} %)") if not math.isnan(a) else "–", (num(b, 1) + f" ({num(pb, 1)} %)") if not math.isnan(b) else "–"])
    write_table("Table_3_networks", ["Quantity", "DHN-A", "DHN-B"], rows2, "lrr",
                note="Percentages in brackets: installed capacity as a share of the peak P_peak (hourly peak of injected heat incl. network losses) of the measured level. Both models are trees.")

    # ── T3 all storage points ─────────────────────────────────────────────────────
    rows3 = []
    for e, pre in ((endA, "SB"), (endB, "MM")):
        e = e.copy()
        e["lvl"] = e.HK.map(lambda s: ["HK0", "HK2", "HK2RL35"].index(s))
        for _, r in e.sort_values(["lvl", "WP_MW", "site"]).iterrows():
            corner = "Ecke" in str(r.status)
            lo, hi = r.S_T_lo / 1e3, r.S_T_hi / 1e3
            b_txt = "–" if corner or pd.isna(r.B_lo) else iv(r.B_lo / 1e3, r.B_hi / 1e3, 1)
            rows3.append([NET[pre], (LEVEL[r.HK]), "with HP" if r.WP_MW > 0 else "without HP", "hub" if r.site == "hub" else "HP-coupled", num(r.E_MWh), num(r.V_m3), num(r.dT_K, 1), b_txt,
                          num(r.A_tank_EUR / 1e3, 1), num(r.A_conn_EUR / 1e3, 1), iv(lo, hi, 1, sign=True), ("analytic corner" if corner else verdict_word(lo, hi)),
                          ("–" if corner or pd.isna(r.cycles_per_a) else num(r.cycles_per_a))])
    write_table("Table_4_storage_points", ["Network", "Level", "HP", "Store", "E [MWh]", "V [m³]", "ΔT_TES [K]", "B [k€/a]", "A_tank [k€/a]", "A_conn [k€/a]", "S_T [k€/a]", "Verdict", "Cycles/a"],
                rows3, "lllllrrrrrrll",
                note="Intervals are certified bounds rounded outward; B = operating value, A_tank and A_conn = annuities of the tank and the connection, S_T = B − A_tank − A_conn. Analytic corner: HP-coupled store without HP (no run).")

    # ── S1 exchanger-cost sensitivity ─────────────────────────────────────────────
    rows = []
    pts = (("DHN-A", endA, "HK0", 8), ("DHN-A", endA, "HK2", 8), ("DHN-A", endA, "HK2", 0), ("DHN-B", endB, "HK0", 0))
    for nm, e, hk, wp in pts:
        r = hub(e, hk, wp)
        cells = []
        for c_hx in (0, 10, 20, 30):                                                         # k€ per MW of used connection power, annuity factor of the end table
            shift = c_hx * 1e3 * r.P_used_MW * r.f_annuity
            cells.append(iv((r.S_T_lo - shift) / 1e3, (r.S_T_hi - shift) / 1e3, 1, sign=True))
        rows.append([nm, (LEVEL[hk]), "with HP" if wp else "without HP", num(r.P_used_MW, 1)] + cells)
    write_table("Table_S1_exchanger_cost", ["Network", "Level", "HP", "P_used [MW]", "no exchanger", "+10 k€/MW", "+20 k€/MW", "+30 k€/MW"], rows, "lllrrrrr",
                note="S_T [k€/a] at the hub when an exchanger cost c_HX is added per MW of used connection power (shift = c_HX · P_used · f, with the annuity factor f of Table 2); no new run.")

    # ── S2 discharge mode and 100 MW ──────────────────────────────────────────────
    ids = (("SB-HK2-WP0-T146-hub", "standard (preheating allowed), 50 MW"), ("SB-HK2-WP0-T146-hub-mask", "direct discharge only (≤ 92 °C), 50 MW"), ("SB-HK2-WP0-T146-hub-100MW", "standard, connection 100 MW"))
    base = runs.loc[ids[0][0]]
    rows = []
    for rid, lab in ids:
        r = runs.loc[rid]
        d_lo, d_hi = (r.LB_EUR - base.UB_EUR) / 1e3, (r.UB_EUR - base.LB_EUR) / 1e3
        rows.append([(lab), iv(r.LB_EUR / 1e3, r.UB_EUR / 1e3, 1), "–" if rid == ids[0][0] else iv(d_lo, d_hi, 1, sign=True), num(r.width_pct, 3), num(r.TES_cycles, 0)])
    write_table("Table_S2_discharge_mode", ["Variant (DHN-A, lowered supply, 45 °C return, without HP, hub TES)", "Total annualised cost [k€/a]", "Difference to the standard point [k€/a]", "Width [%]", "Cycles/a"], rows, "lrrrr",
                note="Difference of intervals [LB_a − UB_b; UB_a − LB_b]; all points with the same tank and prices.")

    # ── S3 without cycling penalty ────────────────────────────────────────────────
    rows = []
    for nm, e in (("DHN-A", endA), ("DHN-B", endB)):
        for _, r in e.iterrows():
            if "Ecke" in str(r.status):
                continue
            rows.append([nm, (LEVEL[r.HK]), "with HP" if r.WP_MW > 0 else "without HP", "hub" if r.site == "hub" else "HP-coupled", num(r.Strafe_EUR / 1e3, 1), num(r.S_T_pt_with_penalty_EUR / 1e3, 1, True),
                         num(r.S_T_pt_without_penalty_EUR / 1e3, 1, True)])
    write_table("Table_S3_without_cycling_penalty", ["Network", "Level", "HP", "Store", "Penalty paid [k€/a]", "S_T with penalty [k€/a]", "S_T without penalty [k€/a]"], rows, "lllrrrr",
                note="Point estimates of the best solution found, not certified bounds.")

    # ── S4 full cost rows ──────────────────────────────────────────────────────────
    kz = rd(dv.V15_TABLES / "kostenzeilen.csv")
    EN = {"Brennstoff": "Fuel", "CO₂": "CO₂", "Netzbezug": "Grid purchase", "Stromerlös (Erlös negativ)": "Electricity sales", "Leistungspreis": "Demand charge",
          "Betrieb variabel (O&M)": "Variable O&M", "Betrieb fix (O&M)": "Fixed O&M", "Investition (Tank, Anschluss, Wärmepumpe; annuitätisch)": "Investment (annuities)",
          "Zyklenstrafe": "Cycling penalty", "Anfahren": "Start-up", "Dump": "Dump", "übrige Zeilen": "Other rows", "Summe = UB_ref − UB_Speicher": "Sum (reference minus store point)"}
    cols = [c for c in kz.columns if c in EN]
    rows = []
    for _, r in kz.iterrows():
        rows.append([NET[r.net], (describe(r.point).split(", ", 1)[1])] + [num(float(r[c]), 1, True) for c in cols])
    write_table("Table_S4_cost_rows", ["Network", "Point"] + [EN[c] for c in cols], rows, "ll" + "r" * len(cols),
                note="Cost rows [k€/a] of the best solution found (reference minus store point; positive = the store saves it), not certified bounds.", small=True)

    # ── S5 width per run ──────────────────────────────────────────────────────────
    rows = []
    for rid, r in runs.sort_index().iterrows():
        rows.append([(describe(rid)), num(r.width_pct, 3), num(r.tolerance_pct, 2), "within" if r.width_pct <= r.tolerance_pct else "above", r.point_status])
    write_table("Table_S5_width_per_run", ["Run", "Width (UB − LB)/UB [%]", "Tolerance [%]", "Width against tolerance", "Status"], rows, "lrrll", longtable=True,
                note="")

    # ── S6 DHN-B mechanism ─────────────────────────────────────────────────────────
    mm = rd(dv.V15_TABLES / "mm_mechanismus.csv")
    rows = []
    for _, r in mm.iterrows():
        rows.append([(LEVEL[r.HK]), "with HP" if r.WP_MW > 0 else "without HP", "hub" if r.site == "hub" else "HP-coupled", num(r.minlast_ref_boiler_MWh), num(r.minlast_t_boiler_MWh),
                     num(r.minlast_ref_hours_at_min), num(r.minlast_t_hours_at_min), num(r.minlast_ref_starts), num(r.minlast_t_starts)])
    write_table("Table_S6_dhn_b_mechanism", ["Level", "HP", "Store", "Boiler heat without store [MWh]", "Boiler heat with store [MWh]", "Hours at minimum load without store", "Hours at minimum load with store", "Starts without store", "Starts with store"], rows, "lllrrrrrr",
                note="DHN-B, gas boiler: heat, hours at its minimum load and starts, without the store (reference) and with the store.")
    print("tables written to", OUT)
    for p in sorted(OUT.glob("*.tex")):
        t = p.read_text(encoding="utf-8")
        hits = dv.forbidden_hits(t) + re.findall(r"HK0|HK2|RL3|RL4|WP0|WP8|T146|T14\b", t)
        print(f"  {p.name}: {len(t.splitlines())} lines, forbidden/code hits: {hits}")


if __name__ == "__main__":
    main()
