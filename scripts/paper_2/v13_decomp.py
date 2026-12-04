"""v13.2 follow-up (author 2026-12-04), NO SOLVER: where the HK2-RL recovery comes from, and what charges the storage at hub / source.

Reads runs_v12.csv + runs_v13.csv and the runs' own result files. Writes into docs/paper_2/agent_reports/v13/tables/:

  hk2rl_zerlegung.md / .csv       per RL level against HK2 and HK0: AVA heat, hours with a feed line at >= 99 % of its mass flow, network
                                  losses, heat pump COP, cost rows, and the split of the displaced non-AVA heat into
                                  transport (more AVA heat gets in) / losses / surplus
  speicher_ladequellen.md / .csv  discharge, charge sources (HP / CHP / AVA / others) and cycles, hub and source at the same connection

Method for the split. Heat balance of a year without storage: G = D + L + X (generation = demand + network losses + surplus), D is the
same in all runs. With A = AVA heat and N = G - A (everything else):  dN = -dA + dL + dX.  The three terms are exact; which of them
changes the money how much is not additive, so for the losses only an UPPER BOUND is given (lost heat valued at the most expensive
gas boiler). The COP does not depend on the return temperature in this model (scenario_runner: COP from supply curve and source
temperature), so its share is zero by construction; the run data are checked against that.

Method for the charge sources. Source site: by constraint tes Qc == heat pump hot channel (checked on the dump). Hub: hourly
proportional-sharing flow tracing -- every node mixes what flows into it (own generators, pipe inflows, storage discharge), and the
charge takes the mix of j_hkw. As a second view the extra generation against the run without storage in the charging hours is given.

usage: python scripts/paper_2/v13_decomp.py     (tests: tests/v12/test_v13_decomp.py); points not solved yet are listed as pending
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v12_eval as ev  # noqa: E402

ROOT, OUT = ev.ROOT, ev.OUT_V13
CFG = ROOT / "configs" / "paper_2" / "Stadtbach_topo.yaml"
FEED_LINES = ("ava_to_ost", "bmhkw_to_ost", "gtost_to_ost")
SAT = 0.99
ASSETS = ("AVA_FEED_MW", "BMHKW_MW", "GTOST_MW", "HKW_MW", "HWS_BOILER_MW", "HWW_BOILER_MW", "P2H_MW", "hp_sb_MW")
NODE_OF = {"AVA_FEED_MW": "j_ava", "BMHKW_MW": "j_bmhkw", "GTOST_MW": "j_gtost", "HKW_MW": "j_hkw", "P2H_MW": "j_hkw",
           "hp_sb_MW": "j_man", "HWS_BOILER_MW": "j_pss", "HWW_BOILER_MW": "j_psw"}      # checked by node_residuals() on every run
CLASS_OF = {"hp_sb_MW": "WP", "HKW_MW": "KWK", "GTOST_MW": "KWK", "BMHKW_MW": "KWK", "AVA_FEED_MW": "AVA",
            "HWS_BOILER_MW": "Kessel", "HWW_BOILER_MW": "Kessel", "P2H_MW": "P2H"}
CLASSES = ("WP", "KWK", "AVA", "Kessel", "P2H")
TES_NODE = {"hub": "j_hkw", "source": "j_man"}
LEVELS = ("HK0", "HK2", "HK2RL40", "HK2RL35")
STORAGE = (("HK2", "Hub 42,3 MW", "SB-HK2-WP8-T146-hub-cap42", "hub", "SB-HK2-WP8-T0-none"),
           ("HK2", "Quelle", "SB-HK2-WP8-T146-source", "source", "SB-HK2-WP8-T0-none"),
           ("HK0", "Hub 25 MW", "SB-HK0-WP8-T146-hub-cap25", "hub", "SB-HK0-WP8-T0-none"),
           ("HK0", "Quelle", "SB-HK0-WP8-T146-source", "source", "SB-HK0-WP8-T0-none"))


# ───────────────────────────── reading one run ─────────────────────────────
def run_dir(runs: dict, rid: str) -> Path | None:
    r = runs.get(rid)
    if not r:
        return None
    d = ROOT / r["source_dir"] / "year" / rid
    return d if (d / "dispatch_per_asset.csv").exists() else None


class Run:
    def __init__(self, runs: dict, rid: str):
        self.id, self.row, self.dir = rid, runs[rid], run_dir(runs, rid)
        self.h = pd.read_csv(self.dir / "dispatch_hourly.csv")
        self.a = pd.read_csv(self.dir / "dispatch_per_asset.csv")
        self.pipes = pd.read_csv(self.dir / "pipes.csv").set_index("pipe_id")
        st = pd.read_parquet(self.dir / "pipe_state_hourly.parquet")
        nd = pd.read_parquet(self.dir / "nodes_state_hourly.parquet")
        st["row"], nd["row"] = st.groupby("pipe_id").cumcount(), nd.groupby("node_id").cumcount()
        self.q = st.pivot(index="row", columns="pipe_id", values="Q_pipe_MW")
        self.m = st.pivot(index="row", columns="pipe_id", values="m_dot_kg_s")
        self.loss = st.pivot(index="row", columns="pipe_id", values="Q_loss_pipe_MW")
        self.node_demand = nd.pivot(index="row", columns="node_id", values="Q_demand_mw").fillna(0.0)

    def gwh(self, col: str) -> float:
        return float(self.a[col].sum()) / 1e3 if col in self.a else 0.0

    def saturated(self) -> pd.DataFrame:
        """hours x pipe: mass flow at >= SAT of the pipe's limit."""
        lim = self.pipes["m_dot_max_kg_s"].reindex(self.m.columns)
        return self.m.abs() >= SAT * lim

    def heat_balance(self) -> dict:
        g = sum(self.gwh(c) for c in ASSETS)
        d = float(self.h["Q_demand_total_MW"].sum()) / 1e3
        loss = float(self.loss.sum().sum()) / 1e3
        sto = float((self.h["Q_storage_charge_MW"] - self.h["Q_storage_discharge_MW"]).sum()) / 1e3
        return {"G": g, "A": self.gwh("AVA_FEED_MW"), "D": d, "L": loss, "X": g - d - loss - sto}

    def cost_rows(self) -> dict:
        f = lambda c: float(self.row.get(c) or 0.0)  # noqa: E731
        sell, fuel, co2 = -f("cost_Grid_sell_revenue_EUR"), f("cost_Fuel_cost_EUR"), f("cost_CO2_cost_EUR")
        total = ev.obj_main(self.row)
        return {"revenue_el": sell, "fuel": fuel, "co2": co2, "other": total - (fuel + co2 - sell), "total": total}

    def hp(self) -> dict:
        """Heat pump heat INCLUDING the hot (charging) channel, electricity, heat-weighted COP."""
        hot = 0.0
        if self.row.get("TES_site") == "source":
            hot = float(np.sum(list(dump_series(self.dir, "hp_sb_Q_hot"))))
        q = float(self.h["Q_hp_total_MW"].sum()) + hot
        p = float(self.h["P_hp_el_MW"].sum())
        return {"Q": q / 1e3, "P": p / 1e3, "cop": q / p if p > 0 else None, "hot": hot / 1e3}


