"""v12 D0 Weg AB (2026-11-12, author): annual operating problem of ONE fixed design.

Upper bound A = monthly sequence (Weg B form): one peak cap, 7 days look-ahead, sequential SOC hand-off, cyclic year
(end of December = start of January). The month parts are stitched into ONE annual solution, which goes as a
COMPLETE MIP start into the full-year model. Lower bound B = the Gurobi bound of that full-year model. Both parts
run from this one script, i.e. the same commit and the same config.

  month k window = [month start, month end + look-ahead] (December: no look-ahead, it closes the year)
  January:   SOC mode cyclic over its window (E0 free, E[end] = E0)  ->  E_ref := its E0
  month k>1: SOC hand-off, E0 = E of the last hour of month k-1 (from block k-1), E[window end] = E_ref
  -> the stitched year starts and ends at E_ref (December's window end is the year end).
  Peak: every block P_buy <= cap with the demand charge off; the stitched P_buy_peak = the real annual max.

The stitched start is evaluated in the full-year model before the solve (CALION_SEED_CHECK: objective at the point
and every violated constraint), so a start Gurobi repairs or rejects names the violated constraint family.

usage:
  python scripts/paper_2/v12/weg_ab.py --scenario SB-S3-HK0 --design output/v12/_designs/SB-HK0-WP8-T146-source.yaml
         --work output/v12/_wegab/c1 --cap 0.25 --threads 16 --cpus 16-31 [--year-timelimit 14400] [--stage ab]
Writes <work>/weg_ab.json (refs, blocks, stitched start, start acceptance, width over time, timing, R(t) of the start).
"""
from __future__ import annotations

import argparse
import calendar
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12.decompose import YEAR, run_block  # noqa: E402
from scripts.paper_2.v12.run_guards import wait_for_memory  # noqa: E402

FMT = "%Y-%m-%d %H:%M"


def windows(lookahead_days: int):
    """(month, start, end, n_month_hours, year_offset) -- hourly model index t = 1.. inside each block."""
    off = 0
    for m in range(1, 13):
        last = calendar.monthrange(YEAR, m)[1]
        start = datetime(YEAR, m, 1, 0)
        mend = datetime(YEAR, m, last, 23)
        end = mend if m == 12 else min(mend + timedelta(days=lookahead_days), datetime(YEAR, 12, 31, 23))
        n = last * 24
        yield m, start.strftime(FMT), end.strftime(FMT), n, off
        off += n


def _cpus(spec):
    a, b = spec.split("-")
    return list(range(int(a), int(b) + 1))


