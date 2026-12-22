# v17 Teil 0.5: Laufzeitschätzung (effektive Rechenzeit `compute_eff_s`)

Verfahren wie `v14/tables/laufzeitschaetzung.md`: Vorlage = fertiger Punkt gleicher Modellstruktur und Startart; niedrig/Plan/hoch = kleinste / gleiche Stufe / größte Vorlage der Struktur. Zwei Spuren.

| Punkt | Gruppe | Vorlage | niedrig h | Plan h | hoch h |
|---|---|---|---|---|---|
| SB-HK0-WP0-T0-none-FL | B | SB-HK0-WP0-T0-none | 4.7 | 4.9 | 4.9 |
| SB-HK2-WP0-T0-none-FL | B | SB-HK2-WP0-T0-none | 4.7 | 4.8 | 4.9 |
| SB-HK2-WP0-T146-hub-FL | B5 | SB-HK2-WP0-T146-hub | 7.3 | 7.3 | 17.3 |
| SB-HK2-WP8-T0-none-FL | B | SB-HK2-WP8-T0-none | 4.7 | 4.7 | 4.9 |
| MM-HK0-WP0-T2.7-hub | A1 DHN-B | MM-HK0-WP0-T14-hub | 2.4 | 2.4 | 2.4 |
| MM-HK0-WP0-T26.8-hub | A1 DHN-B | MM-HK0-WP0-T14-hub | 2.4 | 2.4 | 2.4 |
| MM-HK0-WP0-T5.4-hub | A1 DHN-B | MM-HK0-WP0-T14-hub | 2.4 | 2.4 | 2.4 |
| MM-HK2-WP0-T2.7-hub | A1 DHN-B | MM-HK2-WP0-T14-hub | 2.4 | 2.4 | 2.4 |
| MM-HK2-WP0-T26.8-hub | A1 DHN-B | MM-HK2-WP0-T14-hub | 2.4 | 2.4 | 2.4 |
| MM-HK2-WP0-T5.4-hub | A1 DHN-B | MM-HK2-WP0-T14-hub | 2.4 | 2.4 | 2.4 |
| SB-HK2-WP0-T292-hub | A1 DHN-A HK2 | SB-HK2-WP0-T146-hub | 7.3 | 7.3 | 17.3 |
| SB-HK2-WP0-T585-hub | A1 DHN-A HK2 | SB-HK2-WP0-T146-hub | 7.3 | 7.3 | 17.3 |
| SB-HK2-WP0-T585-hub-100MW | A2 | SB-HK2-WP0-T146-hub | 7.3 | 7.3 | 17.3 |
| SB-HK2-WP0-T73-hub | A1 DHN-A HK2 | SB-HK2-WP0-T146-hub | 7.3 | 7.3 | 17.3 |
| SB-HK2-WP0-T73-hub-25MW | A2 | SB-HK2-WP0-T146-hub | 7.3 | 7.3 | 17.3 |
| SB-HK0-WP0-T292-hub | A1 DHN-A HK0 | SB-HK0-WP0-T146-hub | 7.3 | 17.3 | 17.3 |
| SB-HK0-WP0-T585-hub | A1 DHN-A HK0 | SB-HK0-WP0-T146-hub | 7.3 | 17.3 | 17.3 |
| SB-HK0-WP0-T73-hub | A1 DHN-A HK0 | SB-HK0-WP0-T146-hub | 7.3 | 17.3 | 17.3 |
| SB-HK2-WP8-T292-hub | A3 | SB-HK2-WP8-T146-hub | 8.6 | 8.6 | 8.6 |
| SB-HK2RL35-WP0-T292-hub | A1 DHN-A HK2RL35 | SB-HK2RL35-WP0-T146-hub | 7.3 | 11.7 | 17.3 |
| SB-HK2RL35-WP0-T585-hub | A1 DHN-A HK2RL35 | SB-HK2RL35-WP0-T146-hub | 7.3 | 11.7 | 17.3 |

| Fall | Summe seriell h | zwei Spuren, fertig nach h (Tage) | mit 30 % Zuschlag h (Tage) | ohne die 8-h/20-h-Punkte (adaptive Regel) h (Tage, +30 %) |
|---|---|---|---|---|
| niedrig | 117 | 62 (2.6) | 80 (3.3) | 60 (2.5) |
| Plan | 157 | 80 (3.3) | 104 (4.3) | 75 (3.1) |
| hoch | 228 | 117 (4.9) | 153 (6.4) | 115 (4.8) |

Ablauf im Plan-Fall (Stunden nach Start, ohne Zuschlag):

| Spur | Punkt | Start h | Ende h |
|---|---|---|---|
| A | SB-HK2-WP0-T146-hub-FL | 0.0 | 7.3 |
| B | MM-HK0-WP0-T5.4-hub | 0.0 | 2.4 |
| B | MM-HK0-WP0-T2.7-hub | 2.4 | 4.8 |
| B | MM-HK0-WP0-T26.8-hub | 4.8 | 7.2 |
| B | MM-HK2-WP0-T5.4-hub | 7.2 | 9.6 |
| A | SB-HK0-WP0-T0-none-FL | 7.3 | 12.2 |
| B | MM-HK2-WP0-T2.7-hub | 9.6 | 12.0 |
| B | MM-HK2-WP0-T26.8-hub | 12.0 | 14.4 |
| A | SB-HK2-WP0-T0-none-FL | 12.2 | 17.0 |
| B | SB-HK2-WP8-T0-none-FL | 14.4 | 19.1 |
| A | SB-HK2-WP0-T292-hub | 17.0 | 24.3 |
| B | SB-HK2-WP0-T73-hub | 19.1 | 26.4 |
| A | SB-HK2-WP0-T585-hub | 24.3 | 31.6 |
| B | SB-HK2-WP0-T585-hub-100MW | 26.4 | 33.7 |
| A | SB-HK2-WP0-T73-hub-25MW | 31.6 | 38.8 |
| B | SB-HK0-WP0-T292-hub | 33.7 | 51.0 |
| A | SB-HK0-WP0-T73-hub | 38.8 | 56.2 |
| B | SB-HK0-WP0-T585-hub | 51.0 | 68.3 |
| A | SB-HK2RL35-WP0-T292-hub | 56.2 | 67.9 |
| A | SB-HK2RL35-WP0-T585-hub | 67.9 | 79.6 |
| B | SB-HK2-WP8-T292-hub | 68.3 | 76.9 |
