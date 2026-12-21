**SPUR-STAND:** **SPUR_LEER_NICHTS_FREIGEGEBEN: beide Spuren leer, weil nichts Freigegebenes vorliegt.** Dieser Auftrag verlangt keinen Solver und keine neuen Läufe; es lief keine Warteschlange und kein Solver (nur der Wächter `v14_watch`, Herzschlag 14:44). Spuren bleiben leer, bis Sie etwas freigeben.

# v16 Teil 0 — Inventar und abgeleitete Größen (Stand 2026-12-21, 14:50)

Geschrieben für: Lukas, als Antwort auf den Auftrag `docs/paper_2/agent_prompts/v16_Abbildungen.md`, Teil 0 (ohne Solver). Quelle aller Zahlen: Dateien der v14/v15-Läufe (`runs_v14.csv`, Stundenwerte, `configs/paper_2`) und die Tabellen v14/v15. Skript: `scripts/paper_2/figures_v16/teil0_v16.py`, Ausgabe `docs/paper_2/agent_reports/v16/tables/`.

## Ergebnis in Kürze

1. **Inventar (0.1):** 15 alte Abbildungs- und Tabellenskripte tragen jetzt in Zeile 1 „SUPERSEDED by v16“ (sonst unverändert, alle kompilieren). 22 SVG und 2 PPTX nur gemeldet.
2. **Netzgrößen (0.2):** DHN-A hat **203,2 MW Spitze** (201 MW reine Verbraucherlast) und **640,4 GWh/a** Verbraucherwärme (660,0 GWh/a mit Verlusten), **33 Knoten**, 32 Leitungen. Das Review-Paper nennt ≈ 190 MW und ≈ 0,6 TWh/a, 25 Knoten. **Die Abweichung ist ≈ 8 % bei Leistung und Energie und lässt sich nicht aus der Verlustdefinition erklären** (siehe unten). Beim Gaskessel (GB) weichen die Anteile stark ab (67 % gegen 21 %): **offen, Entscheidung Lukas**.
3. **Teilabsicherung (0.3):** Die erwarteten Werte (1,25–1,30 und 0,63–0,70 M€/a) werden **exakt** reproduziert, aber nur mit der Definition des Prüfberichts §2.4 („gleiches Design“, Hub-Speicher auf beiden Seiten). Nach dem Wortlaut des Auftrags („gegen measured **ohne** Speicher“) ergeben sich 1,10–1,12 und 0,54–0,57 M€/a. **Das ist eine Definitionsfrage, keine Datenabweichung; ich melde sie nach der Regel „weicht das ab: melden“ und lege beide Spalten in die Tabelle.** Nichts in Teil A hängt davon ab (F3 braucht sie nicht), F4b erst nach Ihrer Entscheidung.
4. **S_W für Rücklauf 40 °C (F3c):** **[540,9; 606,1] k€/a**, entspricht der Erwartung [541; 606].
5. **Woche F5a (0.4):** Die Standardwoche 17.–23. März 2025 liegt **über dem 75. Perzentil** der wöchentlichen Speicherentladung (Rang 11 von 51, 80. Perzentil). Regelgemäß schlage ich zusätzlich die **Woche 17.–23. Februar 2025** (Median der Heizperiode) vor. **Lukas entscheidet.**

Kein STOPP-Fall: Es gibt keine Datenabweichung. Die eine Abweichung (Definition in 0.3) und die Netzgrößen (0.2) sind Berichtspunkte nach Auftragstext.

## 0.1  Inventar der alten Abbildungen (`v16/tables/inventar_alt.csv/.md`)

| Art | Anzahl | Behandlung |
|---|---|---|
| Skripte `scripts/paper_2/figures/` (ohne `_style.py`, das `_style_v16.py` importiert), `scripts/paper_2/f2_figures.py`, Kopien in `submission_pack/04_scripts/` | 15 | Zeile 1: „SUPERSEDED by v16 …“, sonst unverändert |
| SVG in `submission_pack/01_figures/` und `_archive/paper2_package/02_figures_tables/` | 22 | nur gemeldet, nicht verändert |
| PPTX in `docs/paper_2/figures/` | 2 | `Memmingen_topology.pptx`, `Stadtbach_Topology.pptx`: **Klarnamen im Dateinamen**, nur gemeldet, nicht umbenannt |

