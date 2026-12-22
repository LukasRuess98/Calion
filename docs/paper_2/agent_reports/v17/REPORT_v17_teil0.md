**SPUR-STAND:** **Beide Spuren rechnen.** Spur A: B1 (`SB-HK0-WP0-T0-none-FL`, Start 11:06), Spur B: B2 (`SB-HK2-WP0-T0-none-FL`, Start 11:07); Start-Prüfung der 21 Punkte ohne Solver: 21 ok, 0 markiert. Teil A ist erst mit diesem Report freigegeben (Freigabedatei wird nach dem Push gesetzt), danach nehmen die Spuren den nächsten Punkt nach Priorität. Nichts außerhalb der Freigabe läuft.

# v17 Teil 0 — Kurzreport (Stand 2026-12-22, 11:35)

Geschrieben für: Lukas, als Antwort auf `docs/paper_2/agent_prompts/v17_Speichergroesse.md`, Teil 0. Kein Modellcode geändert, kein Solver in Teil 0. Neue Dateien: Szenarien `SB-S0-HK0-FL`, `SB-S0-HK2-FL`, `SB-S1-HK2-FL` in `configs/paper_2/scenarios.yaml` (Commit ca4368b, Konfiguration), Entwürfe `scripts/paper_2/v17_designs.py`, Baupruefungen `v17_teil0.py`, Warteschlange `scripts/paper_2/v12/v17_queue.py` (`v14_queue.py --release stage10`). Rohdaten `tables/teil0_rohdaten.json`; Tabellen `tables/teil0_*.csv/.md`. Neuer Modellschlüssel (nur wegen der drei Szenarien): `c168ac00af6e02d4`, Ausrichtungstest 21 von 21 bestanden (`output/v12/_align/c168ac00af6e02d4/summary.json`).

## Ergebnis in Kürze

1. **Kein Befund im Sinn des Auftrags.** Bitgleich 10 von 10 (0.1), alle neuen Punkte treffen V und A_tank (Abweichung ≤ 0,03 % beziehungsweise ≤ 0,8 %), Leistungsschranke 50 / 4,8 MW in jeder Stunde, ein Behälter, kein p_coupling, keine Leiter, E/P-Grenzen greifen nicht (0.2). LP-Diff der angehobenen Leitungen: nur die drei Leitungen ändern sich, 0 sonst (0.6, Block und Jahr).
2. **Teil B läuft** (seit 11:06): B1 (Spur A), B2 (Spur B), danach B4, B5 (B5 nach Priorität 2). **B3 ist nicht gestartet: STOPP** (gemessene Vorlaufreihe nur über eine kleine Codeänderung, siehe 0.6). **Teil A startet mit diesem Report.**
3. **Laufzeit:** 80 h = 3,3 Tage zwei Spuren im Plan-Fall, **mit 30 % Zuschlag 104 h = 4,3 Tage, also über 4 Tagen (0.5): Sie kürzen.** Kürzungshebel sind vorbereitet (Priorität 3 und 4 laufen zuletzt).
4. **GT-Leitung bei *lowered supply*:** das Ziel 1,25 × Nennleistung wird bei 15 K Spreizung verfehlt (Kapazität 39,98 MW, Ziel 43,75 MW, aber 0 h unter der Nennleistung). Faktor 2,5 bleibt wie beauftragt.
5. **Ladeweg (0.4, 0.7):** der Hub-Speicher lädt über die temperaturlose Knotenbilanz, in 15 bis 19 % der Ladeenergie aus Netzwasser (Untergrenze), ohne Begrenzung auf die örtliche Vorlauftemperatur. Blockiert nichts.
6. **Auftragsannahmen bestätigt:** Anschlussannuität und Tankannuität nur in der Konstanten (0.3); Leiter von DHN-B vom Bedarf ohne die zwei profilgefüllten Verbraucher (0.8); die 9,9 GWh aus Paper 1 lassen sich nicht rekonstruieren (Rohsumme 9,51 GWh, Details im v16-Nachtrag).

