"""HK2 feeder return-temperature probe (READ-ONLY, no solver).

PROVENANCE (v13.1 C2, 2026-12-02): this code was run as an INLINE snippet in an agent session on 2026-11-19 14:39:58 UTC
(session b4e31e2c, transcript line 10157) and wrote output/v12/_hk2_mech/feeder_trl_sensitivity.json; it was never saved as a
script. It is recovered here VERBATIM in logic (only the output path is parameterised so that the original file is not
overwritten) and re-run to check that it reproduces that JSON.

What it computes (static what-if, NO re-optimisation): for the three east-arm feeder pipes of the Stadtbach network it takes the
heat the HK0 solution sends through the feeder (|Q_pipe| of SB-HK0-WP0-T0-none) and compares it, hour by hour, with the
capacity the feeder would have under HK2, cap = 0.99 * m_dot_max * c_p * (T_in(HK2 feeder inlet) - T_RL) for T_RL in
{45, 40, 35, 30} degC. "hours_HK0_flow_exceeds_cap" therefore says how often the HK0 flow pattern would not fit the HK2
feeder at that return temperature; it is NOT the number of saturated hours of a re-solved HK2-RL run.

usage: python scripts/paper_2/v12/hk2_feeder_trl_probe.py [out.json]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
B = str(ROOT / "output/v12/stufe1/SB/{p}/year/{p}") + "/"
FEEDERS = ["ava_to_ost", "bmhkw_to_ost", "gtost_to_ost"]


def load(p):
    d = B.format(p=p)
    pipes = pd.read_csv(d + "pipes.csv").set_index("pipe_id")
    q = pd.read_parquet(d + "pipe_state_hourly.parquet")
    q = q[q.pipe_id.isin(FEEDERS)]
    return pipes, q


def main(out_path: str) -> dict:
    p0, q0 = load("SB-HK0-WP0-T0-none")
    p2, q2 = load("SB-HK2-WP0-T0-none")
    out = {}
    for pid in FEEDERS:
        a = q0[q0.pipe_id == pid].set_index("timestamp").sort_index()
        b = q2[q2.pipe_id == pid].set_index("timestamp").sort_index()
        mmax = p2.loc[pid, "m_dot_max_kg_s"]
        # consistency: implied return of the export Q = m cp (T_in - T_RL)
        nz = b.m_dot_kg_s.abs() > 1
        trl_impl = (b.T_in_C - b.Q_pipe_MW * 1000 / (4.186 * b.m_dot_kg_s.abs()))[nz]
        Qwant = a.Q_pipe_MW.abs()          # heat the HK0 solution sends through this feeder
        r = {"m_max": round(mmax, 1), "HK2_implied_T_RL_median": round(float(trl_impl.median()), 2),
             "HK0_feeder_MWh": round(float(Qwant.sum())), "HK2_feeder_MWh": round(float(b.Q_pipe_MW.abs().sum()))}
        for trl in (45, 40, 35, 30):
            cap = 0.99 * mmax * 4.186 * np.maximum(b.T_in_C - trl, 1e-6) / 1000     # MW at the HK2 feeder inlet temperature
            over = Qwant > cap
            r[f"T_RL={trl}"] = {"hours_HK0_flow_exceeds_cap": int(over.sum()), "deficit_MWh": round(float((Qwant - cap).clip(lower=0).sum())),
                                "cap_MW_mean": round(float(cap.mean()), 1)}
        out[pid] = r
    json.dump(out, open(out_path, "w"), indent=1)
    return out


if __name__ == "__main__":
    dest = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "output/v12/_hk2_mech/feeder_trl_probe_v13_1.json")
    print(json.dumps(main(dest), indent=1))
