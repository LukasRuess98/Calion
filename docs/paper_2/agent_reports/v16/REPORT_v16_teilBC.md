**SPUR-STAND (22.12.2026, 15:20):** Lane A (CPUs 0–15) rechnet B1 `SB-HK0-WP0-T0-none-FL` (adoptiert, Solve PID 49596, ca. 24 GB), Lane B (CPUs 16–31) rechnet B2 `SB-HK2-WP0-T0-none-FL` (adoptiert, Solve PID 91760, ca. 28 GB). Queue-Manager PID 15588 läuft seit 14:13, Watcher läuft, keine STOP-Datei, freier RAM 74 GB. Erwartetes Ende von B1/B2 ca. 15:40. Dieser Auftrag (v16 Teil B und C) hat keinen Solver benutzt und nichts auf den Lanes verändert. Hilfsskripte liefen nur auf CPU 32.

# v16.1 Teil B und C — Abbildungen F1–F7, Tabellen, Prüfungen (Stand 22.12.2026)

Geschrieben für: Lukas, als Antwort auf `v16_1_Stilfreigabe.md` (Serifenschrift, Auswärtsrundung, Februar-Woche) und `docs/paper_2/agent_prompts/v16_Abbildungen.md`, Teil B und C ohne F8. Alle Zahlen stammen aus Dateien des Repositorys (R1); Prüfskripte und Ergebnisse siehe Abschnitt 7. **STOPP nach Teil C:** Nichts davon ist ins Manuskript kopiert, F8 folgt erst nach v17 Teil D.

## 1. Ergebnis in Kürze

1. **Sieben Abbildungen stehen** (F1–F7, 190 mm Breite, Latin Modern Serif, PDF/SVG/PNG 600 dpi) und **neun Tabellen** (Tabelle 2–4 des Manuskripts sowie S1–S6, jeweils `.tex` aus CSV erzeugt, nicht getippt).
2. **Prüfung 1 (figure_data gegen Quelltabellen): 0 Abweichungen.** Von 1 477 Zeilen wurden 1 378 unabhängig aus der Quelle neu gelesen und stimmen überein, 94 weitere (F2) über Mengenvergleich. Nur 5 Zeilen (Kästchen des Ablaufschemas in F1) haben keine Zahlenquelle. Alle 77 Intervallzeilen sind genau die Auswärtsrundung der exakten Werte.
3. **Prüfung 2 (Anonymität): 0 Treffer** in 108 Durchsuchungen (18 PDF-Dateien × Text, Metadaten, Rohbytes, SVG, PNG-Metadaten, Dateiname) und in allen 18 Tabellendateien.
4. **Prüfung 3 (Format):** alle Breiten 190,0 mm, alle Schriften eingebettet (TrueType, fonttype 42), PNG 4 488 px bei 600 dpi = 190,0 mm, SVG vorhanden. **Zwei Befunde:** (a) tiefgestellte Indizes (S_T, I_S, S_WT) stehen in F1, F4, F6, F7 mit 5,0–5,6 pt unter den 7 pt, aller Fließtext ist ≥ 7,2 pt; (b) im Graustufendruck sind Orange und Grau gleich hell (Abschnitt 5).
5. **Prüfung 4 (Begriffe): 0 Treffer** für HK0, HK2, RL3, RL4, WP0, WP8, T146, T14 und „source“ in den Abbildungstexten und Tabellen. Bei der Prüfung fielen zwei Verstöße gegen „Speicher immer mit MWh (m³)“ auf (F4-Titel und -Legende, F5-Titel) und wurden behoben.
6. **Ein inhaltlicher Befund für Dich (Abschnitt 6, Punkt 1):** In F2 ergibt die Summe der Knotenwärme aus `nodes_summary.csv` **622,6 GWh/a (DHN-A) und 9,5 GWh/a (DHN-B)**, die Verbraucherwärme D_a in Tabelle 3 (aus `dispatch_hourly.csv`) dagegen **640,4 und 11,7 GWh/a**. Die Lücke von 17,7 GWh/a (2,8 %) bzw. 2,3 GWh/a (19,5 %) ist nicht geklärt. In keiner Abbildung steht eine absolute Knotenzahl, nur relative Symbolflächen.