## 0.1 Bitgleich-Belege

Alle fünf T0- und Basispunkte jedes Netzes wurden mit dem Arbeitsstand dieses Auftrags (Schlüssel `c168ac00af6e02d4`) im ganzen Jahr (8.760 h) neu gebaut und der LP-Hash mit den gespeicherten Hashes verglichen (`v17_teil0.py`, derselbe Hash-Strom wie die Beweise v14/v15). **10 von 10 identisch**, beide Netze, beide Stufen (DHN-B in *measured* und *lowered supply*), identische Zeilenzahlen (`tables/teil0_bitgleich.md/.csv`):

| Punkt | LP-Zeilen | Hash (16) | gleich Tag und Stand 18.12. |
|---|---|---|---|
| SB-HK0-WP0-T0-none | 59.689.618 | 7d920318a9cafead | ja |
| SB-HK2-WP0-T0-none | 59.681.316 | 59bb62dbf843c530 | ja |
| SB-HK2RL35-WP0-T0-none | 59.681.316 | 11e23c98e176e347 | ja |
| SB-HK0-WP0-T146-hub | 59.549.375 | 7b9b3eab1da92676 | ja |
| SB-HK2-WP0-T146-hub | 59.541.073 | e5ca24f86342b59d | ja |
| SB-HK2RL35-WP0-T146-hub | 59.541.073 | ca8850e8e8ae07a9 | ja |
| MM-HK0-WP0-T0-none | 34.233.744 | 5f11a153c4da80ba | ja |
| MM-HK2-WP0-T0-none | 34.224.699 | 7d38e1e5ba46f22a | ja |
| MM-HK0-WP0-T14-hub | 34.102.267 | 91e933eba0276692 | ja |
| MM-HK2-WP0-T14-hub | 34.101.988 | 083f291c0bdf5a73 | ja |

Die drei neuen Szenarien ändern keinen bestehenden Punkt (nur angehängte Einträge in `scenarios.yaml`). Ausrichtungstest für den neuen Schlüssel: 21 von 21 Fällen (7 Szenarien × 3 Fenster) bestanden.

## 0.2 Neue Punkte: gebaut, nicht gelöst

Je Netz und Stufe der kleinste und der größte neue Punkt (Entwürfe `output/v17/_designs`, Bau mit dem echten `scenario_runner`, keine LP-Datei, der Speicherblock des gebauten Modells wird gelesen; `tables/teil0_sollwerte.md/.csv`):

| Punkt | E [MWh] | ΔT_TES [K] | V [m³] (Soll) | Behälter | Höhe [m] | CAPEX [€] | €/m³ | A_tank [k€/a] (Soll) | Leistungsschranke im LP [MW] |
|---|---|---|---|---|---|---|---|---|---|
| DHN-A *measured* 73 | 73 | 27,5 | 2.764,8 (2.765) | 1 | 19,9 | 1.016.488 | 368 | 71,2 (71,2) | 50,0 |
| DHN-A *measured* 585 | 585 | 27,5 | 22.156,1 (22.156) | 1 | 39,9 | 4.363.003 | **197** | 305,6 (305,6) | 50,0 |
| DHN-A *lowered supply* 73 | 73 | 44,0 | 1.726,1 (1.726) | 1 | 17,0 | 730.948 | 423 | 51,2 (51,2) | 50,0 |
| DHN-A *lowered supply* 585 | 585 | 44,0 | 13.832,5 (13.832) | 1 | 34,1 | 3.137.398 | 227 | 219,8 (219,8) | 50,0 |
| DHN-A 35 °C Rücklauf 292 | 292 | 54,0 | 5.625,8 (5.626) | 1 | 25,3 | 1.671.359 | 297 | 117,1 (117,1) | 50,0 |
| DHN-A 35 °C Rücklauf 585 | 585 | 54,0 | 11.270,9 (11.271) | 1 | 31,8 | 2.718.385 | 241 | 190,4 (190,4) | 50,0 |
| DHN-B *measured* 2,7 | 2,7 | 25,4 | 110,6 (110,6) | 1 | 6,8 | 106.794 | 966 | 7,5 (7,5) | 4,8 |
| DHN-B *measured* 26,8 | 26,8 | 25,4 | 1.097,7 (1.098) | 1 | 14,7 | 532.461 | 485 | 37,3 (37,3) | 4,8 |
| DHN-B *lowered supply* 2,7 | 2,7 | 38,0 | 73,9 (73,9) | 1 | 6,0 | 80.553 | **1.090** | 5,6 (5,6) | 4,8 |
| DHN-B *lowered supply* 26,8 | 26,8 | 38,0 | 733,7 (733,7) | 1 | 12,8 | 401.627 | 547 | 28,1 (28,1) | 4,8 |

