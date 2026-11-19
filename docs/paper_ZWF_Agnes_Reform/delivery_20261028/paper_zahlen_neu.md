# paper_zahlen_neu.md

Neuer Run-ID: `20261027T101549` (reale SMARD-Preise 2023/2024). Alter Run-ID (Referenz, Submission-Pack-Stand): `20260922T203807`.

Format: Kennzahl | Abschnitt im Paper | alt | neu | Quelle (CSV/Run-ID)

## 1. Preisdaten

| Kennzahl | Abschnitt im Paper | alt | neu | Quelle (CSV/Run-ID) |
|---|---|---|---|---|
| Mittelwert Day-Ahead 2023 [EUR/MWh] | §3 Daten / config.yaml | 37,67 | 95,18 | config.yaml `prices.provenance_note`, Run 20261027T101549 |
| Mittelwert Day-Ahead 2024 [EUR/MWh] | §3 Daten / config.yaml | 92,35 | 78,51 | config.yaml `prices.provenance_note`, Run 20261027T101549 |
| Fixpreis 2023 (Mittel+15 EUR/MWh) | §3 Daten | 52,67 | 110,18 | config.yaml `fixed_price`, Run 20261027T101549 |
| Fixpreis 2024 (Mittel+15 EUR/MWh) | §3 Daten | 107,35 | 93,51 | config.yaml `fixed_price`, Run 20261027T101549 |
| Negative Stunden 2023 [h] | §3 Daten (Datenqualitaet) | n/a (alte Reihe nicht geprueft) | 301 | config.yaml, Run 20261027T101549 |
| Negative Stunden 2024 [h] | §3 Daten (Datenqualitaet) | n/a (alte Reihe nicht geprueft) | 457 | config.yaml, Run 20261027T101549 |
| Standort->Jahr-Zuordnung | §3 Daten | unveraendert | food=2023, chemistry=2024, metal=2023, paper=2023 | config.yaml `sites.*.price_year` |

Quelle neu: SMARD (Bundesnetzagentur), Marktdatenmarktplatz, filter 4169 (Grosshandelspreise Day-Ahead), Region DE-LU, abgerufen 2026-10-27 ueber `https://www.smard.de/app/chart_data/4169/DE-LU/index_hour.json` + Wochenblock-Endpunkte. Quelle alt: Datenhalter-Lieferung (2023-Datei real 2019, 1:1 Stunde-des-Jahres remapped; 2024-Datei ohne gesicherte Primaerquelle, ~18% ueber SMARD-Jahresmittel 2024).

## 2. Kurzfassung (Spannweiten)

| Kennzahl | Abschnitt im Paper | alt | neu | Quelle (CSV/Run-ID) |
|---|---|---|---|---|
| LCOH_inc Spannweite (alle 16 Faelle) [EUR/MWh_th] | Kurzfassung | 30,68 - 58,51 | 45,01 - 58,51 | lcoh_inc.csv, Run 20261027T101549 |
| DeltaNetz Spannweite, Fixpreis [EUR/MWh_th] | Kurzfassung | -4,08 - +14,92 | +0,00 - +7,20 | interaction.csv/lcoh_inc.csv, Run 20261027T101549 |
| DeltaNetz Spannweite, Day-Ahead [EUR/MWh_th] | Kurzfassung | -8,46 - +15,08 | -0,05 - +11,33 | interaction.csv/lcoh_inc.csv, Run 20261027T101549 |

DeltaNetz je Standort (= LCOH_inc[AgNes] - LCOH_inc[StromNEV], gleiche Beschaffung):

| Standort | alt Fix | alt DA | neu Fix | neu DA |
|---|---|---|---|---|
| Lebensmittel | +14,92 | +15,08 | +3,86 | +8,50 |
| Chemie | +3,77 | +8,53 | +7,20 | +11,33 |
| Metall | -4,08 | -8,46 | +0,00 | -0,05 |
| Papier | +4,92 | +4,87 | +0,24 | +2,01 |

## 3. Tab. 2 (vollstaendig)

