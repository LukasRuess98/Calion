# Alt gegen neu: v13 gegen v14 je vergleichbarem Punkt

Erzeugt von `scripts/paper_2/v14_eval.py` (ohne Solver). v13 = `runs_v12.csv` überlagert von `runs_v13.csv` (Eingänge 3 h gehalten, Wärmequellenlimit auf Ausgangsbasis, COP an der Zuleitungstemperatur); v14 = `runs_v14.csv` (Datenfix A1, Quellgrenze A2, COP-Senkeneintritt A3, einheitlicher Anschluss A5). Intervalle: Differenz zweier unabhängiger zertifizierter Intervalle, Δ = [unten₁₄ − oben₁₃; oben₁₄ − unten₁₃]; „aufgelöst“ = Δ enthält die 0 nicht. Positive Δ der TAC = v14 teurer.

**Was die Punkte isolieren (ohne weiteren Solver nicht feiner trennbar):** WP0-T0 hat weder Wärmepumpe noch Speicher → die Änderung ist **allein der Datenfix** (A1). WP8-T0 trägt zusätzlich den Modellfix der Wärmepumpe (A2, A3). Speicherpunkte tragen zusätzlich den einheitlichen Anschluss (A5; v13: je Punkt 94,9 / 146 MW, v14: 50 MW), dessen Wirkung vom Modellfix nicht getrennt werden kann, ohne neu zu rechnen. Der **Modellfix** ist daher am sichtbarsten als Änderung des Wärmepumpenwerts S_W gegenüber der Datenfix-Änderung der WP0-Punkte.

**Gültigkeit der v13-Zahlen:** alle v13-Werte stammen aus 3 h gehaltenen Eingängen und gelten als überholt; dieser Vergleich zeigt, *wie groß* der Unterschied ist, nicht dass v13 ein Referenzwert wäre. Memmingen ist nicht neu gerechnet (gesperrt) und fehlt.

## A  Zielfunktion (TAC) je Punkt

| Punkt | wrg_unit_unconfirmed | was der Punkt isoliert | Anschluss v13 → v14 [MW] | TAC v13 [M€/a] | TAC v14 [M€/a] | Δ TAC v14 − v13 [M€/a] | aufgelöst | Δ bester Wert (UB) [k€/a] |
|---|---|---|---|---|---|---|---|---|
| SB-HK0-WP0-T0-none | no_hp | nur Datenfix (A1) | – | [23.220; 23.242] | [23.099; 23.121] | [-0.143; -0.099] | ja | -121.1 |
| SB-HK0-WP0-T146-hub | no_hp | Datenfix (A1) + einheitlicher Anschluss 50 MW (A5) | 94.9 → 50.0 | [23.148; 23.185] | [22.925; 22.965] | [-0.260; -0.184] | ja | -220.2 |
| SB-HK0-WP8-T0-none | confirmed | Datenfix (A1) + Modellfix Wärmepumpe (A2 Quellgrenze, A3 COP-Senkeneintritt) | – | [23.114; 23.133] | [22.935; 22.955] | [-0.198; -0.159] | ja | -178.2 |
| SB-HK0-WP8-T146-hub | confirmed | Datenfix (A1) + Modellfix (A2, A3) + Anschluss 50 MW (A5) | 94.9 → 50.0 | [23.076; 23.116] | [22.799; 22.864] | [-0.316; -0.212] | ja | -251.7 |
| SB-HK0-WP8-T146-source | confirmed | Datenfix (A1) + Modellfix (A2, A3) + Anschluss 50 MW (A5) | 146.0 → 50.0 | [23.541; 23.555] | [22.990; 23.001] | [-0.565; -0.540] | ja | -553.7 |
| SB-HK2-WP0-T0-none | no_hp | nur Datenfix (A1) | – | [24.669; 24.705] | [24.559; 24.599] | [-0.146; -0.070] | ja | -106.4 |
| SB-HK2-WP0-T146-hub | no_hp | Datenfix (A1) + einheitlicher Anschluss 50 MW (A5) | 146.0 → 50.0 | [24.757; 24.760] | [24.216; 24.219] | [-0.543; -0.538] | ja | -540.4 |
| SB-HK2-WP8-T0-none | confirmed | Datenfix (A1) + Modellfix Wärmepumpe (A2 Quellgrenze, A3 COP-Senkeneintritt) | – | [24.016; 24.051] | [23.748; 23.781] | [-0.304; -0.235] | ja | -270.8 |
| SB-HK2-WP8-T146-hub | confirmed | Datenfix (A1) + Modellfix (A2, A3) + Anschluss 50 MW (A5) | 146.0 → 50.0 | [24.172; 24.181] | [23.491; 23.502] | [-0.691; -0.670] | ja | -679.1 |
| SB-HK2-WP8-T146-source | confirmed | Datenfix (A1) + Modellfix (A2, A3) + Anschluss 50 MW (A5) | 146.0 → 50.0 | [24.247; 24.265] | [23.806; 23.823] | [-0.459; -0.423] | ja | -441.9 |
| SB-HK2RL35-WP0-T0-none | no_hp | nur Datenfix (A1) | – | [22.932; 22.953] | [22.809; 22.836] | [-0.144; -0.096] | ja | -117.0 |
| SB-HK2RL35-WP0-T146-hub | no_hp | Datenfix (A1) + einheitlicher Anschluss 50 MW (A5) | – | – | – | **v13 fehlt** | – | – |
| SB-HK2RL35-WP8-T0-none | confirmed | Datenfix (A1) + Modellfix Wärmepumpe (A2 Quellgrenze, A3 COP-Senkeneintritt) | – | [22.571; 22.598] | [22.261; 22.289] | [-0.337; -0.282] | ja | -309.2 |
| SB-HK2RL35-WP8-T146-hub | confirmed | Datenfix (A1) + Modellfix (A2, A3) + Anschluss 50 MW (A5) | – | – | – | **v13 fehlt** | – | – |
| SB-HK2RL40-WP0-T0-none | no_hp | nur Datenfix (A1) | – | [23.338; 23.360] | [23.217; 23.242] | [-0.144; -0.096] | ja | -118.2 |
| SB-HK2RL40-WP8-T0-none | confirmed | Datenfix (A1) + Modellfix Wärmepumpe (A2 Quellgrenze, A3 COP-Senkeneintritt) | – | [22.922; 22.951] | [22.636; 22.676] | [-0.315; -0.247] | ja | -275.0 |

