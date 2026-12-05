# Sensitivität η_strat (ohne Solver): Speicherwert und Break-even-Tankpreis

η_strat = nutzbarer Anteil von ρ·c_p·V·ΔT (Modellwert 0,85). Die nutzbare Energie ist fest (146 MWh bzw. 14 MWh), η ändert das **Volumen** V = E/(η·ρ·c_p·ΔT/3,6·10⁶) und damit den Tankpreis auf der degressiven Kurve. Betriebseinsparung B und Anbindung (genutzte Spitze, 28,2 k€/MW) bleiben die der gelösten Läufe. Variante (ii), k€/a bzw. €/m³; Intervalle aus den zertifizierten Schranken. **η = 0,90 ist der einzige dokumentierte Anker** (DEA-Katalog, Kap. 141, S. 57: „in practice, only approximately 90 % of the storage capacity can be used“); 0,85 steht dort nicht und gilt als Annahme. **Basis bleibt η = 0,85** (Autor, 2026-12-03; konservativ gegenüber 0,90: kleinerer nutzbarer Anteil, größerer Tank, höhere Kosten).

**DEA-Tankpreis als Sensitivität:** Die Blöcke „Tankpreis Modell → DEA“ und „S_T mit DEA-Tankpreis“ ersetzen den degressiven Modellpreis durch die Potenzfunktion P = 3.055·V^−0,309 €/m³ des DEA-Katalogs (Kap. 141, S. 62, gültig 900–12.000 m³; Umfang: Tank, Fundament, Planung; ohne Technikgebäude, Pumpen, Wärmeübertrager, Rohre, Netzanschluss). Alles andere (B, Anbindung, Volumen) bleibt; der Break-even-Preis ist vom Preismodell unabhängig und ändert sich nicht.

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
| SB-HK0-WP0-T146-hub | 6,267 / 288 | 5,530 / 299 | 5,222 / 304 | 4,948 / 309 |
| SB-HK0-WP8-T146-hub | 6,267 / 288 | 5,530 / 299 | 5,222 / 304 | 4,948 / 309 |
| SB-HK0-WP8-T146-hub-cap25 | 6,267 / 288 | 5,530 / 299 | 5,222 / 304 | 4,948 / 309 |
| SB-HK0-WP8-T146-source | 6,267 / 288 | 5,530 / 299 | 5,222 / 304 | 4,948 / 309 |
| SB-HK2-WP0-T146-hub | 3,912 / 331 | 3,452 / 344 | 3,260 / 350 | 3,089 / 356 |
| SB-HK2-WP8-T146-hub | 3,912 / 331 | 3,452 / 344 | 3,260 / 350 | 3,089 / 356 |
| SB-HK2-WP8-T146-hub-cap42 | 3,912 / 331 | 3,452 / 344 | 3,260 / 350 | 3,089 / 356 |
| SB-HK2-WP8-T146-source | 3,912 / 331 | 3,452 / 344 | 3,260 / 350 | 3,089 / 356 |
| SB-HK2RL35-WP8-T146-source | 3,188 / 352 | 2,813 / 366 | 2,657 / 372 | 2,517 / 378 |
| SB-HK2RL40-WP8-T146-source | 3,513 / 342 | 3,100 / 355 | 2,928 / 361 | 2,774 / 367 |

