"""v12 Stufe 1 queue (author 2026-11-12, REPORT "Toleranzen festgeschrieben" + follow-up of the same evening).

MM (lane A, slot A, CPUs 0-15), 10 points: per HK stage WP0-T0, WP1-T0, WP1-T14-source, WP1-T14-hub, WP0-T14-hub
(WP0-T14-source dropped again by the author 2026-11-12: analytic corner in v12_eval.py).
Method Weg A (mm_wega.py, two-stage start from C0 of the same HK stage, MIPFocus from the parameter test).
Decision rule after the 1st MM point (HK0-WP0-T0): width <= 0.20 % -> as planned (2.5 h total);
  > 0.20 % -> from the next point 4 h total; if the 2nd point is also > 0.20 % -> MM switches to Weg AB (weg_ab.py,
  monthly sequence as start; cap = actual annual peak of the Weg-A run of the same design, see _wega_peak).
Points computed before a switch are not repeated: they stay imprecise and are re-solved ONCE at the end with the then
current method, if slot time is left.
SB (lane B, slot B, CPUs 16-31): gate = C1 width <= 0.10 % and R(t) of its start ok; closed -> Stadtbach stops.
Order: the four HK0 corners at the hub (WP0-T0, WP8-T0, WP8-T146-hub, WP0-T146-hub), then the rest. HK0-WP8-T146-source
= C1 (not re-run). A start Gurobi rejects is re-solved once with the stitched binaries only (--start-mode binaries).
When MM is through and the gate is open, lane A takes SB points from the same queue.
A point whose result exists is skipped; a point whose driver is still running (queue restart) is waited for.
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

import psutil
import yaml

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output" / "v12" / "stufe1"
DES = ROOT / "output" / "v12" / "_designs"
MM_TES, SB_TES = 14.0, 146.0
MM_CAP = {True: 0.0754, False: 0.0103}   # Weg AB cap for MM: with / without HP (C2 peak 0.07535, PIN0 peak 0.01023 MW)
LOCK = threading.Lock()
STATE = {"started": datetime.now().strftime("%F %T"), "events": [], "mm_method": "wega", "mm_total_limit_s": 9000,
         "mm_mipfocus": 2, "mm_results": {}, "sb_results": {}}


def log(msg):
    line = f"[{datetime.now():%F %T}] {msg}"
    print(line, flush=True)
    with LOCK:
        STATE["events"].append(line)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "queue_state.json").write_text(json.dumps(STATE, indent=1, default=str), encoding="utf-8")


def design(net, hk, wp, tes, site):
    rid = f"{net}-{hk}-WP{wp:g}-T{tes:g}-{site}"
    f = DES / f"{rid}.yaml"
    if not f.exists():
        f.write_text(yaml.safe_dump({"run_id": rid, "hp_mw": float(wp), "ek_mw": 0.0, "tes_mwh": float(tes),
                                     "tes_site": site, "note": f"v12 Stufe 1 {net} {hk} WP {wp:g} MW, TES {tes:g} MWh "
                                     f"({site})"}, sort_keys=False), encoding="utf-8")
    return rid, f


def point(net, hk, wp, t, site):
    rid, f = design(net, hk, wp, t, site)
    sc = {"none": "S0", "hub": "S1", "source": "S3"}[site]
    return {"net": net, "hk": hk, "wp": wp, "run_id": rid, "design": str(f.relative_to(ROOT)),
            "scenario": f"{net}-{sc}-{hk}", "work": str((OUT / net / rid).relative_to(ROOT))}


def mm_points():
    return [point("MM", hk, wp, t, s) for hk in ("HK0", "HK2")
            for wp, t, s in ((0, 0, "none"), (1, 0, "none"), (1, MM_TES, "source"), (1, MM_TES, "hub"),
                             (0, MM_TES, "hub"))]
# WP0 with the TES at the source (MM and SB) is NOT solved (author 2026-11-12, second instruction): not chargeable
# without an HP, operating benefit exactly 0 -> v12_eval.py sets the corner analytically to TAC(0,0) + TES annuity.


def sb_points():
    corners = [point("SB", "HK0", wp, t, s) for wp, t, s in ((0, 0, "none"), (8, 0, "none"), (8, SB_TES, "hub"),
                                                           (0, SB_TES, "hub"))]
    rest = [point("SB", "HK0", 8, SB_TES, "source")] + [
        point("SB", "HK2", wp, t, s) for wp, t, s in ((0, 0, "none"), (8, 0, "none"), (8, SB_TES, "source"),
                                                      (8, SB_TES, "hub"), (0, SB_TES, "hub"))]
    return corners + rest


def _running(work):
    w = str(Path(work).relative_to(ROOT) if Path(work).is_absolute() else work).replace("\\", "/")
    for p in psutil.process_iter(["name"]):
        if (p.info.get("name") or "").lower() != "python.exe":
            continue
        try:
            cl = " ".join(p.cmdline() or []).replace("\\", "/")
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if ("mm_wega.py" in cl or "weg_ab.py" in cl) and w in cl:
            return True
    return False


def _wait_file(f, key, poll=120):
    while not (f.exists() and key in f.read_text(encoding="utf-8", errors="replace")):
        time.sleep(poll)


def _env(p):
    return dict(os.environ, PYTHONIOENCODING="utf-8")


def _wega_peak(p):
    """Actual annual peak of the Weg-A run of the SAME design (author 2026-11-12: MM Weg AB cap). Fallback, logged:
    the same design (WP/TES/site) in the other HK stage; else None (caller logs and uses the C2/PIN0 reference)."""
    import csv
    other = "HK2" if p["hk"] == "HK0" else "HK0"
    for rid, why in ((p["run_id"], "same design"), (p["run_id"].replace(p["hk"], other, 1), f"same design, {other}")):
        f = OUT / "MM" / rid / "year" / rid / "economics.csv"
        if f.exists():
            row = next(csv.DictReader(open(f, encoding="utf-8")))
            return float(row["peak_import_MW"]), f"{why}: {f.relative_to(ROOT)}"
    return None, "no Weg-A run of this design"


def _width_mm(work):
    f = work / "wega.json"
    if f.exists():
        r = json.loads(f.read_text(encoding="utf-8"))
        return (r.get("year_final") or {}).get("width_pct"), r
    f = work / "weg_ab.json"
    if f.exists():
        r = json.loads(f.read_text(encoding="utf-8"))
        return (r.get("year_final") or {}).get("width_pct"), r
    return None, {}


def run_mm(p, cpus, suffix=""):
    work = ROOT / (p["work"] + suffix)
    if _running(work):
        log(f"MM {p['run_id']}{suffix}: driver still running (queue restart) -> waiting for its result")
        _wait_file(work / ("weg_ab.json" if (work / "months").exists() else "wega.json"), "finished")
    done = (work / "wega.json").exists() or ((work / "weg_ab.json").exists()
                                             and "year_final" in (work / "weg_ab.json").read_text(encoding="utf-8"))
    if not done:
        work.mkdir(parents=True, exist_ok=True)
        if STATE["mm_method"] == "wegab":
            peak, src = _wega_peak(p)
            cap = (float(f"{peak + 0.00005:.4f}") if peak is not None else MM_CAP[p["wp"] > 0])
            log(f"MM {p['run_id']}: Weg AB cap {cap} MW ({src if peak is not None else src + ' -> reference value'})")
            cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", p["scenario"], "--design",
                   p["design"], "--work", str(work.relative_to(ROOT)), "--cap", str(cap),
                   "--cpus", cpus, "--threads", "16"]
        else:
            seed = OUT / "MM" / f"MM-{p['hk']}-WP0-T0-none" / "year" / f"MM-{p['hk']}-WP0-T0-none" / \
                "full_solution_dump.json"
            if p["hk"] == "HK0" and not seed.exists():
                seed = ROOT / "output" / "v12" / "MM-S0-HK0-PIN0" / "full_solution_dump.json"    # v12 C0
            is_c0 = p["run_id"].endswith("WP0-T0-none")
            cmd = [sys.executable, "scripts/paper_2/v12/mm_wega.py", "--scenario", p["scenario"], "--design",
                   p["design"], "--work", str(work.relative_to(ROOT)), "--cpus", cpus, "--threads", "16",
                   "--mipfocus", str(STATE["mm_mipfocus"]), "--total-limit", str(STATE["mm_total_limit_s"])]
            if seed.exists() and not (is_c0 and p["hk"] != "HK0"):
                cmd += ["--seed", str(seed.relative_to(ROOT))]
        log(f"MM {p['run_id']}{suffix} start ({p['scenario']}, method {STATE['mm_method']}, "
            f"total limit {STATE['mm_total_limit_s']} s, MIPFocus {STATE['mm_mipfocus']})")
        with open(work / "driver.out", "a", encoding="utf-8") as fh:
            rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, env=_env(p)).returncode
        log(f"MM {p['run_id']}{suffix} driver rc={rc}")
    w, r = _width_mm(work)
    imprecise = w is None or w > 0.20
    STATE["mm_results"][p["run_id"] + suffix] = {"width_pct": w, "imprecise": imprecise,
                                                 "method": "wegab" if (work / "months").exists() else "wega",
                                                 "validation": r.get("validation_status"),
                                                 "final": r.get("year_final")}
    log(f"MM {p['run_id']}{suffix} done: width {w} % imprecise={imprecise}")
    return imprecise


def run_sb(p, cpus):
    work = ROOT / p["work"]
    if _running(work):
        log(f"SB {p['run_id']}: driver still running -> waiting")
        _wait_file(work / "weg_ab.json", "finished")
    f = work / "weg_ab.json"
    if not (f.exists() and "year_final" in f.read_text(encoding="utf-8")):
        work.mkdir(parents=True, exist_ok=True)
        for mode in ("full", "binaries"):
            cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", p["scenario"], "--design",
                   p["design"], "--work", p["work"], "--cap", "0.25", "--cpus", cpus, "--threads", "16",
                   "--start-mode", mode]
            log(f"SB {p['run_id']} start ({p['scenario']}, Weg AB, cap 0.25 MW, start {mode})")
            with open(work / "driver.out", "a", encoding="utf-8") as fh:
                rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT, env=_env(p)).returncode
            r = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            if mode == "full" and r.get("start_rejected"):
                tag = "rejected_full_start"
                for n in ("year", "year.out", "weg_ab.json", "seed_check.json"):
                    if (work / n).exists():
                        shutil.move(str(work / n), str(work / f"{tag}_{n}"))
                log(f"SB {p['run_id']}: full start REJECTED (rc={rc}) -> moved aside ({tag}_*), re-solve with "
                    f"binaries only")
                continue
            break
    r = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    w = (r.get("year_final") or {}).get("width_pct")
    STATE["sb_results"][p["run_id"]] = {"width_pct": w, "start_R": (r.get("start_balance") or {}).get("status"),
                                        "start_rejected": r.get("start_rejected"), "final": r.get("year_final")}
    log(f"SB {p['run_id']} done: width {w} % start_R={STATE['sb_results'][p['run_id']]['start_R']}")


C1_COMMIT = "74667bc"
MODEL_PATHS = ["calion/models", "configs/paper_2", "scripts/paper_2/scenario_runner.py"]


def freeze():
    """Author 2026-11-12: when C1 passes and the SB points start, tag the code p2-v12-stufe1; C1 counts as point
    SB-HK0-WP8-T146-source only if no model-build file changed between C1's commit and the tag (git diff --stat)."""
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)
    head = git("rev-parse", "--short", "HEAD").stdout.strip()
    dirty = git("status", "--porcelain", "--", *MODEL_PATHS).stdout.strip()
    t = git("tag", "p2-v12-stufe1", "HEAD")
    stat = git("diff", "--stat", C1_COMMIT, "p2-v12-stufe1", "--", *MODEL_PATHS).stdout.strip()
    STATE["freeze"] = {"tag": "p2-v12-stufe1", "head": head, "tag_rc": t.returncode, "tag_err": t.stderr.strip(),
                       "uncommitted_model_changes": dirty, "diff_stat_c1_to_tag": stat or "(empty)",
                       "c1_counts_as_point": not stat and not dirty}
    (OUT / "freeze.json").write_text(json.dumps(STATE["freeze"], indent=1), encoding="utf-8")
    log(f"FREEZE: tag p2-v12-stufe1 on {head} (rc {t.returncode}); git diff --stat {C1_COMMIT}..tag model paths: "
        f"{stat or '(empty)'}; C1 counts as SB-HK0-WP8-T146-source: {STATE['freeze']['c1_counts_as_point']}")