## 2. Gelieferte Dateien

Alle unter `results/paper2_figures/v16/` (per `git add -f`, weil `results/` ignoriert wird). Zu jeder Abbildung gibt es `Figure_<n>.pdf/.svg/.png` und dieselbe Datei unter dem sprechenden Namen, dazu `figure_data_F<n>.csv`.

| Nr. | PNG | Inhalt |
|---|---|---|
| F1 | `Figure_1.png` | (a) Rechenraster Stufe × Wärmepumpe × Speicherort für DHN-A und DHN-B aus der Lauftabelle, (b) Ablauf Festdesign → Jahresoptimierung → zertifiziertes Intervall → Differenzen → Urteil |
| F2 | `Figure_2.png` | Netzschema beider Netze als Baum wie modelliert, Einheitslängen, ohne Geografie |
| F3 | `Figure_3.png` | Temperaturstufen (aus Teil A, Serif, Auswärtsrundung) |
| F4 | `Figure_4.png` | Wert des Hub-Speichers, Annuitäten, Break-even-Tankpreis, Teilabsicherung „gleiches Design“ |
| F5 | `Figure_5.png` | Mechanismus: Woche 17.–23. Februar 2025 mit grau hinterlegten Stunden voller Zuleitung, Lade-/Entladeenergie je Preisviertel, Erzeugung und Auslastung |
| F6 | `Figure_6.png` | Hub gegen Wärmepumpenstandort, Wechselwirkung I_S je Stufe mit Urteil |
| F7 | `Figure_7.png` | DHN-B Sensitivitäten und Vergleich DHN-A/DHN-B je MWh |
| Tab. 2–4 | `tables/Table_2_parameters`, `Table_3_networks`, `Table_4_storage_points` (`.tex` und `.csv`) | Parameter, Netze und Erzeuger, alle Speicherpunkte |
| S1–S6 | `tables/Table_S1_exchanger_cost` … `Table_S6_dhn_b_mechanism` | Wärmetauscherkosten, Entlademodus und 100 MW, ohne Zyklenstrafe, volle Kostenzeilen, Breite je Lauf gegen Toleranz, DHN-B-Mechanismus |
| Farbsehen | `Figure_<n>_cvd.png` | Blatt je Abbildung: Original, Deuteranopie, Protanopie, Tritanopie, Graustufen |

Stil nach Freigabe: Serif Latin Modern, Werte überall nach außen gerundet (auch in `figure_data`, dort zusätzlich `lo_exact`/`hi_exact`), Stufe immer „lowered supply, 45 °C return“, DHN-B-Balken in F3a „DHN-B (no bottleneck)“, F4b mit „gleichem Design“, F5a mit der Medianwoche der Heizperiode (Regel in `fig_f5_mechanism.py`, Ergebnis 17.–23. Februar 2025).

## 3. Prüfung 1: figure_data gegen Quelltabellen

Skript `scripts/paper_2/figures_v16/check_figdata_v16.py`, Ergebnis `checks/check1_figure_data_vs_source.csv` und `checks/check1_F2_networks.csv`. Jede Zeile wird mit ihrer eigenen Quellangabe (Datei, Auswahl, Spalte) neu aus der Quelltabelle oder dem Laufordner gelesen und gegen den gespeicherten Wert verglichen.

| Abb. | Zeilen | unabhängig neu gelesen, gleich | nicht neu gelesen |
|---|---|---|---|
| F1 | 41 | 36 (Lauftabelle: Lauf vorhanden oder nicht) | 5 (Kästchen des Ablaufschemas) |
| F2 | 94 | 94 über Mengenvergleich (Rohrdurchmesser 32/14, Knotenwärme 33/15) | 0 |
| F3 | 35 | 35 | 0 |
| F4 | 40 | 40 | 0 |
| F5 | 1 221 | 1 221 (Preis, Lade-/Entladeleistung, Speicherstand aus `dispatch_hourly.csv`, Strom aus dem Lösungsdump, Zuleitungsregel ≥ 99 % aus `pipe_state_hourly.parquet` neu gerechnet) | 0 |
| F6 | 18 | 18 | 0 |
| F7 | 28 | 28 | 0 |