**Speicherwert S_T (ii) [k€/a]**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | [-21.0; -20.6] | [-18.9; -18.5] | [-17.9; -17.5] | [-17.1; -16.7] |
| MM-HK0-WP1-T14-hub | [-29.6; -28.2] | [-27.4; -26.0] | [-26.5; -25.1] | [-25.7; -24.2] |
| MM-HK0-WP1-T14-source | [-23.3; -21.9] | [-21.1; -19.7] | [-20.2; -18.8] | [-19.3; -17.9] |
| MM-HK2-WP0-T14-hub | [-16.8; -16.4] | [-15.2; -14.8] | [-14.5; -14.1] | [-13.9; -13.4] |
| MM-HK2-WP1-T14-hub | [-23.5; -21.8] | [-21.8; -20.2] | [-21.1; -19.5] | [-20.5; -18.8] |
| MM-HK2-WP1-T14-source | [-17.3; -16.1] | [-15.6; -14.5] | [-14.9; -13.8] | [-14.3; -13.1] |
| SB-HK0-WP0-T146-hub | [24.7; 83.1] | [35.3; 93.7] | [39.9; 98.3] | [44.0; 102.4] |
| SB-HK0-WP8-T146-hub | [-12.1; 46.8] (nicht aufgelöst) | [-1.5; 57.3] (nicht aufgelöst) | [3.0; 61.9] | [7.2; 66.0] |
| SB-HK0-WP8-T146-hub-cap25 | [71.1; 125.2] | [81.7; 135.8] | [86.2; 140.4] | [90.4; 144.5] |
| SB-HK0-WP8-T146-source | [143.7; 176.3] | [154.3; 186.9] | [158.8; 191.5] | [162.9; 195.6] |
| SB-HK2-WP0-T146-hub | [166.6; 205.3] | [174.3; 212.9] | [177.5; 216.2] | [180.5; 219.2] |
| SB-HK2-WP8-T146-hub | [78.4; 122.9] | [86.0; 130.5] | [89.2; 133.8] | [92.2; 136.7] |
| SB-HK2-WP8-T146-hub-cap42 | [229.2; 277.1] | [236.8; 284.7] | [240.0; 288.0] | [243.0; 290.9] |
| SB-HK2-WP8-T146-source | [161.8; 216.0] | [169.4; 223.6] | [172.7; 226.9] | [175.6; 229.9] |
| SB-HK2RL35-WP8-T146-source | [28.4; 169.7] | [35.0; 176.3] | [37.8; 179.1] | [40.4; 181.7] |
| SB-HK2RL40-WP8-T146-source | [-130.2; 167.4] (nicht aufgelöst) | [-123.1; 174.4] (nicht aufgelöst) | [-120.1; 177.5] (nicht aufgelöst) | [-117.3; 180.2] (nicht aufgelöst) |

**Tankpreis Modell → DEA-Formel [€/m³] (* = Tankvolumen außerhalb 900–12.000 m³, extrapoliert)**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | 568 → 413 * | 589 → 429 * | 600 → 437 * | 609 → 444 * |
| MM-HK0-WP1-T14-hub | 568 → 413 * | 589 → 429 * | 600 → 437 * | 609 → 444 * |
| MM-HK0-WP1-T14-source | 568 → 413 * | 589 → 429 * | 600 → 437 * | 609 → 444 * |
| MM-HK2-WP0-T14-hub | 641 → 468 * | 665 → 486 * | 677 → 495 * | 688 → 503 * |
| MM-HK2-WP1-T14-hub | 641 → 468 * | 665 → 486 * | 677 → 495 * | 688 → 503 * |
| MM-HK2-WP1-T14-source | 641 → 468 * | 665 → 486 * | 677 → 495 * | 688 → 503 * |
| SB-HK0-WP0-T146-hub | 288 → 205 | 299 → 213 | 304 → 217 | 309 → 221 |
| SB-HK0-WP8-T146-hub | 288 → 205 | 299 → 213 | 304 → 217 | 309 → 221 |
| SB-HK0-WP8-T146-hub-cap25 | 288 → 205 | 299 → 213 | 304 → 217 | 309 → 221 |
| SB-HK0-WP8-T146-source | 288 → 205 | 299 → 213 | 304 → 217 | 309 → 221 |
| SB-HK2-WP0-T146-hub | 331 → 237 | 344 → 246 | 350 → 251 | 356 → 255 |
| SB-HK2-WP8-T146-hub | 331 → 237 | 344 → 246 | 350 → 251 | 356 → 255 |
| SB-HK2-WP8-T146-hub-cap42 | 331 → 237 | 344 → 246 | 350 → 251 | 356 → 255 |
| SB-HK2-WP8-T146-source | 331 → 237 | 344 → 246 | 350 → 251 | 356 → 255 |
| SB-HK2RL35-WP8-T146-source | 352 → 253 | 366 → 263 | 372 → 267 | 378 → 272 |
| SB-HK2RL40-WP8-T146-source | 342 → 245 | 355 → 255 | 361 → 259 | 367 → 264 |

