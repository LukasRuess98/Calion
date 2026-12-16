**SPUR_LEER_NICHTS_FREIGEGEBEN:** **beide Spuren leer.** Spur B seit 10.12. 21:50 (rund 5 d 12 h; nach Auftrag v15 bis zum Ende von Teil B frei für Memmingen), Spur A seit 11.12. 21:19 (rund 4 d 13 h; der Maskenpunkt war fertig, Teil B noch nicht). Die Sitzung war zwischen dem 11.12. nachmittags und dem 16.12. morgens nicht aktiv; ich habe die leeren Spuren erst jetzt gesehen. Mit diesem Bericht und dem Tag starten sofort beide Spuren mit Memmingen.

# v15 Teil B — Memmingen-Eingangsdaten, Luft-Wärmepumpe, Modellbeleg (ohne Solver, Stand 2026-12-16, 10:25)

Geschrieben für: Lukas, als Antwort auf Teil B des Auftrags v15 (`docs/paper_2/agent_prompts/v15_Memmingen_Hubmechanismus.md`). Die Memmingen-Läufe (Teil C) starten erst nach dieser Meldung.

## Kurzfassung

- **Eingangsdatei.** Neue, versionierte Datei `inputs_v15/mm/Import_Data_Memmingen_v15.csv` (8 759 Stunden des Jahres 2025, Quelle: `Import_Data_Memmingen_epronet_cleaned.xlsx`, unverändert). Jede gefüllte Stunde steht in `Import_Data_Memmingen_v15_flags.csv`. Der strenge Lader (Lückengrenze 2 h) nimmt die Datei an; Dateitest Stunde für Stunde bestanden.
- **Gefüllt** sind 8,2 % der Verbraucher-Stunden (19 450 von 236 493): 6 804 über Regression, 12 646 über das Profilverfahren (nur V_15 und V_22). Die Jahreswärme Memmingen ist **11,74 GWh** (Spitze 4,98 MW, Mittel 1,34 MW).
- **V_22 + V_15 sind 19,1 % der Jahreswärme (> 15 %).** V_22 allein 17,1 % (2,01 GWh), davon sind nur 0,17 GWh gemessen (Dezember 2025 bis März 2026). Die ±30 %-Varianten der Datei liegen bereit (`_plus30.csv`, `_minus30.csv`); es läuft nichts damit, siehe Abschnitt B3.
- **Luft-Wärmepumpe** (Ruhnau et al. 2019): mittlerer COP im Netzkanal **1,49 (HK0) / 1,78 (HK2)**, im Heißkanal 1,23. Die v14-Rechnung mit Abwärmequelle lag bei 3,26 / 3,85. Das ist die größte inhaltliche Änderung gegenüber v14 und bleibt bis in die Ergebnisse sichtbar.
- **Modell.** Geändert: `calion/utils/cop_wrapper.py` und `scripts/paper_2/scenario_runner.py` (Luft-Wärmepumpe, nur für die Memmingen-Konfiguration erreichbar), dazu ein zweiter, getrennter Eingriff in `scenario_runner.py` für den 100-MW-Punkt (siehe B5: die 50-MW-Einheitsregel aus v14 A5 hätte ihn abgelehnt), und die Memmingen-Konfiguration. Neuer Modellcode-Schlüssel **e070833f6bff1f68** (Commit 53c806d; alt: a7d67f6d2f31f5fe).
- **Stadtbach unverändert.** 45 von 46 Stadtbach-Builds sind bit-identisch zum Tag `p2-v14-freeze-b` (LP-Hash über Zielfunktion, Nebenbedingungen, Schranken, Ganzzahligkeit); der 46. ist der 100-MW-Punkt, der nur durch die Anschlussleistung abweicht (B5).
- **Pflichttests:** Dateitest bestanden; Ausrichtung 21/21; Bilanz Memmingen 2/2 und Stadtbach grün; Gesamtsuite 249 bestanden, 4 übersprungen, 0 Fehler; Startprüfung im Probelauf für alle 10 Memmingen-Punkte und den 100-MW-Punkt ohne Fehler (B6).
- **Tag** `p2-v15-mm`: gesetzt auf den Commit dieses Berichts und gepusht (Hash in der Meldung).

## B1 Eingangsdatei und Lücken

