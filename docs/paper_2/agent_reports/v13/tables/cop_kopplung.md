# COP-Kopplung der Wärmepumpe (nur gelesen und nachgerechnet, kein Solver, keine Modelländerung)

Alle Reihen aus der Eingangstabelle des Modells selbst (also mit dem 3-Stunden-Halten des Laders) und aus der COP-Funktion des Modells.

## Was in den COP eingeht

| Größe | Netzkanal Q | Heißkanal Q_hot | Ort |
|---|---|---|---|
| Senkenaustritt | Vorlaufreihe der HK-Stufe | Konstante 95 °C = min(122 °C, Speicherdecke 95 °C), alle Stufen | `scenario_runner.py:1038-1044` bzw. `:1060-1076` |
| Senkeneintritt (Rücklauf) | Konstante **60 °C** | Konstante **60 °C** | `Stadtbach_topo.yaml:855` (`Tsink_in_K: 333.15`), `cop_calculator.py:195` |
| Quelle | Abwärme `WRG_1_Celsius` (Ersatz Außenluft nur, wenn `WRG1Q_MW` = 0; kommt nicht vor) | dieselbe | `cop_wrapper.py:19-44`, `scenario_runner.py:1026-1030` |
| Quellenabkühlung / Grädigkeit | 20 K / 5 K | dieselbe | `Stadtbach_topo.yaml:856-857` |
| η / FQ | 0,75 / 0,10 | dieselbe | `Stadtbach_topo.yaml:865-866` |
| 99 °C (`Tsink_out_K`) | nicht benutzt (nur Rückfall ohne Reihe) | nicht benutzt | `cop_calculator.py:194, 216` |

Formel (`calion/models/cop_calculator.py:182-241`, `_calculate_analytical`), alle Temperaturen in K:

```
T_a = Senkenaustritt, T_r = Senkeneintritt = 333,15, T_q = Quelle, T_q2 = T_q - 20
L_s = LMTD(T_a, T_r)           L_q = LMTD(T_q, T_q2)
m   = 0,2*(T_a - T_q2 + 10) + 0,2*(T_a - T_r) + 0,016
w   = 0,0014*(T_a - T_q2 + 10) - 0,0015*(T_a - T_r) + 0,039
A   = L_s / (L_s - L_q)
B   = (1 + (m + 5)/L_s) / (1 + (m + 0,5*(T_q - T_q2) + 10)/(L_s - L_q))
COP = A * B * 0,75 * (1 - w) + 1 - 0,75 - 0,10        (unter 1,01: Ersatzwert 3,0; Obergrenze 12)
```

Strom: `P_el = Q_wrg/COP + Q_def/COP_def + Q_hot/COP_hot` (`heat_pump.py:256-260`; Q_def ist aus).

Kontrolle gegen die Läufe (größte Abweichung nachgerechnet gegen exportiert): SB-HK0-WP8-T0-none: 5.0e-05; SB-HK2-WP8-T0-none: 5.0e-05; SB-HK0-WP8-T146-source (P_el = Q/COP + Q_hot/COP_hot, MW): 5.7e-05; SB-HK2-WP8-T146-source (P_el = Q/COP + Q_hot/COP_hot, MW): 4.6e-05; SB-HK2RL40-WP8-T146-source (P_el = Q/COP + Q_hot/COP_hot, MW): 4.7e-05; SB-HK2RL35-WP8-T146-source (P_el = Q/COP + Q_hot/COP_hot, MW): 4.6e-05.

## COP-Reihen und SCOP nebeneinander

| Größe | HK0 | HK2 | HK2-RL40 | HK2-RL35 |
|---|---|---|---|---|
| Vorlauf, Jahresmittel [°C] | 99,9 | 70,2 | 70,2 | 70,2 |
| Rücklauf der Stufe [°C] | gemessen, Mittel 61,5 | 45 | 40 | 35 |
| Eingangsreihe COP, Mittel über 8.760 h | 2,919 | 3,756 | 3,756 | 3,756 |
| Heißkanal COP, Mittel | 3,008 | 3,008 | 3,008 | 3,008 |
| SCOP WP8, ohne Speicher | 2,853 | 3,651 | 3,589 | 3,574 |
| SCOP WP8, 146 MWh an der Quelle | 2,927 | 3,447 | 3,376 | 3,368 |
| SCOP WP8, 146 MWh am Hub (gleiche Anbindung, C3) | 2,849 | 3,640 | – | – |
| SCOP WP8, 146 MWh am Hub (unbeschränkt) | 2,849 | 3,637 | – | – |

