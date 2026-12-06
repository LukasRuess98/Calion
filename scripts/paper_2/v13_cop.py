"""v13.2 follow-up (author 2026-12-04), READ ONLY, no solver, no model change: how the heat pump COP is coupled to the temperatures,
and whether the hot (charging) channel produces heat beyond the waste heat limit of the network channel.

Writes docs/paper_2/agent_reports/v13/tables/cop_kopplung.md. All series are rebuilt from the model's OWN input table
(calion.run.workflow._build_workflow_inputs, i.e. including the 3 h hold of the loader, see report) and the model's own COP function,
and are checked against the exported results of the runs.

usage: python scripts/paper_2/v13_cop.py     (tests: tests/v12/test_v13_cop.py)
"""
from __future__ import annotations

import copy
import logging
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import v12_eval as ev  # noqa: E402
import v13_decomp as dc  # noqa: E402
from calion.models import cop_calculator as cc  # noqa: E402
from calion.utils.cop_wrapper import build_source_temperature_series, precompute_cop  # noqa: E402

ROOT, OUT = ev.ROOT, ev.OUT_V13
CHARGE_C = 95.0                          # min(T_VL_max of the stage = 122 degC, store ceiling 95 degC): scenario_runner.py:1060-1067
STAGES = ("HK0", "HK2", "HK2RL40", "HK2RL35")
POINTS = (("WP8, ohne Speicher", tuple(f"SB-{s}-WP8-T0-none" for s in STAGES)),
          ("WP8, 146 MWh an der Quelle", tuple(f"SB-{s}-WP8-T146-source" for s in STAGES)),
          ("WP8, 146 MWh am Hub (gleiche Anbindung, C3)", ("SB-HK0-WP8-T146-hub-cap25", "SB-HK2-WP8-T146-hub-cap42", None, None)),
          ("WP8, 146 MWh am Hub (unbeschränkt)", ("SB-HK0-WP8-T146-hub", "SB-HK2-WP8-T146-hub", None, None)))
LIMIT_RUNS = ("SB-HK0-WP8-T0-none", "SB-HK2-WP8-T0-none", "SB-HK0-WP8-T146-source", "SB-HK2-WP8-T146-source",
              "SB-HK2RL40-WP8-T146-source", "SB-HK2RL35-WP8-T146-source", "SB-HK2-WP8-T146-hub-cap42")


def model_inputs(overrides: dict | None = None):
    from calion.run.workflow import _build_workflow_inputs
    logging.disable(logging.CRITICAL)
    try:
        inp = _build_workflow_inputs([str(dc.CFG)], overrides=overrides)
    finally:
        logging.disable(logging.NOTSET)
    col = lambda n: np.array([float(inp.table[n][i]) for i in range(len(inp.table))])  # noqa: E731
    return inp.cfg, inp.table, col


def cop_series(cfg: dict, table, t_sink: np.ndarray, t_src: np.ndarray, t_ret_c: float | None = None) -> np.ndarray:
    """The model's COP function. t_ret_c = None keeps the configured sink inlet (a constant, 60 degC for Stadtbach)."""
    c = copy.deepcopy(cfg)
    if t_ret_c is not None:
        c["heat_pumps"]["cop"]["sink_defaults"]["Tsink_in_K"] = t_ret_c + 273.15
    return precompute_cop(T_VL_ts=t_sink, T_source_ts=t_src, table=table, cfg=c, hp_type="standard")


