# Paper 2 v14, Teil 0 und Teil A: Bericht vor dem Start von Teil B (2026-12-06)

Geschrieben für: Lukas, als Entscheidungsgrundlage, ob Teil B (Neurechnung) so gestartet wird. Teil B ist **nicht gestartet**.
Belegt ist, was als „gemessen“ oder mit Testnamen steht. Alles Übrige ist als Vermutung oder offen markiert.

## Stand

| Teil | Inhalt | Stand | Commit |
|---|---|---|---|
| 0 | Paper 1 auf das 3-Stunden-Halten geprüft (nur gelesen) | fertig | 7de9ff1 (`docs/paper_1/CHECK_3h_2026-12.md`) |
| A1 | Lader: Stempel runden, Feindaten mitteln, Lücken zählen | fertig | 74ade29 |
| A2 | Abwärmegrenze gilt für beide Kanäle (Quellwärme) | fertig | 8e21fce |
| A3 | COP an den Rücklauf gekoppelt | fertig | b802607 |
| A4 | Audit aller Erzeuger und Kanäle | fertig (nur gelesen) | 5509bb3, be0b5b5 |
| A5 | einheitliche Speicheranbindung 50 MW / 4,8 MW | fertig | 2479265 |
| A6 | Memmingen-Daten | **gesperrt bis zu deiner Antwort** | |
| A7 | Pflichttests, Tag `p2-v14-freeze` | fertig | Tag `p2-v14-freeze` |

## Teil 0 (Paper 1), kurz

Paper 1 hat denselben Fehler wie Paper 2 (gleicher Leser, gleicher Resampler, gleiche Eingangsdatei). Die Modelltabelle der Paper-1-Läufe ist in allen 32 Spalten zu 100 % je 3 Stunden konstant, Strompreis und CO₂ in 846 von 846 gespeicherten Läufen. Beim Memmingen-Bedarf kommt hinzu, dass die 15-Minuten-Werte nicht gemittelt, sondern gegriffen wurden (Bedarfsmaximum im Modell 10,89 MW, Maximum der Stundenmittel 4,92 MW). An Paper 1 ist nichts geändert. Ob und was gemeldet wird und ob ein kleiner Gegenversuch (L1, L3, T0P1 mit korrigiertem Lader) gerechnet wird, entscheidest du.

## A1 Lader

**Was falsch war:** Excel-Zeitstempel wurden nicht gerundet. 66,7 % der Stempel lagen neben der ganzen Sekunde, der Resampler suchte den genauen Stempel und schrieb sonst den letzten Wert fort. Jede Eingangsreihe wurde 3 Stunden gehalten.

**Was jetzt gilt** (`calion/utils/xlsx.py`, `calion/io/loader.py`):
- Stempel werden auf ganze Sekunden gerundet.
- Gitterpunkt t = Mittel der Dateiwerte mit Stempel in [t, t+dt), beschriftet am Intervallanfang. Feinere Daten (Memmingen 15 min) werden gemittelt, nicht gegriffen.
- Je benutzter Reihe werden die Gitterstunden ohne Wert gezählt und gemeldet. Mehr als 2 fehlende Stunden im Rechenfenster (Zeitumstellung im Frühjahr ausgenommen) sind ein **Fehler**, kein stilles Fortschreiben.

**Belege:**
- `tests/v12/test_a1_loader_file_identity.py`: Modelltabelle = Datei Stunde für Stunde, über einen unabhängigen Lesepfad (openpyxl), für jede Reihe beider Netze. Stadtbach und Memmingen bestehen.
- Zwei Tests, die den Fehler festschrieben, sind umgedreht (`test_v13_cop.py`).
- Memmingen wird vom Lader **ohne Ausnahme abgelehnt**, weil Verbraucherreihen Lücken haben (A6). Test: `test_memmingen_file_is_refused_by_default_while_the_consumer_gaps_are_unresolved`.

## A2 Abwärmegrenze

