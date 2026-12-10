# Ereignis-Wächter der v14-Warteschlangen (2026-12-06)

Geschrieben für: Lukas, damit klar ist, was der Wächter tut, wie man ihn prüft und wie man ihn anhält.

## Was er tut

- Skript `scripts/paper_2/v12/v14_watch.py`, Test `tests/v12/test_v14_watch.py` (21 Tests).
- Er liest alle 20 s die beiden Warteschlangen-Logs (`output/v14/_launch/stufe1d_queue.log`, `stufe2_queue.log`) und schreibt jedes Ereignis mit Zeitstempel in `docs/paper_2/agent_reports/v14/ereignisse.log`. Danach committet und pusht er **nur diese Datei** (`git commit --only`, kein Force-Push, andere vorgemerkte Dateien bleiben unberührt). Mehrere Ereignisse aus einem Durchlauf ergeben einen Commit.
- Ereignisarten: `PUNKTENDE`, `FEHLER` (rc ungleich 0, kein Jahresergebnis, Lizenz verweigert, Prozess der Warteschlange weg, Traceback), `ABGELEHNTER VOLLSTART`, `LEERE SPUR`, `SPUR UEBERGEBEN`, `B2 FERTIG` (mit beiden Intervallen und dem Vorbehalt zur Einheit von `WRG1Q_MW`), `B5-STANDORT`, `WARTESCHLANGE FERTIG`, `WAECHTER` (eigener Start mit Aufrufkette), `WARTESCHLANGE_FEHLT` (siehe unten), `LEBENSZEICHEN` (siehe unten).
- `LEERE SPUR` erscheint auch kurz bei der Übergabe von der ersten an die zweite Warteschlange. Gleich danach folgt `SPUR UEBERGEBEN`. Eine Spur, die wirklich still steht, erkennt man daran, dass kein `SPUR UEBERGEBEN` und kein neuer Punkt folgt.
- Zustand (Leseposition je Log, erledigte Punkte): `output/v14/_launch/watch_state.json`. Ein neu gestarteter Wächter macht dort weiter, nichts geht verloren, nichts steht doppelt. Heartbeat: `watch_heartbeat.txt` (alle 15 s, eigener Thread). Fehler des Wächters selbst: `watch_errors.log` (lokal, nicht im Repository).
- Fehlt der Warteschlangen-Prozess, ohne dass das Log "queue finished" meldet, meldet der Wächter `FEHLER` (Prüfung alle 5 Minuten).

## WARTESCHLANGE_FEHLT (Ergänzung vom 07.12. für den Fall eines Serverneustarts)

- **Wann:** Nur beim **eigenen Start** des Wächters, einmal. Er findet **keinen** Prozess, der `v14_queue.py` ausführt (egal mit welchem `--release`), **obwohl Punkte offen sind**. Dann schreibt er ein Ereignis `WARTESCHLANGE_FEHLT` mit der Liste der offenen Punkte und pusht es wie jedes andere Ereignis.
- **Offene Punkte:** Alle Punkte der **letzten** Zeile `v14 queue start …` jedes Warteschlangen-Logs (einschließlich der Liste "after B5") ohne fertiges Ergebnis, dazu B5, solange die Zeile `(+ B5 after B2)` trägt und kein B5-Standort fertig ist. "Fertig" heißt wie in der Warteschlange selbst: `weg_ab.json` mit `year_final` und dem Marker `finished`. Ein Punkt, der gerade läuft, ist offen.
- **Prozessprüfung:** Python-Prozess mit einem Argument namens `v14_queue.py`. Eine Shell-Zeile, die den Namen nur erwähnt (grep, tail), zählt nicht.
- **Kein Alarm in diesen Fällen:** eine Warteschlange läuft, nichts ist offen, es gibt kein Warteschlangen-Log, oder die Prozessliste ist nicht lesbar (dann steht der Grund in `watch_errors.log`, es wird nicht geraten). Liegt eine STOP-Datei vor, steht das im Ereignis ("Anhalten war ausdrücklich gewollt").
- **Was er nicht tut:** Er startet keine Warteschlange und keinen Punkt selbst. Die Warteschlangen starten mit den Befehlen aus den Start-Zeilen der Logs neu, Punkte mit vorhandenem Ergebnis werden übersprungen.
- **Unverändert:** Alle anderen Ereignisse, die Prüfung alle 5 Minuten (`FEHLER` bei verschwundener Warteschlange), Heartbeat, Zustandsdatei und Push-Verhalten.
- **Grenze:** Die Aufgabe `v14_watch` läuft im Modus "nur wenn angemeldet". Nach einem Serverneustart startet sie erst bei der Anmeldung des Benutzers. Meldet sich niemand an, läuft weder der Wächter noch eine Warteschlange, und es gibt keine Meldung. Das ließe sich nur mit einem gespeicherten Passwort (Modus "unabhängig von der Anmeldung") oder einem anderen Konto ändern. Beides habe ich nicht angefasst.