**Verfahren (Auftrag F3).** Quelle ist die 15-Minuten-Datei (2025-01-01 bis 2026-03-27, 43 288 Zeilen). Die Stundenbildung ist die des Laders (linksgeschlossen, Mittel der gültigen Werte, negative Bedarfe vorher auf 0). Eigenes Skript `scripts/paper_2/mm_prepare_inputs.py`; der Lader bleibt streng, er sieht nur die fertige Datei.

- **Lücke ≤ 30 % der Stunden → Regression** je Verbraucher: Q = a + b · max(0, 15 °C − T_außen) mit 168 Wochenstunden-Faktoren, additiv oder multiplikativ (die Form mit dem kleineren Fehler in einer Kreuzvalidierung über 12 zusammenhängende Blöcke). Trainiert wurde auf allen gemessenen Stunden 2025-01 bis 2026-03.
- **Lücke > 30 % → skaliertes Profil** (V_22: 94,3 % fehlen, V_15: 50,0 %): normiertes, energiegewichtetes Mittelprofil der 18 vollständigen Verbraucher (≥ 98 % verfügbar), skaliert auf die Energie, die aus den vorhandenen Stunden hochgerechnet wird (Verhältnisschätzer über genau diese Stunden).
- **Gefüllte Stunden:** Regression 0,25 GWh, Profil 1,96 GWh; gemessen 9,52 GWh. Zusammen 11,74 GWh.

Die Tabelle je Verbraucher (Güte = Kreuzvalidierung über 12 Blöcke; R² und MAPE stündlich, Bias = Fehler der Jahresenergie; MAPE ist wegen kleiner Werte ein hartes Maß, NMAE steht in `tables/mm_inputs_consumers.csv`):

| Verbraucher | fehlend % | längste Lücke h | Verfahren | R² | MAPE % | Energie-Bias % | Jahr GWh | Anteil % |
|---|---|---|---|---|---|---|---|---|
| V_1 | 0.01 | 1 | Regression (mult.) | 0.66 | 44 | -0.3 | 0.24 | 2.1 |
| V_2 | 0.90 | 43 | Regression (add.) | 0.53 | 59 | +1.1 | 0.14 | 1.1 |
| V_3 | 0.16 | 13 | Regression (add.) | 0.70 | 51 | +1.2 | 1.69 | 14.4 |
| V_4 | 0.02 | 1 | Regression (mult.) | 0.44 | 49 | -0.2 | 0.07 | 0.6 |
| V_5 | 13.53 | 284 | Regression (mult.) | 0.69 | 58 | -1.0 | 0.53 | 4.5 |
| V_6 | 0.02 | 1 | Regression (add.) | 0.60 | 67 | +0.5 | 0.04 | 0.3 |
| V_7 | 0.10 | 2 | Regression (mult.) | 0.54 | 67 | +2.7 | 0.17 | 1.4 |
| V_8 | 1.34 | 21 | Regression (mult.) | 0.78 | 23 | +0.1 | 0.33 | 2.9 |
| V_9 | 0.21 | 17 | Regression (mult.) |  |  |  | 0.00 | 0.0 |
| V_10 | 0.01 | 1 | Regression (mult.) | 0.88 | 25 | +0.7 | 0.63 | 5.4 |
| V_11 | 0.83 | 14 | Regression (add.) | 0.55 | 71 | +0.6 | 0.39 | 3.3 |
| V_12 | 0.49 | 21 | Regression (mult.) | 0.69 | 52 | +5.7 | 0.31 | 2.7 |
| V_13 | 0.01 | 1 | Regression (add.) | 0.42 | 68 | +0.5 | 0.35 | 3.0 |
| V_14 | 0.47 | 4 | Regression (mult.) | 0.70 | 59 | +7.1 | 0.23 | 2.0 |
| V_15 | 50.0 | 2267 | Profil | – | – | – | 0.23 | 2.0 |
| V_16 | 1.27 | 12 | Regression (mult.) | 0.73 | 69 | +1.4 | 0.15 | 1.3 |
| V_17 | 15.08 | 1311 | Regression (add.) | -0.08 | 75 | +0.3 | 0.52 | 4.4 |
| V_18 | 15.04 | 1311 | Regression (add.) | 0.08 | 52 | -0.1 | 0.48 | 4.1 |
| V_19 | 0.01 | 1 | Regression (add.) | 0.24 | 94 | -0.8 | 0.05 | 0.4 |
| V_20 | 0.15 | 2 | Regression (mult.) | 0.81 | 49 | +1.1 | 0.53 | 4.5 |
| V_21 | 0.01 | 1 | Regression (mult.) | 0.86 | 32 | +1.5 | 1.32 | 11.3 |
| V_22 | 94.3 | 6149 | Profil | – | – | – | 2.01 | 17.1 |
| V_23 | 0.49 | 11 | Regression (add.) | 0.76 | 40 | +3.5 | 0.13 | 1.1 |
| V_24 | 4.00 | 92 | Regression (add.) | 0.85 | 23 | +1.5 | 0.02 | 0.2 |
| V_25 | 22.77 | 61 | Regression (add.) | 0.45 | 41 | +0.1 | 0.03 | 0.2 |
| V_26 | 0.73 | 14 | Regression (mult.) | 0.83 | 24 | +0.5 | 0.77 | 6.6 |
| V_27 | 0.03 | 2 | Regression (mult.) | 0.81 | 29 | +1.9 | 0.37 | 3.2 |

