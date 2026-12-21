**SPUR-STAND:** **SPUR_LEER: beide Spuren leer, weil nichts Freigegebenes mehr übrig ist.** Es lief keine Warteschlange und kein Solver; die Nachprüfung hat nur Modelle gebaut (ohne Solve) und ist um 11:50 beendet (keine Prüf-, Warteschlangen- oder Solver-Prozesse mehr, nur der Wächter, Herzschlag 11:51). Spuren bleiben leer, bis Sie etwas freigeben.

# v15 Teil H — B2: Quellgrenzen-Nachprüfung für alle SB-Läufe mit WP8 (Stand 2026-12-21, 11:55)

Geschrieben für: Lukas, als Antwort auf die Anordnung vom 21.12. (B2 aus dem Prüfbericht: `calion/run/source_check.py` nachträglich ausführen, ohne Solver, `source_status` in `runs_v14.csv` füllen, Ergebnis melden, bei einer abweichenden Stunde STOPP und Bericht).

**Ergebnis in einem Satz:** In allen 9 SB-Läufen mit WP8 liegt die Wärmeentnahme der Wärmepumpe aus der Abwärmequelle in **keiner einzigen der 8 760 Stunden** über `WRG1Q`; `source_status` ist in `runs_v14.csv` für diese 9 Zeilen jetzt `ok`. **Kein STOPP.**

## 1  Was geprüft wurde und wie

- **Umfang:** alle 9 Zeilen von `runs_v14.csv` mit Stadtbach und WP 8 MW: HK0 (T0, hub, source), HK2 (T0, hub, source), HK2RL35 (T0, hub), HK2RL40 (T0). Die Anordnung betrifft nur SB mit WP8. Läufe ohne Wärmepumpe haben nichts zu prüfen; die 6 Memmingen-Läufe mit Luft-Wärmepumpe habe ich nicht geprüft (nicht angeordnet); die Spalte bleibt bei beiden leer (35 Zeilen).
- **Verfahren (kein Solver):** Das Modell jedes Laufs wird mit dem echten Szenario-Lauf, der Entwurfsdatei des Laufs (`fixed_design.yaml`) und der Umgebung des Jahresschritts als volles Jahr **nur gebaut** (`CALION_BUILD_ONLY`, 8 760 Stunden, im Arbeitsordner `output/v15/_source_recheck/_build`, nicht im Ergebnisordner). In dieses Modell werden die **gelösten** Werte der Wärmepumpe aus `full_solution_dump.json` des Laufs geschrieben (Netzkanal `hp_sb_Q_wrg`, bei den Quellpunkten zusätzlich Heißkanal `hp_sb_Q_hot`), dann prüft `source_check.from_model` jede Stunde:
  `draw(t) = Q_net·(1 − 1/COP_net) + Q_hot·(1 − 1/COP_hot) ≤ WRG1Q(t)`, Toleranz 1e-4 MW (die Toleranz des Moduls). COP und Quellgrenze kommen aus den Parametern des neu gebauten Modells. Fehlte eine Modellvariable im Dump, bricht das Skript ab, es nimmt keine Nullen an.
- **Skript:** `scripts/paper_2/v15_source_recheck.py` (außerhalb der Schlüsselpfade, Modellcode-Schlüssel unverändert `75ce83dc1bdcee2a`), Test `tests/v12/test_v15_source_recheck.py` (3 bestanden), Einzelergebnisse `output/v15/_source_recheck/<Lauf>.json`.

## 2  Ergebnis je Lauf

| Lauf | Kanal | Stunden Pumpe an | Stunden genau an der Grenze (±1e-4 MW) | **Stunden über der Grenze** | größte Überschreitung [MW] | Entnahme / Grenze im Jahr [GWh] | Querprüfung gegen die Ausgabetabelle: max. Abweichung Q [MW] / COP bzw. Strom |
|---|---|---|---|---|---|---|---|
| SB-HK0-WP8-T0-none | Netz | 4395 | 667 | **0** | 3e-14 | 19,4 / 68,7 | 9e-16 / COP 9e-16 |
| SB-HK0-WP8-T146-hub | Netz | 4299 | 668 | **0** | 3e-14 | 19,2 / 68,7 | 9e-16 / COP 9e-16 |
| SB-HK0-WP8-T146-source | Netz + heiß | 3204 | 761 | **0** | 1e-15 | 21,9 / 68,7 | 9e-16 / P_el 9e-16 |
| SB-HK2-WP8-T0-none | Netz | 6057 | 843 | **0** | 4e-16 | 29,0 / 68,7 | 9e-16 / COP 9e-16 |
| SB-HK2-WP8-T146-hub | Netz | 5773 | 858 | **0** | 2e-12 | 28,5 / 68,7 | 9e-16 / COP 9e-16 |
| SB-HK2-WP8-T146-source | Netz + heiß | 5489 | 961 | **0** | 1e-15 | 30,4 / 68,7 | 9e-16 / P_el 9e-16 |
| SB-HK2RL35-WP8-T0-none | Netz | 4902 | 708 | **0** | 5e-11 | 24,6 / 68,7 | 9e-16 / COP 9e-16 |
| SB-HK2RL35-WP8-T146-hub | Netz | 4568 | 725 | **0** | 4e-14 | 23,9 / 68,7 | 9e-16 / COP 9e-16 |
| SB-HK2RL40-WP8-T0-none | Netz | 5370 | 735 | **0** | 4e-16 | 25,8 / 68,7 | 9e-16 / COP 9e-16 |

