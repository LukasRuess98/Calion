# Memmingen: Mechanismus des Speicherwerts (M1–M5, ohne Solver)

Erzeugt von `scripts/paper_2/v15_mm_mechanismus.py` aus `runs_v14.csv`, den Stundenwerten der Läufe (`dispatch_hourly.csv`), den Anlagendaten von `Memmingen_P2_base.yaml` und dem zertifizierten B-Intervall der Endtabelle (`endtabelle_mm.csv`). Paare: Referenz ohne Speicher → gleiches Design mit Speicher (14 MWh, Anschluss 4,8 MW). Kostenzeilen sind die der besten bekannten Lösung (Zielwert, nicht die zertifizierte Schranke); positiv = der Speicher spart die Zeile. Spaltenname: Heizkurve, Standort des Speichers, Wärmepumpe (MW). WP0 Hub entspricht der Stadtbach-Analyse.

**Anlagen (aus der Konfiguration):** Biomassekessel 3,3 MW (η 0.85), Gaskessel 13 MW (η 0.90, Mindestlast 10% = **1.3 MW**), Gas-KWK 0.2 MW; Gas 58.6 €/MWh + 200 kg CO₂/MWh, Biomasse 20.0 €/MWh + 20 kg CO₂/MWh, CO₂ 100 €/t. Wärmekosten je MWh: Gaskessel 88,4 €/MWh (Brennstoff + CO₂ 87,3), Biomasse 27,5 €/MWh (Brennstoff + CO₂ 25,9); Unterschied 60,9 €/MWh.

## M1  B nach Kostenzeilen (k€/a, Zielwert Referenz − Speicher)

| Zeile | HK0 Hub WP0 | HK0 Hub WP1 | HK0 Quelle WP1 | HK2 Hub WP0 | HK2 Hub WP1 | HK2 Quelle WP1 |
|---|---|---|---|---|---|---|
| Brennstoff gesamt | 26,4 | 25,5 | 26,8 | 24,3 | 24,1 | 25,5 |
|   davon Gas Kessel | 43,5 | 43,5 | 32,5 | 39,9 | 39,9 | 30,8 |
|   davon Gas KWK | 0,3 | -1,1 | -3,3 | -0,0 | -0,3 | -2,9 |
|   davon Biomasse | -17,4 | -16,9 | -2,4 | -15,6 | -15,5 | -2,4 |
| CO₂ gesamt | 13,2 | 12,8 | 5,3 | 12,1 | 12,0 | 5,2 |
|   davon Gas Kessel | 14,8 | 14,8 | 11,1 | 13,6 | 13,6 | 10,5 |
|   davon Gas KWK | 0,1 | -0,4 | -1,1 | -0,0 | -0,1 | -1,0 |
|   davon Biomasse | -1,7 | -1,7 | -0,2 | -1,6 | -1,6 | -0,2 |
|   davon Netzstrom | -0,1 | 0,0 | -3,9 | -0,1 | -0,1 | -3,5 |
| Stromerlös (Erlös negativ) | 0,6 | 1,0 | 0,8 | 0,6 | 0,7 | 0,3 |
| Netzbezug | -0,3 | 0,1 | -5,3 | -0,2 | -0,1 | -4,9 |
| Leistungspreis | -0,8 | -0,7 | -22,0 | -0,3 | -0,3 | -25,1 |
| Betrieb variabel (O&M) | -0,5 | -0,5 | -0,2 | -0,4 | -0,4 | -0,2 |
| Betrieb fix (O&M, gehört zur Speicherinvestition) | -2,4 | -2,4 | -2,4 | -2,0 | -2,0 | -2,0 |
| Investition (Tank, Anschluss, annuitätisch) | -30,8 | -30,8 | -30,8 | -25,4 | -25,4 | -25,4 |
| Zyklenstrafe | -1,4 | -1,3 | -0,9 | -1,2 | -1,2 | -0,9 |
| Dump | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 | 0,0 |
| übrige Zeilen (Druck, Hilfsterme) | -0,0 | -0,0 | 0,7 | -0,0 | -0,0 | 0,1 |
| **Summe der Zeilen** | **4,0** | **3,6** | **-28,0** | **7,5** | **7,4** | **-27,2** |
| Zielwert-Differenz (UB Referenz − UB Speicher) | 4,0 | 3,6 | -28,0 | 7,5 | 7,4 | -27,2 |
| Rest der Brennstoff/CO₂-Aufteilung | 0,1 | -0,0 | -0,5 | 0,1 | 0,1 | -0,5 |
| **Betriebswert B aus den Zeilen** (ohne Investition, Betrieb fix) | **37,2** | **36,8** | **5,1** | **34,9** | **34,8** | **0,1** |
| B zertifiziert (Endtabelle E1) | [36,8; 38,3] | [33,5; 38,4] | [1,8; 15,0] | [34,6; 35,6] | [29,9; 35,7] | [-4,8; 16,0] |
| imprecise | ja | ja | ja |  | ja | ja |

