"""v15 B2 (author order 2026-12-21): independent source-limit check (calion/run/source_check.py) run AFTERWARDS on the SOLVED full-year
values of every Stadtbach run with a heat pump (WP8), without a solver.

Method (the same check the run itself would have made, v14 A2): the model of the run is REBUILT without a solve (CALION_BUILD_ONLY, the
real scenario runner, the run's own fixed design, full year, same environment as the year step), the solved values of the heat pump
variables are read from the run's full_solution_dump.json into the model variables, and `source_check.from_model(model)` checks every hour

    draw(t) = Q_net(t)*(1 - 1/COP_net(t)) + Q_hot(t)*(1 - 1/COP_hot(t))  <=  WRG1Q(t)

with the COP and WRG capacity of the REBUILT model (the parameters the solver saw). Cross-checks that the rebuilt model sits on the same hours:
COP(t) against dispatch_hourly.csv (COP_hp_wrg where the pump runs), Q_wrg(t) against dispatch_hourly.csv (Q_hp_wrg_MW).

usage:
  python scripts/paper_2/v15_source_recheck.py --run <run id> [--write]     one run (own process); --write merges `source_limit` into the run's
                                                                              validation.json (backup validation.json.pre_b2 first) ONLY if ok
  python scripts/paper_2/v15_source_recheck.py --all [--write]               all runs, two workers (lane A cpus 0-15, lane B cpus 16-31)
Result per run: output/v15/_source_recheck/<run id>.json
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE1 = ROOT / "output" / "v14" / "stufe1"
OUT = ROOT / "output" / "v15" / "_source_recheck"
TOL_COP = 1e-6          # rebuilt COP against the dispatch table (rounded values?) -- reported, judged below
TOL_Q = 1e-6


def run_dir(rid: str) -> Path:
    net = "SB" if rid.startswith("SB-") else "MM"
    return STAGE1 / net / rid / "year" / rid


def base_scenario(rid: str) -> str:
    """The base scenario of the run (scenarios.yaml id; the design file sets the point), from the run's own record."""
    top = run_dir(rid).parent.parent
    for f in ("weg_ab.json", "wega.json"):
        if (top / f).exists():
            return json.loads((top / f).read_text(encoding="utf-8"))["scenario"]
    raise SystemExit(f"{rid}: neither weg_ab.json nor wega.json found, base scenario unknown")


def sb_wp8_runs() -> list[str]:
    import csv
    rows = list(csv.DictReader(open(ROOT / "docs/paper_2/agent_reports/v14/runs_v14.csv", encoding="utf-8")))
    return [r["scenario_id"] for r in rows if r["network"] == "stadtbach" and float(r["WP_MW"] or 0) > 0]


