# Teil B: Laufzeitschätzung (2026-12-06, vor dem Start)

Geschrieben für: Lukas, zur Entscheidung, ob Teil B so gestartet wird.
Grundlage: gemessene Rechenzeiten (`runtime_s` je Punkt) aus `docs/paper_2/agent_reports/v12/runs_v12.csv` und `v13/runs_v13.csv`, jeweils der Punkt mit gleicher Art (Netz, Stufe, Speicher, Standort). Zuschlag 30 % laut Auftrag. Zwei Läufe gleichzeitig (Zwei-Läufe-Regel), je 16 Threads.
Was gemessen ist, steht als Zahl. Wo kein v12/v13-Punkt dieselbe Art hat, ist der Wert ein Schätzwert und so markiert.

## Stadtbach (B1 bis B5)

| Teil | Punkt | Vorlage (gemessen) | Rechenzeit h | +30 % h |
|---|---|---|---|---|
| B1 | HK0 WP0-T0 | SB-HK0-WP0-T0-none 5,0 | 5,0 | 6,5 |
| B1 | HK0 WP8-T0 | SB-HK0-WP8-T0-none 5,2 | 5,2 | 6,8 |
| B1 | HK2 WP0-T0 | SB-HK2-WP0-T0-none 4,4 | 4,4 | 5,7 |
| B1 | HK2 WP8-T0 | SB-HK2-WP8-T0-none 4,4 | 4,4 | 5,7 |
| B2 | HK2 WP8-T146-hub | SB-HK2-WP8-T146-hub-cap42 12,1 (v12 ohne feste Anbindung: 2,0) | 12,1 | 15,7 |
| B2 | HK2 WP8-T146-source | SB-HK2-WP8-T146-source 4,4 | 4,4 | 5,7 |
| B2 | HK2 WP0-T146-hub | SB-HK2-WP0-T146-hub 2,3 (Schätzwert, mit Anbindung eher 4,4) | 4,4 | 5,7 |
| B3 | HK0 WP8-T146-hub | SB-HK0-WP8-T146-hub 22,8 | 22,8 | 29,6 |
| B3 | HK0 WP8-T146-source | SB-HK0-WP8-T146-source 18,1 | 18,1 | 23,5 |
| B3 | HK0 WP0-T146-hub | SB-HK0-WP0-T146-hub 4,4 | 4,4 | 5,7 |
| B4 | RL40 WP0-T0 | SB-HK2RL40-WP0-T0-none 4,7 | 4,7 | 6,1 |
| B4 | RL40 WP8-T0 | SB-HK2RL40-WP8-T0-none 4,7 | 4,7 | 6,1 |
| B4 | RL35 WP0-T0 | SB-HK2RL35-WP0-T0-none 4,7 | 4,7 | 6,1 |
| B4 | RL35 WP8-T0 | SB-HK2RL35-WP8-T0-none 4,9 | 4,9 | 6,4 |
| B5 | RL35 WP8-T146 am besseren Standort aus B2 | SB-HK2RL35-WP8-T146-source 20,1 (Standort erst nach B2 bekannt; Hub-Vorlage 12 bis 23) | 20,1 | 26,1 |
| | **Summe Stadtbach** | | **124,3** | **161,4** |

## Memmingen (B6, erst nach der Freigabe A6)

10 Punkte wie in Stufe 1: je HK0 und HK2 WP0-T0, WP1-T0, WP0-T14-hub, WP1-T14-hub, WP1-T14-source.

| Punkt | Vorlage (gemessen) | Rechenzeit h | +30 % h |
|---|---|---|---|
| WP0-T0 (HK0 / HK2) | 0,8 / 0,8 | 1,6 | 2,1 |
| WP1-T0 | 5,1 / 5,1 | 10,2 | 13,3 |
| WP0-T14-hub | 4,4 / 4,7 | 9,1 | 11,8 |
| WP1-T14-hub | 5,1 / 5,1 | 10,2 | 13,3 |
| WP1-T14-source | 6,2 / 6,1 | 12,3 | 16,0 |
| **Summe Memmingen** | | **43,4** | **56,4** |

Der Auftrag nennt „MM ≈ 2,5 h“ als Richtwert. Die gemessenen Punkte brauchten im Mittel 4,3 h (0,8 bis 6,2 h). Ich rechne mit den gemessenen Werten.

## Gesamt und Dauer

| | Rechenzeit h | mit 30 % h | Wanduhr bei zwei Läufen gleichzeitig |
|---|---|---|---|
| Stadtbach | 124 | 161 | etwa 81 h (3,4 Tage), im besten Fall gleichmäßig verteilt |
| Memmingen | 43 | 56 | etwa 28 h (1,2 Tage) |
| zusammen | 168 | 218 | etwa 109 h (4,5 Tage) |

Einschränkungen:
- Die Reihenfolge ist fest (B1, B2, B3, B4, B5). B5 braucht das Ergebnis aus B2 für den Standort und ist mit etwa 26 h (mit Zuschlag) der letzte lange Lauf. Die Untergrenze der Wanduhr ist deshalb nicht die halbe Summe, sondern B2 (Ende) + B5.
- Die längsten Punkte sind B3 (HK0 Hub 29,6 h und Quelle 23,5 h mit Zuschlag). Sie sollten parallel laufen, nicht nacheinander.
- Die Punkte mit fester Anbindung 50 MW sind neu gerechnete Modelle. Die Vorlagen hatten andere Anbindungen (146 MW, 94,86 MW, 25 MW, 42 MW). Die Zeiten der Vorlagen sind eine Näherung, im Einzelfall können sie um das Mehrfache abweichen (v12 Hub HK2: 2,0 h, v13 Hub HK2 mit fester Anbindung 12,1 h).
- Lizenz und Platte können Läufe verzögern (v12/v13: Lizenzablauf, volle Platte). Das ist in den 30 % nicht abgedeckt.
- Die Zwei-Läufe-Regel und die 50-%-Grenze für CPU und Arbeitsspeicher erlauben keine weiteren parallelen Läufe.
