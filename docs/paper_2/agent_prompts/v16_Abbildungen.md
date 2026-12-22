# AGENT-AUFTRAG Paper 2 — v16 „Abbildungen für das Manuskript“ (2026-12-21)

Liegt bereits unter `docs/paper_2/agent_prompts/v16_Abbildungen.md` (Branch `p2_v9_consolidation`). Unverändert committen.
Grundlage: `docs/paper_2/WRITING_BRIEF.md` (Writing-Session, 21.12.). **Kein Solver, keine neuen Läufe.** Jeder abgeschlossene Teil:
sofort committen und pushen. Beweisregel wie bisher. `SPUR_LEER_NICHTS_FREIGEGEBEN` zuoberst in jedem Report.
Zieljournal **ECM** (≤ 15 Abbildungen und Tabellen zusammen, Abbildungen als eigene Dateien, Vektor-PDF mit eingebetteten Fonts).

## Ausgangslage
- Die vorhandenen Abbildungsskripte (`scripts/paper_2/figures/fig_*.py`, `fig_tes_value_story.py`, `submission_pack/01_figures/`)
  erzählen die **alte These** (46 Szenarien, k ⇔ COP ⇔ V_TES, S1–S5) und enthalten **fest eingetippte Zahlen** und **Klarnamen**
  (Stadtbach, Memmingen, HKW, AVA, MAN, j_…). Sie werden **nicht** angepasst, sondern ersetzt. Nichts löschen: in der Kopfzeile
  jedes alten Skripts „SUPERSEDED by v16“ vermerken, sonst unverändert lassen.
- Neu: `scripts/paper_2/figures_v16/` (ein Skript je Abbildung + `_style_v16.py`), Ausgabe `results/paper2_figures/v16/`.
- `_style.py` liefert Palette und Exportfunktion. `_style_v16.py` importiert daraus und ergänzt nur, was unten festgelegt ist.

## Feste Regeln (gelten für jede Abbildung)
| Nr | Regel |
|---|---|
| R1 | **Zahlen nur aus Dateien lesen**, nie eintippen. Erlaubte Quellen: `agent_reports/v14/runs_v14.csv`, `v14/tables/{endtabelle,hk2rl,standort_vergleich,t2_interaction_IS}.csv`, `v15/tables/{hub_mechanismus,kostenzeilen,endtabelle_mm,standort_vergleich_mm,t2_interaction_IS_mm,mm_minlast_0_10_25,mm_sens30,sb_gegen_mm,mm_mechanismus}.csv`, Stundenwerte der v14/v15-Läufe (`dispatch_hourly.csv`). Nichts aus v6–v13, `_archive/`, `submission_pack/`. Spalte `TES_direct_share` nie verwenden. |
| R2 | Nur Läufe mit Status `ok` oder `imprecise`. Jeder andere Status bricht das Skript ab (kein stilles Weglassen). |
| R3 | **Intervalle als Intervalle zeigen**: Balken bzw. Linie von LB bis UB, keine Mittelwerte als Punkt ohne Spanne. Urteil kodiert: aufgelöst = gefüllt, nicht aufgelöst (0 im Intervall) = hohl, grau umrandet. Nulllinie immer sichtbar (INK_SOFT, 0,8 pt). Punktschätzungen „ohne Zyklenstrafe“ nur im Anhang. |
| R4 | **Anonymisierung:** Netze **DHN-A** (Stadtbach) und **DHN-B** (Memmingen). Erzeuger **GCHP** (HKW), **GT** (GT-Ost), **WI** (AVA), **BCHP** (BMHKW), **GB** (Gaskessel), **EB** (P2H), **HP**. Knoten nur „production hub“, „HP node“. Speicherstandorte: **hub TES** und **HP-coupled TES** (nie „source“). Keine Orts-, Stadtteil-, Firmen-, Anlagen- oder `j_…`-Namen in Beschriftung, Dateiname, SVG-Text, PDF-Metadaten oder Pfaden in Metadaten. Leistungen als Anteil von P_peak, Energien als Anteil von D_a; Kosten in k€/a bzw. M€/a absolut. |
| R5 | **Begriffe:** Temperaturstufen *measured*, *lowered supply*, *lowered supply, 40 °C return*, *lowered supply, 35 °C return*. Keine Szenariocodes (HK0, HK2, RL35, WP8, T146 …). HP-Fälle „without HP“ / „with HP“. Englisch britisch. Speicher immer mit **MWh und m³** (z. B. „146 MWh (5,530 m³)“). |
| R6 | **Stil wie das Review-Paper** (gleiches Netz DHN-A, gleicher Autor): Speicher/Hub = `#179C7D`, HP = `#005B7F`, Referenz/ohne Speicher = Grau (`#8C9EA8`), Verschlechterung = `FHG_ORANGE`. Panelbuchstaben „(a)“, „(b)“ fett oben links. Dünne Gitterlinien, keine oberen/rechten Achsen. Schrift siehe Teil A (Entscheidung Lukas). Einheiten in eckigen Klammern: „[k€/a]“. |
| R7 | **ECM-Format:** Breite 90 mm (einspaltig) oder 190 mm (zweispaltig), Schrift im Druck ≥ 7 pt, Linien ≥ 0,5 pt. Export PDF (Fonts eingebettet, `pdf.fonttype 42`) + SVG + PNG 600 dpi. Dateinamen `Figure_<n>.pdf` in der Reihenfolge des Manuskripts, zusätzlich sprechender Name. |
| R8 | **Ein Bild, eine Aussage.** Mehrteilige Abbildungen nur, wenn alle Panels dieselbe Aussage tragen (ECM rät von zusammengesetzten Einzelgrafiken ab). Höchstens 3 Panels je Abbildung. |
| R9 | Jede Abbildung schreibt `figure_data_F<n>.csv` mit **allen geplotteten Werten** und ihrer Quelle (Datei, Zeile/Spalte). |

