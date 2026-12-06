# WRG1Q_MW: Herkunft, Einheit, Jahresenergie (nur gelesen, 2026-12-06)

Geschrieben für: Lukas, als Entscheidungsgrundlage, ob die WP8-Punkte (Wärmepumpe 8 MW) mit der Reihe `WRG1Q_MW` so gerechnet werden.
Kein Solver, am Modell und an den Daten ist nichts geändert. Zahlen aus `scripts/paper_2/v14_wrg1q_origin.py` (Ausgabe `wrg1q_herkunft.json`).
Belegt ist, was als „gemessen“ steht. Was als „nicht belegt“ steht, lässt sich aus dem Repository nicht klären.

## Ergebnis in drei Sätzen

1. Die Einheit ist in der Datei **MW** (Spaltenkopf `WRG1Q MW`), und die Aggregation von 15 Minuten auf Stunden ist ein **Mittelwert**, keine Summe. Die Modellreihe ist stundengleich das Stundenmittel der Rohreihe (größte Abweichung 1,8e-15 MW). Ein Faktor 4 durch Summieren im Repository-Pfad ist damit **ausgeschlossen**.
2. Ob die **Rohwerte** selbst Leistung in MW sind, ist aus dem Repository **nicht belegt**: Die Reihe hat keine Dokumentation, kein Skript erzeugt sie, und die MAN-Abwärmedatei (Kataster 2023) ist **nicht** ihre Quelle.
3. Die Jahresenergie (68,7 GWh/a) liegt **über** der gesamten MAN-Abwärme des Katasters (56,5 GWh/a, alle Temperaturen). Das spricht nicht für einen zu kleinen Wert, eher für einen zu großen. Der Faktor 4 nach oben ist ausgeschlossen, ein Faktor 1/4 (Reihe wäre eine Summe über vier 15-Minuten-Werte) ist möglich und nicht widerlegt.

## 1. Herkunft der Reihe (gemessen)

| Punkt | Befund |
|---|---|
| Rohdatei | `data/Stadtbach/2025_04_14_Import_Data_stadtbach.xlsx`, Blatt `Data`, 417 Spalten |
| Spalten | die letzten beiden: `WRG_1 °C` (Spalte 416) und `WRG1Q MW` (Spalte 417). Nur eine Abwärmeströmung WRG1; es gibt kein WRG2 und kein WRG3 |
| Auflösung der Quelle | 15 Minuten, 2025-01-01 00:00 bis 2026-03-27 23:45, 43.288 Zeitstempel. Jede Stunde hat vier verschiedene Werte (kein stündlich aufgeblasener Verlauf, Anteil Stunden mit vier gleichen Werten 0,0 %) |
| Lücken 2025 | 8 von 35.040 Viertelstunden ohne Wert |
| Aggregation | `scripts/preprocess/merge_acron_sb.py`, `_read_ancillary`: `df.resample("h").mean()`, danach `ffill/bfill`. **Mittelwert, keine Summe** |
| Modelldatei | `data/Stadtbach/stadtbach_acron_combined_cleaned.xlsx`, Spalten `WRG1Q_MW`, `WRG_1_Celsius`, 8.760 Stunden. Modellreihe = Stundenmittel der Rohreihe (Abweichung 1,8e-15 MW, Temperatur 7e-15 K) |
| Einheit im Spaltenkopf | `MW`. Keine weitere Angabe (kein Kommentar, keine Anmerkungsspalte, kein README) |
| Skript, das die Rohreihe erzeugt | **keines im Repository**. Die Spalte steht schon in der Importdatei |
| Dokumentation | keine. Die Suche nach Kopernikus, SynErgie, Abwärmekataster in Skripten, Configs, Berichten und Papertexten ergibt keinen Treffer. Die Katasterdatei liegt nur als Datei im Datenordner |

## 2. Jahresenergie und Volllaststunden (gemessen)