| Standort | Fall | alt LCOH_inc [EUR/MWh] | neu LCOH_inc [EUR/MWh] | alt C [kW] | neu C [kW] | alt P_max [kW] | neu P_max [kW] |
|---|---|---|---|---|---|---|---|
| Lebensmittel | StromNEV_Fix | 35,45 | 53,10 | n/a | n/a | 10.313,2 | 10.313,2 |
| Lebensmittel | StromNEV_DA | 30,68 | 48,44 | n/a | n/a | 10.313,2 | 10.313,2 |
| Lebensmittel | AgNes_Fix | 50,37 | 56,96 | 9.658,3 | 7.281,1 | 10.814,9 | 10.313,2 |
| Lebensmittel | AgNes_DA | 45,75 | 56,94 | 9.806,8 | 7.304,8 | 12.337,5 | 10.313,2 |
| Chemie | StromNEV_Fix | 53,29 | 49,86 | n/a | n/a | 6.440,3 | 6.546,5 |
| Chemie | StromNEV_DA | 48,52 | 45,01 | n/a | n/a | 6.634,4 | 6.813,7 |
| Chemie | AgNes_Fix | 57,06 | 57,06 | 4.971,5 | 4.971,5 | 6.440,3 | 6.440,3 |
| Chemie | AgNes_DA | 57,05 | 56,34 | 5.013,9 | 6.255,5 | 6.440,3 | 7.796,1 |
| Metall | StromNEV_Fix | 58,51 | 58,51 | n/a | n/a | 659,1 | 659,1 |
| Metall | StromNEV_DA | 58,51 | 58,51 | n/a | n/a | 659,1 | 659,1 |
| Metall | AgNes_Fix | 54,43 | 58,51 | 99,7 | 91,5 | 659,1 | 659,1 |
| Metall | AgNes_DA | 50,05 | 58,45 | 100,6 | 91,5 | 663,2 | 659,1 |
| Papier | StromNEV_Fix | 45,10 | 56,90 | n/a | n/a | 62.706,7 | 54.448,8 |
| Papier | StromNEV_DA | 40,23 | 55,00 | n/a | n/a | 63.205,0 | 54.448,8 |
| Papier | AgNes_Fix | 50,02 | 57,14 | 61.708,2 | 48.884,5 | 67.377,4 | 54.448,8 |
| Papier | AgNes_DA | 45,10 | 57,01 | 62.101,5 | 49.389,6 | 68.004,6 | 55.249,0 |

Quelle: lcoh_inc.csv / table03_core_results.md, Run 20261027T101549 (alt: Run 20260922T203807).

## 4. 15-min-Validierung (Chemie, Papier)

| Standort | alt P_max_60 [kW] | alt P_max_15 [kW] | neu P_max_60 [kW] | neu P_max_15 [kW] | neu Diff. P_max_15 vs. 60 [%] | alt LCOH_inc Delta [%] | neu LCOH_inc Delta [%] |
|---|---|---|---|---|---|---|---|
| Chemie | 6.440,3 | 6.449,3 | 7.796,1 | 7.766,8 | -0,38 | 0,04 | 0,03 |
| Papier | 68.004,6 | 68.504,7 | 55.249,0 | 55.735,9 | +0,88 | 0,11 | 0,05 |

Neu zusaetzlich (T11b-Fix, harte Invarianten): Grundlast-Invariante P_base_15>=P_base_60 erfuellt (beide Standorte: True); Dispatch-Konsistenz-Crosscheck (mechanische 15-min-Replikation des 1h-Optimaldispatches) erfuellt (beide Standorte: True); LCOH_inc-Abweichung < 2%-Toleranz eingehalten (beide Standorte).

Quelle: validation_15min_lcoh_inc.csv, Run 20261027T101549 (alt: Run 20260922T203807; alte Testlogik ohne Grundlast-Invariante/Crosscheck).

## 5. §5.1 Interaktion, EK-Wahl, Erzeugerkapazitaeten, Speicher, Struktur/Niveau

### 5a. Interaktionsterm delta_inter

| Standort | alt [EUR/MWh] | neu [EUR/MWh] |
|---|---|---|
| Lebensmittel | +0,16 | +4,64 |
| Chemie | +4,76 | +4,12 |
| Metall | -4,38 | -0,05 |
| Papier | -0,05 | +1,77 |

Quelle: interaction.csv, Run 20261027T101549 (alt: Run 20260922T203807).

### 5b. EK-Wahl und Erzeugerkapazitaeten (AgNes, Day-Ahead, Konfiguration ELEC)

