# Sensitivität η_strat (ohne Solver): Speicherwert und Break-even-Tankpreis

η_strat = nutzbarer Anteil von ρ·c_p·V·ΔT (Modellwert 0,85). Die nutzbare Energie ist fest (146 MWh bzw. 14 MWh), η ändert das **Volumen** V = E/(η·ρ·c_p·ΔT/3,6·10⁶) und damit den Tankpreis auf der degressiven Kurve. Betriebseinsparung B und Anbindung (genutzte Spitze, 28,2 k€/MW) bleiben die der gelösten Läufe. Variante (ii), k€/a bzw. €/m³; Intervalle aus den zertifizierten Schranken. **η = 0,90 ist der einzige dokumentierte Anker** (DEA-Katalog, Kap. 141, S. 57: „in practice, only approximately 90 % of the storage capacity can be used“); 0,85 steht dort nicht und gilt als Annahme.

**Nebenwirkung auf den Betrieb (nicht eingerechnet):** die Standverluste des Oberflächenmodells wachsen mit V^(2/3), ein kleineres η (größeres V) erhöht sie leicht. Die Tabelle nennt die Verluständerung gegenüber dem gerechneten η = 0,85 in MWh/a und eine Obergrenze ihres Wertes bei 100 €/MWh (Annahme, kein Modellparameter).


**Volumen V [m³] / Tankpreis [€/m³]**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | 650 / 568 | 573 / 589 | 542 / 600 | 513 / 609 |
| MM-HK0-WP1-T14-hub | 650 / 568 | 573 / 589 | 542 / 600 | 513 / 609 |
| MM-HK0-WP1-T14-source | 650 / 568 | 573 / 589 | 542 / 600 | 513 / 609 |
| MM-HK2-WP0-T14-hub | 434 / 641 | 383 / 665 | 362 / 677 | 343 / 688 |
| MM-HK2-WP1-T14-hub | 434 / 641 | 383 / 665 | 362 / 677 | 343 / 688 |
| MM-HK2-WP1-T14-source | 434 / 641 | 383 / 665 | 362 / 677 | 343 / 688 |
| SB-HK0-WP8-T146-source | 6,267 / 288 | 5,530 / 299 | 5,222 / 304 | 4,948 / 309 |
| SB-HK2-WP0-T146-hub | 3,912 / 331 | 3,452 / 344 | 3,260 / 350 | 3,089 / 356 |
| SB-HK2-WP8-T146-hub | 3,912 / 331 | 3,452 / 344 | 3,260 / 350 | 3,089 / 356 |
| SB-HK2-WP8-T146-source | 3,912 / 331 | 3,452 / 344 | 3,260 / 350 | 3,089 / 356 |

**Speicherwert S_T (ii) [k€/a]**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | [-21.0; -20.6] | [-18.9; -18.5] | [-17.9; -17.5] | [-17.1; -16.7] |
| MM-HK0-WP1-T14-hub | [-29.6; -28.2] | [-27.4; -26.0] | [-26.5; -25.1] | [-25.7; -24.2] |
| MM-HK0-WP1-T14-source | [-23.3; -21.9] | [-21.1; -19.7] | [-20.2; -18.8] | [-19.3; -17.9] |
| MM-HK2-WP0-T14-hub | [-16.8; -16.4] | [-15.2; -14.8] | [-14.5; -14.1] | [-13.9; -13.4] |
| MM-HK2-WP1-T14-hub | [-23.5; -21.8] | [-21.8; -20.2] | [-21.1; -19.5] | [-20.5; -18.8] |
| MM-HK2-WP1-T14-source | [-17.3; -16.1] | [-15.6; -14.5] | [-14.9; -13.8] | [-14.3; -13.1] |
| SB-HK0-WP8-T146-source | [143.7; 176.3] | [154.3; 186.9] | [158.8; 191.5] | [162.9; 195.6] |
| SB-HK2-WP0-T146-hub | [166.6; 205.3] | [174.3; 212.9] | [177.5; 216.2] | [180.5; 219.2] |
| SB-HK2-WP8-T146-hub | [78.4; 122.9] | [86.0; 130.5] | [89.2; 133.8] | [92.2; 136.7] |
| SB-HK2-WP8-T146-source | [161.8; 216.0] | [169.4; 223.6] | [172.7; 226.9] | [175.6; 229.9] |

