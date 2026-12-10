# HK2-RL v14 — konstanter Rücklauf 40 / 35 °C (Vorlauf = HK2-Heizkurve)

Erzeugt von `scripts/paper_2/v14_eval.py` (ohne Solver). M€/a bzw. GWh/a, Intervalle aus den zertifizierten Schranken. Der HK2-Nachteil ist TAC(HK2) − TAC(HK0) ohne Speicher; „verbleibt“ ist der Anteil davon, der bei der jeweiligen Rücklaufstufe noch besteht. **Stunden mit voller Einspeiseleitung** = Stunden, in denen mindestens eine der drei Einspeiseleitungen (AVA, BMHKW, GT-Ost → Ost) mit ≥ 99 % ihres Massenstromlimits läuft; je Leitung darunter. **SCOP** = Jahreswärme der Wärmepumpe / Jahresstrom (`HP_SCOP`, ohne Speicher). WP-Punkte (WP8) tragen `wrg_unit_unconfirmed = yes`; WP0 `no_hp`. Es gibt in v14 keinen RL40-Speicherpunkt; RL35 hat zwei Hub-Speicherpunkte (B5 WP8, B7 WP0).

| Größe | HK0 (Messung) | HK2 (RL 45) | HK2-RL40 | HK2-RL35 |
|---|---|---|---|---|
| **WP0-T0  (no_hp)** |  |  |  |  |
| TAC WP0-T0 [M€/a] | [23.099; 23.121] | [24.559; 24.599] (imprecise) | [23.217; 23.242] (imprecise) | [22.809; 22.836] (imprecise) |
| TAC − TAC(HK0) [M€/a] | [-0.022; 0.022] | [1.439; 1.500] | [0.096; 0.143] | [-0.311; -0.263] |
| TAC − TAC(HK2) [M€/a] | [-1.500; -1.439] | [-0.039; 0.039] | [-1.382; -1.317] | [-1.789; -1.723] |
| Anteil des HK2-Nachteils, der verbleibt | [-2 %; 2 %] | [96 %; 104 %] | [6 %; 10 %] | [-22 %; -18 %] |
| AVA-Wärme [GWh/a] | 341.6 | 320.5 | 336.7 | 338.5 |
| Gaskessel [GWh/a] | 58.6 | 67.7 | 60.0 | 58.1 |
| Stunden mit voller Einspeiseleitung (≥ 99 %, irgendeine) | 314 | 4,554 | 2,043 | 815 |
| … davon AVA-Leitung / BMHKW / GT-Ost | 0 / 305 / 9 | 3,146 / 3,056 / 169 | 831 / 1,536 / 61 | 138 / 695 / 28 |
| **WP8-T0  (wrg_unit_unconfirmed = yes)** |  |  |  |  |
| TAC WP8-T0 [M€/a] | [22.935; 22.955] | [23.748; 23.781] (imprecise) | [22.636; 22.676] (imprecise) | [22.261; 22.289] (imprecise) |
| TAC − TAC(HK0) [M€/a] | [-0.019; 0.019] | [0.793; 0.845] | [-0.319; -0.260] | [-0.694; -0.646] |
| TAC − TAC(HK2) [M€/a] | [-0.845; -0.793] | [-0.033; 0.033] | [-1.145; -1.072] | [-1.520; -1.459] |
| Anteil des HK2-Nachteils, der verbleibt | [-2 %; 2 %] | [94 %; 107 %] | [-40 %; -31 %] | [-87 %; -76 %] |
| AVA-Wärme [GWh/a] | 341.5 | 320.6 | 333.7 | 337.1 |
| Gaskessel [GWh/a] | 52.7 | 58.9 | 53.5 | 52.2 |
| Stunden mit voller Einspeiseleitung (≥ 99 %, irgendeine) | 314 | 4,586 | 1,991 | 799 |
| … davon AVA-Leitung / BMHKW / GT-Ost | 0 / 305 / 9 | 3,217 / 2,913 / 169 | 802 / 1,478 / 61 | 124 / 686 / 28 |
| SCOP Wärmepumpe | 2.86 | 3.94 | 3.99 | 4.07 |
| Wärmepumpe Wärme [GWh/a] | 29.9 | 38.8 | 34.4 | 32.6 |
| **Speicher (Hub, WP8, Variante ii)** |  |  |  |  |
| Speicherwert S_T WP8 Hub (ii) [k€/a] | [71.5; 155.4] | [245.5; 290.0] | nicht gerechnet | ausstehend (B5 (SB-HK2RL35-WP8-T146-hub)) |
| … Punktschätzung ohne Strafe [k€/a] | 190.3 | 409.0 | nicht gerechnet | ausstehend (B5 (SB-HK2RL35-WP8-T146-hub)) |
| Betrieb B / Tank / Anschluss [k€/a] | [286.0; 369.9] / 115.7 / 98.8 | [427.5; 472.0] / 83.2 / 98.8 | nicht gerechnet | ausstehend (B5 (SB-HK2RL35-WP8-T146-hub)) |
| Break-even Tankpreis [€/m³] | [483; 700] | [1,359; 1,543] | nicht gerechnet | ausstehend (B5 (SB-HK2RL35-WP8-T146-hub)) |