def year_refs(args, work):
    """Full-year T_RL,ref and mean T_VL at full float precision (precompute only, no build)."""
    f = work / "refs.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_PRECOMPUTE_ONLY="1", CALION_FIXED_DESIGN=args.design,
               CALION_OUT_BASE=str(work / "_precompute"), CALION_HP_DEFAULT_CHANNEL="off")
    for k in ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_REF_TRL_C", "CALION_REF_TVL_AVG_C"):
        env.pop(k, None)
    out = subprocess.run([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", args.scenario, "-g", "1"],
                         cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    line = next(l for l in (out.stdout + out.stderr).splitlines() if "PRECOMPUTE-ONLY:" in l)
    pc = json.loads(line.split("PRECOMPUTE-ONLY: ", 1)[1])
    refs = {"T_RL_ref_C": pc["_refs"]["T_RL_ref_C"], "T_VL_mean_C": pc["_refs"]["T_VL_mean_C"]}
    f.write_text(json.dumps(refs, indent=1), encoding="utf-8")
    return refs


def year_mdot_ub(args, work):
    """Full-year consumer-node flow ceilings (thermal_node._v12_mdot_ub): a year build with CALION_MDOT_UB_EXPORT,
    stopped after the build. The month blocks get them via CALION_MDOT_UB_REF, so their service-lateral PWL has the
    full-year breakpoints (otherwise their lateral weights are no valid full-year point, C2 2026-11-12)."""
    f = work / "mdot_ub_year.json"
    if f.exists():
        return f
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_BUILD_ONLY="1", CALION_MDOT_UB_EXPORT=str(f),
               CALION_FIXED_DESIGN=args.design, CALION_OUT_BASE=str(work / "_buildonly"), CALION_NO_SOLFILES="1",
               CALION_HP_DEFAULT_CHANNEL="off")
    for k in ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_REF_TRL_C", "CALION_REF_TVL_AVG_C",
              "CALION_MDOT_UB_REF", "CALION_WARMSTART_DUMP"):
        env.pop(k, None)
    with open(work / "buildonly.out", "w", encoding="utf-8") as fh:
        p = subprocess.Popen([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", args.scenario, "-g", "1"],
                             cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)
        import psutil
        psutil.Process(p.pid).cpu_affinity(_cpus(args.cpus))
        p.wait()
    if not f.exists():
        raise SystemExit(f"year build did not export flow ceilings -- see {work / 'buildonly.out'}")
    return f


def load_dump(run_dir):
    return json.loads((Path(run_dir) / "full_solution_dump.json").read_text(encoding="utf-8"))["vars"]


def _t_of(key: str):
    """leading time index of a dump key ('17' or '(17, 2)'), None for a scalar ('None')."""
    if key == "None":
        return None, None
    if key.startswith("("):
        head, rest = key[1:].split(",", 1)
        return int(head), "," + rest
    return int(key), None


def _key(t, rest):
    return f"({t}{rest}" if rest is not None else str(t)


def month_sequence(args, work, refs, design, cpu_group):
    base = work / "months"
    bargs = SimpleNamespace(scenario=args.scenario, gap=args.block_gap, timelimit=args.block_timelimit,
                            threads=args.threads, ref_trl=refs["T_RL_ref_C"], ref_tvl=refs["T_VL_mean_C"])
    tes = None
    rows, e_ref, e_prev, t0 = [], None, None, time.time()
    # v12 (b), author 2026-11-13: SECOND PASS for weak blocks. A block whose MIP gap exceeds --weak-gap after the first
    # pass (1 h) is re-solved once with --second-pass-timelimit (2 h). SB-HK0-WP8-T146-hub: May 38.9 %, Aug 36.1 %
    # (~530 kEUR in the stitched start). A re-solved block hands a different SOC to the next month, so every LATER
    # block that already exists from an earlier run is moved aside (months/_superseded_pass1/) and re-solved
    # ("dirty"); a later block known to be weak from that earlier run goes straight to the second-pass time limit.
    dirty = False
    sup = base / "_superseded_pass1"
    weak = args.weak_gap if args.second_pass == "on" else None
    for m, start, end, n, off in windows(args.lookahead_days):
        d = dict(design, run_id=f"AB-{args.cap:.4f}-m{m:02d}")
        dp = base / "_designs" / f"{d['run_id']}.yaml"
        dp.parent.mkdir(parents=True, exist_ok=True)
        dp.write_text(yaml.safe_dump(d), encoding="utf-8")
        # MIPFocus: run_block sets 3 (bound focus, right for the Weg-B LB); an UB block needs good incumbents. C1 May
        # 2026-11-12 with 3: 1 h, incumbent 2.20 MEUR vs bound 0.81 MEUR (63 %). job["soc"] is applied last.
        soc = {"CALION_MIPFOCUS": str(args.block_mipfocus)}
        if m > 1 and tes is not None:
            soc |= {"CALION_SOC_MODE": "handoff", "CALION_SOC_START_MWH": repr(e_prev),
                   "CALION_SOC_START_VALUE": "0", "CALION_SOC_END_VALUE": "0", "CALION_SOC_END_MWH": repr(e_ref)}
        job = dict(cap=args.cap, month=m, start=start, end=end, out=str(base / f"m{m:02d}"), run_id=d["run_id"],
                   design=str(dp), soc=soc)
        tb = time.time()
        mdir = Path(job["out"])
        known_weak = False
        if dirty and mdir.exists():
            prev = _block_gap(mdir / d["run_id"])
            known_weak = weak is not None and prev is not None and prev > weak
            sup.mkdir(parents=True, exist_ok=True)
            shutil.move(str(mdir), str(sup / f"m{m:02d}_{datetime.now():%Y%m%d%H%M%S}"))
        first_gap = None
        # restart fix 2026-11-17: a finished block that is re-used on restart while its first pass sits in
        # months/_first_pass IS the second-pass result -- accept it (before: treated as a first pass -> third pass on
        # SB-HK0-WP8-T146-hub May, and the later months would have been re-solved)
        prev_fp = sorted((base / "_first_pass").glob(f"m{m:02d}_*")) if (base / "_first_pass").exists() else []
        reused_second = not known_weak and bool(prev_fp) and (mdir / d["run_id"] / "meta.json").exists()
        if reused_second:
            r = run_block(job, bargs, [cpu_group])
            r["second_pass"], r["first_pass_gap"] = True, _block_gap(prev_fp[-1] / d["run_id"])
        elif known_weak:
            r = run_block(job, SimpleNamespace(**dict(vars(bargs), timelimit=args.second_pass_timelimit)), [cpu_group])
            r["second_pass"], r["first_pass_gap"] = True, prev
            dirty = True
        else:
            r = run_block(job, bargs, [cpu_group])
            if weak is not None and r["obj"] is not None and r["gap"] is not None and r["gap"] > weak:
                first_gap = r["gap"]
                (base / "_first_pass").mkdir(parents=True, exist_ok=True)
                shutil.move(str(mdir), str(base / "_first_pass" / f"m{m:02d}_{datetime.now():%Y%m%d%H%M%S}"))
                print(f"month {m:2d}: gap {100 * first_gap:.2f} % > {100 * weak:.2f} % -> second pass with "
                      f"{args.second_pass_timelimit} s", flush=True)
                r = run_block(job, SimpleNamespace(**dict(vars(bargs), timelimit=args.second_pass_timelimit)),
                              [cpu_group])
                r["second_pass"], r["first_pass_gap"] = True, first_gap
                dirty = True
        # v15 (2026-12-16, Memmingen source points): the peak cap taken from the HUB point's Weg-A result (MM-HK2-WP1-T14-hub: 12.7 kW) made month 1 of the SOURCE design
        # infeasible (both source points; probe on the written model of MM-HK2-WP1-T14-source month 1: infeasible at P_buy_peak <= 0.0127 MW in 2 s, feasible at 0.25 MW in
        # 8 s; also feasible without the terminal-SOC row or without the hot-charge equality, i.e. the cap interacts with heat-pump minimum load, charge-only-by-HP at the
        # source and the cyclic closure). `--cap-retry X`: a block that is INFEASIBLE under the cap is repeated ONCE with cap X (the C1 default 0.25 MW). Only the monthly
        # sequence (the start of the year solve) sees the cap; the full-year model prices the real demand charge and never has a cap. Default None = unchanged (Stadtbach).
        cap_retry = getattr(args, "cap_retry", None)
        if r["obj"] is None and r.get("status") == "infeasible" and cap_retry is not None and cap_retry > job["cap"]:
            if (mdir / "block.out").exists():
                shutil.copy2(mdir / "block.out", mdir / "block_cap_infeasible.out")             # evidence of the failed attempt
            print(f"month {m}: infeasible under cap {job['cap']} MW -> repeat with cap {cap_retry} MW", flush=True)
            job = dict(job, cap=cap_retry)
            r = run_block(job, bargs, [cpu_group])
            r["cap_retry"] = cap_retry
        # v14-b (order 2026-12-10): SB-HK0-WP8-T146-source month 12 was infeasible in the LAST HOUR (IIS: terminal SOC fixed to January's E0 + heat pump rows +
        # hot-charging equality of hour 744). Only the LAST block and only AFTER an infeasible first attempt is repeated: 1st with CALION_SOC_END_MODE=ge
        # (E[end] >= E_ref, as ordered), if that is infeasible too 2nd with =band (|E[end] - E_ref| <= --last-block-band-mwh). Reason for the 2nd step: the probe
        # on the written infeasible model: E_ref = 146.0 MWh = a FULL tank, the standing loss is 0.0273 MWh per hour, so holding the tank at 146.0 to the end
        # needs a net charge in hour 744, and none is possible there (heat pump minimum load vs waste heat limit). E[end] >= E_ref is as infeasible as the
        # equality; only E[end] <= E_ref (reached within the band) is feasible. The full-year model never sees this: it keeps its cyclic terminal equality.
        if (m == 12 and tes is not None and r["obj"] is None and r.get("status") == "infeasible"
                and args.last_block_retry == "on"):
            shutil.copy2(mdir / "block.out", mdir / "block_eq_infeasible.out") if (mdir / "block.out").exists() else None   # evidence of attempt 1
            for mode, extra in (("ge", {}), ("band", {"CALION_SOC_END_TOL_MWH": repr(args.last_block_band_mwh)})):
                print(f"month {m}: infeasible with the terminal equality -> repeat with CALION_SOC_END_MODE={mode} {extra or ''}", flush=True)
                r = run_block(dict(job, soc=dict(job["soc"], CALION_SOC_END_MODE=mode, **extra)), bargs, [cpu_group])
                r["end_mode"], r["end_mode_retry"] = mode, True
                if r["obj"] is not None:
                    break
                if (mdir / "block.out").exists():
                    shutil.copy2(mdir / "block.out", mdir / f"block_{mode}_infeasible.out")
        r["wall_s"] = round(time.time() - tb, 1)
        rows.append(dict(r, n_month_h=n, year_offset=off))
        print(f"month {m:2d} [{start} .. {end}] status={r['status']} obj={r['obj']} gap={r['gap']} "
              f"wall={r['wall_s']} s", flush=True)
        if r["obj"] is None:
            raise SystemExit(f"month {m}: block without a solution ({r['status']}) -- see {job['out']}/block.out")
        v = load_dump(Path(job["out"]) / d["run_id"])
        if m == 1:
            # a design without storage (Stufe 1 also has TES = 0 points) has no SOC to hand over
            e0k = next((k for k in v if k.endswith("_E0") and k.startswith("tes")), None)
            tes = e0k[:-3] if e0k else None
            e_ref = float(v[e0k]["None"]) if e0k else None
        if tes is not None:
            e_prev = float(v[f"{tes}_E"][str(n)])
    return rows, e_ref, tes, round(time.time() - t0, 1)


def _block_gap(run_dir):
    f = Path(run_dir) / "meta.json"
    if not f.exists():
        return None
    g = json.loads(f.read_text(encoding="utf-8")).get("mip_gap")
    return float(g) if g is not None else None


def stitch(rows, e_ref, tes, work):
    """month parts -> one annual dump in the full-year model's index (t = year_offset + t_block)."""
    out: dict[str, dict] = {}
    scal: dict[str, list] = {}
    names = None
    for r in rows:
        v = load_dump(Path(r["out"]) / r["run_id"])
        if names is None:
            names = set(v)
        elif set(v) != names:
            raise SystemExit(f"month {r['month']}: var set differs from January: {sorted(set(v) ^ names)[:10]}")
        n, off = r["n_month_h"], r["year_offset"]
        for nm, d in v.items():
            if not isinstance(d, dict):
                continue
            if list(d) == ["None"]:
                scal.setdefault(nm, []).append(d["None"])
                continue
            tgt = out.setdefault(nm, {})
            for k, x in d.items():
                t, rest = _t_of(k)
                if t is not None and 1 <= t <= n:
                    tgt[_key(off + t, rest)] = x
    scal_diff = {}
    for nm, xs in scal.items():
        xs_f = [float(x or 0.0) for x in xs]
        if nm == f"{tes}_E0":
            out[nm] = {"None": e_ref}
        elif nm == "P_buy_peak":
            continue
        else:
            out[nm] = {"None": xs[0]}
            if max(xs_f) - min(xs_f) > 1e-6:
                scal_diff[nm] = xs_f
    peak = max(float(x or 0.0) for x in out["P_buy"].values())
    out["P_buy_peak"] = {"None": peak}
    T = max(len(d) for d in out.values() if len(d) > 1 and next(iter(d)).isdigit())
    p = work / "stitched" / "full_solution_dump.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"T": T, "vars": out}), encoding="utf-8")
    e_end = float(out[f"{tes}_E"][str(T)]) if tes is not None else None
    return p, {"annual_peak_MW": peak, "T": T, "E_ref_MWh": e_ref, "E_end_MWh": e_end,
               "scalar_vars_differing_between_months": scal_diff, "n_var_components": len(out)}


GUR = re.compile(r"^\[(?P<ts>[\d\- :]+)\] gurobipy - INFO - (?P<msg>.*)$")
NODE = re.compile(r"(?P<inc>[-\d.e+]+|-)\s+(?P<bd>[\d.e+\-]+)\s+(?P<gap>[\d.]+%|-)\s+\S+\s+(?P<t>\d+)s\s*$")


def parse_year_log(log_path):
    txt = Path(log_path).read_text(encoding="utf-8", errors="replace").splitlines()
    res = {"start_msgs": [], "trajectory": [], "events": {}}
    first_ts = None
    for l in txt:
        mt = re.match(r"^\[?(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", l)
        if mt and first_ts is None:
            first_ts = mt.group(1)
        g = GUR.match(l)
        if not g:
            if "[SEED-CHECK]" in l or "[SEED-DUMP]" in l:
                res["start_msgs"].append(l[-400:])
            continue
        msg, ts = g.group("msg"), g.group("ts")
        if "MIP start" in msg:
            res["start_msgs"].append(msg)
        for key, pat in (("optimize", "Optimize a model"), ("presolve_done", "Presolve time"),
                         ("root_done", "Root relaxation:"), ("end", "Best objective")):
            if pat in msg and key not in res["events"]:
                res["events"][key] = {"ts": ts, "msg": msg.strip()}
        nm = NODE.search(msg)
        if nm and ("%" in msg):
            inc = nm.group("inc")
            res["trajectory"].append({"ts": ts, "t_s": int(nm.group("t")), "incumbent": None if inc == "-" else float(inc),
                                      "bound": float(nm.group("bd")), "gap": nm.group("gap")})
    res["log_first_ts"] = first_ts
    return res


def year_solve(args, work, stitched, cpu_group):
    out_base = work / "year"
    log = work / "year.out"
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_MIPGAP=str(args.year_gap),
               CALION_TIMELIMIT=str(args.year_timelimit), CALION_MIPFOCUS=str(getattr(args, "year_mipfocus", 3)), CALION_NO_SOLFILES="1",
               CALION_OUT_BASE=str(out_base), CALION_FIXED_DESIGN=args.design, CALION_WARMSTART_DUMP=str(stitched),
               CALION_SEED_CHECK=str(work / "seed_check.json"), CALION_HP_DEFAULT_CHANNEL="off",
               CALION_NODEFILE_DIR=str(ROOT / "output" / "v12" / "_nodefiles"), CALION_NODEFILE_START="4")
    for k in ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_REF_TRL_C", "CALION_REF_TVL_AVG_C",
              "CALION_PEAK_CAP_MW", "CALION_DEMAND_CHARGE_OFF", "CALION_SOC_MODE", "CALION_SEED_SKIP",
              "CALION_WARMSTART_FIXBIN", "CALION_RUN_TAG", "CALION_SEED_FILL_ZERO", "CALION_MDOT_UB_REF",
              "CALION_MDOT_UB_EXPORT", "CALION_BUILD_ONLY", "CALION_SOC_END_MODE", "CALION_SOC_END_TOL_MWH"):
        env.pop(k, None)                  # the full-year model always keeps its cyclic terminal equality (v14-b)
    t0 = time.time()
    with open(log, "w", encoding="utf-8") as fh:
        p = subprocess.Popen([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", args.scenario,
                              "-g", str(args.threads)], cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)
        import psutil
        psutil.Process(p.pid).cpu_affinity(cpu_group)
        rc = p.wait()
    return log, rc, round(time.time() - t0, 1)


