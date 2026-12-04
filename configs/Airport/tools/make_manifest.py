"""
Erzeugt dataset_manifest.yaml (Dateien, Prüfsummen, Zeiträume) und docs/DATA_DICTIONARY.md
(jede Spalte mit Einheit, Bedeutung, Qualität). Aufruf nach build_airport_configs.py:

    python configs/Airport/tools/make_manifest.py
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# (Regex auf Spaltenname) -> (Einheit, Beschreibung, Qualität)
RULES = [
    (r"time_utc", ("-", "Zeitstempel UTC, Intervallbeginn", "-")),
    (r"time_local", ("-", "Ortszeit Europe/Berlin mit UTC-Offset", "-")),
    (r"q_bhkw1_kw", ("kW", "Wärme BHKW 1 (WMZ 02WMZ.441)", "gemessen")),
    (r"q_bhkw2_kw", ("kW", "Wärme BHKW 2 ins Netz (WMZ 01WMZ.330)", "gemessen")),
    (r"q_notkuehler_kw", ("kW", "BHKW 2 Notkühler – verworfene Wärme (01WMZ.340)", "gemessen")),
    (r"q_gemischkuehler_kw", ("kW", "BHKW 2 Gemischkühler ~48 °C (01WMZ.350)", "gemessen ab 02/2026")),
    (r"p_el_bhkw2_kw", ("kW", "elektrische Leistung BHKW 2 (P Ist)", "gemessen")),
    (r"v_gas_bhkw2_m3h", ("m³/h", "Biogasdurchfluss BHKW 2 (01.GZ.480)", "gemessen")),
    (r"t_(vl|rl)_bhkw2_c", ("°C", "Vor-/Rücklauf BHKW 2 Netzseite", "gemessen")),
    (r"q_kessel(\d)_kw", ("kW", "Wärme Spitzenlastkessel", "gemessen (K2-Zähler mit Fehlwerten)")),
    (r"q_pellet_est_kw", ("kW", "Pelletkessel – Monatsenergie als Konstantleistung", "geschätzt")),
    (r"q_netz_bilanz_kw", ("kW", "Erzeugung (inkl. Pellets) minus Speicherladung = Netzeinspeisung", "abgeleitet")),
    (r"(bm|fg)_", ("0/1", "Betriebs- (bm) bzw. Freigabemeldung (fg)", "gemessen")),
    (r"sw_kessel3_c", ("°C", "Sollwert Kessel 3", "gemessen")),
    (r"t_tes(\d)_(\d\d)_c", ("°C", "Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten)", "gemessen")),
    (r"t_tes_mean_c", ("°C", "Mittel aller 20 Speicherfühler", "abgeleitet")),
    (r"e_tes_rel60_kwh", ("kWh", "Speicherinhalt relativ zu 60 °C (340 kWh/K)", "abgeleitet")),
    (r"q_(west|sued|nord)_meas_kw", ("kW", "Strangabgang laut Strangzähler", "gemessen (Nord ab 27.04.2026)")),
    (r"q_(west|sued|nord|ost)_kw", ("kW", "Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste)", "siehe src_<strang>")),
    (r"q_total_kw", ("kW", "Summe der vier Stränge", "teils rekonstruiert")),
    (r"src_", ("-", "Herkunft: gemessen / rekonstruiert", "-")),
    (r"t_(vl|rl)_(west|sued|nord)_c", ("°C", "Vor-/Rücklauftemperatur am Strangabgang", "gemessen")),
    (r"m3h_", ("m³/h", "Volumenstrom am Strangabgang", "gemessen")),
    (r"q_loss_model_", ("kW", "Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen", "berechnet")),
    (r"price_da_eur_mwh", ("€/MWh", "Day-Ahead DE-LU (energy-charts / SMARD)", "extern")),
    (r"co2_grid_g_kwh", ("g/kWh", "CO2-Intensität Strommix DE (energy-charts)", "extern")),
    (r"gas_index_eur_mwh", ("€/MWh", "Gas-Index: TTF-Frontmonat (Yahoo TTF=F) als Proxy für THE-Spot, Tageswert", "extern, Proxy")),
    (r"t_out_dwd_c", ("°C", "Außentemperatur DWD 03244 Memmingen, stündlich -> 15 min interpoliert", "extern")),
    (r"HA_", ("kW", "Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml)", "gemessen/abgeleitet")),
    (r"rest_", ("kW", "Strangabgang minus Summe Stationen (Netzverluste + nicht erfasste Last)", "abgeleitet")),
]


def describe(col: str):
    for pat, d in RULES:
        if re.match(pat, col):
            return d
    return ("?", "", "")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    files = sorted(DATA.glob("airport_*.csv"))
    manifest = {"dataset": "Airport AEM – Dispatch/Prognose-Grundlage", "files": []}
    md = ["# Data Dictionary – Airport AEM", "",
          "Automatisch erzeugt mit `tools/make_manifest.py`. Zeitstempel UTC (Intervallbeginn).", ""]
    for f in files:
        df = pd.read_csv(f, nrows=None)
        res = "15min" if "15min" in f.name else "1h"
        nan = df.isna().mean()
        manifest["files"].append({
            "path": f"data/{f.name}", "rows": len(df), "columns": len(df.columns), "resolution": res,
            "first_utc": str(df.time_utc.iloc[0]), "last_utc": str(df.time_utc.iloc[-1]),
            "sha256": sha256(f)})
        md += [f"## data/{f.name}", "", f"{len(df)} Zeilen, Auflösung {res}.", "",
               "| Spalte | Einheit | Bedeutung | Qualität | fehlend |", "|---|---|---|---|---|"]
        for c in df.columns:
            u, d, q = describe(c)
            md.append(f"| `{c}` | {u} | {d} | {q} | {nan[c]:.0%} |")
        md.append("")
    for f in sorted((DATA / "external").glob("*")) + [DATA / "stations.csv", DATA / "meter_mapping.csv"]:
        manifest["files"].append({"path": str(f.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(f)})
    for y in ["airport_plant.yaml", "airport_economics.yaml", "airport_strands.yaml", "airport_network.yaml", "splits.yaml"]:
        manifest["files"].append({"path": y, "sha256": sha256(ROOT / y)})
    (ROOT / "dataset_manifest.yaml").write_text(yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False),
                                                 encoding="utf-8")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "DATA_DICTIONARY.md").write_text("\n".join(md), encoding="utf-8")
    print("manifest + data dictionary geschrieben")


if __name__ == "__main__":
    main()
