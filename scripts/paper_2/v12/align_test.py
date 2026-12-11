"""v12 time-alignment unit test (author 2026-11-16) -- MANDATORY before every run (weg_ab.py / mm_wega.py call require()).

For every case below the model is BUILT (not solved) with calion/run/align_probe.py active: every input series is
encoded by its hour of the year and every time-indexed model parameter is checked to carry hour h0 + t - 1 at model
time t -- for the full year and for Weg-AB month blocks (horizon slice + block reference env, as decompose.run_block
sets it). The result is stored under a key of the model-code state (git objects of calion/, configs/paper_2/ and
scripts/paper_2/scenario_runner.py; uncommitted changes there -> no valid key, the test refuses).

usage:  python scripts/paper_2/v12/align_test.py [--workers 4]      -> output/v12/_align/<key>/summary.json, exit 0 = pass
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output" / "v12" / "_align"
MODEL_PATHS = ["calion", "configs/paper_2", "scripts/paper_2/scenario_runner.py"]
CASES = [("SB-S3-HK0", "SB-HK0-WP8-T146-source"), ("SB-S1-HK2", "SB-HK2-WP8-T146-hub"),
         ("MM-S3-HK0", "MM-HK0-WP1-T14-source"), ("MM-S1-HK2", "MM-HK2-WP1-T14-hub"),
         # v13.2: the stage with a constant return of 35 degC (v14: RL35, the RL40 storage point is no longer computed) and the SB-HK0 hub design
         ("SB-S3-HK2RL35", "SB-HK2RL35-WP8-T146-source"), ("SB-S1-HK0", "SB-HK0-WP8-T146-hub"),
         # v14-b (2026-12-10): the hub scenario of the RL35 stage (B5 at the better B2 site = hub), added with the scenario itself
         ("SB-S1-HK2RL35", "SB-HK2RL35-WP8-T146-hub")]
# v14 A5: the designs of the cases carry the uniform connection power (50 MW SB / 4.8 MW MM); scripts/paper_2/v14_designs.py --align writes them
DESIGN_DIR = "output/v14/_designs_align"
# year-mean return temperature of each case (the real Weg-AB blocks run with CALION_REF_TRL_C = this full-year value, refs.json).
# v13.2: with it the dT-scaled connection bound of a fixed design (51.8 MW x dT/15) is the one of the real run, not that of an arbitrary 50 degC.
REF_TRL = {"SB-S3-HK0": "61.53", "SB-S1-HK0": "61.53", "SB-S1-HK2": "45", "SB-S3-HK2RL35": "35", "SB-S1-HK2RL35": "35",
           "MM-S3-HK0": "63.6", "MM-S1-HK2": "51"}
WINDOWS = [("year", None, None), ("block_feb", "2025-02-01 00:00", "2025-03-07 23:00"),
           ("block_dec", "2025-12-01 00:00", "2025-12-31 23:00")]


def _git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def code_key() -> str | None:
    """Hash of the committed model-code state; None if those paths have uncommitted changes."""
    if _git("status", "--porcelain", "--", *MODEL_PATHS):
        return None
    ids = [_git("rev-parse", f"HEAD:{p}") for p in MODEL_PATHS]
    return hashlib.sha1("|".join(ids).encode()).hexdigest()[:16]


def _case(scen, design, win, start, end, outdir, cpu):
    tag = f"{scen}_{win}"
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_ALIGN_PROBE=str(outdir / f"{tag}.json"),
               CALION_BUILD_ONLY="1", CALION_NO_SOLFILES="1", CALION_HP_DEFAULT_CHANNEL="off",
               CALION_OUT_BASE=str(outdir / "out" / tag), CALION_FIXED_DESIGN=f"{DESIGN_DIR}/{design}.yaml")
    # v15 (2026-12-11): the MM input file is complete (mm_prepare_inputs.py fills every consumer gap and flags it) -> the STRICT loader
    # (default limit, no CALION_DIAGNOSTIC_ALLOW_GAPS) must accept it also in this build-only test.
    env.pop("CALION_DIAGNOSTIC_ALLOW_GAPS", None)
    for k in ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_WARMSTART_DUMP", "CALION_REF_TRL_C",
              "CALION_REF_TVL_AVG_C", "CALION_PEAK_CAP_MW", "CALION_DEMAND_CHARGE_OFF", "CALION_SOC_MODE"):
        env.pop(k, None)
    if start:                       # as decompose.run_block builds a Weg-AB month block
        env.update(CALION_HORIZON_START=start, CALION_HORIZON_END=end, CALION_DEMAND_CHARGE_OFF="1",
                   CALION_PEAK_CAP_MW="1000", CALION_REF_TRL_C=REF_TRL.get(scen, "50"), CALION_REF_TVL_AVG_C="80")
    with open(outdir / f"{tag}.out", "w", encoding="utf-8") as fh:
        p = subprocess.Popen([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", scen, "-g", "1"],
                             cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)
        try:
            import psutil
            psutil.Process(p.pid).cpu_affinity([cpu])
        except Exception:
            pass
        p.wait()
    f = outdir / f"{tag}.json"
    if not f.exists():
        return tag, {"status": "error", "note": f"no probe result, see {tag}.out"}
    r = json.loads(f.read_text(encoding="utf-8"))
    want_h0 = {"year": 0, "block_feb": 744, "block_dec": 8016}[win]
    if r.get("h0") != want_h0:
        r["status"] = "fail"
        r.setdefault("failed", []).append(f"h0 {r.get('h0')} != {want_h0}")
    return tag, {k: r.get(k) for k in ("status", "h0", "n", "n_checked", "failed")}


def run(workers: int = 4, cpus: list[int] | None = None) -> dict:
    key = code_key()
    if key is None:
        raise SystemExit("align_test: uncommitted changes in " + ", ".join(MODEL_PATHS) + " -- commit first")
    outdir = OUT / key
    outdir.mkdir(parents=True, exist_ok=True)
    cpus = cpus or list(range(32, 32 + workers))
    jobs = [(s, d, w, a, b) for s, d in CASES for w, a, b in WINDOWS]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_case, *j, outdir, cpus[i % len(cpus)]) for i, j in enumerate(jobs)]
        cases = dict(f.result() for f in futs)
    summary = {"key": key, "head": _git("rev-parse", "--short", "HEAD"),
               "status": "ok" if all(c["status"] == "ok" for c in cases.values()) else "fail", "cases": cases}
    (outdir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    return summary


def require() -> str:
    """Called by every v12 driver before it starts a run: the current model code must have a passed alignment test."""
    key = code_key()
    if key is None:
        raise SystemExit("ALIGNMENT TEST REQUIRED: uncommitted changes in model code (" + ", ".join(MODEL_PATHS) + ")")
    f = OUT / key / "summary.json"
    if not f.exists() or json.loads(f.read_text(encoding="utf-8")).get("status") != "ok":
        raise SystemExit(f"ALIGNMENT TEST REQUIRED: no passed test for model-code key {key} -- run "
                         f"python scripts/paper_2/v12/align_test.py")
    return key


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--cpus", help="e.g. 29-30; only CPUs 0-32 exist for this process group (a higher number is silently not pinned)")
    a = ap.parse_args()
    cp = None
    if a.cpus:
        lo, _, hi = a.cpus.partition("-")
        cp = list(range(int(lo), int(hi or lo) + 1))
    s = run(a.workers, cp)
    sys.exit(0 if s["status"] == "ok" else 1)