Eingangsreihe HK2-RL40 und HK2-RL35 = HK2 (größte Abweichung 0.0e+00). Unterschiede im SCOP zwischen HK2, RL40 und RL35 kommen nur aus den Betriebsstunden.

## Falls der Rücklauf einginge (Wärmeprofil des HK2-Laufs festgehalten)

| Rechenweg | SCOP bei RL 45 (HK2) | SCOP bei RL 40 | Zuwachs RL40 gegen HK2 | Strom weniger [MWh/a] | bewertet zum Spotpreis [k€/a] |
|---|---|---|---|---|---|
| Modell (Senkeneintritt 60 °C) | 3,651 | 3,651 | 0,000 (0,0 %) | 0 | 0,0 |
| Rücklauf der Stufe als Senkeneintritt (45 / 40 °C) | 3,949 | 4,059 | +0,110 (+2,8 %) | 251 | 21,6 |
| Rücklauf nur in der mittleren Senkentemperatur (45 / 40 °C) | 4,005 | 4,144 | +0,140 (+3,5 %) | 309 | 26,2 |

Gegenüber dem heutigen Modell (Eintritt 60 °C) bräuchte RL40 bei sonst gleichem Betrieb 1 008 MWh/a weniger Strom (Rechenweg 2). HK0 zum Vergleich: SCOP 2,853 mit 60 °C, 2,836 mit dem Mittel des gemessenen Rücklaufs. Ohne Reaktion des Fahrplans.

Stunden mit Vorlauf unter der 60-°C-Konstanten: HK0 0, HK2 0, HK2RL40 0, HK2RL35 0.

## Heißkanal und Abwärmegrenze (Durchleiten an der Quelle)

Die Mengengrenze `Q_wrg <= WRG1Q_MW` (`heat_pump.py:334-337`) gilt nur für den Netzkanal. Für `Q_hot` gibt es nur die Leistungsgrenze `Q + Q_hot <= 8 MW` (`heat_pump.py:226-230`). Die Modellregel begrenzt die abgegebene Wärme; die Daten heißen „verfügbare Abwärmeleistung“. Darunter steht deshalb zusätzlich die Entnahme aus der Quelle.

| Größe | HK0-WP8-T0-none | HK2-WP8-T0-none | HK0-WP8-T146-source | HK2-WP8-T146-source | HK2RL40-WP8-T146-source | HK2RL35-WP8-T146-source | HK2-WP8-T146-hub-cap42 |
|---|---|---|---|---|---|---|---|
| Netzkanal über der Grenze, höchstens [MW] | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 |
| Heißkanal [GWh/a] | 0,00 | 0,00 | 18,00 | 11,62 | 11,73 | 11,58 | 0,00 |
| WP-Wärme ÜBER der Abwärmegrenze [GWh/a] | 0,00 | 0,00 | 4,67 | 6,52 | 6,08 | 5,77 | 0,00 |
| … in Stunden | 0 | 0 | 1 607 | 1 856 | 1 700 | 1 639 | 0 |
| physikalische Lesart: Entnahme aus der Quelle (Wärme minus Strom, beide Kanäle) ÜBER der Abwärme [GWh/a] | 0,00 | 0,00 | 1,86 | 3,03 | 2,82 | 2,66 | 0,00 |
| … in Stunden (physikalische Lesart) | 0 | 0 | 851 | 1 088 | 973 | 922 | 0 |
| Stunden mit Laden und Entladen zugleich | 0 | 0 | 1 092 | 746 | 693 | 614 | 0 |
| … davon Netzkanal an der Abwärmegrenze | – | – | 89,1 % | 99,5 % | 96,0 % | 99,8 % | – |
| … davon WP-Wärme über der Grenze | – | – | 91,2 % | 99,5 % | 97,3 % | 99,8 % | – |
| durchgeleitete Menge min(Qc, Qd) [GWh/a] | 0,00 | 0,00 | 2,72 | 2,33 | 2,15 | 1,99 | 0,00 |

