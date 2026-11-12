"""v12 Stufe 1 queue (author 2026-11-12, REPORT "Toleranzen festgeschrieben").

Lane A (slot A, CPUs 0-15): waits for the MM parameter test (output/v12/_mmparam/c2/wega.json); width <= 0.12 % after
2 h -> MIPFocus 3 for all MM points, else the config standard (MIPFocus 2). Then every MM point with Weg A
(scripts/paper_2/v12/mm_wega.py, 2.5 h total, two-stage start from C0 of the same HK stage; > 0.20 % = imprecise,
reported, not repeated). After MM it takes SB points if the SB gate is open.
Lane B (slot B, CPUs 16-31): waits for C1 (Weg AB, output/v12/_wegab/c1). SB gate = C1 width <= 0.10 % and R(t) of
the start ok. Open -> SB points with Weg AB (weg_ab.py, cap 0.25 MW = C1's cap). Closed -> SB stops, note written.
TES = 0 is site-independent (one run); WP 0 with the TES at the source is structurally zero (author 2026-11-09,
not solved). A point whose result file exists is not run again. State: output/v12/stufe1/queue_state.json.
"""
from __future__ import annotations

import json
import queue
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output" / "v12" / "stufe1"
DES = ROOT / "output" / "v12" / "_designs"
MM_TES, SB_TES = 14.0, 146.0
LOCK = threading.Lock()
STATE = {"started": datetime.now().strftime("%F %T"), "events": []}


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


def scen(net, hk, site):
    return f"{net}-{ {'none': 'S0', 'hub': 'S1', 'source': 'S3'}[site] }-{hk}".replace(" ", "")


def points(net):
    wp1, tes = (1.0, MM_TES) if net == "MM" else (8.0, SB_TES)
    pts = []
    for hk in ("HK0", "HK2"):   # within an HK stage the no-storage, no-HP point first (it is the C0 seed for MM)
        for wp, t, site in ((0.0, 0.0, "none"), (wp1, 0.0, "none"), (wp1, tes, "source"), (wp1, tes, "hub"),
                            (0.0, tes, "hub")):
            rid, f = design(net, hk, wp, t, site)
            pts.append({"net": net, "hk": hk, "run_id": rid, "design": str(f.relative_to(ROOT)),
                        "scenario": scen(net, hk, site), "work": str((OUT / net / rid).relative_to(ROOT))})
    return pts


def run_mm(p, cpus, mipfocus):
    work = ROOT / p["work"]
    if (work / "wega.json").exists():
        log(f"MM {p['run_id']}: result exists, skipped")
        return
    seed = ROOT / "output" / "v12" / "stufe1" / "MM" / f"MM-{p['hk']}-WP0-T0-none" / "year" / f"MM-{p['hk']}-WP0-T0-none" \
        / "full_solution_dump.json"
    if p["hk"] == "HK0" and not seed.exists():
        seed = ROOT / "output" / "v12" / "MM-S0-HK0-PIN0" / "full_solution_dump.json"     # v12 C0
    is_c0 = p["run_id"].endswith("WP0-T0-none")
    cmd = [sys.executable, "scripts/paper_2/v12/mm_wega.py", "--scenario", p["scenario"], "--design", p["design"],
           "--work", p["work"], "--cpus", cpus, "--threads", "16", "--mipfocus", str(mipfocus),
           "--total-limit", "9000"]
    if seed.exists() and not (is_c0 and p["hk"] != "HK0"):
        cmd += ["--seed", str(seed.relative_to(ROOT))]
    log(f"MM {p['run_id']} start ({p['scenario']}, seed={'yes' if '--seed' in cmd else 'no'}, MIPFocus {mipfocus})")
    work.mkdir(parents=True, exist_ok=True)
    with open(work / "driver.out", "w", encoding="utf-8") as fh:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}).returncode
    r = json.loads((work / "wega.json").read_text(encoding="utf-8")) if (work / "wega.json").exists() else {}
    log(f"MM {p['run_id']} done rc={rc} final={r.get('year_final')} imprecise={r.get('imprecise')} "
        f"validation={r.get('validation_status')}")


