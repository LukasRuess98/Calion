"""v13.2 Stufe 1d: memory-gated resume of year steps that died for lack of memory.

Why: on 2026-12-03 the year step of SB-HK0-WP0-T146-hub ended with "Out of memory in LP reader" (15:08) because another session had
taken ~300 GB of the machine's commit limit (free commit 12 GB, the year model needs 35-45 GB). scenario_runner exits with rc 0 after an
`error_solve`, weg_ab.py writes weg_ab.json without `year_final`, and stufe1d_queue.py logs "done rc=0 width None" and moves on to the
next point. The 12 month blocks of such a point are finished and stay valid; only the year step has to be repeated.

What this script does (one point at a time, never more than ONE extra Gurobi session beside the two queue lanes):
  1. watch output/v13/_launch/stufe1d_queue.log for "SB <point> done rc=" lines;
  2. a point whose weg_ab.json has no `year_final` is "pending";
  3. wait until the machine really has room: available physical RAM >= NEED_PHYS_GB and available commit (RAM + pagefile minus what is
     already promised) >= NEED_COMMIT_GB, three polls in a row (3 min);
  4. move the failed attempt aside (year -> year_oom_attemptN, year.out, weg_ab.json copy), then run exactly the command of the queue
     (scripts/paper_2/v12/weg_ab.py, same scenario/design/work/cap/threads/start mode taken from the failed weg_ab.json). weg_ab re-uses
     every finished month block (run_block "re-uses a finished block (meta.json) on restart"), so only stitch + year solve run again;
  5. up to MAX_TRIES attempts per point, 20 min apart; then runs_log.py as the queue does.
Nothing about the model, the method or the start mode changes. Code freeze untouched (weg_ab.py, scenario_runner.py, calion/ unchanged).
Log: output/v13/_launch/stufe1d_year_resume.log
"""
from __future__ import annotations

import argparse
import ctypes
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
NEED_PHYS_GB, NEED_COMMIT_GB, POLLS, POLL_S = 60.0, 80.0, 3, 60
MAX_TRIES, RETRY_WAIT_S = 3, 1200
DONE_RE = re.compile(r"\] SB (SB-\S+) done rc=")


class MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def headroom() -> tuple[float, float]:
    """(available physical RAM [GB], available commit [GB] = commit limit minus commit charge)."""
    m = MEMSTAT()
    m.dwLength = ctypes.sizeof(MEMSTAT)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2**30, m.ullAvailPageFile / 2**30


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


def wait_for_room(dry: bool) -> None:
    ok = 0
    while True:
        phys, commit = headroom()
        good = phys >= NEED_PHYS_GB and commit >= NEED_COMMIT_GB
        ok = ok + 1 if good else 0
        log(f"gate: free RAM {phys:.1f} GB (need {NEED_PHYS_GB:.0f}), free commit {commit:.1f} GB (need {NEED_COMMIT_GB:.0f}) -> "
            f"{'ok' if good else 'wait'} {ok}/{POLLS}")
        if ok >= POLLS or dry:
            return
        time.sleep(POLL_S)


def resume(rid: str, dry: bool) -> bool:
    work = OUT / rid
    r = json.loads((work / "weg_ab.json").read_text(encoding="utf-8"))
    design = (DES / f"{rid}.yaml").relative_to(ROOT)
    n = 1
    while (work / f"year_oom_attempt{n}.out").exists():
        n += 1
    cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", r["scenario"], "--design", str(design), "--work",
           str(work.relative_to(ROOT)), "--cap", "0.25", "--cpus", "16-31", "--threads", "16", "--start-mode", r.get("start_mode", "full")]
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
    a = ap.parse_args()
    handled: set[str] = set()
    log(f"year-step resume watcher start (dry={a.dry_run}); gate: RAM >= {NEED_PHYS_GB:.0f} GB and commit >= {NEED_COMMIT_GB:.0f} GB, {POLLS} polls")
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
            wait_for_room(a.dry_run)
            ok = resume(rid, a.dry_run)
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
