# Stadtbach gegen Memmingen: Speicherwert je MWh Kapazität (v15, Teil D)

Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver). Beide Netze: Variante (ii), Referenz = gleiches Design ohne Speicher. Stadtbach: 146 MWh, Anschluss 50 MW (C-Rate 0,34 1/h); Memmingen: 14 MWh, Anschluss 4,8 MW (C-Rate 0,34 1/h). Wärmepumpe: Stadtbach 8 MW mit Abwärmequelle (`wrg_unit_unconfirmed = yes`), Memmingen 1 MW Luft-Wasser (`air_source`). **Die Netze unterscheiden sich in Wärmebedarf, Erzeugern, Heizkurven, Eingangsdaten, Wärmepumpenart und Methode (Weg AB / Weg A);** der Vergleich zeigt Größenordnungen je MWh, keine Ursachen.

| HK | Standort | Wärmepumpe | S_T SB [k€/a] | S_T MM [k€/a] | **S_T/E SB [€/(MWh·a)]** | **S_T/E MM [€/(MWh·a)]** | B/E SB | B/E MM | A_tank/E SB | A_tank/E MM | A_conn/E SB | A_conn/E MM | genutzte Spitze/E SB [1/h] | MM | S_T / TAC_ref SB [%] | MM [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | ohne Wärmepumpe (WP0) | [134; 196] | ausstehend | **[919; 1,344]** | **ausstehend** | [2,388; 2,812] | ausstehend | 792 | ausstehend | 677 | ausstehend | 0.34 | ausstehend | [0.58; 0.85] | ausstehend |
| HK0 | Hub | mit Wärmepumpe (SB 8 MW / MM 1 MW) | [72; 155] | ausstehend | **[490; 1,065]** | **ausstehend** | [1,959; 2,533] | ausstehend | 792 | ausstehend | 677 | ausstehend | 0.34 | ausstehend | [0.31; 0.68] | ausstehend |
| HK0 | Quelle | ohne Wärmepumpe (WP0) | [-186; -142] | ausstehend | **[-1,271; -971]** | **ausstehend** | [-150; 150] | ausstehend | 792 | ausstehend | 329 | ausstehend | 0.17 | ausstehend | [-0.80; -0.61] | ausstehend |
| HK0 | Quelle | mit Wärmepumpe (SB 8 MW / MM 1 MW) | [-15; 16] | ausstehend | **[-104; 108]** | **ausstehend** | [1,017; 1,229] | ausstehend | 792 | ausstehend | 329 | ausstehend | 0.17 | ausstehend | [-0.07; 0.07] | ausstehend |
| HK2 | Hub | ohne Wärmepumpe (WP0) | [340; 382] | ausstehend | **[2,329; 2,619]** | **ausstehend** | [3,575; 3,866] | ausstehend | 570 | ausstehend | 677 | ausstehend | 0.34 | ausstehend | [1.38; 1.56] | ausstehend |
| HK2 | Hub | mit Wärmepumpe (SB 8 MW / MM 1 MW) | [246; 290] | ausstehend | **[1,682; 1,986]** | **ausstehend** | [2,928; 3,233] | ausstehend | 570 | ausstehend | 677 | ausstehend | 0.34 | ausstehend | [1.03; 1.22] | ausstehend |
| HK2 | Quelle | ohne Wärmepumpe (WP0) | [-188; -109] | ausstehend | **[-1,287; -748]** | **ausstehend** | [-270; 270] | ausstehend | 570 | ausstehend | 448 | ausstehend | 0.23 | ausstehend | [-0.76; -0.44] | ausstehend |
| HK2 | Quelle | mit Wärmepumpe (SB 8 MW / MM 1 MW) | [-42; 8] | ausstehend | **[-289; 51]** | **ausstehend** | [729; 1,069] | ausstehend | 570 | ausstehend | 448 | ausstehend | 0.23 | ausstehend | [-0.18; 0.03] | ausstehend |