| Standort | alt HP [kW] | alt EK [kW] | alt GB [kW] | alt TES [kWh] | neu HP [kW] | neu EK [kW] | neu GB [kW] | neu TES [kWh] |
|---|---|---|---|---|---|---|---|---|
| Lebensmittel | 9.420,0 | 0,0 | 4.417,5 | 7.252,2 | 113,4 | 753,2 | 14.045,1 | 3.916,6 |
| Chemie | 281,6 | 9,1 | 8.741,0 | 9.564,0 | 4.645,2 | 19,6 | 8.185,4 | 1.926,8 |
| Metall | 39,9 | -0,0 | 61,7 | 51,9 | -0,0 | 7,9 | 100,8 | 29,9 |
| Papier | 40.667,4 | 966,2 | 10.356,4 | 29.617,2 | 2.400,5 | 2.428,7 | 51.316,3 | 4.857,3 |

Quelle: kpi_s1_s4.parquet (x_hp_kw/x_ek_kw/x_gb_kw/x_tes_kwh), Run 20261027T101549 (alt: Run 20260922T203807).

### 5c. Design-Deltas StromNEV->AgNes (d_hp/d_ek/d_gb/d_tes)

| Standort | alt d_hp [kW] | alt d_gb [kW] | alt d_tes [kWh] | neu d_hp [kW] | neu d_gb [kW] | neu d_tes [kWh] |
|---|---|---|---|---|---|---|
| Lebensmittel | -969,4 | +765,6 | -490,5 | -7.830,0 | +7.830,0 | -0,0 |
| Chemie | -4.850,5 | +3.435,7 | +1.379,5 | -5.504,6 | +3.754,2 | +1.379,5 |
| Metall | +38,0 | -40,9 | +8,8 | +0,0 | +0,0 | +0,0 |
| Papier | -634,3 | +1.455,2 | -14.671,2 | -7.467,6 | +7.467,6 | +0,0 |

(d_ek = 0,0 in allen Faellen, alt und neu; nicht tabelliert.)
Quelle: design_deltas.csv, Run 20261027T101549 (alt: Run 20260922T203807).

### 5d. Speicher (TES)-Wert: TOTEX-Reduktion ELEC vs. ELEC_noTES (AgNes, Day-Ahead)

| Standort | alt Einsparung [EUR] | alt Einsparung [%] | alt LCOH-Reduktion [EUR/MWh_th] | neu Einsparung [EUR] | neu Einsparung [%] | neu LCOH-Reduktion [EUR/MWh_th] |
|---|---|---|---|---|---|---|
| Lebensmittel | 16.721 | 0,1833 | 0,2228 | 2.430 | 0,0190 | 0,0324 |
| Chemie | 6.577 | 0,0678 | 0,1230 | 1.179 | 0,0130 | 0,0220 |
| Metall | 84 | 0,0543 | 0,3293 | 21 | 0,0092 | 0,0810 |
| Papier | 43.741 | 0,1215 | 0,1879 | 2.687 | 0,0049 | 0,0115 |

Quelle: kpi_s1_s4.parquet (Konfigurationen ELEC vs. ELEC_noTES, totex_eur, q_useful_mwh), Run 20261027T101549 (alt: Run 20260922T203807). Vorzeichen in beiden Laeufen durchgaengig TES>=ELEC_noTES (TES senkt TOTEX), kein Vorzeichenwechsel.

### 5e. Struktur-/Niveau-Dekomposition 00->10 (cost_evaluate=mech, cost_redispatch=disp, cost_10_optimize=design)

| Standort | alt delta_total [EUR] | alt pct_mech | alt pct_disp | alt pct_design | neu delta_total [EUR] | neu pct_mech | neu pct_disp | neu pct_design |
|---|---|---|---|---|---|---|---|---|
| Lebensmittel | +2.598.231 | +103,59% | -3,04% | -0,55% | +1.816.206 | +133,16% | -15,30% | -17,85% |
| Chemie | +1.388.173 | +129,03% | -5,03% | -24,00% | +1.595.257 | +120,69% | -2,78% | -17,91% |
| Metall | -21.814 | -34,27% | +129,51% | +4,76% | -20.776 | -35,98% | +135,98% | +0,00% |
| Papier | +3.007.492 | +100,75% | -0,34% | -0,41% | +1.918.410 | +129,49% | -13,21% | -16,28% |