`WRG1Q_MW` wird als verfügbare **Quellwärme** gelesen. Die Grenze lautet jetzt
`Q_Netz·(1−1/COP_Netz) + Q_heiß·(1−1/COP_heiß) ≤ WRG1Q(t)` (`calion/models/blocks/heat_pump.py:342-353`). Bis v13 stand der Heißkanal außerhalb der Grenze, und die Grenze galt für die Abgabe statt für die Quellwärme. Die alte Form bleibt nur zum Nachrechnen von v12/v13 (`wrg_limit_basis="output"`).

**Prüfung am gelösten Lauf:** `calion/run/source_check.py` schreibt in jede `validation.json` den Schlüssel `source_limit`; überschreitet eine Stunde die Grenze, lautet der Status `source_fail`. Neue Spalte `source_status` in `runs_v14.csv`.
**Tests:** `tests/v12/test_a2_source_limit.py` (6): Grenze auf dem echten Block, altes Verhalten wird gezeigt und vom Prüfer erkannt, Status in `validation.json`.

**Nur teilweise belegt:** dass `WRG1Q_MW` Quell- und nicht Senkenwärme ist. Die Rohdatei der Reihe liegt nicht im Repository. Falls die Reihe aus 15-Minuten-Werten **summiert** statt gemittelt wurde, wäre sie um den Faktor 4 zu groß. Das ist nicht geprüft und bräuchte deine Auskunft oder die Rohdatei.

## A3 COP und Rücklauf

Netzkanal: Senke ein = Rücklaufreihe der Stufe T_RL(t), aus = Vorlaufreihe. Heißkanal: Senke ein = Speicherunterkante (T_RL,ref + 3 K Wärmeübertrager-Annäherung, wie in ΔT_TES), aus = 95 °C. Formel und η = 0,75 unverändert. Vorher war die Senke ein beider Kanäle die Konstante 60 °C (Stadtbach) bzw. 50 °C (Memmingen).

Eingangsreihen und COP je Stufe (Jahresmittel, in Klammern Minimum bis Maximum; `docs/paper_2/agent_reports/v14/tables/cop_eingang.md`):

| Netz, Stufe | Senke ein (Rücklauf) °C | Senke aus (Vorlauf) °C | COP vorher | COP neu | Heißkanal ein → aus °C | COP Heißkanal |
|---|---|---|---|---|---|---|
| SB HK0 | 61,5 (35,4 … 72,5) | 99,9 (87,4 … 124,4) | 2,92 | 2,90 (2,46 … 3,18) | 64,5 → 95 | 2,95 |
| SB HK2 | 45,0 | 70,2 (60,0 … 96,4) | 3,76 | 4,08 (2,99 … 4,88) | 48,0 → 95 | 3,17 |
| SB HK2-RL40 | 40,0 | 70,2 | 3,76 | 4,19 (3,05 … 5,05) | 43,0 → 95 | 3,24 |
| SB HK2-RL35 | 35,0 | 70,2 | 3,76 | 4,32 (3,12 … 5,23) | 38,0 → 95 | 3,31 |
| MM HK0 | 63,6 | 82,6 (78,6 … 99,4) | 3,48 | 3,26 (2,72 … 3,53) | 66,6 → 95 | 2,93 |
| MM HK2 | 51,0 | 71,6 (66,0 … 85,9) | 3,87 | 3,85 (3,14 … 4,33) | 54,0 → 95 | 3,08 |

Quelltemperatur in allen Zeilen im Mittel 41,7 °C (36,5 … 44,6). Der Memmingen-Teil ist eine Diagnose der Eingangsreihen, kein Lauf (A6).
**Tests:** `tests/v12/test_a3_cop_coupling.py` (7): COP Stunde für Stunde gegen eine unabhängig hingeschriebene Formel, Kopplung im Szenario-Runner für RL35 und HK0, und die gemessene HK0-Rücklaufreihe (`HKW_Temp_*.xlsx`) ist Stunde für Stunde die Rohdatei (zwei markierte Stunden sind aufgefüllt, Zeitumstellung stimmt).

## A4 Audit

