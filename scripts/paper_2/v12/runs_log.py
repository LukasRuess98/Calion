"""v12 B7: run log docs/paper_2/agent_reports/v12/runs_v12.csv -- one row per finished v12 run (Teil E columns).

Scans output/v12/<run_id>/ (any dir with meta.json). Every value is read from the run's own files:
  meta.json (UB = obj_eur, Gurobi gap -> LB = UB - gap*|UB|), fixed_design.yaml (design; PIN0 runs: 0/0/none),
  validation.json (system_balance, objective_residual), cost_breakdown.json (cost lines + residual),
  full_solution_dump.json (HP/TES/CHP/boiler/dump/grid), geometry.csv (TES m3), run_export.json (dT_TES),
  node_temperatures.csv (TES-node supply temperature -> discharge mode).
Discharge mode per hour: direct if the TES node's supply temperature <= t_store_max_c, else preheat (v9 E3b).
Column `interval_source`: "gurobi_bound" (Weg A) -- Weg B rows will carry "decomposition".
usage: python scripts/paper_2/v12/runs_log.py [--out-base output/v12] [--csv docs/.../runs_v12.csv]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12.point_times import point_times  # noqa: E402
CHP = {"stadtbach": ["HKW", "GTOST", "BMHKW"], "memmingen": ["CHP_MAIN"]}
BOILER = {"stadtbach": ["HWS_BOILER", "HWW_BOILER"], "memmingen": ["GASBOILER_MAIN", "BIOMASS_MAIN"]}
HP = {"stadtbach": "hp_sb", "memmingen": "hp_main"}
TES = {"stadtbach": "tes_sb", "memmingen": "tes_main"}
TES_NODE = {("stadtbach", "hub"): "j_hkw", ("stadtbach", "source"): "j_man",
            ("memmingen", "hub"): "j_9", ("memmingen", "source"): "j_12"}


def _s(v, name):
    d = v.get(name)
    return np.array(list(d.values()), dtype=float) if isinstance(d, dict) else np.zeros(0)


def _sum(v, name):
    a = _s(v, name)
    return float(a.sum()) if a.size else 0.0


def row(run: Path) -> dict:
    meta = json.loads((run / "meta.json").read_text(encoding="utf-8"))
    smeta = json.loads((run / "scenario_meta.json").read_text(encoding="utf-8"))
    net = smeta.get("network", "")
    fd = yaml.safe_load((run / "fixed_design.yaml").read_text(encoding="utf-8")) if (run / "fixed_design.yaml").exists() \
        else {"hp_mw": 0.0, "ek_mw": 0.0, "tes_mwh": 0.0, "tes_site": "none"}
    val = json.loads((run / "validation.json").read_text(encoding="utf-8")) if (run / "validation.json").exists() else {}
    sb = val.get("system_balance", {})
    cb = json.loads((run / "cost_breakdown.json").read_text(encoding="utf-8")) if (run / "cost_breakdown.json").exists() else {}
    v = json.loads((run / "full_solution_dump.json").read_text(encoding="utf-8"))["vars"]
    ub = float(meta.get("obj_eur") or np.nan)
    gap = float(meta.get("mip_gap") or np.nan)
    lb = ub - gap * abs(ub)
    hp, tes = HP.get(net, ""), TES.get(net, "")
    q_hp = _sum(v, f"{hp}_Q") + _sum(v, f"{hp}_Q_hot")
    disp = pd.read_csv(run / "dispatch_hourly.csv")
    q_el = float(disp["P_hp_el_MW"].sum()) if "P_hp_el_MW" in disp else np.nan
    qd = _s(v, f"{tes}_Qd")
    e_tes = float(fd.get("tes_mwh") or 0.0)
    geo = pd.read_csv(run / "geometry.csv") if (run / "geometry.csv").exists() else None
    tes_m3 = float(geo["V_TES_m3"].iloc[0]) if geo is not None and len(geo) else 0.0
    rexp = json.loads((run / "run_export.json").read_text(encoding="utf-8")) if (run / "run_export.json").exists() else {}
    tcfg = (rexp.get("tank_config") or {}).get(tes, {})
    direct_share = np.nan
    if qd.size and qd.sum() > 1e-6 and fd.get("tes_site") in ("hub", "source"):
        tn = pd.read_csv(run / "node_temperatures.csv")
        col = f"T_node_{TES_NODE[(net, fd['tes_site'])]}"
        tmax = float(tcfg.get("t_store_max_c", 95.0))
        if col in tn:
            direct = tn[col].to_numpy()[: qd.size] <= tmax + 1e-9
            direct_share = float(qd[direct].sum() / qd.sum())
    real = {k: d["value"] for k, d in (cb.get("real_costs_EUR") or {}).items()}
    aux = {k: d["value"] for k, d in (cb.get("model_aux_terms_EUR") or {}).items()}
    out = {
        "scenario_id": run.name, "network": net, "HK": smeta.get("heat_curve_stage"),
        "WP_MW": fd.get("hp_mw"), "EK_MW": fd.get("ek_mw"), "TES_MWh": e_tes, "TES_m3": round(tes_m3, 1),
        "TES_site": fd.get("tes_site"), "status": meta.get("status"), "balance_status": sb.get("status"),
        "source_status": (val.get("source_limit") or {}).get("status"),          # v14 A2: waste heat source limit (ok / source_fail / None before v14)
        "UB_EUR": ub, "LB_EUR": lb, "width_EUR": ub - lb, "width_pct": 100 * gap, "interval_source": "gurobi_bound",
        "runtime_s": meta.get("solve_s"),
        "R_min_MW": sb.get("R_min_MW"), "R_absmax_MW": sb.get("R_abs_max_MW"), "R_sum_MWh": sb.get("R_sum_MWh"),
        "residual_EUR": cb.get("residual_EUR"),
        "HP_Qth_MWh": q_hp, "HP_Qel_MWh": q_el, "HP_SCOP": (q_hp / q_el) if q_el and q_el > 0 else np.nan,
        "HP_full_load_h": (q_hp / fd["hp_mw"]) if fd.get("hp_mw") else 0.0,
        "TES_cycles": (float(qd.sum()) / e_tes) if e_tes > 0 and qd.size else 0.0,
        "TES_direct_share": direct_share, "TES_dT_K": tcfg.get("delta_T_scenario_k"),
        "CHP_el_MWh": sum(_sum(v, f"{a}_Pel") for a in CHP.get(net, [])),
        "CHP_th_MWh": sum(_sum(v, f"{a}_Qth") for a in CHP.get(net, [])),
        "boiler_th_MWh": sum(_sum(v, f"{a}_Qth") for a in BOILER.get(net, [])),
        "dump_MWh": sum(float(np.sum(list(d.values()))) for k, d in v.items()
                        if k.startswith("Q_dump_") and not k.startswith("Q_dump_chp_") and isinstance(d, dict)),
        "grid_import_peak_MW": float(disp["P_buy_MW"].max()) if "P_buy_MW" in disp else np.nan,
    }
    out.update({f"cost_{k}": val_ for k, val_ in {**real, **aux}.items()})
    return out


# Stufe 1 points (2026-11-16): a point is output/v12/stufe1/<NET>/<point>/ with its driver result (wega.json for
# Weg A, weg_ab.json for Weg AB) and its full-year run in year/<run_id>/. Two points are adopted from tests with an
# empty model diff to the tag (REPORT): SB-HK0-WP8-T146-source = C1, MM-HK0-WP1-T14-source = C2 (Weg AB).
ADOPTED: dict = {}   # Stufe 1c (2026-11-16): every point recomputed after the +1 h fix, no adopted test points
# old value of each point in the v12_shifted archive (effect measurement of the fix, author 2026-11-16)
SHIFTED_SRC = {"MM-HK0-WP1-T14-source": "output/v12_shifted/_wegab/c2",            # adopted C2 (Weg AB)
               "SB-HK0-WP8-T146-source": "output/v12_shifted/_wegab/c1",           # adopted C1 (Weg AB)
               "SB-HK0-WP8-T146-hub": "output/v12_shifted/stufe1/SB/SB-HK0-WP8-T146-hub/pass1_result",
               "SB-HK0-WP0-T146-hub": "output/v12_shifted/stufe1/SB/SB-HK0-WP0-T146-hub/pass1_result"}
TOL = {"stadtbach": 0.10, "memmingen": 0.20}
# author 2026-11-19: both SB-HK0 hub points stay imprecise (method and tolerances closed), with this note
NOTES = {"SB-HK0-WP8-T146-hub": "Breite aus der unteren Schranke, Startlösung LP-optimal "
                                "(LP mit fixierten Binärwerten = alte obere Schranke)",
         "SB-HK0-WP0-T146-hub": "Breite aus der unteren Schranke, Startlösung LP-optimal "
                                "(LP mit fixierten Binärwerten 136 EUR unter der alten oberen Schranke)"}


def _extra_bounds(work: Path) -> list[tuple[float, float | None, str]]:
    """Other valid full-year runs of the SAME model and point (2026-11-19): the year solve after a rejected full
    start (Gurobi's own incumbent and bound) and the repaired-start LP (fixed binaries -> feasible, UB only).
    The point's interval = best UB and best LB over all of them."""
    import re
    out = []
    for f in ("rejected_full_start_year.out", "rejected_full_start_interrupted_year.out"):
        p = work / f
        if p.exists():
            m = re.findall(r"Best objective ([\d.e+\-]+), best bound ([\d.e+\-]+)",
                           p.read_text(encoding="utf-8", errors="replace"))
            if m:
                out.append((float(m[-1][0]), float(m[-1][1]), f))
    p = work / "_rerun_repaired" / "stageA.out"
    if p.exists():
        m = re.findall(r"Optimal objective\s+([\d.e+\-]+)", p.read_text(encoding="utf-8", errors="replace"))
        if m:
            out.append((float(m[-1]), None, "_rerun_repaired/stageA (LP, fixed binaries)"))
    return out


def point_row(work: Path, name: str) -> dict | None:
    res_f = next((work / f for f in ("weg_ab.json", "wega.json") if (work / f).exists()), None)
    if res_f is None:
        return None
    res = json.loads(res_f.read_text(encoding="utf-8"))
    rid = (res.get("design") or {}).get("run_id")
    ydir = work / "year" / str(rid)
    if not (ydir / "meta.json").exists():
        return None
    out = row(ydir)
    out["scenario_id"] = name
    method = "Weg AB" if res_f.name == "weg_ab.json" else "Weg A"
    yf = res.get("year_final")
    if yf is None and method == "Weg AB":      # C1/C2 ran before the year_final parser: Gurobi's final line
        import re
        m = re.findall(r"Best objective ([\d.e+\-]+), best bound ([\d.e+\-]+)",
                       (work / "year.out").read_text(encoding="utf-8", errors="replace"))
        if m:
            inc, bd = map(float, m[-1])
            yf = {"incumbent_EUR": inc, "bound_EUR": bd, "width_EUR": inc - bd, "width_pct": 100 * (inc - bd) / inc}
    if yf:
        out.update({"UB_EUR": yf["incumbent_EUR"], "LB_EUR": yf["bound_EUR"], "width_EUR": yf["width_EUR"],
                    "width_pct": yf["width_pct"]})
    out["interval_source"] = f"gurobi_bound ({method})"
    extra = _extra_bounds(work) if yf else []
    if extra:
        ub0, lb0 = out["UB_EUR"], out["LB_EUR"]
        # the log prints 10 significant digits: only a gain above 1 EUR counts as a better run
        ub = min([ub0] + [u for u, _, _ in extra if u < ub0 - 1.0])
        lb = max([lb0] + [l for _, l, _ in extra if l is not None and l > lb0 + 1.0])
        out.update({"UB_main_run_EUR": ub0, "LB_main_run_EUR": lb0, "UB_EUR": ub, "LB_EUR": lb, "width_EUR": ub - lb,
                    "width_pct": 100 * (ub - lb) / ub,
                    "UB_from": "main" if ub == ub0 else next(s for u, _, s in extra if u == ub),
                    "LB_from": "main" if lb == lb0 else next(s for _, l, s in extra if l == lb)})
        out["interval_source"] += " + best over " + ", ".join(s for _, _, s in extra)
    if name in NOTES:
        out["note"] = NOTES[name]
    out["method"] = method
    # 2026-12-04 (author): wall-clock and effective compute time per point; runtime_s above misses reused month blocks
    out.update({k: v for k, v in point_times(work).items() if k != "attempts"})
    out["source_dir"] = str(work.resolve().relative_to(ROOT)).replace("\\", "/")   # --out-base may be relative (v13 queue)
    tol = TOL.get(out["network"], 0.10)
    w = out.get("width_pct")
    out["tolerance_pct"] = tol
    out["point_status"] = "ok" if (w is not None and w == w and w <= tol) else "imprecise"
    out["runtime_s"] = sum(v for v in (res.get("timing_s") or {}).values() if isinstance(v, (int, float)))
    for b in res.get("blocks") or []:      # Weg AB: width of every month block, weak months stay visible
        k = f"block_m{int(b['month']):02d}"
        out[f"{k}_gap_pct"] = None if b.get("gap") is None else 100 * float(b["gap"])
        out[f"{k}_status"] = b.get("status")
        out[f"{k}_second_pass"] = bool(b.get("second_pass"))
        out[f"{k}_first_pass_gap_pct"] = None if b.get("first_pass_gap") is None else 100 * float(b["first_pass_gap"])
    return out


# v14 (author 2026-12-06): the unit of the heat-pump source series WRG1Q_MW is not confirmed (origin of the raw numbers undocumented, see
# docs/paper_2/agent_reports/v14/tables/wrg1q_herkunft.md). Every v14 point with a heat pump carries wrg_unit_unconfirmed = "yes" in
# runs_v14.csv until the author's answer is stored in WRG_UNIT_CONFIRMED.txt (the file holds his answer, never create it without it).
# Points without a heat pump (WP0) do not use the series: "no_hp". After the confirmation the value is "confirmed".
WRG_CONFIRMED = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "WRG_UNIT_CONFIRMED.txt"


def wrg_unit_flag(wp_mw, confirmed: bool | None = None, network: str | None = None) -> str:
    confirmed = WRG_CONFIRMED.exists() if confirmed is None else confirmed
    try:
        has_hp = float(wp_mw) > 0
    except (TypeError, ValueError):
        has_hp = False
    if has_hp and str(network or "").lower().startswith("mem"):
        return "air_source"          # v15 F2: the Memmingen heat pump is an air-water heat pump, it does not use the WRG1Q series at all
    return "no_hp" if not has_hp else ("confirmed" if confirmed else "yes")


def stufe1_rows(out_base: Path) -> list[dict]:
    rows = []
    s1 = out_base / "stufe1"
    for net_dir in sorted(p for p in s1.iterdir() if p.is_dir()) if s1.exists() else []:
        for work in sorted(p for p in net_dir.iterdir() if p.is_dir()):
            if "_rerun_" in work.name:      # identical re-solves of imprecise points (same method), not separate rows
                continue
            r = point_row(work, work.name)
            if r:
                rows.append(r)
    # a Weg-AB re-solve "<point>_wegab" (author 2026-11-13 (c): MM storage at the source) supersedes the Weg-A point
    ab = {r["scenario_id"][: -len("_wegab")]: r for r in rows if r["scenario_id"].endswith("_wegab")}
    for base, r in ab.items():
        r["scenario_id"] = base
        r["supersedes"] = "Weg A point " + base
    rows = [r for r in rows if r["scenario_id"] not in ab or r.get("supersedes")]
    for r in rows:                         # effect measurement: old value from v12_shifted + difference
        name = r["scenario_id"]
        net = "MM" if name.startswith("MM") else "SB"
        if net == "MM":                    # v15: Memmingen has new inputs and an air heat pump -- the old (v12_shifted) MM results are another model
            r["old_source"] = "none (v15: new Memmingen inputs and air heat pump, not comparable)"
            continue
        src = ROOT / SHIFTED_SRC.get(name, f"output/v12_shifted/stufe1/{net}/{name}")
        old = point_row(src, name) if src.exists() else None
        if old:
            r.update({"old_UB_EUR": old["UB_EUR"], "old_LB_EUR": old["LB_EUR"], "old_width_pct": old["width_pct"],
                      "old_method": old["method"], "old_source": str(src.relative_to(ROOT)).replace(chr(92), "/"),
                      "diff_UB_EUR": r["UB_EUR"] - old["UB_EUR"], "diff_LB_EUR": r["LB_EUR"] - old["LB_EUR"],
                      "diff_UB_pct": 100 * (r["UB_EUR"] - old["UB_EUR"]) / old["UB_EUR"]})
        else:
            r["old_source"] = "none (no shifted result)"
    for name, src in ADOPTED.items():
        r = point_row(ROOT / src, name)
        if r:
            r["adopted_from"] = src
            rows = [x for x in rows if x["scenario_id"] != name] + [r]
    return rows


NL = chr(10)
COLUMN_NOTE = ("# Hinweis zu den Spalten der Lauftabelle `{csv}`" + NL + NL +
               "**TES_direct_share: veraltet, Kennzahl am Hub fehlerhaft, nicht verwenden.** Die Spalte bleibt als Rohwert in der Lauftabelle (Entscheidung des Autors, 18.12.2026); "
               "sie steht in keiner Papiertabelle. Verwendbar sind die entladene Energie und die Zyklen (`TES_cycles`)." + NL + NL +
               "Die Lauftabelle selbst bleibt eine reine CSV-Datei ohne Kommentarzeile (sie wird von mehreren Skripten mit `csv.DictReader` gelesen); der Vermerk steht deshalb in dieser Begleitdatei." + NL)


def write_column_note(csv_path) -> Path:
    """Header note of the run table (author 2026-12-18): sidecar <stem>_HINWEIS.md next to the CSV, regenerated with every table write."""
    csv_path = Path(csv_path)
    note = csv_path.with_name(csv_path.stem + "_HINWEIS.md")
    note.write_text(COLUMN_NOTE.format(csv=csv_path.name), encoding="utf-8")
    return note


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-base", default=str(ROOT / "output" / "v12"))
    ap.add_argument("--csv", default=str(ROOT / "docs" / "paper_2" / "agent_reports" / "v12" / "runs_v12.csv"))
    a = ap.parse_args()
    rows = [row(d) for d in sorted(Path(a.out_base).iterdir()) if (d / "meta.json").exists()]
    for r in rows:
        r["method"] = "Weg A (test)"
    rows += stufe1_rows(Path(a.out_base))
    if Path(a.out_base).name == "v14":
        for r in rows:
            r["wrg_unit_unconfirmed"] = wrg_unit_flag(r.get("WP_MW"), network=r.get("network"))
    cols = list(dict.fromkeys(k for r in rows for k in r))
    Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
    with open(a.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    write_column_note(a.csv)
    print(f"{len(rows)} run(s) -> {a.csv}")


if __name__ == "__main__":
    main()