def c1_gate():
    w = ROOT / "output" / "v12" / "_wegab" / "c1"
    _wait_file(w / "weg_ab.json", "year_total")
    r = json.loads((w / "weg_ab.json").read_text(encoding="utf-8"))
    end = re.findall(r"Best objective ([\d.e+\-]+), best bound ([\d.e+\-]+)",
                     (w / "year.out").read_text(encoding="utf-8", errors="replace"))
    if not end:
        return False, {"reason": "no final Gurobi line in C1 year.out"}
    inc, bd = map(float, end[-1])
    width = 100 * (inc - bd) / inc
    r_ok = (r.get("start_balance") or {}).get("status") == "ok"
    return (width <= 0.10 and r_ok), {"incumbent": inc, "bound": bd, "width_pct": width, "start_R_ok": r_ok}


SBQ: "queue.Queue" = queue.Queue()
SB_GATE = threading.Event()
SB_DECIDED = threading.Event()
C1_RERUN: list = []


def _sb_worker(cpus, lane):
    while SB_GATE.is_set():
        try:
            p = SBQ.get_nowait()
        except queue.Empty:
            log(f"lane {lane}: SB queue empty")
            return
        run_sb(p, cpus)


def lane_a():
    mf = ROOT / "output" / "v12" / "_mmparam" / "c2" / "wega.json"
    _wait_file(mf, "finished")
    w = (json.loads(mf.read_text(encoding="utf-8")).get("year_final") or {}).get("width_pct")
    STATE["mm_mipfocus"] = 3 if (w is not None and w <= 0.12) else 2
    log(f"lane A: parameter test width {w} % -> MIPFocus {STATE['mm_mipfocus']}")
    pts, n_done, imprecise_pts = mm_points(), 0, []
    for p in pts:
        imp = run_mm(p, "0-15")
        n_done += 1
        if imp:
            imprecise_pts.append(p)
        if n_done == 1 and imp and STATE["mm_total_limit_s"] < 14400:
            STATE["mm_total_limit_s"] = 14400
            log("rule: 1st MM point > 0.20 % -> 4 h total limit from the next point")
        elif n_done == 2 and imp and STATE["mm_total_limit_s"] == 14400 and STATE["mm_method"] == "wega" \
                and len(imprecise_pts) == 2:
            STATE["mm_method"] = "wegab"
            log("rule: 2nd MM point also > 0.20 % -> MM switches to Weg AB (monthly sequence as start)")
    log(f"lane A: MM Stufe 1 through ({len(imprecise_pts)} imprecise)")
    SB_DECIDED.wait()
    _sb_worker("0-15", "A")
    for p in imprecise_pts:       # once, with the then-current method, only if slot time is left (queue otherwise idle)
        log(f"lane A: re-solve imprecise {p['run_id']} once with method {STATE['mm_method']}")
        run_mm(p, "0-15", suffix=f"_rerun_{STATE['mm_method']}")
    log("lane A: finished")