def dump_series(d: Path, name: str) -> np.ndarray:
    v = json.loads((d / "full_solution_dump.json").read_text(encoding="utf-8"))["vars"][name]
    return np.asarray(list(v.values()) if isinstance(v, dict) else v, dtype=float)


# ───────────────────────────── HK2-RL split ─────────────────────────────
def split_displaced(level: dict, ref: dict) -> dict:
    """level/ref = heat_balance() dicts. Displaced non-AVA heat (positive = the level needs less than the reference) and its parts."""
    dA, dL, dX = level["A"] - ref["A"], level["L"] - ref["L"], level["X"] - ref["X"]
    displaced = dA - dL - dX                                       # = -(dN)
    share = (lambda x: x / displaced) if displaced > 1e-9 else (lambda x: None)
    return {"dA": dA, "dL": dL, "dX": dX, "displaced": displaced, "share_transport": share(dA), "share_losses": share(-dL),
            "share_surplus": share(-dX), "identity_residual": (level["G"] - level["A"]) - (ref["G"] - ref["A"]) + displaced}


def ava_by_saturation(level: Run, ref: Run) -> dict:
    """Change of AVA heat split into hours in which a feed line is saturated in the REFERENCE run and all other hours."""
    sat = ref.saturated()[list(FEED_LINES)].any(axis=1).to_numpy()
    d = (level.a["AVA_FEED_MW"] - ref.a["AVA_FEED_MW"]).to_numpy()
    return {"hours_sat_ref": int(sat.sum()), "dA_in_sat_hours": float(d[sat].sum()) / 1e3, "dA_other_hours": float(d[~sat].sum()) / 1e3}