def check_one(rid: str, write: bool, perturb: float = 1.0) -> dict:
    import numpy as np
    import pandas as pd
    d = run_dir(rid)
    scratch = OUT / "_build" / rid
    scratch.mkdir(parents=True, exist_ok=True)
    for k in [k for k in os.environ if k.startswith("CALION_")]:
        os.environ.pop(k)
    os.environ.update(PYTHONIOENCODING="utf-8", CALION_BUILD_ONLY="1", CALION_NO_SOLFILES="1", CALION_HP_DEFAULT_CHANNEL="off",
                      CALION_OUT_BASE=str(scratch), CALION_FIXED_DESIGN=str(d / "fixed_design.yaml"))
    sys.path.insert(0, str(ROOT))
    import calion.run.solver as solver_mod
    held = {}
    orig = solver_mod.build_model

    def grab(*a, **k):
        m = orig(*a, **k)
        held["model"] = m
        return m
    solver_mod.build_model = grab
    from scripts.paper_2 import scenario_runner as sr
    t0 = time.time()
    sr.run_all_scenarios(scenario_ids=[base_scenario(rid)], dry_run=False, force_rerun=False, gurobi_threads=1)
    model = held.get("model")
    res = {"run": rid, "build_s": round(time.time() - t0, 1)}
    if model is None:
        res["status"] = "no_model"
        return res
    T = list(model.t)
    res["hours_in_model"] = len(T)
    dump = json.loads((d / "full_solution_dump.json").read_text(encoding="utf-8"))["vars"]
    comps = [n[: -len("_wrg_limit")] for n in dir(model) if n.endswith("_wrg_limit")]
    res["components"] = comps
    for comp in comps:
        for suffix in ("Q_wrg", "Q_hot"):
            nm = f"{comp}_{suffix}"
            if not hasattr(model, nm):
                continue
            var, dv = getattr(model, nm), dump.get(nm)
            if dv is None:                                    # variable in the model but not in the dump: refuse, never assume zeros
                res["status"] = "missing_dump_var"
                res["missing"] = nm
                return res
            for t in T:
                var[t].value = perturb * float(dv.get(str(t), 0.0) or 0.0)    # perturb != 1: negative control, the check must then fail
    from calion.run import source_check as sc
    results = sc.from_model(model)
    # cross-checks on the same hours
    disp = pd.read_csv(d / "dispatch_hourly.csv")
    for comp in comps:
        q = np.array([model_val(getattr(model, f"{comp}_Q_wrg")[t]) for t in T])
        cop = np.array([model_val(getattr(model, f"{comp}_COP")[t]) for t in T])
        lim = np.array([model_val(getattr(model, f"{comp}_WRG_cap")[t]) for t in T])
        on = q > 1e-6
        dq = np.abs(q - disp["Q_hp_wrg_MW"].to_numpy(float)) if len(disp) == len(T) else None
        hot = hasattr(model, f"{comp}_Q_hot")
        # the dispatch COP column is the blended value in hours with hot charging: compare the COP only for net-only runs, the electricity otherwise
        dc = np.abs(cop - disp["COP_hp_wrg"].to_numpy(float))[on] if len(disp) == len(T) and not hot else None
        draw = sc.evaporator_draw(q, None, cop, None)
        dp = None
        if hot:
            qh = np.array([model_val(getattr(model, f"{comp}_Q_hot")[t]) for t in T])
            ch = np.array([model_val(getattr(model, f"{comp}_COP_hot")[t]) for t in T])
            draw = sc.evaporator_draw(q, qh, cop, ch)
            dp = np.abs(q / cop + qh / ch - disp["P_hp_el_MW"].to_numpy(float)) if len(disp) == len(T) else None
        slack = lim - draw
        r = results[comp]
        r.update({
            "run_hours_with_pump_on": int(on.sum()),
            "min_slack_MW": float(slack.min()), "hours_at_limit_1e-4": int((np.abs(slack) <= 1e-4).sum()),
            "max_abs_Q_vs_dispatch_MW": None if dq is None else float(dq.max()),
            "max_abs_COP_vs_dispatch": None if dc is None or not len(dc) else float(dc.max()),
            "max_abs_Pel_vs_dispatch_MW": None if dp is None else float(dp.max()),
            "perturb_factor": perturb,
            "WRG_cap_sum_GWh": float(lim.sum()) / 1e3,
            "post_hoc": "B2 2026-12-21: rebuilt model (no solve), solved values from full_solution_dump.json",
        })
    res["results"] = results
    res["source_limit_status"] = "source_fail" if any(r["status"] == "source_fail" for r in results.values()) else "ok"
    res["status"] = res["source_limit_status"]
    if write and res["status"] == "ok" and perturb == 1.0:
        vj = d / "validation.json"
        bak = d / "validation.json.pre_b2"
        if not bak.exists():
            shutil.copy2(vj, bak)
        pay = sc.merge_into_validation(d, results)
        res["validation_status_after"] = pay.get("status")
        res["written"] = True
    return res


def model_val(x) -> float:
    import pyomo.environ as pyo
    v = pyo.value(x, exception=False)
    return 0.0 if v is None else float(v)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--perturb", type=float, default=1.0, help="negative control: scale the solved heat pump heat by this factor (never written)")
    ap.add_argument("--cpus", default="0-15", help="affinity of a single --run, only CPUs 0-32 (lane A 0-15, lane B 16-31)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.run:
        import psutil
        lo, hi = (int(x) for x in a.cpus.split("-"))
        assert 0 <= lo <= hi <= 32, "affinity only on CPUs 0-32"
        psutil.Process().cpu_affinity(list(range(lo, hi + 1)))
        res = check_one(a.run, a.write, a.perturb)
        (OUT / (f"{a.run}.json" if a.perturb == 1.0 else f"{a.run}_perturb{a.perturb}.json")).write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
        print(f"[B2] {a.run}: {res.get('status')} ({res.get('build_s')} s)")
        return 0 if res.get("status") == "ok" else 2
    if a.all:
        import psutil
        runs = sb_wp8_runs()
        lanes = [range(0, 16), range(16, 32)]
        todo = list(runs)
        procs: dict[int, tuple[subprocess.Popen, str]] = {}
        failed = []
        while todo or procs:
            for i in range(2):
                if i not in procs and todo and not failed:
                    rid = todo.pop(0)
                    cmd = [sys.executable, str(Path(__file__)), "--run", rid, "--cpus", f"{lanes[i][0]}-{lanes[i][-1]}"] + (["--write"] if a.write else [])
                    log = open(OUT / f"{rid}.out", "w", encoding="utf-8")
                    p = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                    psutil.Process(p.pid).cpu_affinity(list(lanes[i]))
                    procs[i] = (p, rid)
                    print(f"[B2] start {rid} (lane {'AB'[i]})", flush=True)
            time.sleep(5)
            for i in list(procs):
                p, rid = procs[i]
                if p.poll() is not None:
                    print(f"[B2] end {rid} rc={p.returncode}", flush=True)
                    if p.returncode != 0:
                        failed.append(rid)
                    del procs[i]
        return 2 if failed else 0
    ap.error("--run or --all")


if __name__ == "__main__":
    sys.exit(main())