## Teil 0 — Inventar und abgeleitete Größen (ohne Solver, sofort)
1. Liste aller alten Abbildungsskripte und -dateien mit Vermerk „superseded“ (Tabelle im Report). Die PPTX-Dateien in
   `docs/paper_2/figures/` tragen Klarnamen im Dateinamen: nur melden, nicht umbenennen.
2. **Netzgrößen DHN-A und DHN-B** aus den Eingangsdaten der v14/v15-Läufe: P_peak [MW], D_a [GWh/a] (Last ohne und mit Verlusten
   getrennt), Knotenzahl des Modells, Leistung jedes Erzeugers als Anteil von P_peak. **Abgleich DHN-A mit dem Review-Paper**
   (dort: P_peak ≈ 190 MW, D_a ≈ 0,6 TWh/a inkl. Verluste; GCHP 68 %, WI 24 %, GT 19 %, BCHP 8 %, GB 21 % von P_peak; 25 Knoten im
   hydraulischen Ersatzmodell). Abweichungen nur berichten und erklären (Verlustdefinition, Modellauflösung), nichts ändern.
   **Ergänzt nach Prüfschleife 1 (21.12.):** (a) je Netz und Temperaturstufe mittlerer Vorlauf, mittlerer Rücklauf und mittlere Spreizung
   (gewichtet mit der Last und ungewichtet), und ob der Rücklauf bei *measured* eine Messreihe oder ein fester Wert ist.
   (b) DHN-B-Jahreswärme gegen Paper 1 abgleichen (dort 9,9 GWh gemessen, hier 11,74 GWh nach Lückenfüllung) und erklären.
   (c) Massenstromgrenzen der drei Einspeiseleitungen in DHN-A mit Herkunft (Nennweite, Grenzgeschwindigkeit) aus der Config.
   (d) Ladeweg des Hub-Speichers: Welche Anlagen laden ihn, mit welcher Temperatur (Hubknoten steht konstant auf 130 °C)?