**Regression, Gesamtbild** (25 Verbraucher; V_9 ohne Güte, weil nichts zum Bewerten übrig blieb): R² im Median 0,69 (Spanne −0,08 bis 0,88), MAPE im Median 51 %, Energie-Bias höchstens 7,1 %. Gut abgebildet sind u. a. V_10, V_24, V_26, V_8. **Praktisch ohne Aussagekraft** sind V_17 (R² −0,08) und V_18 (0,08), V_19 (0,24); bei V_17 liegt zudem ein Strukturbruch in den Messwerten (z. B. im Februar 2026 durchgehend 0). V_17 und V_18 zusammen sind 8,5 % der Jahreswärme; gefüllt sind bei jedem rund 1 320 Stunden (15 %, ein zusammenhängender Block von 1 311 h). Der Fehler steckt in den Stundenwerten dieses Blocks, die Jahresenergie ist kaum betroffen (Bias ≤ 0,3 %, gefüllt 0,08 bzw. 0,12 GWh).

**Auffälligkeiten der Datei.**
- Die Stunde 2025-10-26 02:00 (Zeitumstellung, zweite 02-Uhr-Stunde) fehlt in der Quelle für alle Spalten. Verbraucher und Temperatur sind gefüllt; Strompreis und CO₂ bleiben leer und der Lader füllt sie wie bisher vorwärts (Flag `missing_loader_ffill`, eine Stunde). Die Frühjahrsstunde ist wie bisher ausgenommen.
- Die Spalte `Waermebedarf_MWth` ist jetzt die Summe der 27 Verbraucher (die Altspalte wich bis zu 2,4 MW davon ab; Jahressumme Altspalte 9,90 GWh). Das Modell liest die Verbraucherspalten, die Summenspalte ist nur Kontrolle.

## B2 Außentemperatur (DWD)

Station Memmingen **03244** (597 m, 47,98 °N, 10,18 °O; DWD Climate Data Center, stündlich, `TT_TU`; historische Datei bis 2025-12-31 und aktuelle Datei, beide unverändert in `inputs_v15/mm/dwd_03244/` mit SHA-256 im Bericht `_report.json`). Zeitbasis UTC → lokale Zeit ohne Zeitzone; Stundenwert = Mittel der Messungen zu Stundenanfang und Stundenende. Alle 8 759 Stunden sind belegt (eine Stunde mit nur einer Messung).

Die alte Temperaturspalte der Quelldatei ist im Mittel **0,55 K kälter** (8,58 °C gegen 9,13 °C), Korrelation 0,976, mittlerer Betrag der Abweichung 1,41 K. Sie wird ersetzt: Heizkurven (HK0/HK2) und Luft-Wärmepumpe verwenden die DWD-Reihe. Folge für Vergleiche mit v14: die Memmingen-Heizkurven sind jetzt etwas wärmer verteilt.

## B3 V_22 und V_15: Anteil und Sensitivität

V_22 + V_15 = **19,1 %** der Jahreswärme (V_22 17,1 %, V_15 2,0 %) und damit über der 15-%-Schwelle des Auftrags. Gemessen sind von V_22 nur 2 560 Stunden (Dezember 2025 bis März 2026, alles Heizzeit), von V_15 6 440 Stunden (ab 2. Juli 2025).

**Wie gut ist das Profilverfahren?** Test mit den 18 vollständigen Verbrauchern als Stellvertreter: für jeden wurde der echte Verfügbarkeitsverlauf von V_22 bzw. V_15 aufgeprägt, das Verfahren angewandt und die Jahresenergie mit der echten verglichen (`tables/mm_inputs_profile_validation.csv`):