def gas_heat_cost_max() -> float:
    """EUR per MWh_th of the least efficient gas boiler (fuel + CO2), from the network config: upper value of one MWh of heat saved."""
    c = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    gas, co2 = c["fuels"]["gas"], c["costs"]["co2_price_eur_per_t"]
    eta = min(c["assets"][k]["thermal_efficiency"] for k in ("hws_boiler", "hww_boiler"))
    return (gas["price_eur_mwh"] + gas["ef_kg_per_mwh_fuel"] / 1000.0 * co2) / eta


def cop_check(a: Run, b: Run) -> dict:
    """COP series of two runs in the hours where both run their heat pump (the exported series is 0 when it is off)."""
    x, y = a.h["COP_hp_wrg"].to_numpy(), b.h["COP_hp_wrg"].to_numpy()
    both = (x > 0) & (y > 0)
    return {"hours": int(both.sum()), "max_abs_diff": float(np.abs(x - y)[both].max()) if both.any() else None}


def point_id(level: str, wp: int) -> str:
    return f"SB-{level}-WP{wp}-T0-none"


def level_metrics(run: Run) -> dict:
    sat = run.saturated()
    hb = run.heat_balance()
    other = sat.drop(columns=list(FEED_LINES)).sum()
    return {"run": run, "hb": hb, "cost": run.cost_rows(), "hp": run.hp(), "tac": ev.tac_of(run.row),
            "imprecise": run.row.get("point_status") == "imprecise",
            "sat_h": {p: int(sat[p].sum()) for p in FEED_LINES}, "sat_any": int(sat[list(FEED_LINES)].any(axis=1).sum()),
            "sat_other_max": int(other.max()), "gen": {c: run.gwh(c) for c in ASSETS}}


def rl_decomposition(runs: dict) -> tuple[dict, list[dict], list[str]]:
    levels, pairs, pending = {}, [], []
    for wp in (0, 8):
        for lv in LEVELS:
            rid = point_id(lv, wp)
            if run_dir(runs, rid) is None:
                pending.append(rid)
                continue
            levels[(lv, wp)] = level_metrics(Run(runs, rid))
        for lv in ("HK2RL40", "HK2RL35"):
            for ref in ("HK2", "HK0"):
                if (lv, wp) not in levels or (ref, wp) not in levels:
                    continue
                a, b = levels[(lv, wp)], levels[(ref, wp)]
                s = split_displaced(a["hb"], b["hb"])
                rec = ev.Iv(b["tac"].lb - a["tac"].ub, b["tac"].ub - a["tac"].lb)          # TAC(ref) - TAC(level)
                loss_eur = max(0.0, -s["dL"]) * 1e3 * gas_heat_cost_max()
                row = {"WP": wp, "level": lv, "ref": ref, "TAC_ref_minus_level_lo": rec.lo, "TAC_ref_minus_level_hi": rec.hi, **s,
                       **ava_by_saturation(a["run"], b["run"]), "loss_value_upper_EUR": loss_eur,
                       "loss_share_of_recovery_upper": loss_eur / rec.lo if rec.lo > 0 else None,
                       "d_revenue_el": a["cost"]["revenue_el"] - b["cost"]["revenue_el"], "d_fuel": a["cost"]["fuel"] - b["cost"]["fuel"],
                       "d_co2": a["cost"]["co2"] - b["cost"]["co2"], "d_other": a["cost"]["other"] - b["cost"]["other"],
                       "imprecise": a["imprecise"] or b["imprecise"]}
                if wp:
                    c = cop_check(a["run"], b["run"])
                    row.update(cop_level=a["hp"]["cop"], cop_ref=b["hp"]["cop"], cop_common_hours=c["hours"], cop_max_abs_diff=c["max_abs_diff"])
                pairs.append(row)
    return levels, pairs, pending