- **Abweichungen: 0.** Bei den Intervallzeilen (77) ist der gedruckte Wert in jedem Fall exakt die Auswärtsrundung des exakten Werts (54 Zeilen ohne, 6 mit einer, 16 mit zwei, 1 mit vier Nachkommastellen); die Abweichung vom exakten Wert liegt also immer unter einer Rundungsstufe und immer nach außen.
- Beim ersten Durchlauf fiel in F3 eine fehlende Einheitenangabe in der Spaltenbeschreibung (S_W in €, gespeichert in k€/a) auf. Die Werte waren richtig, die Beschreibung ist ergänzt, F3 neu erzeugt (Bild unverändert).
- **Offener Punkt F2:** Die Summe von `Q_demand_total_mwh` über alle Knoten (622,63 und 9,46 GWh/a) ist kleiner als die Summe von `Q_demand_total_MW` in `dispatch_hourly.csv` (640,35 und 11,74 GWh/a, so in Tabelle 3). Der Stundenzustand `nodes_state_hourly.parquet` ergibt dieselbe Knotensumme wie `nodes_summary.csv`. Ursache nicht geklärt. Die Netzverluste erklären sie nicht (DHN-A: 13,2 GWh/a Verluste bei lowered supply gegen 17,7 GWh/a Lücke).

## 4. Prüfungen 2 und 4: Anonymität und Begriffe

Skript `check_format_v16.py`, Ergebnisse `checks/check2_anonymity.csv`, `checks/check4_terms.csv`.

- **Anonymität:** Liste aus `_data_v16.FORBIDDEN` (Stadtbach, Memmingen, Augsburg, Lechhausen, MAN, AVA, HKW, BMHKW, GT-Ost, e-con, `j_`, Benutzer- und Pfadnamen). Durchsucht je Datei: extrahierter PDF-Text, PDF-Metadaten (`pdfinfo`), lesbare Rohbytes des PDF, der gesamte SVG-Text samt Metadaten, PNG-Textblöcke, Dateiname. **0 Treffer in 108 Durchsuchungen.** Die Rohbyte-Suche zählt nur lesbare Abschnitte (≥ 6 druckbare Zeichen), weil komprimierte Datenströme zufällige Kurztreffer wie `j_` erzeugen; die Treffer (`j_`, `hkw`) in den Figure_3-PDFs wurden einzeln als Binärrauschen bestätigt.
- **Tabellen:** alle 18 Dateien (`.tex` und `.csv`) ohne Treffer. Eine Tabellenfußnote begann mit „Sources“; sie lautet jetzt „Origin of the values“, damit das Wort nirgends vorkommt. Die Zeile „Source“ der Wärmepumpe in Tabelle 2 heißt „Heat input of the HP“.
- **Begriffe:** keiner von HK0, HK2, RL3, RL4, WP0, WP8, T146, T14 und nicht das Wort „source“ im Text der 18 PDFs. Speichergrößen stehen überall als „MWh (m³)“; behoben wurden F4 (Titel „Hub TES, 146 MWh“ und Legende „hub TES (146 MWh)“, jetzt ohne Größe, die Größen stehen mit Volumen unter den Stufen) und F5 (Titel jetzt „hub TES 146 MWh (3 452 m³)“).
- **Hinweis zu `figure_data`:** In 192 von 1 477 Zeilen enthalten die Spalten `source_selector`/`source_column` interne Codes (z. B. `HK=HK0, site=hub, WP_MW=0`), weil sie die Zeilen der Quelltabellen im Repository benennen. In den Abbildungen und Tabellen steht keiner. Wenn `figure_data` ins Supplement geht, sollten diese beiden Spalten entweder entfallen oder übersetzt werden (Entscheidung Punkt 5).

