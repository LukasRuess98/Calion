# Modellbeleg: Entwurfsschlüssel `gasboiler_min_load` (v15, Anordnung 2026-12-18)

Referenz = Stand des Tags p2-v15-mm (Modellcode-Schlüssel `e070833f6bff1f68`). Jeder Fall wird ohne Solver gebaut (echter Szenario-Runner, echte Eingaben, echte Entwurfsdatei); das gebaute Pyomo-Modell wird durch den LP-Schreiber in einen SHA-256 je Abschnitt (Zielfunktion, Nebenbedingungen, Schranken, Ganzzahl-Abschnitte) geleitet.

## A  Alle bestehenden Designs: neuer Code gegen Tag-Stand

**66 von 66 Builds sind bitgleich; 0 unerwartet verschieden oder fehlend.**

| Fall | Ergebnis | Referenz | sha256 (16) | LP-Zeilen |
|---|---|---|---|---|
| align__SB-S3-HK0__year | IDENTICAL | stored 2026-12-11 (tag code) | 372aede41ba4f212 | 59943575 |
| align__SB-S3-HK0__block_feb | IDENTICAL | stored 2026-12-11 (tag code) | 51249b53e83f6bbd | 5748156 |
| align__SB-S3-HK0__block_dec | IDENTICAL | stored 2026-12-11 (tag code) | cba68aade2a2231e | 5091231 |
| align__SB-S3-HK0__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | 974bc770763c39bb | 5091222 |
| align__SB-S1-HK2__year | IDENTICAL | stored 2026-12-11 (tag code) | e637a2f049452623 | 59847673 |
| align__SB-S1-HK2__block_feb | IDENTICAL | stored 2026-12-11 (tag code) | 068d8cdda36cdfbe | 5738918 |
| align__SB-S1-HK2__block_dec | IDENTICAL | stored 2026-12-11 (tag code) | 403988a485c998da | 5083061 |
| align__SB-S1-HK2__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | b99c2f51285776fa | 5083052 |
| align__SB-S3-HK2RL35__year | IDENTICAL | stored 2026-12-11 (tag code) | 6db51e5032228c80 | 59935273 |
| align__SB-S3-HK2RL35__block_feb | IDENTICAL | stored 2026-12-11 (tag code) | e51c5b8aaf97ebac | 5747318 |
| align__SB-S3-HK2RL35__block_dec | IDENTICAL | stored 2026-12-11 (tag code) | 9250661a92cfa708 | 5090501 |
| align__SB-S3-HK2RL35__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | d5a97cc40fe7313e | 5090492 |
| align__SB-S1-HK0__year | IDENTICAL | stored 2026-12-11 (tag code) | 13640ea7b9af5048 | 59855975 |
| align__SB-S1-HK0__block_feb | IDENTICAL | stored 2026-12-11 (tag code) | 7860d35e3f8b10d7 | 5739756 |
| align__SB-S1-HK0__block_dec | IDENTICAL | stored 2026-12-11 (tag code) | b783cc862499264c | 5083791 |
| align__SB-S1-HK0__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | f8d3dd096ea478a5 | 5083782 |
| design__SB-HK0-WP0-T0-none__year | IDENTICAL | stored 2026-12-11 (tag code) | 7d920318a9cafead | 59689618 |
| design__SB-HK0-WP0-T146-hub__year | IDENTICAL | stored 2026-12-11 (tag code) | 7b9b3eab1da92676 | 59549375 |
| design__SB-HK0-WP0-T146-hub__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | b70721db15384f48 | 5057742 |
| design__SB-HK0-WP8-T0-none__year | IDENTICAL | stored 2026-12-11 (tag code) | 00b6e869aa80ffeb | 59996218 |
| design__SB-HK0-WP8-T146-hub__year | IDENTICAL | stored 2026-12-11 (tag code) | 13640ea7b9af5048 | 59855975 |
| design__SB-HK0-WP8-T146-hub__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | 286f360af189bd22 | 5083782 |
| design__SB-HK0-WP8-T146-source__year | IDENTICAL | stored 2026-12-11 (tag code) | 372aede41ba4f212 | 59943575 |
| design__SB-HK0-WP8-T146-source__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | 24dd1ecf29563249 | 5091222 |
| design__SB-HK2-WP0-T0-none__year | IDENTICAL | stored 2026-12-11 (tag code) | 59bb62dbf843c530 | 59681316 |
| design__SB-HK2-WP0-T146-hub__year | IDENTICAL | stored 2026-12-11 (tag code) | e5ca24f86342b59d | 59541073 |
| design__SB-HK2-WP0-T146-hub__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | 0193a19edc758aff | 5057012 |
| design__SB-HK2-WP8-T0-none__year | IDENTICAL | stored 2026-12-11 (tag code) | 39b45b6c0b4fd5d9 | 59987916 |
| design__SB-HK2-WP8-T146-hub__year | IDENTICAL | stored 2026-12-11 (tag code) | e637a2f049452623 | 59847673 |
| design__SB-HK2-WP8-T146-hub__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | 5c788057cfabad9b | 5083052 |
| design__SB-HK2-WP8-T146-source__year | IDENTICAL | stored 2026-12-11 (tag code) | 07412812cd79a09e | 59935273 |
| design__SB-HK2-WP8-T146-source__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | a4d152b03759af5a | 5090492 |
| design__SB-HK2RL35-WP0-T0-none__year | IDENTICAL | stored 2026-12-11 (tag code) | 11e23c98e176e347 | 59681316 |
| design__SB-HK2RL35-WP0-T146-hub__year | IDENTICAL | stored 2026-12-11 (tag code) | ca8850e8e8ae07a9 | 59541073 |
| design__SB-HK2RL35-WP0-T146-hub__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | bcf1f7c595f246e4 | 5057012 |
| design__SB-HK2RL35-WP8-T0-none__year | IDENTICAL | stored 2026-12-11 (tag code) | 248e36171e3bdb54 | 59987916 |
| design__SB-HK2RL35-WP8-T146-hub__year | IDENTICAL | stored 2026-12-11 (tag code) | 21133439b0e2dd35 | 59847673 |
| design__SB-HK2RL35-WP8-T146-hub__block_dec_handoff | IDENTICAL | stored 2026-12-11 (tag code) | c9c6707fdd2bc0f9 | 5083052 |
| design__SB-HK2RL40-WP0-T0-none__year | IDENTICAL | stored 2026-12-11 (tag code) | 1ecb629b32b4ada7 | 59681316 |
| design__SB-HK2RL40-WP8-T0-none__year | IDENTICAL | stored 2026-12-11 (tag code) | b87794c33b4cac01 | 59987916 |
| design__SB-HK2-WP0-T146-hub-mask__year | IDENTICAL | stored 2026-12-11 (tag code) | b4016463d2a057f4 | 59532268 |
| design__SB-HK2-WP0-T146-hub-100MW__year | IDENTICAL | stored 2026-12-11 (tag code) | 0460083b4bab6587 | 59541073 |
| align__MM-S3-HK0__year | IDENTICAL | built with the tag code | e4ebe50aca342c82 | 34496467 |
| align__MM-S3-HK0__block_feb | IDENTICAL | built with the tag code | dfe47cbb50fdeaca | 3308011 |
| align__MM-S3-HK0__block_dec | IDENTICAL | built with the tag code | baa538d7ef47c9aa | 2929971 |
| align__MM-S3-HK0__block_dec_handoff | IDENTICAL | built with the tag code | e130847ab893d37f | 2929962 |
| align__MM-S1-HK2__year | IDENTICAL | built with the tag code | 3e99be0a85a4cfeb | 34417348 |
| align__MM-S1-HK2__block_feb | IDENTICAL | built with the tag code | 2b9a7596d4df1c93 | 3300396 |
| align__MM-S1-HK2__block_dec | IDENTICAL | built with the tag code | 5e922b9787851e3b | 2923215 |
| align__MM-S1-HK2__block_dec_handoff | IDENTICAL | built with the tag code | 5b5aa8fb880d3d14 | 2923206 |
| design__MM-HK0-WP0-T0-none__year | IDENTICAL | built with the tag code | 5f11a153c4da80ba | 34233744 |
| design__MM-HK0-WP0-T14-hub__year | IDENTICAL | built with the tag code | 91e933eba0276692 | 34102267 |
| design__MM-HK0-WP0-T14-hub__block_dec_handoff | IDENTICAL | built with the tag code | f351f77278bdb5b9 | 2896482 |
| design__MM-HK0-WP1-T0-none__year | IDENTICAL | built with the tag code | 1eab4c1c087a5536 | 34549104 |
| design__MM-HK0-WP1-T14-hub__year | IDENTICAL | built with the tag code | c0df69525d83893d | 34417627 |
| design__MM-HK0-WP1-T14-hub__block_dec_handoff | IDENTICAL | built with the tag code | 7ecef93e1182aa33 | 2923266 |
| design__MM-HK0-WP1-T14-source__year | IDENTICAL | built with the tag code | e4ebe50aca342c82 | 34496467 |
| design__MM-HK0-WP1-T14-source__block_dec_handoff | IDENTICAL | built with the tag code | e130847ab893d37f | 2929962 |
| design__MM-HK2-WP0-T0-none__year | IDENTICAL | built with the tag code | 7d38e1e5ba46f22a | 34224699 |
| design__MM-HK2-WP0-T14-hub__year | IDENTICAL | built with the tag code | 083f291c0bdf5a73 | 34101988 |
| design__MM-HK2-WP0-T14-hub__block_dec_handoff | IDENTICAL | built with the tag code | de77d36315dcbb8d | 2896422 |
| design__MM-HK2-WP1-T0-none__year | IDENTICAL | built with the tag code | 63f6d34eb949ad73 | 34540059 |
| design__MM-HK2-WP1-T14-hub__year | IDENTICAL | built with the tag code | 3e99be0a85a4cfeb | 34417348 |
| design__MM-HK2-WP1-T14-hub__block_dec_handoff | IDENTICAL | built with the tag code | 5b5aa8fb880d3d14 | 2923206 |
| design__MM-HK2-WP1-T14-source__year | IDENTICAL | built with the tag code | 177a7e3e3bf28745 | 34496188 |
| design__MM-HK2-WP1-T14-source__block_dec_handoff | IDENTICAL | built with the tag code | 5a7402f08f0ce09f | 2929902 |

## B  Was der Schlüssel im Modell ändert (neuer Code, Basis-Design gegen Design mit `gasboiler_min_load: 0.0`)

| Design | LP-Zeilen Basis → Mindestlast 0 | Ganzzahl-Zeilen Basis → 0 | Nebenbedingungen Basis → 0 | Abschnitte, die sich unterscheiden |
|---|---|---|---|---|
| design__MM-HK2-WP0-T0-none-minlast0__year | 34,224,699 → 34,154,619 | 525,612 → 516,852 | 28,759,145 → 28,706,585 | binary, bounds, s.t. |
| design__MM-HK0-WP0-T0-none-minlast0__year | 34,233,744 → 34,163,664 | 525,613 → 516,853 | 28,768,187 → 28,715,627 | binary, bounds, s.t. |
| design__MM-HK2-WP0-T14-hub-minlast0__year | 34,101,988 → 34,031,908 | 525,601 → 516,841 | 28,636,467 → 28,583,907 | binary, bounds, s.t. |
| design__MM-HK0-WP0-T14-hub-minlast0__year | 34,102,267 → 34,032,187 | 525,601 → 516,841 | 28,636,746 → 28,584,186 | binary, bounds, s.t. |
