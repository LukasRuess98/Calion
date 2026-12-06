# A4 – Audit aller Erzeuger und Kanäle (nur gelesen, 2026-12-06)

Geschrieben für: Lukas, als Grundlage, ob außer dem Heißkanal ein weiterer Kanal eine Grenze umgeht. Kein Solver, am Modell geändert wurde dafür nichts.
„Datei:Zeile“ bezieht sich auf den Stand vor dem Tag `p2-v14-freeze`.

## Ergebnis

1. **Ein Kanal umging eine Grenze: der Heißkanal der Wärmepumpe** (Speicherladung `Q_hot`). Er stand außerhalb der Abwärmegrenze. Behoben in A2 (`heat_pump.py:342-353`), die Grenze gilt jetzt für beide Kanäle auf der Quellseite.
2. **Ein weiterer Pfad ist offen, aber standardmäßig aus: der Standardkanal `Q_def`** der Wärmepumpe (konstanter COP 3,0, keine Quellgrenze, keine Temperaturkopplung). Er ist ohne Umgebungsvariable auf 0 festgelegt (`heat_pump.py:173-186`, Umgebungsvariable `CALION_HP_DEFAULT_CHANNEL`, Test `test_b6_hp_default_channel.py`). `off` ist der Standard, und die Kampagnenskripte (`weg_ab.py`, `decompose.py`, `mm_wega.py`, `align_test.py`) setzen ihn zusätzlich ausdrücklich. Wer `on` setzt, umgeht die Quellgrenze.
3. **Sonst kein Kanal, der eine vorhandene Grenze umgeht.** Alle anderen Erzeuger haben nur eine feste Leistungsgrenze und sonst keine Grenze, die man umgehen könnte. Es gibt für sie **keine Verfügbarkeitsreihe, keine Quellgrenze und keine Temperaturabhängigkeit der Leistung** (Tabelle). Das ist eine Modellannahme, kein Umgehen. Zwei Punkte brauchen deine Einschätzung (Abschnitt „Offen“).

## Tabelle

Spalten: Leistungsgrenze / Verfügbarkeits- oder Quellgrenze / Temperaturabhängigkeit / Befund.

### Stadtbach

| Anlage, Kanal | Leistungsgrenze | Verfügbarkeit, Quelle | Temperaturabhängigkeit | Befund |
|---|---|---|---|---|
| `hkw` Gas-KWK 127 MW th | konstant 127 MW, `thermal_gen.py:73-76` (mit Binärvariable, da min_load 0,1), Konfig `Stadtbach_topo.yaml:547-553` | keine Reihe, ganzjährig verfügbar, Gas unbegrenzt | keine: η_th 0,743 fest. Die Leistung gilt bei 99/60 °C (`Stadtbach_topo.yaml:537-543`), im Modell auch bei Vorlauf bis 124 °C (HK0) | keine Umgehung. Unmodelliert: Leistungsabsenkung bei hoher Vorlauftemperatur |
| `gtost` Gas-KWK 35 MW | konstant, `thermal_gen.py:73-76` | wie hkw | wie hkw | wie hkw |
| `bmhkw` Biomasse-KWK 14,5 MW | konstant, `thermal_gen.py:73-76` | keine Reihe, Brennstoff unbegrenzt | keine | wie hkw |
| `ava_feed` AVA-Einspeisung 45 MW | konstant 45 MW, min_load 0 (`thermal_gen.py:87-90`), Konfig `Stadtbach_topo.yaml:602-607` | **keine Verfügbarkeitsreihe**, 45 MW in jeder Stunde des Jahres, Preis 10 €/MWh (`Stadtbach_topo.yaml:902`); die Eingangsdatei hat keine AVA-Spalte (31 Spalten) | keine | keine Umgehung, aber „immer 45 MW“ ist eine Annahme (offen, Frage 1) |
| `hws_boiler` 32 MW, `hww_boiler` 104 MW (Gas) | konstant, `thermal_gen.py:73-76` | Gas unbegrenzt | keine, η 0,936 / 0,924 fest | keine Umgehung |
| `p2h_existing` 9,9 MW | `p2h.py:180-186` (cap_rule), min_load `:196-202`, η 0,99 über `link` `:204-208` (`eff_series` nicht gesetzt) | Strombezug `buy_limit` höchstens 5.000 MW, d. h. praktisch ohne Grenze (`constraint_builder.py:1172-1176`, `Stadtbach_topo.yaml:880`) | keine | keine Umgehung |
| `ek_sb` Elektrokessel, investierbar bis 50 MW | wie p2h, `capacity_max_mw` 50 (`Stadtbach_topo.yaml:734`), `p2h.py:132-193` | wie p2h | keine | keine Umgehung |
| `hp_sb` Netzkanal `Q` | `Q + Q_hot ≤ cap·on`, `heat_pump.py:234-238`; Mindestlast 0,2, `:240-244`; investierbar bis 50 MW | **Quellgrenze (A2)**: `Q_wrg·(1−1/COP) + Q_hot·(1−1/COP_hot) ≤ WRG1Q_MW(t)`, `heat_pump.py:342-353` | COP vom Vorlauf, von der Quellentemperatur und (A3) vom Rücklauf der Stufe (`cop_calculator.py`, `scenario_runner.py:1038-1050`) | geschlossen |
| `hp_sb` Heißkanal `Q_hot` | teilt die Leistung mit dem Netzkanal (gleiche Zeile `:234`) | **vor A2 außerhalb der Abwärmegrenze**, jetzt in `:342-353` | COP_hot mit Senke ein = Speicherunterkante (T_RL,ref + 3 K), aus = 95 °C (A3, `scenario_runner.py:1064-1095`) | **war die Umgehung**, geschlossen |
| `hp_sb` Standardkanal `Q_def` | `Q = Q_wrg + Q_def`, `:260-262` | keine Quellgrenze, COP fest 3,0 | keine | aus (fest 0, `:180-183`), nur mit `CALION_HP_DEFAULT_CHANNEL=on` offen |
| `tes_sb` Laden/Entladen | `Qc ≤ cap_p`, `Qd ≤ cap_p`, `Qc+Qd ≤ cap_p` (`geometric_storage.py:635-636`, `:684`); `cap_p` ab A5 fest 50 MW (`:449-452`) | Laden nur über Netz (Knoten) oder Heißkanal der Wärmepumpe (Standort Quelle) | ΔT_TES aus T_RL,ref und Speicherdecke 95 °C (`scenario_runner.py:815-830`), Verluste mit Temperatur | geschlossen (A5) |

