# Code-Änderung p2-v14-freeze-b (Bestellung vom 10.12.2026)

Geschrieben für: Lukas, als Beleg, dass die Änderung additiv ist und die 13 fertigen Ergebnisse unter dem alten Schlüssel gültig bleiben.

**SPUR_LEER_NICHTS_FREIGEGEBEN: Spur B leer seit 09.12. 10:07, Spur A leer seit 09.12. 12:45, bis zum Start der Warteschlange `stufe3` nach dem Tag (nichts Freigegebenes war startbar: B5 und B3-Quelle waren ausgefallen).**

## Schlüssel

| | Schlüssel des Modellcodes (`align_test.code_key`) | Stand |
|---|---|---|
| alt (Tag `p2-v14-freeze`) | `70d52708eea3c501` | Commit 32ac4d5 (Tag-Objekt 2fbda73), 13 fertige Ergebnisse tragen ihn |
| neu (Tag `p2-v14-freeze-b`) | `a7d67f6d2f31f5fe` | Commit 31843cf (Modellcode), B3-Quelle und B5 laufen darunter |

Der Schlüssel ist der Hash der Git-Baum-Kennungen von `calion`, `configs/paper_2` und `scripts/paper_2/scenario_runner.py`. Jede Änderung in `scenarios.yaml` oder im Modellcode ändert ihn, auch eine rein additive. Gültigkeit der alten Ergebnisse unter dem alten Schlüssel: siehe Beleg unten (`tables/modellbeleg.md`, Rohdaten `output/v14/_proof/old|new/*.json`).

## Was geändert wurde (Modellcode, 2 Dateien)

1. **`configs/paper_2/scenarios.yaml`:** neues Szenario `SB-S1-HK2RL35` (Speicher am Hub J1, Wärmepumpe J4, Heizkurve `HK2RL35`, keine Heißbeladung), Struktur wie `SB-S1-HK2`. Alle bisherigen Szenarien sind unverändert: `tests/v12/test_v13_2_hk2rl_stage.py::test_existing_stages_and_scenarios_are_unchanged` vergleicht jede Stufe und jedes Szenario mit dem Tag `p2-v12-stufe1c` (Wörterbuchgleichheit) und lässt genau die fünf neuen Kennungen zu.
2. **`calion/models/component_assembler.py` (Zeile ~1701):** neuer Parameter `CALION_SOC_END_MODE` für die Endbedingung eines Übergabe-Blocks (`CALION_SOC_MODE=handoff` mit `CALION_SOC_END_MWH`): `eq` (Standard, unverändert: `E[letzte Stunde]` fest), `ge` (`E ≥ Wert`), `band` (`|E − Wert| ≤ CALION_SOC_END_TOL_MWH`). Ein anderer Wert wirft `ValueError`. Das Ganzjahresmodell läuft im Modus `cyclic` und erreicht diesen Zweig nie; `weg_ab.py` entfernt die Variablen zusätzlich aus der Umgebung des Jahreslaufs.

Geprüft am gebauten Modell (Block Dezember, Übergabemodus, Endwert 58,4 MWh; `output/v14/_proof/_modes/`): `eq` Endzustand fest 58,4 · `ge` Untergrenze 58,4, nicht fest · `band` Grenzen [57,9; 58,9] · `bogus` `ValueError`.

## Was außerhalb des Modellcodes geändert wurde