Die Zeilen summieren sich exakt zur Zielwert-Differenz. B aus den Zeilen ist der Punktwert der besten bekannten Lösung und liegt im zertifizierten Intervall, wenn die Punkte genau genug gelöst sind.

## M2  Wärme und Strom je Erzeugerklasse (MWh/a), alle Läufe

| Größe | HK0-WP0-T0 | HK0-WP0-T14 Hub | HK0-WP1-T0 | HK0-WP1-T14 Hub | HK0-WP1-T14 Quelle | HK2-WP0-T0 | HK2-WP0-T14 Hub | HK2-WP1-T0 | HK2-WP1-T14 Hub | HK2-WP1-T14 Quelle |
|---|---|---|---|---|---|---|---|---|---|---|
| Biomassewärme | 13 311 | 14 049 | 13 311 | 14 029 | 13 414 | 12 919 | 13 582 | 12 919 | 13 578 | 13 019 |
| Gaskesselwärme | 693 | 25 | 693 | 25 | 193 | 633 | 19 | 633 | 19 | 160 |
| Gas-KWK-Wärme | 168 | 163 | 168 | 182 | 213 | 162 | 163 | 162 | 167 | 202 |
| Wärmepumpenwärme | 0 | 0 | 0 | 0 | 155 | 0 | 0 | 0 | 0 | 142 |
| Elektrokessel-Wärme | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Speicher laden | 0 | 375 | 0 | 364 | 257 | 0 | 329 | 0 | 327 | 241 |
| Speicher entladen | 0 | 307 | 0 | 297 | 194 | 0 | 276 | 0 | 274 | 191 |
| KWK-Strom | 84 | 82 | 84 | 91 | 107 | 81 | 82 | 81 | 83 | 101 |
| Strom verkauft | 73 | 74 | 73 | 78 | 78 | 72 | 74 | 72 | 75 | 73 |
| Strom bezogen (Netz) | 25 | 32 | 25 | 27 | 304 | 21 | 24 | 21 | 23 | 264 |
| davon Wärmepumpenstrom | 0 | 0 | 0 | 0 | 302 | 0 | 0 | 0 | 0 | 264 |
| Netzbezug-Spitze [MW] | 0,013 | 0,019 | 0,013 | 0,019 | 0,186 | 0,011 | 0,013 | 0,011 | 0,013 | 0,208 |

Änderung je Paar (mit Speicher − ohne), MWh/a

