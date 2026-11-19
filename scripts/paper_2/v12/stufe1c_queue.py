"""v12 Stufe 1c queue (author 2026-11-16, tag p2-v12-stufe1c): all Stufe-1 points again after the +1 h index fix.

Methods unchanged: MM with Weg A (mm_wega.py, 2.5 h total, two-stage start from the NEW C0 of the same HK stage, MIPFocus
2), MM storage-at-the-source points with Weg AB (cap = actual annual peak of the Weg-A run of the same design, taken
from the v12_shifted archive), SB with Weg AB incl. the second pass for weak months (cap 0.25 MW).
Analytic source corners (WP0 with storage at the source) stay analytic; their base (0,0) comes from this run.
Order (decision-relevant first): slot A (CPUs 0-15) all MM points; slot B (CPUs 16-31) the four SB-HK0 corners at the
hub, then the SB-HK0 source point, then SB-HK2. When MM is through, slot A takes SB points from the same queue.
Imprecise points are NOT re-solved with the same method (deterministic, identical result). Every driver refuses to
start without a passed alignment test for the current model code (align_test.require).
Log output/v12/_launch/stufe1c_queue.log; results output/v12/stufe1/{MM,SB}/<point>/; runs_v12.csv after every point.
"""
from __future__ import annotations

import csv
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12.align_test import require  # noqa: E402

OUT = ROOT / "output" / "v12" / "stufe1"
SHIFTED = ROOT / "output" / "v12_shifted" / "stufe1"
DES = ROOT / "output" / "v12" / "_designs"
LOCK = threading.Lock()


def log(msg):
    with LOCK:
        print(f"[{datetime.now():%F %T}] {msg}", flush=True)


def point(net, hk, wp, t, site):
    rid = f"{net}-{hk}-WP{wp:g}-T{t:g}-{site}"
    f = DES / f"{rid}.yaml"
    assert f.exists(), f
    sc = {"none": "S0", "hub": "S1", "source": "S3"}[site]
    return {"net": net, "hk": hk, "wp": wp, "tes": t, "site": site, "run_id": rid, "design": str(f.relative_to(ROOT)),
            "scenario": f"{net}-{sc}-{hk}", "work": str((OUT / net / rid).relative_to(ROOT))}


def mm_points():
    return [point("MM", hk, wp, t, s) for hk in ("HK0", "HK2")
            for wp, t, s in ((0, 0, "none"), (1, 0, "none"), (1, 14, "source"), (1, 14, "hub"), (0, 14, "hub"))]


def sb_points():
    corners = [point("SB", "HK0", wp, t, s) for wp, t, s in ((0, 0, "none"), (8, 0, "none"), (8, 146, "hub"),
                                                           (0, 146, "hub"))]
    return corners + [point("SB", "HK0", 8, 146, "source")] + [
        point("SB", "HK2", wp, t, s) for wp, t, s in ((0, 0, "none"), (8, 0, "none"), (8, 146, "source"),
                                                      (8, 146, "hub"), (0, 146, "hub"))]


def runs_log():
    r = subprocess.run([sys.executable, "scripts/paper_2/v12/runs_log.py"], cwd=ROOT, capture_output=True, text=True)
    log(f"runs_v12.csv: {(r.stdout.strip() or r.stderr.strip())[-200:]}")


def _done(work: Path) -> bool:
    for f in ("wega.json", "weg_ab.json"):
        p = work / f
        txt = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
        if "year_final" in txt and "finished" in txt:
            return True
    return False


# 2026-11-17: a Gurobi WLS licence refusal ("Overage for too long, 3 active sessions and over the baseline for 31
# minutes", SB-HK0-WP8-T146-hub m04 second pass, 03:23) made a point fail with rc=1 and the lane moved on. A licence
# refusal says nothing about the point: wait and retry the same point (finished month blocks are re-used by run_block).
LIC_PAT = re.compile(r"Overage for too long|No Gurobi license|license (?:has )?expired|WLS.*(?:error|refused)|"
                     r"Failed to (?:connect|obtain).*licen[cs]e", re.I)
