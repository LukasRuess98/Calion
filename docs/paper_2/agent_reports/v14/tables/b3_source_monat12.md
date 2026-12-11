# B3 an der Quelle (SB-HK0-WP8-T146-source): Monat 12 unlösbar (2026-12-10)

Geschrieben für: Lukas, als Beleg zur Ursache und zur Wahl der Endbedingung im letzten Monatsblock.

## Was passiert ist

- Punkt gestartet 08.12. 13:16, nach 13,8 h Rechenzeit am 09.12. 03:04 mit rc=1 beendet: Monate 1 bis 11 gelöst, **Monat 12 unlösbar** (Vorverarbeitung, 2,9 s, Gurobi „infeasible or unbounded“, `block.out` in `output/v14/stufe1/SB/SB-HK0-WP8-T146-source/months/m12/`).
- Kein Datenfehler und kein Fehler der Vorläufer: Monat 12 bekommt als Anfangsstand das Ende von Monat 11 (146,0 MWh, Speicher voll) und muss laut Methode im Endstand `E[744] = E_ref` landen. `E_ref` ist der Anfangsstand des Januarblocks: **146,0 MWh, ein voller Tank** (Januar `tes_sb_E0` = 146,0).

## Ursache (Befund an der geschriebenen Modelldatei `infeasible_model.lp`, 782 693 Zeilen)

IIS-Analyse (Gurobi, 84 s): **9 Nebenbedingungen, 2 Schranken, alle in der letzten Stunde (744)**:
`c_e_tes_sb_soc(744)` (Endstand), `c_u_tes_sb_soc_hi(743)`, `c_u_hp_sb_linfix_hi/lo(744)`, `c_u_hp_sb_cap(744)`, `c_u_hp_sb_min(744)`, `c_e_hp_sb_split_balance(744)`, `c_u_hp_sb_wrg_limit(744)`, `c_e_tes_sb_hot_charge_eq(744)`; Schranken `tes_sb_Qd(744)`, `hp_sb_Q(744)`.

Die Zeilen der Datei (Auszug):

| Zeile | Inhalt |
|---|---|
| `c_e_tes_sb_soc(743)` | `E743 − E742 − 0,98·Qc743 + 1,0204·Qd743 = −0,02729` (Standverlust **0,0273 MWh je Stunde**, konstant) |
| `c_e_tes_sb_soc(744)` | `E743 + 0,98·Qc744 − 1,0204·Qd744 = 146,0 + 0,0273` (Endstand fest auf 146,0) |
| `c_u_tes_sb_soc_hi(743)` | `E743 ≤ 146,0` |
| `c_e_tes_sb_hot_charge_eq(744)` | `Qc744 = Q_hot744` (Laden an der Quelle nur über die Wärmepumpe, Heißbeladung) |
| `c_u_hp_sb_wrg_limit(744)` | `0,599·Q_wrg744 + 0,644·Q_hot744 ≤ 0,9135` MW (Abwärmegrenze der Stunde) |
| `c_u_hp_sb_min(744)` | `Q_hot744 + Q744 ≥ 0,2·cap_x_on744` (Mindestlast, wenn die Pumpe läuft) |

Lesart (aus den Zeilen abgeleitet; Gurobi nennt nur den unzulässigen Kern): Der Tank ist am Ende von Monat 11 voll (146,0) und darf nicht über 146,0 steigen. Der Standverlust von 0,0273 MWh in der letzten Stunde müsste wieder aufgeladen werden, damit der Endstand genau 146,0 beträgt. Geladen wird an der Quelle nur über die Wärmepumpe, und die kann in dieser einen Stunde wegen Mindestlast gegen Abwärmegrenze nicht laufen. Ergebnis: **ein voller Tank lässt sich bis zum Jahresende nicht exakt halten.** Bei den anderen fertigen Punkten mit Wärmepumpe und Speicher ist Januar-`E0` kleiner als 146,0 (HK0-Hub 145,92, HK2-Hub und HK2-Quelle 145,94), der Tank also nicht voll; die beiden Punkte ohne Wärmepumpe (WP0, Hub) haben 146,0, aber kein Laden über eine Wärmepumpe. Gemessen ist nur dieser eine Fall.

## Prüfung der Endbedingungen an derselben Datei (Gurobi, Zeilen­sinn der Endzeile verändert, sonst nichts)

| Endbedingung für `E[744]` | Ergebnis |
|---|---|
| `E[744] = E_ref` (heute, `eq`) | **unzulässig** (Status 4 = „infeasible or unbounded“, die IIS oben zeigt: unzulässig) |
| `E[744] ≥ E_ref` (`ge`, wie bestellt) | **unzulässig** (Status 4), denn der Tank ist voll und kann nicht höher geladen werden |
| `E[744] ≤ E_ref` | **zulässig** (Gurobi findet eine Lösung, Status 10 = Lösungslimit erreicht) |

