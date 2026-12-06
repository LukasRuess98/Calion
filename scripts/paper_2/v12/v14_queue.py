"""v14 Teil B queue (author order 2026-12-06 "Datenfix, Modellfix, Neurechnung", tag p2-v14-freeze, CALION_RUN_TAG=v14).

Stadtbach only; Memmingen (B6) is added after the author released the Memmingen data (A6) -- no MM run before.
Order (author): B1 -> B2 -> B3 -> B4 -> B5.
  B1  SB HK0 and HK2:      WP0-T0, WP8-T0
  B2  SB HK2:              WP8-T146-hub, WP8-T146-source, WP0-T146-hub
  B3  SB HK0:              the same three
  B4  SB HK2RL40, HK2RL35: WP0-T0, WP8-T0
  B5  SB HK2RL35:          WP8-T146 at the better site of B2 (lower total cost; the intervals [bound, incumbent] decide, if they overlap the
                           lower mid point decides and the log says so)
WP0 with the store at the source stays analytical (not solved). Not computed any more: hub without connection limit, RL40 storage point.
Every storage point has the uniform connection power of the network (A5: SB 50 MW), stated in its design file (scripts/paper_2/v14_designs.py).

Method unchanged from Stufe 1c/1d: Weg AB (month sequence -> complete start -> full year), second pass for weak months, cap 0.25 MW,
tolerance SB 0.10 % (above = `imprecise`, NOT repeated). Start mode: HK0 points with a store or an HP "full" with fallback "binaries" when
Gurobi rejects the stitched start; HK2 and HK2-RL "binaries" directly (every SB-HK2 full start was rejected in Stufe 1c/1d; the cause is the
supply series, which HK2-RL shares). Two lanes (CPUs 0-15 and 16-31, 16 threads each, the two-run rule has no exception); a lane that runs
dry takes the next point. A Gurobi licence refusal is waited out and the same point retried (15 min, 8 tries). Every driver refuses to start
without a passed alignment test for the current model-code key (align_test.require).
Results: output/v14/stufe1/SB/<point>/ ; log output/v14/_launch/stufe1d_queue.log (stdout) ; table docs/paper_2/agent_reports/v14/runs_v14.csv.
Release stages (author, 2026-12-06): `--release no-wp` takes only the points WITHOUT a heat pump and without a store (WP0-T0 of HK0, HK2,
HK2RL40, HK2RL35; they do not depend on WRG1Q_MW) and no B5; the WP points stay locked until the unit of WRG1Q_MW is clarified.
`--release stage2` (author, 2026-12-06, after the no-wp points): WP0-T146-hub of HK2 and HK0 first (50 MW connection, no heat pump), then B1 to B3
with WP8 UNDER RESERVATION (unit of WRG1Q_MW unconfirmed: runs_log.py marks every heat-pump point wrg_unit_unconfirmed = yes in runs_v14.csv until
the author's answer is stored), then B4 WP8 (author, later the same day): RL35-WP8-T0 BEFORE B5 (it is the last point of the shared queue, so the
lane that would otherwise wait for B2 takes it), B5 at the better site of B2, RL40-WP8-T0 AFTER B5 (POSTQ). Started with
`--after-log <log of the no-wp queue>`: each lane waits until the same lane of that queue has logged "queue empty", so no lane idles and
never more than two computations run (two-run rule).
`--release all` (default) is the full order. Memmingen is not in this queue at all.
Stop rule (order): if another data or model error that changes results turns up, finish the running points, start nothing new (touch
output/v14/_launch/STOP -- the lanes check it before every new point) and report.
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

OUT = ROOT / "output" / "v14" / "stufe1"
DES = ROOT / "output" / "v14" / "_designs"
RUNS_CSV = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "runs_v14.csv"
STOP = ROOT / "output" / "v14" / "_launch" / "STOP"
LOCK = threading.Lock()
SITE_SCEN = {"none": "S0", "hub": "S1", "source": "S3"}


def log(msg):
    with LOCK:
        print(f"[{datetime.now():%F %T}] {msg}", flush=True)


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:                                   # outside the repo (tests)
        return str(path)


def point(part, hk, wp, t, site, suffix=""):
    rid = f"SB-{hk}-WP{wp:g}-T{t:g}-{site}{suffix}"
    f = DES / f"{rid}.yaml"
    assert f.exists(), f
    return {"part": part, "hk": hk, "wp": wp, "tes": t, "site": site, "run_id": rid, "design": _rel(f),
            "scenario": f"SB-{SITE_SCEN[site]}-{hk}", "work": _rel(OUT / "SB" / rid)}


def sb_points():
    """B1 .. B4 in the order of the order; B5 is resolved when it is taken (it needs the B2 result for its site)."""
    p = [point("B1", hk, wp, 0, "none") for hk in ("HK0", "HK2") for wp in (0, 8)]
    p += [point("B2", "HK2", 8, 146, "hub"), point("B2", "HK2", 8, 146, "source"), point("B2", "HK2", 0, 146, "hub")]
    p += [point("B3", "HK0", 8, 146, "hub"), point("B3", "HK0", 8, 146, "source"), point("B3", "HK0", 0, 146, "hub")]
    p += [point("B4", f"HK2RL{rl}", wp, 0, "none") for rl in (40, 35) for wp in (0, 8)]
    return p


STAGE2 = ["SB-HK2-WP0-T146-hub", "SB-HK0-WP0-T146-hub",                                   # no heat pump, 50 MW connection
          "SB-HK0-WP8-T0-none", "SB-HK2-WP8-T0-none",                                      # B1 (WP8, under reservation)
          "SB-HK2-WP8-T146-hub", "SB-HK2-WP8-T146-source",                                 # B2
          "SB-HK0-WP8-T146-hub", "SB-HK0-WP8-T146-source",                                 # B3
          "SB-HK2RL35-WP8-T0-none"]                                                        # B4 WP8, before B5 (the reference of B5's storage value)
STAGE2_POST = ["SB-HK2RL40-WP8-T0-none"]                                                   # B4 WP8, after B5


def released(points, release: str):
    """Author release stage: 'no-wp' = only WP0-T0 (no heat pump, no store); 'stage2' = WP0-T146-hub, then B1 to B3 with WP8, then
    RL35-WP8-T0 (B5 follows after B2, RL40-WP8-T0 after B5, see released_post); 'all' = every point of the order."""
    if release == "all":
        return list(points)
    if release == "no-wp":
        return [q for q in points if q["wp"] == 0 and q["tes"] == 0]
    if release == "stage2":
        by = {q["run_id"]: q for q in points}
        return [by[r] for r in STAGE2]
    raise ValueError(f"unknown release stage {release!r}")


def released_post(points, release: str):
    """Points that run only AFTER B5 has been taken (author order: RL40-WP8-T0 after B5)."""
    by = {q["run_id"]: q for q in points}
    return [by[r] for r in STAGE2_POST] if release == "stage2" else []


def _interval(rid: str):
    j = json.loads((OUT / "SB" / rid / "weg_ab.json").read_text(encoding="utf-8"))["year_final"]
    return float(j["bound_EUR"]), float(j["incumbent_EUR"])


def better_site_b2():
    """Better site of HK2 WP8-T146 (lower total cost). Returns (site, how). Waits for both B2 points to be finished."""
    ids = {s: f"SB-HK2-WP8-T146-{s}" for s in ("hub", "source")}
    if not all(_done(OUT / "SB" / r) for r in ids.values()):
        return None, "B2 not finished"
    (lh, uh), (ls, us) = _interval(ids["hub"]), _interval(ids["source"])
    if us < lh:
        return "source", "intervals separated (source lower cost)"
    if uh < ls:
        return "hub", "intervals separated (hub lower cost)"
    site = "source" if (ls + us) < (lh + uh) else "hub"
    return site, f"INTERVALS OVERLAP (hub [{lh:.0f}, {uh:.0f}] EUR, source [{ls:.0f}, {us:.0f}] EUR): lower mid point -> {site}"


def b5_point():
    site, how = better_site_b2()
    if site is None:
        return None
    log(f"B5 site = {site}: {how}")
    import scripts.paper_2.v14_designs as vd
    vd.write(rl35_site=site, out=DES)                         # writes (or rewrites identically) the design files of the queue
    return point("B5", "HK2RL35", 8, 146, site)


def runs_log():
    r = subprocess.run([sys.executable, "scripts/paper_2/v12/runs_log.py", "--out-base", "output/v14", "--csv", str(RUNS_CSV)],
                       cwd=ROOT, capture_output=True, text=True)
    log(f"runs_v14.csv: {(r.stdout.strip() or r.stderr.strip())[-200:]}")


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
    # HK0: full start first, binaries as fallback (as in Stufe 1c, HK0 full starts were accepted). HK2 and HK2-RL: binaries directly. Every SB-HK2 full start of Stufe 1c was rejected (McCormick node T_lo of the month blocks vs the
    # year model, confirmed by the build-only probe) and that cause depends on the supply series only, which HK2-RL shares with HK2;
    # a rejected full start costs a full year solve (~4 h). Same start method as the HK2 reference points -> comparable.
    modes = ("full", "binaries") if p["hk"] == "HK0" else ("binaries",)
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
                                    env=dict(os.environ, PYTHONIOENCODING="utf-8", CALION_RUN_TAG="v14")).returncode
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
POSTQ: "queue.Queue" = queue.Queue()          # points that run after B5 has been taken


B5_LOCK = threading.Lock()
B5_STATE = {"taken": False}


def wait_for_old_lane(lane, old_log: Path, poll_s: int = 30) -> bool:
    """Block until the same lane of the earlier queue has finished its last point (its log says so). False if STOP appeared."""
    pats = (f"lane {lane}: queue empty", f"lane {lane}: STOP file present", "v14 queue finished")
    log(f"lane {lane}: waits for lane {lane} of the earlier queue ({_rel(old_log)})")
    while True:
        if STOP.exists():
            log(f"lane {lane}: STOP file present while waiting -- nothing started")
            return False
        txt = old_log.read_text(encoding="utf-8", errors="replace") if old_log.exists() else ""
        if any(p in txt for p in pats):
            log(f"lane {lane}: the earlier queue released lane {lane}")
            return True
        time.sleep(poll_s)


RUN_LOCK = threading.Lock()
ACTIVE: set = set()                    # lanes that are running a point right now
B5_POLL_S = 300


def take_b5(lane):
    """B5 is the last point and needs both B2 points finished (its site is the better one of B2). If B2 is still running in the other lane this
    lane WAITS (it does not give its slot up); it gives up only when no other lane is running anything, or on STOP."""
    while True:
        with B5_LOCK:
            if B5_STATE["taken"]:
                return None
            p = b5_point()
            if p is not None:
                B5_STATE["taken"] = True
                return p
        with RUN_LOCK:
            others = bool(ACTIVE - {lane})
        if STOP.exists() or not others:
            return None
        log(f"lane {lane}: B5 waits for B2 (the other lane is still running)")
        time.sleep(B5_POLL_S)


def worker(cpus, lane, after_log: Path | None = None):
    if after_log is not None and not wait_for_old_lane(lane, after_log):
        return
    while True:
        if STOP.exists():
            log(f"lane {lane}: STOP file present -- nothing new is started, slot {lane} idle after the running point")
            return
        try:
            p = SBQ.get_nowait()
        except queue.Empty:
            p = take_b5(lane)
            if p is None:                                      # B5 is taken (by this or the other lane) -> the points that follow B5
                try:
                    p = POSTQ.get_nowait()
                    log(f"lane {lane}: B5 is taken, takes {p['run_id']} (after B5)")
                except queue.Empty:
                    log(f"lane {lane}: queue empty -- slot {lane} idle")
                    return
        with RUN_LOCK:
            ACTIVE.add(lane)
        try:
            run_sb(p, cpus)
        finally:
            with RUN_LOCK:
                ACTIVE.discard(lane)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", choices=["no-wp", "stage2", "all"], default="all")
    ap.add_argument("--after-log", type=Path, help="log of the earlier queue; each lane starts when the same lane there has run dry")
    a = ap.parse_args()
    B5_STATE["taken"] = a.release not in ("all", "stage2")      # B5 is a WP point: not released with 'no-wp'
    pts = released(sb_points(), a.release)
    for _p in pts:
        SBQ.put(_p)
    post = released_post(sb_points(), a.release)
    for _p in post:
        POSTQ.put(_p)
    (ROOT / "output" / "v14" / "_launch").mkdir(parents=True, exist_ok=True)
    log(f"v14 queue start (release {a.release}), alignment key {require()}, {SBQ.qsize()} points"
        f"{' (+ B5 after B2)' if a.release in ('all', 'stage2') else ''}: {[q['run_id'] for q in pts]}"
        f"{' + after B5: ' + str([q['run_id'] for q in post]) if post else ''}")
    ts = [threading.Thread(target=worker, args=("0-15", "A", a.after_log)), threading.Thread(target=worker, args=("16-31", "B", a.after_log))]
    for t in ts:
        t.start()
        time.sleep(20)          # lane B starts after A's driver has read the alignment key and begun its precompute
    for t in ts:
        t.join()
    log("v14 queue finished -- both slots idle")


if __name__ == "__main__":
    main()
