**SPUR-STAND:** **SPUR_LEER_NICHTS_FREIGEGEBEN: beide Spuren leer, weil nichts Freigegebenes vorliegt.** Kein Solver, keine neuen Läufe; nur der Wächter `v14_watch` läuft. Spuren bleiben leer, bis Sie etwas freigeben.

# v16 Teil A — Stil und Pilotabbildung F3 (Stand 2026-12-21, 15:25) — STOPP, Stilfreigabe nötig

Geschrieben für: Lukas, als Antwort auf `docs/paper_2/agent_prompts/v16_Abbildungen.md`, Teil A. Teil 0 steht in `REPORT_v16_teil0.md` (Commit 12e8007). **Ich warte auf Ihre Wahl der Schrift und die Stilfreigabe; Teil B und C beginnen erst danach.**

## Was Sie ansehen sollen

Pilot F3 (*Temperature levels, DHN-A*), 190 mm breit, in beiden Schriftvarianten. Dateien in `results/paper2_figures/v16/` (der Ordner ist in `.gitignore`, die Pilotdateien sind mit `git add -f` im Repo):

| Variante | PDF | PNG (600 dpi) | SVG | Farbsehschwäche und Graustufen (ein Blatt) |
|---|---|---|---|---|
| **(i) Serif, Latin Modern Roman** (wie der LaTeX-Text) | `Figure_3_serif.pdf` | `Figure_3_serif.png` | `Figure_3_serif.svg` | `Figure_3_serif_cvd.png` |
| **(ii) Sans, Arial** (Stack aus `_style.py`) | `Figure_3_sans.pdf` | `Figure_3_sans.png` | `Figure_3_sans.svg` | `Figure_3_sans_cvd.png` |

Dazu `figure_data_F3.csv` (alle geplotteten Werte mit Quelle, R9) und `cvd_distances_F3.csv`. Die Pilotdateien tragen den Zusatz `_serif`/`_sans`; im Endsatz heißen sie `Figure_3.pdf` usw.

## Ergebnis in Kürze

- Beide Varianten sind sauber exportiert: **PDF 190,0 × 118,0 mm, alle Fonts eingebettet (TrueType, `pdffonts`: emb yes), keine Poppler-Warnung, keine Metadaten außer dem Titel „Figure 3“**. Kleinste Schrift **7,2 pt** (Legenden und Zahlenangaben), Achsenbeschriftung 7,5 pt, Achsentitel 8 pt, kleinste Linie 0,5 pt (Gitter, Schraffur).
- Zahlen: Alle Werte stammen aus `hk2rl.csv`, `t2_interaction_IS.csv` und (für die Stufe mit 40 °C Rücklauf) aus `v16/tables/sw_je_stufe.csv`. Das Skript bricht ab, wenn ein Lauf nicht `ok`/`imprecise` ist oder wenn die aus `runs_v14.csv` neu gerechneten Differenzen um mehr als 1 € von `hk2rl.csv` abweichen (kein Abbruch eingetreten). Erwartung S_W (40 °C Rücklauf) [541; 606] k€/a bestätigt.
- Farbsehschwäche: alle Serien bleiben in Deuteranopie, Protanopie, Tritanopie und Graustufen unterscheidbar (Tabelle unten). Die drei Einspeiseleitungen sind zusätzlich über Schraffur unterscheidbar, nicht nur über Farbe.

## Was die Abbildung zeigt (Aussage: Vorlauf senken ohne Rücklauf kostet über die Transportkapazität, Rücklauf senken stellt sie wieder her, der WP-Wert folgt dem Engpass)

- **(a)** ΔTAC gegen *measured* als Intervallbalken, ohne Speicher, without HP (grau) und with HP (blau): *lowered supply* +1,44 bis +1,50 / +0,79 bis +0,85 M€/a, 40 °C Rücklauf +0,10 bis +0,14 / −0,32 bis −0,26, 35 °C Rücklauf −0,31 bis −0,26 / −0,69 bis −0,65. Alle Intervalle aufgelöst (gefüllt).
- **(b)** Stunden an der Einspeisegrenze (≥ 99 % des Massenstromlimits), gestapelt nach WI, BCHP, GT, Raute = mindestens eine Leitung: 314 / 4.554 / 2.043 / 815 h.
- **(c)** Wert der WP als Intervall, SCOP darüber: [144; 185] / [779; 851] / [541; 606] / [520; 575] k€/a bei SCOP 2,86 / 3,94 / 3,99 / 4,07.

## Abweichungen vom Auftragstext (bitte ansehen)