| Zeile | HK0 Hub WP0 | HK0 Hub WP1 | HK0 Quelle WP1 | HK2 Hub WP0 | HK2 Hub WP1 | HK2 Quelle WP1 |
|---|---|---|---|---|---|---|
| Biomassewärme | 738 | 719 | 104 | 663 | 659 | 101 |
| Gaskesselwärme | -667 | -667 | -499 | -613 | -613 | -473 |
| Gas-KWK-Wärme | -4 | 15 | 45 | 1 | 4 | 39 |
| Wärmepumpenwärme | 0 | 0 | 155 | 0 | 0 | 142 |
| Elektrokessel-Wärme | 0 | 0 | 0 | 0 | 0 | 0 |
| Speicher laden | 375 | 364 | 257 | 329 | 327 | 241 |
| Speicher entladen | 307 | 297 | 194 | 276 | 274 | 191 |
| KWK-Strom | -2 | 7 | 23 | 0 | 2 | 20 |
| Strom verkauft | 2 | 6 | 5 | 2 | 3 | 1 |
| Strom bezogen (Netz) | 6 | 2 | 279 | 3 | 2 | 243 |
| davon Wärmepumpenstrom | 0 | 0 | 302 | 0 | 0 | 264 |
| Netzbezug-Spitze [MW] | 0,006 | 0,006 | 0,173 | 0,002 | 0,002 | 0,197 |
| Speicherverlust (laden − entladen) | 68 | 67 | 63 | 53 | 53 | 50 |

## M3  Spitzen: Stunden über der Biomassegrenze, Mindestlast des Gaskessels, Netzbezug-Spitze, Leistungspreis

| Zeile | HK0 Hub WP0 | HK0 Hub WP1 | HK0 Quelle WP1 | HK2 Hub WP0 | HK2 Hub WP1 | HK2 Quelle WP1 |
|---|---|---|---|---|---|---|
| Stunden Bedarf über Biomassegrenze 3,3 MW (Bedarf = Last + Netzverlust) | 740 | 740 | 740 | 676 | 676 | 676 |
| Energie über der Biomassegrenze [MWh] | 386 | 386 | 386 | 349 | 349 | 349 |
| Gaskessel-Stunden ohne / mit Speicher [h] | 529 / 18 | 529 / 18 | 529 / 145 | 484 / 14 | 484 / 14 | 484 / 120 |
|   davon bei Mindestlast ohne / mit Speicher [h] | 503 / 11 | 503 / 8 | 503 / 119 | 464 / 7 | 463 / 8 | 463 / 98 |
| Gaskesselwärme ohne / mit Speicher [MWh] | 693 / 25 | 693 / 25 | 693 / 193 | 633 / 19 | 633 / 19 | 633 / 160 |
|   davon Spitzendeckung (Bedarf über Biomasse und übrigen Quellen) ohne Speicher [MWh] | 323 | 323 | 323 | 287 | 287 | 287 |
|   davon Mindestlast-Überhang (verdrängt verfügbare Biomassewärme) ohne Speicher [MWh] | 370 | 370 | 370 | 346 | 346 | 346 |
|   Anteil Überhang an der Kesselwärme ohne Speicher [%] | 53 | 53 | 53 | 55 | 55 | 55 |
| Biomasse an der Grenze ohne / mit Speicher [h] | 157 / 1334 | 157 / 1246 | 157 / 538 | 143 / 1193 | 143 / 1116 | 143 / 512 |
| Netzbezug-Spitze ohne / mit Speicher [MW] | 0,013 / 0,019 | 0,013 / 0,019 | 0,013 / 0,186 | 0,011 / 0,013 | 0,011 / 0,013 | 0,011 / 0,208 |
| Leistungspreis-Zeile (k€/a), Kontrolle: Spitzenänderung × Preis [k€/a] | -0,8; -0,8 | -0,7; -0,7 | -22,0; -22,0 | -0,3; -0,3 | -0,3; -0,3 | -25,1; -25,1 |
| Speicher-Anschluss: genutzte Spitze [MW]; Stunden am Limit | 3,10; 0 | 2,84; 0 | 1,00; 0 | 3,11; 0 | 3,08; 0 | 0,89; 0 |
| Zyklen/a; V [m³]; ΔT_TES [K] | 21,9; 573; 25.4 | 21,2; 573; 25.4 | 13,9; 573; 25.4 | 19,7; 383; 38.0 | 19,6; 383; 38.0 | 13,6; 383; 38.0 |

## M4  Laden und Entladen gegen Strompreis (Spotpreis, Stundenquartile) und gegen Spitzenstunden