3. **Teilabsicherung je Temperaturstufe** (für F4b): TAC mit Hub-Speicher und ohne Speicher je Stufe und HP-Fall aus `runs_v14.csv`;
   Differenz gegen *measured* ohne Speicher als Intervall [lo − hi; hi − lo]. Erwartung laut Prüfbericht: lowered supply mit Hub-Speicher
   1,25–1,30 M€/a (without HP), 0,63–0,70 M€/a (with HP). Weicht das ab: STOPP und melden. Neue Tabelle `v16/tables/teilabsicherung.csv`.
4. **Woche für F5a** nach fester Regel, nicht nach Augenschein: Standard ist **17.–23. März 2025** (dieselbe Woche wie Abb. 3 im
   Review-Paper). Prüfen und berichten: Rang dieser Woche in der Verteilung der wöchentlichen Speicherentladung (lowered supply,
   without HP, hub TES), Anzahl Engpassstunden, Preisspanne. Liegt sie unter dem 25. oder über dem 75. Perzentil: zusätzlich die
   Woche mit dem Median der Entladung in der Heizperiode vorschlagen. Lukas entscheidet.

## Teil A — Stil und Pilotabbildung (STOPP danach)
1. `_style_v16.py` nach R6/R7. **Zwei Schriftvarianten** bauen: (i) Serif passend zum LaTeX-Text (Latin Modern / CMU Serif, wie im
   Review-Paper), (ii) Sans aus `_style.py` (Frutiger → Arial).
2. **Pilot = F3** in beiden Varianten, jeweils als PDF und PNG. Dazu Farbsehschwäche-Prüfung (Deuteranopie, Protanopie, Tritanopie;
   z. B. `colorspacious` oder `daltonlens`) und Graustufen-Ansicht als PNG.
3. **STOPP.** Report mit den Bildern. Lukas wählt Schrift und gibt den Stil frei. Erst dann Teil B.

## Teil B — Abbildungen (nach Freigabe von Teil A)

Vorschlag 8 Abbildungen + 4 Tabellen = 12 von 15 (F8 und Table 1 Studienvergleich ergänzt am 22.12.). Reihenfolge = Reihenfolge im Manuskript.

**F1 Method (190 mm, Schema, kein Datenplot).** (a) Rechenraster: Temperaturstufe × HP (without / with) × Speicher (none / hub /
HP-coupled) für DHN-A und DHN-B als Matrix, gerechnete Punkte gefüllt, analytische Ecke (HP-coupled TES without HP) schraffiert,
nicht gerechnete leer (aus `runs_v14.csv` ableiten, nicht eintippen). (b) Kette: feste Auslegung → Jahresbetriebs-MILP (8,760 h)
→ zertifiziertes Intervall [LB; UB] → Differenzen S_T, B, I_S als Intervall → Urteil „resolved / not resolved“. Boxenstil wie
Abb. 1b im Review-Paper. **Aussage:** Jede Zahl im Paper ist ein zertifiziertes Intervall.

**F2 Networks (190 mm).** (a) DHN-A, (b) DHN-B, schematisch, Topologie exakt, keine Geografie und keine echten Leitungslängen
(der metrische Baum für DHN-B in `fig_f2_network_maps.py` wird nicht übernommen). Bildsprache wie Abb. 1a im Review-Paper: Erzeuger
als schwarze Quadrate mit Pseudonym, production hub und HP node hervorgehoben, die drei Einspeiseleitungen (WI, BCHP, GT → Netzende)
farbig, deren Massenstromgrenze bindet. In DHN-B den HP node als „hypothetical HP site (existing node, no HP today)“ kennzeichnen.
Leistungen als % von P_peak in einer kleinen Legende. **Aussage:** Kontrastpaar: vermascht, viele Erzeuger mit KWK, Transportengpass
gegen radial, ein dominanter Kessel. **Gate:** Lukas prüft F2a gegen Abb. 1a des Review-Papers auf Widersprüche.