| Größe | Wert |
|---|---|
| Mittel (Modell, stündlich) | 7,84 MW |
| Maximum (stündlich / Rohwert 15 min) | 11,73 MW / 12,44 MW |
| Minimum (stündlich) | 0,60 MW |
| Jahresenergie (Modell, Summe der 8.760 Stunden) | **68.684 MWh = 68,7 GWh/a** |
| Probe aus der Rohreihe | Mittel × 8.760 = 68.689 MWh, Summe × 0,25 h = 68.673 MWh (8 fehlende Viertelstunden) |
| Volllaststunden (Energie / stündliches Maximum) | **5.854 h** (mit dem 15-Minuten-Maximum 5.521 h) |
| Quelltemperatur `WRG_1` | Mittel 41,7 °C, 36,5 bis 44,7 °C |
| Stunden mit Wert größer 0 | 8.760 von 8.760 |

Profil (Tagesmittel 2025, Median je Wochentag, MW): Montag 7,3, **Dienstag 3,1**, Mittwoch bis Sonntag 9,4 bis 9,6. Samstag und Sonntag sind so hoch wie Werktage. 23 Tage haben ein Tagesmittel unter 2 MW. Vom 23.07. bis 31.08. liegt die Reihe in 14 von 40 Tagen unter 2 MW (Mittel dort 6,3 MW). Monatsmittel Januar bis Dezember: 7,8, 8,1, 8,2, 8,3, 8,3, 9,1, 6,6, 7,8, 8,3, 8,0, 8,0, 5,8 MW.

## 3. Abgleich mit den anderen Angaben im Repository

| Fundstelle | Aussage | Passt? |
|---|---|---|
| `REPORT_v6.md` B6 | Max 11,73, Mittel 7,84, P95 11,13 MW, Jahresenergie 68.684 MWh, 8.760/8.760 Stunden über 0 | ja, Zahl für Zahl |
| `REPORT_v11.md` Z. 182 bis 189 | Q_wrg höchstens 11,056 MW, unter der Grenze 11,73 MW. Stundenweise Prüfung nicht gemacht | seit A2 wird die Grenze stundenweise erzwungen |
| `Stadtbach_topo.yaml` Z. 653 | „HP lifting MAN/UPM low-temp industrial waste heat (WRG from Netz-Mitte)“ | nennt MAN **und UPM** als Quelle. Das Kataster kennt nur MAN. Eine UPM-Datei liegt nicht vor |
| `CALION_Paper2_Implementation_Statement.md` Z. 533 | „three waste-heat streams WRG1–3“ | **nein**: Roh- und Modelldatei haben nur WRG1 |
| `REPORT_v8.md` Z. 49 | `MAN_MW` passe zu „MAN industrial waste heat“ | **nein**: `MAN_MW` ist die gemessene **Verbraucherleistung** der MAN-Station (`merge_acron_sb.py`: Station `MAN_Waermeleistung_Station.xlsx`, Zone Mitte), Mittel 2,0 MW, 17,7 GWh/a. Das hat mit WRG1Q nichts zu tun |
| MAN-Kataster 2023 (`20241028_Daten Abwärme MAN 2023 …xlsx`) | neun Ströme, zusammen 56,5 GWh/a (Wasser 15 bis 21 °C: 37,5 GWh/a, Abgas 150 bis 316 °C: 17,3 GWh/a, Abluft 41 °C: 1,8 GWh/a) | **nein, nicht die Quelle** (siehe unten) |
| Paper-1-Prüfung (`CHECK_3h_2026-12.md`) | die Memmingen-Datei enthält dieselbe Reihe in 100 % der Stunden | bestätigt, siehe A6 |