Quartile des Spotpreises über das Jahr: Q1 = billigste 25 % der Stunden … Q4 = teuerste. Spitzenstunde = Stunde, in der der Gaskessel im Lauf **ohne** Speicher läuft (Gegenstück der Engpassstunde bei Stadtbach); „über Biomassegrenze“ = Bedarf über 3,3 MW.

| Zeile | HK0 Hub WP0 | HK0 Hub WP1 | HK0 Quelle WP1 | HK2 Hub WP0 | HK2 Hub WP1 | HK2 Quelle WP1 |
|---|---|---|---|---|---|---|
| Preisgrenzen Q1/Q2/Q3 [€/MWh] | 71/92/114 | 71/92/114 | 71/92/114 | 71/92/114 | 71/92/114 | 71/92/114 |
| Laden gesamt / Entladen gesamt [MWh] | 375 / 307 | 364 / 297 | 257 / 194 | 329 / 276 | 327 / 274 | 241 / 191 |
| Laden in Q1 / Entladen in Q1 [MWh] | 47 / 18 | 47 / 16 | 215 / 12 | 38 / 14 | 39 / 14 | 203 / 21 |
| Laden in Q2 / Entladen in Q2 [MWh] | 79 / 59 | 88 / 56 | 31 / 43 | 68 / 50 | 73 / 50 | 23 / 35 |
| Laden in Q3 / Entladen in Q3 [MWh] | 58 / 59 | 85 / 57 | 7 / 54 | 57 / 52 | 61 / 51 | 9 / 48 |
| Laden in Q4 / Entladen in Q4 [MWh] | 190 / 172 | 143 / 167 | 4 / 85 | 166 / 160 | 154 / 159 | 6 / 87 |
| mittlerer Preis beim Laden / beim Entladen [€/MWh] | 121,3 / 129,7 | 109,8 / 130,5 | 19,3 / 117,9 | 124,3 / 131,8 | 117,2 / 132,1 | 15,6 / 117,1 |
| Δ KWK-Strom in Q1 (mit − ohne) [MWh] | -1,8 | -0,0 | 2,6 | -1,1 | -0,2 | 2,6 |
| Δ KWK-Strom in Q2 (mit − ohne) [MWh] | -4,1 | -1,9 | 5,9 | -3,1 | -2,4 | 5,0 |
| Δ KWK-Strom in Q3 (mit − ohne) [MWh] | -1,6 | 0,0 | 6,0 | -1,7 | -1,5 | 4,0 |
| Δ KWK-Strom in Q4 (mit − ohne) [MWh] | 5,3 | 9,2 | 8,1 | 6,3 | 6,4 | 8,1 |
| Spitzenstunden (Kessel an, ohne Speicher) [h]; Laden / Entladen darin [MWh] | 529; 0 / 293 | 529; 0 / 285 | 529; 18 / 83 | 484; 0 / 263 | 484; 0 / 262 | 484; 24 / 64 |
| Stunden über Biomassegrenze: Laden / Entladen darin [MWh] | 4 / 307 | 3 / 297 | 28 / 86 | 3 / 276 | 3 / 274 | 34 / 67 |

## M5  Warum ein Wert von rund 120 € je entladener MWh? (Hub ohne Wärmepumpe und die weiteren Paare)

B aus den Zeilen, geteilt durch die entladene Menge, € je entladene MWh. Die Zeilen sind die von M1 ohne Investition und festen Betrieb; die Summe ist B/Entladung.