def cop_mean_sink_only(cfg: dict, t_sink: np.ndarray, t_src: np.ndarray, t_ret_c: float) -> np.ndarray:
    """Variant: the return enters ONLY the log-mean sink temperature Ls; the correlation terms keep the configured inlet."""
    cop = cfg["heat_pumps"]["cop"]
    eta, fq = float(cfg["heat_pumps"]["types"]["standard"]["eta"]), float(cfg["heat_pumps"]["types"]["standard"]["FQ"])
    dt, dtpp = float(cop["deltaT_K"]), float(cop["deltaTpp_K"])
    ts_in_cfg = float(cop["sink_defaults"]["Tsink_in_K"])
    out = []
    for ts_out, tin in zip(t_sink + 273.15, t_src + 273.15):
        tout = max(tin - dt, 1.0)
        ls, lsrc = cc._lmtd(ts_out, t_ret_c + 273.15), cc._lmtd(tin, tout)
        mdts = 0.2 * (ts_out - tout + 2 * dtpp) + 0.2 * (ts_out - ts_in_cfg) + 0.016
        qww = 0.0014 * (ts_out - tout + 2 * dtpp) - 0.0015 * (ts_out - ts_in_cfg) + 0.039
        a = ls / max(1e-9, ls - lsrc)
        b = (1 + (mdts + dtpp) / max(1e-9, ls)) / (1 + (mdts + 0.5 * (tin - tout) + 2 * dtpp) / max(1e-9, ls - lsrc))
        val = a * b * eta * (1 - qww) + 1 - eta - fq
        out.append(val if val >= cc.COP_MIN else float(cop.get("cop_fallback", cc.COP_DEFAULT)))
    return np.clip(np.array(out), cc.COP_MIN, cc.COP_MAX_SYSTEM_BUILDER)


def scop(q: np.ndarray, cop: np.ndarray) -> float:
    return float(q.sum() / (q / cop).sum())


def hp_vars(run: dc.Run) -> tuple[np.ndarray, np.ndarray]:
    q = dc.dump_series(run.dir, "hp_sb_Q_wrg")
    try:
        hot = dc.dump_series(run.dir, "hp_sb_Q_hot")
    except KeyError:
        hot = np.zeros_like(q)
    return q, hot


def evaporator_draw(q_bus: np.ndarray, q_hot: np.ndarray, cop_bus: np.ndarray, cop_hot: np.ndarray) -> np.ndarray:
    """Heat taken from the source by both channels [MW]: output minus electricity."""
    return q_bus * (1.0 - 1.0 / cop_bus) + q_hot * (1.0 - 1.0 / cop_hot)


def above_source_limit(q_bus: np.ndarray, q_hot: np.ndarray, qc: np.ndarray, qd: np.ndarray, w: np.ndarray) -> dict:
    """Heat pump heat beyond the waste heat limit w [MW] that the network channel alone has to respect, and the pass-through hours."""
    over = np.maximum(0.0, q_bus + q_hot - w)
    sim = (qc > 1e-3) & (qd > 1e-3)
    return {"bus_max_excess_MW": float((q_bus - w).max()), "over_GWh": float(over.sum()) / 1e3, "over_h": int((over > 1e-3).sum()),
            "hot_GWh": float(q_hot.sum()) / 1e3, "sim_h": int(sim.sum()), "pass_GWh": float(np.minimum(qc, qd)[sim].sum()) / 1e3,
            "sim_bus_at_limit_share": float((np.abs(q_bus - w)[sim] < 1e-2).mean()) if sim.any() else None,
            "sim_over_limit_share": float((over[sim] > 1e-3).mean()) if sim.any() else None,
            "over_in_sim_GWh": float(over[sim].sum()) / 1e3}


