# Teil B: Laufzeitschätzung, korrigiert gegen die v13-Messung (2026-12-06)

Geschrieben für: Lukas, zur Planung von Stufe 2 (WP0-T146-hub, B1 bis B3 mit WP8, B5).
Grundlage: **effektive Rechenzeit `compute_eff_s`** der gemessenen v12/v13-Punkte (`runs_v12.csv`, `runs_v13.csv`), erzeugt von `scripts/paper_2/v14_runtime_estimate.py`.

## Korrektur der ersten Schätzung

Meine erste Schätzung (Meldung zu Teil A) benutzte die Spalte `runtime_s`. `REPORT_v13_2.md` Abschnitt 15 sagt ausdrücklich, diese Spalte nicht zu verwenden (bei fortgesetzten Punkten zu klein, bei Memmingen Weg A doppelt gezählt). Das war mein Fehler, die Warnung stand im Bericht. Folgen:

- **SB-HK0-WP0-T146-hub:** `runtime_s` 4,4 h, tatsächlich **19,7 h effektiv, 20,4 h Wanduhr** (v13, mit dem abgebrochenen Versuch). Die 4,4 h waren falsch.
- **SB-HK2-WP0-T146-hub:** `runtime_s` 2,3 h, tatsächlich **12,4 h** (v12).
- **SB-HK2-WP0-T0 und -WP8-T0 (v12):** 4,4 h, tatsächlich 9,3 und 9,4 h (v12 hatte eine abgelehnte Vollstart-Lösung davor, v14 startet HK2 direkt mit Binärwerten; die v13-Punkte HK2-RL mit demselben Start brauchten 4,7 bis 4,9 h).
- **Memmingen:** effektiv 27,8 h statt 43,4 h (dort war die Spalte doppelt gezählt). Memmingen ist gesperrt, die Zahl ist nur der Vollständigkeit halber.

## Punkte und Messwerte (effektive Stunden, Wanduhr in Klammern)

| Stufe | Punkt | Vorlagen (effektiv h / Wanduhr h) | niedrig | Plan | hoch |
|---|---|---|---|---|---|
| läuft | SB-HK0-WP0-T0-none | SB-HK0-WP0-T0-none (v12) 5.0 / 5.0 | 5.0 | **5.0** | 5.0 |
| läuft | SB-HK2-WP0-T0-none | SB-HK2RL35-WP0-T0-none (v13) 4.7 / 4.7; SB-HK2RL40-WP0-T0-none (v13) 4.7 / 4.7; SB-HK2-WP0-T0-none (v12) 9.3 / 9.4 | 4.7 | **4.7** | 9.3 |
| läuft | SB-HK2RL40-WP0-T0-none | SB-HK2RL40-WP0-T0-none (v13) 4.7 / 4.7 | 4.7 | **4.7** | 4.7 |
| läuft | SB-HK2RL35-WP0-T0-none | SB-HK2RL35-WP0-T0-none (v13) 4.7 / 4.7 | 4.7 | **4.7** | 4.7 |
| Stufe 2 | SB-HK2-WP0-T146-hub | SB-HK2-WP0-T146-hub (v12) 12.4 / 12.4; SB-HK0-WP0-T146-hub (v12) 5.8 / 5.8 | 5.8 | **12.4** | 12.4 |
| Stufe 2 | SB-HK0-WP0-T146-hub | SB-HK0-WP0-T146-hub (v13) 19.7 / 20.4; SB-HK0-WP0-T146-hub (v12) 5.8 / 5.8 | 5.8 | **19.7** | 19.7 |
| Stufe 2 B1 | SB-HK0-WP8-T0-none | SB-HK0-WP8-T0-none (v12) 5.2 / 5.2 | 5.2 | **5.2** | 5.2 |
| Stufe 2 B1 | SB-HK2-WP8-T0-none | SB-HK2RL35-WP8-T0-none (v13) 4.9 / 4.9; SB-HK2RL40-WP8-T0-none (v13) 4.7 / 4.7; SB-HK2-WP8-T0-none (v12) 9.4 / 9.4 | 4.7 | **4.9** | 9.4 |
| Stufe 2 B2 | SB-HK2-WP8-T146-hub | SB-HK2-WP8-T146-hub-cap42 (v13) 12.1 / 12.1; SB-HK2-WP8-T146-hub (v12) 2.0 / 2.0 | 2.0 | **12.1** | 12.1 |
| Stufe 2 B2 | SB-HK2-WP8-T146-source | SB-HK2RL35-WP8-T146-source (v13) 20.1 / 20.2; SB-HK2RL40-WP8-T146-source (v13) 22.4 / 22.4; SB-HK2-WP8-T146-source (v12) 4.4 / 4.4 | 4.4 | **20.1** | 22.4 |
| Stufe 2 B3 | SB-HK0-WP8-T146-hub | SB-HK0-WP8-T146-hub (v13) 22.8 / 22.8; SB-HK0-WP8-T146-hub-cap25 (v13) 22.1 / 22.2; SB-HK0-WP8-T146-hub (v12) 9.7 / 9.7 | 9.7 | **22.8** | 22.8 |
| Stufe 2 B3 | SB-HK0-WP8-T146-source | SB-HK0-WP8-T146-source (v12) 18.1 / 18.1 | 18.1 | **18.1** | 18.1 |
| Stufe 2 B4 | SB-HK2RL35-WP8-T0-none | SB-HK2RL35-WP8-T0-none (v13) 4.9 / 4.9 | 4.9 | **4.9** | 4.9 |
| Stufe 2 B5 | SB-HK2RL35-WP8-T146-(besserer Standort aus B2) | SB-HK2RL35-WP8-T146-source (v13) 20.1 / 20.2; SB-HK2RL40-WP8-T146-source (v13) 22.4 / 22.4 | 20.1 | **20.1** | 22.4 |
| Stufe 2 B4 nach B5 | SB-HK2RL40-WP8-T0-none | SB-HK2RL40-WP8-T0-none (v13) 4.7 / 4.7 | 4.7 | **4.7** | 4.7 |

