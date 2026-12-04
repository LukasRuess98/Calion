"""Rule (b) for a weg_ab.py driver that was already running when the rule arrived (it holds the old code in memory and has no gate).

Watches the driver's children. When its year step starts (scenario_runner with CALION_WARMSTART_DUMP and CALION_OUT_BASE ending in
'year') and the memory limits of run_guards are NOT met, the year process is suspended in its first seconds (model build not yet
started far, no Gurobi environment yet), and resumed once three readings in a row are above the limits. It never touches any other
process. Exits after the year step has been seen once, or when the driver is gone. Start it detached: if it were killed while it holds
a process, that process would stay suspended (`--resume PID` releases it).
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12 import run_guards as guards  # noqa: E402
from scripts.paper_2.v12.point_times import log_interruption  # noqa: E402

LOG = ROOT / "output" / "v13" / "_launch" / "year_step_guard.log"
MAX_HOLD_AGE_S = 120      # only hold a year process this young; an older one may already hold a Gurobi environment


def log(msg: str) -> None:
    line = f"[{datetime.now():%F %T}] {msg}" if not msg.startswith("[") else msg
    print(line, flush=True)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def is_year_step(proc: psutil.Process) -> bool:
    try:
        env = proc.environ()
        return ("scenario_runner" in " ".join(proc.cmdline()) and "CALION_WARMSTART_DUMP" in env
                and Path(env.get("CALION_OUT_BASE", "")).name == "year")
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def work_dir(proc: psutil.Process) -> Path | None:
    """Work folder of the point = parent of the year step's CALION_OUT_BASE."""
    try:
        base = Path(proc.environ()["CALION_OUT_BASE"])
    except (KeyError, AttributeError, psutil.NoSuchProcess, psutil.AccessDenied):
        return None
    return (base if base.is_absolute() else ROOT / base).parent


def hold_if_short(proc: psutil.Process, read=guards.headroom, sleep=time.sleep, now=time.time, wait=None, work: Path | None = None) -> str:
    """'passed' | 'held' | 'too-old'. Suspends only a young process and always resumes it."""
    ram, com = read()
    if guards.enough(ram, com):
        log(f"year step pid {proc.pid}: free RAM {ram:.1f} GB, free commit {com:.1f} GB -> above the limits, not held")
        return "passed"
    if now() - proc.create_time() > MAX_HOLD_AGE_S:
        log(f"year step pid {proc.pid}: memory short ({ram:.1f} / {com:.1f} GB) but the process is older than {MAX_HOLD_AGE_S} s -> NOT held")
        return "too-old"
    work = work or work_dir(proc)
    proc.suspend()
    start = datetime.now()
    log(f"year step pid {proc.pid}: HELD since {start:%F %T} (free RAM {ram:.1f} GB, free commit {com:.1f} GB below the limits)")
    try:
        (wait or (lambda: guards.wait_for_memory(log=log, read=read, sleep=sleep)))()
    finally:
        proc.resume()
        end = datetime.now()
        dur = (end - start).total_seconds()
        log(f"year step pid {proc.pid}: INTERRUPTION start {start:%F %T} end {end:%F %T} duration {dur:.0f} s"
            + (" -> MORE THAN 10 MIN, mark the point in the report" if dur > 600 else ""))
        if work is not None:
            log_interruption(work, "guard_hold", start, end, proc.pid, ram, com)
    return "held"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--driver", type=int, help="PID of the running weg_ab.py driver")
    ap.add_argument("--resume", type=int, help="release a held process and exit")
    ap.add_argument("--poll", type=float, default=5.0)
    a = ap.parse_args()
    if a.resume:
        psutil.Process(a.resume).resume()
        log(f"manual resume of pid {a.resume}")
        return 0
    drv = psutil.Process(a.driver)
    assert "weg_ab.py" in " ".join(drv.cmdline()), "not a weg_ab.py driver"
    log(f"watching driver pid {drv.pid}: {' '.join(drv.cmdline())[-120:]}")
    while drv.is_running():
        try:
            kids = drv.children()
        except psutil.NoSuchProcess:
            break
        for k in kids:
            if is_year_step(k):
                hold_if_short(k)
                return 0
        time.sleep(a.poll)
    log(f"driver pid {a.driver} ended without a year step seen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