## 5. Prüfung 3: Format und Farbsehen

Skript `check_format_v16.py`, Ergebnis `checks/check3_format.csv`, `checks/check3_cvd.csv`.

| Prüfpunkt | Ergebnis |
|---|---|
| Seitenbreite | 190,0 mm bei allen 18 PDFs, 1 Seite |
| Schriften (`pdffonts`) | alle eingebettet, CID TrueType (fonttype 42) |
| PNG | 4 488 px bei 600 dpi = 190,0 mm, gleich der PDF-Breite |
| SVG | zu jeder Abbildung vorhanden |
| kleinste Schrift, Fließtext, Achsen, Legenden | 7,2 pt |
| kleinste Schrift, Indizes in Formeln | F1 5,04 pt, F4 5,04 pt, F6 5,60 pt, F7 5,04/5,60 pt (nur die Indexbuchstaben T, S, W, WT); F2, F3, F5 keine |

**Farbsehen (Machado-Simulation, Abstand ΔE76 der kleinsten Farbpaare je Abbildung, automatisch aus den dominanten Flächenfarben bestimmt):**

| Abb. | normal | Deuteranopie | Protanopie | Tritanopie | Graustufen |
|---|---|---|---|---|---|
| F1 | 10,6 | 0,7 | 9,1 | 13,4 | 6,3 |
| F2 | 34,4 | 14,0 | 19,4 | 24,6 | 0,2 |
| F3 | 16,8 | 11,9 | 11,9 | 15,2 | 0,2 |
| F4 | 19,5 | 6,3 | 2,2 | 22,3 | 0,2 |
| F5 | 9,1 | 4,8 | 4,5 | 7,5 | 3,4 |
| F6 | 30,8 | 0,7 | 10,6 | 24,6 | 7,6 |
| F7 | 19,5 | 6,3 | 2,2 | 22,3 | 0,2 |

Die kleinen Werte sind fast alle Paare, die nicht allein über die Farbe getrennt werden müssen: gefüllte gegen hohle Balken (F1, F6: der hohle Rand ist Grau, der gefüllte Balken Grün, Unterschied zusätzlich durch weiße Füllung), Gitternetzgrau gegen Hellgrün (F4, F7), Grauschraffur gegen hellgrüne Balken (F5). **Echte Schwäche:** Orange (`#F58220`) und das Referenzgrau (`#8C9EA8`) haben dieselbe Helligkeit, also im Schwarzweißdruck ΔE 0,2 (F2 Zuleitungen gegen Rohre, F3/F4/F7 Anschlussannuität gegen Tankannuität). Die Elemente sind durch Lage, Legende und in F4/F7 durch Stapelung getrennt, in F2 aber nur durch die Farbe der Zuleitungen. Ich habe nichts geändert, weil Orange als Verschlechterungsfarbe festgelegt ist. Die Blätter `Figure_<n>_cvd.png` habe ich erzeugt, aber nicht einzeln durchgesehen; geprüft ist nur die Zahl.

## 6. Abweichungen von der Bestellung und offene Entscheidungen

Zu entscheiden von Dir (Reihenfolge nach Gewicht):