`Plan` ist die Vorlage mit gleicher Modellstruktur und gleicher Startart (feste Anbindung, Heißkanal, HK2 mit Binärstart). `niedrig` und `hoch` sind die kleinste und größte Vorlage.
Nicht freigegeben und nicht in der Rechnung: B4 WP8 (SB-HK2RL40-WP8-T0, SB-HK2RL35-WP8-T0, je etwa 4,7 bis 4,9 h).

## Zwei Spuren, Reihenfolge der Freigabe

Die Spuren werden frei, wenn die vier WP0-T0-Punkte fertig sind (Start 06.12. 19:54). Danach laufen Stufe-2-Punkte in der Reihenfolge der Freigabe, immer zwei gleichzeitig.

| Fall | WP0-T0 fertig | Stufe 2 seriell | Stufe 2 fertig | Stufe 2 fertig mit 30 % Zuschlag |
|---|---|---|---|---|
| niedrig | Mon 07.12. 05:35 | 85 h | Wed 09.12. 04:45 | Wed 09.12. 18:54 |
| Plan | Mon 07.12. 05:35 | 145 h | Thu 10.12. 13:14 | Fri 11.12. 13:07 |
| hoch | Mon 07.12. 09:54 | 154 h | Thu 10.12. 19:47 | Fri 11.12. 20:20 |

Plan-Fall, Ablauf (Stunden nach 06.12. 19:54):

| Punkt | Start | Ende |
|---|---|---|
| SB-HK2-WP0-T146-hub | 9.3 | 21.7 |
| SB-HK0-WP0-T146-hub | 9.7 | 29.4 |
| SB-HK0-WP8-T0-none | 21.7 | 26.9 |
| SB-HK2-WP8-T0-none | 26.9 | 31.7 |
| SB-HK2-WP8-T146-hub | 29.4 | 41.5 |
| SB-HK2-WP8-T146-source | 31.7 | 51.9 |
| SB-HK0-WP8-T146-hub | 41.5 | 64.3 |
| SB-HK0-WP8-T146-source | 51.9 | 70.0 |
| SB-HK2RL35-WP8-T0-none | 64.3 | 69.2 |
| SB-HK2RL35-WP8-T146-(besserer Standort aus B2) | 69.2 | 89.3 |
| SB-HK2RL40-WP8-T0-none | 70.0 | 74.7 |

Einschränkungen:
- Die Vorlagen sind andere Modelle (A2 begrenzt jetzt die Quellwärme beider Kanäle, A3 koppelt den COP, A5 feste Anbindung 50 MW). Im Einzelfall kann ein Punkt um ein Mehrfaches abweichen: v12-Hub HK2 2,0 h gegen v13-Hub HK2 mit fester Anbindung 12,1 h; v12-Quelle HK2 4,4 h gegen v13-Quelle HK2-RL 20 bis 22 h.
- Die Quellpunkte laufen mit der neuen Quellgrenze auf der Quellwärme. Die v12-Quellpunkte hatten sie für den Heißkanal nicht; ich rechne deshalb mit der v13-Vorlage (20,1 h) als Plan und nehme 4,4 h nur als untere Grenze.
- Der Plan-Fall nimmt für HK2-WP0-T0 4,7 h an. Die zwei Spuren werden in der Zeile `WP0-T0 fertig` frei, die Zeit hängt an HK2.
- Lizenzablauf, volle Platte und der Speicherwächter (mindestens 50 GB RAM und Commit vor jedem Jahresschritt) können Läufe verzögern; das ist in den 30 % nicht abgedeckt.
- **Vorbehalt Einheit `WRG1Q_MW`:** Alle WP8-Punkte (B1 bis B3, B5) sind unter Vorbehalt. Zeigt sich ein anderer Faktor, sind sie neu zu rechnen: Plan-Summe der WP8-Punkte 113 h seriell, etwa 56 h auf zwei Spuren.
