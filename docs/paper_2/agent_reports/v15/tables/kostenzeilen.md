# Mechanismus nach Kostenzeilen: was der Speicher an Kosten verschiebt (v15, Teil D)

Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver). Je Speicherpunkt: Ersparnis je Kostenzeile = Zeile(Referenz ohne Speicher) − Zeile(mit Speicher), **k€/a**, positiv = der Speicher spart diese Zeile. Die Zeilen summieren sich exakt zur Differenz der Zielwerte (obere Schranken, Spalte „Summe“; die Kostenspalten der Läufe summieren sich zu `UB_EUR`). Die Investitionszeile ist negativ (der Speicher kostet sie); der Speicherwert S_T der Endtabelle ist die Summe **mit** dieser Zeile, aber **nach** Abzug der im Lauf mitbezahlten Preisverschiebung der Variante (ii).

## SB

| Zeile | SB-HK0-WP0-T146-hub | SB-HK0-WP8-T146-hub | SB-HK0-WP8-T146-source | SB-HK2-WP0-T146-hub | SB-HK2-WP8-T146-hub | SB-HK2-WP8-T146-source | SB-HK2RL35-WP0-T146-hub | SB-HK2RL35-WP8-T146-hub |
|---|---|---|---|---|---|---|---|---|
| Brennstoff | -89.3 | -100.3 | 169.4 | -86.5 | -84.0 | 144.4 | -101.8 | -76.2 |
| CO₂ | -20.6 | -27.0 | 36.0 | 5.2 | 1.7 | 38.5 | -10.1 | -5.2 |
| Netzbezug | 2.9 | 2.4 | -2.8 | 0.0 | 3.2 | -3.9 | 2.6 | -4.5 |
| Stromerlös (Erlös negativ) | 579.2 | 529.1 | -5.6 | 788.5 | 664.9 | -26.5 | 640.2 | 600.4 |
| Leistungspreis | 6.9 | 4.7 | -3.6 | 0.0 | 6.0 | -1.8 | 15.4 | -2.6 |
| Betrieb variabel (O&M) | -5.9 | -6.4 | 26.2 | -3.8 | -2.4 | 13.7 | -4.9 | -2.8 |
| Betrieb fix (O&M) | -15.3 | -15.3 | -15.3 | -13.0 | -13.0 | -13.0 | -12.2 | -12.2 |
| Investition (Tank, Anschluss, Wärmepumpe; annuitätisch) | -199.1 | -199.1 | -199.1 | -169.0 | -169.0 | -169.0 | -158.7 | -158.7 |
| Zyklenstrafe | -105.0 | -99.4 | -51.9 | -144.3 | -130.5 | -25.1 | -120.6 | -113.8 |
| Anfahren | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Dump | 2.4 | 2.2 | -0.0 | 2.2 | 1.4 | 0.1 | 2.4 | 2.4 |
| übrige Zeilen | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | -0.0 |
| Summe = UB_ref − UB_Speicher | 156.1 | 90.8 | -46.7 | 379.4 | 278.5 | -42.6 | 252.4 | 226.8 |

## MM

| Zeile | MM-HK0-WP0-T14-hub | MM-HK0-WP1-T14-hub | MM-HK0-WP1-T14-source | MM-HK2-WP0-T14-hub | MM-HK2-WP1-T14-hub | MM-HK2-WP1-T14-source |
|---|---|---|---|---|---|---|
| Brennstoff | 26.4 | 25.5 | 26.8 | 24.3 | 24.1 | 25.5 |
| CO₂ | 13.2 | 12.8 | 5.3 | 12.1 | 12.0 | 5.2 |
| Netzbezug | -0.3 | 0.1 | -5.3 | -0.2 | -0.1 | -4.9 |
| Stromerlös (Erlös negativ) | 0.6 | 1.0 | 0.8 | 0.6 | 0.7 | 0.3 |
| Leistungspreis | -0.8 | -0.7 | -22.0 | -0.3 | -0.3 | -25.1 |
| Betrieb variabel (O&M) | -0.5 | -0.5 | -0.2 | -0.4 | -0.4 | -0.2 |
| Betrieb fix (O&M) | -2.4 | -2.4 | -2.4 | -2.0 | -2.0 | -2.0 |
| Investition (Tank, Anschluss, Wärmepumpe; annuitätisch) | -30.8 | -30.8 | -30.8 | -25.4 | -25.4 | -25.4 |
| Zyklenstrafe | -1.4 | -1.3 | -0.9 | -1.2 | -1.2 | -0.9 |
| Anfahren | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| Dump | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| übrige Zeilen | -0.0 | -0.0 | 0.7 | -0.0 | -0.0 | 0.1 |
| Summe = UB_ref − UB_Speicher | 4.0 | 3.6 | -28.0 | 7.5 | 7.4 | -27.2 |