LIC_WAIT_S, LIC_TRIES = 900, 8


def _licence_refused(work: Path, since: float) -> bool:
    for f in work.rglob("*.out"):
        try:
            if f.stat().st_mtime >= since and LIC_PAT.search(f.read_text(encoding="utf-8", errors="replace")):
                return True
        except OSError:
            pass
    return False


def _restore_first_pass(work: Path):
    """A month block whose SECOND pass was refused a licence has no result, its first pass sits in months/_first_pass.
    Put the first pass back (failed attempt -> months/_failed_licence/) so the retry re-uses it and goes straight to the
    second pass instead of re-solving the first pass (1 h)."""
    base = work / "months"
    for mdir in sorted(base.glob("m[0-9][0-9]")):
        if any(mdir.rglob("meta.json")):
            continue
        fp = sorted((base / "_first_pass").glob(f"{mdir.name}_*"))
        if fp:
            (base / "_failed_licence").mkdir(exist_ok=True)
            shutil.move(str(mdir), str(base / "_failed_licence" / f"{mdir.name}_{datetime.now():%Y%m%d%H%M%S}"))
            shutil.move(str(fp[-1]), str(mdir))
            log(f"{work.name}: {mdir.name} first pass restored from {fp[-1].name} (second pass is retried)")


def _shifted_peak(p):
    """Actual annual peak of the Weg-A run of the same design in the v12_shifted archive (MM Weg AB cap)."""
    f = SHIFTED / "MM" / p["run_id"] / "year" / p["run_id"] / "economics.csv"
    if f.exists():
        return float(next(csv.DictReader(open(f, encoding="utf-8")))["peak_import_MW"]), str(f.relative_to(ROOT))
    return None, "missing"


def run_mm(p, cpus):
    work = ROOT / p["work"]
    if _done(work):
        log(f"MM {p['run_id']}: result exists, skipped")
        return
    work.mkdir(parents=True, exist_ok=True)
    if p["site"] == "source":
        peak, src = _shifted_peak(p)
        cap = float(f"{peak + 0.00005:.4f}") if peak is not None else 0.0754
        cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", p["scenario"], "--design", p["design"],
               "--work", p["work"], "--cap", str(cap), "--cpus", cpus, "--threads", "16"]
        log(f"MM {p['run_id']} start Weg AB (cap {cap} MW = Weg-A peak {peak} from {src})")
    else:
        cmd = [sys.executable, "scripts/paper_2/v12/mm_wega.py", "--scenario", p["scenario"], "--design", p["design"],
               "--work", p["work"], "--cpus", cpus, "--threads", "16", "--mipfocus", "2", "--total-limit", "9000"]
        seed = OUT / "MM" / f"MM-{p['hk']}-WP0-T0-none" / "year" / f"MM-{p['hk']}-WP0-T0-none" / "full_solution_dump.json"
        if not p["run_id"].endswith("WP0-T0-none") and seed.exists():
            cmd += ["--seed", str(seed.relative_to(ROOT))]
        log(f"MM {p['run_id']} start Weg A (seed {'new C0' if '--seed' in cmd else 'none'})")
    for k in range(LIC_TRIES):
        t0 = time.time()
        with open(work / "driver.out", "a", encoding="utf-8") as fh:
            rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                                env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode
        if rc == 0 or not _licence_refused(work, t0):
            break
        log(f"MM {p['run_id']}: Gurobi licence refused (try {k + 1}/{LIC_TRIES}) -- retry in {LIC_WAIT_S} s")
        _restore_first_pass(work)
        time.sleep(LIC_WAIT_S)
    r = {}
    for f in ("wega.json", "weg_ab.json"):
        if (work / f).exists():
            r = json.loads((work / f).read_text(encoding="utf-8"))
    w = (r.get("year_final") or {}).get("width_pct")
    log(f"MM {p['run_id']} done rc={rc} width {w} % {'imprecise' if (w is None or w > 0.20) else 'ok'}")
    runs_log()