# ───────────────────────────── charge sources ─────────────────────────────
def trace_mix(nodes: list[str], links: list[tuple[str, str, np.ndarray]], injections: dict[str, np.ndarray], k: int) -> np.ndarray:
    """Proportional-sharing flow tracing. links = (from, to, signed flow [MW] per hour, negative = reverse direction); injections[node] =
    hours x k classes [MW]. Returns hours x nodes x k: the class shares of the heat mixed in every node (0 where nothing flows in)."""
    hours = len(next(iter(injections.values())))
    ix = {n: i for i, n in enumerate(nodes)}
    inflow = np.zeros((hours, len(nodes), len(nodes)))             # [t, n, m] = flow m -> n
    for f, t, q in links:
        inflow[:, ix[t], ix[f]] += np.clip(q, 0, None)
        inflow[:, ix[f], ix[t]] += np.clip(-q, 0, None)
    inj = np.zeros((hours, len(nodes), k))
    for n, v in injections.items():
        inj[:, ix[n], :] += np.clip(v, 0, None)
    total = inj.sum(axis=2) + inflow.sum(axis=2)
    mat = -inflow
    diag = np.arange(len(nodes))
    mat[:, diag, diag] += np.where(total > 1e-9, total, 1.0)
    mat[total <= 1e-9] = 0.0
    t_idx, n_idx = np.nonzero(total <= 1e-9)
    mat[t_idx, n_idx, n_idx] = 1.0
    return np.linalg.solve(mat, inj)


def node_injections(run: Run, site: str | None) -> tuple[dict[str, np.ndarray], np.ndarray]:
    """Per node hours x (CLASSES + storage discharge) [MW]; second value: charge taken from the node bus [MW]."""
    n = len(run.a)
    inj: dict[str, np.ndarray] = {}
    for col in ASSETS:
        v = inj.setdefault(NODE_OF[col], np.zeros((n, len(CLASSES) + 1)))
        v[:, CLASSES.index(CLASS_OF[col])] += run.a[col].to_numpy()
    bus_charge = np.zeros(n)
    if site:
        v = inj.setdefault(TES_NODE[site], np.zeros((n, len(CLASSES) + 1)))
        v[:, len(CLASSES)] += run.h["Q_storage_discharge_MW"].to_numpy()
        if site == "hub":
            bus_charge = run.h["Q_storage_charge_MW"].to_numpy()
    return inj, bus_charge


def node_residuals(run: Run, site: str | None) -> pd.DataFrame:
    """hours x node: injection + inflow - outflow - demand - bus charge = heat that leaves the node as loss offset or surplus (>= 0)."""
    inj, charge = node_injections(run, site)
    nodes = sorted(set(run.pipes["from"]) | set(run.pipes["to"]))
    total_demand = run.h["Q_demand_total_MW"].to_numpy()
    res = {n: np.zeros(len(total_demand)) for n in nodes}
    for n, v in inj.items():
        res[n] += v.sum(axis=1)
    for pid, r in run.pipes.iterrows():
        q = run.q[pid].to_numpy() * np.where(run.m[pid].to_numpy() >= 0, 1.0, -1.0)
        res[r["from"]] -= q
        res[r["to"]] += q
    for n in run.node_demand.columns:
        res[n] -= run.node_demand[n].to_numpy()
    res["j_man"] -= total_demand - run.node_demand.sum(axis=1).to_numpy()      # j_man's demand is not in nodes_state
    if site == "hub":
        res["j_hkw"] -= charge
    return pd.DataFrame(res)


