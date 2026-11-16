"""v12 Weg A for one fixed MM design (author 2026-11-12): full-year model, no monthly sequence, one total time limit.

Two-stage start (v12 2026-11-11, REPORT "Warmstart gelöst (zweistufig)"):
  stage 1  full year with every commitment binary of the C0 seed (PIN0 of the same HK stage) FIXED, HP/TES free
           (CALION_WARMSTART_FIXBIN) -> a complete, design-consistent year solution in minutes;
  stage 2  the real full-year solve with that solution as COMPLETE MIP start; Gurobi bound = lower bound.
Stage 1 runs with MIPFocus 1 (it only has to find a good schedule; MIPFocus 3 left it at 6.3 % after 15 min, C2
2026-11-12). Stage 2 gets ONLY the binaries of the stage-1 solution (names from its binary_census.json): its continuous
values miss Gurobi's feasibility tolerance by ~2e-6 in the pump-power definitions (SEED-CHECK, 66 rows) and the full
start was rejected; with every binary set, Gurobi completes the start by one LP.
Without a seed (the C0 point itself), stage 1 is skipped and stage 2 runs without a start.
The total limit covers both stages including the builds: stage 2 gets TimeLimit = total - elapsed - build allowance.

usage:
  python scripts/paper_2/v12/mm_wega.py --scenario MM-S3-HK0 --design output/v12/_designs/MM-HK0-WP1-T14-source.yaml
         --seed output/v12/MM-S0-HK0-PIN0/full_solution_dump.json --work output/v12/_mmparam/c2 --cpus 0-15
Writes <work>/wega.json (start acceptance, width over time, final bounds, timing, status, imprecise flag).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12.weg_ab import _cpus, parse_year_log  # noqa: E402

DROP = ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_REF_TRL_C", "CALION_REF_TVL_AVG_C",
        "CALION_PEAK_CAP_MW", "CALION_DEMAND_CHARGE_OFF", "CALION_SOC_MODE", "CALION_SEED_SKIP",
        "CALION_WARMSTART_FIXBIN", "CALION_RUN_TAG", "CALION_SEED_FILL_ZERO", "CALION_MDOT_UB_REF",
        "CALION_MDOT_UB_EXPORT", "CALION_BUILD_ONLY", "CALION_WARMSTART_DUMP", "CALION_SEED_CHECK")


def run(args, out_base, log, timelimit, extra, mipfocus=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_MIPGAP=str(args.gap), CALION_TIMELIMIT=str(int(timelimit)),
               CALION_MIPFOCUS=str(args.mipfocus if mipfocus is None else mipfocus), CALION_NO_SOLFILES="1", CALION_OUT_BASE=str(out_base),
               CALION_FIXED_DESIGN=args.design, CALION_HP_DEFAULT_CHANNEL="off",
               CALION_NODEFILE_DIR=str(ROOT / "output" / "v12" / "_nodefiles"), CALION_NODEFILE_START="4")
    for k in DROP:
        env.pop(k, None)
    env.update(extra)
    t0 = time.time()
    with open(log, "w", encoding="utf-8") as fh:
        p = subprocess.Popen([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", args.scenario,
                              "-g", str(args.threads)], cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)
        import psutil
        psutil.Process(p.pid).cpu_affinity(_cpus(args.cpus))
        rc = p.wait()
    return rc, round(time.time() - t0, 1)


def gurobi_params(log):
    out = {}
    for l in Path(log).read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.search(r"Set parameter (\w+) to value (\S+)", l)
        if m:
            out[m.group(1)] = m.group(2).strip('"')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--design", required=True)
    ap.add_argument("--seed", default=None, help="C0 (PIN0) full_solution_dump.json of the same HK stage")
    ap.add_argument("--work", required=True)
    ap.add_argument("--threads", type=int, default=16)
    ap.add_argument("--cpus", default="0-15")
    ap.add_argument("--gap", type=float, default=5e-4)
    ap.add_argument("--mipfocus", type=int, default=3)
    ap.add_argument("--total-limit", type=float, default=9000.0, help="s, both stages incl. builds")
    ap.add_argument("--stage1-limit", type=float, default=900.0)
    ap.add_argument("--build-allowance", type=float, default=900.0, help="s reserved for the stage-2 build")
    ap.add_argument("--imprecise-pct", type=float, default=0.20)
    args = ap.parse_args()
    # v12 (author 2026-11-16): the time-alignment unit test must have passed for the current model code
    from scripts.paper_2.v12.align_test import require as _require_alignment
    print(f"alignment test ok (model-code key {_require_alignment()})", flush=True)
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    design = yaml.safe_load(Path(args.design).read_text(encoding="utf-8"))
    run_id = design["run_id"]
    res = {"scenario": args.scenario, "design": design, "seed": args.seed, "mipfocus": args.mipfocus,
           "total_limit_s": args.total_limit, "started": datetime.now().strftime("%F %T"),
           "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                                    text=True).stdout.strip(), "timing_s": {}}
    t_all = time.time()
    start_dump = None
    if args.seed:
        rc1, dt1 = run(args, work / "stage1", work / "stage1.out", args.stage1_limit,
                       {"CALION_WARMSTART_DUMP": args.seed, "CALION_WARMSTART_FIXBIN": "1"}, mipfocus=1)
        res["timing_s"]["stage1"] = dt1
        res["stage1_rc"] = rc1
        d1 = work / "stage1" / run_id
        if (d1 / "meta.json").exists():
            m1 = json.loads((d1 / "meta.json").read_text(encoding="utf-8"))
            res["stage1_meta"] = {k: m1.get(k) for k in ("status", "obj_eur", "mip_gap", "solve_s")}
        if (d1 / "full_solution_dump.json").exists() and (d1 / "binary_census.json").exists():
            binv = json.loads((d1 / "binary_census.json").read_text(encoding="utf-8"))["free_by_component"]
            full = json.loads((d1 / "full_solution_dump.json").read_text(encoding="utf-8"))
            full["vars"] = {k: v for k, v in full["vars"].items() if k in binv}
            start_dump = work / "start_binaries.json"
            start_dump.write_text(json.dumps(full), encoding="utf-8")
            res["start_binaries"] = {"components": len(full["vars"]),
                                     "entries": sum(len(v) for v in full["vars"].values()),
                                     "census_missing": [k for k in binv if k not in full["vars"]]}
        res["stage1_end"] = parse_year_log(work / "stage1.out")["events"].get("end")
    tl2 = max(600.0, args.total_limit - (time.time() - t_all) - args.build_allowance)
    res["stage2_timelimit_s"] = round(tl2)
    extra = {"CALION_WARMSTART_DUMP": str(start_dump)} if start_dump else {}
    rc2, dt2 = run(args, work / "year", work / "year.out", tl2, extra)
    res["timing_s"]["stage2"] = dt2
    res["timing_s"]["total"] = round(time.time() - t_all, 1)
    res["year_rc"] = rc2
    res["gurobi_params"] = gurobi_params(work / "year.out")
    yl = parse_year_log(work / "year.out")
    res["year_log"] = yl
    m = next((re.search(r"objective ([\d.e+\-]+)", s) for s in yl["start_msgs"]
              if s.startswith("Loaded user MIP start") or s.startswith("User MIP start produced solution")), None)
    res["start_loaded_obj_EUR"] = float(m.group(1)) if m else None
    end = yl["events"].get("end", {}).get("msg", "")
    mb = re.search(r"Best objective ([\d.e+\-]+), best bound ([\d.e+\-]+)", end)
    if mb:
        inc, bd = float(mb.group(1)), float(mb.group(2))
        res["year_final"] = {"incumbent_EUR": inc, "bound_EUR": bd, "width_EUR": inc - bd,
                             "width_pct": 100 * (inc - bd) / inc}
        res["imprecise"] = res["year_final"]["width_pct"] > args.imprecise_pct
    yd = work / "year" / run_id
    if (yd / "meta.json").exists():
        meta = json.loads((yd / "meta.json").read_text(encoding="utf-8"))
        res["year_meta"] = {k: meta.get(k) for k in ("status", "obj_eur", "mip_gap", "solve_s")}
    if (yd / "validation.json").exists():
        val = json.loads((yd / "validation.json").read_text(encoding="utf-8"))
        res["validation_status"] = val.get("status")
    res["finished"] = datetime.now().strftime("%F %T")
    (work / "wega.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    yf = res.get("year_final", {})
    print(f"wega {args.scenario} {run_id}: start={res['start_loaded_obj_EUR']} final={yf} "
          f"imprecise={res.get('imprecise')} timing={res['timing_s']}", flush=True)


if __name__ == "__main__":
    main()
