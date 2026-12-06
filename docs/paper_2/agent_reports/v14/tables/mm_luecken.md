# Memmingen-Datei: Stunden ohne Wert im Rechenjahr 2025 (gemessen, 2026-12-06)

Geschrieben für: Lukas, zur Entscheidung (A6), wie die Lücken der Memmingen-Verbraucher behandelt werden sollen.
Quelle: `data/Import_Data_Memmingen_epronet_cleaned.xlsx` (15-min-Werte, 2025-01-01 bis 2026-03-27), geladen mit dem Lader nach A1; gezählt sind Gitterstunden des Jahres 2025 (8.760 h), in denen die Datei für die Reihe **keinen einzigen** Wert hat. Der Lader bricht bei mehr als 2 solchen Stunden je benutzter Reihe ab.

27 Verbraucherreihen, davon 20 mit mehr als 2 fehlenden Stunden.

| Reihe | fehlende Stunden 2025 | Anteil | erste fehlende Stunde |
|---|---|---|---|
| V_22_demand_MWth | 8263 | 94.3 % | 2025-01-01 00:00 |
| V_15_demand_MWth | 4383 | 50.0 % | 2025-01-01 00:00 |
| V_25_demand_MWth | 1994 | 22.8 % | 2025-01-13 09:00 |
| V_17_demand_MWth | 1321 | 15.1 % | 2025-01-01 00:00 |
| V_18_demand_MWth | 1317 | 15.0 % | 2025-01-01 00:00 |
| V_5_demand_MWth | 1185 | 13.5 % | 2025-05-29 03:00 |
| V_24_demand_MWth | 350 | 4.0 % | 2025-03-20 11:00 |
| V_8_demand_MWth | 117 | 1.3 % | 2025-01-15 15:00 |
| V_16_demand_MWth | 111 | 1.3 % | 2025-01-25 14:00 |
| V_2_demand_MWth | 79 | 0.9 % | 2025-04-14 11:00 |
| V_11_demand_MWth | 73 | 0.8 % | 2025-03-11 09:00 |
| V_26_demand_MWth | 64 | 0.7 % | 2025-01-15 15:00 |
| V_12_demand_MWth | 43 | 0.5 % | 2025-01-15 15:00 |
| V_23_demand_MWth | 43 | 0.5 % | 2025-05-01 00:00 |
| V_14_demand_MWth | 41 | 0.5 % | 2025-01-03 07:00 |
| V_9_demand_MWth | 18 | 0.2 % | 2025-10-01 01:00 |
| V_3_demand_MWth | 14 | 0.2 % | 2025-08-11 15:00 |
| V_20_demand_MWth | 13 | 0.1 % | 2025-04-15 04:00 |
| V_7_demand_MWth | 9 | 0.1 % | 2025-02-12 20:00 |
| V_27_demand_MWth | 3 | 0.0 % | 2025-10-26 02:00 |
| V_4_demand_MWth | 2 | 0.0 % | 2025-08-27 12:00 |
| V_6_demand_MWth | 2 | 0.0 % | 2025-07-02 01:00 |
| V_10_demand_MWth | 1 | 0.0 % | 2025-10-26 02:00 |
| V_13_demand_MWth | 1 | 0.0 % | 2025-10-26 02:00 |
| V_19_demand_MWth | 1 | 0.0 % | 2025-10-26 02:00 |
| V_1_demand_MWth | 1 | 0.0 % | 2025-10-26 02:00 |
| V_21_demand_MWth | 1 | 0.0 % | 2025-10-26 02:00 |

Übrige benutzte Reihen (je 1 Stunde, jeweils `2025-10-26 02:00`, der Rückstellstunde der Zeitumstellung; unter der Grenze von 2 und vom Lader fortgeschrieben): WRG1Q MW, WRG1_Q_cap, WRG_1 °C, grid_co2_kg_MWh, outdoor_temp_C, strompreis_EUR_MWh, waermebedarf_MWth.
Die Stunde `2025-10-26 02:00` fehlt auch bei den Verbrauchern V_1, V_10, V_13, V_19, V_21 (je 1 Stunde).

Die Lücken sind bei V_22 (94,3 %) und V_15 (50,0 %) so groß, dass ein Fortschreiben keine Messung mehr ersetzt. Welche Behandlung sie bekommen (Null, Mittelwert, Streichen des Verbrauchers, Ersatz aus Nachbarn), ist deine Entscheidung.