**Alle Sollwerte getroffen**: V weicht um höchstens 0,03 %, A_tank um höchstens 0,8 % ab (der Sollwert 5,6 gegen 5,64 k€/a ist gerundet), alle Punkte ein Behälter, Höhe höchstens 39,9 m (Grenze 45 m). **Kein Befund.** Weiter geprüft:

- **Leistungsschranke:** in `qc_lim`, `qd_lim` und `shared_port` steht in **allen 8.760 Stunden** 50 MW (DHN-A) beziehungsweise 4,8 MW (DHN-B); `cap_power` ist fest (`geometric_storage.py:449–452`), kein `p_coupling`, keine Größenleiter.
- **Sprosse verworfen (`v_min_realistic_m3`, 50 m³)?** Nein: für feste Auslegungen gibt es keine Leiter, `storage_geometry.yaml:140` greift nur bei der investierbaren Leiter. Kleinster Punkt 73,9 m³ liegt ohnehin darüber. Behältergrenze je Einheit 31.809 m³ (50.000 m³, begrenzt durch 45 m Höhe), größter Punkt 22.156 m³: ein Behälter.
- **E/P-Grenzen** (`storage_geometry.yaml:245`, `Stadtbach_topo.yaml:828`): greifen nicht. Der gleichmäßige Anschlusswert wird nicht aus E/P abgeleitet (`scenario_runner._fixed_tes_power_mw`, `scenario_runner.py:317`); die Leitungsgrenze (51,8 MW × ΔT/15, `storage_geometry.yaml:268`) liegt bei **94,9 MW (DHN-A *measured*), 151,9 MW (*lowered supply*), 186,5 MW (35 °C Rücklauf)** über 50 MW.
- **Kostenkurve an den Enden** (nennen, nicht ändern): **197 €/m³ bei 22.156 m³** (DHN-A *measured* 585 MWh) und **1.090 €/m³ bei 74 m³** (DHN-B *lowered supply* 2,7 MWh).
- **A2 (andere Anschlussleistung):** SB-HK2-WP0-T585-hub-100MW und SB-HK2-WP0-T73-hub-25MW gegen dieselbe Größe mit 50 MW: V, CAPEX, Standverlust und Entwurfsstruktur gleich, `cap_power` 100 beziehungsweise 25 MW, `qc_lim`/`qd_lim`/`shared_port` ebenso; die Leitungsgrenze 151,9 MW liegt über 100 MW, also greift sie nicht. **Nur Leistungsschranke und Annuität ändern sich:** die Zielfunktionskonstante steigt um 98,8 k€/a für +50 MW (28,2 k€/MW × 0,07005 × 50 MW).

## 0.3 Kosten im Dispatch: bestätigt