def run_sb(p, cpus):
    work = ROOT / p["work"]
    if _done(work):
        log(f"SB {p['run_id']}: result exists, skipped")
        return
    work.mkdir(parents=True, exist_ok=True)
    f = work / "weg_ab.json"
    modes = ("full", "binaries")
    # 2026-11-19: a year solve interrupted AFTER Gurobi rejected the full start (log "User MIP start did not produce")
    # resumes directly with the approved binaries-only fallback instead of repeating the rejected full start (4 h);
    # the interrupted attempt is moved aside like a finished rejected one.
    yo = work / "year.out"
    if yo.exists() and not _done(work) and \
            "User MIP start did not produce" in yo.read_text(encoding="utf-8", errors="replace"):
        for n in ("year", "year.out", "seed_check.json"):
            if (work / n).exists():
                os.replace(work / n, work / f"rejected_full_start_interrupted_{n}")
        log(f"SB {p['run_id']}: full start was REJECTED in the interrupted year solve -> binaries only")
        modes = ("binaries",)
    for mode in modes:
        cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", p["scenario"], "--design", p["design"],
               "--work", p["work"], "--cap", "0.25", "--cpus", cpus, "--threads", "16", "--start-mode", mode]
        _restore_first_pass(work)
        for k in range(LIC_TRIES):
            log(f"SB {p['run_id']} start Weg AB (cap 0.25 MW, second pass on, start {mode})")
            t0 = time.time()
            with open(work / "driver.out", "a", encoding="utf-8") as fh:
                rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                                    env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode
            if rc == 0 or not _licence_refused(work, t0):
                break
            log(f"SB {p['run_id']}: Gurobi licence refused (try {k + 1}/{LIC_TRIES}) -- retry in {LIC_WAIT_S} s")
            _restore_first_pass(work)
            time.sleep(LIC_WAIT_S)
        r = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if mode == "full" and r.get("start_rejected"):
            for n in ("year", "year.out", "weg_ab.json", "seed_check.json"):
                if (work / n).exists():
                    os.replace(work / n, work / f"rejected_full_start_{n}")
            log(f"SB {p['run_id']}: full start REJECTED -> moved aside, re-solve with binaries only")
            continue
        break
    w = (r.get("year_final") or {}).get("width_pct")
    log(f"SB {p['run_id']} done rc={rc} width {w} % start_R {(r.get('start_balance') or {}).get('status')} "
        f"second-pass months {[b['month'] for b in r.get('blocks', []) if b.get('second_pass')]}")
    runs_log()


SBQ: "queue.Queue" = queue.Queue()
for _p in sb_points():
    SBQ.put(_p)


def sb_worker(cpus, lane):
    while True:
        try:
            p = SBQ.get_nowait()
        except queue.Empty:
            log(f"lane {lane}: SB queue empty -- slot {lane} idle")
            return
        run_sb(p, cpus)


WAIT_PID: int | None = None


def lane_a():
    # restart 2026-11-17: the MM point of the killed queue keeps running as an orphan; wait for it, log it, go on
    if WAIT_PID:
        try:
            import psutil
            log(f"lane A: waiting for running MM process {WAIT_PID}")
            psutil.Process(WAIT_PID).wait()
        except Exception:
            pass
        runs_log()
    for p in mm_points():
        run_mm(p, "0-15")
    log("lane A: MM through, taking SB points")
    sb_worker("0-15", "A")


def main():
    log(f"stufe1c queue start, alignment key {require()}")
    ta, tb = threading.Thread(target=lane_a), threading.Thread(target=sb_worker, args=("16-31", "B"))
    ta.start(); tb.start(); ta.join(); tb.join()
    log("stufe1c queue finished -- both slots idle")


if __name__ == "__main__":
    if "--wait-pid" in sys.argv:
        WAIT_PID = int(sys.argv[sys.argv.index("--wait-pid") + 1])
    main()
