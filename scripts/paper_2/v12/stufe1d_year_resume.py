"""v13.2 Stufe 1d: memory-gated resume of year steps that died for lack of memory.

Why: on 2026-12-03 the year step of SB-HK0-WP0-T146-hub ended with "Out of memory in LP reader" (15:08) because another session had
taken ~300 GB of the machine's commit limit (free commit 12 GB, the year model needs 35-45 GB). scenario_runner exits with rc 0 after an
`error_solve`, weg_ab.py writes weg_ab.json without `year_final`, and stufe1d_queue.py logs "done rc=0 width None" and moves on to the
next point. The 12 month blocks of such a point are finished and stay valid; only the year step has to be repeated.

Protection rules (author, 2026-12-04; run_guards.py): (a) a retry starts only on a FREE slot, never as a third computation;
(b) below 50 GB free RAM (or 50 GB free commit) it waits. The first retry of 2026-12-03 ran before these rules, beside both lanes.

What this script does (one point at a time):
  1. watch output/v13/_launch/stufe1d_queue.log for "SB <point> done rc=" lines;
  2. a point whose weg_ab.json has no `year_final` is "pending";
  3. wait for a free slot (a queue lane that logged 'slot X idle', or the queue gone; at most one other computation running) and then
     for memory (run_guards.wait_for_memory: three readings in a row above the limits);
  4. move the failed attempt aside (year -> year_oom_attemptN, year.out, weg_ab.json copy), then run exactly the command of the queue
     (scripts/paper_2/v12/weg_ab.py, same scenario/design/work/cap/threads/start mode taken from the failed weg_ab.json). weg_ab re-uses
     every finished month block (run_block "re-uses a finished block (meta.json) on restart"), so only stitch + year solve run again;
  5. up to MAX_TRIES attempts per point, 20 min apart; then runs_log.py as the queue does.
Nothing about the model, the method or the start mode changes. scenario_runner.py, calion/ and configs/ are unchanged (code freeze);
weg_ab.py only got the memory wait of rule (b) before its year step. `--status` prints what the two rules see right now.
Log: output/v13/_launch/stufe1d_year_resume.log
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
QLOG = ROOT / "output" / "v13" / "_launch" / "stufe1d_queue.log"
RLOG = ROOT / "output" / "v13" / "_launch" / "stufe1d_year_resume.log"
OUT = ROOT / "output" / "v13" / "stufe1" / "SB"
DES = ROOT / "output" / "v13" / "_designs"
RUNS_CSV = ROOT / "docs" / "paper_2" / "agent_reports" / "v13" / "runs_v13.csv"
SLOT_POLL_S = 120
MAX_TRIES, RETRY_WAIT_S = 3, 1200
DONE_RE = re.compile(r"\] SB (SB-\S+) done rc=")
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12 import run_guards as guards  # noqa: E402


def log(msg: str) -> None:
    line = f"[{datetime.now():%F %T}] {msg}"
    print(line, flush=True)
    RLOG.parent.mkdir(parents=True, exist_ok=True)
    with open(RLOG, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def pending(handled: set[str]) -> list[str]:
    ids = []
    if QLOG.exists():
        for line in QLOG.read_text(encoding="utf-8", errors="replace").splitlines():
            m = DONE_RE.search(line)
            if m and m.group(1) not in ids:
                ids.append(m.group(1))
    out = []
    for rid in ids:
        f = OUT / rid / "weg_ab.json"
        if rid in handled or not f.exists():
            continue
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if "year_final" not in r and "finished" in r:
            out.append(rid)
    return out


def wait_for_slot(dry: bool) -> str:
    """Rule (a), then rule (b). Returns the CPU range of the free slot."""
    while True:
        procs = guards.python_processes()
        n = guards.count_computations(procs)
        alive = any("stufe1d_queue.py" in c for _, _, c in procs)
        cpus = guards.free_slot(n, QLOG.read_text(encoding="utf-8", errors="replace") if QLOG.exists() else "", alive)
        log(f"slot check: {n} computation(s) running, queue {'running' if alive else 'not running'} -> "
            f"{'free slot ' + cpus if cpus else 'no free slot, wait'}")
        if dry:
            ram, com = guards.headroom()
            log(f"memory now: free RAM {ram:.1f} GB, free commit {com:.1f} GB -> {'ok' if guards.enough(ram, com) else 'would wait'}")
            return cpus or "16-31"
        if cpus:
            guards.wait_for_memory(log=log)
            procs = guards.python_processes()                       # the slot must still be free after the memory wait
            if guards.free_slot(guards.count_computations(procs), QLOG.read_text(encoding="utf-8", errors="replace"),
                                any("stufe1d_queue.py" in c for _, _, c in procs)) == cpus:
                return cpus
            continue
        time.sleep(SLOT_POLL_S)


def resume(rid: str, cpus: str, dry: bool) -> bool:
    work = OUT / rid
    r = json.loads((work / "weg_ab.json").read_text(encoding="utf-8"))
    design = (DES / f"{rid}.yaml").relative_to(ROOT)
    n = 1
    while (work / f"year_oom_attempt{n}.out").exists():
        n += 1
    cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", r["scenario"], "--design", str(design), "--work",
           str(work.relative_to(ROOT)), "--cap", "0.25", "--cpus", cpus, "--threads", "16", "--start-mode", r.get("start_mode", "full")]
    log(f"{rid}: year step resume #{n}: {' '.join(cmd[1:])}")
    if dry:
        return True
    shutil.copy2(work / "weg_ab.json", work / f"weg_ab_attempt{n}.json")
    if (work / "year.out").exists():
        os.replace(work / "year.out", work / f"year_oom_attempt{n}.out")
    if (work / "year").exists():
        os.replace(work / "year", work / f"year_oom_attempt{n}")
    with open(work / "driver.out", "a", encoding="utf-8") as fh:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                            env=dict(os.environ, PYTHONIOENCODING="utf-8", CALION_RUN_TAG="v13")).returncode
    r2 = json.loads((work / "weg_ab.json").read_text(encoding="utf-8")) if (work / "weg_ab.json").exists() else {}
    yf = r2.get("year_final")
    log(f"{rid}: resume rc={rc} year_final={'yes, width %.4f %%' % yf['width_pct'] if yf else 'NO'} start_rejected={r2.get('start_rejected')}")
    return bool(yf)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="show gate readings and the command, start nothing")
    ap.add_argument("--once", action="store_true", help="exit when nothing is pending (default: keep watching the queue log)")
    ap.add_argument("--status", action="store_true", help="print slot and memory as the two rules see them, start nothing")
    a = ap.parse_args()
    if a.status:
        wait_for_slot(dry=True)
        return 0
    handled: set[str] = set()
    log(f"year-step resume watcher start (dry={a.dry_run}); rules: <= {guards.MAX_COMPUTATIONS} computations, RAM >= {guards.MIN_FREE_RAM_GB:.0f} GB, "
        f"commit >= {guards.MIN_FREE_COMMIT_GB:.0f} GB, {guards.POLLS_OK} readings")
    while True:
        todo = pending(handled)
        if not todo:
            if a.once or a.dry_run:
                log("nothing pending")
                return 0
            if "stufe1d queue finished" in (QLOG.read_text(encoding="utf-8", errors="replace") if QLOG.exists() else ""):
                log("queue finished and nothing pending -- watcher ends")
                return 0
            time.sleep(120)
            continue
        rid = todo[0]
        ok = False
        for k in range(MAX_TRIES):
            ok = resume(rid, wait_for_slot(a.dry_run), a.dry_run)
            if ok or a.dry_run:
                break
            log(f"{rid}: attempt {k + 1}/{MAX_TRIES} without year_final -- retry in {RETRY_WAIT_S} s")
            time.sleep(RETRY_WAIT_S)
        handled.add(rid)
        if not a.dry_run:
            r = subprocess.run([sys.executable, "scripts/paper_2/v12/runs_log.py", "--out-base", "output/v13", "--csv", str(RUNS_CSV)],
                               cwd=ROOT, capture_output=True, text=True)
            log(f"runs_v13.csv: {(r.stdout.strip() or r.stderr.strip())[-200:]}")
        if not ok:
            log(f"{rid}: STILL WITHOUT year_final after {MAX_TRIES} attempts -- needs a look")
        if a.dry_run:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
