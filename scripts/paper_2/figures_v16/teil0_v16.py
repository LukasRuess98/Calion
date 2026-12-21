"""v16 Teil 0 (order 2026-12-21, NO SOLVER): inventory of the old figure files, network sizes, partial hedging per temperature level,
heat pump value per level (incl. the 40 degC return level that no table holds) and the rule-based week for F5a.

Reads result files only (runs_v14.csv, v14/v15 tables, hourly files of the runs, configs/paper_2 for installed capacities).
Writes docs/paper_2/agent_reports/v16/tables/{inventar_alt,netzgroessen,teilabsicherung,sw_je_stufe,woche_f5a}.{csv,md}
usage: python scripts/paper_2/figures_v16/teil0_v16.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _data_v16 as dv  # noqa: E402

ROOT, OUT = dv.ROOT, dv.V16_TABLES
LEVELS = ("HK0", "HK2", "HK2RL40", "HK2RL35")
LEVEL_NAME = {"HK0": "measured", "HK2": "lowered supply", "HK2RL40": "lowered supply, 40 C return", "HK2RL35": "lowered supply, 35 C return"}
EXPECT = {"teilabs": {("HK2", 0): (1.25, 1.30), ("HK2", 8): (0.63, 0.70)}, "sw_rl40": (541.0, 606.0)}


def sid(level: str, wp: int, tes: str) -> str:
    return f"SB-{level}-WP{wp}-T0-none" if tes == "none" else f"SB-{level}-WP{wp}-T146-hub"


# ──────────────────────────────── 0.1 inventory ────────────────────────────────
def inventory() -> list[dict]:
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    pat = [r"^scripts/paper_2/figures/(?!_style\.py)", r"^scripts/paper_2/f2_figures\.py$", r"^docs/paper_2/submission_pack/04_scripts/(fig_|gen_tables|_style)",
           r"^docs/paper_2/submission_pack/01_figures/", r"^docs/paper_2/figures/", r"^docs/paper_2/_archive/paper2_package/02_figures_tables/fig_"]
    names = re.compile(r"Stadtbach|Memmingen|Augsburg|Lechhausen|HKW|BMHKW|\bAVA\b|\bMAN\b|GT-Ost|\bj_[a-z0-9]+", re.I)
    rows = []
    for f in files:
        if not any(re.search(p, f) for p in pat):
            continue
        p = ROOT / f
        kind = {".py": "script", ".svg": "figure (svg)", ".pptx": "figure (pptx)", ".png": "figure (png)", ".pdf": "figure (pdf)"}.get(p.suffix, p.suffix)
        n_names = None
        if p.suffix in (".py", ".svg"):
            n_names = len(names.findall(p.read_text(encoding="utf-8", errors="replace")))
        name_in_filename = bool(names.search(p.name))
        if p.suffix == ".pptx":
            action = "report only (real names in file name), not renamed"
        elif p.suffix == ".py":
            action = "header line 'SUPERSEDED by v16' (nothing else changed)"
        else:
            action = "none (superseded, not deleted)"
        rows.append(dict(path=f, kind=kind, status="superseded by v16", names_in_content=n_names, names_in_filename=name_in_filename, action=action))
    return rows


# ──────────────────────────────── 0.2 network sizes ────────────────────────────────
def net_sizes(runs: pd.DataFrame) -> tuple[list[dict], dict]:
    rows, info = [], {}
    cfgA = yaml.safe_load(open(ROOT / "configs/paper_2/Stadtbach_topo.yaml", encoding="utf-8"))["assets"]
    cfgB = yaml.safe_load(open(ROOT / "configs/paper_2/Memmingen_P2_base.yaml", encoding="utf-8"))["assets"]

    def block(net: str, level_runs: dict[str, str]):
        res = {}
        for lvl, rid in level_runs.items():
            h = dv.hourly(rid, runs)
            dem, loss = h["Q_demand_total_MW"], h["Q_loss_total_MW"]
            res[lvl] = dict(D=dem.sum() / 1e3, L=loss.sum() / 1e3, Pdem=dem.max(), Ptot=(dem + loss).max(),
                            P999=float((dem + loss).quantile(0.999)), P999d=float(dem.quantile(0.999)), n=len(h))
        return res

    A = block("A", {l: sid(l, 0, "none") for l in LEVELS})
    B = block("B", {"HK0": "MM-HK0-WP0-T0-none", "HK2": "MM-HK2-WP0-T0-none"})
    info["A"], info["B"] = A, B
    # node / pipe counts from the run files
    for net, rid in (("A", sid("HK0", 0, "none")), ("B", "MM-HK0-WP0-T0-none")):
        d = dv.run_dir(rid, runs)
        ns = pd.read_csv(d / "nodes_summary.csv")
        pp = pd.read_csv(d / "pipes.csv")
        G = nx.MultiGraph()
        G.add_nodes_from(ns["node_id"])
        G.add_edges_from(zip(pp["from"], pp["to"]))
        comp = nx.number_connected_components(G)
        info[f"nodes{net}"] = dict(total=len(ns), **ns["node_type"].value_counts().to_dict(), pipes=len(pp), components=comp,
                                   loops=G.number_of_edges() - G.number_of_nodes() + comp)
    ref = A["HK0"]["Ptot"]
    caps = {"GCHP": cfgA["hkw"]["capacity_mw"], "WI": cfgA["ava_feed"]["capacity_mw"], "GT": cfgA["gtost"]["capacity_mw"],
            "BCHP": cfgA["bmhkw"]["capacity_mw"], "GB": cfgA["hws_boiler"]["capacity_mw"] + cfgA["hww_boiler"]["capacity_mw"],
            "EB (existing)": cfgA["p2h_existing"]["capacity_mw"]}
    info["capsA"] = caps
    rev = {"GCHP": 0.68, "WI": 0.24, "GT": 0.19, "BCHP": 0.08, "GB": 0.21, "EB (existing)": 0.053}
    info["rev"] = rev
    for lvl in LEVELS:
        a = A[lvl]
        rows.append(dict(net="DHN-A", quantity="consumer heat D_a [GWh/a]", level=LEVEL_NAME[lvl], value=round(a["D"], 3), source=f"dispatch_hourly.csv Q_demand_total_MW, run {sid(lvl, 0, 'none')}"))
        rows.append(dict(net="DHN-A", quantity="network losses [GWh/a]", level=LEVEL_NAME[lvl], value=round(a["L"], 3), source="dispatch_hourly.csv Q_loss_total_MW"))
        rows.append(dict(net="DHN-A", quantity="D_a incl. losses [GWh/a]", level=LEVEL_NAME[lvl], value=round(a["D"] + a["L"], 3), source="sum"))
        rows.append(dict(net="DHN-A", quantity="peak consumer demand [MW]", level=LEVEL_NAME[lvl], value=round(a["Pdem"], 2), source="max hourly Q_demand_total_MW"))
        rows.append(dict(net="DHN-A", quantity="P_peak incl. losses [MW]", level=LEVEL_NAME[lvl], value=round(a["Ptot"], 2), source="max hourly (Q_demand_total_MW + Q_loss_total_MW)"))
        rows.append(dict(net="DHN-A", quantity="99.9th percentile incl. losses [MW]", level=LEVEL_NAME[lvl], value=round(a["P999"], 2), source="hourly quantile"))
    rows.append(dict(net="DHN-A", quantity="nodes in model", level="all", value=info["nodesA"]["total"], source="nodes_summary.csv"))
    rows.append(dict(net="DHN-A", quantity="pipes in model", level="all", value=info["nodesA"]["pipes"], source="pipes.csv"))
    rows.append(dict(net="DHN-A", quantity="independent loops of the model graph (0 = tree)", level="all", value=info["nodesA"]["loops"], source="networkx on pipes.csv"))
    for k, v in caps.items():
        rows.append(dict(net="DHN-A", quantity=f"installed {k} [MW]", level="all", value=v, source="configs/paper_2/Stadtbach_topo.yaml assets"))
        rows.append(dict(net="DHN-A", quantity=f"installed {k} [% of P_peak incl. losses, measured]", level="measured", value=round(100 * v / ref, 1), source="capacity / P_peak"))
        rows.append(dict(net="DHN-A", quantity=f"installed {k} [% of P_peak, review paper]", level="review", value=round(100 * rev[k], 1), source="review paper as quoted in order v16 Teil 0.2"))
        rows.append(dict(net="DHN-A", quantity=f"P_peak implied by the review share for {k} [MW]", level="review", value=round(v / rev[k], 1), source="capacity / review share"))
    h0 = dv.hourly(sid("HK0", 0, "none"), runs)
    pa = pd.read_csv(dv.run_dir(sid("HK0", 0, "none"), runs) / "dispatch_per_asset.csv")
    rows.append(dict(net="DHN-A", quantity="max hourly GB output (both boilers together) [MW]", level="measured", value=round(float((pa.HWS_BOILER_MW + pa.HWW_BOILER_MW).max()), 1), source="dispatch_per_asset.csv"))
    for lvl in ("HK0", "HK2"):
        b = B[lvl]
        rows.append(dict(net="DHN-B", quantity="consumer heat D_a [GWh/a]", level=LEVEL_NAME[lvl], value=round(b["D"], 3), source="dispatch_hourly.csv Q_demand_total_MW"))
        rows.append(dict(net="DHN-B", quantity="network losses [GWh/a]", level=LEVEL_NAME[lvl], value=round(b["L"], 3), source="dispatch_hourly.csv Q_loss_total_MW"))
        rows.append(dict(net="DHN-B", quantity="D_a incl. losses [GWh/a]", level=LEVEL_NAME[lvl], value=round(b["D"] + b["L"], 3), source="sum"))
        rows.append(dict(net="DHN-B", quantity="peak consumer demand [MW]", level=LEVEL_NAME[lvl], value=round(b["Pdem"], 3), source="max hourly Q_demand_total_MW"))
        rows.append(dict(net="DHN-B", quantity="P_peak incl. losses [MW]", level=LEVEL_NAME[lvl], value=round(b["Ptot"], 3), source="max hourly sum"))
    rows.append(dict(net="DHN-B", quantity="nodes in model", level="all", value=info["nodesB"]["total"], source="nodes_summary.csv"))
    rows.append(dict(net="DHN-B", quantity="pipes in model", level="all", value=info["nodesB"]["pipes"], source="pipes.csv"))
    rows.append(dict(net="DHN-B", quantity="independent loops of the model graph (0 = tree)", level="all", value=info["nodesB"]["loops"], source="networkx on pipes.csv"))
    refB = B["HK0"]["Ptot"]
    capsB = {"BM (biomass)": cfgB["biomass_main"]["capacity_mw"], "GB": cfgB["gasboiler_main"]["capacity_mw"], "CHP": cfgB["chp_main"]["capacity_mw"]}
    info["capsB"] = capsB
    for k, v in capsB.items():
        rows.append(dict(net="DHN-B", quantity=f"installed {k} [MW]", level="all", value=v, source="configs/paper_2/Memmingen_P2_base.yaml assets"))
        rows.append(dict(net="DHN-B", quantity=f"installed {k} [% of P_peak incl. losses, measured]", level="measured", value=round(100 * v / refB, 1), source="capacity / P_peak"))
    mm = dv.hourly("MM-HK0-WP0-T0-none", runs)
    rows.append(dict(net="DHN-B", quantity="EB capacity in the v14/v15 runs [MW]", level="all", value=0.0, source="fixed_design.yaml ek_mw = 0, Q_ek_MW max = %.2f" % float(mm["Q_ek_MW"].max())))
    return rows, info


# ──────────────────────────────── 0.3 partial hedging ────────────────────────────────
def teilabsicherung(runs: pd.DataFrame) -> list[dict]:
    rows = []
    for wp in (0, 8):
        m_none = runs.loc[sid("HK0", wp, "none")]
        m_hub = runs.loc[sid("HK0", wp, "hub")]
        for lvl in LEVELS:
            has_hub = sid(lvl, wp, "hub") in runs.index
            n = runs.loc[sid(lvl, wp, "none")]
            row = dict(level=LEVEL_NAME[lvl], HP="with HP" if wp else "without HP", TAC_none_lo=n.LB_EUR, TAC_none_hi=n.UB_EUR,
                       dTAC_none_vs_meas_none_lo=n.LB_EUR - m_none.UB_EUR, dTAC_none_vs_meas_none_hi=n.UB_EUR - m_none.LB_EUR)
            if has_hub:
                h = runs.loc[sid(lvl, wp, "hub")]
                row.update(TAC_hub_lo=h.LB_EUR, TAC_hub_hi=h.UB_EUR,
                           dTAC_hub_vs_meas_hub_lo=h.LB_EUR - m_hub.UB_EUR, dTAC_hub_vs_meas_hub_hi=h.UB_EUR - m_hub.LB_EUR,
                           dTAC_hub_vs_meas_none_lo=h.LB_EUR - m_none.UB_EUR, dTAC_hub_vs_meas_none_hi=h.UB_EUR - m_none.LB_EUR)
            rows.append(row)
    return rows


# ──────────────────────────────── 0.3b heat pump value per level ────────────────────────────────
def sw_levels(runs: pd.DataFrame) -> list[dict]:
    hk = pd.read_csv(dv.V14_TABLES / "hk2rl.csv").set_index("level")
    is_ = pd.read_csv(dv.V14_TABLES / "t2_interaction_IS.csv")
    rows = []
    for lvl in LEVELS:
        a, b = runs.loc[sid(lvl, 0, "none")], runs.loc[sid(lvl, 8, "none")]
        lo, hi = dv.iv_diff(a.LB_EUR, a.UB_EUR, b.LB_EUR, b.UB_EUR)
        tab = is_[(is_.HK == lvl) & (is_.site == "hub")]
        rows.append(dict(level=LEVEL_NAME[lvl], S_W_lo_kEUR=lo / 1e3, S_W_hi_kEUR=hi / 1e3, verdict=dv.verdict(lo, hi),
                         SCOP=float(hk.loc[lvl, "SCOP_WP8"]), status_WP0=a.point_status, status_WP8=b.point_status,
                         E14_S_W_lo_kEUR=(tab.S_W_lo.iloc[0] / 1e3 if len(tab) else None), E14_S_W_hi_kEUR=(tab.S_W_hi.iloc[0] / 1e3 if len(tab) else None),
                         source="runs_v14.csv: TAC(WP0, no storage) - TAC(WP8, no storage), [LB0-UB8; UB0-LB8]"))
    return rows


# ──────────────────────────────── 0.4 week for F5a ────────────────────────────────
def week_rule(runs: pd.DataFrame) -> tuple[list[dict], dict]:
    rid, ref = "SB-HK2-WP0-T146-hub", "SB-HK2-WP0-T0-none"
    h = dv.hourly(rid, runs)
    sat = dv.feeder_saturation(rid, runs)["any"].to_numpy()
    sat_ref = dv.feeder_saturation(ref, runs)["any"].to_numpy()
    h["sat"], h["sat_ref"] = sat, sat_ref
    iso = h["timestamp"].dt.isocalendar()
    h["wk"] = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
    h["day"] = h["timestamp"].dt.normalize()
    rows = []
    for wk, g in h.groupby("wk", sort=True):
        if len(g) != 168 or g["timestamp"].min().year != 2025 or g["timestamp"].max().year != 2025:
            continue                                    # full Monday-Sunday weeks inside 2025 only
        start, end = g["timestamp"].min().normalize(), g["timestamp"].max().normalize()
        heating = (end <= pd.Timestamp("2025-04-30")) or (start >= pd.Timestamp("2025-10-01"))
        rows.append(dict(week=wk, start=start.date().isoformat(), end=end.date().isoformat(), heating_season=heating,
                         discharge_MWh=float(g["Q_storage_discharge_MW"].sum()), charge_MWh=float(g["Q_storage_charge_MW"].sum()),
                         sat_hours_with_storage=int(g["sat"].sum()), sat_hours_reference=int(g["sat_ref"].sum()),
                         price_min=float(g["lambda_buy_eur_MWh"].min()), price_med=float(g["lambda_buy_eur_MWh"].median()),
                         price_max=float(g["lambda_buy_eur_MWh"].max())))
    w = pd.DataFrame(rows)
    std = w[w.start == "2025-03-17"]
    if len(std) != 1:
        raise SystemExit("standard week 17-23 March 2025 not found as full Mon-Sun week")
    d = w["discharge_MWh"]
    rank_all = int((d > std.discharge_MWh.iloc[0]).sum()) + 1                  # 1 = largest discharge
    pct_all = 100.0 * float((d <= std.discharge_MWh.iloc[0]).mean())
    hs = w[w.heating_season]
    pct_hs = 100.0 * float((hs.discharge_MWh <= std.discharge_MWh.iloc[0]).mean())
    q25, q50, q75 = (float(np.quantile(d, q)) for q in (0.25, 0.5, 0.75))
    q50h = float(hs.discharge_MWh.median())
    med_week = hs.iloc[(hs.discharge_MWh - q50h).abs().argsort().iloc[0]]
    outside = bool(std.discharge_MWh.iloc[0] < q25 or std.discharge_MWh.iloc[0] > q75)
    info = dict(std=std.iloc[0].to_dict(), n_weeks=len(w), n_heating=len(hs), rank_all=rank_all, pct_all=pct_all, pct_hs=pct_hs, q25=q25, q50=q50,
                q75=q75, q50_heating=q50h, outside=outside, med_week=med_week.to_dict(), run=rid, ref=ref)
    return rows, info


# ──────────────────────────────── output ────────────────────────────────
def fmt(x, nd=1):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:,.{nd}f}"


def main() -> int:
    runs = dv.load_runs()
    OUT.mkdir(parents=True, exist_ok=True)
    inv = inventory()
    pd.DataFrame(inv).to_csv(OUT / "inventar_alt.csv", index=False)
    dv.write_md_table(OUT / "inventar_alt.md", ["path", "kind", "status", "names in content", "names in file name", "action"],
                      [[r["path"], r["kind"], r["status"], r["names_in_content"], r["names_in_filename"], r["action"]] for r in inv],
                      "v16 Teil 0.1 inventory of the old figure files", "All superseded by v16. Counts of real names are matches of Stadtbach|Memmingen|HKW|AVA|MAN|GT-Ost|j_.. in the file.")
    ns, info = net_sizes(runs)
    pd.DataFrame(ns).to_csv(OUT / "netzgroessen.csv", index=False)
    dv.write_md_table(OUT / "netzgroessen.md", ["network", "quantity", "level", "value", "source"], [[r["net"], r["quantity"], r["level"], r["value"], r["source"]] for r in ns],
                      "v16 Teil 0.2 network sizes")
    ta = teilabsicherung(runs)
    pd.DataFrame(ta).to_csv(OUT / "teilabsicherung.csv", index=False)
    cols = ["level", "HP", "TAC_none_lo", "TAC_none_hi", "dTAC_none_vs_meas_none_lo", "dTAC_none_vs_meas_none_hi", "TAC_hub_lo", "TAC_hub_hi",
            "dTAC_hub_vs_meas_hub_lo", "dTAC_hub_vs_meas_hub_hi", "dTAC_hub_vs_meas_none_lo", "dTAC_hub_vs_meas_none_hi"]
    dv.write_md_table(OUT / "teilabsicherung.md", ["level", "HP", "TAC none [EUR/a] lo", "hi", "dTAC none vs measured none [MEUR/a] lo", "hi", "TAC hub lo", "hi",
                                                   "dTAC hub vs measured hub (same design) lo", "hi", "dTAC hub vs measured none (literal) lo", "hi"],
                      [[r["level"], r["HP"]] + [fmt(r.get(c) / 1e6 if c.startswith("dTAC") else r.get(c), 3 if c.startswith("dTAC") else 0) if r.get(c) is not None else "" for c in cols[2:]] for r in ta],
                      "v16 Teil 0.3 partial hedging", "dTAC in M EUR/a, TAC in EUR/a. 'same design' = lowered-supply point with hub store against measured point with hub store (definition of the Pruefbericht 2.4).")
    sw = sw_levels(runs)
    pd.DataFrame(sw).to_csv(OUT / "sw_je_stufe.csv", index=False)
    dv.write_md_table(OUT / "sw_je_stufe.md", ["level", "S_W lo [kEUR/a]", "hi", "verdict", "SCOP", "E14 lo", "E14 hi"],
                      [[r["level"], fmt(r["S_W_lo_kEUR"]), fmt(r["S_W_hi_kEUR"]), r["verdict"], fmt(r["SCOP"], 2), fmt(r["E14_S_W_lo_kEUR"]), fmt(r["E14_S_W_hi_kEUR"])] for r in sw],
                      "v16 Teil 0.3b heat pump value S_W per temperature level (hub, without storage)")
    wk, wi = week_rule(runs)
    pd.DataFrame(wk).to_csv(OUT / "woche_f5a.csv", index=False)
    print(f"[ok] tables written to {OUT}")
    # console summary used for the report
    print("\n== network sizes ==")
    for r in ns:
        print(f"{r['net']:6s} {r['quantity']:62s} {r['level']:28s} {r['value']}")
    print("\n== teilabsicherung (M EUR/a) ==")
    for r in ta:
        g = lambda k: ("%.3f" % (r[k] / 1e6)) if k in r else "-"   # noqa: E731
        print(f"{r['level']:30s} {r['HP']:11s} none-vs-meas-none [{g('dTAC_none_vs_meas_none_lo')}, {g('dTAC_none_vs_meas_none_hi')}]  "
              f"hub-vs-meas-hub [{g('dTAC_hub_vs_meas_hub_lo')}, {g('dTAC_hub_vs_meas_hub_hi')}]  hub-vs-meas-none [{g('dTAC_hub_vs_meas_none_lo')}, {g('dTAC_hub_vs_meas_none_hi')}]")
    print("\n== S_W ==")
    for r in sw:
        print(r["level"], round(r["S_W_lo_kEUR"], 1), round(r["S_W_hi_kEUR"], 1), r["verdict"], round(r["SCOP"], 2), "E14:", r["E14_S_W_lo_kEUR"], r["E14_S_W_hi_kEUR"])
    print("\n== week rule ==")
    for k, v in wi.items():
        print(k, v)
    # expectation checks (order: STOP and report if they deviate)
    bad = []
    for (lvl, wp), (lo, hi) in EXPECT["teilabs"].items():
        r = [x for x in ta if x["level"] == LEVEL_NAME[lvl] and x["HP"] == ("with HP" if wp else "without HP")][0]
        for key, name in (("dTAC_hub_vs_meas_hub", "same design (Pruefbericht definition)"), ("dTAC_hub_vs_meas_none", "literal wording of the order")):
            a, b = r[key + "_lo"] / 1e6, r[key + "_hi"] / 1e6
            ok = abs(a - lo) < 0.006 and abs(b - hi) < 0.006
            print(f"expect {lvl} WP{wp} [{lo}; {hi}]  {name}: [{a:.3f}; {b:.3f}] -> {'OK' if ok else 'DEVIATES'}")
    r40 = [x for x in sw if x["level"] == LEVEL_NAME["HK2RL40"]][0]
    ok = abs(r40["S_W_lo_kEUR"] - EXPECT["sw_rl40"][0]) < 1 and abs(r40["S_W_hi_kEUR"] - EXPECT["sw_rl40"][1]) < 1
    print(f"expect S_W RL40 {EXPECT['sw_rl40']}: [{r40['S_W_lo_kEUR']:.1f}; {r40['S_W_hi_kEUR']:.1f}] -> {'OK' if ok else 'DEVIATES'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