def lane_b():
    ok, info = c1_gate()
    STATE["c1_gate"] = info
    if ok:
        log(f"lane B: C1 gate OPEN {info} -> SB Stufe 1 with Weg AB")
        freeze()
        for p in sb_points():
            if p["run_id"] == "SB-HK0-WP8-T146-source":
                if STATE["freeze"]["c1_counts_as_point"]:
                    log("SB SB-HK0-WP8-T146-source = C1 (no model-build change C1 -> tag): taken from "
                        "output/v12/_wegab/c1, not re-run")
                    continue
                log("SB SB-HK0-WP8-T146-source: model-build files changed C1 -> tag -> re-solved at the END")
                C1_RERUN.append(p)
                continue
            SBQ.put(p)
        for p in C1_RERUN:
            SBQ.put(p)
        SB_GATE.set()
    else:
        log(f"lane B: C1 gate CLOSED {info} -> Stadtbach STOPS, MM continues")
    SB_DECIDED.set()
    _sb_worker("16-31", "B")
    log("lane B: finished")


def main():
    mm_points(); sb_points()          # design files exist before any run
    ta, tb = threading.Thread(target=lane_a), threading.Thread(target=lane_b)
    ta.start(); tb.start(); ta.join(); tb.join()
    log("queue finished")


if __name__ == "__main__":
    main()