Volltabelle mit Datei:Zeile: `docs/paper_2/agent_reports/v14/tables/a4_audit.md`. Ergebnis:
1. Eine Umgehung gab es: den **Heißkanal** der Wärmepumpe. Geschlossen in A2.
2. Der **Standardkanal** `Q_def` (konstanter COP 3,0, keine Quellgrenze) ist offen, aber standardmäßig aus und in allen Kampagnenskripten ausdrücklich `off`.
3. Sonst keine Umgehung. Alle anderen Erzeuger haben nur eine feste Leistungsgrenze. Es gibt für sie keine Verfügbarkeitsreihe und keine Temperaturabhängigkeit der Leistung (Modellannahme, kein Umgehen).

Zwei Punkte für deine Einschätzung (ändern nichts, solange du nichts sagst): (1) AVA 45 MW in jeder Stunde des Jahres, die Eingangsdatei hat keine AVA-Reihe; (2) Bestandsleistungen gelten bei 99/60 °C, bei HK0 steigt der Vorlauf bis 124 °C ohne Absenkung.
**Test:** `tests/v12/test_a4_audit.py`: jede Wärmepumpe hat eine Quellgrenzenspalte, jeder Erzeuger eine Leistungsgrenze, jede Speicheranbindung ist festgelegt, der Standardkanal ist ohne Umgebungsvariable aus.

## A5 Einheitliche Speicheranbindung

Alle Speicherpunkte (Hub und Quelle, beide Netze) haben eine feste Anbindungsleistung: Stadtbach **50 MW**, Memmingen **4,8 MW** (gleiche C-Rate, 50/146·14 = 4,79 MW). Umgesetzt als `uniform_power_mw` je Speicher in `configs/paper_2/storage_geometry.yaml`, ausgewertet in `_fixed_tes_power_mw` (`scripts/paper_2/scenario_runner.py`). Ein Entwurf darf den Wert wiederholen, aber nicht abweichen; die Leitungsgrenze (dT-skaliert, 94,9 MW bei HK0) bleibt als Obergrenze. Die Bepreisung der genutzten Spitze bleibt Variante (ii).
**Tests:** `tests/v12/test_a5_uniform_connection.py` (reine Funktion, und Aufbau ohne Solver für Stadtbach und Memmingen, Hub und Quelle mit gleichem Wert). Die alten Tests mit 94,86 / 146 MW sind auf die neue Regel umgestellt. Entwürfe: `scripts/paper_2/v14_designs.py`, Warteschlange `scripts/paper_2/v12/v14_queue.py`.

## A6 Memmingen: Fragen an dich

Bis zu deiner Antwort läuft **kein** Memmingen-Lauf, der Lader lehnt die Datei ab.
1. **Die Memmingen-Datei enthält die Stadtbach-Reihen** für Abwärmeleistung `WRG1Q MW`, Abwärmetemperatur, Außentemperatur, Strompreis und CO₂-Faktor (gemessen: alle 8.760 Stunden gleich, größte Abweichung 1e-14). Soll die Memmingen-Wärmepumpe diese Reihe wirklich bekommen, oder gibt es eine eigene Memmingen-Reihe?
2. **Fehlende Verbraucherwerte** (Paper-1-Datei: V_22 94 %, V_15 50 %, V_17 und V_18 je 15 %; für die Paper-2-Datei siehe `docs/paper_2/agent_reports/v14/tables/mm_luecken.md`): Wie sollen sie behandelt werden (Fortschreiben, Null, Mittel, Verbraucher streichen)? Der Lader bricht bisher ab, damit nichts still gefüllt wird.

## A7 Tests, Tag

Alle Pflichttests grün, mit einer ausdrücklichen Ausnahme (Memmingen, siehe unten).

| Pflichttest | Ergebnis |
|---|---|
| Neue Datei: Modelltabelle = Datei Stunde für Stunde (`test_a1_loader_file_identity.py`) | Stadtbach und Memmingen bestanden (Memmingen mit aufgehobener Lückengrenze, nur Aufbau); Memmingen wird ohne diese Ausnahme abgelehnt |
| Alignment (`scripts/paper_2/v12/align_test.py`) | **18 von 18 Fällen in Ordnung** (6 Fälle × Jahr, Februar-Block, Dezember-Block), Schlüssel `70d52708eea3c501`, Stand be0b5b5 |
| Bilanz (`test_junction_energy.py`, `test_b1_*`, `test_b2_*`) | Stadtbach: Residuum R(t) = 0 in jeder Stunde, bestanden. **Memmingen: übersprungen**, weil es ein Lauf mit Solver wäre und der Lader die Datei bis A6 ablehnt |
| Quellgrenze (`test_a2_source_limit.py`) | 6 bestanden |
| Feste Entwürfe (`test_b5_*`, `test_v13_1_*`, `test_v13_2_*`, `test_a5_*`) | bestanden (Aufbau Stadtbach und Memmingen) |
| Gesamt `tests/v12` | 157 bestanden, 4 übersprungen (davon 2 neu, Memmingen-Lauf), die 2 Fehlschläge waren genau diese Memmingen-Läufe |