Quelle: decomposition.csv, Run 20261027T101549 (alt: Run 20260922T203807).

## 6. §5.2 Regelabweichung

### 6a. Regel vs. realisierte AgNes-Kapazitaet (realisierter Netzbezug, Day-Ahead)

| Standort | alt C_Regel [kW] | alt C_LP [kW] | alt Abw. [%] | alt Richtung | neu C_Regel [kW] | neu C_LP [kW] | neu Abw. [%] | neu Richtung |
|---|---|---|---|---|---|---|---|---|
| Lebensmittel | 7.281,1 | 9.806,8 | 34,69 | höher | 7.281,1 | 7.304,8 | 0,33 | höher |
| Chemie | 4.971,5 | 5.013,9 | 0,85 | höher | 4.971,5 | 6.255,5 | 25,83 | höher |
| Metall | 91,5 | 100,6 | 9,94 | höher | 91,5 | 91,5 | 0,00 | niedriger |
| Papier | 48.884,5 | 62.101,5 | 27,04 | höher | 48.884,5 | 49.389,6 | 1,03 | höher |

Worst-Standort (groesste |Abweichung|): alt = food (34,69%); neu = chemistry (25,83%).

### 6b. KKT-Konsistenz-Check (Regel auf praeelektrifiziertem/realisiertem Lastgang)

| Standort | alt Abw. [%] | neu Abw. [%] |
|---|---|---|
| Lebensmittel | 0,0000 | 0,0000 |
| Chemie | 0,0000 | 0,0000 |
| Metall | 0,0000 | 0,0000 |
| Papier | 0,0000 | 0,0000 |

**OFFEN:** Kostenwirkung bei C=C_Regel (vs. C_opt) war in keinem der beiden Runs Teil des automatisierten Kampagnenlaufs (kein regel_cost_*.csv in outputs/20260922T203807 oder outputs/20261027T101549). Erfordert dedizierte Side-Computation (C fest auf C_Regel, Dispatch frei, mode=redispatch-aehnlich). Nicht in diesem Lauf berechnet.

Quelle: rule_validation.csv, rule_kkt_consistency_check.csv, Run 20261027T101549 (alt: Run 20260922T203807).

## 7. §5.3 S5-Sweep (72 Laeufe, alpha x f x {fix,dayahead} x 4 Standorte)

| Kennzahl | alt | neu |
|---|---|---|
| Bestellquote C/P_max Spannweite | 0,1090 - 0,9878 | 0,1097 - 0,9254 |
| theta<=1: n Laeufe gesamt / n mit C/Pmax>=98% | 48 / 1 | 48 / 0 |
| theta>1: n Laeufe gesamt / n mit C/Pmax>=98% | 24 / 0 | 24 / 0 |
| Max. Speicherkapazitaets-Abweichung ueber Sweep (ueber alle Standorte) [% von max] | 81,5 | 100,0 |

Speicherkapazitaets-Abweichung je Standort (min/max x_tes_kwh ueber die 72 Laeufe, Abweichung in % des Max.):

| Standort | alt min [kWh] | alt max [kWh] | alt Abw. [%] | neu min [kWh] | neu max [kWh] | neu Abw. [%] |
|---|---|---|---|---|---|---|
| Lebensmittel | 3.916,6 | 7.252,2 | 46,0 | -0,0 | 3.916,6 | 100,0 |
| Chemie | 6.834,5 | 9.940,5 | 31,2 | 1.377,8 | 9.940,5 | 86,1 |
| Metall | 29,9 | 51,9 | 42,5 | 20,4 | 29,9 | 31,7 |
| Papier | 7.012,0 | 37.925,0 | 81,5 | 2.851,6 | 6.486,2 | 56,0 |

Erzeuger-Ranking-Stabilitaet ueber den 72-Lauf-Sweep (Anzahl unterschiedlicher Kapazitaets-Rangfolgen HP/EK/GB je Standort):

| Standort | alt n verschiedene Rankings | neu n verschiedene Rankings |
|---|---|---|
| Lebensmittel | 1 | 2 |
| Chemie | 1 | 1 |
| Metall | 1 | 2 |
| Papier | 1 | 2 |

Erzeuger-Ranking-Stabilitaet unter +-10% Lastsensitivitaet (S9, separat vom S5-Sweep):