**Speicherwert S_T (ii) mit DEA-Tankpreis P = 3.055·V^−0,309 [k€/a]**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | [-14.0; -13.6] * | [-12.4; -12.0] * | [-11.8; -11.3] * | [-11.2; -10.7] * |
| MM-HK0-WP1-T14-hub | [-22.6; -21.1] * | [-21.0; -19.6] * | [-20.3; -18.9] * | [-19.7; -18.3] * |
| MM-HK0-WP1-T14-source | [-16.2; -14.8] * | [-14.6; -13.3] * | [-14.0; -12.6] * | [-13.4; -12.0] * |
| MM-HK2-WP0-T14-hub | [-11.6; -11.2] * | [-10.4; -10.0] * | [-9.9; -9.5] * | [-9.4; -9.0] * |
| MM-HK2-WP1-T14-hub | [-18.2; -16.5] * | [-17.0; -15.4] * | [-16.5; -14.9] * | [-16.1; -14.4] * |
| MM-HK2-WP1-T14-source | [-12.0; -10.8] * | [-10.8; -9.7] * | [-10.3; -9.2] * | [-9.9; -8.7] * |
| SB-HK0-WP0-T146-hub | [61.0; 119.4] | [68.5; 126.9] | [71.7; 130.1] | [74.6; 133.0] |
| SB-HK0-WP8-T146-hub | [24.2; 83.0] | [31.6; 90.5] | [34.8; 93.7] | [37.7; 96.6] |
| SB-HK0-WP8-T146-hub-cap25 | [107.4; 161.5] | [114.8; 169.0] | [118.0; 172.2] | [121.0; 175.1] |
| SB-HK0-WP8-T146-source | [180.0; 212.6] | [187.4; 220.1] | [190.6; 223.3] | [193.5; 226.2] |
| SB-HK2-WP0-T146-hub | [192.5; 231.1] | [197.8; 236.5] | [200.2; 238.8] | [202.3; 240.9] |
| SB-HK2-WP8-T146-hub | [104.2; 148.7] | [109.6; 154.1] | [111.9; 156.4] | [114.0; 158.5] |
| SB-HK2-WP8-T146-hub-cap42 | [255.0; 302.9] | [260.4; 308.3] | [262.7; 310.6] | [264.8; 312.7] |
| SB-HK2-WP8-T146-source | [187.6; 241.8] | [193.0; 247.2] | [195.3; 249.5] | [197.4; 251.6] |
| SB-HK2RL35-WP8-T146-source | [50.7; 192.0] | [55.3; 196.6] | [57.3; 198.6] | [59.2; 200.5] |
| SB-HK2RL40-WP8-T146-source | [-106.3; 191.3] (nicht aufgelöst) | [-101.3; 196.3] (nicht aufgelöst) | [-99.1; 198.4] (nicht aufgelöst) | [-97.2; 200.3] (nicht aufgelöst) |

**Break-even Tankpreis [€/m³] (S_T = 0; negativ = auch ein kostenloser Tank trägt den Speicher nicht, B < Anbindungsannuität)**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | [105; 115] | [119; 130] | [126; 138] | [133; 145] |
| MM-HK0-WP1-T14-hub | [-83; -51] (< 0) | [-94; -58] (< 0) | [-99; -61] (< 0) | [-105; -65] (< 0) |
| MM-HK0-WP1-T14-source | [57; 87] | [65; 99] | [68; 105] | [72; 111] |
| MM-HK2-WP0-T14-hub | [87; 101] | [99; 114] | [105; 121] | [111; 128] |
| MM-HK2-WP1-T14-hub | [-130; -76] (< 0) | [-148; -86] (< 0) | [-157; -91] (< 0) | [-165; -96] (< 0) |
| MM-HK2-WP1-T14-source | [73; 111] | [82; 126] | [87; 133] | [92; 141] |
| SB-HK0-WP0-T146-hub | [344; 477] | [390; 541] | [413; 572] | [436; 604] |
| SB-HK0-WP8-T146-hub | [260; 394] | [295; 447] | [312; 473] | [329; 499] |
| SB-HK0-WP8-T146-hub-cap25 | [450; 573] | [510; 649] | [540; 687] | [570; 726] |
| SB-HK0-WP8-T146-source | [615; 689] | [697; 781] | [738; 827] | [779; 873] |
| SB-HK2-WP0-T146-hub | [939; 1,080] | [1,065; 1,225] | [1,127; 1,297] | [1,190; 1,369] |
| SB-HK2-WP8-T146-hub | [617; 780] | [699; 884] | [741; 936] | [782; 988] |
| SB-HK2-WP8-T146-hub-cap42 | [1,167; 1,342] | [1,323; 1,521] | [1,401; 1,611] | [1,479; 1,700] |
| SB-HK2-WP8-T146-source | [922; 1,119] | [1,044; 1,269] | [1,106; 1,343] | [1,167; 1,418] |
| SB-HK2RL35-WP8-T146-source | [479; 1,112] | [543; 1,260] | [575; 1,335] | [607; 1,409] |
| SB-HK2RL40-WP8-T146-source | [-187; 1,022] | [-212; 1,159] | [-224; 1,227] | [-237; 1,295] |