**F3 Temperature levels, DHN-A (190 mm, 3 Panels, Quelle `hk2rl.csv`, `t2_interaction_IS.csv`).**
(a) ΔTAC gegen *measured* [M€/a] je Stufe, Intervallbalken, without HP (grau) und with HP (blau) nebeneinander.
(b) Engpassstunden je Stufe (≥ 99 % des Massenstromlimits), gestapelt nach Einspeiseleitung (WI, BCHP, GT) plus Marker „any feeder“,
without HP. Die mittlere Spreizung je Stufe als zweite Beschriftung (aus Teil 0.2a).
(c) Wert der HP S_W [k€/a] je Stufe als Intervall, SCOP als Beschriftung über dem Balken. Für *lowered supply, 40 °C return* steht
S_W in keiner Tabelle: aus `runs_v14.csv` (with HP ohne Speicher gegen without HP ohne Speicher) als Intervall berechnen, in
`v16/tables/` ablegen. Erwartung laut Prüfbericht §2.3: [541; 606] k€/a. Weicht das ab: STOPP und melden.
**Ergänzt:** In (a) DHN-B als Kontrollfall ohne Engpass (ΔTAC *lowered supply* gegen *measured*, without HP, ohne Speicher, aus `mm_minlast_0_10_25.csv` bei 10 %).
**Aussage:** Eine kleinere Spreizung kostet über die Transportkapazität, ohne Engpass nicht. Rücklauf senken stellt sie wieder her. Der HP-Wert folgt
dem Engpass mehr als dem COP.

**F4 Hub TES value, DHN-A (190 mm, 2 Panels, Quelle `endtabelle.csv` E1/E3, `teilabsicherung.csv`).**
(a) Je Stufe (measured, lowered supply, lowered supply 35 °C return) und HP-Fall: Betriebswert B als Intervallbalken, daneben die
Annuitäten A_tank und A_conn als gestapelter negativer Balken, S_T als Intervall mit Urteil. x-Achse mit „146 MWh (V m³)“ je Stufe.
Break-even-Tankpreis als Vielfaches des angesetzten Preises klein darüber.
(b) Teilabsicherung: ΔTAC gegen *measured* ohne Speicher je Stufe, ohne und mit Hub-Speicher (Pfeil oder zwei Intervalle je Stufe),
without HP und with HP. Lowered supply, 40 °C return nur ohne Speicher (kein Speicherpunkt).
**Aussage:** Der Hub-Speicher lohnt sich auf jeder Stufe, schließt den Nachteil des abgesenkten Vorlaufs aber nur teilweise.

**F5 Mechanism of the hub TES, DHN-A (190 mm, 3 Panels, lowered supply, without HP; Quelle Stundenwerte, `hub_mechanismus.csv`).**
(a) Woche aus Teil 0.4: Day-ahead-Preis (oben), Speicherinhalt [MWh] und Laden/Entladen [MW] (Mitte), GCHP+GT-Strom mit und ohne
Speicher (unten), Engpassstunden grau hinterlegt. Aufbau wie Abb. 3 im Review-Paper.
(b) Laden und Entladen [GWh/a] je Preisviertel (Q1 billigste … Q4 teuerste), für alle drei Stufen.
(c) Änderung der Jahreswärme je Erzeuger (GCHP+GT, BCHP, WI, GB, EB) [GWh/a] und Änderung der Engpassstunden durch den Speicher.
**Aussage:** Der Speicher verdient über Strompreis-Arbitrage der KWK (Laden in teuren Stunden, Kessel verdrängt) und löst den Engpass
nicht. Hinweis in der Caption: Kostenzeilen sind die der besten bekannten Lösung, nicht Schranken.

**F6 Siting and interaction (190 mm, 2 Panels, Quelle `endtabelle.csv` E4/E5, `endtabelle_mm.csv` E4/E5).**
(a) S_T hub TES gegen HP-coupled TES (with HP, gleicher Anschluss), DHN-A und DHN-B, je *measured* und *lowered supply*, Intervalle;
Differenz Hub − HP-coupled als Klammer mit Intervall.
(b) I_S je Stufe, Hub, beide Netze, Intervall mit Urteil (substitutes / not resolved). HP-coupled I_S nicht plotten (strukturell),
nur Fußnote.
**Aussage:** Der Wert folgt den Erzeugern, die den Speicher laden können. Bei abgesenktem Vorlauf ersetzen sich HP und Hub-Speicher
in DHN-A teilweise.