**Folge für die Bestellung:** `ge` allein rettet diesen Block nicht. Deshalb versucht `weg_ab.py` beim Wiederholungsversuch zuerst `ge` (wie bestellt, kostet rund 2 Minuten), danach `band`: `|E[744] − E_ref| ≤ 0,5 MWh` (Parameter `--last-block-band-mwh`, Standard 0,5 MWh = 0,34 % des Tanks; Größenordnung (nicht gerechnet): 0,5 MWh zu rund 100 EUR/MWh wären rund 50 EUR gegen 22,9 Mio. EUR Jahreskosten, also rund 2·10⁻⁶, etwa 1/500 der Toleranz von 0,10 %). `band` ist der kleinste zusätzliche Modus, der den Fall löst. Wie viel der Endstand tatsächlich unter `E_ref` liegt, steht nach dem Lauf in `weg_ab.json` (`stitched.E_end_MWh` gegen `E_ref_MWh`, `blocks[11].end_mode`).

## Weitere Folgen, die dokumentiert werden

- **Startmodus:** Der zusammengesetzte Jahresstart schließt dann nicht exakt (Endstand ≠ Januar-Anfangsstand). Ein „full"-Start würde an der Endgleichung des Jahresmodells scheitern und erst nach einem ganzen Jahreslauf (rund 4 h) als abgelehnt erkannt. `weg_ab.py` schaltet deshalb bei einem relaxierten letzten Block auf den Startmodus `binaries` (wie bei den HK2-Punkten), vermerkt in `weg_ab.json` (`start_mode_forced`). Das Jahresmodell behält seine zyklische Endgleichung, es kennt den neuen Modus nicht.
- **Ergebnis des Punktes:** Die Intervallgrenzen kommen aus dem Jahresmodell (Gurobi-Schranke und Zielwert), nicht aus dem relaxierten Block. Der relaxierte Block beeinflusst nur den Startpunkt, nicht die Gültigkeit der Grenzen.
- **Nicht geändert:** Monate 1 bis 11 werden wiederverwendet (`run_block` übernimmt fertige Blöcke), gerechnet werden Monat 12 (zuerst wieder mit `eq`, dann `ge`, dann `band`) und der Jahresschritt.

## Beleg-Dateien

`output/exports/AB-0.2500-m12/933b91ae/solver/infeasible_model.lp` (die unlösbare Modelldatei, 153 MB), IIS und Prüfung mit den Skripten `iis_m12.py`, `ge_probe.py` im Scratchpad der Sitzung (Ergebnis hier in der Tabelle festgehalten).

## Ergebnis des Wiederholungslaufs (nachgetragen 2026-12-11)

Gestartet 10.12. 12:48, beendet 10.12. 17:38; Monate 1 bis 11 wiederverwendet. Aus `weg_ab.json` und `driver.out` von `SB-HK0-WP8-T146-source`:

| Größe | Wert |
|---|---|
| Monat 12 mit `eq` | unzulässig (wie vorhergesagt) |
| Monat 12 mit `ge` | unzulässig, Wiederholung mit `band` (`driver.out`) |
| Monat 12 mit `band` ±0,5 MWh | optimal, Ziel 4.361.464 EUR, Lücke 2,9·10⁻⁵, 1.782 s (`last_block_end_mode` = band) |
| zusammengesetzter Endstand `E_end` gegen `E_ref` | **145,5 MWh gegen 146,0 MWh**, also am unteren Bandrand (−0,5 MWh) |
| Startmodus | `binaries` (erzwungen, `start_mode_forced` = last block terminal SOC relaxed); `start_rejected` = false, `seed_check` 0 Verletzungen |
| Jahresschritt | maxTimeLimit nach 15.206 s (Limit 14.400 s plus Aufbau), Zielwert 23.001.390 EUR, Schranke 22.989.686 EUR, **Breite 0,051 %**, Punktstatus ok (Toleranz 0,10 %) |
| Start-Bilanz | ok (R_abs_max 1,9·10⁻⁹ MW, 0 Stunden unter Minimum) |

**Lesart:** Die Vorhersage der Ursache (voller Tank lässt sich über die letzte Stunde nicht exakt halten, Abwärmegrenze gegen Mindestlast) wurde durch den Lauf nicht widerlegt: `eq` und `ge` scheitern, `band` löst. Dass der Endstand exakt am Bandrand liegt, passt dazu, dass der Block den Standverlust der letzten Stunde nicht nachladen kann. Der Jahresschritt behält die zyklische Endgleichung; der relaxierte Block bestimmt nur den Startpunkt. Der Wert von B3 hängt damit nicht an der 0,5-MWh-Lockerung, ein Lauf mit exaktem Endstand ist nicht gerechnet.