Außerhalb `tests/v12`: 10 Tests schlagen fehl und 4 Module lassen sich nicht laden. Dieselben 10 schlagen auch am Tag `p2-v13-stufe1d` fehl (gemessen, `git archive` des Tags), sie hängen nicht an dieser Änderung (fehlendes Verzeichnis `notebooks`, fehlende Module, ältere Prüfungen).

**Tag `p2-v14-freeze`** steht auf dem Stand nach diesem Bericht; ab hier ist der Code für Teil B eingefroren (Ergebnisse mit `CALION_RUN_TAG=v14`). Ändert sich danach etwas in `calion/`, `configs/paper_2/` oder `scenario_runner.py`, ist der Alignment-Schlüssel ungültig und der Test muss neu laufen.

## Laufzeitschätzung für Teil B

`docs/paper_2/agent_reports/v14/tables/laufzeitschaetzung.md`. Aus den gemessenen v12/v13-Zeiten: Stadtbach 124 h Rechenzeit (mit 30 % 161 h), bei zwei Läufen gleichzeitig etwa 81 h Wanduhr (3,4 Tage). Memmingen 43 h (56 h), etwa 28 h Wanduhr, erst nach A6. Zusammen etwa 109 h (4,5 Tage). Der Richtwert „Memmingen ≈ 2,5 h je Punkt“ aus dem Auftrag stimmt mit den gemessenen Zeiten nicht überein (Mittel 4,3 h, 0,8 bis 6,2 h); ich habe die gemessenen genommen.

## Nicht getan, nicht angefasst

Paper 1 (kein Eingriff, kein Lauf). Kein Memmingen-Lauf. Kein Lauf von Teil B. Der Wächter-Scheduler und der Hauptbaum (`Loc_TES_Study_P2`) sind unberührt. Keine fremden Prozesse angefasst.

## Nachtrag 2026-12-06 (Freigabe des Autors nach der Meldung zu Teil A)

Freigegeben und gestartet: nur Punkte ohne Wärmepumpe, Stadtbach WP0-T0 für HK0, HK2, HK2-RL40 und HK2-RL35 (B1/B4), zwei Spuren, Warteschlange `v14_queue.py --release no-wp` (Commit d4a417d). Gesperrt bleiben alle WP8-Punkte (bis die Einheit von `WRG1Q_MW` geklärt ist, Befund `tables/wrg1q_herkunft.md`) und Memmingen (bis die Fragen 1 und 2 aus A6 beantwortet sind).

Entscheidungen des Autors zu den Modellannahmen, die als Text für den Methodenteil gelten (so übernehmen, nicht ändern):
- **AVA:** Die Abfallverwertung speist in jeder Stunde des Jahres konstant 45 MW ein. Es gibt keine Verfügbarkeitsreihe, keinen Stillstand, keine Revision und keine Lastfolge (die Eingangsdatei hat keine AVA-Spalte). Das ist eine **Annahme**.
- **Bestandsleistungen:** Die Leistungen der Bestandsanlagen (HKW 127 MW, GT-Ost 35 MW, BMHKW 14,5 MW, Kessel) gelten bei 99/60 °C und werden bei höherem Vorlauf nicht abgesenkt. Bei HK0 steigt der Vorlauf bis 124 °C (Mittel 99,9 °C). Das ist eine **Annahme und zugleich eine Grenze**: Die HK0-Ergebnisse können die Leistungsfähigkeit der Bestandsanlagen bei hohem Vorlauf überschätzen. Bei HK2 (Vorlauf im Mittel 70 °C) ist die Grenze ohne Bedeutung.
