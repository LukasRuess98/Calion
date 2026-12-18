# Memmingen: Speicherwert am Hub über die Gaskessel-Mindestlast 0 % / 10 % / 25 %

Erzeugt von `scripts/paper_2/v15_minlast_eval.py` (ohne Solver) aus `runs_v14.csv` und den Stundenwerten. Hub, ohne Wärmepumpe (WP0), 14 MWh, Anschluss 4,8 MW, Weg A. 10 % ist die Basis (Konfiguration, Annahme des Autors vom 18.12.2026), 0 % und 25 % sind die Empfindlichkeiten (Entwurfsschlüssel `gasboiler_min_load`, Kessel 13 MW). Alles andere ist in den drei Fällen gleich. S_T = TAC_ref − TAC_T (Variante ii, zertifizierte Schranken, k€/a), derselbe Rechenweg wie in der Endtabelle. Je Fall sind Referenz ohne Speicher und Speicherpunkt neu gerechnet.

| HK | Mindestlast Kessel | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | A_tank + A_conn [k€/a] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | Kesselwärme ohne / mit Speicher [MWh] | Kesselstunden ohne / mit [h] | Kesselanläufe ohne / mit | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | 0 % (0,00 MW) | [487,1; 487,3] | **[-17,3; -16,8]** | Speicher lohnt nicht | [12,5; 13,0] | 29,8 | [41,9; 43,7] | 298 | 21,3 | 264 / 25 | 554 / 28 | 135 / 12 |  |
| HK0 | 10 % (1,30 MW) Basis | [511,9; 512,2] | **[7,0; 8,5]** | Speicher lohnt | [36,8; 38,3] | 29,8 | [119,9; 124,8] | 307 | 21,9 | 693 / 25 | 529 / 18 | 121 / 6 | ja |
| HK0 | 25 % (3,25 MW) | [574,2; 575,3] | **[67,5; 69,8]** | Speicher lohnt | [99,1; 101,3] | 31,6 | [309,1; 316,1] | 321 | 22,9 | 1 720 / 26 | 529 / 7 | 121 / 4 | ja |
| HK2 | 0 % (0,00 MW) | [471,0; 471,2] | **[-12,3; -11,8]** | Speicher lohnt nicht | [11,7; 12,2] | 24,0 | [43,5; 45,4] | 268 | 19,1 | 236 / 19 | 492 / 26 | 120 / 12 |  |
| HK2 | 10 % (1,30 MW) Basis | [494,1; 494,4] | **[10,6; 11,6]** | Speicher lohnt | [34,6; 35,6] | 24,0 | [125,7; 129,1] | 276 | 19,7 | 633 / 19 | 484 / 14 | 115 / 6 |  |
| HK2 | 25 % (3,25 MW) | [551,2; 552,0] | **[67,7; 69,1]** | Speicher lohnt | [91,7; 93,1] | 24,0 | [324,2; 329,0] | 283 | 20,2 | 1 573 / 20 | 484 / 6 | 115 / 3 |  |

## Lesart

- HK0: Mitte von S_T bei 0 / 10 / 25 %: -17,0 / 7,8 / 68,6 k€/a; Urteile: Speicher lohnt nicht / Speicher lohnt / Speicher lohnt. Die drei Intervalle überlappen sich nicht; S_T steigt mit der Mindestlast. Steigung der Mitten: 2,48 k€/a je Prozentpunkt zwischen 0 und 10 %, 4,06 zwischen 10 und 25 %. Lineare Interpolation der Mitten zwischen 0 und 10 %: Nulldurchgang bei etwa 6,9 % (Schätzung, kein Lauf).
- HK2: Mitte von S_T bei 0 / 10 / 25 %: -12,1 / 11,1 / 68,4 k€/a; Urteile: Speicher lohnt nicht / Speicher lohnt / Speicher lohnt. Die drei Intervalle überlappen sich nicht; S_T steigt mit der Mindestlast. Steigung der Mitten: 2,32 k€/a je Prozentpunkt zwischen 0 und 10 %, 3,82 zwischen 10 und 25 %. Lineare Interpolation der Mitten zwischen 0 und 10 %: Nulldurchgang bei etwa 5,2 % (Schätzung, kein Lauf).
