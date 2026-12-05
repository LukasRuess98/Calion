# Eingangsdaten: Tabelle des Modells gegen Eingangsdatei (nur gelesen, kein Solver, keine Modelländerung)

Ursache: `calion/utils/xlsx.py:55-56` rechnet die Datumsseriennummern ohne Runden um; `calion/io/loader.py` (`_resample_regular`) sucht jeden Rasterzeitpunkt exakt und schreibt sonst den letzten Wert fort.

## SB (Zeitschritt der Datei: 60 min)

Knotenbedarf der Tabelle: 639,973 GWh; Jahresbedarf in den Läufen: 639,973 GWh. Verbraucherspalten mit mehr als 5 % fehlenden Werten in der Datei: keine.

Zeitstempel 2025 mit dem Leser des Modells: 8 760, davon nicht auf einer ganzen Sekunde: 5 840 (66,7 %).

| Reihe | Summe Datei | Summe Modell | Max Datei | Max Modell | mittl. Abweichung je h | Mittel Datei | Stunden abweichend | 3-h-Blöcke konstant Modell | … Datei (Stundenmittel) |
|---|---|---|---|---|---|---|---|---|---|
| Wärmebedarf Knoten [MW] | 640 351 | 639 973 | 200,72 | 195,29 | 2,81 | 73,10 | 66,6 % | 100,0 % | 0,0 % |
| Strompreis [€/MWh] | 782 473 | 781 197 | 583,40 | 473,28 | 11,78 | 89,32 | 66,5 % | 100,0 % | 0,1 % |
| CO₂ Netzstrom [kg/MWh] | 2 434 662 | 2 434 411 | 562,69 | 558,97 | 15,61 | 277,93 | 66,7 % | 100,0 % | 0,0 % |
| Außentemperatur [°C] | 75 121 | 75 092 | 31,50 | 31,30 | 0,72 | 8,58 | 62,9 % | 100,0 % | 1,8 % |
| Abwärmeleistung [MW] | 68 684 | 68 756 | 11,73 | 11,67 | 0,41 | 7,84 | 66,6 % | 100,0 % | 0,0 % |
| Abwärmetemperatur [°C] | 365 364 | 365 397 | 44,65 | 44,65 | 0,41 | 41,71 | 65,7 % | 100,0 % | 0,0 % |

| Preisspanne je Tag, Jahresmittel [€/MWh] | Datei | Modell |
|---|---|---|
| höchste minus tiefste Stunde | 124,1 | 102,7 (-17 %) |
| Mittel der 4 höchsten minus Mittel der 4 tiefsten | 100,4 | 93,6 (-7 %) |

## MM (Zeitschritt der Datei: 15 min)

Knotenbedarf der Tabelle: 9,433 GWh; Jahresbedarf in den Läufen: 9,433 GWh. Verbraucherspalten mit mehr als 5 % fehlenden Werten in der Datei: `V_22_demand_MWth` 94,3 %, `V_15_demand_MWth` 50,0 %, `V_25_demand_MWth` 26,5 %, `V_5_demand_MWth` 17,6 %, `V_17_demand_MWth` 15,1 %, `V_18_demand_MWth` 15,0 %, `V_24_demand_MWth` 5,5 %.

Zeitstempel 2025 mit dem Leser des Modells: 35 032, davon nicht auf einer ganzen Sekunde: 23 354 (66,7 %).

| Reihe | Summe Datei | Summe Modell | Max Datei | Max Modell | mittl. Abweichung je h | Mittel Datei | Stunden abweichend | 3-h-Blöcke konstant Modell | … Datei (Stundenmittel) |
|---|---|---|---|---|---|---|---|---|---|
| Wärmebedarf Knoten [MW] | 9 567 | 9 433 | 4,36 | 4,27 | 0,18 | 1,09 | 100,0 % | 100,0 % | 0,0 % |
| Strompreis [€/MWh] | 782 473 | 781 753 | 583,40 | 473,28 | 14,17 | 89,32 | 74,9 % | 100,0 % | 0,1 % |
| CO₂ Netzstrom [kg/MWh] | 2 434 662 | 2 434 073 | 562,69 | 560,48 | 21,04 | 277,93 | 100,0 % | 100,0 % | 0,0 % |
| Außentemperatur [°C] | 75 121 | 75 092 | 31,50 | 31,30 | 0,72 | 8,58 | 62,9 % | 100,0 % | 1,8 % |
| Abwärmeleistung [MW] | 68 684 | 68 030 | 11,73 | 12,25 | 0,65 | 7,84 | 100,0 % | 100,0 % | 0,0 % |
| Abwärmetemperatur [°C] | 365 364 | 365 008 | 44,65 | 45,40 | 0,80 | 41,71 | 99,0 % | 100,0 % | 0,0 % |

| Preisspanne je Tag, Jahresmittel [€/MWh] | Datei | Modell |
|---|---|---|
| höchste minus tiefste Stunde | 124,1 | 103,4 (-17 %) |
| Mittel der 4 höchsten minus Mittel der 4 tiefsten | 100,4 | 94,4 (-6 %) |

## Nebenbefund: standortgebundene Reihen in beiden Eingangsdateien (Stundenmittel 2025)

| Reihe | Stunden identisch SB = MM (auf 0,01) | Mittel SB | Mittel MM |
|---|---|---|---|
| Außentemperatur | 100,0 % | 8,58 | 8,58 |
| Abwärmeleistung | 100,0 % | 7,84 | 7,84 |
| Abwärmetemperatur | 100,0 % | 41,71 | 41,71 |

## Alle Läufe (runs_v12.csv und runs_v13.csv): Anteil konstanter 3-h-Blöcke in `dispatch_hourly.csv`

| Lauf | Wärmebedarf | Strompreis | CO₂ | Jahresbedarf [GWh] |
|---|---|---|---|---|
| MM-HK0-WP0-T0-none | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK0-WP0-T14-hub | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK0-WP1-T0-none | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK0-WP1-T14-hub | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK0-WP1-T14-source | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK2-WP0-T0-none | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK2-WP0-T14-hub | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK2-WP1-T0-none | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK2-WP1-T14-hub | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| MM-HK2-WP1-T14-source | 100,0 % | 100,0 % | 100,0 % | 9,433 |
| SB-HK0-WP0-T0-none | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK0-WP0-T146-hub | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK0-WP8-T0-none | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK0-WP8-T146-hub | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK0-WP8-T146-hub-cap25 | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK0-WP8-T146-source | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2-WP0-T0-none | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2-WP0-T146-hub | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2-WP8-T0-none | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2-WP8-T146-hub | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2-WP8-T146-hub-cap42 | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2-WP8-T146-source | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2RL35-WP0-T0-none | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2RL35-WP8-T0-none | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2RL35-WP8-T146-source | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2RL40-WP0-T0-none | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2RL40-WP8-T0-none | 100,0 % | 100,0 % | 100,0 % | 639,973 |
| SB-HK2RL40-WP8-T146-source | 100,0 % | 100,0 % | 100,0 % | 639,973 |

