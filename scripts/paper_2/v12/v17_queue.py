"""v17 queue (author order 2026-12-22 "Speichergroesse und Kausalitaet des Engpasses", Teil A and Teil B; started as `v14_queue.py --release stage10`).

The points are fixed designs of the EXISTING mechanism (scripts/paper_2/v17_designs.py writes them to output/v17/_designs); Teil B uses the three
feeder-widened scenarios `-FL` of configs/paper_2/scenarios.yaml. Method as the base points: DHN-A (SB) Weg AB (weg_ab.py via v14_queue.run_sb, cap 0.25 MW,
tolerance 0.10 %), DHN-B (MM) hub Weg A (mm_wega.py via v14_queue.run_mm, seed = WP0-T0 point of the same heat curve, tolerance 0.20 %), the same
solver settings, CALION_RUN_TAG=v14, discharge mode default (preheat, no environment). A result lands in output/v14/stufe1/{SB,MM}/<run id>/ and in runs_v14.csv
(like every point of v14/v15), so the base points and the new points are in ONE table.

Order of the order (priority list of A1, Teil B first in lane A, DHN-B first in lane B, then every free lane takes the next open point by priority, long runs first):
  rank 0  Teil B (lane A first):   B1 SB-HK0-WP0-T0-none-FL, B2 SB-HK2-WP0-T0-none-FL, B4 SB-HK2-WP8-T0-none-FL      (B3 dropped by the author, v17.2)
  rank 1  A1 priority 1  DHN-B:    hub 2.7 / 5.4 / 26.8 MWh (2 / 4 / 20 h), measured (HK0) and lowered supply (HK2)
  rank 2  A1 priority 2  DHN-A lowered supply (HK2): 292 / 73 / 585 MWh (4 / 1 / 8 h)
  rank 3  after priority 2: B5 (hub 146 MWh, WP0, lowered supply, lines widened), A2 (8 h with 100 MW, 1 h with 25 MW)
  rank 4  A1 priority 3  DHN-A measured (HK0):       292 MWh only   (v17.2: 73 and 585 MWh dropped)
  rank 5  A1 priority 4  DHN-A 35 degC return (HK2RL35): 292 MWh only (v17.2: 585 MWh dropped; A3 dropped)
Adaptive rule (order): per DHN-A stage the 4 h point runs first; if S_T(4 h) is resolved SMALLER than S_T(2 h) (= base point 146 MWh), i.e. the TAC interval of the
4 h point lies entirely above that of the base point (LB_TAC(292) > UB_TAC(146)), the 8 h point of that stage is dropped. The decision is logged with the numbers.
DHN-B: the 20 h point always runs (the rule names "8 h", the DHN-B ladder has no 8 h point; it costs 2.4 h).
START CHECK as in every queue of v14: every point is built without a solve before anything is computed; a point that does not build is marked and skipped.
Gate: the points of Teil A (A1, A2, A3) are taken only when output/v14/_launch/V17_RELEASE_A exists (order: Teil A starts after the short report of Teil 0, Teil B right after 0.6);
a lane that finds no ungated point waits (no idle exit). Stop rule: output/v14/_launch/STOP (lanes check it before every new point).
"""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import scripts.paper_2.v12.v14_queue as vq  # noqa: E402
import scripts.paper_2.v17_designs as vd  # noqa: E402
from scripts.paper_2.v12.align_test import require  # noqa: E402

POLL_S = 60
GATE_A = ROOT / "output" / "v14" / "_launch" / "V17_RELEASE_A"        # Teil A starts when this file exists (order: after the short report of Teil 0); Teil B is not gated
HOURS = {"HK0": 17.3, "HK2": 7.3, "HK2RL35": 11.7}        # compute_eff_s templates (laufzeitschaetzung.md), only for the order of long runs first


def vpoint(rid: str, part: str) -> dict:
    q = vd.parse_rid(rid)
    f = vd.DES / f"{rid}.yaml"
    p = {"part": part, "hk": q["hk"], "wp": q["wp"], "tes": q["tes"], "site": q["site"], "run_id": rid, "design": vq._rel(f),
         "scenario": vd.scenario_of(rid), "work": vq._rel(vq.OUT / q["net"] / rid), "design_exists": f.exists()}
    if q["net"] == "MM":
        p["mm"] = True
    return p


