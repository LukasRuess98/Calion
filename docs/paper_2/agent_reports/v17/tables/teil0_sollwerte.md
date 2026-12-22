# v17 Teil 0.2: kleinster und größter neuer Punkt je Netz und Stufe (gebaut, nicht gelöst)

| Punkt | E [MWh] | ΔT_TES [K] | V [m³] | V Soll | Abw. [%] | Behälter | Höhe [m] | CAPEX [€] | €/m³ | A_tank [k€/a] | A_tank Soll | Abw. [%] | Schranke [MW] | p_coupling | Leiter | Standverlust [kW] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MM-HK0-WP0-T2.7-hub | 2.7 | 25.4 | 110.6 | 110.6 | -0.01 | 1 | 6.8 | 106 794 | 966 | 7.5 | 7.5 | -0.25 | 4.8 | nein | nein | 2.05 |
| MM-HK0-WP0-T26.8-hub | 26.8 | 25.4 | 1 097.7 | 1 098.0 | -0.02 | 1 | 14.7 | 532 461 | 485 | 37.3 | 37.3 | -0.00 | 4.8 | nein | nein | 9.47 |
| MM-HK2-WP0-T2.7-hub | 2.7 | 38.0 | 73.9 | 73.9 | 0.03 | 1 | 6.0 | 80 553 | 1 090 | 5.6 | 5.6 | 0.77 | 4.8 | nein | nein | 1.57 |
| MM-HK2-WP0-T26.8-hub | 26.8 | 38.0 | 733.7 | 733.7 | 0.01 | 1 | 12.8 | 401 627 | 547 | 28.1 | 28.1 | 0.12 | 4.8 | nein | nein | 7.24 |
| SB-HK2-WP0-T73-hub | 73.0 | 44.0 | 1 726.1 | 1 726.0 | 0.01 | 1 | 17.0 | 730 948 | 423 | 51.2 | 51.2 | 0.01 | 50.0 | nein | nein | 12.81 |
| SB-HK2-WP0-T585-hub | 585.0 | 44.0 | 13 832.5 | 13 832.0 | 0.00 | 1 | 34.1 | 3 137 398 | 227 | 219.8 | 219.8 | -0.01 | 50.0 | nein | nein | 51.28 |
| SB-HK0-WP0-T73-hub | 73.0 | 27.5 | 2 764.8 | 2 765.0 | -0.01 | 1 | 19.9 | 1 016 488 | 368 | 71.2 | 71.2 | 0.01 | 50.0 | nein | nein | 17.19 |
| SB-HK0-WP0-T585-hub | 585.0 | 27.5 | 22 156.1 | 22 156.0 | 0.00 | 1 | 39.9 | 4 363 003 | 197 | 305.6 | 305.6 | 0.01 | 50.0 | nein | nein | 68.85 |
| SB-HK2RL35-WP0-T292-hub | 292.0 | 54.0 | 5 625.8 | 5 626.0 | -0.00 | 1 | 25.3 | 1 671 359 | 297 | 117.1 | 117.1 | -0.02 | 50.0 | nein | nein | 28.15 |
| SB-HK2RL35-WP0-T585-hub | 585.0 | 54.0 | 11 270.9 | 11 271.0 | -0.00 | 1 | 31.8 | 2 718 385 | 241 | 190.4 | 190.4 | 0.01 | 50.0 | nein | nein | 44.74 |

V und A_tank gegen die Sollwerte des Auftrags (V = V_Basis · E/E_Basis). A_tank = CAPEX roh × 0,07005 (ANF 5 %, 30 a, plus 0,5 % Betrieb). Die Leistungsschranke steht in den Zeilen `qc_lim`, `qd_lim`, `shared_port` aller 8.760 Stunden.