1. **Anordnung:** (a) liegt über die volle Breite, (b) und (c) darunter, statt drei Panels nebeneinander. Bei 190 mm sind die vier Stufenbeschriftungen („lowered supply, 40 °C return“) in drei Spalten nicht lesbar ohne zu drehen. Alle drei Panels bleiben in einer Abbildung (R8).
2. **„Gestapelt nach Einspeiseleitung“ in (b):** Die Leitungen sind teils gleichzeitig am Limit, die Stapelhöhe (6.371 h bei *lowered supply*) ist deshalb eine Summe von Leitungsstunden und größer als die Raute (4.554 h). Das steht in der Legende („stack: hours per feeder“). Wenn Sie lieber nebeneinanderstehende Balken je Leitung wollen, ist das eine Zeile im Skript.
3. **Stufe *measured* in (a)** hat keinen Balken (Differenz zu sich selbst ist 0 per Definition, ein Intervall um 0 wäre ein leeres Bild). Beschriftet „reference“.
4. **Farben:** Die Einspeiseleitungen sind in drei Orangetönen mit Schraffur gezeichnet (Orange = Verschlechterung/Engpass, R6), damit Grün (Speicher) und Blau (WP) ihre Bedeutung behalten. Grau steht für „ohne WP“.
5. **Frutiger ist auf diesem Rechner nicht installiert.** Variante (ii) fällt deshalb nach der Regel in `_style.py` auf **Arial** zurück, nicht auf die Hausschrift. Frutiger ist ohnehin lizenziert und für ein Journal nicht einbettbar; für die Wahl zählt der Unterschied Serif gegen Sans.
6. **Latin Modern:** Die lokalen Dateien (MiKTeX) sind CFF-OpenType. matplotlib schreibt sie als TrueType-Font in die PDF, das ergab beim ersten Versuch einen Fehltyp im PDF (Poppler-Warnung). Ich wandle die vier Schnitte deshalb einmal in TrueType um (`scripts/paper_2/figures_v16/_lm_ttf.py`) und benenne sie „LM Roman TT“, weil die GUST-Lizenz bei geänderten Schriften einen neuen Namen verlangt. Die umgewandelten Dateien bleiben lokal (`results/.../_fonts/`), werden nicht weitergegeben.
7. **Wertangaben in der Abbildung** (z. B. „+1,44 to +1,50“): sie stehen zusätzlich zu den Balken, damit die Zahl ohne Tabelle prüfbar ist. Ohne Gedankenstriche („to“). Falls Ihnen das zu dicht ist, nehme ich sie heraus und lasse nur die Achse.

## Farbsehschwäche und Graustufen (`check_cvd_v16.py`, Machado et al. 2009, Schweregrad 1,0; Graustufen = BT.601-Luma)

Kleinster Farbabstand (CIE76 ΔE) zwischen zwei Serienfarben derselben Abbildung:

| Ansicht | kleinster Abstand | Paar |
|---|---|---|
| normal | 26,8 | WI gegen BCHP (Orange dunkel / mittel, zusätzlich Schraffur) |
| Deuteranopie | 26,8 | dasselbe Paar |
| Protanopie | 26,1 | dasselbe Paar |
| Tritanopie | 20,9 | dasselbe Paar |
| Graustufen | 0,2 (grau gegen BCHP-Orange, stehen aber in verschiedenen Panels) / **19,6 bis 40,7 innerhalb eines Panels** | WP-Paar grau/blau 34,7, Leitungen 19,6 bis 40,7 |

Das Paar „ohne WP“ gegen „mit WP“ (Panel a) liegt in allen Ansichten bei ΔE 29,8 bis 36,2. Als grober Richtwert für Flächen nehme ich ΔE ≥ 20 (eigene Annahme, keine Norm). Knapp darunter liegt nur BCHP gegen GT in Graustufen (19,6); dort trennt zusätzlich die Schraffur und die Höhe im Stapel. Die Simulation ist eine Rechnung auf den Pixeln, kein Test mit Betroffenen.

## Anonymität (Vorprüfung, die vollständige Prüfung ist Teil C)

Titel/Autor/Erzeuger der PDF leer bis auf „Figure 3“, im PDF-/SVG-Text und in `figure_data_F3.csv` kein Treffer auf Stadtbach, Memmingen, Augsburg, Lechhausen, MAN, AVA, HKW, BMHKW, GT-Ost, e-con, `j_…`, Benutzer- oder Pfadnamen. Die Spaltennamen der Quelltabelle mit Anlagennamen (`sat_ava_WP0` usw.) werden in `figure_data` als `sat_WI_WP0` usw. geschrieben; der Prüfer in Teil C bildet sie zurück.

## Was ich von Ihnen brauche (Teil A endet hier)

1. **Schrift:** (i) Serif Latin Modern oder (ii) Sans. Meine Empfehlung: **(i) Serif**, weil Manuskript und Abbildung dieselbe Schrift tragen und das Review-Paper dasselbe tut; Sans wirkt auf 190 mm klarer, wenn Sie die Abbildungen nachträglich skalieren müssen.
2. **Stilfreigabe** inklusive der drei Layout-Entscheidungen 1, 2, 7 oben.
3. Aus Teil 0 weiterhin offen (blockiert nichts in Teil A, aber Teil B): Definition der Teilabsicherung für F4b („gleiches Design“ empfohlen), Woche für F5a (Standard 17.–23. März oder Median-Woche 17.–23. Februar oder beide), GB-Leistung und P_peak-Definition für T2/F2, Wortlaut „vermascht“ für F2 (beide Modellgraphen sind Bäume).

## Neu

`scripts/paper_2/figures_v16/_style_v16.py`, `_lm_ttf.py`, `fig_f3_temperature_levels.py`, `check_cvd_v16.py`; `_data_v16.py` ergänzt um den Namensabgleich der Quellspalten. Keine Ergebnisdatei und kein Modellcode verändert, Schlüssel `75ce83dc1bdcee2a` unberührt.