Gründe, warum `WRG1Q` nicht aus dem Kataster stammt:
- **Jahresenergie:** 68,7 GWh/a gegen 56,5 GWh/a im ganzen Kataster. Nur der Luftstrom bei 41 °C (Kompressorstation A09, 1,8 GWh/a, höchstens 1,4 MW) hat eine ähnliche Temperatur wie `WRG_1`, das ist 2,6 % der Reihe.
- **Wochenprofil:** Alle neun Katasterströme sind am Wochenende nicht vorhanden. `WRG1Q` ist am Wochenende so hoch wie in der Woche.
- **Monatsgang:** Die Summe der Katasterströme schwankt je Monat zwischen 9 MW (Januar) und 18 MW (Juni), im Dezember liegt sie mit 14,4 MW an dritter Stelle. `WRG1Q` schwankt zwischen 5,8 und 9,1 MW, der Dezember ist dort der niedrigste Monat (5,8 MW). Beide haben ihr Maximum im Juni, sonst gleichen sich die Verläufe nicht.
- **Jahr:** Das Kataster ist 2023, die Reihe 2025.
- **Die Katasterdatei ist selbst nicht widerspruchsfrei** (Abwassereinleitung C36: 0,93 GWh/a Jahresmenge, aber Monatsmittel 0,8 bis 4,8 MW). Sie taugt also nicht als Maßstab für die Einheit.

## 4. Einheiten-Plausibilität (gemessen am Modell der 8-MW-Wärmepumpe)

Quellwärme, die eine 8-MW-Wärmepumpe bei COP 3,26 braucht: 5,55 MW.

| Annahme für die Reihe | Mittel | Jahr | Stunden unter Bedarf | Wärme der 8-MW-WP, durch die Quelle begrenzt (Maximum ohne Grenze 70,1 GWh th) |
|---|---|---|---|---|
| **wie in der Datei (MW)** | 7,84 MW | 68,7 GWh/a | 1.879 h (21 %) | **61,5 GWh th** |
| Faktor 4 größer (wenn die Zahlen 15-Minuten-Energie wären) | 31,4 MW | 274,7 GWh/a | 519 h (6 %) | 68,9 GWh th |
| Faktor 1/4 (wenn die Reihe eine Summe über 4 Viertelstunden wäre) | 1,96 MW | 17,2 GWh/a | 8.760 h (100 %) | 24,8 GWh th |

Der Faktor 4 nach oben ist wegen des Katasters (275 GWh/a, fast 5-mal die gesamte MAN-Abwärme) ausgeschlossen. Der Faktor 1/4 wäre größenordnungsmäßig näher am Kataster, ist aber durch nichts belegt. Aus dem Repository folgt: **Einheit MW ist die einzige lesbare Deutung der Datei, die Herkunft der Zahl ist unbelegt.**

Für die Rechnung heißt das: Bei einer 8-MW-Wärmepumpe begrenzt die Quelle in 21 % der Stunden (dienstags und im Sommerblock), die WP-Wärme sinkt dadurch um 12 % (70,1 auf 61,5 GWh th). Würde die Reihe ein Viertel betragen, sänke sie um 65 % (auf 24,8 GWh th). **Die Einheit entscheidet damit direkt über den Wert der Wärmepumpe, und über alles, was aus ihr folgt (Speicherwert mit WP, Standortvergleich B2/B5).**

## 5. Offene Fragen (brauchen eine Antwort von dir oder vom Datenlieferanten)

1. Wer hat die Spalte `WRG1Q MW` in `2025_04_14_Import_Data_stadtbach.xlsx` erzeugt, aus welcher Messung oder Schätzung, und ist ein Wert die mittlere Leistung der Viertelstunde in MW? Die Spaltenüberschrift sagt MW, mehr nicht.
2. Ist die Quelle MAN, UPM oder beide? Das Kataster (nur MAN, 2023) erklärt die Reihe nicht.
3. Warum ist der Dienstag so niedrig (3 MW gegen 9,5 MW) und das Wochenende nicht? Das sieht wie ein echter Anlagengang aus (Wartungstag, Sommerabschaltung ab 23.07.), ist aber nirgends dokumentiert.

Solange die Frage 1 offen ist, rechne ich die WP8-Punkte nicht. Alle Punkte ohne WP (WP0-T0) und der Quelle-unabhängige Teil des Auftrags laufen.
