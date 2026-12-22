# v17 D1: Größenreihe je Netz und Stufe (Variante ii, Intervalle zertifiziert)

| Netz | Stufe | E_MWh | V_m3 | dT_TES_K | Stunden_mittlere_Last | B_lo_kEUR | B_hi_kEUR | A_tank_kEUR | A_conn_kEUR | S_T_lo_kEUR | S_T_hi_kEUR | S_T_aufgeloest | Break_even_lo_EUR_m3 | Break_even_hi_EUR_m3 | Tankpreis_EUR_m3 | Zyklen_a | genutzte_Spitze_MW | Anschluss_MW | E_zu_P_h | h_am_Limit | h_SOC_100 | h_SOC_5 | leistungsbegrenzt | Status | Breite_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DHN-B | measured | 14.00 | 573.44 | 25.40 | 10.44 | 36.83 | 38.33 | 23.68 | 6.13 | 7.03 | 8.52 | ja | 764.29 | 801.59 | 589.38 | 21.94 | 3.10 | 4.80 | 2.92 | 0 | 18 | 14 | Basispunkt | imprecise | 0.23 |
| DHN-B | lowered supply | 14.00 | 383.30 | 38.00 | 10.44 | 34.64 | 35.58 | 17.86 | 6.14 | 10.64 | 11.59 | ja | 1 061.30 | 1 096.55 | 665.09 | 19.69 | 3.11 | 4.80 | 2.92 | 0 | 29 | 18 | Basispunkt | ok | 0.14 |
| DHN-A | lowered supply | 146.00 | 3 452.20 | 44.00 | 2.00 | 521.94 | 564.38 | 83.18 | 98.77 | 339.98 | 382.43 | ja | 1 749.83 | 1 925.34 | 343.96 | 241.55 | 50.00 | 50.00 | 2.92 | 498 | 395 | 360 | Basispunkt | ok | 0.01 |
| DHN-A | measured | 146.00 | 5 529.56 | 27.47 | 2.00 | 348.63 | 410.61 | 115.68 | 98.77 | 134.18 | 196.16 | ja | 645.04 | 805.04 | 298.63 | 175.31 | 50.00 | 50.00 | 2.92 | 363 | 307 | 286 | Basispunkt | imprecise | 0.17 |
| DHN-A | lowered supply, 35 °C return | 146.00 | 2 812.91 | 54.00 | 2.00 | 396.56 | 435.47 | 72.07 | 98.77 | 225.72 | 264.62 | ja | 1 511.25 | 1 708.69 | 365.76 | 201.85 | 50.00 | 50.00 | 2.92 | 442 | 335 | 325 | Basispunkt | ok | 0.05 |

B = Betriebswert, S_T = B − A_tank − A_conn. „leistungsbegrenzt“: Stunden am Anschlusslimit über denen des Basispunkts.
