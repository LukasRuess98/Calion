**SPUR-STAND:** **SPUR_LEER: beide Spuren leer, weil nichts Freigegebenes mehr übrig ist.** Spur A ist seit 18.12. 13:42 leer (zuletzt `MM-HK2-WP0-T14-hub-minlast0`, fertig 13:38), Spur B seit 18.12. 13:56 (zuletzt `MM-HK0-WP0-T14-hub-minlast0`, fertig 13:52). Alle vier Punkte der Stufe 8 sind gerechnet, die Warteschlange `stufe8` ist beendet, auch der Bitgleich-Beleg ist fertig (keine Beleg-Prozesse mehr). Nichts weiter gestartet; Spuren bleiben leer, bis Sie etwas freigeben.

# v15 Teil F — Mindestlast des Gaskessels: Mechanismus und Sensitivität 0 % (Stand 2026-12-18, 14:10)

Geschrieben für: Lukas, als Antwort auf die Anordnung vom 18.12. und die Nachtragsanweisungen (Punkt 1 ohne Solver, Punkt 2 vier Läufe mit Bitgleich-Beleg, Punkt 3 TES_direct_share, danach Stopp).

**Ergebnis in zwei Sätzen:** Der Speicherwert am Hub in Memmingen kommt überwiegend aus der Mindestlast des Gaskessels, nicht aus Strom- oder Leistungspreis. Mit Mindestlast 0 % statt 10 % kippt das Urteil in beiden Wärmekurven von „Speicher lohnt“ zu **„Speicher lohnt nicht“** (S_T HK0 [−17,3; −16,8], HK2 [−12,3; −11,8] k€/a statt [7,0; 8,5] und [10,6; 11,6]); rund zwei Drittel des Betriebswerts B hängen an dieser Mindestlast.

## 1  Punkt 1: ohne Solver, ein Satz mit Zahlen (`tables/mm_mechanismus.md`, Abschnitt M6)

Der Speicherwert am Hub kommt überwiegend aus der Mindestlast des Gaskessels und nicht aus Strom- oder Leistungspreis. In HK0 / HK2 liegen 503 / 464 von 529 / 484 Kesselstunden genau auf der Mindestlast von 1,3 MW; 370 / 346 von 693 / 633 MWh Kesselwärme (53 / 55 %) sind Überhang, der 74 / 77 von 128 / 132 €/MWh (58 / 58 %) des Brennstoff-Vorteils je entladener MWh ausmacht; der Speicher senkt die Kesselanläufe von 121 / 115 auf 6 / 6 je Jahr. Netzstrom, Stromerlös und Leistungspreis zusammen bewegen sich um höchstens 0,7 k€/a (0,2 bis 2 % von B).

**Korrektur an der Vermutung der Anordnung:** Es gibt **keine Sommerstunden** mit Bedarf unter der Mindestlast. Der Kessel läuft nur von Oktober bis April (0 Stunden von Mai bis September); die Überhang-Stunden sind Winterstunden knapp über der Biomassegrenze von 3,3 MW. Der Mechanismus ist also der Überhang im Winter und die Taktung, nicht der Sommerbetrieb.

Damit war die Bedingung für Punkt 2 erfüllt.

## 2  Punkt 2: Konfigurationsänderung, Bitgleich-Beleg, vier Läufe

**Änderung (additiv):** neuer, optionaler Entwurfsschlüssel `gasboiler_min_load` (Zahl in [0, 1]) in `scripts/paper_2/scenario_runner.py`; er setzt `assets.gasboiler_main.min_load`. Fehlt der Schlüssel, ändert sich nichts. Der vorhandene Schalter `CALION_RELAX_MIN_LOAD` wurde bewusst **nicht** benutzt: er setzt die Mindestlast aller Erzeuger auf 0 (auch KWK und Biomasse, die in der Basis in vielen Stunden auf ihrer Mindestlast liegt), das wäre eine andere Frage. Schlüssel ohne Kessel (Stadtbach) wird abgewiesen.

**Neuer Modellcode-Schlüssel:** `75ce83dc1bdcee2a` (alt `e070833f6bff1f68`, Tag p2-v15-mm). Ausrichtungstest 21/21 ok. Die Warteschlange hat den Schlüssel beim Start (10:05) geprüft; er ist heute 14:15 erneut berechnet und derselbe (seit dem Schlüsselwechsel wurden nur Skripte außerhalb von `calion`, `configs/paper_2` und `scenario_runner.py` sowie Tests geändert).

**Bitgleich-Beleg** (`tables/modellbeleg_minlast.md`, Methode wie bei p2-v14-freeze-b: Bau ohne Solver, LP durch den Schreiber, SHA-256 je Abschnitt): **66 von 66 bestehenden Designs sind LP-identisch** zum Stand des Tags (42 gespeicherte Stadtbach-Hashes, 24 Memmingen-Builds mit dem Tag-Worktree), **0 abweichend, 0 fehlend**. Für die vier neuen Designs unterscheiden sich nur die Abschnitte Ganzzahl, Schranken und Nebenbedingungen (je 8 760 Ein/Aus-Binärvariablen des Kessels weniger, z. B. 525 612 → 516 852); die Zielfunktion ist gleich. Die Läufe sind, wie von Ihnen vorgesehen, **vor** dem fertigen Beleg gestartet worden (Start 10:06, Beleg fertig 13:35); da keine Abweichung vorliegt, ist nichts zu markieren.