1. **Knotenwärme gegen D_a (F2/Tabelle 3):** siehe Abschnitt 3. Falls Tabelle 2 und F2 nebeneinander im Text stehen, sollte geklärt sein, welche Summe das Review-Paper meint (dort ≈ 0,6 TWh/a, hier 622,6 beziehungsweise 640,4 GWh/a). Ich nenne in Tabelle 3 den Wert aus `dispatch_hourly.csv`, wie in Teil 0. P_peak 203,2 MW und D_a stehen nur dort, keine Prozentanteile in F2 (wie bestellt), die Abweichung zum Review-Paper (≈ 190 MW, 0,6 TWh/a) bleibt offen.
2. **Indizes unter 7 pt:** Mathtext setzt Indizes bei 70 % der Schriftgröße (5,0–5,6 pt). Ein Gegenversuch mit 100 % sieht aus wie eine verrutschte Grundlinie, 85 % ergibt immer noch 6,1 pt. Ich habe die Standardsetzung belassen. Alternativ schreibe ich die Größen ohne Index („ST“ statt S_T), das ändert aber die Notation des Textes.
3. **Orange gegen Grau im Graustufendruck:** nur relevant, falls das Manuskript auch schwarzweiß erscheint; Abhilfe wäre eine Schraffur oder Strichelung der Zuleitungen in F2.
4. **Abweichungen vom Auftrag:** F6 hat drei Felder (a) DHN-A, (b) DHN-B, (c) I_S statt zwei; die Differenz „Hub minus Wärmepumpenstandort“ steht als Text unter den Stufen, I_S trägt das Urteilswort (substitutes, complements, not resolved). F7(c) zeigt beide Stufen (measured und lowered supply, 45 °C return) je MWh statt nur measured. F1(a) enthält zusätzlich die Zeile „lowered supply, 40 °C return“ (nur Referenz gerechnet). F1 und F2 sind Neubau dieses Teils.
5. **`figure_data` mit internen Codes** in 192 Zeilen (Spalten Auswahl/Quelle): streichen oder übersetzen, bevor es ins Supplement geht (Abschnitt 4).
6. **Bezeichnungen, die nicht in der Liste standen:** in DHN-B heißen die Erzeuger „CHP“ (Gasmotor 0,2 MW), „BM“ (Biomasse) und „GB“; EB ist nicht beschriftet, weil seine Leistung in den Läufen 0 ist. Falls das Paper andere Kürzel führt, ist es eine Zeile im Skript.
7. **Standort der Wärmepumpenspeicher:** der „HP-gekoppelte“ Speicher sitzt im Modell am Wärmepumpenknoten aus `TES_NODE` (DHN-A und DHN-B je ein Knoten). In F2 ist dieser Knoten markiert; für DHN-B als „hypothetical HP site (existing node, no HP today)“.
8. **Zahlen, die kein Intervall sind:** F5 (Woche, Erzeugung) zeigt die gefundenen Lösungen der Läufe, keine Schranken; ein Satz in der Bildunterschrift wäre nötig. F6: die Wechselwirkung I_S bei Speicher am Wärmepumpenstandort ist strukturell und nicht gezeichnet (Fußnote nötig). Der Annuitätenfaktor 0,0701 1/a enthält den Wartungsanteil (0,0651 + 0,005). Eine DHN-B-Jahresarbeitszahl fehlt (Luftquelle), in Tabelle 2 steht „–“.
9. **Ordner:** `Figure_3_sans*`/`Figure_3_serif*` (Pilot aus Teil A) und `_fonts/` (vier Latin-Modern-Dateien, die das Stilmodul lädt) liegen weiter im Ordner und im Repository; gelöscht habe ich nichts.

## 7. Skripte, Ablage, Tests

- Abbildungen: `scripts/paper_2/figures_v16/fig_f1_method.py` … `fig_f7_dhn_b_comparison.py`, gemeinsame Teile `_data_v16.py`, `_style_v16.py`; Tabellen `build_tables_v16.py`.
- Prüfungen: `check_figdata_v16.py` (1), `check_format_v16.py` (2 bis 4), `check_cvd_v16.py` (Farbsehblatt); Ergebnisse in `results/paper2_figures/v16/checks/`. Alle Prüfungen sind wiederholbar (`python scripts/paper_2/figures_v16/<name>.py`) und laufen in unter zwei Minuten ohne Solver.
- Nicht automatisch geprüft: ob eine Beschriftung inhaltlich zur Abbildung passt (jede Abbildung habe ich einmal im PNG angesehen), die Farbsehblätter (nur Zahlen), die Lesbarkeit im Druckformat.
- Nächster Schritt laut Auftrag: **STOPP nach Teil C.** F8 erst nach v17 Teil D, nichts ins Manuskript kopiert. Der kurze v17.2-Bericht (Pumpenstrom, Ladung aus Netzwasser, Evidenz) folgt, sobald B1 und B2 fertig sind.