def collect(runs: dict) -> dict:
    cfg, table, col = model_inputs()
    w, t_aw, t_amb = col("WRG1Q_MW"), col("WRG_1_Celsius"), col("outdoor_temp_C")
    t_src = build_source_temperature_series(w, t_aw, t_amb)
    ref = {s: dc.Run(runs, f"SB-{s}-WP8-T0-none") for s in ("HK0", "HK2")}
    t_vl = {s: r.h["T_supply_C"].to_numpy(float) for s, r in ref.items()}
    t_vl["HK2RL40"] = t_vl["HK2RL35"] = t_vl["HK2"]                     # same supply curve by definition of the stage
    inp = {s: cop_series(cfg, table, t, t_src) for s, t in t_vl.items()}
    cop_hot = np.clip(cop_series(cfg, table, np.full(len(w), CHARGE_C), t_src), 1.01, 8.0)
    check = {}
    for s, r in ref.items():
        x = r.h["COP_hp_wrg"].to_numpy(float)
        on = x > 0
        check[r.id] = float(np.abs(x - inp[s])[on].max())
    limit = {}
    for rid in LIMIT_RUNS:
        r = dc.Run(runs, rid)
        q, hot = hp_vars(r)
        limit[rid] = above_source_limit(q, hot, r.h["Q_storage_charge_MW"].to_numpy(float),
                                        r.h["Q_storage_discharge_MW"].to_numpy(float), w)
        draw_over = np.maximum(0.0, evaporator_draw(q, hot, inp["HK0" if "HK0" in rid else "HK2"], cop_hot) - w)
        limit[rid].update(draw_over_GWh=float(draw_over.sum()) / 1e3, draw_over_h=int((draw_over > 1e-3).sum()))
        if rid.endswith("source"):
            s = "HK0" if "HK0" in rid else "HK2"
            p = r.h["P_hp_el_MW"].to_numpy(float)
            check[rid + " (P_el = Q/COP + Q_hot/COP_hot, MW)"] = float(np.abs(p - q / inp[s] - hot / cop_hot).max())
    # counterfactual: the stage's own return in the sink, heat profile of the HK2 run held fixed
    q2 = hp_vars(ref["HK2"])[0]
    price = col("strompreis_EUR_MWh")
    var = {"Modell (Senkeneintritt 60 °C)": (inp["HK2"], inp["HK2"]),
           "Rücklauf der Stufe als Senkeneintritt (45 / 40 °C)":
               (cop_series(cfg, table, t_vl["HK2"], t_src, 45.0), cop_series(cfg, table, t_vl["HK2"], t_src, 40.0)),
           "Rücklauf nur in der mittleren Senkentemperatur (45 / 40 °C)":
               (cop_mean_sink_only(cfg, t_vl["HK2"], t_src, 45.0), cop_mean_sink_only(cfg, t_vl["HK2"], t_src, 40.0))}
    cf = []
    for name, (c45, c40) in var.items():
        dp = q2 / c45 - q2 / c40
        cf.append({"variant": name, "scop_45": scop(q2, c45), "scop_40": scop(q2, c40), "mean_45": float(c45.mean()),
                   "mean_40": float(c40.mean()), "d_el_MWh": float(dp.sum()), "d_value_EUR": float((dp * price).sum()),
                   "d_el_vs_model_MWh": float((q2 / inp["HK2"] - q2 / c40).sum())})
    rmean = float(ref["HK0"].h["T_return_C"].mean())
    q0 = hp_vars(ref["HK0"])[0]
    hk0 = {"return_mean": rmean, "scop_model": scop(q0, inp["HK0"]),
           "scop_real_return": scop(q0, cop_series(cfg, table, t_vl["HK0"], t_src, rmean))}
    return {"inp": inp, "t_vl": t_vl, "t_src": t_src, "cop_hot": cop_hot, "check": check, "limit": limit, "cf": cf, "hk0": hk0,
            "n_below_60": {s: int((t < 60.0 - 1e-9).sum()) for s, t in t_vl.items()}}


def run_scop(runs: dict, rid: str | None) -> str:
    if rid is None or rid not in runs or not runs[rid].get("HP_SCOP"):
        return "–" if rid is None else "ausstehend"
    return dc.de(float(runs[rid]["HP_SCOP"]), 3)