| Zeile | HK0 Hub WP0 | HK0 Hub WP1 | HK0 Quelle WP1 | HK2 Hub WP0 | HK2 Hub WP1 | HK2 Quelle WP1 |
|---|---|---|---|---|---|---|
| Kesselwärme eingespart (Gas + CO₂) | 189,7 | 196,6 | 224,4 | 194,4 | 195,6 | 216,6 |
| Biomasse mehr (Brennstoff + CO₂) | -62,2 | -62,7 | -13,8 | -62,3 | -62,3 | -13,7 |
| Gas-KWK (Brennstoff + CO₂) | 1,4 | -4,9 | -22,9 | -0,2 | -1,6 | -20,3 |
| Netzstrom (Bezug + CO₂ des Bezugs) | -1,5 | 0,3 | -47,7 | -0,9 | -0,7 | -44,3 |
| Stromerlös | 1,8 | 3,4 | 4,2 | 2,3 | 2,6 | 1,7 |
| Leistungspreis | -2,7 | -2,5 | -113,2 | -1,1 | -1,0 | -131,4 |
| Betrieb variabel (O&M) | -1,5 | -1,7 | -1,0 | -1,5 | -1,6 | -0,8 |
| Zyklenstrafe | -4,4 | -4,5 | -4,6 | -4,4 | -4,4 | -4,5 |
| Dump, übrige Zeilen, Rest der Aufteilung | 0,4 | 0,0 | 1,1 | 0,3 | 0,2 | -2,4 |
| **B je entladene MWh (Zeilen)** | **121,0** | **124,0** | **26,4** | **126,6** | **126,9** | **0,8** |
| B je entladene MWh zertifiziert (Endtabelle E3) | [119,9; 124,8] | [112,9; 129,5] | [9,5; 77,2] | [125,7; 129,1] | [109,0; 130,2] | [-25,0; 83,7] |

Hebel hinter den Zeilen (je entladene MWh):

| Zeile | HK0 Hub WP0 | HK0 Hub WP1 | HK0 Quelle WP1 | HK2 Hub WP0 | HK2 Hub WP1 | HK2 Quelle WP1 |
|---|---|---|---|---|---|---|
| entladen [MWh/a]; geladen [MWh/a] | 307; 375 | 297; 364 | 194; 257 | 276; 329 | 274; 327 | 191; 241 |
| Kesselwärme eingespart je entladene MWh [MWh] | 2,17 | 2,25 | 2,57 | 2,23 | 2,24 | 2,48 |
|   davon Spitzendeckung [MWh] | 0,97 | 1,00 | 0,84 | 0,97 | 0,98 | 0,78 |
|   davon Mindestlast-Überhang [MWh] | 1,20 | 1,25 | 1,73 | 1,25 | 1,26 | 1,70 |
| Biomassewärme mehr je entladene MWh [MWh] | 2,40 | 2,42 | 0,53 | 2,41 | 2,41 | 0,53 |
| Wärmepumpenwärme mehr je entladene MWh [MWh] | 0,00 | 0,00 | 0,80 | 0,00 | 0,00 | 0,74 |
| Speicherverlust je entladene MWh [MWh] | 0,22 | 0,23 | 0,32 | 0,19 | 0,19 | 0,26 |
| Kontrolle: ΔKessel × Brennstoff+CO₂ je MWh − ΔBiomasse × Brennstoff+CO₂ je MWh [€/MWh entladen] | 127,5 | 133,8 | 210,6 | 132,1 | 133,3 | 202,9 |

## M6  Mindestlast des Gaskessels gegen Strompreis und Leistungspreis (Anordnung 2026-12-18, Punkt 1)

Gaskessel: 13 MW, Mindestlast 10 % = 1.3 MW (Konfigurationswert). „Restbedarf“ = Bedarf (Last + Netzverlust) minus Biomasse-Grenze minus die übrigen Quellen; „Überhang“ = Kesselwärme über dem Restbedarf (der Kessel kann nicht darunter, er verdrängt Biomassewärme; eine Wärmeabfuhr gibt es im Modell nicht, die Dump-Zeile ist 0). Sommer = Mai bis September.

