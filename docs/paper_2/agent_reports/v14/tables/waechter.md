# Ereignis-Wächter der v14-Warteschlangen (2026-12-06)

Geschrieben für: Lukas, damit klar ist, was der Wächter tut, wie man ihn prüft und wie man ihn anhält.

## Was er tut

- Skript `scripts/paper_2/v12/v14_watch.py`, Test `tests/v12/test_v14_watch.py` (8 Tests).
- Er liest alle 20 s die beiden Warteschlangen-Logs (`output/v14/_launch/stufe1d_queue.log`, `stufe2_queue.log`) und schreibt jedes Ereignis mit Zeitstempel in `docs/paper_2/agent_reports/v14/ereignisse.log`. Danach committet und pusht er **nur diese Datei** (`git commit --only`, kein Force-Push, andere vorgemerkte Dateien bleiben unberührt). Mehrere Ereignisse aus einem Durchlauf ergeben einen Commit.
- Ereignisarten: `PUNKTENDE`, `FEHLER` (rc ungleich 0, kein Jahresergebnis, Lizenz verweigert, Prozess der Warteschlange weg, Traceback), `ABGELEHNTER VOLLSTART`, `LEERE SPUR`, `SPUR UEBERGEBEN`, `B2 FERTIG` (mit beiden Intervallen und dem Vorbehalt zur Einheit von `WRG1Q_MW`), `B5-STANDORT`, `WARTESCHLANGE FERTIG`, `WAECHTER` (eigener Start mit Aufrufkette).
- `LEERE SPUR` erscheint auch kurz bei der Übergabe von der ersten an die zweite Warteschlange. Gleich danach folgt `SPUR UEBERGEBEN`. Eine Spur, die wirklich still steht, erkennt man daran, dass kein `SPUR UEBERGEBEN` und kein neuer Punkt folgt.
- Zustand (Leseposition je Log, erledigte Punkte): `output/v14/_launch/watch_state.json`. Ein neu gestarteter Wächter macht dort weiter, nichts geht verloren, nichts steht doppelt. Heartbeat: `watch_heartbeat.txt` (alle 15 s, eigener Thread). Fehler des Wächters selbst: `watch_errors.log` (lokal, nicht im Repository).
- Fehlt der Warteschlangen-Prozess, ohne dass das Log "queue finished" meldet, meldet der Wächter `FEHLER` (Prüfung alle 5 Minuten).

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