Zusatz: Im Hauptordner `Planing-Framework-for-Heat/results/paper2_figures/` liegen alte `F_TES*.pdf/png/svg` (nicht Teil dieses Worktrees, nicht angefasst). Die alten Skripte enthalten Klarnamen und eingetippte Zahlen (Trefferzahlen je Datei in der Tabelle).

## 0.2  Netzgrößen (`v16/tables/netzgroessen.csv/.md`)

Definition (Vorschlag, bitte bestätigen): **P_peak** = Stundenspitze der ins Netz eingespeisten Wärme (Verbraucherlast + Netzverluste, Stufe *measured*); **D_a** = Verbraucherwärme (unabhängig von der Temperaturstufe), Verluste getrennt je Stufe.

| | DHN-A | DHN-B |
|---|---|---|
| Knoten / Leitungen im Modell | **33** (23 Verbraucher, 6 Erzeuger, 3 Verteiler, 1 gemischt) / 32 | **15** / 14 |
| Verbraucherwärme D_a | **640,4 GWh/a** | **11,74 GWh/a** |
| Verluste *measured* / *lowered supply* / 40 °C / 35 °C Rücklauf | 19,7 / 13,2 / 12,5 / 11,8 GWh/a | 2,42 / 1,96 GWh/a (nur zwei Stufen) |
| D_a mit Verlusten, *measured* | 660,0 GWh/a | 14,16 GWh/a |
| Spitze Verbraucherlast | 200,7 MW | 4,98 MW |
| **P_peak** mit Verlusten, *measured* | **203,2 MW** (202,4–202,5 MW in den anderen Stufen) | **5,28 MW** (5,23 MW bei *lowered supply*) |

**Erzeuger als Anteil von P_peak (203,2 MW)** und Vergleich mit dem Review-Paper:

| Erzeuger | installiert [MW] | Anteil DHN-A, Paper 2 | Anteil laut Review-Paper | daraus folgendes P_peak des Review-Papers [MW] |
|---|---|---|---|---|
| GCHP | 127 | 62,5 % | 68 % | 186,8 |
| WI | 45 | 22,1 % | 24 % | 187,5 |
| GT | 35 | 17,2 % | 19 % | 184,2 |
| BCHP | 14,5 | 7,1 % | 8 % | 181,2 |
| EB (Bestand) | 9,9 | 4,9 % | 5,3 % | 186,8 |
| **GB (beide Kessel)** | **136** (32 + 104) | **66,9 %** | **21 %** | **647,6** |

DHN-B (Anteil von P_peak 5,28 MW): Biomasse 3,3 MW (62,4 %), GB 13 MW (246 %, weit überdimensioniert), KWK 0,2 MW (3,8 %); in den Läufen EB = 0 MW, optionale Luft-WP 1 MW.

**Abgleich mit dem Review-Paper, nur berichtet, nichts geändert:**