def markdown(runs: dict, d: dict) -> str:
    de, table = dc.de, dc.table
    L = ["# COP-Kopplung der Wärmepumpe (nur gelesen und nachgerechnet, kein Solver, keine Modelländerung)", "",
         "Alle Reihen aus der Eingangstabelle des Modells selbst (also mit dem 3-Stunden-Halten des Laders) und aus der COP-Funktion "
         "des Modells.", "", "## Was in den COP eingeht", ""]
    L += table(["Größe", "Netzkanal Q", "Heißkanal Q_hot", "Ort"], [
        ["Senkenaustritt", "Vorlaufreihe der HK-Stufe", f"Konstante {CHARGE_C:.0f} °C = min(122 °C, Speicherdecke 95 °C), alle Stufen",
         "`scenario_runner.py:1038-1044` bzw. `:1060-1076`"],
        ["Senkeneintritt (Rücklauf)", "Konstante **60 °C**", "Konstante **60 °C**",
         "`Stadtbach_topo.yaml:855` (`Tsink_in_K: 333.15`), `cop_calculator.py:195`"],
        ["Quelle", "Abwärme `WRG_1_Celsius` (Ersatz Außenluft nur, wenn `WRG1Q_MW` = 0; kommt nicht vor)", "dieselbe",
         "`cop_wrapper.py:19-44`, `scenario_runner.py:1026-1030`"],
        ["Quellenabkühlung / Grädigkeit", "20 K / 5 K", "dieselbe", "`Stadtbach_topo.yaml:856-857`"],
        ["η / FQ", "0,75 / 0,10", "dieselbe", "`Stadtbach_topo.yaml:865-866`"],
        ["99 °C (`Tsink_out_K`)", "nicht benutzt (nur Rückfall ohne Reihe)", "nicht benutzt", "`cop_calculator.py:194, 216`"]])
    L += ["Formel (`calion/models/cop_calculator.py:182-241`, `_calculate_analytical`), alle Temperaturen in K:", "", "```",
          "T_a = Senkenaustritt, T_r = Senkeneintritt = 333,15, T_q = Quelle, T_q2 = T_q - 20",
          "L_s = LMTD(T_a, T_r)           L_q = LMTD(T_q, T_q2)",
          "m   = 0,2*(T_a - T_q2 + 10) + 0,2*(T_a - T_r) + 0,016",
          "w   = 0,0014*(T_a - T_q2 + 10) - 0,0015*(T_a - T_r) + 0,039",
          "A   = L_s / (L_s - L_q)",
          "B   = (1 + (m + 5)/L_s) / (1 + (m + 0,5*(T_q - T_q2) + 10)/(L_s - L_q))",
          "COP = A * B * 0,75 * (1 - w) + 1 - 0,75 - 0,10        (unter 1,01: Ersatzwert 3,0; Obergrenze 12)",
          "```", "", "Strom: `P_el = Q_wrg/COP + Q_def/COP_def + Q_hot/COP_hot` (`heat_pump.py:256-260`; Q_def ist aus).", "",
          "Kontrolle gegen die Läufe (größte Abweichung nachgerechnet gegen exportiert): " +
          "; ".join(f"{k}: {v:.1e}" for k, v in d["check"].items()) + ".", "",
          "## COP-Reihen und SCOP nebeneinander", ""]
    s = STAGES
    L += table(["Größe", "HK0", "HK2", "HK2-RL40", "HK2-RL35"], [
        ["Vorlauf, Jahresmittel [°C]"] + [de(float(d["t_vl"][k].mean()), 1) for k in s],
        ["Rücklauf der Stufe [°C]", "gemessen, Mittel " + de(d["hk0"]["return_mean"], 1), "45", "40", "35"],
        ["Eingangsreihe COP, Mittel über 8.760 h"] + [de(float(d["inp"][k].mean()), 3) for k in s],
        ["Heißkanal COP, Mittel"] + [de(float(d["cop_hot"].mean()), 3)] * len(s)] +
        [[f"SCOP {name}"] + [run_scop(runs, i) for i in ids] for name, ids in POINTS])
    gap = max(float(np.abs(d["inp"][k] - d["inp"]["HK2"]).max()) for k in ("HK2RL40", "HK2RL35"))
    L += [f"Eingangsreihe HK2-RL40 und HK2-RL35 = HK2 (größte Abweichung {gap:.1e}). "
          "Unterschiede im SCOP zwischen HK2, RL40 und RL35 kommen nur aus den Betriebsstunden.", "",
          "## Falls der Rücklauf einginge (Wärmeprofil des HK2-Laufs festgehalten)", ""]
    L += table(["Rechenweg", "SCOP bei RL 45 (HK2)", "SCOP bei RL 40", "Zuwachs RL40 gegen HK2", "Strom weniger [MWh/a]",
                "bewertet zum Spotpreis [k€/a]"],
               [[c["variant"], de(c["scop_45"], 3), de(c["scop_40"], 3),
                 dc.signed(c["scop_40"] - c["scop_45"], 3) + " (" + dc.signed(100 * (c["scop_40"] / c["scop_45"] - 1), 1) + " %)",
                 de(c["d_el_MWh"], 0), de(c["d_value_EUR"] / 1e3, 1)] for c in d["cf"]])
    L += [f"Gegenüber dem heutigen Modell (Eintritt 60 °C) bräuchte RL40 bei sonst gleichem Betrieb "
          f"{de(d['cf'][1]['d_el_vs_model_MWh'], 0)} MWh/a weniger Strom (Rechenweg 2). HK0 zum Vergleich: SCOP {de(d['hk0']['scop_model'], 3)} "
          f"mit 60 °C, {de(d['hk0']['scop_real_return'], 3)} mit dem Mittel des gemessenen Rücklaufs. Ohne Reaktion des Fahrplans.", "",
          f"Stunden mit Vorlauf unter der 60-°C-Konstanten: " + ", ".join(f"{k} {v}" for k, v in d["n_below_60"].items()) + ".", "",
          "## Heißkanal und Abwärmegrenze (Durchleiten an der Quelle)", "",
          "Die Mengengrenze `Q_wrg <= WRG1Q_MW` (`heat_pump.py:334-337`) gilt nur für den Netzkanal. Für `Q_hot` gibt es nur die "
          "Leistungsgrenze `Q + Q_hot <= 8 MW` (`heat_pump.py:226-230`). Die Modellregel begrenzt die abgegebene Wärme; die Daten "
          "heißen „verfügbare Abwärmeleistung“. Darunter steht deshalb zusätzlich die Entnahme aus der Quelle.", ""]
    ids = list(d["limit"])
    L += table(["Größe"] + [i.replace("SB-", "") for i in ids], [
        ["Netzkanal über der Grenze, höchstens [MW]"] + [de(max(0.0, d["limit"][i]["bus_max_excess_MW"]), 3) for i in ids],
        ["Heißkanal [GWh/a]"] + [de(d["limit"][i]["hot_GWh"], 2) for i in ids],
        ["WP-Wärme ÜBER der Abwärmegrenze [GWh/a]"] + [de(d["limit"][i]["over_GWh"], 2) for i in ids],
        ["… in Stunden"] + [de(d["limit"][i]["over_h"], 0) for i in ids],
        ["physikalische Lesart: Entnahme aus der Quelle (Wärme minus Strom, beide Kanäle) ÜBER der Abwärme [GWh/a]"] +
        [de(d["limit"][i]["draw_over_GWh"], 2) for i in ids],
        ["… in Stunden (physikalische Lesart)"] + [de(d["limit"][i]["draw_over_h"], 0) for i in ids],
        ["Stunden mit Laden und Entladen zugleich"] + [de(d["limit"][i]["sim_h"], 0) for i in ids],
        ["… davon Netzkanal an der Abwärmegrenze"] + [dc.pct(d["limit"][i]["sim_bus_at_limit_share"]) for i in ids],
        ["… davon WP-Wärme über der Grenze"] + [dc.pct(d["limit"][i]["sim_over_limit_share"]) for i in ids],
        ["durchgeleitete Menge min(Qc, Qd) [GWh/a]"] + [de(d["limit"][i]["pass_GWh"], 2) for i in ids]])
    return "\n".join(L) + "\n"


def main() -> int:
    runs = ev.load_runs(True)
    d = collect(runs)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "cop_kopplung.md").write_text(markdown(runs, d), encoding="utf-8")
    print((OUT / "cop_kopplung.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