def run_sb(p, cpus):
    work = ROOT / p["work"]
    if (work / "weg_ab.json").exists() and "year_final" in (work / "weg_ab.json").read_text(encoding="utf-8"):
        log(f"SB {p['run_id']}: result exists, skipped")
        return
    cmd = [sys.executable, "scripts/paper_2/v12/weg_ab.py", "--scenario", p["scenario"], "--design", p["design"],
           "--work", p["work"], "--cap", "0.25", "--cpus", cpus, "--threads", "16"]
    log(f"SB {p['run_id']} start ({p['scenario']}, Weg AB, cap 0.25 MW)")
    work.mkdir(parents=True, exist_ok=True)
    with open(work / "driver.out", "w", encoding="utf-8") as fh:
        rc = subprocess.run(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT,
                            env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}).returncode
    r = json.loads((work / "weg_ab.json").read_text(encoding="utf-8")) if (work / "weg_ab.json").exists() else {}
    log(f"SB {p['run_id']} done rc={rc} final={r.get('year_final')} start_R={r.get('start_balance', {}).get('status')}")


def wait_for(path, key=None, poll=120):
    while True:
        if path.exists():
            t = path.read_text(encoding="utf-8", errors="replace")
            if key is None or key in t:
                return t
        time.sleep(poll)


def c1_gate():
    """C1 (Weg AB, started before the year_final parser): width from Gurobi's final line, R(t) from weg_ab.json."""
    w = ROOT / "output" / "v12" / "_wegab" / "c1"
    r = json.loads(wait_for(w / "weg_ab.json", key="year_total"))
    end = re.findall(r"Best objective ([\d.e+\-]+), best bound ([\d.e+\-]+)",
                     (w / "year.out").read_text(encoding="utf-8", errors="replace"))
    if not end:
        return False, {"reason": "no final Gurobi line in C1 year.out"}
    inc, bd = map(float, end[-1])
    width = 100 * (inc - bd) / inc
    r_ok = r.get("start_balance", {}).get("status") == "ok"
    return (width <= 0.10 and r_ok), {"incumbent": inc, "bound": bd, "width_pct": width, "start_R": r_ok}


SBQ: "queue.Queue" = queue.Queue()
SB_GATE = threading.Event()
SB_DECIDED = threading.Event()


def lane_a():
    t = wait_for(ROOT / "output" / "v12" / "_mmparam" / "c2" / "wega.json", key="finished")
    w = (json.loads(t).get("year_final") or {}).get("width_pct")
    mipfocus = 3 if (w is not None and w <= 0.12) else 2
    log(f"lane A: MM parameter test width {w} % -> MIPFocus {mipfocus} for all MM points "
        f"({'test parameters' if mipfocus == 3 else 'config standard'})")
    STATE["mm_mipfocus"] = mipfocus
    for p in points("MM"):
        if p["run_id"].endswith("-WP0-T" + f"{MM_TES:g}" + "-source"):
            continue
        run_mm(p, "0-15", mipfocus)
    log("lane A: MM Stufe 1 finished")
    SB_DECIDED.wait()
    _sb_worker("0-15", "A")


def _sb_worker(cpus, lane):
    if not SB_GATE.is_set():
        return
    while True:
        try:
            p = SBQ.get_nowait()
        except queue.Empty:
            log(f"lane {lane}: SB queue empty")
            return
        run_sb(p, cpus)


def lane_b():
    ok, info = c1_gate()
    STATE["c1_gate"] = info
    if ok:
        log(f"lane B: C1 gate OPEN {info} -> SB Stufe 1 with Weg AB")
        for p in points("SB"):
            if p["run_id"] == "SB-HK0-WP8-T146-source":
                log("SB SB-HK0-WP8-T146-source = C1 (same design, Weg AB, same config): result taken from "
                    "output/v12/_wegab/c1, not re-run")
                continue
            if p["run_id"].endswith("-WP0-T146-source"):
                continue
            SBQ.put(p)
        SB_GATE.set()
    else:
        log(f"lane B: C1 gate CLOSED {info} -> Stadtbach STOPS, MM continues")
    SB_DECIDED.set()
    _sb_worker("16-31", "B")


def main():
    for net in ("MM", "SB"):
        for p in points(net):
            pass          # writes the design files up front (visible before any run)
    ta, tb = threading.Thread(target=lane_a), threading.Thread(target=lane_b)
    ta.start(); tb.start(); ta.join(); tb.join()
    log("queue finished")


if __name__ == "__main__":
    main()