def plan() -> list[dict]:
    """The ordered list of items {point, rank, lane, drop}: drop = (cmp_rid, base_rid): dropped if LB_TAC(cmp) > UB_TAC(base) (resolved: S_T(cmp) < S_T(base))."""
    it: list[dict] = []

    def add(rid, part, rank, lane=None, drop=None):
        it.append({"point": vpoint(rid, part), "rank": rank, "lane": lane, "drop": drop, "grp": "B" if part in ("B1", "B2", "B4", "B5") else "A"})

    add("SB-HK0-WP0-T0-none-FL", "B1", 0, "A")                                         # B1 measured, no store, lines widened
    add("SB-HK2-WP0-T0-none-FL", "B2", 0, "A")                                         # B2 lowered supply
    add("SB-HK2-WP8-T0-none-FL", "B4", 0, "A")                                         # B4 WP 8 MW
    for e in (2.7, 5.4, 26.8):                                                         # priority 1: DHN-B
        for hk in ("HK0", "HK2"):
            add(f"MM-{hk}-WP0-T{e:g}-hub", "A1-P1", 1)
    for e in (292, 73, 585):                                                           # priority 2: DHN-A lowered supply
        add(f"SB-HK2-WP0-T{e}-hub", "A1-P2", 2, drop=("SB-HK2-WP0-T292-hub", "SB-HK2-WP0-T146-hub") if e == 585 else None)
    add("SB-HK2-WP0-T146-hub-FL", "B5", 3, "A")                                        # B5 after priority 2 (Teil B belongs to lane A)
    add("SB-HK2-WP0-T585-hub-100MW", "A2", 3)                                          # A2 power control
    add("SB-HK2-WP0-T73-hub-25MW", "A2", 3)
    # v17.2 (author answer 2026-12-22, point 1): DHN-A measured only 4 h (1 h and 8 h dropped, the base points of measured are `imprecise`), 35 degC return only 4 h (8 h dropped), A3 dropped
    add("SB-HK0-WP0-T292-hub", "A1-P3", 4)                                             # priority 3: DHN-A measured, 4 h only
    add("SB-HK2RL35-WP0-T292-hub", "A1-P4", 5)                                         # priority 4: 35 degC return, 4 h only
    return it


LOCK = threading.Lock()
S = {"taken": set(), "finished": set(), "skipped": set(), "dropped": set(), "decided": {}, "active": set()}
ITEMS: list[dict] = []


def _net(rid: str) -> str:
    return "MM" if rid.startswith("MM") else "SB"


def tac_bounds(rid: str):
    """(LB, UB) of the TAC of a finished point [EUR/a]: the interval of runs_v14.csv (objective bound / incumbent of the year run); None if not available."""
    from scripts.paper_2.v12.runs_log import point_row
    work = vq.OUT / _net(rid) / rid
    try:
        r = point_row(work, rid)
    except Exception as e:                                                             # a damaged result is no decision
        vq.log(f"ADAPTIV: Ergebnis von {rid} nicht lesbar ({type(e).__name__}: {e})")
        return None
    if not r or r.get("LB_EUR") is None or r.get("UB_EUR") is None:
        return None
    return float(r["LB_EUR"]), float(r["UB_EUR"])


def _decide(it: dict) -> str:
    """'ready' | 'blocked' | 'gone' for the point of an item (the adaptive rule is evaluated once, when the 4 h point is through)."""
    rid = it["point"]["run_id"]
    if rid in S["taken"] or rid in S["dropped"]:
        return "gone"
    if it["grp"] == "A" and not GATE_A.exists():
        return "blocked"
    if not it["drop"]:
        return "ready"
    cmp_rid, base_rid = it["drop"]
    if rid in S["decided"]:
        return "ready"                                                                 # decided: keep
    cmp_done = vq._done(vq.OUT / _net(cmp_rid) / cmp_rid)
    if not cmp_done:
        if cmp_rid in S["finished"] or cmp_rid in S["skipped"]:                        # the 4 h point failed / was marked: no decision possible, keep the 8 h point
            S["decided"][rid] = "keep (4 h point without result)"
            vq.log(f"ADAPTIV {rid}: {cmp_rid} ohne Ergebnis -> keine Entscheidung, Punkt bleibt")
            return "ready"
        return "blocked"
    a, b = tac_bounds(cmp_rid), tac_bounds(base_rid)
    if a is None or b is None:
        S["decided"][rid] = "keep (bounds missing)"
        vq.log(f"ADAPTIV {rid}: TAC-Schranken von {cmp_rid} oder {base_rid} fehlen -> keine Entscheidung, Punkt bleibt")
        return "ready"
    if a[0] > b[1]:
        S["dropped"].add(rid)
        S["decided"][rid] = "dropped"
        vq.log(f"ADAPTIV {rid}: ENTFAELLT -- S_T({cmp_rid}) aufgeloest kleiner als S_T({base_rid}): TAC-Untergrenze {a[0]:,.0f} EUR/a > TAC-Obergrenze {b[1]:,.0f} EUR/a "
               f"(Abstand {a[0] - b[1]:,.0f} EUR/a)")
        return "gone"
    S["decided"][rid] = "keep"
    vq.log(f"ADAPTIV {rid}: bleibt -- TAC({cmp_rid}) [{a[0]:,.0f}; {a[1]:,.0f}] ueberlappt oder liegt unter TAC({base_rid}) [{b[0]:,.0f}; {b[1]:,.0f}] EUR/a")
    return "ready"


