# Memmingen: Hubwert mit Gaskessel-Mindestlast 25 % = 3,25 MW (statt 10 % = 1,3 MW)

Erzeugt von `scripts/paper_2/v15_minlast_eval.py` (ohne Solver) aus `runs_v14.csv` und den Stundenwerten. Hub, ohne Wärmepumpe (WP0), 14 MWh, Anschluss 4,8 MW, Weg A. Gegenüber den Basispunkten ist **nur** der Entwurfsschlüssel `gasboiler_min_load: 0.25` gesetzt (Mindestlast des Gaskessels 0,25 statt 0,1 des 13-MW-Kessels); Eingaben, Biomasse- und KWK-Mindestlast und alle Preise sind gleich. Je Wärmekurve sind das Referenzdesign ohne Speicher (WP0-T0) und der Speicherpunkt (WP0-T14-hub) neu gerechnet; S_T = TAC_ref − TAC_T mit denselben Formeln wie die Endtabelle (Variante ii, zertifizierte Schranken, k€/a).

## L1  Speicherwert am Hub

| HK | Fall | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | Kesselwärme ohne / mit Speicher [MWh] | Kesselstunden ohne / mit [h] | Kesselanläufe ohne / mit | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Basis | [511,9; 512,2] | **[7,0; 8,5]** | Speicher lohnt | [36,8; 38,3] | [119,9; 124,8] | 307 | 21,9 | 693 / 25 | 529 / 18 | 121 / 6 | ja |
| HK0 | Kessel-Mindestlast 25 % | [574,2; 575,3] | **[67,5; 69,8]** | Speicher lohnt | [99,1; 101,3] | [309,1; 316,1] | 321 | 22,9 | 1 720 / 26 | 529 / 7 | 121 / 4 | ja |
| HK2 | Basis | [494,1; 494,4] | **[10,6; 11,6]** | Speicher lohnt | [34,6; 35,6] | [125,7; 129,1] | 276 | 19,7 | 633 / 19 | 484 / 14 | 115 / 6 |  |
| HK2 | Kessel-Mindestlast 25 % | [551,2; 552,0] | **[67,7; 69,1]** | Speicher lohnt | [91,7; 93,1] | [324,2; 329,0] | 283 | 20,2 | 1 573 / 20 | 484 / 6 | 115 / 3 |  |

## L2  Verschiebung gegen die Basis (Mindestlast 10 %)

Differenz zweier unabhängig gerechneter Intervalle: [lo − hi; hi − lo]; „aufgelöst“ heißt: 0 liegt nicht im Intervall. Mindestlast 25 % heißt: wenn der Kessel läuft, liefert er mindestens 3,25 MW (Basis 1,3 MW). Der Tank (A_tank) ist in allen Fällen gleich. Der Anschluss (A_conn) hängt an der genutzten Spitze und ist dort höher, wo sie steigt (Spalte A_tank + A_conn); die Verschiebung von S_T ist die Verschiebung des Betriebswerts B abzüglich der Verschiebung von A_conn.

| HK | ΔS_T (25 % − Basis) [k€/a] | aufgelöst | Urteil bleibt wie Basis | Betrieb B Basis → 25 % [k€/a] | A_tank + A_conn Basis → 25 % [k€/a] | B/MWh entladen Basis → 25 % [€/MWh] |
|---|---|---|---|---|---|---|
| HK0 | [59,0; 62,7] | ja | ja | [36,8; 38,3] → [99,1; 101,3] | 29,8 → 31,6 | [119,9; 124,8] → [309,1; 316,1] |
| HK2 | [56,2; 58,4] | ja | ja | [34,6; 35,6] → [91,7; 93,1] | 24,0 → 24,0 | [125,7; 129,1] → [324,2; 329,0] |

## L3  Wohin geht der Überhang des Kessels im Referenzlauf ohne Speicher bei Mindestlast 25 %? (kein Dump im Modell)

Stunden mit Gaskessel an im Lauf ohne Speicher (Mindestlast 25 % = 3,25 MW). Überhang = Kesselwärme über dem Restbedarf (Bedarf = Last + Netzverlust, minus Biomasse-Grenze, minus KWK); Biomasse gedrosselt = was die Biomasse dort liefern könnte (kleineres von Biomasse-Grenze und Bedarf − KWK) minus was sie liefert; Erzeugung − Bedarf = Summe der Erzeuger minus Bedarf in diesen Stunden.

| HK | Kesselstunden | Überhang [MWh] | Biomasse gedrosselt [MWh] (in Stunden) | Anteil des Überhangs, den die Biomasse aufnimmt [%] | Biomasse bis auf ihre Mindestlast [h] | Erzeugung − Bedarf [MWh] (Anteil am Bedarf) | Netzverlust in diesen Stunden bei Mindestlast 0 % → 25 % [MWh] |
|---|---|---|---|---|---|---|---|
| HK0 | 529 | 1 380 | 1 377 (529) | 99,7 | 83 | 3,8 (0,18 %) | 154,8 → 154,8 (Δ 0,0) |
| HK2 | 484 | 1 271 | 1 267 (484) | 99,7 | 92 | 3,9 (0,20 %) | 116,0 → 116,0 (Δ 0,0) |

**Befund:** HK0: von 1 380 MWh Überhang in 529 Kesselstunden nimmt die Biomasse 1 377 MWh auf (99,7 %), Erzeugung minus Bedarf 3,8 MWh (0,18 % des Bedarfs), Netzverluste über das Jahr gegenüber dem Lauf mit Mindestlast 0 % um 0,0 MWh verschieden; HK2: von 1 271 MWh Überhang in 484 Kesselstunden nimmt die Biomasse 1 267 MWh auf (99,7 %), Erzeugung minus Bedarf 3,9 MWh (0,20 % des Bedarfs), Netzverluste über das Jahr gegenüber dem Lauf mit Mindestlast 0 % um 0,0 MWh verschieden.