Die Zielfunktion enthält als lineare Terme des Speichers nur `tes_*_Qc` und `tes_*_Qd` mit dem Koeffizienten 2,0 €/MWh (Zyklenstrafe, `component_assembler.py:1363–1369` und `1672–1678`). Tank- und Anschlussannuität stehen nur in der Konstanten (`annual_factor × capex_raw`, `component_assembler.py:1653–1660`) mit festem V, N und `cap_power` (`geometric_storage.py:449–452`). Beleg: Bau der Zielfunktion für 146 und 585 MWh im Block Dezember (`v17_obj_child.py`): gleiche linearen Koeffizienten, die Konstante steigt von 146.842,6 € auf 158.444,1 € (Blockfenster 744 h; die Differenz 11,6 k€ entspricht 136,6 k€/a × 744/8.760, das ist A_tank(13.832 m³) − A_tank(3.452 m³)). Der Betrieb sieht also keine Kosten der Größe, der Speicher wird nur über Verluste, Zyklenstrafe und die Leistungsschranke begrenzt. Die Anschlussannuität hängt linear an der Leistung: 100 MW statt 50 MW erhöht die Konstante um 98,8 k€/a (siehe 0.2, A2).

## 0.4 Standverluste und Ladeweg

- **Standverluste** (`geometric_storage.py:563–572`): Modell *surface*, **konstanter** additiver Verlust je Stunde, q = U · k(AR) · ΔT_Verlust · V^(2/3), unabhängig vom Füllstand. Er skaliert mit der Oberfläche, nicht mit dem Volumen: Verdopplung von E erhöht den Verlust um 2^(2/3) = 1,59. Gebaut (Verlust im Füllstandsbilanzzeile): DHN-A *measured* 17,2 kW (73 MWh), 68,8 kW (585 MWh), Verhältnis 4,0 = (8)^(2/3); *lowered supply* 12,8 / 51,3 kW; DHN-B 1,57 bis 2,05 kW bei 2,7 MWh und 7,2 kW bei 26,8 MWh. Das sind 0,02 bis 0,1 % der mittleren Last bei DHN-A und 0,1 bis 0,5 % bei DHN-B; die Größe verändert den Betrieb also vor allem über die Zyklenstrafe und die Leistungsgrenze, kaum über die Verluste.
- **Wer lädt den Hub-Speicher:** Der Speicher am Hubknoten hängt an der **generischen Knotenwärmebilanz** (`component_assembler.py:1620–1623`: `node_buses.ht_in.append(Qc)`, außer beim Hot-Channel-Speicher). Am Hubknoten stehen GCHP (`hkw`, 127 MW) und EB (`p2h_existing`, 9,9 MW); die WP (`hp_sb`) steht an `j_man`, die Gaskessel an `j_pss`/`j_psw`. Der Knoten trägt **keine Temperatur** (Erzeugerknoten konstant 130/30 °C in `nodes_summary.csv`), die Ladung wird mit der vollen ΔT_TES gutgeschrieben (95 − T_RL,ref − 6 K).
- **Lädt er auch aus Netzwasser?** Ja. Der Ostast `hkw_to_ost` ist bidirektional und führt in rund 8.680 h/a Wärme der Ost-Erzeuger (WI, BCHP, GT) zum Hub (204 bis 227 GWh/a). Die Ladung übersteigt die Leistung von GCHP und EB am Hubknoten in **898 h = 4.194 MWh (15,6 %)** bei *measured*, **1.495 h = 6.972 MWh (18,9 %)** bei *lowered supply* und **958 h = 4.718 MWh (15,3 %)** bei 35 °C Rücklauf; das ist eine **Untergrenze** des Netzwasseranteils. Mittlere Vorlauftemperatur in den Ladestunden 100,6 / 69,9 / 71,7 °C gegen 95 °C im Speicherkopf. Details `tables/nachtrag_charge.csv`.

## 0.5 Laufzeit und Spurplan

