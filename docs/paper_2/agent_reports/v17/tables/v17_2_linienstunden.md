# v17.2 Punkt 3: Stunden mit Einspeiseleitung bei >= 99 % des Massenstromlimits und Netzverluste, Läufe von Teil B

| Paar | run | Status | WI_h_ab_99pct | WI_max_Auslastung_pct | BCHP_h_ab_99pct | BCHP_max_Auslastung_pct | GT_h_ab_99pct | GT_max_Auslastung_pct | irgendeine_Leitung_h | Netzverluste_GWh_a | Verbraucherwaerme_GWh_a |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 measured, no store | SB-HK0-WP0-T0-none | ok | 0 | 98.16 | 305 | 100.00 | 9 | 100.00 | 314 | 19.67 | 640.35 |
| B1 measured, no store | SB-HK0-WP0-T0-none-FL | ok | 0 | 39.32 | 0 | 53.32 | 0 | 43.00 | 0 | 19.67 | 640.35 |
| B2 lowered supply, no store | SB-HK2-WP0-T0-none | imprecise | 3146 | 100.00 | 3056 | 100.00 | 169 | 100.00 | 4554 | 13.24 | 640.35 |
| B2 lowered supply, no store | SB-HK2-WP0-T0-none-FL | imprecise | 0 | 68.10 | 0 | 71.09 | 0 | 86.75 | 0 | 13.24 | 640.35 |
| B4 lowered supply, HP 8 MW, no store | SB-HK2-WP8-T0-none | imprecise | 3217 | 100.00 | 2913 | 100.00 | 169 | 100.00 | 4586 | 13.24 | 640.35 |
| B4 lowered supply, HP 8 MW, no store | SB-HK2-WP8-T0-none-FL | imprecise | 0 | 68.10 | 0 | 71.09 | 0 | 86.75 | 0 | 13.24 | 640.35 |
| B5 lowered supply, hub 146 MWh | SB-HK2-WP0-T146-hub | ok | 3803 | 100.00 | 3364 | 100.00 | 173 | 100.00 | 4987 | 13.24 | 640.35 |
| B5 lowered supply, hub 146 MWh | SB-HK2-WP0-T146-hub-FL | ok | 0 | 68.10 | 0 | 71.09 | 0 | 86.75 | 0 | 13.24 | 640.35 |

Limit = m_dot_max_kg_s der jeweiligen Leitung im Lauf (in den -FL-Läufen mit Faktor 2,5 geweitet). Eine Leitung mit >= 50 h in B2 wird gemeldet (Entscheidung über 2,73).
