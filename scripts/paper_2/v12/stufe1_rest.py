"""v12 Stufe 1, rest after the author's instruction of 2026-11-13 (executed 2026-11-16, tag p2-v12-stufe1b).

Slot A (CPUs 0-15): MM-HK2-WP1-T14-source with Weg AB (instruction (c); cap = actual peak of its Weg-A run, 0.07089 ->
0.0709 MW), work .../MM-HK2-WP1-T14-source_wegab; then SB points from the shared queue.
Slot B (CPUs 16-31): SB points. SB queue: the two HK0 hub points re-solved with the second pass for weak months
(instruction (b), weg_ab.py --second-pass on, months > 1 % -> 2 h, later months re-solved), first-pass results kept
in <point>/pass1_result/ and <point>/months/_first_pass|_superseded_pass1/.
NOT queued: the five SB-HK2 points -- their February block is infeasible (IIS: HKW_TO_HOHER_WEG m_dot bound
255.04 kg/s vs the j_hoher_weg demand link at block hour 492), a modelling decision for the author.
After every point runs_log.py rewrites docs/paper_2/agent_reports/v12/runs_v12.csv (incl. width per month block).
"""
from __future__ import annotations

import importlib.util
import json
import os
import queue
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("q", ROOT / "scripts" / "paper_2" / "v12" / "stufe1_queue.py")
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)
LOG = ROOT / "output" / "v12" / "_launch" / "stufe1_rest.log"


def log(msg):
    line = f"[{datetime.now():%F %T}] {msg}"
    print(line, flush=True)


def runs_log():
    r = subprocess.run([sys.executable, "scripts/paper_2/v12/runs_log.py"], cwd=ROOT, capture_output=True, text=True)
    log(f"runs_v12.csv: {r.stdout.strip() or r.stderr.strip()[-300:]}")


SBQ: "queue.Queue" = queue.Queue()
for rid in ("SB-HK0-WP8-T146-hub", "SB-HK0-WP0-T146-hub"):
    SBQ.put(next(p for p in q.sb_points() if p["run_id"] == rid))


def sb_worker(cpus, lane):
    while True:
        try:
            p = SBQ.get_nowait()
        except queue.Empty:
            log(f"lane {lane}: SB queue empty")
            return
        q.run_sb(p, cpus)
        w = ROOT / p["work"] / "weg_ab.json"
        r = json.loads(w.read_text(encoding="utf-8")) if w.exists() else {}
        log(f"SB {p['run_id']}: width {(r.get('year_final') or {}).get('width_pct')} % start_R "
            f"{(r.get('start_balance') or {}).get('status')} second-pass months "
            f"{[b['month'] for b in r.get('blocks', []) if b.get('second_pass')]}")
        runs_log()


def lane_a():
    p = next(x for x in q.mm_points() if x["run_id"] == "MM-HK2-WP1-T14-source")
    work = p["work"] + "_wegab"
    cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", p["scenario"], "--design", p["design"],
           "--work", work, "--cap", "0.0709", "--cpus", "0-15", "--threads", "16"]
    if not ((ROOT / work / "weg_ab.json").exists() and "year_final" in (ROOT / work / "weg_ab.json").read_text()):
        log(f"MM {p['run_id']} Weg AB start (cap 0.0709 MW = Weg-A peak 0.07089 MW)")
        (ROOT / work).mkdir(parents=True, exist_ok=True)
        with open(ROOT / work / "driver.out", "a", encoding="utf-8") as fh:
            rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                                env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode
        r = json.loads((ROOT / work / "weg_ab.json").read_text(encoding="utf-8"))
        log(f"MM {p['run_id']} Weg AB done rc={rc} width {(r.get('year_final') or {}).get('width_pct')} % "
            f"start rejected {r.get('start_rejected')} start_R {(r.get('start_balance') or {}).get('status')}")
        runs_log()
    sb_worker("0-15", "A")


def main():
    ta = threading.Thread(target=lane_a)
    tb = threading.Thread(target=sb_worker, args=("16-31", "B"))
    ta.start(); tb.start(); ta.join(); tb.join()
    log("stufe1_rest finished")


if __name__ == "__main__":
    main()