def start_balance(stitched, year_run_dir):
    from calion.run.balance_check import compute_R, load_spec
    spec = load_spec(year_run_dir)
    if spec is None:
        return {"status": "no balance_terms.json in the year run"}
    v = json.loads(Path(stitched).read_text(encoding="utf-8"))["vars"]
    T = len(spec["demand_series_MW"])

    def series(name):
        d = v.get(name)
        if not isinstance(d, dict):
            return None
        a = np.zeros(T)
        for k, x in d.items():
            if k.isdigit() and 1 <= int(k) <= T:
                a[int(k) - 1] = float(x or 0.0)
        return a
    o = compute_R(spec, series, T)
    o.pop("R_MW", None)
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", required=True)
    ap.add_argument("--design", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--cap", type=float, required=True, help="peak cap of the monthly sequence [MW]")
    ap.add_argument("--lookahead-days", type=int, default=7)
    ap.add_argument("--threads", type=int, default=16)
    ap.add_argument("--cpus", required=True, help="CPU range a-b of the slot")
    ap.add_argument("--block-gap", type=float, default=1e-4)
    ap.add_argument("--block-timelimit", type=int, default=3600)
    ap.add_argument("--block-mipfocus", type=int, default=1)
    ap.add_argument("--year-gap", type=float, default=5e-4)
    ap.add_argument("--year-timelimit", type=int, default=14400)
    ap.add_argument("--year-mipfocus", type=int, default=3, choices=(1, 2, 3),
                    help="v15 2026-12-17: MIPFocus of the full-year solve (default 3 = unchanged for Stadtbach; Memmingen source points 2 like the Weg-A points)")
    ap.add_argument("--stage", default="ab", choices=("a", "ab"))
    ap.add_argument("--second-pass", default="on", choices=("on", "off"),
                    help="v12 (b) 2026-11-13: re-solve blocks with gap > --weak-gap once with --second-pass-timelimit")
    ap.add_argument("--last-block-retry", default="on", choices=("on", "off"),
                    help="v14-b 2026-12-10: month 12 that is infeasible with the terminal SOC equality is repeated ONCE with "
                         "CALION_SOC_END_MODE=ge (E[end] >= E_ref); no other block, never the full-year model")
    ap.add_argument("--cap-retry", type=float, default=None,
                    help="v15 2026-12-16: a month block that is infeasible under --cap is repeated ONCE with this cap [MW] (Memmingen source points: 0.25); default none")
    ap.add_argument("--last-block-band-mwh", type=float, default=0.5,
                    help="v14-b: tolerance of the second repeat of month 12 (CALION_SOC_END_MODE=band): |E[end] - E_ref| <= this [MWh]")
    ap.add_argument("--weak-gap", type=float, default=0.01)
    ap.add_argument("--second-pass-timelimit", type=int, default=7200)
    ap.add_argument("--start-mode", default="full", choices=("full", "binaries"),
                    help="binaries: start from the stitched BINARIES only (names from the January block's "
                         "binary_census.json), Gurobi completes the continuous part by one LP. Fallback when the full "
                         "start is rejected for tolerance noise (MM parameter test 2026-11-12: 66 rows at ~2e-6)")
    args = ap.parse_args()
    # v12 (author 2026-11-16): the time-alignment unit test must have passed for the current model code
    from scripts.paper_2.v12.align_test import require as _require_alignment
    print(f"alignment test ok (model-code key {_require_alignment()})", flush=True)

    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    cpu_group = _cpus(args.cpus)
    design = yaml.safe_load(Path(args.design).read_text(encoding="utf-8"))
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    res = {"scenario": args.scenario, "design": design, "cap_MW": args.cap, "lookahead_days": args.lookahead_days,
           "commit": commit, "started": datetime.now().strftime("%F %T")}
    t0 = time.time()
    res["refs"] = year_refs(args, work)
    res["timing_s"] = {"refs": round(time.time() - t0, 1)}
    print("refs", res["refs"], flush=True)
    t1 = time.time()
    mdot = year_mdot_ub(args, work)
    os.environ["CALION_MDOT_UB_REF"] = str(mdot)   # run_block copies os.environ into every month block
    res["mdot_ub_year"] = json.loads(mdot.read_text(encoding="utf-8"))
    res["timing_s"]["year_build_for_ceilings"] = round(time.time() - t1, 1)
    rows, e_ref, tes, t_months = month_sequence(args, work, res["refs"], design, cpu_group)
    res["timing_s"]["month_sequence"] = t_months
    res["blocks"] = [{k: r.get(k) for k in ("month", "start", "end", "status", "obj", "gap", "solve_s", "wall_s",
                                             "n_month_h", "year_offset", "second_pass", "first_pass_gap", "end_mode", "end_mode_retry", "cap", "cap_retry")}
                     for r in rows]
    res["cap_retry_months"] = [r["month"] for r in rows if r.get("cap_retry")]               # v15: months that ran under the retry cap, not the point's cap
    res["last_block_end_mode"] = next((r["end_mode"] for r in rows if r.get("end_mode_retry")), "eq")   # ge / band = the order of 2026-12-10 was used
    if res["last_block_end_mode"] != "eq" and args.start_mode == "full":
        # the stitched year does not close exactly (E[end] != E_ref by construction): the full start would be rejected by the terminal equality of the
        # year model and that costs a whole year solve -> binaries start (the same start the HK2 points use)
        print("last block repeated with a relaxed terminal SOC: start mode forced to binaries", flush=True)
        args.start_mode, res["start_mode_forced"] = "binaries", "last block terminal SOC relaxed"
    res["second_pass"] = {"mode": args.second_pass, "weak_gap": args.weak_gap,
                          "timelimit_s": args.second_pass_timelimit}
    stitched, info = stitch(rows, e_ref, tes, work)
    res["stitched"] = dict(info, path=str(stitched))
    (work / "weg_ab.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("stitched", json.dumps(info), flush=True)
    if args.stage == "a":
        return
    res["start_mode"] = args.start_mode
    stitched_full = stitched          # R(t) of the start is always evaluated on the FULL stitched solution
    if args.start_mode == "binaries":
        cen = sorted((work / "months" / "m01").glob("*/binary_census.json"))
        if not cen:
            raise SystemExit("start-mode binaries: no binary_census.json in months/m01")
        binv = json.loads(cen[0].read_text(encoding="utf-8"))["free_by_component"]
        full = json.loads(Path(stitched).read_text(encoding="utf-8"))
        full["vars"] = {k: v for k, v in full["vars"].items() if k in binv}
        stitched = work / "stitched" / "binaries_only_dump.json"
        stitched.write_text(json.dumps(full), encoding="utf-8")
        res["start_binaries"] = {"components": len(full["vars"]), "entries": sum(len(v) for v in full["vars"].values()),
                                 "census_missing": [k for k in binv if k not in full["vars"]]}
    # rule (b), author 2026-12-04: before EVERY year step wait until the shared machine has room (run_guards.py)
    res["year_memory_gate"] = wait_for_memory(log=lambda s: print(s, flush=True))
    log, rc, t_year = year_solve(args, work, stitched, cpu_group)
    res["timing_s"]["year_total"] = t_year
    res["year_rc"] = rc
    res["year_log"] = parse_year_log(log)
    chk = work / "seed_check.json"
    if chk.exists():
        c = json.loads(chk.read_text(encoding="utf-8"))
        res["seed_check"] = {k: c[k] for k in ("objective_EUR", "n_violations", "n_unevaluable", "per_component",
                                               "n_set", "n_total")}
        res["seed_check"]["top_violations"] = c["violations"][:15]
    m = next((re.search(r"objective ([\d.e+\-]+)", s) for s in res["year_log"]["start_msgs"]
              if s.startswith("Loaded user MIP start") or s.startswith("User MIP start produced solution")),
             None)   # not the PARTIAL warning, which quotes the phrase
    res["start_rejected"] = any(s.startswith("User MIP start did not produce") for s in res["year_log"]["start_msgs"])
    if m:
        res["start_loaded_obj_EUR"] = float(m.group(1))
        if res.get("seed_check", {}).get("objective_EUR") is not None:
            res["start_obj_minus_eval_EUR"] = res["start_loaded_obj_EUR"] - res["seed_check"]["objective_EUR"]
    run_id = design.get("run_id")
    ydir = work / "year" / run_id
    if (ydir / "meta.json").exists():
        meta = json.loads((ydir / "meta.json").read_text(encoding="utf-8"))
        res["year_meta"] = {k: meta.get(k) for k in ("obj_eur", "mip_gap", "status", "solve_s", "best_bound")}
    end = res["year_log"].get("events", {}).get("end", {}).get("msg", "")
    mb = re.search(r"Best objective ([\d.e+\-]+), best bound ([\d.e+\-]+)", end)
    if mb:
        res["year_final"] = {"incumbent_EUR": float(mb.group(1)), "bound_EUR": float(mb.group(2)),
                             "width_EUR": float(mb.group(1)) - float(mb.group(2)),
                             "width_pct": 100 * (float(mb.group(1)) - float(mb.group(2))) / float(mb.group(1))}
    res["start_balance"] = start_balance(stitched_full, ydir)
    res["finished"] = datetime.now().strftime("%F %T")
    (work / "weg_ab.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: res.get(k) for k in ("start_loaded_obj_EUR", "start_obj_minus_eval_EUR", "year_meta",
                                               "timing_s")}, indent=1))


if __name__ == "__main__":
    main()
