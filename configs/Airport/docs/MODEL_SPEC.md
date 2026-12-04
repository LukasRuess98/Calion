# Airport AEM – Spezifikation für Prognose- und MILP-Modell

Dieser Ordner ist die **Datengrundlage** für zwei neue Modelle im neuen Repo:

1. ein **Wärmelast-Prognosemodell** (Stränge und Stationen, Punkt- und Quantilprognosen),
2. ein schlankes **Dispatch-MILP** für die Heizzentrale, das später im MPC läuft.

Hier steht, welche Daten es gibt und wie Modelle sie verwenden sollen. Programmiert werden die Modelle im neuen Repo. CALION ist dafür nicht nötig.

---

## 1. Was ins neue Repo kopiert wird

```
Airport/
├─ airport_plant.yaml        Erzeuger, Speicher, Verriegelungen, Biogas, EEG
├─ airport_economics.yaml    Brennstoffpreise, CO2, Stromerlöse, Strafkosten
├─ airport_strands.yaml      Netz auf Strangebene (HZ + 4 Stränge)
├─ airport_network.yaml      Feinnetz (187 Knoten, 186 Leitungen, 54 Stationen)
├─ splits.yaml               Train/Val/Test, rollierende Auswertung, Testwochen
├─ dataset_manifest.yaml     Dateien mit Prüfsummen
├─ data/                     Zeitreihen (CSV, UTC) + external/ (Preise, CO2, DWD, Feiertage)
├─ docs/                     MODEL_SPEC.md, DATA_DICTIONARY.md
└─ tools/load_airport.py     Loader (pandas + pyyaml) – direkt verwendbar
```
Die übrigen Skripte in `tools/` und der Ordner `RAW/` dienen nur der Aufbereitung und bleiben im CALION-Repo.

```python
from load_airport import AirportData
d = AirportData("Airport")
ts = d.timeseries("15min")          # Anlage + Stränge + extern
X, y = d.forecast_frame("q_total_kw", "1h")
units = d.milp_units()              # Erzeugertabelle mit Kosten
nodes, pipes, stations = d.network_tables()
```

---

## 2. Dispatch-MILP (Strangebene)

### Mengen und Zeit
- `T`: Zeitschritte mit Δt = 0,25 h (15 min); im MPC typischerweise 48 h Horizont = 192 Schritte
- `U` = {bhkw2, bhkw1, pellet, kessel1, kessel2, kessel3} → `airport_plant.yaml: units`
- `S` = {west, ost, sued, nord} → `airport_strands.yaml: strands`

### Parameter (Quelle → Schlüssel)
| Symbol | Bedeutung | Quelle |
|---|---|---|
| D_t | Wärmebedarf am Abgang HZ [kW] | `q_total_kw` (Prognose im MPC) |
| Q̄_u, Q_u | Nenn-/Mindestleistung | `units.<u>.q_th_nom_kw`, `min_load_q_th_kw` |
| P̄, P | el. Nenn-/Mindestleistung BHKW | `units.<u>.p_el_nom_kw`, `min_load_p_el_kw` |
| η_th, η_el | Wirkungsgrade (Hi) | `units.<u>.eta_th`, `eta_el` |
| c_f(t) | Brennstoffkosten inkl. Steuer und CO2 [€/MWh]; Erdgas wahlweise fix oder Index | `economics.fuels.<f>` (`price_model`), Loader `d.fuel_price(f)` |
| π_t | Day-Ahead-Preis [€/MWh] | `price_da_eur_mwh` |
| π_EEG | anzulegender Wert BHKW 2 (144,7 €/MWh) | `economics.electricity.chp_revenue.bhkw2` |
| A_t | Biogas-Verfügbarkeit (0/1) | `plant.biogas.availability_windows_local` |
| E̅ | Speicherkapazität 11,9 MWh (60→95 °C) | `plant.storage.tes` |
| c_start, T_up, T_down | Startkosten, Mindestlauf-/stillstandszeiten | `economics.operation_costs` |
| λ | Speicherverlust je Tag | `economics.operation_costs.storage_loss_per_day` |

### Variablen
`q_u,t ≥ 0` Wärme, `y_u,t ∈ {0,1}` Betrieb, `s_u,t ∈ {0,1}` Start, `p_t` el. Leistung BHKW,
`E_t` Speicherinhalt, `q⁺_t, q⁻_t` Laden/Entladen, `q^dump_t` Notkühler, `q^uns_t` ungedeckte Wärme.

### Nebenbedingungen
1. **Wärmebilanz HZ:** Σ_u q_u,t − q^dump_t − q⁺_t + q⁻_t + q^uns_t = D_t
2. **Leistungsgrenzen:** y·Q_u ≤ q_u,t ≤ y·Q̄_u. Pellet: 2 × 220 kW; ohne Daten zur Modulation 30 % Mindestlast annehmen.
3. **BHKW-Kopplung:** q_u,t = (η_th/η_el)·p_u,t und y·P ≤ p ≤ y·P̄. BHKW 2 läuft praktisch nur Ein/Aus bei Volllast (P_min = 1.290 kW_el).
4. **Biogas:** y_bhkw2,t ≤ A_t. Brennstoff = p/η_el. Jahresmengen 2–5 Mio. m³ (im MPC als Budget/Schattenpreis).
5. **Verriegelungen** (`plant.interlocks`):
   - y_bhkw2 + y_kessel2,biogas ≤ 1
   - y_kessel1 + y_kessel3 ≤ 1 (IL4/IL8)
   - y_kessel1 + y_kessel2 + y_kessel3 ≤ 2 (IL3)
   - y_kessel1,öl + y_kessel2 ≤ 1 (IL6)
   Für den Brennstoffmodus von K1/K2 je Brennstoff eine eigene Binärvariable.
