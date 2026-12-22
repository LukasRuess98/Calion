"""v16 Teil 0.2 additions a, c, d and v17 Teil 0.8 / 0.4 (order 2026-12-22, NO SOLVER): reads finished result files only.

  a  per network and temperature level: mean supply, mean return, mean spread (unweighted and weighted by the hourly consumer load), smallest hourly spread,
     whether the return is a measured series or a fixed value, mean load with and without network losses (same balance boundary for both networks)
  c  mass-flow limits of the three feeder lines of DHN-A (nominal diameter, velocity limit, limit mass flow, capacity at 15 K and at the smallest hourly
     spread of the level, against the nominal output of the producer), base and widened (factor 2.5, v17 0.6)
  d  charge path of the hub store (DHN-A): hours and energy the charge exceeds the output of the plants at the hub node, trunk flow direction

usage: python scripts/paper_2/figures_v16/teil0_nachtrag.py [--out DIR ...]
Writes tables to docs/paper_2/agent_reports/v16/tables/ and v17/tables/ (same files).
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
import _data_v16 as dv  # noqa: E402

ROOT = dv.ROOT
CP = 4.186            # kJ/(kg K), pipe_pair.py:110
LEVELS_SB = ("HK0", "HK2", "HK2RL40", "HK2RL35")
LEVEL_NAME = {"HK0": "measured", "HK2": "lowered supply", "HK2RL40": "lowered supply, 40 C return", "HK2RL35": "lowered supply, 35 C return"}
FEEDERS = {"ava_to_ost": ("WI", "ava_feed"), "bmhkw_to_ost": ("BCHP", "bmhkw"), "gtost_to_ost": ("GT", "gtost")}
FL_FACTOR = 1.58 ** 2        # diameter x 1.58 -> mass flow x 2.4964 (factor 2.5 of the order)
GOAL = 1.25                  # v17 0.6: capacity at the smallest hourly spread >= 1.25 x nominal output of the producer


def _rid(net: str, hk: str) -> str:
    return f"{net}-{hk}-WP0-T0-none"


def basis(runs: pd.DataFrame) -> list[dict]:
    rows = []
    for net, levels in (("SB", LEVELS_SB), ("MM", ("HK0", "HK2"))):
        for hk in levels:
            rid = _rid(net, hk)
            if rid not in runs.index:
                continue
            h = dv.hourly(rid, runs)
            w = h["Q_demand_total_MW"].clip(lower=0)
            tv, tr = h["T_supply_C"], h["T_return_C"]
            sp = tv - tr
            rows.append(dict(netz="DHN-A" if net == "SB" else "DHN-B", stufe=LEVEL_NAME.get(hk, hk) if net == "SB" else {"HK0": "measured", "HK2": "lowered supply"}[hk],
                             vorlauf_mittel=tv.mean(), vorlauf_gew=np.average(tv, weights=w), ruecklauf_mittel=tr.mean(), ruecklauf_gew=np.average(tr, weights=w),
                             spreizung_mittel=sp.mean(), spreizung_gew=np.average(sp, weights=w), spreizung_min=sp.min(), spreizung_max=sp.max(),
                             ruecklauf_ist_reihe=bool(tr.std() > 1e-6), ruecklauf_std=tr.std(), ruecklauf_min=tr.min(), ruecklauf_max=tr.max(),
                             last_mittel_ohne_verluste_MW=h["Q_demand_total_MW"].mean(),
                             last_mittel_mit_verlusten_MW=(h["Q_demand_total_MW"] + h["Q_loss_total_MW"]).mean(),
                             verluste_GWh=h["Q_loss_total_MW"].sum() / 1000, bedarf_GWh=h["Q_demand_total_MW"].sum() / 1000,
                             spitze_ohne_MW=h["Q_demand_total_MW"].max(), spitze_mit_MW=(h["Q_demand_total_MW"] + h["Q_loss_total_MW"]).max(), quelle=rid))
    return rows


def feeder_caps(runs: pd.DataFrame) -> list[dict]:
    cfg = yaml.safe_load((ROOT / "configs/paper_2/Stadtbach_topo.yaml").read_text(encoding="utf-8"))
    vmax = float(cfg["network"]["max_velocity_m_s"])
    pipes_cfg = cfg["network"]["pipes"]
    rows = []
    for hk in LEVELS_SB:
        rid = _rid("SB", hk)
        h = dv.hourly(rid, runs)
        spread = (h["T_supply_C"] - h["T_return_C"]).to_numpy()
        pp = pd.read_csv(dv.run_dir(rid, runs) / "pipes.csv").set_index("pipe_id")
        for pid, (nm, asset) in FEEDERS.items():
            nom = float(cfg["assets"][asset]["capacity_mw"])
            dn = float(pipes_cfg[pid]["diameter_mm"])
            for tag, fac, dn_eff in (("base", 1.0, dn), ("widened", FL_FACTOR, round(dn * 1.58))):
                m = float(pp.loc[pid, "m_dot_max_kg_s"]) * fac
                cap_t = m * CP * spread / 1000.0
                rows.append(dict(stufe=LEVEL_NAME[hk], leitung=nm, ausfuehrung=tag, dn_mm=dn_eff, v_grenze_m_s=vmax, m_grenze_kg_s=m,
                                 kap_15K_MW=m * CP * 15 / 1000, spreizung_min_K=spread.min(), kap_bei_min_spreizung_MW=m * CP * spread.min() / 1000,
                                 nennleistung_MW=nom, verhaeltnis_bei_min=m * CP * spread.min() / 1000 / nom, ziel_erfuellt=bool(m * CP * spread.min() / 1000 >= GOAL * nom),
                                 stunden_unter_ziel=int((cap_t < GOAL * nom).sum()), stunden_unter_nennleistung=int((cap_t < nom).sum()),
                                 spreizung_noetig_fuer_ziel_K=GOAL * nom / (m * CP / 1000), quelle=rid))
    return rows


def charge_path(runs: pd.DataFrame) -> list[dict]:
    rows = []
    for hk in ("HK0", "HK2", "HK2RL35"):
        rid = f"SB-{hk}-WP0-T146-hub"
        d = dv.run_dir(rid, runs)
        h = dv.hourly(rid, runs)
        a = pd.read_csv(d / "dispatch_per_asset.csv")
        ps = pd.read_parquet(d / "pipe_state_hourly.parquet")
        tr = ps[ps.pipe_id == "hkw_to_ost"].reset_index(drop=True)
        qc, qd = h["Q_storage_charge_MW"].to_numpy(), h["Q_storage_discharge_MW"].to_numpy()
        loc = (a["HKW_MW"] + a["P2H_MW"]).to_numpy()                       # plants at the hub node: GCHP (hkw), existing EB (p2h_existing); EK = 0, HP not at the hub
        exc = np.clip(qc - loc, 0, None)
        ch = qc > 0.01
        rows.append(dict(stufe=LEVEL_NAME[hk], punkt=rid, lade_stunden=int(ch.sum()), lade_MWh=qc.sum(), entlade_MWh=qd.sum(),
                         stunden_ladung_ueber_ortserzeugung=int((exc > 0.01).sum()), MWh_ladung_ueber_ortserzeugung=float(exc.sum()),
                         anteil_pct=100 * float(exc.sum()) / float(qc.sum()),
                         stamm_fluss_richtung_ost_nach_hub_stunden=int((tr["m_dot_kg_s"] < -1e-6).sum()),
                         stamm_energie_ost_nach_hub_MWh=float(tr["Q_pipe_MW"][tr["m_dot_kg_s"] < -1e-6].sum()),
                         vorlauf_mittel_in_ladestunden=float(h["T_supply_C"][ch].mean()), vorlauf_max_in_ladestunden=float(h["T_supply_C"][ch].max())))
    return rows


def main(out_dirs: list[Path]) -> None:
    runs = dv.load_runs()
    res = {"basis": basis(runs), "feeder": feeder_caps(runs), "charge": charge_path(runs)}
    for od in out_dirs:
        od.mkdir(parents=True, exist_ok=True)
        for k, rows in res.items():
            pd.DataFrame(rows).to_csv(od / f"nachtrag_{k}.csv", index=False)
        (od / "nachtrag_rohdaten.json").write_text(json.dumps(res, indent=1, default=float, ensure_ascii=False), encoding="utf-8")
    for k, rows in res.items():
        print("##", k)
        print(pd.DataFrame(rows).round(3).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", nargs="*", default=[str(ROOT / "docs/paper_2/agent_reports/v16/tables"), str(ROOT / "docs/paper_2/agent_reports/v17/tables")])
    a = ap.parse_args()
    main([Path(p) for p in a.out])