| Zeile | HK0 Hub WP0 | HK0 Hub WP1 | HK0 Quelle WP1 | HK2 Hub WP0 | HK2 Hub WP1 | HK2 Quelle WP1 |
|---|---|---|---|---|---|---|
| Kesselstunden ohne Speicher [h]; davon genau bei Mindestlast; davon im Sommer | 529; 503; 0 | 529; 503; 0 | 529; 503; 0 | 484; 464; 0 | 484; 463; 0 | 484; 463; 0 |
| Kesselstunden ohne Speicher je Monat (Jan … Dez) | 181 125 29 7 0 0 0 0 0 3 74 110 | 181 125 29 7 0 0 0 0 0 3 74 110 | 181 125 29 7 0 0 0 0 0 3 74 110 | 167 117 27 6 0 0 0 0 0 2 67 98 | 167 117 27 6 0 0 0 0 0 2 67 98 | 167 117 27 6 0 0 0 0 0 2 67 98 |
| Stunden, in denen der Restbedarf unter der Mindestlast liegt (Kessel über Bedarf) ohne Speicher [h]; davon Sommer | 503; 0 | 503; 0 | 503; 0 | 464; 0 | 464; 0 | 464; 0 |
| Kesselanläufe (aus → an) ohne / mit Speicher [Anzahl/a] (Taktung; das Modell hat keine Anlaufkosten) | 121 / 6 | 121 / 6 | 121 / 49 | 115 / 6 | 115 / 5 | 115 / 43 |
| Kesselwärme ohne Speicher [MWh]; davon Überhang [MWh]; Anteil [%] | 693; 370; 53 | 693; 370; 53 | 693; 370; 53 | 633; 346; 55 | 633; 346; 55 | 633; 346; 55 |
| Brennstoff-Vorteil je entladene MWh [€/MWh] (Gas + CO₂ minus Biomasse + CO₂) | 127,5 | 133,8 | 210,6 | 132,1 | 133,3 | 202,9 |
|   davon Spitzendeckung | 59,6 | 61,7 | 51,8 | 59,8 | 60,1 | 47,9 |
|   davon Mindestlast-Überhang | 73,9 | 76,6 | 106,1 | 77,0 | 77,5 | 104,5 |
|   davon Speicherverlust (mehr Biomasse zum Laden) | -5,7 | -5,9 | -8,4 | -5,0 | -5,0 | -6,8 |
|   Rest (KWK, Rundung) | -0,3 | 1,4 | 61,1 | 0,4 | 0,7 | 57,3 |
| Anteil des Überhangs am Brennstoff-Vorteil [%] | 58 | 57 | 50 | 58 | 58 | 51 |
| Netzstrom + Stromerlös + Leistungspreis zusammen [k€/a] | -0,7 | 0,4 | -30,4 | 0,1 | 0,3 | -33,2 |
|   dasselbe je entladene MWh [€/MWh]; Anteil an B [%] | -2,4; -2,0 | 1,2; 1,0 | -156,7; – (B nahe 0) | 0,3; 0,2 | 0,9; 0,7 | -174,0; – (B nahe 0) |

**Antwort in einem Satz:** Der Speicherwert am Hub kommt überwiegend aus der Mindestlast des Gaskessels und nicht aus Strom- oder Leistungspreis. In HK0 / HK2 liegen 503 / 464 von 529 / 484 Kesselstunden genau auf der Mindestlast von 1,3 MW (alle im Winterhalbjahr, nur Oktober bis April, keine von Mai bis September: Stunden knapp über der Biomassegrenze von 3,3 MW, keine Sommerstunden mit Bedarf unter der Mindestlast), 370 / 346 von 693 / 633 MWh Kesselwärme (53 / 55 %) sind Überhang, der 74 / 77 von 128 / 132 €/MWh (58 / 58 %) des Brennstoff-Vorteils je entladener MWh ausmacht; der Speicher senkt die Kesselanläufe von 121 / 115 auf 6 / 6 je Jahr. Netzstrom, Stromerlös und Leistungspreis zusammen ergeben höchstens 0,7 k€/a (2,0 / 0,2 % von B), Dump gibt es nicht, und Laden und Entladen liegen mit 51 / 50 % bzw. 56 / 58 % in den teuersten 25 % der Stunden (mittlerer Preis 121 / 124 beim Laden, 130 / 132 €/MWh beim Entladen): kein Preisgeschäft.
