"""v13.2 Stufe 1d queue (author order 2026-12-02, tag p2-v13-stufe1d, CALION_RUN_TAG=v13): two parts, in this order.

  C1  SB-HK0 hub re-solve (2 points): SB-HK0-WP0-T146-hub, SB-HK0-WP8-T146-hub with a FIXED connection power cap_p = 94.86 MW
      (51.8 MW x dT_TES 27.47 K / 15 K, the dT-scaled line limit); the Stufe-1c runs used 146 MW, peaked at ~131 MW and are INVALID
      (output/v12/stufe1/SB/<point>/INVALID_connection_gt_limit.txt). The tank is priced with the degressive curve (A1 fix).
  C3  site comparison at EQUAL connection power (author, 2026-12-02; runs after C1, before C2): SB-HK2-WP8-T146-hub-cap42 with cap_p =
      used peak of the source point at HK2 (42.326879325376 MW -> 42.3269) and SB-HK0-WP8-T146-hub-cap25 with cap_p = used peak of the
      source point at HK0 (24.940258134996 MW -> 24.9403); the runner rounds tes_power_mw to 4 decimals, so the value is rounded UP
      (the source solution stays feasible at the hub). Method as C1, priced at the used peak.
  C2  HK2-RL, Stadtbach only: constant return 40 and 35 degC (stages HK2RL40 / HK2RL35, supply = HK2 heat curve), points per level
      WP0-T0, WP8-T0 and WP8-T146 at the SOURCE (the better site at HK2 in v13.2 B: intervals separated, source higher).

Order of the queue: C1, C3, C2.
Method as in Stufe 1c: Weg AB (month sequence -> complete start -> full year), second pass for weak months, cap 0.25 MW, tolerance
SB 0.10 % (above = `imprecise`, NOT repeated). Start mode: C1 and C3-HK0 "full" with fallback "binaries" when Gurobi rejects the stitched
start; C3-HK2 and C2 "binaries" directly (every SB-HK2 full start was rejected in Stufe 1c, the cause depends on the supply series only, which HK2-RL shares).
Two lanes (CPUs 0-15 and 16-31, 16 threads each); a lane that runs dry takes the next point of the queue. A Gurobi licence refusal
is waited out and the same point retried (15 min, 8 tries). Every driver refuses to start without a passed alignment test for
the current model-code key (align_test.require).
Results: output/v13/stufe1/SB/<point>/ ; log output/v13/_launch/stufe1d_queue.log (stdout) ; table docs/paper_2/agent_reports/v13/runs_v13.csv
after every finished point.
"""
from __future__ import annotations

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

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12.align_test import require  # noqa: E402

OUT = ROOT / "output" / "v13" / "stufe1"
DES = ROOT / "output" / "v13" / "_designs"
RUNS_CSV = ROOT / "docs" / "paper_2" / "agent_reports" / "v13" / "runs_v13.csv"
LOCK = threading.Lock()
SITE_SCEN = {"none": "S0", "hub": "S1", "source": "S3"}


def log(msg):
    with LOCK:
        print(f"[{datetime.now():%F %T}] {msg}", flush=True)


def point(part, hk, wp, t, site, suffix=""):
    rid = f"SB-{hk}-WP{wp:g}-T{t:g}-{site}{suffix}"
    f = DES / f"{rid}.yaml"
    assert f.exists(), f
    return {"part": part, "hk": hk, "wp": wp, "tes": t, "site": site, "run_id": rid, "design": str(f.relative_to(ROOT)),
            "scenario": f"SB-{SITE_SCEN[site]}-{hk}", "work": str((OUT / "SB" / rid).relative_to(ROOT))}


def sb_points():
    c1 = [point("C1", "HK0", wp, 146, "hub") for wp in (8, 0)]
    c3 = [point("C3", "HK2", 8, 146, "hub", "-cap42"), point("C3", "HK0", 8, 146, "hub", "-cap25")]
    c2 = [point("C2", f"HK2RL{rl}", wp, t, s) for rl in (40, 35) for wp, t, s in ((0, 0, "none"), (8, 0, "none"))]
    c2 += [point("C2", f"HK2RL{rl}", 8, 146, "source") for rl in (40, 35)]
    return c1 + c3 + c2