def hub_charge_by_class(run: Run) -> dict:
    inj, charge = node_injections(run, "hub")
    nodes = sorted(set(run.pipes["from"]) | set(run.pipes["to"]))
    links = [(r["from"], r["to"], run.q[pid].to_numpy() * np.where(run.m[pid].to_numpy() >= 0, 1.0, -1.0))
             for pid, r in run.pipes.iterrows()]
    mix = trace_mix(nodes, links, inj, len(CLASSES) + 1)[:, nodes.index("j_hkw"), :]
    by = (mix * charge[:, None]).sum(axis=0) / 1e3
    out = {c: float(by[i]) for i, c in enumerate(CLASSES)}
    out["Speicher"] = float(by[len(CLASSES)])
    return out


def extra_generation(run: Run, ref: Run) -> dict:
    """Generation of the run minus the run without storage, summed over the hours in which the storage takes net heat."""
    net = (run.h["Q_storage_charge_MW"] - run.h["Q_storage_discharge_MW"]).to_numpy()
    ch = net > 1e-3
    out = {c: 0.0 for c in CLASSES}
    for col in ASSETS:
        out[CLASS_OF[col]] += float((run.a[col].to_numpy() - ref.a[col].to_numpy())[ch].sum()) / 1e3
    if run.row.get("TES_site") == "source":                        # the hot channel is heat pump output that is not on the bus
        out["WP"] += float(dump_series(run.dir, "hp_sb_Q_hot")[ch].sum()) / 1e3
    out["net_charge"] = float(net[ch].sum()) / 1e3
    return out


def storage_rows(runs: dict) -> tuple[list[dict], list[str]]:
    rows, pending = [], []
    for hk, label, rid, site, ref_id in STORAGE:
        if run_dir(runs, rid) is None or run_dir(runs, ref_id) is None:
            pending.append(rid)
            continue
        run, ref = Run(runs, rid), Run(runs, ref_id)
        qc, qd = run.h["Q_storage_charge_MW"].to_numpy(), run.h["Q_storage_discharge_MW"].to_numpy()
        e = float(run.row["TES_MWh"])
        row = {"HK": hk, "site": label, "id": rid, "charge_GWh": float(qc.sum()) / 1e3, "discharge_GWh": float(qd.sum()) / 1e3,
               "cycles": float(qd.sum()) / e, "charge_hours": int((qc > 1e-3).sum()), "P_used_MW": float((qc + qd).max()),
               "simultaneous_GWh": float(np.minimum(qc, qd).sum()) / 1e3, "imprecise": run.row.get("point_status") == "imprecise",
               "ref_imprecise": ref.row.get("point_status") == "imprecise"}
        row["cycles_net"] = (float(qd.sum()) - float(np.minimum(qc, qd).sum())) / e
        res = node_residuals(run, site)
        row["node_balance_min_MW"] = float(res.min().min())
        if site == "source":
            hot = dump_series(run.dir, "hp_sb_Q_hot")
            row["hot_channel_max_dev_MW"] = float(np.abs(hot - dump_series(run.dir, "tes_sb_Qc")).max())
            by = {c: (row["charge_GWh"] if c == "WP" else 0.0) for c in CLASSES}
            by["Speicher"] = 0.0
        else:
            by = hub_charge_by_class(run)
        row.update({f"src_{c}_GWh": v for c, v in by.items()})
        row.update({f"extra_{c}_GWh": v for c, v in extra_generation(run, ref).items()})
        hp = run.hp()
        row.update(hp_heat_GWh=hp["Q"], hp_cop=hp["cop"], hp_cop_ref=ref.hp()["cop"])
        rows.append(row)
    return rows, pending


# ───────────────────────────── markdown ─────────────────────────────
def de(x, nd=1) -> str:
    return "–" if x is None else f"{x:,.{nd}f}".replace(",", " ").replace(".", ",")


def signed(x, nd=1) -> str:
    return "–" if x is None else ("+" if x > 0 else "") + de(x, nd)


def pct(x) -> str:
    return "–" if x is None else de(100 * x, 1) + " %"


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|---|" + "---|" * (len(head) - 1)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


NAMES = {"HK0": "HK0", "HK2": "HK2 (RL 45)", "HK2RL40": "HK2-RL40", "HK2RL35": "HK2-RL35"}