| Muster | Fehler Jahresenergie, Mittel | Median | Streuung | 10 % … 90 % | Min … Max | innerhalb ±30 % |
|---|---|---|---|---|---|---|
| V_22 (nur 2 560 h) | +2,8 % | +4,3 % | 17,7 % | −17,8 … +25,1 % | −32,1 … +37,0 % | 83 % (15 von 18) |
| V_15 (6 440 h) | +1,4 % | +2,7 % | 8,6 % | −8,4 … +12,0 % | −16,1 … +17,3 % | 100 % |

Das Verfahren ist im Mittel nicht verzerrt, aber der Einzelfehler für V_22 liegt in einem Sechstel der Fälle über ±30 %. `Import_Data_Memmingen_v15_plus30.csv` und `_minus30.csv` skalieren nur die **profilgefüllten Stunden** von V_22 und V_15 (zusammen 1,96 GWh) um ±30 %, alles andere ist gleich; die Jahreswärme wird damit 12,33 bzw. 11,15 GWh (**±5,0 %** gegen 11,74 GWh). **Läufe mit diesen Dateien habe ich nicht gestartet:** sie wären eine dritte und vierte Rechnung neben den zwei Spuren. Entscheidung bei Ihnen, welche Memmingen-Punkte (Vorschlag: WP1-T14-hub je HK0/HK2, beide Richtungen) damit laufen sollen und ob vor oder nach Teil C.

## B4 Luft-Wärmepumpe

**Quelle und Formel.** Ruhnau, Hirth, Praktiknjo (2019), Luft-Wasser-Wärmepumpe (when2heat): COP = 0,85 · (6,08 − 0,0941 · ΔT + 0,000464 · ΔT²), ΔT = Senkentemperatur − Außentemperatur, ΔT nach unten auf 15 K begrenzt und nach oben auf den Scheitel der Parabel (101,4 K). Faktor 0,85 wie im Auftrag. Die Koeffizienten stammen aus dem Datenarchiv der Autoren (die Veröffentlichung selbst ist hinter einer Anmeldung); der Gültigkeitsbereich von ΔT ist dort nicht angegeben und von mir nicht belegt. Senke = Stufenvorlauf des Netzes (Netzkanal) bzw. 95 °C (Heißkanal).

**Wo im Code.** `calion/utils/cop_wrapper.py` (`air_source_cop`, erreichbar nur, wenn die Konfiguration `heat_pumps.cop.air_source_regression` enthält) und `scenario_runner.py` (Quelltemperatur = Außentemperatur nur bei einer Wärmepumpe mit `air_source: true`). Konfiguration: `configs/paper_2/Memmingen_P2_base.yaml` (neue Datei, `air_source: true`, Abwärmespalten der Wärmepumpe entfernt, keine Quellgrenze, nur die 1 MW Kapazität, wie F2).

| Netz | Senke Netzkanal (Vorlauf) °C | Quelle °C | COP Netzkanal | COP Heißkanal (Senke 95 °C) | COP v14 (Abwärmequelle) |
|---|---|---|---|---|---|
| MM HK0 | 82,3 (78,6 … 100,0) | 9,1 (−12,2 … 31,8) | **1,49** (1,11 … 2,29) | 1,23 (1,11 … 1,69) | 3,26 |
| MM HK2 | 71,3 (66,0 … 86,5) | 9,1 (−12,2 … 31,8) | **1,78** (1,12 … 2,89) | 1,23 (1,11 … 1,69) | 3,85 |

Das mittlere ΔT ist 73 K (HK0) bzw. 62 K (HK2) im Netzkanal und 86 K im Heißkanal, Spitzen über 100 K (der Scheitel der Parabel liegt bei 101,4 K, darüber wird abgeschnitten). Das ist sehr wahrscheinlich weit außerhalb des Bereichs, in dem die Formel angepasst wurde; der Gültigkeitsbereich ist mir nicht belegt. Die Formel wird hier **extrapoliert**; ob eine reale Luft-Wärmepumpe bei 95 °C Senke einen COP von 1,2 erreicht, ist offen. Ein COP von 1,2 bis 1,8 liegt nahe an einem Elektrokessel (Wirkungsgrad um 1); wie viel Speicher- und Wärmepumpenwert am Hub in Memmingen übrig bleibt, hängt davon stark ab.