- **Installierte Leistungen stimmen überein.** Alle Anteile des Review-Papers außer GB ergeben sich mit einer Nennerspitze von **≈ 181–188 MW** (Rundung der Anteile berücksichtigt: ≈ 187 MW). Dieselben Anlagen, gleiche Leistungen, nur der Nenner ist ≈ 8 % kleiner (187 gegen 203 MW).
- **Die Energie weicht in gleicher Größe ab:** 0,6 TWh/a gegen 0,66 TWh/a (−9 %). Das Verhältnis P_peak/D_a ist in beiden gleich (0,31 MW/GWh). **Die Verlustdefinition erklärt das nicht:** Verluste sind nur 20 von 660 GWh/a (3 %) und 2,5 MW der Spitze. Ein gemeinsamer Faktor bei Leistung und Energie spricht eher für eine andere Lastreihe (Datenstand, Aggregation im 25-Knoten-Ersatzmodell, ausgelassene Verbraucher) als für eine andere Definition. Ob das so ist, lässt sich ohne die Daten des Review-Papers nicht prüfen; im Repo liegen sie nicht. Zur Einordnung: Das 99,9. Perzentil der Stundenwerte liegt bei 191 MW (189 MW ohne Verluste), also nahe „≈ 190 MW“, falls das Review-Paper eine Quantilspitze verwendet. Zehn Stunden im Jahr liegen über 190 MW.
- **Knoten:** 33 im Modell (die Config-Beschreibung nennt „32-node“; das sind die 32 Leitungen, der gemischte Knoten mit Wärmepumpe kommt hinzu) gegen 25 im hydraulischen Ersatzmodell des Review-Papers: Modellauflösung, wie im Brief P13.
- **Wichtig für F2: Beide Modellgraphen sind Bäume.** DHN-A: 33 Knoten, 32 Leitungen, 1 Zusammenhangskomponente, **0 Maschen**; DHN-B: 15 Knoten, 14 Leitungen, 0 Maschen (geprüft mit `networkx` an `pipes.csv`). Der Auftrag (F2, „Aussage“) und der Brief sprechen von „vermascht gegen radial“. Im gerechneten Modell ist DHN-A **nicht vermascht**. Ob das reale Netz Maschen hat, steht nicht in den Läufen. Ich zeichne F2 „Topologie exakt“ nach dem Modell (Baum) und formuliere den Kontrast als „viele Erzeuger mit KWK und Transportengpass gegen ein dominanter Kessel“; das Wort „vermascht“ wäre durch das Modell nicht gedeckt. **Bitte bestätigen oder korrigieren (betrifft F2 und Brief Abschnitt 2).**
- **GB: 136 MW installiert (HWS 32 + HWW 104 MW) gegen 21 % ≈ 39 MW im Review-Paper.** Gleichzeitig sind höchstens 65,8 MW Kesselleistung gefahren worden (35 % von 187 MW), das erklärt die 21 % also auch nicht. Welche Kesselleistung das Review-Paper ansetzt, kann ich nicht beurteilen. Für Tabelle T2 und die Legende in F2 brauche ich die Entscheidung: **installierte 136 MW (Paper 2 aus der Config) oder eine andere Angabe.** Ich nehme bis dahin die Config-Werte und weise sie als „installed“ aus.
- **EB:** 9,9 MW Bestand entspricht rechnerisch dem EB-Anteil des Review-Papers (5,3 % von ≈ 187 MW = 9,9 MW). Das stützt die Vermutung, dass es dieselbe Anlage ist (Brief P12, Frage 7), ist aber kein Beleg.
- Die Boilerleistungen stammen aus der Config; die Läufe belegen sie nicht (Maximum der Einsatzzeitreihe liegt jeweils darunter). Die vier KWK/WI-Leistungen sind in den Läufen am Limit gefahren (127 / 45 / 35 / 14,5 MW) und damit belegt.

## 0.3  Teilabsicherung je Temperaturstufe (`v16/tables/teilabsicherung.csv/.md`)

ΔTAC in M€/a, Intervall [lo − hi; hi − lo] der zertifizierten Intervalle, ohne Zyklenstrafe-Korrektur (Variante der `runs_v14.csv`, wie F4b später).

| Stufe | HP | ΔTAC ohne Speicher gegen *measured* ohne Speicher | ΔTAC mit Hub-Speicher gegen *measured* **mit** Hub-Speicher (Prüfbericht §2.4, „gleiches Design“) | ΔTAC mit Hub-Speicher gegen *measured* **ohne** Speicher (Wortlaut des Auftrags) |
|---|---|---|---|---|
| *lowered supply* | without HP | [1,439; 1,500] | **[1,252; 1,295]** (Erwartung 1,25–1,30 ✓) | [1,095; 1,120] |
| *lowered supply* | with HP | [0,793; 0,845] | **[0,627; 0,703]** (Erwartung 0,63–0,70 ✓) | [0,536; 0,567] |
| *lowered supply, 40 °C return* | without / with HP | [0,096; 0,143] / [−0,319; −0,260] | kein Speicherpunkt | kein Speicherpunkt |
| *lowered supply, 35 °C return* | without / with HP | [−0,311; −0,263] / [−0,694; −0,646] | [−0,393; −0,341] / [−0,812; −0,737] | [−0,549; −0,515] / [−0,903; −0,873] |

