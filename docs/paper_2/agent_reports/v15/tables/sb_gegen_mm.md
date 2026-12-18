# Stadtbach gegen Memmingen: Speicherwert je MWh Kapazität (v15, Teil D)

Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver). Beide Netze: Variante (ii), Referenz = gleiches Design ohne Speicher. Stadtbach: 146 MWh, Anschluss 50 MW (C-Rate 0,34 1/h); Memmingen: 14 MWh, Anschluss 4,8 MW (C-Rate 0,34 1/h). Wärmepumpe: Stadtbach 8 MW mit Abwärmequelle (`wrg_unit_unconfirmed = confirmed`), Memmingen 1 MW Luft-Wasser (`air_source`). **Die Netze unterscheiden sich in Wärmebedarf, Erzeugern, Heizkurven, Eingangsdaten, Wärmepumpenart und Methode (Weg AB / Weg A);** der Vergleich zeigt Größenordnungen je MWh, keine Ursachen.

| HK | Standort | Wärmepumpe | S_T SB [k€/a] | S_T MM [k€/a] | **S_T/E SB [€/(MWh·a)]** | **S_T/E MM [€/(MWh·a)]** | B/E SB | B/E MM | A_tank/E SB | A_tank/E MM | A_conn/E SB | A_conn/E MM | genutzte Spitze/E SB [1/h] | MM | S_T / TAC_ref SB [%] | MM [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | ohne Wärmepumpe (WP0) | [134; 196] | [7; 9] | **[919; 1,344]** | **[502; 609]** | [2,388; 2,812] | [2,631; 2,738] | 792 | 1,691 | 677 | 438 | 0.34 | 0.22 | [0.58; 0.85] | [1.37; 1.67] |
| HK0 | Hub | mit Wärmepumpe (SB 8 MW / MM 1 MW) | [72; 155] | [4; 9] | **[490; 1,065]** | **[299; 650]** | [1,959; 2,533] | [2,392; 2,743] | 792 | 1,691 | 677 | 401 | 0.34 | 0.20 | [0.31; 0.68] | [0.67; 1.47] |
| HK0 | Quelle | ohne Wärmepumpe (WP0) | [-186; -142] | [-26; -25] | **[-1,271; -971]** | **[-1,856; -1,807]** | [-150; 150] | [-24; 24] | 792 | 1,691 | 329 | 141 | 0.17 | 0.07 | [-0.80; -0.61] | [-5.07; -4.94] |
| HK0 | Quelle | mit Wärmepumpe (SB 8 MW / MM 1 MW) | [-15; 16] | [-24; -11] | **[-104; 108]** | **[-1,700; -761]** | [1,017; 1,229] | [132; 1,071] | 792 | 1,691 | 329 | 141 | 0.17 | 0.07 | [-0.07; 0.07] | [-3.82; -1.72] |
| HK2 | Hub | ohne Wärmepumpe (WP0) | [340; 382] | [11; 12] | **[2,329; 2,619]** | **[760; 828]** | [3,575; 3,866] | [2,474; 2,542] | 570 | 1,276 | 677 | 439 | 0.34 | 0.22 | [1.38; 1.56] | [2.15; 2.34] |
| HK2 | Hub | mit Wärmepumpe (SB 8 MW / MM 1 MW) | [246; 290] | [6; 12] | **[1,682; 1,986]** | **[422; 836]** | [2,928; 3,233] | [2,132; 2,547] | 570 | 1,276 | 677 | 435 | 0.34 | 0.22 | [1.03; 1.22] | [0.98; 1.95] |
| HK2 | Quelle | ohne Wärmepumpe (WP0) | [-188; -109] | [-20; -19] | **[-1,287; -748]** | **[-1,418; -1,383]** | [-270; 270] | [-17; 17] | 570 | 1,276 | 448 | 125 | 0.23 | 0.06 | [-0.76; -0.44] | [-4.02; -3.92] |
| HK2 | Quelle | mit Wärmepumpe (SB 8 MW / MM 1 MW) | [-42; 8] | [-24; -4] | **[-289; 51]** | **[-1,741; -260]** | [729; 1,069] | [-340; 1,140] | 570 | 1,276 | 448 | 125 | 0.23 | 0.06 | [-0.18; 0.03] | [-4.02; -0.61] |