6. **Takten:** Mindestlauf- und Mindeststillstandszeiten (Messung BHKW 2: Median 4 h an / 6 h aus; Kessel 3 taktet stark → Startkosten).
7. **Speicher:** E_{t+1} = E_t(1 − λΔt) + (q⁺ − q⁻)Δt, mit 0 ≤ E ≤ E̅ und E_T ≥ E_0. Verlustrate λ nicht bekannt, z. B. 0,5 %/d annehmen.
8. **Vorlauf:** konstant ~73 °C (keine Heizkurve), deshalb ist eine lineare Energiebilanz zulässig.

### Zielfunktion
min Σ_t Δt · [ Σ_u c_f(u)·q_u,t/η_th,u − r_t·p_t + c_dump·q^dump_t + c_uns·q^uns_t ] + Σ c_start·s_u,t

Strom-Erlös BHKW 2: r_t = max(π_t, π_EEG) bis zur Jahresgrenze (5.905 MWh_el), darüber π_t; Loader `d.chp_revenue_bhkw2()`. Im MPC die Restmenge bis Jahresende als Budget oder Schattenpreis führen. BHKW 1: r_t = π_t. Notkühler: c_dump = 1 €/MWh, ungedeckte Wärme c_uns = 1.000 €/MWh.

### Feinnetz-Erweiterung (optional)
- Knotenbilanz je Knoten aus `airport_network.yaml`; Stationslasten aus `airport_stations_1h.csv`.
- Leitungsverlust: q_loss = ua_w_k/2 · (T_VL + T_RL − 2·T_E), mit T_E = 10 °C. Bei konstantem Vorlauf ist das nahezu ein Parameter.
- Transportverzögerung über den Wasserinhalt `water_volume_m3` und Volumenstrom (Süd: Verweilzeit ≈ 3 h). Umsetzung z. B. mit Delay-Buckets.
- Strangebene: `rest_<strang>` bzw. `q_loss_model_<strang>_kw` sind die Verluste zwischen Abgang und Kunden.

### Validierung gegen den IST-Betrieb
Die Testwochen in `splits.yaml: mpc_test_weeks` nachrechnen und vergleichen mit:
- Erzeugung je Anlage (`q_bhkw2_kw`, `q_kessel3_kw` …)
- Starts
- Notkühlerwärme
- Speichertemperatur

Die IST-Priorität lautet bhkw2 > bhkw1 > pellet > kessel3 > kessel1 > kessel2.

---

## 3. Prognosemodell

| Punkt | Festlegung |
|---|---|
| Ziele | `q_total_kw`, Stränge `q_<strang>_kw`, gemessene Stationen (Liste in `splits.yaml`) |
| Auflösung / Horizont | 15 min (oder 1 h), 48 h, Ursprung täglich (später jede Stunde) |
| Merkmale | Außentemperatur DWD (`t_out_dwd_c`), Kalender (Wochentag, Feiertag BY, Stunde), Lags der Zielgröße |
| Wetter im Betrieb | Training mit gemessenem DWD-Wert; im MPC durch DWD-/MOSMIX-Prognose ersetzen |
| Splits | `splits.yaml` (Holdout + rollierend ab 01.01.2026) |
| Baselines | Persistenz (24 h), Wochenpersistenz (168 h), lineare Regression auf Gradtage |
| Metriken | MAE, RMSE, nMAE; für Quantile (q10…q90) Pinball-Loss und Abdeckung |
| Übergabe an MILP | Quantile als Szenarien bzw. Robustheitsband für D_t |

**Datenqualität bei Zielen:** Gemessen sind West, Süd, Nord ab 27.04.2026 und 10 Stationen. Ost ist rekonstruiert; die Herkunft steht in der Spalte `src_*`. Fehlermaße nur auf gemessenen Werten bilden.

---

## 4. Bekannte Datenprobleme

| Thema | Auswirkung | Umgang |
|---|---|---|
| Nur ein Jahr Daten | eine Heizperiode | rollierende Auswertung, keine Saisonüberanpassung |
| Strang Ost ohne Trend | Ost-Last rekonstruiert | Flag `src_ost`, bei AEM nachfordern |
| Pellets ohne Trend | Konstantleistung je Monat | `q_pellet_est_kw` nur für Bilanz verwenden |
| Excel-Ost > Strangzähler | Stationslasten Ost skaliert (Faktor 0,35) | Zuordnung mit AEM klären |
| Monatsbilanz Erzeuger/Netz | ±10 % je Monat, Jahr geschlossen | Netzseite als Wahrheit |
| Ökonomie-Daten | stammen von e-con MM-Nord | als Annahme markiert (`transfer`) |

## 5. Annahmen
Alle Parameter sind gesetzt (Startwerte). Jede Annahme hat eine ID und steht in `docs/ANNAHMEN_VOR_ORT.md` zur Klärung beim Vor-Ort-Termin. Markt- und Wetterdaten für den Live-Betrieb: `docs/MARKET_API_SPEC.md`.