- `weg_ab.py`: Wiederholung **nur** von Monat 12, **nur** nach einem unlösbaren ersten Versuch, zuerst `ge` (wie bestellt), dann `band` (±0,5 MWh, siehe `tables/b3_source_monat12.md`: `ge` allein löst den Fall nicht). Bei einer Wiederholung wird der Startmodus auf `binaries` gezwungen und in `weg_ab.json` vermerkt (`last_block_end_mode`, `start_mode_forced`, je Block `end_mode`). Fehlversuche bleiben als `block_<modus>_infeasible.out` erhalten.
- `v14_queue.py`: **Startprüfung** (siehe unten), Freigabe `--release stage3`, kein `assert` mehr für fehlende Designdateien.
- `v14_watch.py`: Ereignisse `STARTPRUEFUNG` und `SPUR_LEER_NICHTS_FREIGEGEBEN`, drittes Log `stufe3_queue.log`.
- `align_test.py`: siebter Fall `SB-S1-HK2RL35` / `SB-HK2RL35-WP8-T146-hub` (Referenz-Rücklauf 35 °C); `v14_designs.py --align` schreibt dessen Entwurf.
- Neu: `scripts/paper_2/v14_model_proof.py` (Beleg), Tests `tests/v12/test_v14_last_block_retry.py` (6), erweitert `test_v14_queue.py` (19), `test_v14_watch.py` (21).

## Beleg der Unverändertheit (Pflicht vor dem Tag)

Verfahren: Jeder Fall wird **ohne Solve** gebaut (`CALION_BUILD_ONLY`, echter Szenario-Läufer, echte Eingangsdaten, echte Designdatei, Standardeinstellungen, `CALION_SOC_END_MODE` nicht gesetzt). Das gebaute Pyomo-Modell wird durch den LP-Schreiber in einen SHA-256 geleitet (Zielfunktion, Nebenbedingungen mit Matrix und rechten Seiten, Schranken, Binärvariablen; nichts wird gespeichert). Zweimal, **alter Code** (Tag `p2-v14-freeze`, Schlüssel `70d52708eea3c501`) und **neuer Code** (Commit 31843cf (Modellcode)), derselbe Befehl. Zusätzlich je Fall mit Speicher der Dezemberblock im **Übergabemodus mit festem Endwert** (genau der Zweig, den die Änderung berührt). Die Hash-Bildung hängt nicht vom Python-Hash-Seed ab (geprüft, gleicher Hash mit Seed 1 und zufälligem Seed).

Ergebnis: **42 von 42 vergleichbaren Fällen sind bit-identisch** (Hash und Zeilenzahl des LP-Textes), **0 weichen ab**, 0 fehlen. Dazu 4 Builds des neuen siebten Falls (`SB-S1-HK2RL35`, nur im neuen Code). Der Abgleichtest unter dem neuen Schlüssel `a7d67f6d2f31f5fe` ist bestanden: **21 von 21 Fällen ok** (7 Fälle × Jahr, Block Februar, Block Dezember; `output/v12/_align/a7d67f6d2f31f5fe/summary.json`). Damit bleiben die 13 Ergebnisse unter dem alten Schlüssel `70d52708eea3c501` gültig: derselbe Code baut dasselbe Modell.

Vollständige Tabelle (je Fall Hash, Zeilenzahl): `tables/modellbeleg.md`.

## Startprüfung der Warteschlange

Vor jedem Start einer Warteschlange wird jeder Punkt (und B5 am bestimmten Standort) **nur gebaut**: fehlt die Designdatei oder das Szenario, oder scheitert der Build des Dezemberblocks, steht in der Log der Warteschlange `STARTPRUEFUNG <Punkt>: FEHLER (<Grund>) -- Punkt markiert und uebersprungen`, der Punkt wird übersprungen und in `output/v14/_launch/skipped_points.json` markiert, der Wächter schreibt das Ereignis `STARTPRUEFUNG`. Test `test_every_scenario_the_queue_can_name_exists_in_scenarios_yaml` hätte den Fehler vom 09.12. gefunden (er schlug vor der Ergänzung des Szenarios fehl).

## Wächter

`SPUR_LEER_NICHTS_FREIGEGEBEN` (Spur leer, weil nichts Freigegebenes übrig ist, mit der Liste dessen, was nicht fertig ist, und dem, was läuft) und `STARTPRUEFUNG`, siehe `tables/waechter.md`. Berichtsregel: Eine leere Spur steht **zuoberst in jedem Report** an dich.