**Folge für F4b:** Mit der Definition „gleiches Design“ sinkt der Nachteil von *lowered supply* durch den Hub-Speicher von der Intervallmitte 1,47 auf 1,27 M€/a (without HP, −0,20 M€/a, ≈ 13 %) bzw. von 0,82 auf 0,67 M€/a (with HP, −0,15 M€/a, ≈ 19 %). Mit dem Wortlaut des Auftrags vermischt man den Speicherwert der Stufe *measured* mit dem Effekt der Absenkung. **Meine Empfehlung: „gleiches Design“** (so auch im Prüfbericht), in der Beschriftung „against *measured* with the same storage“. Entscheidung nötig vor F4b.

## 0.3b  Wert der Wärmepumpe je Stufe (`v16/tables/sw_je_stufe.csv/.md`, Eingang für F3c)

S_W = TAC(without HP) − TAC(with HP), je ohne Speicher, [LB₀ − UB₈; UB₀ − LB₈]:

| Stufe | S_W [k€/a] | Urteil | SCOP | Abgleich Endtabelle E4 |
|---|---|---|---|---|
| *measured* | [144,1; 185,4] | aufgelöst | 2,86 | identisch |
| *lowered supply* | [778,6; 851,0] | aufgelöst | 3,94 | identisch |
| *lowered supply, 40 °C return* | **[540,9; 606,1]** | aufgelöst | 3,99 | in keiner Tabelle, Erwartung [541; 606] ✓ |
| *lowered supply, 35 °C return* | [520,5; 575,0] | aufgelöst | 4,07 | identisch |

Alle vier Läufe-Paare haben Status `ok` oder `imprecise`, bei RL40 sind beide Punkte `imprecise` (Breite 0,11 % und 0,17 % gegen Toleranz 0,10 %), das Intervall bleibt gültig.

## 0.4  Woche für F5a (`v16/tables/woche_f5a.csv`)

Regel: volle Wochen Montag–Sonntag in 2025 (51 Wochen), *lowered supply*, without HP, Hub-Speicher (`SB-HK2-WP0-T146-hub`), Entladung aus `dispatch_hourly.csv`, Engpassstunden = eine der drei Einspeiseleitungen bei ≥ 99 % des Massenstromlimits (gleiche Zählung wie `hk2rl.csv`). Heizperiode = Wochen ganz in Januar–April oder Oktober–Dezember (28 Wochen).

| | Standard 17.–23. März | Median der Heizperiode 17.–23. Februar |
|---|---|---|
| Entladung der Woche | 1.214 MWh | 1.070 MWh |
| Rang unter 51 Wochen (1 = größte Entladung) | 11 | – |
| Perzentil (alle Wochen / Heizperiode) | 80. / 64. | – |
| Engpassstunden mit / ohne Speicher | 90 / 90 | 46 / 46 |
| Preis min / Median / max [€/MWh] | −15,2 / 84,0 / 280,1 | 40,4 / 99,7 / 271,0 |

Quartile der wöchentlichen Entladung (alle Wochen): 25. Perzentil 300, Median 500, 75. Perzentil 1.134 MWh; Median der Heizperiode 1.018 MWh. Die Standardwoche liegt damit **über dem 75. Perzentil aller Wochen**, aber innerhalb des mittleren Bereichs der Heizperiode. Nach Ihrer Regel (unter 25. oder über 75. Perzentil) schlage ich die Woche **17.–23. Februar 2025** zusätzlich vor. Die Engpassstunden sind mit und ohne Speicher in beiden Wochen gleich (der Speicher ändert sie in diesen Wochen nicht). **Lukas entscheidet** (Standard, Median-Woche oder beide als zwei Fenster).

## Geändert / neu

Neu: `scripts/paper_2/figures_v16/_data_v16.py`, `teil0_v16.py`, `docs/paper_2/agent_reports/v16/tables/*`, dieser Bericht. Geändert: nur Zeile 1 der 15 alten Skripte. Keine Ergebnisdatei, kein Lauf, kein Modellcode, Schlüssel unverändert.
