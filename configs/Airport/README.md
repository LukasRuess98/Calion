# Airport (AEM, Memmingerberg) – Datengrundlage für Prognose und Dispatch-MILP

Dieser Ordner ist das **Übergabepaket für ein neues Repo**, in dem ein Wärmelast-Prognosemodell und ein
schlankes Dispatch-MILP (für den späteren MPC) aufgebaut werden. Die Configs sind modellneutral und hängen
nicht von CALION ab. Die Spezifikation für beide Modelle steht in **`docs/MODEL_SPEC.md`**.

## Inhalt

| Datei | Inhalt | Pflege |
|---|---|---|
| `airport_plant.yaml` | Erzeuger, Pufferspeicher, Verriegelungen, Biogas/EEG, Messstellen | von Hand |
| `airport_economics.yaml` | Brennstoffpreise inkl. Energiesteuer + BEHG, CO₂-Faktoren, Stromerlöse, Strafkosten, Referenz-Grenzkosten | von Hand |
| `airport_strands.yaml` | Netz auf Strangebene: HZ + West / Ost / Süd / Nord (Custodial) | erzeugt |
| `airport_network.yaml` | Feinnetz: 187 Knoten, 186 Leitungen (Baum), 54 Übergabestationen | erzeugt |
| `splits.yaml` | Train/Val/Test, rollierende Auswertung, Prognoseziele, MPC-Testwochen | von Hand |
| `dataset_manifest.yaml` | alle Dateien mit Zeilen, Zeitraum, SHA-256 | erzeugt |
| `docs/MODEL_SPEC.md` | Spezifikation MILP (Mengen, Parameter, Nebenbedingungen, Ziel) und Prognose | von Hand |
| `docs/DATA_DICTIONARY.md` | jede CSV-Spalte mit Einheit, Bedeutung, Qualität, Fehlanteil | erzeugt |
| `docs/ANNAHMEN_VOR_ORT.md` | **alle Annahmen mit ID, Wert, Quelle und Frage an AEM** (Vor-Ort-Termin) | von Hand |
| `docs/MARKET_API_SPEC.md` | Spezifikation der Markt-/Wetter-APIs für das neue Repo | von Hand |
| `data/airport_*.csv` | Zeitreihen (UTC, 15 min bzw. 1 h) | erzeugt |
| `data/external/` | Day-Ahead-Preise, CO₂-Intensität, DWD-Temperatur, Gas-Index (TTF-Proxy), Feiertage Bayern | extern |
| `data/stations.csv`, `data/meter_mapping.csv` | Stationen und Zählerzuordnung | von Hand |
| `tools/load_airport.py` | **Loader für das neue Repo** (nur pandas + pyyaml) | Code |
| `tools/build_airport_configs.py`, `airport_network.py`, `airport_timeseries.py`, `make_manifest.py` | Aufbereitung aus `RAW/` | Code (bleibt hier) |

**Zeitraum:** 13.11.2025 00:00 bis 12.11.2026 23:45 Ortszeit = 35.040 Viertelstunden. Zeitstempel in UTC, Intervallbeginn.

## Ins neue Repo übernehmen

Übernommen werden alle YAMLs, `data/`, `docs/` und `tools/load_airport.py`. `RAW/` und die übrigen Skripte bleiben hier.

```python
from load_airport import AirportData
d = AirportData("Airport")
X, y = d.forecast_frame("q_total_kw", "1h")      # Merkmale + Ziel
c_gas = d.fuel_price("erdgas")                    # Zeitreihe (indexed) oder Zahl (fixed)
y_train = d.split(y, "train")
units = d.milp_units()                            # Erzeuger mit Brennstoffkosten
nodes, pipes, stations = d.network_tables()
```

## Neu erzeugen (hier im CALION-Repo)

```bash
python configs/Airport/tools/build_airport_configs.py   # Netz + Zeitreihen + Strang-/Netz-YAML
python configs/Airport/tools/make_manifest.py           # Manifest + Data Dictionary
```
Benötigt: `pandas numpy openpyxl shapely>=2 scipy networkx pyyaml`.

## Wichtige Annahmen und Befunde

1. **Ökonomie:** Erdgas ist umschaltbar zwischen `indexed` (Gas-Index + Aufschläge) und `fixed` (`fuels.erdgas.price_model`). Pellets 70 €/MWh, Heizöl 140 €/MWh, Biogas 80 €/MWh. Die Datei `RAW/Datenakquise_eProNet_ökonomisch.xlsm` ist für den e-con-Standort **Memmingen-Nord** ausgefüllt (Hackschnitzel 3,3 MW, Gaskessel 13 MW, BHKW 200 kW). Für AEM übernommen sind nur standortunabhängige Werte: CO₂-Faktoren, Gaspreis 3,11 ct/kWh (ohne Umlagen), Stromtarif e-con. Sie sind mit `transfer: annahme` markiert. Ergänzt sind Energiesteuer und BEHG 2026 (Korridor 55–65 €/t, angesetzt 60 €/t).
2. **Pellets:** Die zwei Zähler messen dieselbe Wärme. Angesetzt ist ≈ 1,0 GWh/a, ohne Trend als Konstantleistung je Monat.
3. **Nord = Custodial-Strang**, seit 09/2025 aus Ost ausgegliedert; im Modell als getrennte Abgänge.
4. **Ost-Last ist rekonstruiert**, Nord vor dem 27.04.2026 ebenfalls. Die Herkunft steht in der Spalte `src_*`.
5. **Die Excel-Spalte „Strang“ ist nicht verlässlich.** Zugeordnet wird über die Netztopologie.
6. **Ost-Inkonsistenz:** Die nicht zuordenbaren Ost-Zähler sind mit Faktor 0,35 angesetzt, damit die Strangbilanz schließt.
7. **Netzverluste:** UA aus der Rohrgeometrie (EN 13941), ≈ 1,55 GWh/a bzw. 16 %.
8. **GIS:** Zwei Lücken habe ich überbrückt, 38 DN sind abgeleitet (`dn_source`). Die zweite DXF `#2026-11-25_FW-Netz_AEM.dxf` enthält dieselben Leitungen.

## Offene Punkte

Alle Annahmen und offenen Fragen stehen gesammelt in `docs/ANNAHMEN_VOR_ORT.md`. Die IDs (A01 …, B01 …, C01 …, D01 …) stehen auch als Kommentare in den YAMLs.