Verfahren wie `v14/tables/laufzeitschaetzung.md`: Vorlage = fertiger Punkt gleicher Modellstruktur und Startart (effektive Rechenzeit `compute_eff_s`, nie `runtime_s`), „niedrig / Plan / hoch“ = kleinste / gleiche Stufe / größte Vorlage derselben Struktur. 21 Punkte (B1, B2, B4, B5; DHN-B sechs; DHN-A 3 + 3 + 2 Größen; A2 zwei; A3 einer; **B3 nicht**). Zwei Spuren à 16 Threads, Vorlagen je Punkt in `tables/laufzeitplan.md`. Vorlagen (Stunden): DHN-A Hub *lowered supply* 7,3 h, *measured* 17,3 h, 35 °C Rücklauf 11,7 h, WP 8 MW am Hub 8,6 h, Punkte ohne Speicher 4,7 bis 4,9 h; DHN-B Weg A 2,4 h.

| Fall | seriell | zwei Spuren | mit 30 % Zuschlag | ohne die 8-h-Punkte (adaptive Regel) und 30 % |
|---|---|---|---|---|
| niedrig | 117 h | 62 h (2,6 d) | 80 h (3,3 d) | 60 h (2,5 d) |
| **Plan** | **157 h** | **80 h (3,3 d)** | **104 h (4,3 d)** | 75 h (3,1 d) |
| hoch | 228 h | 117 h (4,9 d) | 153 h (6,4 d) | 115 h (4,8 d) |

**Die Gesamtschätzung liegt im Plan-Fall mit Zuschlag über 4 Tagen (104 h = 4,3 d) und im hohen Fall deutlich darüber (6,4 d).** Ohne Zuschlag sind es 3,3 d. Ich melde das, wie verlangt; **Sie kürzen**. Die Warteschlange läuft in der Reihenfolge der Prioritäten (siehe unten), der Schwanz (Priorität 4: 35 °C Rücklauf und A3, danach Priorität 3: DHN-A *measured*, 3 × 17,3 h) lässt sich ohne Umbau abschneiden. Kürzungsvorschläge nach Hebel: (i) DHN-A *measured* (Priorität 3) nur 4 h, spart 35 h Rechenzeit (zwei Läufe); (ii) 35 °C Rücklauf (zwei Läufe, 23 h) und A3 (8,6 h) weglassen, spart 32 h; (iii) die adaptive Regel streicht 8 h dort, wo S_T(4 h) schon kleiner ist als S_T(2 h), das ist im Plan bereits einberechnet (Spalte rechts). Die Rangfolge: Spur A: B1, B2, B4 (Teil B), Spur B: DHN-B (sechs Punkte, je 2,4 h); danach nimmt jede freie Spur den nächsten Punkt: DHN-A *lowered supply* 4 h, 1 h, 8 h → B5 und A2 → DHN-A *measured* → 35 °C Rücklauf und A3.


**MIP-Start aus der Nachbargröße ohne Code (nur gemeldet, nicht verwendet):**

- **DHN-B (Weg A, `mm_wega.py`):** möglich. `--seed <full_solution_dump.json>` (`mm_wega.py:74`, `:98–100`) setzt in Stufe 1 die Ein/Aus-Binären aus dem Seed fest (`CALION_WARMSTART_FIXBIN`, `calion/run/solver.py:874–885`) und löst das LP für die kontinuierlichen Größen; Stufe 2 startet vom Ergebnis. Der Seed ist heute der T0-Lauf derselben Heizkurve (`v14_queue.py:mm_seed`). Eine Nachbargröße als Seed wäre dieselbe Mechanik mit anderer Datei; die Variablennamen sind bei festem Entwurf gleich (keine Größenleiter).
- **DHN-A (Weg AB, `weg_ab.py`):** nicht ohne Code. `weg_ab.py` baut den Start aus den eigenen Monatsblöcken (`--start-mode full|binaries`, `weg_ab.py:392–442`), eine Seed-Datei ist nicht vorgesehen. Ein vollständiger Start (ohne FIXBIN) aus einer anderen Größe würde wegen der SOC-Schranken verworfen (anderes E), mit FIXBIN ginge es nur in einem getrennten Handlauf mit der Umgebungsvariablen `CALION_WARMSTART_DUMP`.
- **Warum nicht verwendet:** Der Auftrag verlangt „Methode wie die Basispunkte“; ein anderer Start ändert, welches Gap der Lauf erreicht, nicht den Wert, aber er macht Neuläufe der Nachbarn von der Reihenfolge abhängig. Entscheidung bei Ihnen.

