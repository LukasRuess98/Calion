"""v17 Teil 0.5 (no solver): runtime plan of the new points, method of docs/paper_2/agent_reports/v14/tables/laufzeitschaetzung.md:
EFFECTIVE compute time `compute_eff_s` (never `runtime_s`) of the finished points with the same model structure and the same start type are the templates
(low = smallest, plan = same heat-curve level, high = largest template of the structure). Two lanes (A, B), order of the order (lane A: Teil B first, lane B: DHN-B first,
then every free lane takes the next open point by priority, long runs first). 30 % surcharge for licence / disk / memory-guard delays as in v14.

usage: python scripts/paper_2/v17_laufzeitplan.py [--out FILE.md]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "runs_v14.csv"


def eff_h() -> dict[str, float]:
    d = pd.read_csv(RUNS)
    return dict(zip(d["scenario_id"], d["compute_eff_s"] / 3600.0))


def points(h: dict[str, float]) -> list[dict]:
    """(run id, group, priority, template ids of the same level (plan), templates of the structure (low / high))"""
    hub = ["SB-HK0-WP0-T146-hub", "SB-HK2-WP0-T146-hub", "SB-HK2RL35-WP0-T146-hub"]
    t0 = ["SB-HK0-WP0-T0-none", "SB-HK2-WP0-T0-none", "SB-HK2-WP8-T0-none"]
    mm = ["MM-HK0-WP0-T14-hub", "MM-HK2-WP0-T14-hub"]
    P = []

    def add(rid, grp, prio, plan, structure, sizes_h=None, adaptive=False):
        v = [h[s] for s in structure]
        P.append(dict(run=rid, group=grp, prio=prio, plan=h[plan], low=min(v), high=max(v), template=plan, adaptive=adaptive))

    for hk in ("HK0", "HK2"):                                                      # priority 1: DHN-B, 3 sizes per level (Weg A, 2.5 h limit)
        for e in ("T5.4", "T2.7", "T26.8"):
            add(f"MM-{hk}-WP0-{e}-hub", "A1 DHN-B", 1, f"MM-{hk}-WP0-T14-hub", mm, adaptive=(e == "T26.8"))
    for hk, prio, sizes in (("HK2", 2, ("T292", "T73", "T585")), ("HK0", 3, ("T292", "T73", "T585")), ("HK2RL35", 4, ("T292", "T585"))):
        for e in sizes:
            add(f"SB-{hk}-WP0-{e}-hub", f"A1 DHN-A {hk}", prio, f"SB-{hk}-WP0-T146-hub", hub, adaptive=(e == "T585"))
    add("SB-HK2-WP0-T585-hub-100MW", "A2", 2, "SB-HK2-WP0-T146-hub", hub)
    add("SB-HK2-WP0-T73-hub-25MW", "A2", 2, "SB-HK2-WP0-T146-hub", hub)
    add("SB-HK2-WP8-T292-hub", "A3", 4, "SB-HK2-WP8-T146-hub", ["SB-HK2-WP8-T146-hub"])
    for rid, tpl in (("SB-HK0-WP0-T0-none-FL", "SB-HK0-WP0-T0-none"), ("SB-HK2-WP0-T0-none-FL", "SB-HK2-WP0-T0-none"), ("SB-HK2-WP8-T0-none-FL", "SB-HK2-WP8-T0-none")):
        add(rid, "B", 0, tpl, t0)
    add("SB-HK2-WP0-T146-hub-FL", "B5", 0, "SB-HK2-WP0-T146-hub", hub)
    return P


def schedule(P: list[dict], key: str, drop_adaptive: bool = False) -> tuple[float, list[tuple]]:
    """Two lanes. Lane A starts with Teil B (prio 0), lane B with DHN-B (prio 1); afterwards the next open point by priority, longer first."""
    pts = [p for p in P if not (drop_adaptive and p["adaptive"])]
    free = {"A": 0.0, "B": 0.0}
    done, plan = set(), []

    def pick(lane):
        pref = 0 if lane == "A" else 1
        cand = [p for p in pts if p["run"] not in done and p["prio"] == pref]
        if not cand:
            cand = [p for p in pts if p["run"] not in done]
            cand.sort(key=lambda p: (p["prio"] if p["prio"] > 0 else -1, -p[key]))
        else:
            cand.sort(key=lambda p: -p[key])
        return cand[0] if cand else None

    while len(done) < len(pts):
        lane = min(free, key=free.get)
        p = pick(lane)
        if p is None:
            break
        plan.append((lane, p["run"], free[lane], free[lane] + p[key]))
        free[lane] += p[key]
        done.add(p["run"])
    return max(free.values()), plan


def main(out: Path | None) -> None:
    h = eff_h()
    P = points(h)
    L = ["# v17 Teil 0.5: Laufzeitschätzung (effektive Rechenzeit `compute_eff_s`)", "",
         "Verfahren wie `v14/tables/laufzeitschaetzung.md`: Vorlage = fertiger Punkt gleicher Modellstruktur und Startart; niedrig/Plan/hoch = kleinste / gleiche Stufe / größte Vorlage der Struktur. Zwei Spuren.", "",
         "| Punkt | Gruppe | Vorlage | niedrig h | Plan h | hoch h |", "|---|---|---|---|---|---|"]
    for p in sorted(P, key=lambda p: (p["prio"], p["run"])):
        L.append(f"| {p['run']} | {p['group']} | {p['template']} | {p['low']:.1f} | {p['plan']:.1f} | {p['high']:.1f} |")
    L += ["", "| Fall | Summe seriell h | zwei Spuren, fertig nach h (Tage) | mit 30 % Zuschlag h (Tage) | ohne die 8-h/20-h-Punkte (adaptive Regel) h (Tage, +30 %) |", "|---|---|---|---|---|"]
    res = {}
    for key, nm in (("low", "niedrig"), ("plan", "Plan"), ("high", "hoch")):
        ser = sum(p[key] for p in P)
        mk, plan = schedule(P, key)
        mk2, _ = schedule(P, key, drop_adaptive=True)
        res[key] = dict(serial_h=ser, makespan_h=mk, makespan_30_h=mk * 1.3, makespan_adaptive_30_h=mk2 * 1.3, plan=plan)
        L.append(f"| {nm} | {ser:.0f} | {mk:.0f} ({mk / 24:.1f}) | {mk * 1.3:.0f} ({mk * 1.3 / 24:.1f}) | {mk2 * 1.3:.0f} ({mk2 * 1.3 / 24:.1f}) |")
    L += ["", "Ablauf im Plan-Fall (Stunden nach Start, ohne Zuschlag):", "", "| Spur | Punkt | Start h | Ende h |", "|---|---|---|---|"]
    for lane, run, a, b in res["plan"]["plan"]:
        L.append(f"| {lane} | {run} | {a:.1f} | {b:.1f} |")
    txt = "\n".join(L) + "\n"
    print(txt)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(txt, encoding="utf-8")
        out.with_suffix(".json").write_text(json.dumps({"points": P, "cases": res}, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    main(Path(a.out) if a.out else None)