def rl_markdown(levels: dict, pairs: list[dict], pending: list[str]) -> str:
    L = ["# HK2-RL zerlegt: woher kommt die Erholung? (ohne Solver, aus den Ergebnisdateien)", ""]
    if pending:
        L += [f"Noch ausstehend (nicht gerechnet): {', '.join(pending)}.", ""]
    for wp in (0, 8):
        cols = [lv for lv in LEVELS if (lv, wp) in levels]
        if not cols:
            continue
        M = [levels[(lv, wp)] for lv in cols]
        L += [f"## WP {wp} MW, ohne Speicher", ""]
        rows = [["TAC [M€/a]"] + [f"[{de(m['tac'].lb / 1e6, 3)}; {de(m['tac'].ub / 1e6, 3)}]" + (" ungenau" if m["imprecise"] else "") for m in M],
                ["AVA-Wärme [GWh/a]"] + [de(m["hb"]["A"], 2) for m in M],
                ["Netzverluste [GWh/a]"] + [de(m["hb"]["L"], 2) for m in M],
                ["Überschuss G − D − L [GWh/a]"] + [de(m["hb"]["X"], 2) for m in M]]
        for p in FEED_LINES:
            rows.append([f"Stunden ≥ 99 % Massenstrom: {p}"] + [de(m["sat_h"][p], 0) for m in M])
        rows += [["Stunden mit mindestens einer Einspeiseleitung ≥ 99 %"] + [de(m["sat_any"], 0) for m in M],
                 ["Höchste Stundenzahl ≥ 99 % einer anderen Leitung"] + [de(m["sat_other_max"], 0) for m in M]]
        if wp:
            rows += [["WP-Wärme [GWh/a]"] + [de(m["hp"]["Q"], 2) for m in M],
                     ["Mittlerer COP der WP (Wärme/Strom)"] + [de(m["hp"]["cop"], 2) for m in M]]
        else:
            rows.append(["Mittlerer COP der WP"] + ["keine WP"] * len(M))
        rows += [["Stromerlös [M€/a]"] + [de(m["cost"]["revenue_el"] / 1e6, 3) for m in M],
                 ["Brennstoff [M€/a]"] + [de(m["cost"]["fuel"] / 1e6, 3) for m in M],
                 ["CO₂ [M€/a]"] + [de(m["cost"]["co2"] / 1e6, 3) for m in M],
                 ["Übrige Zeilen (O&M, Netzentgelte, Dump, Kapital) [M€/a]"] + [de(m["cost"]["other"] / 1e6, 3) for m in M],
                 ["Zielfunktion (Brennstoff + CO₂ + Übrige − Erlös) [M€/a]"] + [de(m["cost"]["total"] / 1e6, 3) for m in M]]
        for col in ASSETS:
            if any(m["gen"][col] > 0.005 for m in M):
                rows.append([f"Erzeugung {col.replace('_MW', '')} [GWh/a]"] + [de(m["gen"][col], 2) for m in M])
        L += table(["Größe"] + [NAMES[c] for c in cols], rows)
    for ref in ("HK2", "HK0"):
        P = [p for p in pairs if p["ref"] == ref]
        if not P:
            continue
        L += [f"## Zerlegung gegen {NAMES[ref]}", "",
              "Verdrängte Nicht-AVA-Wärme = ΔAVA − ΔVerluste − ΔÜberschuss (Wärmebilanz, exakt; Δ = Stufe − Bezug)." +
              (" Gegen HK2 ist das die Erholung." if ref == "HK2" else
               " Gegen HK0 unterscheiden sich Vorlauf UND Rücklauf; die Teile haben verschiedene Vorzeichen, Anteile sind dort nur Rechengrößen."), ""]
        head = ["Größe"] + [f"{NAMES[p['level']]}, WP {p['WP']}" for p in P]
        rows = [["TAC(Bezug) − TAC(Stufe) [M€/a]"] + [f"[{de(p['TAC_ref_minus_level_lo'] / 1e6, 3)}; {de(p['TAC_ref_minus_level_hi'] / 1e6, 3)}]" for p in P],
                ["ΔAVA-Wärme [GWh/a]"] + [signed(p["dA"], 2) for p in P],
                ["ΔNetzverluste [GWh/a]"] + [signed(p["dL"], 2) for p in P],
                ["ΔÜberschuss [GWh/a]"] + [signed(p["dX"], 2) for p in P],
                ["Verdrängte Nicht-AVA-Wärme [GWh/a]"] + [signed(p["displaced"], 2) for p in P]]
        if ref == "HK2":
            rows += [["Anteil Transport (mehr AVA-Wärme im Netz)"] + [pct(p["share_transport"]) for p in P],
                     ["Anteil Netzverluste (Wärmemenge)"] + [pct(p["share_losses"]) for p in P],
                     ["Anteil weniger Überschuss"] + [pct(p["share_surplus"]) for p in P],
                     ["Verluste in Geld, Obergrenze [k€/a]"] + [de(p["loss_value_upper_EUR"] / 1e3, 0) for p in P],
                     ["… höchstens dieser Anteil der Erholung"] + [pct(p["loss_share_of_recovery_upper"]) for p in P]]
        rows += [[f"Stunden mit gesättigter Einspeisung im Bezug ({NAMES[ref]})"] + [de(p["hours_sat_ref"], 0) for p in P],
                 ["ΔAVA in diesen Stunden [GWh/a]"] + [signed(p["dA_in_sat_hours"], 2) for p in P],
                 ["ΔAVA in allen übrigen Stunden [GWh/a]"] + [signed(p["dA_other_hours"], 2) for p in P],
                 ["ΔStromerlös [M€/a]"] + [signed(p["d_revenue_el"] / 1e6, 3) for p in P],
                 ["ΔBrennstoff [M€/a]"] + [signed(p["d_fuel"] / 1e6, 3) for p in P],
                 ["ΔCO₂ [M€/a]"] + [signed(p["d_co2"] / 1e6, 3) for p in P],
                 ["ΔÜbrige [M€/a]"] + [signed(p["d_other"] / 1e6, 3) for p in P]]
        if any("cop_level" in p for p in P):
            rows += [["COP Stufe / Bezug"] + [f"{de(p['cop_level'], 2)} / {de(p['cop_ref'], 2)}" if "cop_level" in p else "–" for p in P],
                     ["COP-Reihe: gemeinsame WP-Stunden, größte Abweichung"] +
                     [f"{de(p['cop_common_hours'], 0)} h, {p['cop_max_abs_diff']:.1g}" if "cop_level" in p else "–" for p in P]]
        L += table(head, rows)
    L += ["## Lesehilfe", "",
          f"* Obergrenze der Verluste: jede eingesparte MWh Verlust zum teuersten Gaskessel ({de(gas_heat_cost_max(), 2)} €/MWh_th aus der Netz-Konfiguration).",
          "* COP: Der Rücklauf geht in diesem Modell nicht in den COP ein (COP aus Vorlauf-Heizkurve und Quellentemperatur). HK2-RL hat den "
          "HK2-Vorlauf, also dieselbe COP-Reihe: Anteil des COP an der Erholung = 0 **durch die Modellannahme**, kein Befund über reale "
          "Wärmepumpen (real stiege der COP mit niedrigerem Rücklauf eher).",
          "* Mittelwerte des COP unterscheiden sich nur, weil die WP in anderen Stunden läuft."]
    return "\n".join(L) + "\n"


