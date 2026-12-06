# Paper 1: welche Läufe tragen die Tabellen und Abbildungen, was kostet die Neurechnung (nur gelesen, 2026-12-06)

Geschrieben für: Lukas (Autor von Paper 1), als Grundlage für die Entscheidung über eine Neurechnung von Paper 1 mit dem korrigierten Lader.
Nur gelesen, kein Solver. An Paper 1 ist nichts geändert, auch dieser Bericht liegt bewusst im Paper-2-Berichtsordner und nicht unter `docs/paper_1`.
Quellen: Paper-1-Checkout `paper1_faithful_c19d690` (Läufe, `meta.json` mit `solve_time_s`), Revisionstext `docs/paper_1/Revision_08092026/main.tex`, Erzeugungsskripte unter `docs/paper_1/submission_pack/01_latex_build/scripts/`.
Was als „gemessen“ steht, ist aus den gespeicherten Läufen gezählt. Was als „Erwartung“ steht, ist **nicht nachgerechnet**.

## 1. Welche Läufe liegen den Haupttabellen und -abbildungen zugrunde

| Tabelle / Abbildung | Läufe (Verzeichnis `output/paper1_v2/…`) | Neue Solves nötig? |
|---|---|---|
| `tab:decomposition`, `fig:decomp` (links), `tab:r16` (Kopfzeilen) | Memmingen `T0P0` (CP), `T0P1a`, `T0P1b` (CP+L), `T2P0` (ND0), `T2P1_defU` (L1), dazu `paper1_cleantopo/T2P0_cleantopo`, `T2P1_cleanphys` (physikgleiches ND0*) | ja, 7 Solves |
| `tab:regret`, `fig:regret` | dieselben Memmingen-Läufe plus `T2P3_defU` (L3), `T2P6_defU` (L6). Jeder Fahrplan wird im Vorwärtsmodell von L1 bewertet (`regret_decomp.py`, `evaluator.py`) | ja, die Fahrpläne; die Bewertung selbst ist ohne Solver |
| `tab:computation`, `fig:solvetime` | Lösezeit und Größe von `T0P0`, `T0P1a`, `T2P0`, `T2P1_defU`, `T2P3_defU`, `T2P6_defU` | die Zeiten werden bei der Neurechnung mit neu gemessen |
| `tab:tsup`, `fig:tsup` | Vorwärtsbewertung auf `T2P1_defU` (`tsup_sensitivity.py`), kein eigener Solve | nein |
| `tab:linearisation` | `T2P3_defU` und die zwei Fenster `T2P3_native_w3_winter`, `…_autumn` (Binärvariablen fest, nativ nachgerechnet) | ja, 2 Fenster plus L3 |
| `tab:validation`, `fig:mixingvalve` und die Validierungsabbildungen | L3-Läufe mit gemessenen Randbedingungen (`tools/validation_runner.py`: L3-MILP mit HP/TES/Elektrokessel = 0, gemessene Vor- und Rücklauftemperatur, und zwei NLP-Fenster). Genaue Zuordnung zu einzelnen Läufen nicht bis ins Letzte nachverfolgt | ja, etwa 3 bis 4 Solves vom Typ L3 plus NLP |
| `tab:synthetic`, `tab:synthanova`, `fig:decomp` (rechts), `fig:rule`, `fig:drift`, letzte Spalte `tab:decomposition`, Vorhersage außerhalb der Stichprobe | `synth_decomp/<netz>_{T0P0,T2P0,T2P1}` für **135 Netze**, also 405 Solves (`synth_decomp.py`, `fidelity_rule.py`, `frozen_adder_drift.py`, `oos_prediction.py`) | ja, 405 Solves |
| `tab:r16` (Zonenwahl) | `r16_clustering/` 24 Partitionen (`r16_zone_clustering.py`) | ja, 24 Solves |

