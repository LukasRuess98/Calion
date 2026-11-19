"""v12 Stufe 1c (author 2026-11-19): re-solve a decision-relevant imprecise SB point with a REPAIRED start.

Stage A: fix the commitment binaries of the point's best year solution (CALION_WARMSTART_FIXBIN, cap_x stays free),
         solve the remaining full-year LP -> a year-consistent, complete solution (MIPFocus 1, 30 min).
Stage B: full-year MIP (same settings as weg_ab.year_solve: MIPFocus 3, gap 5e-4, 4 h) with the stage-A solution as
         the complete MIP start.
Only the heuristic changes; model code is untouched (align_test.require). Results go to <point>/_rerun_repaired/
(runs_log skips _rerun_ dirs; the point's interval is combined by hand: best UB and best LB over all runs).

usage: python scripts/paper_2/v12/repaired_start.py --point SB-HK0-WP8-T146-hub --scenario SB-S1-HK0 --cpus 16-31
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12.align_test import require  # noqa: E402
from scripts.paper_2.v12.mm_wega import run  # noqa: E402
from scripts.paper_2.v12.weg_ab import parse_year_log  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--point", required=True)
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--cpus", required=True)
    ap.add_argument("--threads", type=int, default=16)
    ap.add_argument("--stage-a-limit", type=int, default=1800)
    ap.add_argument("--stage-b-limit", type=int, default=14400)
    ap.add_argument("--stage-a-only", action="store_true",
                    help="stop after the LP (2026-11-19: WP8-T146-hub LP = old incumbent exactly -> stage B = repeat)")
    a = ap.parse_args()
    key = require()
    base = ROOT / "output" / "v12" / "stufe1" / "SB" / a.point
    work = base / "_rerun_repaired"
    work.mkdir(parents=True, exist_ok=True)
    seed = base / "year" / a.point / "full_solution_dump.json"
    design = str((ROOT / "output" / "v12" / "_designs" / f"{a.point}.yaml").relative_to(ROOT))
    res = {"point": a.point, "alignment_key": key, "seed": str(seed.relative_to(ROOT)), "started": f"{datetime.now():%F %T}"}
    args = SimpleNamespace(scenario=a.scenario, design=design, cpus=a.cpus, threads=a.threads, gap=5e-4, mipfocus=3)
    rc, dt = run(args, work / "stageA", work / "stageA.out", a.stage_a_limit,
                 {"CALION_WARMSTART_DUMP": str(seed), "CALION_WARMSTART_FIXBIN": "1"}, mipfocus=1)
    res["stageA"] = {"rc": rc, "wall_s": dt, "end": parse_year_log(work / "stageA.out")["events"].get("end")}
    dA = work / "stageA" / a.point / "full_solution_dump.json"
    if not dA.exists():
        res["error"] = "stage A produced no full_solution_dump.json"
    elif not a.stage_a_only:
        rc, dt = run(args, work / "stageB", work / "stageB.out", a.stage_b_limit,
                     {"CALION_WARMSTART_DUMP": str(dA), "CALION_SEED_CHECK": str(work / "seed_check.json")})
        lg = parse_year_log(work / "stageB.out")
        res["stageB"] = {"rc": rc, "wall_s": dt, "start_msgs": lg.get("start_msgs"), "end": lg["events"].get("end")}
    res["finished"] = f"{datetime.now():%F %T}"
    (work / "repaired.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