def take(lane: str):
    """Next point for this lane by rank (lane B leaves the lane-A items of Teil B to lane A until nothing else is left). Waits while the only open
    points wait for a decision whose 4 h point runs in the other lane; None when nothing is left."""
    while True:
        with LOCK:
            blocked = False
            for strict in (True, False):
                for it in ITEMS:
                    if strict and it["lane"] and it["lane"] != lane:
                        continue
                    st = _decide(it)
                    if st == "ready":
                        rid = it["point"]["run_id"]
                        S["taken"].add(rid)
                        S["active"].add(lane)
                        return it["point"]
                    if st == "blocked":
                        blocked = True
        if not blocked or vq.STOP.exists():
            return None
        vq.log(f"lane {lane}: waits (Teil A not released yet, or the 4 h point of a stage whose 8 h point is still open runs in the other lane)")
        time.sleep(POLL_S)


def _runs(p: dict) -> list:
    """Live weg_ab.py / mm_wega.py processes of this point (cmdline carries `--work <work dir>`)."""
    import psutil
    key = str(p["work"]).replace("/", "\\").lower()
    out = []
    for pr in psutil.process_iter(["name"]):                                           # the command line of EVERY process takes ~0.2 s on this server: only python ones
        if not (pr.info.get("name") or "").lower().startswith("python"):
            continue
        try:
            c = " ".join(pr.cmdline()).replace("/", "\\").lower()
        except psutil.Error:
            continue
        if ("weg_ab.py" in c or "mm_wega.py" in c) and ("--work " + key) in c:
            out.append(pr)
    return out


def adopt(p: dict, cpus: str, poll_s: int = 60):
    """Restart of the queue (v17.2 cut of the plan) without touching a running point: this lane waits until the weg_ab.py / mm_wega.py process of the point that the
    EARLIER queue process started has ended and then does what run_sb / run_mm do after the solve (done line, runs_log). A point that ended WITHOUT a result is
    continued by run_sb / run_mm (a rejected full start: move aside, binaries only, like the loop of run_sb)."""
    work, rid = ROOT / p["work"], p["run_id"]
    net = _net(rid)
    procs = _runs(p)
    vq.log(f"lane {cpus}: {net} {rid} ({p['part']}) ADOPTED from the earlier queue process (live processes {[x.pid for x in procs]}), the solve is not touched")
    while _runs(p):
        time.sleep(poll_s)
    import json
    if vq._done(work):
        f = work / ("wega.json" if p.get("mm") and (work / "wega.json").exists() else "weg_ab.json")
        r = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        w = (r.get("year_final") or {}).get("width_pct")
        tol = vq.MM_IMPRECISE_PCT if p.get("mm") else 0.10
        vq.log(f"{net} {rid} done (adopted) width {w} % {'imprecise (not repeated)' if (w is None or w > tol) else 'ok'} "
               f"start_R {(r.get('start_balance') or {}).get('status')} second-pass months {[b['month'] for b in r.get('blocks', []) if b.get('second_pass')]}")
        vq.runs_log()
        return
    f = work / "weg_ab.json"
    r = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    q = dict(p)
    if r.get("start_rejected"):
        for n in ("year", "year.out", "weg_ab.json", "seed_check.json"):
            if (work / n).exists():
                import os
                os.replace(work / n, work / f"rejected_full_start_{n}")
        q["force_binaries"] = True
        vq.log(f"{net} {rid}: adopted run ended with a REJECTED full start -> moved aside, re-solve with binaries only")
    else:
        vq.log(f"{net} {rid}: adopted run ended without a result -> run_sb / run_mm continues the point")
    (vq.run_mm if p.get("mm") else vq.run_sb)(q, cpus)