Nicht Teil der Haupttabellen (nicht neu zu rechnen): `moderator_*` (Idee 1, zurückgestellt), `ring_*`, `synth_decomp_loose_backup` (127 ältere Läufe), `T2P2_defU` (L2, entartet, 13.325 s, in den Tabellen ausgeschlossen). Die Läufe `L1_*`, `L2_*`, `L3plus_*` aus `paper_runs` (Szenario-Sensitivitäten wie `cold`, `warm`, `elec_high`, und Nullläufe) habe ich keiner Haupttabelle zugeordnet; ob Anhangstabellen sie nutzen, ist nicht geprüft und in der Zeitsumme nicht enthalten.

## 2. Rechenzeit der Neurechnung (gemessen aus den gespeicherten Läufen)

| Satz | Solves | Rechenzeit serial | größter Einzelsolve |
|---|---|---|---|
| Memmingen Kern (`T0P0`, `T0P1a`, `T0P1b`, `T2P0`, `T2P1_defU`, `T2P3_defU`, `T2P6_defU`) | 7 | 0,6 h (2,6 / 2,8 / 2,9 / 4,5 / 4,6 / 9,0 / 8,8 min) | 9,0 min |
| physikgleiches ND0* (`cleantopo`, `cleanphys`) | 2 | 0,15 h | 4,6 min |
| Validierung (L3 mit Randbedingungen, NLP-Fenster) | etwa 3 bis 4 | etwa 0,5 h für die MILP-Läufe, die NLP-Fenster **nicht gemessen** | nicht bekannt |
| R1.6 Zonenwahl | 24 | 1,4 h | 4,0 min |
| Synthetisch: `T0P0` / `T2P0` / `T2P1` | 135 / 135 / 135 | 9,4 h / 23,1 h / 19,2 h = **51,7 h** | 64 min (`T2P0`/`T2P1`), im Mittel 4,2 / 10,3 / 8,5 min |
| **Summe (ohne NLP-Fenster)** | **etwa 440** | **etwa 54 h** | |

Wanduhr unter der Zwei-Läufe-Regel: etwa **27 h** (serial 54 h geteilt durch 2), mit 30 % Zuschlag etwa **35 h** (serial 71 h). Die Zeiten stammen von der Paper-1-Maschine, nicht von der jetzigen; die Thread-Zahl der Läufe damals ist nicht festgehalten. Der Memmingen-Kern allein (Stufe 1) braucht etwa 1,2 h serial, auf zwei Spuren unter einer Stunde.

Voraussetzungen, bevor man eine einzige Zeile rechnen kann:
1. Der Laderfix A1 müsste in einen **neuen** Worktree auf dem Paper-1-Stand `c19d690` portiert werden (`calion/io/loader.py`, `calion/utils/xlsx.py`, mit Test). Der bestehende Checkout bleibt unberührt. Der aktuelle Stand von `main` reproduziert Paper 1 nicht.
2. Die Memmingen-Datei hat Verbraucherlücken (V_22 94 %, V_15 50 %, V_25 23 %, V_17 und V_18 je 15 %). Der korrigierte Lader lehnt sie ab, bis klar ist, wie die Lücken behandelt werden (**A6, Frage 2**). Die Paper-1-Datei ist `Import_Data_Memmingen_epronet.xlsx`, nicht die bereinigte.
3. Die Wärmepumpe in Paper 1 hat die Quellgrenze `Q_wrg ≤ WRG1Q(t)` auf der Ausgangsseite (`heat_pump.py:189-196`), mit der Stadtbach-Reihe (**A6, Frage 1, und Einheit von `WRG1Q_MW`**). Bei den Memmingen-Konfigurationen mit Wärmepumpe (`WP-Anteil 78 bis 88 %`, `tab:regret`) hängt das Ergebnis an dieser Reihe.
4. Die Maschine: Die zwei Spuren sind bis zum Ende von Teil B belegt. Paper 1 würde danach oder nur mit deiner Zuteilung laufen.

## 3. Welche Kennzahlen sich voraussichtlich am stärksten verschieben (Erwartung, nicht nachgerechnet)