| Standort | alt n verschiedene Rankings (von 2 Laeufen) | neu n verschiedene Rankings (von 2 Laeufen) |
|---|---|---|
| Lebensmittel | 1 | 1 |
| Chemie | 1 | 1 |
| Metall | 1 | 1 |
| Papier | 1 | 2 |

DeltaNetz-Vorzeichen-Stabilitaet ueber die 9 alpha x f-Kombinationen (je 2 Beschaffungsarten = 18 Faelle je Standort):

| Standort | alt n+ / n- (von 18) | alt durchgaengig gleiches Vorzeichen | neu n+ / n- (von 18) | neu durchgaengig gleiches Vorzeichen |
|---|---|---|---|---|
| Lebensmittel | 18/0 | True | 18/0 | True |
| Chemie | 18/0 | True | 18/0 | True |
| Metall | 0/18 | True | 0/18 | True |
| Papier | 18/0 | True | 17/1 | False |

alpha x f-Kombinationen (9, je Standort x2 Beschaffung = 18): [[0.3, 2.0], [0.3, 2.75], [0.3, 3.5], [0.45, 2.0], [0.45, 2.75], [0.45, 3.5], [0.6, 2.0], [0.6, 2.75], [0.6, 3.5]]

Quelle: kpi_s5_alpha_f.parquet, kpi_s9_demand_sensitivity.parquet, Run 20261027T101549 (alt: Run 20260922T203807).

## 8. §5.4 Break-even-Gaspreise

| Standort | Regime | alt Breakeven Gas [EUR/MWh] | neu Breakeven Gas [EUR/MWh] | alt Breakeven CO2 [EUR/t] | neu Breakeven CO2 [EUR/t] |
|---|---|---|---|---|---|
| Lebensmittel | stromnev | 13,08 | 27,90 | kein Breakeven | 9,76 |
| Lebensmittel | agnes | 26,82 | 29,90 | kein Breakeven | 19,68 |
| Chemie | stromnev | 26,90 | 24,30 | kein Breakeven | kein Breakeven |
| Chemie | agnes | 32,00 | 36,56 | 30,16 | 52,90 |
| Metall | stromnev | kein Breakeven | kein Breakeven | kein Breakeven | kein Breakeven |
| Metall | agnes | 28,13 | kein Breakeven | 10,85 | kein Breakeven |
| Papier | stromnev | 22,02 | 31,97 | kein Breakeven | 30,01 |
| Papier | agnes | 26,69 | 35,28 | kein Breakeven | 46,43 |

| Kennzahl | alt | neu |
|---|---|---|
| Gas-Breakeven gefunden (von 8 Standort x Regime) | 7/8 | 6/8 |
| davon Gas-Breakeven < 38 EUR/MWh (Referenzgaspreis) | 7 | 6 |
| CO2-Breakeven gefunden (von 8 Standort x Regime) | 2/8 | 5/8 |

Faelle ohne Breakeven im durchsuchten Bereich (alt):
- Lebensmittel, stromnev, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=1.097.381,2, f_hi=7.420.586,8)
- Lebensmittel, agnes, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=9.244,7, f_hi=6.264.152,5)
- Chemie, stromnev, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=1.341,9, f_hi=3.966.614,1)
- Metall, stromnev, gas: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=24,0, f_hi=22,5)
- Metall, stromnev, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=23,8, f_hi=23,0)
- Papier, stromnev, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=1.216.447,5, f_hi=20.917.863,8)
- Papier, agnes, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=60.604,0, f_hi=19.926.066,1)

Faelle ohne Breakeven im durchsuchten Bereich (neu):
- Chemie, stromnev, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=113.678,1, f_hi=4.371.130,2)
- Metall, stromnev, gas: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=23,1, f_hi=208,1)
- Metall, agnes, gas: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=23,9, f_hi=1.739,4)
- Metall, stromnev, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=23,6, f_hi=52,5)
- Metall, agnes, co2: ELEC immer guenstiger als GAS (kein Breakeven im gesamten Suchbereich) (f_lo=29,2, f_hi=516,6)

Quelle: breakeven.csv, breakeven_shift.csv, Run 20261027T101549 (alt: Run 20260922T203807). Suchbereich Gas: [5,150] EUR/MWh (Standard) bzw. [5,400] fuer CO2 [EUR/t] laut lo/hi-Spalten.
