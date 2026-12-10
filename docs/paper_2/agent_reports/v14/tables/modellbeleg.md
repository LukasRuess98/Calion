# Beleg: das Modell ist mit Standardeinstellungen unverändert (alter gegen neuer Code, 10.12.2026)

Geschrieben für: Lukas, als Pflichtbeleg vor dem Tag `p2-v14-freeze-b` (Bestellung vom 10.12.).

Verfahren und Einordnung: `tables/codeaenderung_freeze_b.md`. Jede Zeile ist ein Modell, das **ohne Solve** gebaut wurde (echter Szenario-Läufer, echte Daten, echte Designdatei, Standardeinstellungen). Der Hash (SHA-256, hier die ersten 16 Zeichen) läuft über den vollständigen LP-Text des gebauten Modells (Zielfunktion, Nebenbedingungen mit Matrix und rechten Seiten, Schranken, Binärvariablen). `IDENTICAL` heißt: alter Code (Tag `p2-v14-freeze`, Schlüssel `70d52708eea3c501`) und neuer Code (Commit 31843cf) bauen exakt dasselbe Modell, Zeile für Zeile. `new only` ist der siebte Fall des Abgleichtests (neues Szenario `SB-S1-HK2RL35`), den es im alten Code nicht gab.

Fälle: die 6 bisherigen Fälle des Abgleichtests je Jahr, Block Februar, Block Dezember und Block Dezember im Übergabemodus mit festem Endwert (genau der Zweig, den die Änderung berührt); die 13 fertigen Designs als Jahresmodell; die 5 fertigen Designs mit Speicher zusätzlich als Dezemberblock im Übergabemodus. Rohdaten (je Fall auch Hash je LP-Abschnitt): `output/v14/_proof/old/*.json` und `new/*.json`.

| case | result | sha256 (16) | LP lines | note |
|---|---|---|---|---|
| align__SB-S3-HK0__year | IDENTICAL | 372aede41ba4f212 | 59943575 |  |
| align__SB-S3-HK0__block_feb | IDENTICAL | 51249b53e83f6bbd | 5748156 |  |
| align__SB-S3-HK0__block_dec | IDENTICAL | cba68aade2a2231e | 5091231 |  |
| align__SB-S3-HK0__block_dec_handoff | IDENTICAL | 974bc770763c39bb | 5091222 |  |
| align__SB-S1-HK2__year | IDENTICAL | e637a2f049452623 | 59847673 |  |
| align__SB-S1-HK2__block_feb | IDENTICAL | 068d8cdda36cdfbe | 5738918 |  |
| align__SB-S1-HK2__block_dec | IDENTICAL | 403988a485c998da | 5083061 |  |
| align__SB-S1-HK2__block_dec_handoff | IDENTICAL | b99c2f51285776fa | 5083052 |  |
| align__MM-S3-HK0__year | IDENTICAL | f811c16e129df34b | 34540400 |  |
| align__MM-S3-HK0__block_feb | IDENTICAL | f9d88e4e059e37db | 3312291 |  |
| align__MM-S3-HK0__block_dec | IDENTICAL | 4e29affed666190e | 2933695 |  |
| align__MM-S3-HK0__block_dec_handoff | IDENTICAL | 4fd9f716d0f168d6 | 2933686 |  |
| align__MM-S1-HK2__year | IDENTICAL | 2f9d207cf524047e | 34452388 |  |
| align__MM-S1-HK2__block_feb | IDENTICAL | 52a2c1ad8904e754 | 3303756 |  |
| align__MM-S1-HK2__block_dec | IDENTICAL | 727209a806fc3e7f | 2926191 |  |
| align__MM-S1-HK2__block_dec_handoff | IDENTICAL | c1223267287fe0f8 | 2926182 |  |
| align__SB-S3-HK2RL35__year | IDENTICAL | 6db51e5032228c80 | 59935273 |  |
| align__SB-S3-HK2RL35__block_feb | IDENTICAL | e51c5b8aaf97ebac | 5747318 |  |
| align__SB-S3-HK2RL35__block_dec | IDENTICAL | 9250661a92cfa708 | 5090501 |  |
| align__SB-S3-HK2RL35__block_dec_handoff | IDENTICAL | d5a97cc40fe7313e | 5090492 |  |
| align__SB-S1-HK0__year | IDENTICAL | 13640ea7b9af5048 | 59855975 |  |
| align__SB-S1-HK0__block_feb | IDENTICAL | 7860d35e3f8b10d7 | 5739756 |  |
| align__SB-S1-HK0__block_dec | IDENTICAL | b783cc862499264c | 5083791 |  |
| align__SB-S1-HK0__block_dec_handoff | IDENTICAL | f8d3dd096ea478a5 | 5083782 |  |
| align__SB-S1-HK2RL35__year | new only | 21133439b0e2dd35 | 59847673 |  |
| align__SB-S1-HK2RL35__block_feb | new only | 27893673c2f1fc27 | 5738918 |  |
| align__SB-S1-HK2RL35__block_dec | new only | 7e782a29a52f91bb | 5083061 |  |
| align__SB-S1-HK2RL35__block_dec_handoff | new only | 2d3f57a73eae70ac | 5083052 |  |
| design__SB-HK0-WP0-T0-none__year | IDENTICAL | 7d920318a9cafead | 59689618 |  |
| design__SB-HK0-WP0-T146-hub__year | IDENTICAL | 7b9b3eab1da92676 | 59549375 |  |
| design__SB-HK0-WP0-T146-hub__block_dec_handoff | IDENTICAL | b70721db15384f48 | 5057742 |  |
| design__SB-HK0-WP8-T0-none__year | IDENTICAL | 00b6e869aa80ffeb | 59996218 |  |
| design__SB-HK0-WP8-T146-hub__year | IDENTICAL | 13640ea7b9af5048 | 59855975 |  |
| design__SB-HK0-WP8-T146-hub__block_dec_handoff | IDENTICAL | 286f360af189bd22 | 5083782 |  |
| design__SB-HK2-WP0-T0-none__year | IDENTICAL | 59bb62dbf843c530 | 59681316 |  |
| design__SB-HK2-WP0-T146-hub__year | IDENTICAL | e5ca24f86342b59d | 59541073 |  |
| design__SB-HK2-WP0-T146-hub__block_dec_handoff | IDENTICAL | 0193a19edc758aff | 5057012 |  |
| design__SB-HK2-WP8-T0-none__year | IDENTICAL | 39b45b6c0b4fd5d9 | 59987916 |  |
| design__SB-HK2-WP8-T146-hub__year | IDENTICAL | e637a2f049452623 | 59847673 |  |
| design__SB-HK2-WP8-T146-hub__block_dec_handoff | IDENTICAL | 5c788057cfabad9b | 5083052 |  |
| design__SB-HK2-WP8-T146-source__year | IDENTICAL | 07412812cd79a09e | 59935273 |  |
| design__SB-HK2-WP8-T146-source__block_dec_handoff | IDENTICAL | a4d152b03759af5a | 5090492 |  |
| design__SB-HK2RL35-WP0-T0-none__year | IDENTICAL | 11e23c98e176e347 | 59681316 |  |
| design__SB-HK2RL35-WP8-T0-none__year | IDENTICAL | 248e36171e3bdb54 | 59987916 |  |
| design__SB-HK2RL40-WP0-T0-none__year | IDENTICAL | 1ecb629b32b4ada7 | 59681316 |  |
| design__SB-HK2RL40-WP8-T0-none__year | IDENTICAL | b87794c33b4cac01 | 59987916 |  |