Grundlage ist der Befund aus Teil 0: Strompreis und CO₂ je 3 h konstant (Tagesspanne des Preises im Modell 17 % enger, Maximum 473 statt 583 €/MWh), Bedarf je 3 h konstant (Maximum im Modell 10,89 MW, im Stundenmittel der Datei 4,92 MW), Jahressummen kaum verschoben (Preis −0,09 %, CO₂ −0,02 %, Bedarf −1,3 %).

| Rang | Kennzahl (Fundstelle) | Warum | Erwartung |
|---|---|---|---|
| 1 | Spitzenlast-nahe Größen: Flussvalidierung im obersten Lastband (56 Stunden), Spitzenkessel, Pumpleistung, Stunden an der Kapazitätsgrenze | Bedarfsmaximum 2,2-mal zu hoch | stärkste Verschiebung, Richtung: weniger Spitzenlast |
| 2 | Validierungs-Kennzahlen (`tab:validation`): Korrelation der Stundendifferenzen 0,24, Bedarfsniveau 0,93, Fehler der Jahresenergie 1,23 % | eine je 3 h gehaltene Reihe hat mechanisch 0,29 Korrelation mit den wahren Stundenmitteln und zu 66,7 % exakt null Differenz; der Jahresenergiefehler entspricht dem −1,3 % des Laders | die Zahlen und die Erklärung „Rauschen der Messung“ müssen neu bewertet werden |
| 3 | Absolute Euro-Werte: `tab:decomposition` (20.591 / 19.737 / 52 / 909 EUR), `tab:r16` (19.737 / 52 / 11 EUR), Tabelle `tab:tsup` | Kostenniveau ändert sich mit Preisstruktur und Bedarf | Verschiebung im niedrigen einstelligen Prozentbereich, die Anteile (95,8 / 0,25 / 4,4 %) halten sich eher, weil der Verlust von U·L·ΔT abhängt und nicht von der Stundenstruktur |
| 4 | Flexibilitätsgrößen: Wärmepumpen-Stunden und -Anteil (`tab:regret`, 2.309 h, 87,8 %), Speicherzyklen, Regret-Terme in €/a | engere Preisspanne, je 3 h konstante Preise | Verschiebung möglich, Richtung offen (mehr Anreiz zum Verschieben bei breiterer Spanne) |
| 5 | Lösezeiten (`tab:computation`) | andere Preisstruktur ändert Degeneration und Verzweigung | nicht vorhersagbar |
| 6 | Vorzeichen und Rangfolge der Befunde: Verlust trägt die Kosten (95,8 %), Topologie am Lösergenauigkeitsrand (0,25 %), Regret-Vorzeichen (CP +46 %, CP+L −0,5 %, L3 +1,4 %), Längenanteil in der ANOVA (95,9 %), Drift des festen Aufschlags (23,5 %) | folgen aus der Verlustphysik und aus Differenzen auf derselben Eingabe, die sich zum Teil aufheben | am stabilsten, aber als Erwartung, nicht als Befund |

Ausdrücklich nicht belegt: ob die Hauptaussage des Papers hält. Das zeigt erst die Neurechnung.

## 4. Vorschlag zur Reihenfolge (deine Entscheidung)

1. **Stufe 1, klein (etwa 1,2 h serial):** Memmingen-Kern (7 Solves), `cleantopo` (2), Validierung (3 bis 4), danach die Vorwärtsbewertungen (Regret, `tsup`, `fidelity_rule` auf den Memmingen-Punkt) und der Vergleich mit den Zahlen der Tabellen. Damit ist die Größe des Effekts gemessen, bevor die 405 synthetischen Solves laufen.
2. **Stufe 2 nur bei Bedarf (etwa 52 h serial):** die 135 Netze (und R1.6, 1,4 h), erst wenn Stufe 1 zeigt, dass Tabellen oder Aussagen sich bewegen.

Das braucht deine Freigabe, den Worktree auf `c19d690` mit portiertem Laderfix, die Antworten zu A6 und die Einheit von `WRG1Q_MW`, und einen freien Platz auf den zwei Spuren.
