"""Protection rules for SB computations on the shared machine (author, 2026-12-04).

Rule (a)  Two computations at most, without exception. A year-step retry starts only on a FREE slot, never as a third computation.
Rule (b)  Before every year step: check free memory, below the limit WAIT instead of starting.
          MIN_FREE_RAM_GB = 50 is the author's value. MIN_FREE_COMMIT_GB = 50 is added on top: on 2026-12-03 the year step of
          SB-HK0-WP0-T146-hub died ("Out of memory in LP reader") with ~55 GB physical RAM free but only ~12 GB commit left (other
          processes had promised ~300 GB), so a RAM-only check would have let it start.

Used by weg_ab.py (every year step of every new driver), stufe1d_year_resume.py (retries) and year_step_guard.py (drivers that were
already running when the rules arrived). No model code is touched; the alignment key (calion/, configs/paper_2, scenario_runner.py)
does not change.
"""
from __future__ import annotations

import ctypes
import time
from datetime import datetime

MIN_FREE_RAM_GB = 50.0
MIN_FREE_COMMIT_GB = 50.0
POLLS_OK = 3          # readings in a row above both limits
POLL_S = 60
MAX_COMPUTATIONS = 2  # rule (a)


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


def enough(ram_gb: float, commit_gb: float) -> bool:
    return ram_gb >= MIN_FREE_RAM_GB and commit_gb >= MIN_FREE_COMMIT_GB


def wait_for_memory(log=print, read=headroom, sleep=time.sleep, polls: int = POLLS_OK, poll_s: int = POLL_S) -> dict:
    """Block until `polls` readings in a row are above both limits. Returns what was seen (for the run record)."""
    t0, ok, n, first, short = time.time(), 0, 0, None, 0
    started = f"{datetime.now():%F %T}"
    while True:
        ram, com = read()
        n += 1
        short += not enough(ram, com)
        first = first or (round(ram, 1), round(com, 1))
        ok = ok + 1 if enough(ram, com) else 0
        log(f"[{datetime.now():%F %T}] year-step memory gate: free RAM {ram:.1f} GB (min {MIN_FREE_RAM_GB:.0f}), free commit {com:.1f} GB "
            f"(min {MIN_FREE_COMMIT_GB:.0f}) -> {'ok' if ok else 'WAIT'} {ok}/{polls}")
        if ok >= polls:
            return {"min_ram_GB": MIN_FREE_RAM_GB, "min_commit_GB": MIN_FREE_COMMIT_GB, "first_reading_GB": list(first),
                    "reading_at_start_GB": [round(ram, 1), round(com, 1)], "readings": n, "waited_s": round(time.time() - t0, 1),
                    "wait_start": started, "wait_end": f"{datetime.now():%F %T}", "short_readings": int(short)}
        sleep(poll_s)


# ───────────────────────────── rule (a) ─────────────────────────────
def count_computations(procs: list[tuple[int, int, str]]) -> int:
    """procs = [(pid, ppid, command line)]. One computation = one weg_ab.py driver (its scenario_runner child belongs to it) or one
    scenario_runner that no weg_ab.py owns."""
    drivers = {pid for pid, _, c in procs if "weg_ab.py" in c}
    loose = [pid for pid, ppid, c in procs if "scenario_runner" in c and "weg_ab.py" not in c and ppid not in drivers]
    return len(drivers) + len(loose)


def free_slot(n_running: int, queue_log: str, queue_alive: bool) -> str | None:
    """CPU range of a slot a retry may use, or None. A lane of a living queue counts as free only after it logged 'slot X idle' (it
    will not take another point); between two points a lane looks empty for a moment and must not be used."""
    if n_running >= MAX_COMPUTATIONS:
        return None
    if not queue_alive:
        return "16-31"
    if "slot A idle" in queue_log:
        return "0-15"
    if "slot B idle" in queue_log:
        return "16-31"
    return None


def python_processes() -> list[tuple[int, int, str]]:
    import psutil
    out = []
    for p in psutil.process_iter(["pid", "ppid", "name", "cmdline"]):
        try:
            if p.info["name"] and p.info["name"].lower().startswith("python") and p.info["cmdline"]:
                out.append((p.info["pid"], p.info["ppid"], " ".join(p.info["cmdline"])))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return out
