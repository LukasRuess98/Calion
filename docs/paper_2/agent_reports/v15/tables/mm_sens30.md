# Memmingen: ±30 %-Empfindlichkeit der profilgefüllten Verbraucher (V_22, V_15) — Speicherwert am Hub

Erzeugt von `scripts/paper_2/v15_sens_eval.py` (ohne Solver) aus `runs_v14.csv`. Hub, ohne Wärmepumpe (WP0), 14 MWh, Anschluss 4,8 MW, Weg A. In den Varianten sind nur die **profilgefüllten Stunden** von V_22 und V_15 (zusammen 1,96 GWh) mit 1,3 bzw. 0,7 skaliert, alles andere ist gleich; die Jahreswärme wird 12,33 bzw. 11,15 GWh (Basis 11,74 GWh, ±5,0 %). Je Variante sind das Referenzdesign ohne Speicher (WP0-T0) und der Speicherpunkt (WP0-T14-hub) neu gerechnet; S_T = TAC_ref − TAC_T mit denselben Formeln wie die Endtabelle (Variante ii, zertifizierte Schranken, k€/a).

## S1  Speicherwert am Hub je Variante

| HK | Variante | Jahreswärme der Last [GWh] | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | Tank A_tank | Anschluss A_conn | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | genutzte Spitze [MW] | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Basis | 11,742 | [511,9; 512,2] | **[7,0; 8,5]** | Speicher lohnt | [36,8; 38,3] | 23,7 | 6,1 | [119,9; 124,8] | 307 | 21,9 | 3,10 | ja |
| HK0 | +30 % | 12,331 | [540,9; 541,6] | **[15,9; 17,6]** | Speicher lohnt | [45,6; 47,3] | 23,7 | 6,0 | [118,5; 123,1] | 384 | 27,5 | 3,05 | ja |
| HK0 | −30 % | 11,152 | [483,6; 484,0] | **[-2,1; -1,4]** | Speicher lohnt nicht | [27,7; 28,3] | 23,7 | 6,1 | [128,7; 131,5] | 215 | 15,4 | 3,06 |  |
| HK2 | Basis | 11,742 | [494,1; 494,4] | **[10,6; 11,6]** | Speicher lohnt | [34,6; 35,6] | 17,9 | 6,1 | [125,7; 129,1] | 276 | 19,7 | 3,11 |  |
| HK2 | +30 % | 12,331 | [523,0; 523,3] | **[19,7; 20,9]** | Speicher lohnt | [43,6; 44,9] | 17,9 | 6,1 | [120,2; 123,6] | 363 | 25,9 | 3,09 |  |
| HK2 | −30 % | 11,152 | [466,7; 467,0] | **[1,5; 2,2]** | Speicher lohnt | [25,6; 26,2] | 17,9 | 6,2 | [133,5; 136,8] | 192 | 13,7 | 3,13 |  |

## S2  Verschiebung gegen die Basis (S_T Variante − S_T Basis, k€/a)

Die Differenz zweier unabhängig gerechneter Intervalle ist [lo − hi; hi − lo]; „aufgelöst“ heißt: 0 liegt nicht im Intervall.

| HK | Variante | Jahreswärme gegen Basis [%] | ΔS_T [k€/a] | aufgelöst | Urteil bleibt wie Basis |
|---|---|---|---|---|---|
| HK0 | +30 % | 5,0 | [7,3; 10,6] | ja | ja |
| HK0 | −30 % | -5,0 | [-10,6; -8,5] | ja | NEIN |
| HK2 | +30 % | 5,0 | [8,1; 10,3] | ja | ja |
| HK2 | −30 % | -5,0 | [-10,1; -8,5] | ja | ja |
