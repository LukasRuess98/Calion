"""v17 Teil 0: CSV and Markdown tables from `teil0_rohdaten.json` (written by `v17_teil0.py evaluate`). No solver.

usage: python scripts/paper_2/v17_teil0_tables.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "docs" / "paper_2" / "agent_reports" / "v17" / "tables"
NL = chr(10)


def _num(v, nd=1):
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "ja" if v else "nein"
    if isinstance(v, (int, float)):
        return f"{v:,.{nd}f}".replace(",", " ") if abs(v) >= 1000 else f"{v:.{nd}f}"
    return str(v)


def write(name: str, rows: list[dict], cols: list[tuple[str, str, int]], head: str, foot: str = ""):
    with open(T / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([c for c, _, _ in cols])
        for r in rows:
            w.writerow([r.get(c) for c, _, _ in cols])
    md = [head, "", "| " + " | ".join(t for _, t, _ in cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        md.append("| " + " | ".join(_num(r.get(c), nd) for c, _, nd in cols) + " |")
    if foot:
        md += ["", foot]
    (T / f"{name}.md").write_text(NL.join(md) + NL, encoding="utf-8")


def main():
    R = json.loads((T / "teil0_rohdaten.json").read_text(encoding="utf-8"))
    write("teil0_bitgleich", R["bitgleich"],
          [("punkt", "Punkt", 0), ("netz", "Netz", 0), ("lp_zeilen", "LP-Zeilen", 0), ("sha256_16", "Hash (16)", 0), ("gleich_stand_1218", "gleich Stand 18.12.", 0), ("gleich_tag", "gleich Tag", 0)],
          "# v17 Teil 0.1: Bitgleich-Belege (LP-Hash der neu gebauten Basis- und T0-Modelle gegen die gespeicherten Hashes)",
          "Neu gebaut mit dem Arbeitsstand dieses Auftrags (Szenario-Konfiguration um die drei `-FL`-Szenarien erweitert, Schlüssel `c168ac00af6e02d4`). Referenzen: die gespeicherten Hashes des Kampagnenstands (Tag-Beleg der v15-Läufe) und des Stands vom 18.12. (Schlüssel `75ce83dc1bdcee2a`); Spalten „gleich Tag“ und „gleich Stand 18.12.“. Beide gleich heißt: LP-Hash und Zeilenzahl identisch.")
    write("teil0_sollwerte", R["extreme"],
          [("punkt", "Punkt", 0), ("E_MWh", "E [MWh]", 1), ("dT_K", "ΔT_TES [K]", 1), ("V_m3", "V [m³]", 1), ("V_soll", "V Soll", 1), ("V_abw_pct", "Abw. [%]", 2), ("N", "Behälter", 0),
           ("hoehe_m", "Höhe [m]", 1), ("capex_EUR", "CAPEX [€]", 0), ("eur_je_m3", "€/m³", 0), ("A_tank_kEUR", "A_tank [k€/a]", 1), ("A_tank_soll", "A_tank Soll", 1), ("A_tank_abw_pct", "Abw. [%]", 2),
           ("leistungsschranke_MW", "Schranke [MW]", 1), ("p_coupling_vorhanden", "p_coupling", 0), ("groessenleiter_vorhanden", "Leiter", 0), ("standverlust_kW", "Standverlust [kW]", 2)],
          "# v17 Teil 0.2: kleinster und größter neuer Punkt je Netz und Stufe (gebaut, nicht gelöst)",
          "V und A_tank gegen die Sollwerte des Auftrags (V = V_Basis · E/E_Basis). A_tank = CAPEX roh × 0,07005 (ANF 5 %, 30 a, plus 0,5 % Betrieb). Die Leistungsschranke steht in den Zeilen `qc_lim`, `qd_lim`, `shared_port` aller 8.760 Stunden.")
    write("teil0_leistung", [dict(r, gleich=json.dumps(r.get("gleich"))) for r in R.get("leistung", [])],
          [("punkt", "Punkt", 0), ("vergleich", "gegen", 0), ("cap_power_MW", "Schranke [MW]", 1), ("cap_power_vergleich_MW", "Schranke Vergleich [MW]", 1), ("qc_rhs", "qc_lim", 1), ("qd_rhs", "qd_lim", 1),
           ("shared_rhs", "shared_port", 1), ("leitungsgrenze_MW", "Leitungsgrenze [MW]", 1), ("nur_leistung_aendert", "nur Leistung ändert sich", 0)],
          "# v17 Teil 0.2 (A2): andere Anschlussleistung, gleiche Größe")
    rows = []
    for r in R["feeder"]:
        rows.append(dict(r, familien=", ".join(f"{k} {v}" for k, v in list((r.get("families") or {}).items())[:4])))
    write("teil0_feeder_diff", rows,
          [("paar", "Paar", 0), ("fenster", "Fenster", 0), ("rows_base", "Zeilen Basis", 0), ("rows_fl", "Zeilen -FL", 0), ("obj_equal", "Zielfunktion gleich", 0), ("ints_equal", "Ganzzahlen gleich", 0),
           ("rows_changed", "Zeilen geändert", 0), ("bounds_changed", "Schranken geändert", 0), ("n_other", "davon andere Leitungen", 0)],
          "# v17 Teil 0.6: LP-Diff Basislauf gegen Lauf mit angehobenen Einspeiseleitungen",
          "„andere Leitungen“ = geänderte Zeilen und Schranken, deren Bezeichnung keine der drei Einspeiseleitungen enthält. Erwartet 0.")


if __name__ == "__main__":
    main()