## 0.6 Einspeiseleitungen DHN-A (Vorbedingung für Teil B)

**Weg.** Die Geschwindigkeitsgrenze ist im Code **global**: `network_manager.py:963–965` baut `enriched_config = {**pipe_dict, **safe_parameters, …}`, die globalen Parameter überschreiben den Eintrag der Leitung (`Stadtbach_topo.yaml:132, :134, :137`, 3,0 m/s). Eine Geschwindigkeit je Leitung gibt es nicht, der Weg ist wie im Auftrag `diameter_mm` der drei Leitungen (`pipe_pair.py:177, :184–190`: Innendurchmesser 0,94 · DN, Dichte 1000 kg/m³, Grenze v · A · ρ).

**Konfigurations-Diff** (`configs/paper_2/scenarios.yaml:1654–1691`, drei neue Szenarien; keine andere Zeile geändert, kein Modellcode):

| Leitung (Erzeuger) | Basis `Stadtbach_topo.yaml` | neu (× 1,58) | Massenstromgrenze vorher → nachher |
|---|---|---|---|
| `gtost_to_ost` (GT, 35 MW) | :315 DN350 | DN553 | 255,0 → 636,7 kg/s |
| `bmhkw_to_ost` (BCHP, 14,5 MW) | :322 DN250 | DN395 | 130,1 → 324,8 kg/s |
| `ava_to_ost` (WI, 45 MW) | :329 DN450 | DN711 | 421,6 → 1.052,5 kg/s |

Faktor auf den Massenstrom: 1,58² = **2,496** (Auftrag 2,5). Szenarien: `SB-S0-HK0-FL` (B1), `SB-S0-HK2-FL` (B2, B4), `SB-S1-HK2-FL` (B5); Entwürfe `output/v17/_designs/SB-*-FL.yaml`. U-Werte, Längen, alle anderen Leitungen unverändert. **Verzugsstufen** (`transport_delay`): vorher und nachher **τ = 0** („MILP linear delay τ=0, no delay applied“) für alle drei Leitungen.

**LP-Diff (Block Dezember, 744 h, vier Paare: B1, B2, B4, B5 jeweils Basis gegen -FL):** Zielfunktion und Ganzzahlmengen **identisch**, gleiche Zeilenzahl (778.232 / 778.232 / 781.952 / 778.229); **26.784 Zeilen und 14.136 Schranken** ändern sich, **alle** gehören zu den drei Leitungen (0 Treffer auf andere Leitungen). Familien: `pp_seg_ub/lb`, `pressure_drop_supply`, `pump_power`, `velocity_calc`, `P_pump`, `Q_consumer`, `Q_delivered`, `delta_p_*` und die Massenstromschranken. **Jahresebene (B2: `SB-HK2-WP0-T0-none` gegen `-FL`, 8.760 h):** 9.162.968 Zeilen in beiden Modellen, Zielfunktion und Ganzzahlmengen identisch, 315.360 Zeilen und 148.920 Schranken ändern sich (das sind 36 Zeilen je Stunde, 12 je Leitung), **0 außerhalb der drei Leitungen**.