## B  Abgeleitete Größen: Wärmepumpenwert, Speicherwert, Interaktion (k€/a)

| Größe | HK | Standort | WP | v13 | v14 | Δ (v14 − v13) | aufgelöst | Bemerkung |
|---|---|---|---|---|---|---|---|---|
| Wärmepumpenwert S_W (WP8 gegen WP0, ohne Speicher) | HK0 |  | 8 | [87.3; 127.8] | [144.1; 185.4] | [16.4; 98.1] | ja | A2 + A3 wirken auf WP8; Datenfix auf beide |
| Wärmepumpenwert S_W (WP8 gegen WP0, ohne Speicher) | HK2 |  | 8 | [617.4; 689.3] | [778.6; 851.0] | [89.3; 233.6] | ja | A2 + A3 wirken auf WP8; Datenfix auf beide |
| Wärmepumpenwert S_W (WP8 gegen WP0, ohne Speicher) | HK2RL40 |  | 8 | [387.6; 438.1] | [540.9; 606.1] | [102.8; 218.5] | ja | A2 + A3 wirken auf WP8; Datenfix auf beide |
| Wärmepumpenwert S_W (WP8 gegen WP0, ohne Speicher) | HK2RL35 |  | 8 | [334.3; 382.2] | [520.5; 575.0] | [138.2; 240.7] | ja | A2 + A3 wirken auf WP8; Datenfix auf beide |
| Speicherwert S_T (ii) | HK0 | hub | 0 | [35.3; 93.7] | [134.2; 196.2] | [40.5; 160.8] | ja | Anschluss v13 94.9 MW, genutzt 94.9 MW |
| Speicherwert S_T (ii) | HK0 | hub | 8 | [-1.5; 57.3] | [71.5; 155.4] | [14.2; 156.9] | ja | Anschluss v13 94.9 MW, genutzt 94.9 MW |
| Speicherwert S_T (ii) | HK0 | source | 0 | [-186.6; -143.3] | [-185.6; -141.7] | [-42.3; 44.8] | nein | Anschluss v13 146.0 MW (analytische Ecke) |
| Speicherwert S_T (ii) | HK0 | source | 8 | [154.3; 186.9] | [-15.3; 15.8] | [-202.2; -138.5] | ja | Anschluss v13 146.0 MW, genutzt 24.9 MW |
| Speicherwert S_T (ii) | HK2 | hub | 0 | [174.3; 212.9] | [340.0; 382.4] | [127.0; 208.2] | ja | Anschluss v13 146.0 MW, genutzt 120.2 MW |
| Speicherwert S_T (ii) | HK2 | hub | 8 | [86.0; 130.5] | [245.5; 290.0] | [115.0; 204.0] | ja | Anschluss v13 146.0 MW, genutzt 127.0 MW |
| Speicherwert S_T (ii) | HK2 | source | 0 | [-203.0; -130.6] | [-187.9; -109.2] | [-57.3; 93.8] | nein | Anschluss v13 146.0 MW (analytische Ecke) |
| Speicherwert S_T (ii) | HK2 | source | 8 | [169.4; 223.6] | [-42.2; 7.5] | [-265.8; -161.9] | ja | Anschluss v13 146.0 MW, genutzt 42.3 MW |
| Speicherwert S_T (ii) | HK2RL35 | hub | 0 | – | [225.7; 264.6] | – | – | v13 nicht vorhanden.  |
| Speicherwert S_T (ii) | HK2RL35 | hub | 8 | – | [198.9; 237.0] | – | – | v13 nicht vorhanden.  |
| Interaktion I_S | HK0 | hub | 8 | [-95.2; 22.0] | [-124.6; 21.3] | [-146.6; 116.5] | nein | v13: nicht aufgelöst |
| Interaktion I_S | HK0 | source | 8 | [297.6; 373.5] | [126.5; 201.3] | [-247.0; -96.2] | ja | v13: strukturell |
| Interaktion I_S | HK2 | hub | 8 | [-113.4; -30.2] | [-136.9; -50.0] | [-106.7; 63.4] | nein | v13: Substitute |
| Interaktion I_S | HK2 | source | 8 | [300.0; 426.6] | [67.0; 195.5] | [-359.6; -104.6] | ja | v13: strukturell |
| Interaktion I_S | HK2RL35 | hub | 8 | – | [-65.7; 11.2] | – | – | v13 nicht vorhanden.  |

