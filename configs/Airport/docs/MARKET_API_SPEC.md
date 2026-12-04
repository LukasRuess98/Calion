# Spezifikation: Markt- und Wetterdaten-Anbindung (für das neue Repo)

Dieses Dokument beschreibt, **was** das neue Repo für Preise, Emissionen und Wetter braucht und **wo** es die Daten herbekommt. Programmiert wird das Modul im neuen Repo. Die Endpunkte unten sind am 02.12.2026 getestet (✅) oder stammen aus der Dokumentation des Anbieters (📄).

---

## 1. Ziel

Ein Modul `market_api` liefert alle zeitabhängigen Marktgrößen in **einem Format**: einen `pandas.DataFrame` mit UTC-Index, Intervallbeginn, Einheit im Spaltennamen. Diese Spaltennamen sind identisch mit denen in `data/airport_external_15min.csv`. Damit arbeiten Prognose und MILP unverändert, egal ob die Daten aus der CSV (Trendjahr) oder live aus der API kommen.

| Spalte | Einheit | Verwendung |
|---|---|---|
| `price_da_eur_mwh` | €/MWh | Strom Day-Ahead DE-LU, 15 min → Erlös BHKW 1/2 |
| `co2_grid_g_kwh` | g/kWh | CO₂-Intensität Strommix → Bilanzierung |
| `gas_index_eur_mwh` | €/MWh | Gas-Index (THE) → `fuels.erdgas.indexed` |
| `t_out_dwd_c` | °C | Außentemperatur, gemessen (Training) |
| `t_out_fc_c` | °C | Außentemperatur, Prognose (MPC) – **neu** |

## 2. Schnittstelle (Vorschlag)

```python
fetch(source: str, start: datetime, end: datetime, kind: str = "actual") -> pd.DataFrame
#   source: "energy_charts" | "smard" | "entsoe" | "the" | "ttf_yahoo" | "brightsky" | "open_meteo"
#   kind:   "actual" (Vergangenheit) | "forecast" (für den MPC-Horizont)

get_inputs(start, end, mode="history"|"mpc", config=airport_economics.yaml) -> pd.DataFrame
#   liest die Quellen-Reihenfolge aus einer Config, fällt bei Fehlern auf die nächste Quelle zurück
#   und gibt das Format aus Abschnitt 1 zurück
```

Anforderungen:
- **Cache** je Quelle und Tag als Parquet/CSV (`cache/<source>/<YYYY-MM-DD>.parquet`); erneut geladen wird nur, wenn ein Tag fehlt oder noch vorläufig ist.
- **Zeit:** intern immer UTC. Zeitumstellung prüfen: 92/100 Viertelstunden am Umstellungstag sind korrekt.
- **Auflösung:** auf 15 min bringen. Stunden- und Tageswerte vorwärts füllen, Temperatur linear interpolieren.
- **Plausibilisierung:** Wertebereiche (Strom −500…4.000 €/MWh, Gas 0…400 €/MWh, Temperatur −30…45 °C), Lücken > 1 h melden.
- **Herkunftsspalte** `src_<größe>` (z. B. `energy_charts`, `fallback_smard`, `cache`).
- **Secrets** (ENTSO-E-Token) nur über Umgebungsvariablen, nie im Repo.
- **Lizenzhinweise** mitführen (energy-charts/SMARD: CC BY 4.0).

## 3. Quellen

### Strom Day-Ahead (Reihenfolge: energy-charts → SMARD → ENTSO-E)

| Quelle | Endpunkt | Zugang | Stand |
|---|---|---|---|
| energy-charts (Fraunhofer ISE) | `https://api.energy-charts.info/price?bzn=DE-LU&start=<ISO>&end=<ISO>` → `unix_seconds`, `price` | frei | ✅ im Trendjahr genutzt |
| energy-charts, Folgetag | `https://api.energy-charts.info/v2/price_next_day?bzn=DE-LU` | frei | 📄 (laut OpenAPI) |
| SMARD (BNetzA) | `https://www.smard.de/app/chart_data/4169/DE/index_quarterhour.json` → Liste der Zeitstempel, dann `…/4169/DE/4169_DE_quarterhour_<ts>.json` | frei | ✅ |
| ENTSO-E Transparency | `https://web-api.tp.entsoe.eu/api?securityToken=<TOKEN>&documentType=A44&in_Domain=10Y1001A1001A82H&out_Domain=10Y1001A1001A82H&periodStart=YYYYMMDDHHMM&periodEnd=…` (Python: `entsoe-py`) | frei, **Token** über Registrierung | ✅ erreichbar |

Zeitlogik MPC: Das Day-Ahead-Ergebnis für morgen ist ab ca. 13 Uhr bekannt. Für weiter entfernte Zeitpunkte im Horizont braucht der MPC eine **Strompreisprognose**. Vorschlag: zunächst eine einfache Profilfortschreibung, später ein eigenes Modell.