### Memmingen

| Anlage, Kanal | Leistungsgrenze | Verfügbarkeit, Quelle | Temperaturabhängigkeit | Befund |
|---|---|---|---|---|
| `chp_main` Gas-KWK 0,2 MW th | konstant 0,2 MW, min_load 0,3 (`thermal_gen.py:73-76`, `Memmingen_P2_base.yaml:377-394`) | keine Reihe | keine (η_th 0,80, η_el 0,40) | keine Umgehung |
| `gasboiler_main` 13 MW | konstant | Gas unbegrenzt | keine | keine Umgehung |
| `biomass_main` 3,3 MW | konstant | Brennstoff unbegrenzt | keine | keine Umgehung |
| `eboiler_main` 5 MW, investierbar bis 20 MW | `p2h.py:180-214` | Strombezug ≤ 5.000 MW (`Memmingen_P2_base.yaml:594`) | keine | keine Umgehung |
| `hp_main` investierbar bis 30 MW | wie `hp_sb` (gleicher Block) | Quellgrenze (A2) mit `WRG1Q MW` der **Memmingen-Datei**; diese Reihe ist stundengleich die Stadtbach-Reihe (A6, offen) | wie `hp_sb` (A3) | Netz- und Heißkanal geschlossen. **Die Reihe selbst ist offen.** |
| `tes_main` | `Qc, Qd ≤ cap_p`, wie `tes_sb`; `cap_p` ab A5 fest 4,8 MW | Laden über Netz oder Heißkanal | wie `tes_sb` | geschlossen (A5) |

## Offen (brauchen deine Antwort, ohne dass ich etwas ändere)

1. **AVA 45 MW in jeder Stunde.** Das Modell nimmt die AVA-Einspeisung ganzjährig als verfügbar an (kein Stillstand, keine Revision, keine Lastfolge). Die Eingangsdatei hat keine AVA-Reihe. Soll das so bleiben? Ändert die Ergebnisse nur, wenn die AVA-Wärme in der Rechnung knapp wäre. Sie ist die billigste Quelle des Netzes.
2. **Leistung der Bestandsanlagen bei hohem Vorlauf.** Die Leistungen gelten bei 99/60 °C. Bei HK0 steigt der Vorlauf auf 124 °C (Mittel 99,9 °C), die Konfig sagt selbst, dass die tatsächliche Leistung dort niedriger ist (`Stadtbach_topo.yaml:537-543`). Das Modell senkt nichts ab. Betrifft nur die Stufe HK0, bei HK2 liegt der Vorlauf im Mittel bei 70 °C.
3. **Abwärmereihe für Memmingen** (= A6): Die Modelltabellen von Memmingen (`Import_Data_Memmingen_epronet_cleaned.xlsx`) und Stadtbach sind für `WRG1Q MW`, `WRG_1 °C`, Außentemperatur, Strompreis und CO₂-Faktor in allen 8.760 Stunden gleich (größte Abweichung 1e-14, gemessen mit dem Lader nach A1). Die Wärmepumpe in Memmingen bekommt also die Abwärme- und Quellentemperaturreihe von Stadtbach.
4. **Herkunft der Einheit von `WRG1Q_MW`.** Der Auftrag liest sie als verfügbare Quellwärme (A2). Belegt ist das nur teilweise (die Rohdatei der Reihe liegt nicht im Repository). Falls die Reihe aus einer Summe über 15-Minuten-Werte entstand, wäre sie um den Faktor 4 zu groß. Das ist nicht geprüft.