## B5 Modelländerung und Belege

**Schlüssel.** `align_test.code_key()` (SHA-1 über `calion`, `configs/paper_2` und `scenario_runner.py` im Git-Stand): alt (Tag `p2-v14-freeze-b`) `a7d67f6d2f31f5fe`; Zwischenstand (Commit fec6ad7, nur Luft-WP) `d32861586da17ed8`, Ausrichtung 21/21 bestanden, dann durch den folgenden Befund überholt; neu (Commit 53c806d) **`e070833f6bff1f68`**. Die Läufe von Stufe 5 (Maskenpunkt, Schlüssel alt) laufen weiter; ihr Modell ist durch den Stadtbach-Beleg unten gedeckt.

**Befund beim Belegbau: der 100-MW-Punkt war nicht rechenbar.** Beim Neuaufbau der Referenz mit dem Tag-Code hat `scenario_runner._fixed_tes_power_mw` die Designdatei `SB-HK2-WP0-T146-hub-100MW` abgelehnt („the connection power of every storage point of this network is the uniform 50 MW (v14 A5), no other value“). Der Auftrag verlangt aber genau diesen Punkt. Behebung, klein und ausdrücklich: Ein Design darf die Einheitsleistung nur überschreiben, wenn es selbst `uniform_power_exception: true` trägt (nur die Datei des 100-MW-Punkts tut das); der Wert ersetzt dann die 50 MW, die Obergrenze E/P entfällt wie beim Einheitswert, die physische Leitungsgrenze (SB-HK2: 151,95 MW) gilt weiter. Jedes andere Design wird wie bisher bei 100 MW abgelehnt (Tests in `test_a5_uniform_connection.py`, 13 grün, darunter ein Aufbau mit dem echten Runner, der 100 MW ergibt). Wäre das nicht aufgefallen, wäre der Punkt erst am Ende der Warteschlange mit einem Fehler gestoppt.

**Stadtbach bit-identisch.** Verfahren wie in v14: jedes Stadtbach-Modell wird ohne Solver gebaut, durch den LP-Schreiber geleitet und als SHA-256 je Abschnitt (Zielfunktion, Nebenbedingungen, Schranken, Ganzzahligkeit) verglichen. Referenz = die am 10.12. gespeicherten Hashes des Tags (38 Builds, Modellcode seitdem unverändert) bzw. Neuaufbau mit dem Code des Tags selbst (Arbeitsbaum des Tags) für die später fertigen Designs; für den Maskenpunkt Neuaufbau mit dem Code von Commit d1236e3 (Teil A; der Tag kennt die Umgebungsvariable nicht). Der 100-MW-Punkt kann nicht gegen den Tag verglichen werden (der Tag lehnt ihn ab); er wird gegen den fertigen Hub-Punkt mit 50 MW gebaut mit dem neuen Code verglichen und darf nur durch die Anschlussleistung abweichen. Ergebnis: **45 von 46 identisch, 1 erwartete Abweichung, 0 unerwartete.** Der 100-MW-Punkt hat dieselbe LP-Größe (59 541 073 Zeilen) und identische Schranken und Binärvariablen wie der 50-MW-Hub-Punkt; nur Zielfunktion und Nebenbedingungen unterscheiden sich, dort geht die Anschlussleistung ein (Tabelle: `tables/modellbeleg_sb.md`).

**Ausrichtung (21 Builds):** 21 von 21 Builds bestanden für den Schlüssel `e070833f6bff1f68` (`output/v12/_align/e070833f6bff1f68/summary.json`, Status ok); für den Zwischenstand `d32861586da17ed8` ebenfalls 21 von 21.

## B6 Pflichttests