**Break-even Tankpreis [€/m³] (S_T = 0; negativ = auch ein kostenloser Tank trägt den Speicher nicht, B < Anbindungsannuität)**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | [105; 115] | [119; 130] | [126; 138] | [133; 145] |
| MM-HK0-WP1-T14-hub | [-83; -51] (< 0) | [-94; -58] (< 0) | [-99; -61] (< 0) | [-105; -65] (< 0) |
| MM-HK0-WP1-T14-source | [57; 87] | [65; 99] | [68; 105] | [72; 111] |
| MM-HK2-WP0-T14-hub | [87; 101] | [99; 114] | [105; 121] | [111; 128] |
| MM-HK2-WP1-T14-hub | [-130; -76] (< 0) | [-148; -86] (< 0) | [-157; -91] (< 0) | [-165; -96] (< 0) |
| MM-HK2-WP1-T14-source | [73; 111] | [82; 126] | [87; 133] | [92; 141] |
| SB-HK0-WP8-T146-source | [615; 689] | [697; 781] | [738; 827] | [779; 873] |
| SB-HK2-WP0-T146-hub | [939; 1,080] | [1,065; 1,225] | [1,127; 1,297] | [1,190; 1,369] |
| SB-HK2-WP8-T146-hub | [617; 780] | [699; 884] | [741; 936] | [782; 988] |
| SB-HK2-WP8-T146-source | [922; 1,119] | [1,044; 1,269] | [1,106; 1,343] | [1,167; 1,418] |

**Änderung Standverlust gegenüber η = 0,85 [MWh/a] (in Klammern: Obergrenze k€/a)**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | +4.7 (≤ 0.47) | 0 (gerechnet) | -2.0 (≤ 0.20) | -3.8 (≤ 0.38) |
| MM-HK0-WP1-T14-hub | +4.7 (≤ 0.47) | 0 (gerechnet) | -2.0 (≤ 0.20) | -3.8 (≤ 0.38) |
| MM-HK0-WP1-T14-source | +4.7 (≤ 0.47) | 0 (gerechnet) | -2.0 (≤ 0.20) | -3.8 (≤ 0.38) |
| MM-HK2-WP0-T14-hub | +3.6 (≤ 0.36) | 0 (gerechnet) | -1.5 (≤ 0.15) | -2.9 (≤ 0.29) |
| MM-HK2-WP1-T14-hub | +3.6 (≤ 0.36) | 0 (gerechnet) | -1.5 (≤ 0.15) | -2.9 (≤ 0.29) |
| MM-HK2-WP1-T14-source | +3.6 (≤ 0.36) | 0 (gerechnet) | -1.5 (≤ 0.15) | -2.9 (≤ 0.29) |
| SB-HK0-WP8-T146-source | +21.2 (≤ 2.12) | 0 (gerechnet) | -9.1 (≤ 0.91) | -17.4 (≤ 1.74) |
| SB-HK2-WP0-T146-hub | +15.5 (≤ 1.55) | 0 (gerechnet) | -6.7 (≤ 0.67) | -12.7 (≤ 1.27) |
| SB-HK2-WP8-T146-hub | +15.5 (≤ 1.55) | 0 (gerechnet) | -6.7 (≤ 0.67) | -12.7 (≤ 1.27) |
| SB-HK2-WP8-T146-source | +15.5 (≤ 1.55) | 0 (gerechnet) | -6.7 (≤ 0.67) | -12.7 (≤ 1.27) |