**Ziel „Kapazität bei kleinster Stundenspreizung ≥ 1,25 × Nennleistung“** (`tables/nachtrag_feeder.csv`): erfüllt für alle drei Leitungen bei *measured*, 40 °C und 35 °C Rücklauf. **Nicht erfüllt: GT bei *lowered supply*** (kleinste Spreizung 15,0 K): Kapazität 39,98 MW gegen Ziel 43,75 MW (Verhältnis 1,14), 2.197 h unter dem Ziel; **0 h unter der Nennleistung** von 35 MW. Für das Ziel bräuchte die GT-Leitung bei 15 K den Faktor 2,73 (Durchmesser × 1,65, mindestens 16,4 K Spreizung). Der Auftrag legt den Faktor auf 2,5 für alle Läufe von Teil B fest; ich rechne damit und werte in Teil B aus, ob die GT-Leitung in B2 noch bindet (Stunden ≥ 99 %). Bindet sie in ≥ 50 h, melde ich das als verschobenen Engpass.

**B3: STOPP vor dem Lauf (Abweichung, nicht bitgleich).** `scenario_runner.py:778` verwendet die gemessene Vorlaufreihe 2025 nur bei `heat_curve_stage == "HK0"`. Eine neue Stufe (k = 1,0, T_VL,min 70 °C, max 122 °C, T_RL,c 45 °C, `scenarios.yaml:53ff`) liefert die Vorlauftemperatur aus der Heizkurve statt der Messreihe: **Mittel 84,3 °C gegen 99,9 °C gemessen (Differenz −15,6 K im Mittel, größte Abweichung 36,5 K, in 8.730 von 8.760 h um mehr als 0,5 K)**. Das ist nicht die gemessene Reihe, B3 wäre ein anderer Vorlauf als gefordert. Ziel „gemessener Vorlauf mit konstant 45 °C Rücklauf“ geht nur mit einer kleinen additiven Codeänderung (Entwurfsschlüssel in `scenario_runner.py`, wie `gasboiler_min_load` in v15: gemessene Vorlaufreihe der Stufe HK0 plus fester Rücklauf 45 °C; Modellschlüssel ändert sich, Bitgleich-Beleg der bestehenden Modelle nötig). **Ich habe den Code nicht angefasst und B3 nicht gestartet; B1, B2, B4, B5 laufen unabhängig.** Entscheidung bei Ihnen.


## 0.7 Speicher am Knoten stromab der Einspeiseleitungen (nur gelesen)

**Nein, das Laden aus Netzwasser wird nicht auf die örtliche Vorlauftemperatur begrenzt.** Die Ladung geht über die generische Knotenbilanz ohne Temperatur (`component_assembler.py:1620–1623`), die Entladeseite hat Maske beziehungsweise Nachheizung (`geometric_storage.py:642–658`, Standard *preheat*, Nachheizanteil > 0 in 45 von 8.760 h bei *lowered supply*), die Ladeseite hat nichts Entsprechendes. Ein Speicher an `j_ost` lüde also vollständig „aus Netzwasser“ mit voller ΔT_TES. Das stützt den Entscheid, Teil C nicht zu rechnen. Kein Lauf.

## 0.8 Bezugsbasis

Tabelle und Herleitung in `../v16/REPORT_v16_nachtrag.md` (a) und (b), Tabellen `tables/nachtrag_basis.csv`. Kurz: Vorlauf/Rücklauf/Spreizung (mittel, lastgewichtet, kleinste Stunde) für alle Stufen; Rücklauf bei *measured*: **DHN-A Messreihe** (61,5 °C, σ 3,3 K), **DHN-B konstant 63,6 °C**; mittlere Last **73,10 MW (DHN-A)** und **1,340 MW (DHN-B)** ohne Netzverluste, 75,34 und 1,617 MW mit Verlusten, gleiche Bilanzgrenze. **Bestätigt:** die Leiter von DHN-B (1,084 MW) stammt vom Bedarf ohne die zwei profilgefüllten Verbraucher (9,503 GWh = 11,74 × (1 − 0,191)).

## Solver-Einstellungen (aus den v14-Logs der Basispunkte; die neuen Punkte laufen über dieselben Treiber)

