# Memmingen: Hubwert mit Gaskessel-Mindestlast 0 % (statt 10 % = 1,3 MW)

Erzeugt von `scripts/paper_2/v15_minlast_eval.py` (ohne Solver) aus `runs_v14.csv` und den Stundenwerten. Hub, ohne Wärmepumpe (WP0), 14 MWh, Anschluss 4,8 MW, Weg A. Gegenüber den Basispunkten ist **nur** der Entwurfsschlüssel `gasboiler_min_load: 0.0` gesetzt (Mindestlast des Gaskessels 0 statt 0,1 des 13-MW-Kessels); Eingaben, Biomasse- und KWK-Mindestlast und alle Preise sind gleich. Je Wärmekurve sind das Referenzdesign ohne Speicher (WP0-T0) und der Speicherpunkt (WP0-T14-hub) neu gerechnet; S_T = TAC_ref − TAC_T mit denselben Formeln wie die Endtabelle (Variante ii, zertifizierte Schranken, k€/a).

## L1  Speicherwert am Hub

| HK | Fall | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | Kesselwärme ohne / mit Speicher [MWh] | Kesselstunden ohne / mit [h] | Kesselanläufe ohne / mit | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Basis | [511,9; 512,2] | **[7,0; 8,5]** | Speicher lohnt | [36,8; 38,3] | [119,9; 124,8] | 307 | 21,9 | 693 / 25 | 529 / 18 | 121 / 6 | ja |
| HK0 | Kessel-Mindestlast 0 % | [487,1; 487,3] | **[-17,3; -16,8]** | Speicher lohnt nicht | [12,5; 13,0] | [41,9; 43,7] | 298 | 21,3 | 264 / 25 | 554 / 28 | 135 / 12 |  |
| HK2 | Basis | [494,1; 494,4] | **[10,6; 11,6]** | Speicher lohnt | [34,6; 35,6] | [125,7; 129,1] | 276 | 19,7 | 633 / 19 | 484 / 14 | 115 / 6 |  |
| HK2 | Kessel-Mindestlast 0 % | [471,0; 471,2] | **[-12,3; -11,8]** | Speicher lohnt nicht | [11,7; 12,2] | [43,5; 45,4] | 268 | 19,1 | 236 / 19 | 492 / 26 | 120 / 12 |  |

## L2  Wie viel vom Basiswert an der Mindestlast hängt

Differenz zweier unabhängig gerechneter Intervalle: [lo − hi; hi − lo]; „aufgelöst“ heißt: 0 liegt nicht im Intervall. Anteil = (S_T Basis − S_T ohne Mindestlast) / S_T Basis über die Ecken beider Intervalle (nur wenn der Basiswert sicher positiv ist). **Ein Anteil von S_T über 100 % heißt: der Basiswert verschwindet ganz und kippt ins Negative**, weil Tank und Anschluss (A_tank + A_conn, hier gleich in beiden Fällen) weiter bezahlt werden müssen, der Betriebswert B aber auf rund ein Drittel fällt. Der Anteil von B ist die anschaulichere Größe.

| HK | ΔS_T (ohne Mindestlast − Basis) [k€/a] | aufgelöst | Urteil bleibt wie Basis | Anteil von S_T, der an der Mindestlast hängt [%] | **Anteil des Betriebswerts B, der an der Mindestlast hängt [%]** | B/MWh entladen Basis → ohne Mindestlast [€/MWh] |
|---|---|---|---|---|---|---|
| HK0 | [-25,8; -23,8] | ja | NEIN | [297; 346] | **[65; 67]** | [119,9; 124,8] → [41,9; 43,7] |
| HK2 | [-23,9; -22,5] | ja | NEIN | [202; 216] | **[65; 67]** | [125,7; 129,1] → [43,5; 45,4] |

## L3  Wohin geht der Überhang des Kessels im Referenzlauf ohne Speicher? (kein Dump im Modell)

Stunden mit Gaskessel an im Lauf ohne Speicher (Mindestlast 10 %). Überhang = Kesselwärme über dem Restbedarf (Bedarf = Last + Netzverlust, minus Biomasse-Grenze, minus KWK); Biomasse gedrosselt = was die Biomasse dort liefern könnte (kleineres von Biomasse-Grenze und Bedarf − KWK) minus was sie liefert; Erzeugung − Bedarf = Summe der Erzeuger minus Bedarf in diesen Stunden.

| HK | Kesselstunden | Überhang [MWh] | Biomasse gedrosselt [MWh] (in Stunden) | Anteil des Überhangs, den die Biomasse aufnimmt [%] | Biomasse bis auf ihre Mindestlast [h] | Erzeugung − Bedarf [MWh] (Anteil am Bedarf) | Netzverlust in diesen Stunden ohne Mindestlast → mit Mindestlast [MWh] |
|---|---|---|---|---|---|---|---|
| HK0 | 529 | 370 | 368 (490) | 99,7 | 0 | 1,2 (0,05 %) | 154,8 → 154,8 (Δ 0,0) |
| HK2 | 484 | 346 | 345 (452) | 99,7 | 0 | 0,9 (0,04 %) | 116,0 → 116,0 (Δ 0,0) |

**Antwort:** Der Überhang geht nicht in einen Dump, sondern der Haupterzeuger fährt herunter und die Netzverluste steigen dadurch nicht an: HK0: von 370 MWh Überhang in 529 Kesselstunden nimmt die Biomasse (Haupterzeuger) 368 MWh auf (99,7 %), sie wird in 490 Stunden gedrosselt und fällt nie auf ihre Mindestlast; Erzeugung minus Bedarf bleibt bei 1,2 MWh (0,05 % des Bedarfs), die Netzverluste in diesen Stunden sind gegenüber dem Lauf ohne Mindestlast um 0,0 MWh verschieden (über das Jahr 0,0 MWh); HK2: von 346 MWh Überhang in 484 Kesselstunden nimmt die Biomasse (Haupterzeuger) 345 MWh auf (99,7 %), sie wird in 452 Stunden gedrosselt und fällt nie auf ihre Mindestlast; Erzeugung minus Bedarf bleibt bei 0,9 MWh (0,04 % des Bedarfs), die Netzverluste in diesen Stunden sind gegenüber dem Lauf ohne Mindestlast um 0,0 MWh verschieden (über das Jahr 0,0 MWh).