### CO₂-Intensität Strom

| Quelle | Endpunkt | Stand |
|---|---|---|
| energy-charts | `https://api.energy-charts.info/co2eq?country=de&start=…&end=…` → `co2eq`, `co2eq_forecast` | ✅ im Trendjahr genutzt |

### Gas (Reihenfolge: THE → TTF-Proxy)

| Quelle | Endpunkt | Zugang | Stand |
|---|---|---|---|
| **THE XML-Schnittstelle** (offiziell) | `https://datenservice.tradinghub.eu/XmlInterface/getXML.ashx?ReportId=<Report>&Start=DD-MM-YYYY&End=DD-MM-YYYY`; Reports laut Doku u. a. `PricesEnergyImbalancePreliminary` (vorläufig, aktueller Gastag) und „Finale Ausgleichsenergie“ (positiver/negativer Ausgleichsenergiepreis) | frei, **User-Agent Pflicht**, Abruffrequenz moderat halten | 📄 von hier gesperrt – auf deinem Rechner testen |
| TTF-Frontmonat (Proxy) | `https://query1.finance.yahoo.com/v8/finance/chart/TTF=F?period1=<unix>&period2=<unix>&interval=1d` | frei, inoffiziell, nur Forschung | ✅ im Trendjahr genutzt |
| EEX DataSource (THE Day-Ahead offiziell) | REST v2, API-Key | **kostenpflichtig** | – |

Hinweise:
- Die THE-Ausgleichsenergiepreise sind kein Day-Ahead-Preis. Sie liegen aber eng am Spotniveau und sind frei verfügbar. Für AEM ist der Preis maßgeblich, der im **Liefervertrag** steht (Annahme A01/A05) – danach die Quelle wählen.
- Der Gastag läuft von 06:00 bis 06:00 Uhr Ortszeit. Tageswerte darauf abbilden, nicht auf 00:00–24:00 Uhr.
- Die Gaspreis-Formel steht in der YAML: `c_gas(t) = gas_index_eur_mwh(t) + adders_total_eur_per_mwh` (`airport_economics.yaml`).

### Wetter

| Zweck | Quelle | Endpunkt | Stand |
|---|---|---|---|
| Messung (Training) | DWD 03244 Memmingen über Bright Sky | `https://api.brightsky.dev/weather?dwd_station_id=03244&date=…&last_date=…&tz=UTC` | ✅ im Trendjahr genutzt |
| Prognose (MPC) | DWD MOSMIX über Bright Sky | gleicher Endpunkt mit Datum in der Zukunft (liefert `observation_type: forecast`) | 📄 |
| Prognose, alternativ | Open-Meteo (ICON-D2/ICON-EU) | `https://api.open-meteo.com/v1/forecast?latitude=47.988&longitude=10.239&hourly=temperature_2m&models=icon_d2` | 📄 |

Für das Training von Prognosemodellen, die im MPC laufen, sollte man **archivierte Prognosen** verwenden (nicht die Messung), damit der Wetterprognosefehler realistisch ist. Bright Sky und Open-Meteo bieten historische Prognosen bzw. ein Archiv an – prüfen.

### Ohne API (in der YAML pflegen)
- BEHG-Preis (Korridor 55–65 €/t), Energiesteuer, Umlagen → einmal jährlich anpassen
- Pellets (DEPI-Monatspreis, nur als Tabelle), Heizöl, Rohbiogas → Vertragswerte (Annahmen A07–A09)
- EEG-Werte BHKW 2 → Vertrag/Zuschlag (A10)

## 4. Umsetzungsschritte im neuen Repo

1. `market_api/` mit je einer Datei pro Quelle (`energy_charts.py`, `smard.py`, `entsoe.py`, `the.py`, `ttf_yahoo.py`, `brightsky.py`), gemeinsamer Cache und Plausibilisierung.
2. Abgleich: `get_inputs(13.11.2025–12.11.2026, mode="history")` muss `data/airport_external_15min.csv` reproduzieren (Strom und CO₂ exakt, Gas bis auf die Quelle).
3. THE-Schnittstelle auf deinem Rechner testen und `gas_index_eur_mwh` von TTF auf THE umstellen. Den Unterschied der beiden Reihen dokumentieren.
4. MPC-Modus: Folgetag Day-Ahead + Gas + MOSMIX abrufen, für den Rest des Horizonts Fortschreibung bzw. Prognose ansetzen. Mit dem Ausgabezeitpunkt (`issued_at`) speichern, damit Läufe nachvollziehbar sind.
5. Tests mit gespeicherten Antworten (keine Live-Abfragen in Unit-Tests).
