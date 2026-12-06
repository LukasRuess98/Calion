"""v14 Teil B runtime estimate from the measured EFFECTIVE compute time of the v12/v13 points (column compute_eff_s).

The first estimate (2026-12-06, tables/laufzeitschaetzung.md before this correction) used the column runtime_s, which REPORT_v13_2 section 15
says not to use ("bei fortgesetzten Punkten zu klein", MM Weg A doubled). Example: SB-HK0-WP0-T146-hub has runtime_s 4.4 h but 19.7 h
effective compute (20.4 h wall clock, v13). This script reads compute_eff_s and wall_clock_s and simulates the two lanes.

usage: python scripts/paper_2/v14_runtime_estimate.py     -> docs/paper_2/agent_reports/v14/tables/laufzeitschaetzung.md (+ .json)
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
REP = ROOT / "docs" / "paper_2" / "agent_reports"
OUT = REP / "v14" / "tables"
START_NOQUEUE = datetime(2026, 12, 6, 19, 54)          # start of the no-wp queue (lane A), lane B 19:55

# v14 point -> (analogue "version:scenario_id" list, plan key). Plan = the analogue with the same model structure and start method
# (fixed connection, hot channel, binaries start for HK2). low/high = smallest/largest effective hours among the listed analogues.
POINTS = [
    # (stage, point, analogues, plan analogue)
    ("läuft", "SB-HK0-WP0-T0-none", ["v12:SB-HK0-WP0-T0-none"], "v12:SB-HK0-WP0-T0-none"),
    ("läuft", "SB-HK2-WP0-T0-none", ["v13:SB-HK2RL35-WP0-T0-none", "v13:SB-HK2RL40-WP0-T0-none", "v12:SB-HK2-WP0-T0-none"], "v13:SB-HK2RL40-WP0-T0-none"),
    ("läuft", "SB-HK2RL40-WP0-T0-none", ["v13:SB-HK2RL40-WP0-T0-none"], "v13:SB-HK2RL40-WP0-T0-none"),
    ("läuft", "SB-HK2RL35-WP0-T0-none", ["v13:SB-HK2RL35-WP0-T0-none"], "v13:SB-HK2RL35-WP0-T0-none"),
    ("Stufe 2", "SB-HK2-WP0-T146-hub", ["v12:SB-HK2-WP0-T146-hub", "v12:SB-HK0-WP0-T146-hub"], "v12:SB-HK2-WP0-T146-hub"),
    ("Stufe 2", "SB-HK0-WP0-T146-hub", ["v13:SB-HK0-WP0-T146-hub", "v12:SB-HK0-WP0-T146-hub"], "v13:SB-HK0-WP0-T146-hub"),
    ("Stufe 2 B1", "SB-HK0-WP8-T0-none", ["v12:SB-HK0-WP8-T0-none"], "v12:SB-HK0-WP8-T0-none"),
    ("Stufe 2 B1", "SB-HK2-WP8-T0-none", ["v13:SB-HK2RL35-WP8-T0-none", "v13:SB-HK2RL40-WP8-T0-none", "v12:SB-HK2-WP8-T0-none"], "v13:SB-HK2RL35-WP8-T0-none"),
    ("Stufe 2 B2", "SB-HK2-WP8-T146-hub", ["v13:SB-HK2-WP8-T146-hub-cap42", "v12:SB-HK2-WP8-T146-hub"], "v13:SB-HK2-WP8-T146-hub-cap42"),
    ("Stufe 2 B2", "SB-HK2-WP8-T146-source", ["v13:SB-HK2RL35-WP8-T146-source", "v13:SB-HK2RL40-WP8-T146-source", "v12:SB-HK2-WP8-T146-source"],
     "v13:SB-HK2RL35-WP8-T146-source"),
    ("Stufe 2 B3", "SB-HK0-WP8-T146-hub", ["v13:SB-HK0-WP8-T146-hub", "v13:SB-HK0-WP8-T146-hub-cap25", "v12:SB-HK0-WP8-T146-hub"], "v13:SB-HK0-WP8-T146-hub"),
    ("Stufe 2 B3", "SB-HK0-WP8-T146-source", ["v12:SB-HK0-WP8-T146-source"], "v12:SB-HK0-WP8-T146-source"),
    ("Stufe 2 B4", "SB-HK2RL35-WP8-T0-none", ["v13:SB-HK2RL35-WP8-T0-none"], "v13:SB-HK2RL35-WP8-T0-none"),
    ("Stufe 2 B5", "SB-HK2RL35-WP8-T146-(besserer Standort aus B2)", ["v13:SB-HK2RL35-WP8-T146-source", "v13:SB-HK2RL40-WP8-T146-source"],
     "v13:SB-HK2RL35-WP8-T146-source"),
    ("Stufe 2 B4 nach B5", "SB-HK2RL40-WP8-T0-none", ["v13:SB-HK2RL40-WP8-T0-none"], "v13:SB-HK2RL40-WP8-T0-none"),
]


def load() -> dict:
    d = {}
    for v in ("v12", "v13"):
        df = pd.read_csv(REP / v / f"runs_{v}.csv")
        for _, r in df.iterrows():
            d[f"{v}:{r['scenario_id']}"] = (r["compute_eff_s"] / 3600, r["wall_clock_s"] / 3600)
    return d


def simulate(durs: list[float], lane_free: list[float], after: dict | None = None) -> tuple[float, list[tuple[int, float, float]]]:
    """Greedy two-lane schedule in queue order; lane_free = hours (after START_NOQUEUE) at which each lane becomes free.
    after = {item index: [indices that must have ended first]} (B5 needs both B2 points; the lane waits, it is not given up)."""
    free = list(lane_free)
    sched = []
    ends = {}
    for i, h in enumerate(durs):
        k = min(range(2), key=lambda j: free[j])
        start = max([free[k]] + [ends[j] for j in (after or {}).get(i, [])])
        sched.append((i, start, start + h))
        ends[i] = start + h
        free[k] = start + h
    return max(free), sched


def main():
    m = load()
    rows = []
    for stage, pt, ana, plan in POINTS:
        eff = [m[a][0] for a in ana]
        rows.append({"stage": stage, "point": pt, "analogues": [(a, round(m[a][0], 1), round(m[a][1], 1)) for a in ana],
                     "low_h": min(eff), "plan_h": m[plan][0], "high_h": max(eff)})
    run = [r for r in rows if r["stage"] == "läuft"]
    st2 = [r for r in rows if r["stage"].startswith("Stufe 2")]
    res = {}
    for case in ("low", "plan", "high"):
        dur = [r[f"{case}_h"] for r in run]
        # no-wp queue: points pulled in order [HK0, HK2, RL40, RL35]; lane A starts HK0, lane B HK2 (1 min later, neglected)
        free_lanes = sorted(_free_after(dur))
        names = [r["point"] for r in st2]
        b2 = [names.index("SB-HK2-WP8-T146-hub"), names.index("SB-HK2-WP8-T146-source")]
        b5 = next(i for i, n in enumerate(names) if n.startswith("SB-HK2RL35-WP8-T146"))
        end, sched = simulate([r[f"{case}_h"] for r in st2], free_lanes, {b5: b2})
        res[case] = {"noqueue_free_h": free_lanes, "stage2_end_h": end,
                     "stage2_end": (START_NOQUEUE + timedelta(hours=end)).strftime("%a %d.%m. %H:%M"),
                     "stage2_serial_h": sum(r[f"{case}_h"] for r in st2),
                     "noqueue_end": (START_NOQUEUE + timedelta(hours=max(free_lanes))).strftime("%a %d.%m. %H:%M"),
                     "schedule": [(st2[i]["point"], round(s, 1), round(e, 1)) for i, s, e in sched]}
        res[case]["stage2_end_plus30"] = (START_NOQUEUE + timedelta(hours=max(free_lanes) + 1.3 * (end - max(free_lanes)))).strftime("%a %d.%m. %H:%M")
    (OUT / "laufzeitschaetzung.json").write_text(json.dumps({"rows": rows, "cases": res}, indent=1, ensure_ascii=False), encoding="utf-8")
    write_md(rows, res, m)
    print(json.dumps({k: {x: v[x] for x in ("noqueue_end", "stage2_serial_h", "stage2_end", "stage2_end_plus30")} for k, v in res.items()}, indent=1))


def _free_after(dur: list[float]) -> list[float]:
    """Hours after START_NOQUEUE at which the two lanes of the no-wp queue are free (order of pulling: HK0, HK2 start; RL40, RL35 follow)."""
    free = [dur[0], dur[1]]
    for h in dur[2:]:
        k = min(range(2), key=lambda j: free[j])
        free[k] += h
    return free


def write_md(rows, res, m):
    L = []
    L.append("# Teil B: Laufzeitschätzung, korrigiert gegen die v13-Messung (2026-12-06)\n")
    L.append("Geschrieben für: Lukas, zur Planung von Stufe 2 (WP0-T146-hub, B1 bis B3 mit WP8, B5).")
    L.append("Grundlage: **effektive Rechenzeit `compute_eff_s`** der gemessenen v12/v13-Punkte (`runs_v12.csv`, `runs_v13.csv`), erzeugt von `scripts/paper_2/v14_runtime_estimate.py`.\n")
    L.append("## Korrektur der ersten Schätzung\n")
    L.append("Meine erste Schätzung (Meldung zu Teil A) benutzte die Spalte `runtime_s`. `REPORT_v13_2.md` Abschnitt 15 sagt ausdrücklich, diese Spalte nicht zu verwenden "
             "(bei fortgesetzten Punkten zu klein, bei Memmingen Weg A doppelt gezählt). Das war mein Fehler, die Warnung stand im Bericht. Folgen:\n")
    L.append("- **SB-HK0-WP0-T146-hub:** `runtime_s` 4,4 h, tatsächlich **19,7 h effektiv, 20,4 h Wanduhr** (v13, mit dem abgebrochenen Versuch). Die 4,4 h waren falsch.")
    L.append("- **SB-HK2-WP0-T146-hub:** `runtime_s` 2,3 h, tatsächlich **12,4 h** (v12).")
    L.append("- **SB-HK2-WP0-T0 und -WP8-T0 (v12):** 4,4 h, tatsächlich 9,3 und 9,4 h (v12 hatte eine abgelehnte Vollstart-Lösung davor, v14 startet HK2 direkt mit Binärwerten; die v13-Punkte HK2-RL mit demselben Start brauchten 4,7 bis 4,9 h).")
    L.append("- **Memmingen:** effektiv 27,8 h statt 43,4 h (dort war die Spalte doppelt gezählt). Memmingen ist gesperrt, die Zahl ist nur der Vollständigkeit halber.\n")
    L.append("## Punkte und Messwerte (effektive Stunden, Wanduhr in Klammern)\n")
    L.append("| Stufe | Punkt | Vorlagen (effektiv h / Wanduhr h) | niedrig | Plan | hoch |")
    L.append("|---|---|---|---|---|---|")
    for r in rows:
        an = "; ".join(f"{a.split(':')[1]} ({v}) {e} / {w}" for a, e, w in r["analogues"] for v in [a.split(':')[0]])
        L.append(f"| {r['stage']} | {r['point']} | {an} | {r['low_h']:.1f} | **{r['plan_h']:.1f}** | {r['high_h']:.1f} |")
    L.append("\n`Plan` ist die Vorlage mit gleicher Modellstruktur und gleicher Startart (feste Anbindung, Heißkanal, HK2 mit Binärstart). `niedrig` und `hoch` sind die kleinste und größte Vorlage.")
    L.append("Nicht freigegeben und nicht in der Rechnung: B4 WP8 (SB-HK2RL40-WP8-T0, SB-HK2RL35-WP8-T0, je etwa 4,7 bis 4,9 h).\n")
    L.append("## Zwei Spuren, Reihenfolge der Freigabe\n")
    L.append("Die Spuren werden frei, wenn die vier WP0-T0-Punkte fertig sind (Start 06.12. 19:54). Danach laufen Stufe-2-Punkte in der Reihenfolge der Freigabe, immer zwei gleichzeitig.\n")
    L.append("| Fall | WP0-T0 fertig | Stufe 2 seriell | Stufe 2 fertig | Stufe 2 fertig mit 30 % Zuschlag |")
    L.append("|---|---|---|---|---|")
    for k, nm in (("low", "niedrig"), ("plan", "Plan"), ("high", "hoch")):
        c = res[k]
        L.append(f"| {nm} | {c['noqueue_end']} | {c['stage2_serial_h']:.0f} h | {c['stage2_end']} | {c['stage2_end_plus30']} |")
    L.append("\nPlan-Fall, Ablauf (Stunden nach 06.12. 19:54):\n")
    L.append("| Punkt | Start | Ende |")
    L.append("|---|---|---|")
    for pt, s, e in res["plan"]["schedule"]:
        L.append(f"| {pt} | {s:.1f} | {e:.1f} |")
    L.append("\nEinschränkungen:")
    L.append("- Die Vorlagen sind andere Modelle (A2 begrenzt jetzt die Quellwärme beider Kanäle, A3 koppelt den COP, A5 feste Anbindung 50 MW). Im Einzelfall kann ein Punkt um ein Mehrfaches abweichen: v12-Hub HK2 2,0 h gegen v13-Hub HK2 mit fester Anbindung 12,1 h; v12-Quelle HK2 4,4 h gegen v13-Quelle HK2-RL 20 bis 22 h.")
    L.append("- Die Quellpunkte laufen mit der neuen Quellgrenze auf der Quellwärme. Die v12-Quellpunkte hatten sie für den Heißkanal nicht; ich rechne deshalb mit der v13-Vorlage (20,1 h) als Plan und nehme 4,4 h nur als untere Grenze.")
    L.append("- Der Plan-Fall nimmt für HK2-WP0-T0 4,7 h an. Die zwei Spuren werden in der Zeile `WP0-T0 fertig` frei, die Zeit hängt an HK2.")
    L.append("- Lizenzablauf, volle Platte und der Speicherwächter (mindestens 50 GB RAM und Commit vor jedem Jahresschritt) können Läufe verzögern; das ist in den 30 % nicht abgedeckt.")
    wp8 = sum(r["plan_h"] for r in rows if "WP8" in r["point"] and r["stage"].startswith("Stufe 2"))
    L.append(f"- **Vorbehalt Einheit `WRG1Q_MW`:** Alle WP8-Punkte (B1 bis B3, B5) sind unter Vorbehalt. Zeigt sich ein anderer Faktor, sind sie neu zu rechnen: Plan-Summe der WP8-Punkte {wp8:.0f} h seriell, etwa {wp8 / 2:.0f} h auf zwei Spuren.")
    (OUT / "laufzeitschaetzung.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
