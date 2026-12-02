# HK2-RL: Vorab-Auswertung (nur Lesen/Rechnen, kein Solver)

Erzeugt von `scripts/paper_2/v12/hk2rl_preanalysis.py` aus den fertigen Stufe-1c-Läufen. Vorlauf = HK2-Heizkurve (identisch für alle Rücklaufstufen), Boden T_VL ≥ T_RL + 15 K unverändert.

| Größe | HK0 (Messung 2025) | HK2 (RL 45) | HK2-RL40 | HK2-RL35 |
|---|---|---|---|---|
| Rücklauf [°C] | Ø 61.5 (min 35.4, max 72.5) | 45 konstant | 40 konstant | 35 konstant |
| Vorlauf Ø / min [°C] | 99.9 / 87.4 | 70.2 / 60.0 | 70.2 / 60.0 | 70.2 / 60.0 |
| Spreizung Ø / min / max [K] | 38.3 / 20.0 / 64.5 | 25.2 / 15.0 / 51.4 | 30.2 / 20.0 / 56.4 | 35.2 / 25.0 / 61.4 |
| Boden T_VL ≥ T_RL + 15 K erfüllt | – | ja | ja | ja |
| Stunden ≥ 99 % m_max, jede Einspeiseleitung (ava / bmhkw / gtost) | – | 3186 / 3024 / 168 | 0 / 0 / 0 | 0 / 0 / 0 |
| Stunden ≥ 99 %, mindestens eine / alle drei | – | 4608 / 12 | 0 / 0 | 0 / 0 |
| direkte Entladung erlaubt [h] (T_VL ≤ 92 °C) | 413 | 8718 | 8718 | 8718 |
| Entladestunden des HK2-Speicherlaufs (Quelle, WP8) | – | 2003 | nach dem Lauf | nach dem Lauf |
| ΔT_TES [K] | 27,47 | 44.00 | 49.00 | 54.00 |
| Anbindungsgrenze ΔT-skaliert [MW] | 94,86 | 151.95 | 169.21 | 186.48 |
| wirksame Grenze min(P/E·E = 146, Leitung) [MW] | 94,86 | 146.00 | 146.00 | 146.00 |
| Tankvolumen für 146 MWh [m³] | 5 530 | 3 452 | 3 100 | 2 813 |

Einspeiseleitungen bei RL 40/35: statische Rechnung mit der Wärme des HK2-Laufs (m' = Q / (c_p (T_ein − T_RL))); die Optimierung kann bei tieferem Rücklauf mehr Wärme durch die Leitungen schieben, die Zahl ist daher eine Untergrenze der Entlastung, nicht die Sättigungsstundenzahl eines neu gelösten Laufs.