def storage_markdown(rows: list[dict], pending: list[str]) -> str:
    L = ["# Speicher an Hub und Quelle: Entlademenge, Ladequellen, Zyklen (146 MWh, WP 8 MW; ohne Solver)", ""]
    if pending:
        L += [f"Noch ausstehend (nicht gerechnet): {', '.join(pending)}.", ""]
    if not rows:
        return "\n".join(L) + "\n"
    head = ["Größe"] + [f"{r['HK']} {r['site']}" + (" (ungenau)" if r["imprecise"] else "") for r in rows]
    body = [["genutzte Spitze max(Qc+Qd) [MW]"] + [de(r["P_used_MW"], 1) for r in rows],
            ["geladen [GWh/a]"] + [de(r["charge_GWh"], 2) for r in rows],
            ["entladen [GWh/a]"] + [de(r["discharge_GWh"], 2) for r in rows],
            ["Zyklen (entladen / 146 MWh)"] + [de(r["cycles"], 1) for r in rows],
            ["Ladestunden"] + [de(r["charge_hours"], 0) for r in rows],
            ["davon in derselben Stunde geladen UND entladen [GWh/a]"] + [de(r["simultaneous_GWh"], 2) for r in rows],
            ["Zyklen ohne diese Durchleitung"] + [de(r["cycles_net"], 1) for r in rows]]
    for key, name in (("WP", "WP"), ("KWK", "KWK (HKW, GTOST, BMHKW)"), ("AVA", "AVA"), ("Kessel", "sonstige: Gaskessel"), ("P2H", "sonstige: P2H"),
                      ("Speicher", "sonstige: gleichzeitige Entladung")):
        body.append([f"Anteil am Ladestrom: {name}"] + [pct(r[f"src_{key}_GWh"] / r["charge_GWh"]) if r["charge_GWh"] else "–" for r in rows])
    body.append(["WP-Wärme gesamt [GWh/a] (COP)"] + [f"{de(r['hp_heat_GWh'], 2)} ({de(r['hp_cop'], 2)})" for r in rows])
    body.append(["… ohne Speicher (COP)"] + [f"({de(r['hp_cop_ref'], 2)})" for r in rows])
    L += table(head, body)
    L += ["## Zweite Sicht: was wird in den Ladestunden zusätzlich erzeugt? (gegen den Lauf ohne Speicher, GWh/a)", ""]
    body = [["Netto-Ladung in diesen Stunden"] + [de(r["extra_net_charge_GWh"], 2) for r in rows]]
    for key in CLASSES:
        body.append([f"Δ {key}"] + [signed(r[f"extra_{key}_GWh"], 2) for r in rows])
    L += table(head, body)
    L += ["## Methode und Grenzen", "",
          "* Quelle: der Speicher lädt laut Modell-Nebenbedingung nur aus dem Heißkanal der WP (Qc = Q_hot; im Dump geprüft) — 100 % WP ist "
          "eine Eigenschaft des Standort-Modells, kein Ergebnis.",
          "* Hub: stündliche Rückverfolgung mit proportionaler Mischung an jedem Knoten (Erzeuger + Rohrzuflüsse + Entladung); die Ladung nimmt "
          "die Mischung von j_hkw. Es ist eine Zuordnungskonvention, keine messbare Größe.",
          "* Zweite Sicht: Differenz zweier getrennt optimierter Läufe (Lücken bis 0,17 %); sie zeigt, was für das Laden hochfährt, enthält aber auch "
          "andere Verschiebungen. Summe der Δ = Netto-Ladung + Änderung von Verlust und Überschuss in diesen Stunden.",
          "* Knotenbilanz-Kontrolle: kleinster Knotenrest (Zufluss − Abfluss − Bedarf − Ladung) je Lauf [MW]: " +
          ", ".join(f"{r['HK']} {r['site']} {r['node_balance_min_MW']:.3f}" for r in rows) + " (≥ 0 bis auf Rundung)."]
    return "\n".join(L) + "\n"


def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    runs = ev.load_runs(True)
    OUT.mkdir(parents=True, exist_ok=True)
    levels, pairs, pend_rl = rl_decomposition(runs)
    (OUT / "hk2rl_zerlegung.md").write_text(rl_markdown(levels, pairs, pend_rl), encoding="utf-8")
    write_csv("hk2rl_zerlegung.csv", pairs)
    rows, pend_s = storage_rows(runs)
    (OUT / "speicher_ladequellen.md").write_text(storage_markdown(rows, pend_s), encoding="utf-8")
    write_csv("speicher_ladequellen.csv", rows)
    bad = [p for p in pairs if abs(p["identity_residual"]) > 1e-6]
    print(f"levels {sorted(levels)}\npairs {len(pairs)}, pending {pend_rl}\nstorage rows {len(rows)}, pending {pend_s}\n"
          f"balance identity violations {len(bad)}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