## LEBENSZEICHEN (Ergänzung vom 07.12.)

- **Was:** Alle 6 Stunden schreibt der Wächter eine Zeile `LEBENSZEICHEN` mit Zeitstempel und dem Stand beider Spuren in `ereignisse.log` und pusht sie wie jedes Ereignis. Die erste Zeile kommt kurz nach dem Start, danach alle 6 Stunden. Der Zeitpunkt steht in `watch_state.json`, ein Neustart des Wächters ändert den Rhythmus nicht.
- **Inhalt je Spur:** Punkt und Stand. Im Blockschritt `Monatsblock k/12 (n fertig[, Zweitdurchgang]), Lücke x % nach y s` (letzte Gurobi-Zeile des laufenden Blocks), im Jahresschritt `Jahresschritt, Lücke x % nach y s` (oder `Zusammensetzen, Start-Bilanz, Speicher-Gate`, solange der Löser noch nichts loggt). Keine Rechnung auf der Spur: `keine Rechnung`.
- **Woher:** Die Spur kommt aus den Argumenten des laufenden `weg_ab.py` (`--cpus 0-15` = Spur A, `16-31` = Spur B, Punkt aus `--work`), der Stand aus `driver.out` und den Gurobi-Logs im Ordner des Punkts. Ein Jahr hat 12 Monatsblöcke (m01 bis m12).
- **Grenzen:** Die Lücke ist die letzte Zeile des Gurobi-Logs, kein Endwert. Ist die Prozessliste oder ein Log nicht lesbar, steht das in der Zeile, die Zeile entfällt nicht. Das Lebenszeichen sagt, dass der Wächter lebt und was die Spuren tun. Es ersetzt keine Prüfung der Ergebnisse.

## SPUR_LEER_NICHTS_FREIGEGEBEN und STARTPRUEFUNG (Ergänzung vom 10.12., ausdrückliche Bestellung; hebt für genau diese Ergänzung die Zusage vom 07.12. „danach keine Änderungen am Wächter“ auf)

- **Anlass:** Am 09.12. endete die Warteschlange mit zwei ausgefallenen Punkten (B3-Quelle, B5). Beide Spuren standen danach rund 21 bis 23 Stunden still, ohne dass es jemand sah: Das Log hatte `LEERE SPUR` und `FEHLER` geschrieben, aber nichts startet von selbst.
- **SPUR_LEER_NICHTS_FREIGEGEBEN:** Eine Spur wird leer, weil nichts Freigegebenes mehr übrig ist (Warteschlangen-Zeile `lane X: queue empty`). Die Ereigniszeile nennt zusätzlich, was **noch nicht fertig** ist (geplante Punkte der Warteschlangen-Logs ohne Ergebnis, plus B5) und was **jetzt läuft** (Spur und Punkt aus den laufenden `weg_ab.py`-Prozessen). `LEERE SPUR` bleibt nur für die STOP-Datei (gewolltes Anhalten) bestehen.
- **STARTPRUEFUNG:** Vor jedem Start einer Warteschlange wird **jeder** Punkt nur gebaut, ohne Solve (Szenario vorhanden? Designdatei vorhanden? Dezemberblock mit dem echten Szenario-Läufer bis zur Marke `[BUILD-ONLY]`). Scheitert ein Punkt, steht in `stufe3_queue.log` (bzw. dem Log der Warteschlange) `STARTPRUEFUNG <Punkt>: FEHLER (<Grund>) -- Punkt markiert und uebersprungen`, der Punkt wird übersprungen und in `output/v14/_launch/skipped_points.json` markiert. Der Wächter schreibt dazu das Ereignis `STARTPRUEFUNG`. Ein fehlendes Szenario fällt damit vor der ersten Rechenminute auf, nicht nach 2 Sekunden Laufzeit eines Punktes.
- **Neues Log:** Der Wächter liest zusätzlich `stufe3_queue.log` (Warteschlange `--release stage3`).
- **Regel für die Berichte an dich (Bestellung):** Steht eine Spur leer, weil nichts Freigegebenes übrig ist, steht **zuoberst in jedem Report** eine Zeile `SPUR_LEER_NICHTS_FREIGEGEBEN` mit Spur und Dauer.
- **Tests:** `tests/v12/test_v14_watch.py` 21 Tests, `tests/v12/test_v14_queue.py` 19 Tests (Start-Prüfung, stage3, jedes Szenario der Reihenfolge steht in `scenarios.yaml`), `tests/v12/test_v14_last_block_retry.py` 6 Tests.

