"""v13.2 C2 pre-analysis (READ-ONLY, no solver): what the HK2-RL stages (constant return 40 degC and 35 degC, supply = HK2 heat curve,
floor T_VL >= T_RL + 15 K unchanged) change BEFORE any run. Everything is read from the finished Stufe-1c runs (SB-HK2 and SB-HK0)
or computed from the stage definition; nothing is re-optimised. Per return level:

  spread        T_VL(t) - T_RL: mean / min / max (supply = T_supply_C of the SB-HK2-WP0-T0-none run;
                HK0 = measured 2025 series of its run)
  feeder        hours in which a feeder pipe of the east arm (ava/bmhkw/gtost_to_ost) is at >= 99 % of its maximum mass flow.
                RL 45 = counted from the HK2 run itself. RL 40/35 = STATIC WHAT-IF with the SAME heat flow Q(t) as the HK2 run:
                m' = Q / (cp (T_in - T_RL)) = m (T_in - 45)/(T_in - T_RL). The optimiser may push more heat through the feeders
                at a lower return, so this is a lower bound of the relief, not the saturated hours of a re-solved HK2-RL run.
  direct        hours in which discharge from the store is ALLOWED without preheat: T_VL(t) <= t_store_max - HX approach (95 - 3 = 92 degC).
                The supply series is identical for all return levels, so the mask is identical; the hours actually used for discharge
                are those of the HK2 storage run (SB-HK2-WP8-T146-source) and are only known after the new runs.
  dT_TES        95 - T_RL - 2 x 3 K (v9 E2 / v12 HX approach) and the new connection limit 51.8 MW x dT/15 (rounded to 2 decimals);
                the effective bound of the runs is min(P/E x E = 146 MW, limit)
  V_TES         tank volume for 146 MWh: V is proportional to 1/dT_TES (reference: the HK2 run)

usage: python scripts/paper_2/v12/hk2rl_preanalysis.py   -> docs/paper_2/agent_reports/v13/hk2rl_preanalysis.{json,md}
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
S1 = ROOT / "output" / "v12" / "stufe1" / "SB"
OUT = ROOT / "docs" / "paper_2" / "agent_reports" / "v13"
FEEDERS = ["ava_to_ost", "bmhkw_to_ost", "gtost_to_ost"]
CP = 4.186            # kJ/(kg K), as in the model checks of the feeder probe
T_STORE_MAX, HX, FLOOR_K = 95.0, 3.0, 15.0
LINE_15K_MW, PE_BOUND_MW, E_MWH = 51.8, 146.0, 146.0
LEVELS = (45, 40, 35)


def run_dir(p: str) -> Path:
    return S1 / p / "year" / p


def producer_series(p: str) -> tuple[np.ndarray, np.ndarray]:
    """Network supply / return series the run used (dispatch_hourly.csv T_supply_C / T_return_C)."""
    d = pd.read_csv(run_dir(p) / "dispatch_hourly.csv", usecols=["T_supply_C", "T_return_C"])
    return d["T_supply_C"].to_numpy(float), d["T_return_C"].to_numpy(float)


def spread_stats(tvl: np.ndarray, trl) -> dict:
    s = tvl - trl
    return {"mean_K": float(np.mean(s)), "min_K": float(np.min(s)), "max_K": float(np.max(s)),
            "T_VL_min_C": float(tvl.min()), "T_VL_mean_C": float(tvl.mean()), "floor_ok": bool(np.all(tvl >= np.asarray(trl) + FLOOR_K - 1e-9))}


def feeder_hours(level: int) -> dict:
    p = "SB-HK2-WP0-T0-none"
    pipes = pd.read_csv(run_dir(p) / "pipes.csv").set_index("pipe_id")
    st = pd.read_parquet(run_dir(p) / "pipe_state_hourly.parquet")
    per, flags = {}, []
    for f in FEEDERS:
        a = st[st.pipe_id == f].sort_values("timestamp")
        m = a["m_dot_kg_s"].abs().to_numpy(float)
        tin = a["T_in_C"].to_numpy(float)
        mmax = float(pipes.loc[f, "m_dot_max_kg_s"])
        m_new = m * np.maximum(tin - 45.0, 1e-6) / np.maximum(tin - level, 1e-6)       # same heat, other return
        sat = m_new >= 0.99 * mmax
        per[f] = int(sat.sum())
        flags.append(sat)
    return {"per_pipe_h": per, "any_feeder_h": int(np.any(flags, axis=0).sum()), "all_three_h": int(np.all(flags, axis=0).sum())}


def main() -> dict:
    tvl2, trl2 = producer_series("SB-HK2-WP0-T0-none")
    tvl0, trl0 = producer_series("SB-HK0-WP0-T0-none")
    allowed_h = int((tvl2 <= T_STORE_MAX - HX + 1e-9).sum())
    disp = pd.read_csv(run_dir("SB-HK2-WP8-T146-source") / "dispatch_hourly.csv", usecols=["Q_storage_discharge_MW"])
    used_h = int((disp["Q_storage_discharge_MW"] > 1e-6).sum())
    geo = pd.read_csv(run_dir("SB-HK2-WP8-T146-source") / "geometry.csv").iloc[0]
    v_hk2 = float(geo["V_TES_m3"])
    res = {"note": "static read of finished runs; NO re-optimisation; feeder hours for RL 40/35 are a what-if with the HK2 heat flow",
           "HK0_measured": {**spread_stats(tvl0, trl0), "RL_mean_C": float(trl0.mean()), "RL_min_C": float(trl0.min()), "RL_max_C": float(trl0.max()),
                            "direct_allowed_h": int((tvl0 <= T_STORE_MAX - HX + 1e-9).sum())},
           "levels": {}}
    for lv in LEVELS:
        dt = round(T_STORE_MAX - lv - 2.0 * HX, 2)
        line = round(LINE_15K_MW * dt / 15.0, 2)
        res["levels"][str(lv)] = {
            "T_RL_C": lv, "label": "HK2 (Stufe 1c)" if lv == 45 else f"HK2-RL{lv}",
            "spread": spread_stats(tvl2, np.full_like(tvl2, float(lv))),
            "feeder_ge_99pct": feeder_hours(lv) | {"method": "HK2 run itself" if lv == 45 else "static what-if, same heat flow as HK2"},
            "direct_discharge_allowed_h": allowed_h, "direct_discharge_used_h_HK2_source_run": used_h if lv == 45 else None,
            "dT_TES_K": dt, "line_limit_dT_scaled_MW": line, "effective_bound_MW": min(PE_BOUND_MW, line),
            "V_TES_m3_at_146MWh": v_hk2 * 44.0 / dt,
        }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "hk2rl_preanalysis.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    L = ["# HK2-RL: Vorab-Auswertung (nur Lesen/Rechnen, kein Solver)\n",
         "Erzeugt von `scripts/paper_2/v12/hk2rl_preanalysis.py` aus den fertigen Stufe-1c-Läufen. Vorlauf = HK2-Heizkurve (identisch für alle Rücklaufstufen), Boden T_VL ≥ T_RL + 15 K unverändert.\n",
         "| Größe | HK0 (Messung 2025) | HK2 (RL 45) | HK2-RL40 | HK2-RL35 |", "|---|---|---|---|---|"]
    lv = res["levels"]
    h0 = res["HK0_measured"]
    def c(f):
        return " | ".join(f(lv[str(x)]) for x in LEVELS)
    L.append(f"| Rücklauf [°C] | Ø {h0['RL_mean_C']:.1f} (min {h0['RL_min_C']:.1f}, max {h0['RL_max_C']:.1f}) | " + c(lambda d: f"{d['T_RL_C']} konstant") + " |")
    L.append(f"| Vorlauf Ø / min [°C] | {h0['T_VL_mean_C']:.1f} / {h0['T_VL_min_C']:.1f} | " + c(lambda d: f"{d['spread']['T_VL_mean_C']:.1f} / {d['spread']['T_VL_min_C']:.1f}") + " |")
    L.append(f"| Spreizung Ø / min / max [K] | {h0['mean_K']:.1f} / {h0['min_K']:.1f} / {h0['max_K']:.1f} | " + c(lambda d: f"{d['spread']['mean_K']:.1f} / {d['spread']['min_K']:.1f} / {d['spread']['max_K']:.1f}") + " |")
    L.append("| Boden T_VL ≥ T_RL + 15 K erfüllt | – | " + c(lambda d: "ja" if d["spread"]["floor_ok"] else "NEIN") + " |")
    L.append("| Stunden ≥ 99 % m_max, jede Einspeiseleitung (ava / bmhkw / gtost) | – | " + c(lambda d: " / ".join(str(d["feeder_ge_99pct"]["per_pipe_h"][f]) for f in FEEDERS)) + " |")
    L.append("| Stunden ≥ 99 %, mindestens eine / alle drei | – | " + c(lambda d: f"{d['feeder_ge_99pct']['any_feeder_h']} / {d['feeder_ge_99pct']['all_three_h']}") + " |")
    L.append(f"| direkte Entladung erlaubt [h] (T_VL ≤ 92 °C) | {h0['direct_allowed_h']} | " + c(lambda d: str(d["direct_discharge_allowed_h"])) + " |")
    L.append(f"| Entladestunden des HK2-Speicherlaufs (Quelle, WP8) | – | {used_h} | nach dem Lauf | nach dem Lauf |")
    L.append("| ΔT_TES [K] | 27,47 | " + c(lambda d: f"{d['dT_TES_K']:.2f}") + " |")
    L.append("| Anbindungsgrenze ΔT-skaliert [MW] | 94,86 | " + c(lambda d: f"{d['line_limit_dT_scaled_MW']:.2f}") + " |")
    L.append("| wirksame Grenze min(P/E·E = 146, Leitung) [MW] | 94,86 | " + c(lambda d: f"{d['effective_bound_MW']:.2f}") + " |")
    L.append("| Tankvolumen für 146 MWh [m³] | 5 530 | " + c(lambda d: f"{d['V_TES_m3_at_146MWh']:,.0f}".replace(",", " ")) + " |")
    L.append("\nEinspeiseleitungen bei RL 40/35: statische Rechnung mit der Wärme des HK2-Laufs (m' = Q / (c_p (T_ein − T_RL))); die Optimierung kann bei tieferem Rücklauf mehr Wärme durch die Leitungen schieben, "
             "die Zahl ist daher eine Untergrenze der Entlastung, nicht die Sättigungsstundenzahl eines neu gelösten Laufs.\n")
    (OUT / "hk2rl_preanalysis.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return res


if __name__ == "__main__":
    main()
