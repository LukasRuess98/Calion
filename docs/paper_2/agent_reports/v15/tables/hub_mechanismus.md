# Hub-Mechanismus WP0 (Teil A2, v15): wodurch entsteht der Speicherwert am Hub?

Erzeugt von `scripts/paper_2/v15_hubmechanismus.py` (ohne Solver) aus den Ergebnisdateien von `runs_v14.csv`. Paare: WP0-T0-none (ohne Speicher) gegen WP0-T146-hub (146 MWh, 50 MW Anschluss), je HK0 / HK2 / HK2RL35. Kostenzeilen sind die der besten bekannten Lösung (Zielwert, nicht die zertifizierte Schranke); das zertifizierte B-Intervall steht in der Endtabelle E1. Positiv = der Speicher spart die Zeile. Strom-Erlös: `Grid_sell_revenue` (negative Kosten), Verkauf der KWK-Elektrizität.

## M1  B nach Kostenzeilen (k€/a, Zielwert ref − Speicher)

| Zeile | HK0 | HK2 | HK2RL35 |
|---|---|---|---|
| Brennstoff gesamt (`Fuel_cost`) | -89,3 | -86,5 | -101,8 |
|   davon Gas KWK (HKW, GT-Ost) | -549,1 | -648,3 | -475,1 |
|   davon Gas Kessel | 503,0 | 577,1 | 405,4 |
|   davon Biomasse (BMHKW) | -30,0 | 28,1 | -13,7 |
|   davon Abwärme AVA (10 €/MWh) | -13,1 | -43,4 | -18,4 |
| CO₂ gesamt | -20,6 | 5,2 | -10,1 |
|   davon CO₂ Gas KWK | -187,4 | -221,3 | -162,2 |
|   davon CO₂ Gas Kessel | 171,7 | 197,0 | 138,4 |
| KWK-Stromerlös (`Grid_sell_revenue`, Erlös negativ) | 579,2 | 788,5 | 640,2 |
| Netzbezug | 2,9 | 0,0 | 2,6 |
| Betrieb variabel (O&M) | -5,9 | -3,8 | -4,9 |
| Betrieb fix (O&M) | -15,3 | -13,0 | -12,2 |
| Investition (Tank + Anschluss, annuitätisch) | -199,1 | -169,0 | -158,7 |
| Leistungspreis | 6,9 | 0,0 | 15,4 |
| Dump | 2,4 | 2,2 | 2,4 |
| Zyklenstrafe (2 €/MWh) | -105,0 | -144,3 | -120,6 |
| **Summe der Zeilen** | **156,1** | **379,4** | **252,4** |
| TAC-Differenz Zielwert (UB ref − UB Speicher) | 156,1 | 379,4 | 252,4 |
| Rest der Aufteilung Brennstoff/CO₂ (Gleichung, k€) | -1,9 | 26,7 | 15,1 |

Hinweis: Die Investitionszeile ist negativ (der Speicher kostet sie); B ist die Summe **ohne** diese Zeile plus die Zyklenstrafe-Wirkung, S_T = B − Tank − Anschluss ist die Summe **mit** ihr. Die Summe der Zeilen ist daher S_T (Zielwert) vor der Preisverschiebung der Varianten (ii); die Zeile „TAC-Differenz“ muss mit ihr übereinstimmen.

## M2  Wärme und Strom je Erzeugerklasse, ohne und mit Speicher (GWh/a)

| Größe | HK0 ohne | HK0 mit | Δ | HK2 ohne | HK2 mit | Δ | HK2RL35 ohne | HK2RL35 mit | Δ |
|---|---|---|---|---|---|---|---|---|---|
| AVA-Wärme | 341,6 | 342,9 | 1,3 | 320,5 | 324,8 | 4,3 | 338,5 | 340,3 | 1,8 |
| KWK-Wärme gesamt (HKW, GT-Ost, BMHKW) | 255,4 | 263,1 | 7,6 | 261,7 | 269,4 | 7,7 | 251,4 | 257,8 | 6,4 |
|   HKW + GT-Ost (Gas) | 164,5 | 171,4 | 6,9 | 167,6 | 176,0 | 8,4 | 161,3 | 167,3 | 6,0 |
|   BMHKW (Biomasse) | 90,9 | 91,6 | 0,7 | 94,1 | 93,4 | -0,7 | 90,1 | 90,4 | 0,3 |
| Gaskessel-Wärme | 58,6 | 50,6 | -8,0 | 67,7 | 58,6 | -9,1 | 58,1 | 51,7 | -6,4 |
| P2H-Wärme | 5,2 | 5,1 | -0,1 | 6,1 | 4,4 | -1,7 | 5,1 | 4,2 | -0,9 |
| KWK-Strom | 92,1 | 94,1 | 2,0 | 91,6 | 93,2 | 1,6 | 90,5 | 92,0 | 1,6 |
| Strom verkauft | 85,2 | 87,2 | 2,0 | 79,1 | 82,3 | 3,2 | 83,2 | 85,5 | 2,3 |
| Strom bezogen | 0,6 | 0,6 | -0,1 | 0,0 | 0,0 | 0,0 | 0,8 | 0,6 | -0,1 |
| Dump | 0,81 | 0,34 | -0,47 | 2,35 | 1,90 | -0,44 | 0,92 | 0,44 | -0,48 |