## C  AVA-Wärme, Gaskessel, volle Einspeiseleitung, Wärmepumpe: v13 gegen v14 (ohne Speicher)

Stunden voll = mindestens eine der drei Einspeiseleitungen bei ≥ 99 % ihres Massenstromlimits (`v13_decomp`). SCOP und Wärmepumpenwärme nur bei WP8. „–“ = in v13 nicht ausgewiesen bzw. Ergebnisdatei nicht mehr vorhanden.

| HK | WP | AVA v13 [GWh/a] | AVA v14 | Δ | Gaskessel v13 (WP0) | Gaskessel v14 | Stunden voll v13 | Stunden voll v14 | SCOP v13 | SCOP v14 | WP-Wärme v13 [GWh/a] | WP-Wärme v14 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | 0 | 341.5 | 341.6 | 0.1 | 58.9 | 58.6 | 298 | 314 | – | – | – | – |
| HK0 | 8 | 341.2 | 341.5 | 0.3 | – | 52.7 | 298 | 314 | 2.85 | 2.86 | 28.6 | 29.9 |
| HK2 | 0 | 320.5 | 320.5 | -0.1 | 68.0 | 67.7 | 4,608 | 4,554 | – | – | – | – |
| HK2 | 8 | 320.6 | 320.6 | -0.0 | – | 58.9 | 4,578 | 4,586 | 3.65 | 3.94 | 36.6 | 38.8 |
| HK2RL40 | 0 | 336.5 | 336.7 | 0.2 | 60.5 | 60.0 | 2,028 | 2,043 | – | – | – | – |
| HK2RL40 | 8 | 336.4 | 333.7 | -2.7 | – | 53.5 | 1,974 | 1,991 | 3.59 | 3.99 | 31.7 | 34.4 |
| HK2RL35 | 0 | 338.2 | 338.5 | 0.3 | 58.6 | 58.1 | 822 | 815 | – | – | – | – |
| HK2RL35 | 8 | 337.1 | 337.1 | -0.0 | – | 52.2 | 804 | 799 | 3.57 | 4.07 | 30.7 | 32.6 |
