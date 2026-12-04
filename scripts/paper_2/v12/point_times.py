"""Wall-clock time and effective compute time of one campaign point (author 2026-12-04). Read only.

A point's work folder holds one driver record per attempt: weg_ab.json, weg_ab_attemptN.json, rejected_full_start_weg_ab.json
(Weg AB) or wega.json (Weg A), each with `started`, `finished` and `timing_s` (seconds per phase).

  wall_clock_s      last `finished` minus earliest `started` over all records of the point
  compute_eff_s     sum of the phase times of all records (month blocks, builds, year solves, also of earlier attempts),
                    minus the time a year process was held by the guard (it lies inside the year solve time)
  interrupted_s     wall_clock_s - compute_eff_s: everything in which no process of the point was computing (guard holds, memory
                    gate, waiting for a retry or a licence, gaps between attempts)
  guard_hold_s      part of it: year process suspended by year_step_guard.py (<work>/interruptions.csv)
  interrupted_gt10min  yes if interrupted_s > 600
Limits: an attempt that was killed before it wrote its record is missing from compute_eff_s (it then counts as interrupted);
post-processing runs in sub-folders (_rerun_repaired) are not part of the point. Times are elapsed times, not CPU times.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

LIMIT_S = 600.0
INTERRUPTIONS = "interruptions.csv"
FIELDS = ("type", "start", "end", "duration_s", "pid", "free_ram_GB", "free_commit_GB")


def log_interruption(work: Path, kind: str, start: datetime, end: datetime, pid: int, ram: float, commit: float) -> None:
    """Append one interruption of a year process to <work>/interruptions.csv."""
    f = Path(work) / INTERRUPTIONS
    new = not f.exists()
    with open(f, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(FIELDS)
        w.writerow([kind, f"{start:%F %T}", f"{end:%F %T}", round((end - start).total_seconds(), 1), pid, round(ram, 1), round(commit, 1)])


def guard_hold_s(work: Path) -> float:
    f = Path(work) / INTERRUPTIONS
    if not f.exists():
        return 0.0
    with open(f, newline="", encoding="utf-8") as fh:
        return float(sum(float(r["duration_s"]) for r in csv.DictReader(fh) if r["type"] == "guard_hold"))


def _phase_seconds(timing: dict) -> float:
    if "total" in timing:                                   # Weg A: total already contains the stages
        return float(timing["total"])
    return float(sum(v for v in timing.values() if isinstance(v, (int, float))))


def records(work: Path) -> list[dict]:
    out = []
    for f in sorted(Path(work).glob("*weg*.json")):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(r, dict) and r.get("started"):
            out.append(r)
    return out


def point_times(work: Path) -> dict:
    recs = records(work)
    ends = [r["finished"] for r in recs if r.get("finished")]
    if not recs or not ends:
        return {"wall_clock_s": None, "compute_eff_s": None, "interrupted_s": None, "guard_hold_s": None, "interrupted_gt10min": None,
                "attempts": len(recs)}
    t = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M:%S")  # noqa: E731
    wall = (t(max(ends)) - t(min(r["started"] for r in recs))).total_seconds()
    held = guard_hold_s(work)
    compute = sum(_phase_seconds(r.get("timing_s") or {}) for r in recs) - held
    gap = max(0.0, wall - compute)
    return {"wall_clock_s": round(wall), "compute_eff_s": round(compute), "interrupted_s": round(gap), "guard_hold_s": round(held),
            "interrupted_gt10min": "yes" if gap > LIMIT_S else "no", "attempts": len(recs)}