## Wie er unabhängig von der Agent-Session läuft

Windows-Aufgabe `v14_watch` (Aufgabenplanung des Benutzers `EEP\LKR`, Modus "nur wenn angemeldet", ohne Passwort, normale Rechte, ohne Zeitlimit, ohne Fenster über `pythonw.exe`):
- Trigger: bei Anmeldung und alle 2 Minuten. Läuft schon ein Wächter (Heartbeat jünger als 60 s), beendet sich die neue Instanz sofort. Ein toter Wächter wird so innerhalb von etwa 2 bis 3 Minuten ersetzt.
- Der Wächter ist ein Kind des Aufgabendienstes (`svchost.exe` <- `services.exe` <- `wininit.exe`), **nicht** von VS Code, Claude oder einer Shell. Ein Neustart oder Ende der Claude-Session beendet ihn daher nicht.
- Er hängt in einem Job-Objekt (`IsProcessInJob` = wahr). Das ist das **eigene** Job-Objekt der Aufgabenplanung für diese Aufgabe (damit "Aufgabe beenden" den Prozessbaum beendet), nicht das der Claude-Session. Maßgeblich ist die Aufrufkette: kein Vorfahre gehört zu VS Code oder Claude.

## Belege (2026-12-06)

1. Aufrufkette in der ersten Zeile von `ereignisse.log` (`svchost.exe(4248) <- services.exe(3004) <- wininit.exe(2860)`).
2. Kill-Test 20:41:19: Wächter-Prozess pid 39088 beendet, 3 s später kein Wächter mehr. Die Aufgabenplanung hat ihn um 20:44:12 mit pid 18048 neu gestartet (zweite `WAECHTER`-Zeile in `ereignisse.log`, Commit 8848bae). Es entstand kein doppeltes Ereignis, die Leseposition blieb erhalten.
3. Erster Push aus der Aufgaben-Umgebung (Commit a4773fb) zeigt, dass die Git-Anmeldung dort funktioniert.
4. Aufrufketten der Rechen-Prozesse am 06.12. 20:48 (Prozessliste): Warteschlangen und Löser (`weg_ab.py`) haben als obersten Vorfahren `nohup.exe`, dessen Eltern-Shell nicht mehr lebt; sie hängen in keinem Job-Objekt. Sie sind damit ebenfalls nicht mit der Session verbunden. Einen Kill-Test wie beim Wächter habe ich für sie **nicht** gemacht (das würde die Rechnung zerstören).
5. **Nicht belegt:** ein echter Neustart der Claude-Session. Das kann ich nicht selbst auslösen. Prüfung danach: Heartbeat `output/v14/_launch/watch_heartbeat.txt` jünger als 60 s, und in `ereignisse.log` steht nach dem Neustart keine neue `WAECHTER`-Zeile (eine neue Zeile hieße: der Wächter war weg und wurde von der Aufgabenplanung ersetzt, auch das wäre in Ordnung, aber dann hat er den Neustart nicht überlebt).

## Anhalten und Wiederanlauf

- Anhalten: `Stop-ScheduledTask v14_watch` und `Disable-ScheduledTask v14_watch` (PowerShell). Danach `Stop-Process` auf die `pythonw.exe` mit `v14_watch` in der Befehlszeile.
- Löschen: `Unregister-ScheduledTask v14_watch -Confirm:$false`.
- Nach einem Neustart des Servers startet die Aufgabe bei der Anmeldung des Benutzers wieder. Die Rechen-Prozesse der Warteschlangen starten dabei **nicht** von selbst (siehe Warteschlangen-Skripte, Punkte mit vorhandenem Ergebnis werden übersprungen).