| Test | Ergebnis |
|---|---|
| Dateitest Stunde für Stunde (`scripts/paper_2/mm_input_filetest.py`, strenger Lader, Fenster = Horizont) | bestanden: Lader = Datei in allen 8 759 Stunden für alle 31 Spalten; alle gemessenen Stunden = Altdatei (über den Lader gebildet); alle gefüllten Stunden mit Flag (`tables/mm_inputs_filetest.csv`; Lauf vom 11.12., die Datei ist seitdem unverändert, SHA-256 `e2d70998…faf33`) |
| Ausrichtung | bestanden, 21 von 21 (Schlüssel `e070833f6bff1f68`) |
| Bilanz Memmingen (`tests/v12/test_junction_energy.py`, MM-S0-HK0-PIN0, 48 h, jetzt wieder aktiv) | bestanden, 2 von 2: mit festem Modell Residuum R(t) = 0 in jeder Stunde, Gegenprobe mit dem alten Verhalten zeigt R > 0 |
| Bilanz Stadtbach (`test_junction_energy`, `test_b1_*`, `test_b2_*`) | in der Gesamtsuite grün (siehe unten) |
| Gesamtsuite `tests/v12` | 249 bestanden, 4 übersprungen (archivierte Läufe v9/v10 ohne Bilanzspezifikation bzw. nicht auf dieser Maschine), 0 Fehler, 13 min |
| Startprüfung (Aufbau ohne Solver) | läuft beim Start der Stufe 6 für jeden Memmingen-Punkt, bevor gerechnet wird; die Warteschlange bricht bei einem Fehler ab (Tests `test_v14_queue.py`) |

## Grenzen — was Sie bei den Memmingen-Ergebnissen mitlesen müssen

1. **V_22** (größter Einzelverbraucher, 17,1 %): nur vier Heizmonate gemessen; die Jahresenergie ist hochgerechnet (empirisch ±30 % möglich, siehe B3). Die Sommerlast von V_22 ist reines Profil.
2. **Stundenwerte der Regression** sind nur mäßig gut (R² im Median 0,69); V_17/V_18/V_19 ohne Aussagekraft. Die Jahressummen stimmen auf ≤ 7 %.
3. **Luft-WP-COP** extrapoliert (B4); der Speicherwert am Hub in Memmingen ist stark davon abhängig.
4. **Nicht vergleichbar mit v14:** Eingangsdatei (27 Verbraucher gefüllt statt Lückengrenze aufgehoben), Temperatur (DWD), COP/Quelle (Luft statt Abwärme) und Heizkurven haben sich zugleich geändert. Memmingen-Ergebnisse aus v12–v14 sind ein anderes Modell.
5. `WRG_UNIT_CONFIRMED.txt` wurde **nicht** angelegt; die Stadtbach-WP8-Punkte behalten `wrg_unit_unconfirmed`. Memmingen hat keine Abwärmereihe mehr (F2), das Flag betrifft dort nichts.

## Ergebnis des Maskenpunkts (Spur A, Teil A1)

`SB-HK2-WP0-T146-hub-mask` (nur direkte Entladung, Vorlauf ≤ 92 °C; 146 MWh, 50 MW) ist am 11.12. um 21:18 fertig geworden: optimal, Breite 0,009 %, Bilanz ok, Weg AB ohne Zweitdurchgang. Zielwert (obere Schranke) 24 218,69 k€ gegen 24 219,23 k€ beim Hub-Punkt mit Vorwärmung, also **0,5 k€/a Unterschied** bei Lösungsbreiten von 2,3 und 3,1 k€/a: nicht unterscheidbar. Speicherwert gegen den Punkt ohne Speicher 379,9 k€/a (Maske) gegen 379,4 k€/a (Vorwärmung); Zyklen 241,2 gegen 241,6 pro Jahr. Das passt zur Erwartung aus Teil A1: bei HK2 unterscheiden sich die beiden Modi nur in 45 Stunden (mittleres alpha 0,047). Die Zeile steht in `runs_v14.csv` (Zeile 17); die Tabelle des Hub-Mechanismus bleibt gültig.

## Wie es weitergeht

Nach Commit/Push dieses Berichts und dem Tag `p2-v15-mm` starte ich `v14_queue.py --release stage6`: Spur B sofort mit Memmingen HK0 WP0-T0, Spur A, sobald der Maskenpunkt fertig ist; danach die weiteren Memmingen-Punkte (WP1-T0, WP1-T14-hub, WP1-T14-source, WP0-T14-hub, je HK0/HK2; WP0-T14-source analytisch), zuletzt der SB-Punkt mit 100 MW Anschluss. Der Wächter kennt die neue Warteschlange.

Offene Entscheidungen bei Ihnen: (1) ±30 %-Läufe für V_22/V_15 (B3); (2) 100-MW-Punkt früher auf Spur B statt nach Memmingen (Ihr erster Kurztext verlangte ihn sofort, der förmliche Auftrag setzt ihn nach Memmingen; ich folge dem förmlichen Auftrag); (3) HK0-Maskenpunkt braucht eine Freigabe.
