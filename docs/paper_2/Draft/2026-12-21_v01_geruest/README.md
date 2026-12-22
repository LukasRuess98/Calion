# Paper 2 — Overleaf-Projekt (v01 Gerüst mit groben Inhalten, 2026-12-21)

**Titel:** Lowering supply temperature in brownfield district heating: feeder capacity, heat pumps and the value of thermal storage in two contrasting networks
**Autoren:** Lukas Ruess (corresponding), Alexander Sauer · **Journal:** Energy Conversion and Management · britisches Englisch
Grundlagen: `docs/paper_2/WRITING_BRIEF.md`, `docs/paper_2/GLIEDERUNG.md`, Abbildungsauftrag `agent_prompts/v16_Abbildungen.md`.

## Dateien
| Datei | Inhalt |
|---|---|
| `main.tex` | Hauptdatei, `cas-sc` (wie Paper 1), Draft-Schalter `\drafttrue` (Absatzlabels, Pläne, Wortbudgets, TODOs, Zeilennummern). Abstract steht inline und darf nicht mit einem Makro beginnen, weil `cas-sc` ihn wörtlich in `main.abs` schreibt (Plan daher als Kommentar). |
| `sections/00_nomenclature.tex` … `07_declarations.tex` | eine Datei je Abschnitt, Kopfkommentar mit Status, Budget, Regeln |
| `supplementary.tex` | S1–S8 als Gerüst (S1 Modellformulierung zusätzlich zur Gliederung) |
| `highlights.tex` | Entwurf 2, 5 Punkte mit Bedingung, je ≤ 85 Zeichen (75 / 80 / 84 / 85 / 75) |
| `cover_letter.tex` | Platzhalter (Phase 8) |
| `references.bib` | nur geprüfte Einträge (Paper 1, Zenodo-Datensatz Review-Paper). `\nocite{*}` vorübergehend, solange Zitate nur in Draft-Plänen stehen. |
| `figures/` | leer, Abbildungen kommen aus Auftrag v16 |

Bauen: `pdflatex main && bibtex main && pdflatex main && pdflatex main`. Elsevier-Klassen `els-cas-templates` und `elsarticle` (für `elsarticle-num.bst`) müssen installiert sein (Overleaf: vorhanden).

## Zuordnung Abbildungen und Tabellen
| Manuskript | Abschnitt | Auftrag v16 | Aussage |
|---|---|---|---|
| Table 1 | 1 | – (Phase 5) | Lücke |
| Fig. 1 | 2.1 | F1 | jede Zahl ist ein zertifiziertes Intervall |
| Table 2 | 2.4 | T1 | Parameter |
| Fig. 2 | 3 | F2 | Kontrastpaar |
| Table 3 | 3 | T2 | Netze und Erzeuger |
| Fig. 3 | 4.1 | F3 | Vorlauf allein kostet, Rücklauf löst |
| Fig. 4 | 4.2 | F4 | Hub-Speicher lohnt, Teilabsicherung |
| Table 4 | 4.2 | T3 | alle Speicherpunkte beider Netze |
| Fig. 5 | 4.3 | F5 | KWK-Arbitrage, kein Engpassabbau |
| Fig. 6 | 4.4 | F6 | Wert folgt den Ladern |
| Fig. 7 | 4.5 | F7 | Kesselflexibilität |

## Roter Faden
O1 → 4.1 · O2 → 4.2, 4.3 · O3 → 4.4 · O4 → 4.5 · Robustheit → 4.6

## Wortbudget (Fließtext, ohne Abstract, Captions, Tabellen, Erklärungen; nach Prüfschleife 1 umverteilt)
| Abschnitt | Budget | Ist |
|---|---|---|
| 1 Introduction | 950 | Plan |
| 2 Methodology (300 / 500 / 300 / 500 / 250) | 1.850 | Plan |
| 3 Case studies (300 / 200 / 250) | 750 | Plan |
| 4 Results and discussion (450 / 500 / 450 / 400 / 650 / 300) | 2.750 | Plan |
| 5 Implications and limitations (250 / 300 / 350) | 900 | Plan |
| 6 Conclusions | 300 | Plan |
| **Summe** | **7.500** | |

Captions und Tabellen geschätzt 1.000–1.200 Wörter, wenn ECM sie mitzählt. Deshalb Table 4 im Haupttext schlank (E, V, B, S_T, Urteil).

## Schreibregeln (zusätzlich zum Brief)
- Intervallgrenzen nach außen runden. Schreibweise im Englischen ohne Semikolon (z. B. „72 to 155 kEUR/a“ oder [72, 155]), festlegen vor dem Volltext.
- Temperaturstufen über die Spreizung beschreiben, nie „nur der Vorlauf“.
- Zahlen aus der besten bekannten Lösung (Kostenzeilen, Energien je Erzeuger) als solche kennzeichnen.
- Vor Einreichung Szenariocodes aus Quellkommentaren entfernen (ECM verlangt editierbare Quellen).

## Status
- [x] 2026-12-21 Writing Brief, Gliederung, Abbildungsauftrag v16
- [x] 2026-12-21 v01 LaTeX-Gerüst mit groben Inhalten (Absatzplan je Unterabschnitt, Quellen als Kommentar)
- [x] 2026-12-21 Prüfschleife v01: Agent Inhalt/Zahlen (29 Befunde, 4 kritisch), Agent Struktur/Gutachter (5 kritisch, 11 wichtig). Eingearbeitet: Stufen über Spreizung, DHN-B als Kontrollfall ohne Engpass, „alle drei gerechneten Stufen“, Robustheitsbotschaft eingeschränkt, Rangfolge über B begründet, Abgrenzung zum Review-Paper geschärft (Bestätigung auf measured, neu: Temperaturabhängigkeit), Ladetemperatur und Einzustandsmodell als Absatz, Paper-1-Abgrenzung DHN-B, EB definiert, Abstract-Leck behoben, CRediT-Reihenfolge, Budget umverteilt, Table 4 verschlankt, Highlights mit Bedingungen.
- [ ] Offen nach Prüfschleife v01 (Entscheidung Lukas): Speichergröße, Speicher hinter dem Engpass, Kontrolllauf gelockerte Leitungsgrenzen, Rücklauf ohne Vorlaufsenkung.
- [ ] Stichpunkte je Abschnitt (Phase 4)
- [ ] Literatur (Phase 5)
- [ ] Volltext (Phase 6): Methodik → Fallstudien → Ergebnisse → Implikationen → Einleitung → Schluss → Abstract

## Offene Punkte aus v01
- Begründung der Speichergrößen (146 MWh ≈ 2 h mittlere Last in DHN-A, 14 MWh ≈ 10 h in DHN-B).
- Entlademodi physikalisch beschreiben (REPORT_v15_teilA, A1).
- Verlustmodell und Gleichungen aus dem Code übernehmen.
- Netzgrößen und Anteile aus Auftrag v16 Teil 0.2, Preiswerte aus den Configs.
- Zitierweise des Review-Papers (eingereicht) klären.