**Die vier Läufe** (Weg A, MIPFocus 2, 9 000 s, je Wärmekurve zuerst das Referenzdesign ohne Speicher, dann der Hubpunkt mit dessen Lösung als Start; in allen vier Logs steht `SENSITIVITY: gasboiler_main min_load 0.100 -> 0.000`):

| Punkt | Lücke | Status | Rechenzeit (`compute_eff_s`) |
|---|---|---|---|
| MM-HK2-WP0-T0-none-minlast0 | 0,044 % | ok | 3 854 s |
| MM-HK0-WP0-T0-none-minlast0 | 0,050 % | ok | 4 786 s |
| MM-HK2-WP0-T14-hub-minlast0 | 0,059 % | ok | 8 628 s |
| MM-HK0-WP0-T14-hub-minlast0 | 0,059 % | ok | 8 614 s |

Keiner ist imprecise, keine Unterbrechung, Bilanzprüfung ok. In `runs_v14.csv` gebucht (40 Zeilen).

## 3  Ergebnis: Hubwert mit Kessel-Mindestlast 0 % (`tables/mm_minlast0.md` / `.csv`)

| HK | Fall | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | B je entladene MWh [€/MWh] | entladen [MWh] |
|---|---|---|---|---|---|---|---|
| HK0 | Basis (10 %) | [511,9; 512,2] | **[7,0; 8,5]** | lohnt (Basispunkt imprecise) | [36,8; 38,3] | [119,9; 124,8] | 307 |
| HK0 | Mindestlast 0 % | [487,1; 487,3] | **[−17,3; −16,8]** | **lohnt nicht** | [12,5; 13,0] | [41,9; 43,7] | 298 |
| HK2 | Basis (10 %) | [494,1; 494,4] | **[10,6; 11,6]** | lohnt | [34,6; 35,6] | [125,7; 129,1] | 276 |
| HK2 | Mindestlast 0 % | [471,0; 471,2] | **[−12,3; −11,8]** | **lohnt nicht** | [11,7; 12,2] | [43,5; 45,4] | 268 |

- **Verschiebung:** ΔS_T = [−25,8; −23,8] (HK0) und [−23,9; −22,5] (HK2) k€/a, in beiden Fällen **aufgelöst** (die Intervalle sind höchstens 1,5 k€/a breit), das Urteil ändert sich.
- **Wie viel hängt an der Mindestlast:** **65 bis 67 % des Betriebswerts B** (beide Wärmekurven). Der Anteil an S_T liegt über 100 % (HK0 297 bis 346 %, HK2 202 bis 216 %): der Basiswert verschwindet ganz und kippt ins Negative, weil Tank und Anschluss (A_tank + A_conn, zusammen rund 29,8 k€/a bei HK0 und 24,0 k€/a bei HK2, mit und ohne Mindestlast gleich) weiter bezahlt werden müssen.
- **Betrieb je entladene MWh:** von 120 bis 129 auf 42 bis 45 €/MWh. Die Rechnung aus den Tabellen im Teil E (grob 54 €/MWh brutto aus Spitzendeckung allein, „kein Lauf“) wird in der Größenordnung bestätigt: netto nach Zyklenstrafe und Speicherverlust bleiben 42 bis 45.
- **Referenz ohne Speicher:** Die Mindestlast kostet das System ohne Speicher selbst rund 23 bis 25 k€/a (TAC −24,8 bzw. −23,2 k€/a bei Mindestlast 0). Der Speicher holt davon in der Basis einen Teil zurück; ohne Mindestlast ist dieser Hebel weg.
- **Betrieb mit Mindestlast 0:** Kesselwärme ohne Speicher 264 / 236 MWh (statt 693 / 633), Kesselstunden 554 / 492, Kesselanläufe 135 / 120 ohne und 12 / 12 mit Speicher; Zyklen 21,3 / 19,1 je Jahr (Basis 21,9 / 19,7). Das Modell hat keine Anlaufkosten.
- **Lesehinweis:** Mindestlast 0 % ist eine **Schranke**, kein realistischer Wert (ein Gaskessel regelt nicht bis 0 herunter). Der Hubwert ist damit eine Aussage über die Annahme „10 % Mindestlast“. Er kippt irgendwo zwischen 0 und 10 %; eine lineare Interpolation (kein Lauf, die Beziehung hat Binärvariablen und ist nicht linear) würde den Nulldurchgang grob bei 5 bis 7 % ansetzen.

## 4  Nachtrag: Wohin geht der Überhang des Kessels im Referenzlauf ohne Speicher? (kein Dump)