**F7 DHN-B and comparison (190 mm, 3 Panels, Quelle `mm_minlast_0_10_25.csv`, `mm_sens30.csv`, `sb_gegen_mm.csv`).**
(a) S_T Hub (without HP) über GB-Mindestlast 0 / 10 / 25 %, *measured* und *lowered supply*, Intervalle, Basis 10 % markiert.
Interpolierten Nulldurchgang **nicht** als Linie zeichnen (keine Rechnung), nur im Text.
(b) S_T Hub bei Bedarf −30 % / Basis / +30 % der profilgefüllten Verbraucher (±5 % Jahreswärme).
(c) Je MWh Speicherkapazität [€/(MWh·a)]: B, A_tank, A_conn, S_T für DHN-A und DHN-B (*measured*, without HP), gestapelt mit
Intervall für B und S_T.
**Aussage:** Im Einerzeugernetz ist der Speicherwert der Wert der Kesselflexibilität und hängt im Vorzeichen an der Mindestlast.

**F8 Storage size and temperature level (190 mm, 2 Panels, angekündigt 22.12., erst nach Auftrag v17 Teil D bauen).**
(a) $S_T$ über E [MWh] (zweite Achse oder Beschriftung in m³) je Stufe, DHN-A, Intervalle, Basispunkt markiert, Punkte mit Kennzeichen
„leistungsbegrenzt“ hohl. (b) Grenzbetriebswert ΔB/ΔE und Grenz-Tankkosten ΔA_tank/ΔE je Stufe. Quelle `agent_reports/v17/tables/`.
**Aussage:** Wie der Speicherwert mit der Größe und dem Temperaturniveau verläuft (Energiekapazität bei festem Anschluss).

**Tabellen (LaTeX, `booktabs`, keine vertikalen Linien; aus den CSV erzeugt, nicht eingetippt):**
T1 Parameter (Speichergeometrie, Kosten, Annuität, HP, Toleranzen). T2 Netze und Erzeuger (Anteile aus Teil 0.2).
T3 alle Speicherpunkte beider Netze: E [MWh], V [m³], ΔT_TES, B, A_tank, A_conn, S_T, Urteil, Zyklen/a.

**Anhang / Supplement (zählt nicht zu den 15, eigene Nummerierung S1 …):** S1 Übertragerkosten-Sensitivität (Tabelle Prüfbericht §3),
S2 Entlademodus und Anschluss 100 MW, S3 Werte ohne Zyklenstrafe (Punktschätzungen), S4 volle Kostenzeilen (`kostenzeilen.csv`),
S5 Breite (UB − LB)/UB je Lauf gegen Toleranz, S6 DHN-B-Mechanismus (Kesselstunden auf Mindestlast, Anläufe, aus `mm_mechanismus.csv`).

## Teil C — Prüfung (ohne Solver)
1. **Zahlenbeleg:** Für jede Abbildung `figure_data_F<n>.csv` gegen die Quelltabelle vergleichen (Abweichung ≤ Rundung). Tabelle im Report.
2. **Anonymität:** Suche in allen PDF/SVG-Texten und Metadaten (`pdfinfo`, `exiftool` o. ä.) nach: Stadtbach, Memmingen, Augsburg,
   Lechhausen, MAN, AVA, HKW, BMHKW, GT-Ost, e-con, `j_`, Benutzer- und Pfadnamen. Treffer = Fehler.
3. **Format:** `pdffonts` (alle eingebettet), Breite 90/190 mm, kleinste Schrift im Druck ≥ 7 pt, Farbsehschwäche-Simulation je Abbildung.
4. **Begriffe:** keine Szenariocodes in Beschriftungen (Suche nach HK0, HK2, RL3, RL4, WP0, WP8, T146, T14, „source“).

## Ablieferung
Kurzreport nach Teil 0 und **STOPP nach Teil A** (Stilfreigabe). Danach Teil B und C, Report mit allen PNGs, `figure_data`-Abgleich und
Prüfergebnissen. **STOPP nach Teil C.** Keine Abbildung ins Manuskript kopieren, das macht die Writing-Session.