def worker(cpus: str, lane: str, adopted: dict | None = None):
    if adopted is not None:
        with LOCK:
            S["active"].add(lane)
        try:
            adopt(adopted, cpus)
        finally:
            with LOCK:
                S["active"].discard(lane)
                S["finished"].add(adopted["run_id"])
    while True:
        if vq.STOP.exists():
            vq.log(f"lane {lane}: STOP file present -- nothing new is started, slot {lane} idle after the running point")
            return
        p = take(lane)
        if p is None:
            vq.log(f"lane {lane}: queue empty -- slot {lane} idle")
            return
        try:
            (vq.run_mm if p.get("mm") else vq.run_sb)(p, cpus)
        finally:
            with LOCK:
                S["active"].discard(lane)
                S["finished"].add(p["run_id"])


def main_stage10(a):
    (ROOT / "output" / "v14" / "_launch").mkdir(parents=True, exist_ok=True)
    key = require()
    vd.write()                                                                         # the design files (idempotent)
    parts = {s.strip().upper() for s in (a.parts or "A,B").split(",") if s.strip()}
    items = [it for it in plan() if it["grp"] in parts]                                  # --parts B: Teil B only (B1, B2, B4, B5); A: Teil A only
    if a.only:
        want = {s.strip() for s in a.only.split(",") if s.strip()}
        unknown = want - {it["point"]["run_id"] for it in items}
        if unknown:
            raise SystemExit(f"--only: not points of stage 10: {sorted(unknown)}")
        items = [it for it in items if it["point"]["run_id"] in want]
    todo = [it["point"] for it in items if not vq._done(ROOT / it["point"]["work"])]
    adopt_map = {}                                                                         # --adopt RUNID:LANE,...: points the earlier queue process started and that still run
    for tok in (getattr(a, "adopt", None) or "").split(","):
        if tok.strip():
            rid, ln = tok.strip().rsplit(":", 1)
            adopt_map[ln.upper()] = rid
    by_rid = {it["point"]["run_id"]: it["point"] for it in items}
    unknown = [r for r in adopt_map.values() if r not in by_rid]
    if unknown:
        raise SystemExit(f"--adopt: not points of this queue: {unknown}")
    if getattr(a, "no_precheck", False):
        bad = {}
        vq.log("STARTPRUEFUNG uebersprungen (--no-precheck): Neustart derselben Warteschlange nach dem Kuerzen des Plans (v17.2), Entwuerfe, Szenarien und Modellschluessel "
               "unveraendert seit der Startpruefung 21 von 21 ok von 11:06; die uebernommenen Punkte laufen bereits")
    else:
        bad = vq.precheck([p for p in todo if p["run_id"] not in adopt_map.values()]) if todo else {}
    for rid in adopt_map.values():
        S["taken"].add(rid)
    S["skipped"].update(bad)
    ITEMS.extend(it for it in items if it["point"]["run_id"] not in bad and not vq._done(ROOT / it["point"]["work"]))
    for it in items:
        if vq._done(ROOT / it["point"]["work"]):
            S["finished"].add(it["point"]["run_id"])
    vq.log(f"v14 queue start (release stage10, parts {','.join(sorted(parts))}), alignment key {key}, {len(ITEMS)} points: {[it['point']['run_id'] for it in ITEMS]}"
           f"{' | markiert und uebersprungen: ' + str(sorted(bad)) if bad else ''}")
    lanes = [(c, ln) for c, ln in (("0-15", "A"), ("16-31", "B")) if not a.lanes or ln in a.lanes.upper()]
    ts = [threading.Thread(target=worker, args=(c, ln, by_rid[adopt_map[ln]] if ln in adopt_map else None)) for c, ln in lanes]
    for t in ts:
        t.start()
        time.sleep(0 if adopt_map else 20)
    for t in ts:
        t.join()
    vq.log(f"v14 queue finished -- slot(s) {','.join(ln for _, ln in lanes)} idle")
