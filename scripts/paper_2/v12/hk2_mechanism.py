"""v13 (read-only): HK0 vs HK2 mechanism from the SOLVED year runs of Stufe 1c. No solver, no model import.

Reads, per point, from output/v12/stufe1/<NET>/<point>/year/<point>/:
  dispatch_hourly.csv      plant supply/return temperature, network losses, demand
  dispatch_per_asset.csv   producer heat per hour
  pipes.csv                m_dot_max_kg_s per pipe
  pipe_state_hourly.parquet  m_dot_kg_s, Q_pipe_MW, T_in_C per pipe and hour

Answers (author request 2026-12-02):
  A  plant supply / return / spread (mean, min, max) per network and HK stage
  B  which pipes are at >= 99 % of m_dot_max, in how many hours, HK0 vs HK2
  C  which producers ramp up in the HK2 saturated hours (same hours in HK0 as reference) and yearly heat per producer
  D  network losses HK0 vs HK2 [MWh/a]
  E  when the saturated hours occur (month, supply temperature, spread, demand)
  F  thermal capacity of the feeder pipes  m_dot_max * cp * spread  (why the limit bites harder at HK2)

usage: python scripts/paper_2/v12/hk2_mechanism.py [--out docs/paper_2/agent_reports/v13] > tables.md
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
STUFE = ROOT / "output" / "v12" / "stufe1"
CP = 4.186          # kJ/(kg K), as in scenario_runner._hk2_hydraulic_check
SAT = 0.99          # saturation threshold, share of m_dot_max

DESIGNS = {
    "SB": {"WP0": ("SB-HK0-WP0-T0-none", "SB-HK2-WP0-T0-none"),
           "WP8": ("SB-HK0-WP8-T0-none", "SB-HK2-WP8-T0-none")},
    "MM": {"WP0": ("MM-HK0-WP0-T0-none", "MM-HK2-WP0-T0-none"),
           "WP1": ("MM-HK0-WP1-T0-none", "MM-HK2-WP1-T0-none")},
}


def load(net: str, point: str) -> dict:
    d = STUFE / net / point / "year" / point
    disp = pd.read_csv(d / "dispatch_hourly.csv")
    assets = pd.read_csv(d / "dispatch_per_asset.csv").drop(columns=["timestamp"])
    pipes = pd.read_csv(d / "pipes.csv").set_index("pipe_id")
    ps = pd.read_parquet(d / "pipe_state_hourly.parquet", columns=["timestamp", "pipe_id", "Q_pipe_MW", "m_dot_kg_s", "T_in_C"])
    ps = ps[ps["pipe_id"].isin(pipes.index)]
    n = len(disp)
    flow = ps.pivot(index="timestamp", columns="pipe_id", values="m_dot_kg_s").sort_index().reindex(columns=pipes.index)
    tin = ps.pivot(index="timestamp", columns="pipe_id", values="T_in_C").sort_index().reindex(columns=pipes.index)
    q = ps.pivot(index="timestamp", columns="pipe_id", values="Q_pipe_MW").sort_index().reindex(columns=pipes.index)
    assert len(flow) == n == len(assets), (point, len(flow), n, len(assets))
    util = flow.to_numpy() / pipes["m_dot_max_kg_s"].to_numpy()[None, :]
    month = pd.to_datetime(disp["timestamp"]).dt.month.to_numpy()
    return {"point": point, "disp": disp, "assets": assets, "pipes": pipes, "util": pd.DataFrame(util, columns=pipes.index),
            "flow": flow.reset_index(drop=True), "tin": tin.reset_index(drop=True), "q": q.reset_index(drop=True), "month": month}


def stat(x) -> tuple[float, float, float]:
    x = np.asarray(x, dtype=float)
    return float(np.mean(x)), float(np.min(x)), float(np.max(x))


def analyse(net: str, design: str, p0: str, p2: str) -> dict:
    a, b = load(net, p0), load(net, p2)
    out = {"network": net, "design": design, "HK0": p0, "HK2": p2, "temps": {}, "pipes": {}, "producers": {}, "loss": {}, "when": {}, "feeder_cap": {}}
    for tag, r in (("HK0", a), ("HK2", b)):
        d = r["disp"]
        vl, rl = d["T_supply_C"].to_numpy(), d["T_return_C"].to_numpy()
        out["temps"][tag] = {"T_VL": stat(vl), "T_RL": stat(rl), "spread": stat(vl - rl)}
        out["loss"][tag] = {"Q_loss_MWh": float(d["Q_loss_total_MW"].sum()), "pipes_csv_MWh": float(r["pipes"]["annual_loss_MWh"].sum()),
                            "demand_MWh": float(d["Q_demand_total_MW"].sum()),
                            "gen_MWh": float(r["assets"].to_numpy().sum())}
        out["loss"][tag]["dump_resid_MWh"] = out["loss"][tag]["gen_MWh"] - out["loss"][tag]["demand_MWh"] - out["loss"][tag]["Q_loss_MWh"]
    # B: pipes at the limit
    ua, ub = a["util"], b["util"]
    sat_a, sat_b = (ua >= SAT), (ub >= SAT)
    any_a, any_b = sat_a.any(axis=1).to_numpy(), sat_b.any(axis=1).to_numpy()
    out["pipes"]["hours_any"] = {"HK0": int(any_a.sum()), "HK2": int(any_b.sum())}
    rows = []
    for pid in ua.columns:
        ha, hb = int(sat_a[pid].sum()), int(sat_b[pid].sum())
        if ha or hb or float(ub[pid].max()) >= 0.9:
            rows.append({"pipe": pid, "from": b["pipes"].loc[pid, "from"], "to": b["pipes"].loc[pid, "to"],
                         "m_dot_max": float(b["pipes"].loc[pid, "m_dot_max_kg_s"]), "h_ge99_HK0": ha, "h_ge99_HK2": hb,
                         "util_max_HK0": float(ua[pid].max()), "util_max_HK2": float(ub[pid].max())})
    out["pipes"]["rows"] = sorted(rows, key=lambda r: -r["h_ge99_HK2"])
    # C: producers
    pa, pb = a["assets"], b["assets"]
    sel = any_b
    for col in pb.columns:
        out["producers"][col] = {"GWh_HK0": float(pa[col].sum()) / 1e3, "GWh_HK2": float(pb[col].sum()) / 1e3,
                                 "MW_satHours_HK2": float(pb[col][sel].mean()) if sel.any() else float("nan"),
                                 "MW_sameHours_HK0": float(pa[col][sel].mean()) if sel.any() else float("nan")}
    # E: when
    mon = b["month"]
    out["when"]["hours_by_month_HK2"] = {int(m): int(((mon == m) & any_b).sum()) for m in range(1, 13)}
    for tag, r, m in (("HK2_sat", b, any_b), ("HK2_other", b, ~any_b)):
        d = r["disp"]
        if m.any():
            out["when"][tag] = {"hours": int(m.sum()), "T_VL_mean": float(d["T_supply_C"][m].mean()),
                                "spread_mean": float((d["T_supply_C"] - d["T_return_C"])[m].mean()),
                                "demand_MW_mean": float(d["Q_demand_total_MW"][m].mean())}
    # F: feeder thermal capacity (only pipes saturated at HK2 at least once)
    for row in out["pipes"]["rows"]:
        if row["h_ge99_HK2"] == 0:
            continue
        pid = row["pipe"]
        cap = {}
        for tag, r in (("HK0", a), ("HK2", b)):
            sp = (r["tin"][pid] - r["disp"]["T_return_C"]).to_numpy()
            cap[tag] = float(np.mean(row["m_dot_max"] * CP * sp / 1e3))
        sh = (b["util"][pid] >= SAT).to_numpy()
        sp2 = (b["tin"][pid] - b["disp"]["T_return_C"]).to_numpy()
        out["feeder_cap"][pid] = {"cap_MW_mean_HK0": cap["HK0"], "cap_MW_mean_HK2": cap["HK2"],
                                  "cap_MW_satHours_HK2": float(np.mean(row["m_dot_max"] * CP * sp2[sh] / 1e3)),
                                  "Q_MW_mean_satHours_HK2": float(b["q"][pid][sh].mean())}
    return out


def md(results: list[dict]) -> str:
    L = []
    L.append("### A  Vorlauf, Rücklauf, Spreizung an der Anlage [°C bzw. K], Mittel / Min / Max (stündlich, Jahreslauf)\n")
    L.append("| Netz | Auslegung | HK | T_VL | T_RL | Spreizung |\n|---|---|---|---|---|---|")
    for r in results:
        for hk in ("HK0", "HK2"):
            t = r["temps"][hk]
            f = lambda s: f"{s[0]:.1f} / {s[1]:.1f} / {s[2]:.1f}"
            L.append(f"| {r['network']} | {r['design']} | {hk} | {f(t['T_VL'])} | {f(t['T_RL'])} | {f(t['spread'])} |")
    L.append("\n### B  Leitungen bei ≥ 99 % von m_dot_max [Stunden/a]\n")
    for r in results:
        p = r["pipes"]
        L.append(f"**{r['network']} {r['design']}**: mindestens eine Leitung ≥ 99 %: HK0 {p['hours_any']['HK0']} h, HK2 {p['hours_any']['HK2']} h.\n")
        if p["rows"]:
            L.append("| Leitung | von → nach | m_dot_max [kg/s] | h HK0 | h HK2 | Auslastung max HK0 | max HK2 |\n|---|---|---|---|---|---|---|")
            for x in p["rows"]:
                L.append(f"| {x['pipe']} | {x['from']} → {x['to']} | {x['m_dot_max']:.1f} | {x['h_ge99_HK0']} | {x['h_ge99_HK2']} | {x['util_max_HK0']:.3f} | {x['util_max_HK2']:.3f} |")
        L.append("")
    L.append("### C  Erzeuger: Jahreswärme [GWh/a] und Mittelwert in den HK2-Sättigungsstunden [MW]\n")
    for r in results:
        L.append(f"**{r['network']} {r['design']}** (Sättigungsstunden = mindestens eine Leitung ≥ 99 % bei HK2: {r['pipes']['hours_any']['HK2']} h; Vergleich = dieselben Stunden unter HK0)\n")
        L.append("| Erzeuger | HK0 [GWh/a] | HK2 [GWh/a] | Δ [GWh/a] | HK2 in Sätt.-Std. [MW] | HK0 selbe Std. [MW] | Δ [MW] |\n|---|---|---|---|---|---|---|")
        for k, v in r["producers"].items():
            L.append(f"| {k} | {v['GWh_HK0']:.1f} | {v['GWh_HK2']:.1f} | {v['GWh_HK2'] - v['GWh_HK0']:+.1f} | {v['MW_satHours_HK2']:.2f} | {v['MW_sameHours_HK0']:.2f} | {v['MW_satHours_HK2'] - v['MW_sameHours_HK0']:+.2f} |")
        L.append("")
    L.append("### D  Netzverluste [MWh/a]\n")
    L.append("| Netz | Auslegung | HK0 | HK2 | Δ | Δ % | Bedarf HK0 [MWh/a] | Verlustanteil HK0 | HK2 |\n|---|---|---|---|---|---|---|---|---|")
    for r in results:
        a, b = r["loss"]["HK0"], r["loss"]["HK2"]
        L.append(f"| {r['network']} | {r['design']} | {a['Q_loss_MWh']:.0f} | {b['Q_loss_MWh']:.0f} | {b['Q_loss_MWh'] - a['Q_loss_MWh']:+.0f} | {100 * (b['Q_loss_MWh'] / a['Q_loss_MWh'] - 1):+.1f} % | {a['demand_MWh']:.0f} | {100 * a['Q_loss_MWh'] / a['demand_MWh']:.2f} % | {100 * b['Q_loss_MWh'] / b['demand_MWh']:.2f} % |")
    L.append("\nWärmebilanz je Fall (Erzeugung − Bedarf − Verlust = Dump, Kontrolle) [MWh/a]:\n")
    L.append("| Netz | Auslegung | Erzeugung HK0 | HK2 | Δ Erzeugung | Δ Verlust | Dump HK0 | Dump HK2 |\n|---|---|---|---|---|---|---|---|")
    for r in results:
        a, b = r["loss"]["HK0"], r["loss"]["HK2"]
        L.append(f"| {r['network']} | {r['design']} | {a['gen_MWh']:.0f} | {b['gen_MWh']:.0f} | {b['gen_MWh'] - a['gen_MWh']:+.0f} | {b['Q_loss_MWh'] - a['Q_loss_MWh']:+.0f} | {a['dump_resid_MWh']:.0f} | {b['dump_resid_MWh']:.0f} |")
    L.append("\n### E  Wann treten die HK2-Sättigungsstunden auf?\n")
    for r in results:
        w = r["when"]
        if "HK2_sat" not in w:
            continue
        L.append(f"**{r['network']} {r['design']}**: Stunden je Monat (Jan…Dez): {', '.join(str(w['hours_by_month_HK2'][m]) for m in range(1, 13))}\n")
        s, o = w["HK2_sat"], w["HK2_other"]
        L.append("| Stunden | Anzahl | T_VL Mittel | Spreizung Mittel | Bedarf Mittel [MW] |\n|---|---|---|---|---|")
        L.append(f"| gesättigt | {s['hours']} | {s['T_VL_mean']:.1f} | {s['spread_mean']:.1f} | {s['demand_MW_mean']:.1f} |")
        L.append(f"| übrige | {o['hours']} | {o['T_VL_mean']:.1f} | {o['spread_mean']:.1f} | {o['demand_MW_mean']:.1f} |\n")
    L.append("### F  Wärmeleistung der Einspeiseleitungen bei m_dot_max: Kapazität = m_dot_max · c_p · (T_ein − T_RL) [MW]\n")
    L.append("| Netz | Auslegung | Leitung | Kapazität Jahresmittel HK0 | HK2 | Kapazität in den Sätt.-Std. HK2 | tatsächliche Last dort |\n|---|---|---|---|---|---|---|")
    for r in results:
        for pid, v in r["feeder_cap"].items():
            L.append(f"| {r['network']} | {r['design']} | {pid} | {v['cap_MW_mean_HK0']:.1f} | {v['cap_MW_mean_HK2']:.1f} | {v['cap_MW_satHours_HK2']:.1f} | {v['Q_MW_mean_satHours_HK2']:.1f} |")
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "output" / "v12" / "_hk2_mech"))
    a = ap.parse_args()
    results = [analyse(net, des, *pts) for net, ds in DESIGNS.items() for des, pts in ds.items()]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "mechanism_v13.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(md(results))


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    main()