- **0 Stunden über der Grenze in allen neun Läufen.** Die größten „Überschreitungen“ (bis 5e-11 MW) sind Rundungsrauschen des Solvers, mindestens 6 Größenordnungen unter der Toleranz.
- **Die Grenze greift tatsächlich:** In 667 bis 961 Stunden je Lauf liegt die Entnahme genau auf der Grenze, die Prüfung ist also nicht trivial erfüllt.
- **Querprüfungen, dass der Neubau dieselben Stunden und Parameter hat wie der gelöste Lauf:** Die gelöste Wärme stimmt mit `dispatch_hourly.csv` auf 9e-16 MW überein; der COP des neu gebauten Modells stimmt in allen Stunden mit Pumpe an mit der Spalte `COP_hp_wrg` auf 9e-16 überein (Netzläufe). Bei den zwei Quellpunkten ist diese Spalte in Heißladestunden ein Mischwert und deshalb kein Vergleichsmaß; dort stimmt stattdessen der Strom `Q/COP + Q_hot/COP_hot` mit `P_hp_el_MW` auf 9e-16 MW überein. Dass die Entnahme in so vielen Stunden genau auf der Grenze liegt, zeigt außerdem, dass die neu gebaute Grenze dieselbe ist wie die, an der der Solver gebunden hat (sonst läge sie nicht exakt aufeinander).
- **Negativkontrolle (die Prüfung kann anschlagen):** Dieselbe Prüfung mit der gelösten Wärme von SB-HK2-WP8-T146-hub, mit Faktor 1,02 skaliert, meldet `source_fail`: 867 Stunden über der Grenze, größte Überschreitung 0,122 MW, 0,048 GWh. Nichts davon wurde geschrieben (`output/v15/_source_recheck/SB-HK2-WP8-T146-hub_perturb1.02.json`).

## 3  Was geändert wurde

- **`validation.json` der neun Läufe:** neuer Schlüssel `source_limit` (Status `ok`, Einzelwerte je Komponente, Vermerk „B2 2026-12-21, neu gebautes Modell, gelöste Werte aus dem Dump“). Der Status oberhalb bleibt `ok`. Vor dem Schreiben wurde jede Datei als `validation.json.pre_b2` im selben Ordner gesichert; geschrieben wird nur bei `ok`. Sonst wurde im Ergebnisordner nichts verändert, nichts gelöscht.
- **`runs_v14.csv`:** durch `runs_log.py` neu erzeugt; verglichen mit dem committeten Stand ändert sich **ausschließlich** die Spalte `source_status` in genau diesen 9 Zeilen (leer → `ok`), alle anderen Spalten und Zeilen sind identisch.

## 4  Einschränkungen (damit nichts verschwiegen bleibt)

- Die Läufe wurden mit älteren Modellcode-Ständen gerechnet (z. B. `70d52708eea3c501` bei SB-HK2-WP8-T146-hub); der Neubau nutzt den heutigen Schlüssel `75ce83dc1bdcee2a`. Dass das hier nichts ändert, belegen die Querprüfungen (Q, COP, Strom stimmen auf 1e-15) und der Bitgleich-Beleg der Teile B und F (SB 45/46 bzw. 66/66 LP-identisch).
- Die Prüfung vergleicht die gelösten Werte mit der Modellgleichung und der Quellreihe `WRG1Q_MW`. Sie sagt nichts über die Einheit oder Richtigkeit der Reihe selbst; die Einheit MW ist eine Entscheidung des Autors (Teil F, Abschnitt 5), kein Dokumentenbeleg.
- Die Zeitüberschreitungs-Läufe (`maxTimeLimit`) und ihre Breiten bleiben, wie sie sind; B2 betrifft nur die Quellgrenze, nicht die Güte der Lösung.

**Stopp** nach dem Ergebnis: nichts weiter gestartet. Die Punkte B1 und B3 aus dem Prüfbericht hat Lukas laut Commit b6933bc in `HANDOVER_writing.md` entschieden; ich habe sie nicht angefasst.