**Der Haupterzeuger (Biomasse) fährt herunter; die Netzverluste steigen nicht.** HK0: Von 370 MWh Überhang in 529 Kesselstunden nimmt die Biomasse 368 MWh (99,7 %) auf, sie wird in 490 Stunden gedrosselt und fällt nie auf ihre eigene Mindestlast; Erzeugung minus Bedarf in diesen Stunden bleibt bei 1,2 MWh (0,05 % des Bedarfs). HK2: 346 MWh Überhang, 345 MWh (99,7 %) von der Biomasse aufgenommen, 452 Stunden gedrosselt, Erzeugung minus Bedarf 0,9 MWh (0,04 %). Netzverluste in diesen Stunden im Lauf ohne Mindestlast gegen den Lauf mit Mindestlast: HK0 154,8 gegen 154,8 MWh, HK2 116,0 gegen 116,0 MWh, Unterschied 0,0 MWh (auch über das Jahr 0,0 MWh). Das heißt: Der Überhang ist verdrängte Biomassewärme (Brennstoffkosten, nicht Verluste, nicht Dump). Quelle: Stundenwerte der Läufe, Tabelle L3 in `mm_minlast0.md`.

## 5  Punkt 3 und Nachträge

- **TES_direct_share:** aus allen Papiertabellen gestrichen (SB/MM-Endtabellen seit 17.12.), auch in den neuen Tabellen (`mm_mechanismus.md`, `mm_minlast0.md`, `modellbeleg_minlast.md`) steht die Kennzahl nicht; entladene Energie und Zyklen bleiben. Die Rohspalte in `runs_v14.csv` bleibt (Entscheidung offen, siehe unten).
- **v12-Tabelle `t4_discharge_mode.csv`:** bleibt als Archiv, Daten unverändert; die erste Zeile lautet jetzt „# veraltet, Kennzahl am Hub fehlerhaft, nicht verwenden“ (Commit 663e91f). Nur das Schreibskript `v12_eval.py` würde die Datei bei einem Neulauf überschreiben (nicht ausgeführt).
- **Einheit `WRG1Q_MW` bestätigt** (Ihre Antwort „dann das bestätigen“ auf meine Auskunft MW, nicht kW): `docs/paper_2/agent_reports/v14/WRG_UNIT_CONFIRMED.txt`; die neun Stadtbach-Zeilen mit Wärmepumpe tragen jetzt `wrg_unit_unconfirmed = confirmed`, Memmingen bleibt `air_source` / `no_hp`; v14- und v15-Endtabellen neu erzeugt (nur Kennzeichen und Hinweistexte, keine Zahlen; Commit e3ec867). **Vorbehalt:** Das ist Ihre Entscheidung, kein Dokumentenbeleg. Die Rohreihe selbst ist undokumentiert; ein Faktor 1/4 (Summe über vier Viertelstunden statt Mittel) ist weder belegt noch widerlegt. Wirkt nur auf Stadtbach-Punkte mit Wärmepumpe (WP8).

## 6  Prozesshinweise (damit nichts verschwiegen bleibt)

- **Doppelstart im Beleg, behoben:** Ich habe zur Beschleunigung nach Ende der Baseline einen zweiten Beleg-Treiber für die Memmingen-Year-Builds am Ende der Liste gestartet. Der erste Treiber hat einen davon (`design__MM-HK2-WP0-T14-hub-minlast0__year`) um 13:02 ein zweites Mal gestartet; ich habe den ersten Treiber angehalten, das Duplikat beendet und ihn nach dem Ende der zwei Originale fortgesetzt (13:13). Das Ergebnis stammt vom Original, der Vergleich ist unberührt (66/66, Abschnitt B mit vier Zeilen).
- **Testfehler behoben (kein Modellfehler):** (a) Ein Test für den Pfad des Startlaufs prüfte den falschen Index und hat nur gehalten, solange der Seed fehlte; (b) zwei Erwartungen auf den alten Kennzeichenwert `yes` und ein Wächtertext sind an die Bestätigung angepasst, ein Test für den Zustand nach der Bestätigung ist neu.
- **Tag-Worktree `C:/tmp/fb15b` entfernt**; der Ordner `output/` bleibt, nichts gelöscht.

## Offen (Entscheidung bei Lukas)

- **Mindestlast des Gaskessels (10 % von 13 MW):** Sie ist jetzt entscheidend für das Urteil am Hub in Memmingen. Belegen (Datenblatt, Betreiberangabe) oder als Sensitivität im Papier führen. Wenn gewünscht, wäre ein Zwischenwert (z. B. 5 %) die nächste Frage; **nicht gestartet**.
- Methode der Quellpunkte (Weg A statt bestellter Weg AB, siehe Teil D) und erneuter Lauf der imprecise Punkte.
- Verbrauchsdaten V_22 und V_15 (profilgefüllte Stunden): belegen? Davon hängt ab, ob der Hubwert bei HK0 positiv geführt werden kann (Teil E, Abschnitt 1).
- Rohspalte `TES_direct_share` in den Lauftabellen: lassen oder streichen.

**Stopp**, wie angeordnet: nichts Weiteres gestartet, beide Spuren leer, Wächter läuft (Herzschlag 14:07).