**Änderung Standverlust gegenüber η = 0,85 [MWh/a] (in Klammern: Obergrenze k€/a)**

| Punkt | η 0.75 | η 0.85 | η 0.90 | η 0.95 |
|---|---|---|---|---|
| MM-HK0-WP0-T14-hub | +4.7 (≤ 0.47) | 0 (gerechnet) | -2.0 (≤ 0.20) | -3.8 (≤ 0.38) |
| MM-HK0-WP1-T14-hub | +4.7 (≤ 0.47) | 0 (gerechnet) | -2.0 (≤ 0.20) | -3.8 (≤ 0.38) |
| MM-HK0-WP1-T14-source | +4.7 (≤ 0.47) | 0 (gerechnet) | -2.0 (≤ 0.20) | -3.8 (≤ 0.38) |
| MM-HK2-WP0-T14-hub | +3.6 (≤ 0.36) | 0 (gerechnet) | -1.5 (≤ 0.15) | -2.9 (≤ 0.29) |
| MM-HK2-WP1-T14-hub | +3.6 (≤ 0.36) | 0 (gerechnet) | -1.5 (≤ 0.15) | -2.9 (≤ 0.29) |
| MM-HK2-WP1-T14-source | +3.6 (≤ 0.36) | 0 (gerechnet) | -1.5 (≤ 0.15) | -2.9 (≤ 0.29) |
| SB-HK0-WP0-T146-hub | +21.2 (≤ 2.12) | 0 (gerechnet) | -9.1 (≤ 0.91) | -17.4 (≤ 1.74) |
| SB-HK0-WP8-T146-hub | +21.2 (≤ 2.12) | 0 (gerechnet) | -9.1 (≤ 0.91) | -17.4 (≤ 1.74) |
| SB-HK0-WP8-T146-hub-cap25 | +21.2 (≤ 2.12) | 0 (gerechnet) | -9.1 (≤ 0.91) | -17.4 (≤ 1.74) |
| SB-HK0-WP8-T146-source | +21.2 (≤ 2.12) | 0 (gerechnet) | -9.1 (≤ 0.91) | -17.4 (≤ 1.74) |
| SB-HK2-WP0-T146-hub | +15.5 (≤ 1.55) | 0 (gerechnet) | -6.7 (≤ 0.67) | -12.7 (≤ 1.27) |
| SB-HK2-WP8-T146-hub | +15.5 (≤ 1.55) | 0 (gerechnet) | -6.7 (≤ 0.67) | -12.7 (≤ 1.27) |
| SB-HK2-WP8-T146-hub-cap42 | +15.5 (≤ 1.55) | 0 (gerechnet) | -6.7 (≤ 0.67) | -12.7 (≤ 1.27) |
| SB-HK2-WP8-T146-source | +15.5 (≤ 1.55) | 0 (gerechnet) | -6.7 (≤ 0.67) | -12.7 (≤ 1.27) |
| SB-HK2RL35-WP8-T146-source | +13.5 (≤ 1.35) | 0 (gerechnet) | -5.8 (≤ 0.58) | -11.1 (≤ 1.11) |
| SB-HK2RL40-WP8-T146-source | +14.4 (≤ 1.44) | 0 (gerechnet) | -6.2 (≤ 0.62) | -11.8 (≤ 1.18) |