| | DHN-A Weg AB, Monatsblöcke | DHN-A Jahresschritt | DHN-B Weg A (Hub) |
|---|---|---|---|
| Treiber | `weg_ab.py --cap 0.25 --threads 16` | derselbe, Jahresschritt | `mm_wega.py --threads 16 --mipfocus 2 --total-limit 9000` |
| MIPFocus | 1 | 3 | Stufe 1: 1, Stufe 2: 2 |
| MIPGap | 1e-4 | 5e-4 | 5e-4 |
| TimeLimit | 3.600 s je Block | 14.400 s | Stufe 1 (feste Binäre) 900 s, Stufe 2 Rest von 9.000 s (7.491 bis 7.515 s) |
| Weitere | NumericFocus 2, Cuts 2, Heuristics 0,1, Threads 16 | NodefileStart 4 (Platte `output/v12/_nodefiles`), CALION_NO_SOLFILES=1 | dieselben |
| Start | HK0: `full` mit Rückfall `binaries`; HK2 und HK2RL35: `binaries` | | Seed = T0-Lauf derselben Heizkurve |

Umgebung: `CALION_RUN_TAG=v14`; Entlademodus nicht gesetzt (Standard *preheat*); Gaskessel-Mindestlast DHN-B 10 % aus der Konfiguration (kein Entwurfsschlüssel); `CALION_*`-Werte des Treibers (Obergrenzen, Referenz-Rücklauf) wie in den Basisläufen. Nicht die Config-Werte `MIPGap 0.005` / `TimeLimit 86400` (`Stadtbach_topo.yaml:932–933`). Toleranz `ok`: DHN-A 0,10 %, DHN-B 0,20 %; darüber `imprecise`, keine Wiederholung mit längerem Limit ohne Ihr Wort.

## Befund und Entscheidungen bei Ihnen

**Befund nach der Definition des Auftrags: keiner.** Entscheidungen und Hinweise für Sie:

1. **Laufzeit über 4 Tagen (0.5):** Plan-Fall 4,3 d mit Zuschlag. Soll ich kürzen, und wo? Mein Vorschlag, falls ja: DHN-A *measured* (Priorität 3) nur 4 h (spart 35 h) und 35 °C Rücklauf plus A3 weglassen (spart 32 h). Ohne Ihr Wort laufe ich die Prioritätenliste ab; ein Wort von Ihnen schneidet den Schwanz, ohne laufende Punkte zu verlieren.
2. **B3:** Codeänderung (additiver Entwurfsschlüssel in `scenario_runner.py`: gemessene Vorlaufreihe der Stufe HK0 mit festem Rücklauf 45 °C) erlauben? Sie ändert den Modellschlüssel, ich würde den Bitgleich-Beleg aller Basispunkte wiederholen (wie v15 für `gasboiler_min_load`). Ohne Ihre Freigabe bleibt B3 offen.
3. **GT-Leitung:** bei Faktor 2,5 verfehlt das Ziel bei 15 K; Faktor 2,73 (Durchmesser × 1,65) würde es erfüllen. Das wäre ein Wechsel für alle Läufe von Teil B, ich ändere ihn nicht ohne Ihr Wort. B2 zeigt, ob die GT-Leitung noch bindet.
4. **Adaptive Regel:** die Entscheidung „8 h entfällt“ treffe ich auf den TAC-Schranken der Läufe wie gerechnet (Anschluss 50 MW): LB_TAC(292 MWh) > UB_TAC(146 MWh). Variante (ii) verschiebt beide Seiten nur um die Differenz der genutzten Spitzen (D.2 weist beide aus). Bei DHN-B läuft 20 h immer (die Regel nennt 8 h).
5. **Paper 1:** Herkunft der 9,9 GWh nicht belegt (siehe `../v16/REPORT_v16_nachtrag.md`).

**Offen aus v16 (nicht von diesem Auftrag berührt):** Schriftwahl, Stilfreigabe, vier Entscheidungen, siehe `REPORT_v16_teilA.md` und `REPORT_v16_nachtrag.md`.