## M3  Stunden mit voller Einspeiseleitung (≥ 99 % des Massenstromlimits) mit und ohne Speicher

| Größe | HK0 ohne | HK0 mit | HK2 ohne | HK2 mit | HK2RL35 ohne | HK2RL35 mit |
|---|---|---|---|---|---|---|
| irgendeine der drei Leitungen | 314 | 335 | 4 554 | 4 987 | 815 | 913 |
| AVA → Ost | 0 | 6 | 3 146 | 3 803 | 138 | 224 |
| BMHKW → Ost | 305 | 317 | 3 056 | 3 364 | 695 | 748 |
| GT-Ost → Ost | 9 | 24 | 169 | 173 | 28 | 45 |

## M4  Laden und Entladen gegen Strompreis (Spotpreis `lambda_buy`, Stundenquartile) und gegen Engpassstunden

Quartile des Preises über das Jahr: Q1 = billigste 25 % der Stunden … Q4 = teuerste. Engpassstunde = mindestens eine Einspeiseleitung im Lauf **ohne** Speicher bei ≥ 99 % (Referenz); „eigene“ = im Lauf mit Speicher.

| Größe | HK0 | HK2 | HK2RL35 |
|---|---|---|---|
| Preisgrenzen Q1/Q2/Q3 [€/MWh] | 71/92/114 | 71/92/114 | 71/92/114 |
| Laden gesamt / Entladen gesamt [GWh] | 26,9 / 25,6 | 36,9 / 35,3 | 30,8 / 29,5 |
| Laden in Q1 / Entladen in Q1 [GWh] | 0,9 / 5,8 | 1,0 / 10,7 | 1,2 / 6,6 |
| Laden in Q2 / Entladen in Q2 [GWh] | 0,6 / 7,0 | 2,8 / 10,3 | 0,9 / 9,3 |
| Laden in Q3 / Entladen in Q3 [GWh] | 1,5 / 8,0 | 3,7 / 8,8 | 2,2 / 8,3 |
| Laden in Q4 / Entladen in Q4 [GWh] | 23,9 / 4,8 | 29,5 / 5,4 | 26,5 / 5,2 |
| mittlerer Preis beim Laden / beim Entladen [€/MWh] | 163,1 / 86,9 | 154,1 / 78,7 | 158,2 / 86,6 |
| Δ KWK-Strom in Q1 (mit − ohne) [GWh] | -0,65 | -1,83 | -0,95 |
| Δ KWK-Strom in Q2 (mit − ohne) [GWh] | -0,40 | -0,99 | -1,09 |
| Δ KWK-Strom in Q3 (mit − ohne) [GWh] | -1,37 | -1,22 | -1,31 |
| Δ KWK-Strom in Q4 (mit − ohne) [GWh] | 4,40 | 5,66 | 4,91 |
| Engpassstunden der Referenz [h] | 314 | 4 554 | 815 |
| Laden / Entladen in Engpassstunden der Referenz [GWh] | 0,1 / 0,1 | 15,3 / 15,1 | 1,3 / 0,4 |
| Engpassstunden mit Speicher [h]; Laden / Entladen darin [GWh] | 335; 0,4 / 0,1 | 4 987; 17,2 / 15,3 | 913; 1,9 / 0,4 |
| Stunden am 50-MW-Anschluss [h]; Spitze [MW] | 363; 50,0 | 498; 50,0 | 442; 50,0 |
| Zyklen/a; ΔT_TES [K]; V [m³] | 175,3; 27.47; 5529.6 | 241,6; 44.0; 3452.2 | 201,9; 54.0; 2812.9 |