def runs_log():
    r = subprocess.run([sys.executable, "scripts/paper_2/v12/runs_log.py", "--out-base", "output/v13", "--csv", str(RUNS_CSV)],
                       cwd=ROOT, capture_output=True, text=True)
    log(f"runs_v13.csv: {(r.stdout.strip() or r.stderr.strip())[-200:]}")


def _done(work: Path) -> bool:
    p = work / "weg_ab.json"
    txt = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
    return "year_final" in txt and "finished" in txt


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
    """A month block whose SECOND pass was refused a licence has no result, its first pass sits in months/_first_pass:
    put it back so the retry goes straight to the second pass (same handling as stufe1c_queue)."""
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


def run_sb(p, cpus):
    work = ROOT / p["work"]
    if _done(work):
        log(f"SB {p['run_id']}: result exists, skipped")
        return
    work.mkdir(parents=True, exist_ok=True)
    f = work / "weg_ab.json"
    # C1 (HK0): full start first, binaries as fallback (as in Stufe 1c, HK0 full starts were accepted).
    # C3-HK0 as C1. C2 and C3-HK2: binaries directly. Every SB-HK2 full start of Stufe 1c was rejected (McCormick node T_lo of the month blocks vs the
    # year model, confirmed by the build-only probe) and that cause depends on the supply series only, which HK2-RL shares with HK2;
    # a rejected full start costs a full year solve (~4 h). Same start method as the HK2 reference points -> comparable.
    modes = ("full", "binaries") if (p["part"] == "C1" or (p["part"] == "C3" and p["hk"] == "HK0")) else ("binaries",)
    yo = work / "year.out"
    if yo.exists() and not _done(work) and "User MIP start did not produce" in yo.read_text(encoding="utf-8", errors="replace"):
        for n in ("year", "year.out", "seed_check.json"):
            if (work / n).exists():
                os.replace(work / n, work / f"rejected_full_start_interrupted_{n}")
        log(f"SB {p['run_id']}: full start was REJECTED in the interrupted year solve -> binaries only")
        modes = ("binaries",)
    rc = None
    for mode in modes:
        cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", p["scenario"], "--design", p["design"],
               "--work", p["work"], "--cap", "0.25", "--cpus", cpus, "--threads", "16", "--start-mode", mode]
        _restore_first_pass(work)
        for k in range(LIC_TRIES):
            log(f"SB {p['run_id']} ({p['part']}) start Weg AB (cap 0.25 MW, second pass on, start {mode})")
            t0 = time.time()
            with open(work / "driver.out", "a", encoding="utf-8") as fh:
                rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                                    env=dict(os.environ, PYTHONIOENCODING="utf-8", CALION_RUN_TAG="v13")).returncode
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
    log(f"SB {p['run_id']} done rc={rc} width {w} % {'imprecise (not repeated)' if (w is None or w > 0.10) else 'ok'} "
        f"start_R {(r.get('start_balance') or {}).get('status')} "
        f"second-pass months {[b['month'] for b in r.get('blocks', []) if b.get('second_pass')]}")
    runs_log()


SBQ: "queue.Queue" = queue.Queue()


def worker(cpus, lane):
    while True:
        try:
            p = SBQ.get_nowait()
        except queue.Empty:
            log(f"lane {lane}: queue empty -- slot {lane} idle")
            return
        run_sb(p, cpus)


def main():
    for _p in sb_points():
        SBQ.put(_p)
    log(f"stufe1d queue start, alignment key {require()}, {SBQ.qsize()} points: {[q['run_id'] for q in sb_points()]}")
    ts = [threading.Thread(target=worker, args=("0-15", "A")), threading.Thread(target=worker, args=("16-31", "B"))]
    for t in ts:
        t.start()
        time.sleep(20)          # lane B starts after A's driver has read the alignment key and begun its precompute
    for t in ts:
        t.join()
    log("stufe1d queue finished -- both slots idle")


if __name__ == "__main__":
    main()
