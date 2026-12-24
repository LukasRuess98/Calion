**SPUR-STAND NACHTRAG (24.12.2026, 11:40):** Die Warteschlange (Manager PID 15588) hat keinen offenen Punkt mehr; es laufen die zwei letzten: CPUs 0–15 A1-P3 `SB-HK0-WP0-T292-hub` (seit 01.20 am 24.12., Weg AB) und CPUs 16–31 A1-P4 `SB-HK2RL35-WP0-T292-hub` (seit 10:18). Alle anderen Punkte der Reihe sind fertig und in `runs_v14.csv` (59 Läufe), keine STOP-Datei. Gesamtlast 13 % CPU, 117 GB RAM frei (beide Lanes noch im Modellaufbau, danach je 35–45 GB). Eine dritte Lane hätte nichts zu rechnen: der Plan ist abgearbeitet. Auswertung auf CPU 32, kein Solver.

**SPUR-STAND beim Schreiben (22.12.2026, 16:28, nach `stufe10_queue.log`):** Beide Lanes rechnen (Prozessprüfung 16:34, Gesamtlast CPU 49 %): CPUs 16–31 `MM-HK0-WP0-T2.7-hub` (Plan-Punkt A1-P1, Weg A, seit 16:08:28, Prozess 33184 → scenario_runner 87360), CPUs 0–15 B4 `SB-HK2-WP8-T0-none-FL` (Weg AB, seit 16:09:30, Prozess 16724 → scenario_runner 90736). B1 und B2 sind um 16:04/16:05 fertig und in `runs_v14.csv` eingetragen (adoptiert, nicht angefasst); der Warteschlangen-Manager (PID 15588) hat beide Lanes ohne Leerlauf neu belegt, keine STOP-Datei, freier RAM beim Start von B4 114 von 192 GB. Dieser Bericht hat keinen Solver benutzt; die Auswertungsskripte liefen auf CPU 32.

# v17.2 — Kurzbericht nach B1 und B2 (Stand 22.12.2026)

Geschrieben für: Lukas, als Antwort auf `v17_2_Antwort.md` (Punkte 3 und 6–9, ohne Solver). Alle Zahlen stammen aus Ergebnisdateien der Läufe und aus `runs_v14.csv`; Zuordnung der Pumpkosten und der Netzwasserladung ist ex post, keine Neurechnung. Tabellen: `docs/paper_2/agent_reports/v17/tables/v17_2_*.csv/.md`, Skript `scripts/paper_2/v17_teil2.py`, Tests `tests/v12/test_v17_teil2.py`. **Teil D (Gesamtauswertung) steht aus, STOPP danach.**

## 1. Ergebnis in Kürze

1. **B1 und B2 sind fertig.** B1 (gemessene Temperaturen, Einspeiseleitungen ×2,5) `ok` mit Breite 0,078 %; B2 (lowered supply, 45 °C Rücklauf) **`imprecise`, Breite 0,194 %** gegen 0,10 % Toleranz, nach der Regel nicht wiederholt. Beide endeten am Zeitlimit (Status `maxTimeLimit`, `compute_eff_s` 17 712 s bei B1 und 17 609 s bei B2).
2. **Die Leitungen binden nach der Weitung nicht mehr (Punkt 3).** In B2 stehen alle drei Einspeiseleitungen **0 Stunden** bei ≥ 99 % ihres Massenstromlimits (größte Auslastung WI 68 %, BCHP 71 %, GT 87 %); ohne Weitung waren es 3 146, 3 056 und 169 Stunden, 4 554 Stunden mit mindestens einer Leitung. Die Schwelle von 50 Stunden ist weit unterschritten, **eine Wiederholung mit Faktor 2,73 ist nicht nötig.** In B1: 0 Stunden, größte Auslastung 39/53/43 %.
3. **Vorläufiger Kausalbefund (Teil D folgt, B4/B5 fehlen noch):** Mit geweiteten Einspeiseleitungen sinken die Gesamtkosten bei lowered supply um **[1 081; 1 166] kEUR/a**, bei gemessenen Temperaturen nur um [56; 96] kEUR/a. Der nach Vorlauf-Absenkung zusätzliche Nachteil (lowered supply gegen gemessen, ohne Speicher, ohne Wärmepumpe) fällt von **[1,44; 1,50] auf [0,39; 0,45] Mio. EUR/a**. Der Transportkapazität lassen sich damit [0,98; 1,11] Mio. EUR/a zuordnen, knapp drei Viertel (rund 72 %). Wegen der Breite von B2 (0,19 %, rund 40–46 kEUR je Lauf) ist das ein Intervall, kein Punktwert; es bleibt vom Nullpunkt getrennt. Diese Zahlen sind eine Zwischenauswertung aus B1 und B2; die vollständige Auswertung gehört zu Teil D, B4/B5 fehlen.
4. **Pumpen (Punkt 6):** Der Pumpenstrom von DHN-A steigt von 2 275 MWh/a (gemessen) auf 6 314 MWh/a (lowered supply, 45 °C), die Pumpkosten von 270 auf 601 kEUR/a, also **+331 kEUR/a**. Nach der Weitung beträgt der Unterschied 456 kEUR/a (186 gegen 642 kEUR/a) und liegt damit in der Größe des verbleibenden Nachteils [390; 454] kEUR/a. Die Zuordnung ist ex post (Preis der Stunde), das ist ein Hinweis, kein Nachweis.
5. **Hub-Speicher und Netzwasser (Punkt 7):** 15–19 % der Ladung kommen aus Netzwasser; mit der tatsächlichen Spreizung sind bis zu 4 402 MWh/a weniger ladbar (11,9 % der Ladung bei lowered supply). Der davon abhängige Anteil des Betriebswerts B beträgt höchstens 67 kEUR/a bei B [522; 564] kEUR/a (lowered supply, 45 °C Rücklauf), also höchstens etwa 13 % von B.
6. **Belege (Punkt 8):** Bodentemperatur der Leitungsverluste konstant 10 °C; `consumer_min_temp_c` 70 °C ist keine Randbedingung, nur eine Warnung (Versorgungstemperatur liegt bei lowered supply in 4 652 Stunden darunter); wirksames h/d = 1,50 in beiden Netzen; Lade-/Entladewirkungsgrad DHN-B 0,98/0,98.

## 2. Punkt 3: Stunden bei ≥ 99 % je Einspeiseleitung

Tabelle `v17_2_linienstunden.csv`. Limit = `m_dot_max_kg_s` der Leitung im jeweiligen Lauf (in den -FL-Läufen mit Faktor 2,5).

| Lauf | WI h | BCHP h | GT h | irgendeine h | größte Auslastung WI / BCHP / GT | Netzverluste GWh/a |
|---|---|---|---|---|---|---|
| B1 Basis (gemessen) | 0 | 305 | 9 | 314 | 98 / 100 / 100 % | 19,7 |
| B1 geweitet | 0 | 0 | 0 | 0 | 39 / 53 / 43 % | 19,7 |
| B2 Basis (lowered supply) | 3 146 | 3 056 | 169 | 4 554 | 100 / 100 / 100 % | 13,2 |
| B2 geweitet | 0 | 0 | 0 | 0 | 68 / 71 / 87 % | 13,2 |
| B4 Basis (HP 8 MW) | 3 217 | 2 913 | 169 | 4 586 | 100 / 100 / 100 % | 13,2 |
| B5 Basis (Hub 146 MWh) | 3 803 | 3 364 | 173 | 4 987 | 100 / 100 / 100 % | 13,2 |

Die Netzverluste sind in Basis und geweitetem Lauf gleich (19,7 und 13,2 GWh/a); die Weitung der drei Leitungen ändert die Verlustwärme im Modell nicht. B4 und B5 geweitet fehlen noch (B4 läuft, B5 steht in der Warteschlange).

## 3. Punkt 6: Pumpenstrom, Pumpkosten, bindende Druckgrenzen

**T0-Läufe (ohne Speicher, ohne Wärmepumpe).** Kosten = Energiepreis (Verkaufspreis max(Day-ahead, 0) in Stunden ohne Netzbezug, sonst Day-ahead + 61,6 EUR/MWh Netzentgelt) plus Leistungspreis (Spitze des Netzbezugs mit minus ohne Pumpe, × 127 240 EUR/MW/a).

| Lauf | Pumpe MWh/a (Leitungen + Stationen) | Anteil Jahreswärme | Energie kEUR/a | Leistung kEUR/a | gesamt kEUR/a | Stationsgrenze bindend, Stunden (irgendein Knoten) | Erzeugerhub bindend |
|---|---|---|---|---|---|---|---|
| DHN-A gemessen | 2 275 (1 927 + 348) | 0,36 % | 253 | 17 | **270** | 7 781 | 0 h |
| DHN-A lowered supply, 45 °C | 6 314 (5 776 + 538) | 0,99 % | 601 | 0 | **601** | 4 180 | 0 h |
| DHN-A lowered supply, 40 °C | 4 184 (3 738 + 446) | 0,65 % | 460 | 29 | **489** | 3 099 | 0 h |
| DHN-A lowered supply, 35 °C | 2 857 (2 475 + 382) | 0,45 % | 317 | 22 | **340** | 8 020 | 0 h |
| DHN-B gemessen | 25,5 (14,6 + 10,9) | 0,22 % | 3,7 | 0,0 | **3,8** | 5 302 | 0 h |
| DHN-B lowered supply | 21,1 (11,2 + 10,0) | 0,18 % | 3,1 | 0,0 | **3,1** | 5 605 | 0 h |

- „Stationsgrenze“ = Druckdifferenz an einer Übergabestation gleich ihrem Mindestwert (DHN-A 0,7 bar, `Stadtbach_topo.yaml:141`; DHN-B 0,6 bar, `Memmingen_P2_base.yaml:75`). Fünf Knoten von DHN-A binden jeweils mindestens eine Stunde (vier bei 40 °C), bei DHN-B acht. Die Druckschlupfkosten im Modell sind bei DHN-A 0 EUR, bei DHN-B 746 EUR (gemessen) und 78 EUR (lowered supply) im Jahr, also vernachlässigbar. Die erste Fassung der Auswertung hatte für DHN-B die 0,7 bar von DHN-A verwendet und 8 760 Stunden ausgewiesen; das ist korrigiert (Test dazu in `test_v17_teil2.py`).
- Die **Erzeugerseite (Förderhöhe = 2 × Sollwert) bindet in keinem Lauf eine Stunde.** Die hydraulische Grenze, die in DHN-A greift, ist die Mindestdifferenz an den Stationen.
- Der mittlere Strompreis der Pumpstunden liegt bei 95–111 EUR/MWh (DHN-B 146 EUR/MWh).

**Teil B (Basis gegen geweitet, Einspeiseleitungen ×2,5).** Effekt der Transportkapazität = TAC-Differenz (Basis minus geweitet, positiv = Weitung spart); „ohne Pumpkostenänderung“ = TAC-Differenz plus Zunahme der Pumpkosten.

| Paar | Pumpe Basis → geweitet MWh/a | Pumpkosten Basis → geweitet kEUR/a | TAC-Differenz kEUR/a | Effekt ohne Pumpkostenänderung kEUR/a |
|---|---|---|---|---|
| B1 gemessen | 2 275 → 1 526 | 270 → 186 | [56; 96], aufgelöst | **[−27; 13], nicht aufgelöst** |
| B2 lowered supply | 6 314 → 5 538 | 601 → 642 | [1 081; 1 166], aufgelöst | **[1 122; 1 207], aufgelöst** |
| B4 lowered supply, HP 8 MW | 6 180 (Basis) | 688 (Basis) | steht aus (B4 geweitet läuft) | |
| B5 lowered supply, Hub 146 MWh | 6 448 (Basis) | 620 (Basis) | steht aus | |

- Bei **gemessenen** Temperaturen entspricht der Gewinn der Weitung (56–96 kEUR/a) der Pumpenersparnis (83 kEUR/a); ohne die Pumpkostenänderung bleibt [−27; 13] kEUR/a, nicht aufgelöst.
- Bei **lowered supply** spart die Weitung 1,08–1,17 Mio. EUR/a **trotz** um 41 kEUR/a höherer Pumpkosten (der Leistungspreis wird aktiv, 23 kEUR/a, und die Pumpstunden liegen in teureren Stunden). Der Effekt ohne die Pumpkostenänderung ist [1 122; 1 207] kEUR/a.
- Bindende Stationsdruckgrenze in Basis- und geweiteten Läufen: B1 7 781 → 5 217 h, B2 4 180 → 5 839 h, im Hub-Lauf (B5 Basis) nur 34 h.

## 4. Punkt 7: Ladung des Hub-Speichers aus Netzwasser

Tabelle `v17_2_ladung_netzwasser.csv`, DHN-A, Hub 146 MWh, ohne Wärmepumpe. Als Netzwasserladung gilt die Ladung, die über die Erzeugung am Hubknoten hinausgeht (Spalte `Ladung_ueber_Ortserzeugung`); sie wird mit der Spreizung bewertet, die das Netzwasser in der Stunde wirklich hat.

| Stufe | Ladung MWh/a | aus Netzwasser | mittlere Spreizung des Netzwassers | Stunden mit Faktor < 1 | weniger ladbar MWh/a (Anteil der Ladung) | B-Anteil, der davon abhängt kEUR/a |
|---|---|---|---|---|---|---|
| gemessen | 26 895 | 4 194 MWh (15,6 %) | 28,2 K (Speicher 27,5 K) | 503 | 87 (0,3 %) | 0 bis 1,3 |
| lowered supply, 45 °C | 36 903 | 6 972 MWh (18,9 %) | 16,2 K (Speicher 44,0 K) | 1 495 | 4 402 (11,9 %) | 0 bis 67 |
| lowered supply, 35 °C | 30 844 | 4 718 MWh (15,3 %) | 25,3 K (Speicher 54,0 K) | 958 | 2 509 (8,1 %) | 0 bis 35 |

Annahme der B-Spanne: untere Grenze 0 (die fehlende Netzwasserladung wird in anderen Stunden aus den Erzeugern am Hub nachgeholt), obere Grenze B × Anteil. B ist hier der Betriebswert des Hub-Speichers (S_T plus Speicher- und Anschlussannuität) aus Teil A; die Wirkung auf das Urteil über den Speicher ist erst in Teil D mit dem vollen Intervall zu bewerten.

## 5. Punkt 8: Belege

1. **Bodentemperatur der Leitungsverluste:** Regression der Netzverluste auf Vor- und Rücklauftemperatur mit und ohne Außentemperatur im Lauf DHN-A gemessen ergibt R² = 1,0 in beiden Fällen; der Koeffizient der Außentemperatur ist 0 (−2,7·10⁻¹⁷; bei Außenluft wären −0,032 zu erwarten), die abgeleitete Bodentemperatur 10,06 °C (`v17_2_belege.json`). Konfiguration: `ground_temp_c: 10` (`Stadtbach_topo.yaml:94`, `Memmingen_P2_base.yaml:103`). Die Verluste sehen also **keine Außentemperatur**.
2. **`consumer_min_temp_c` 70 °C:** wird im Modell nur als Nachprüfung benutzt (`scenario_runner.py:724–737`, `calion/utils/heizkurve.py:96`): bei Unterschreitung gibt es eine Warnung „CONSUMER TEMP VIOLATION“, keine Randbedingung (Konfiguration `Stadtbach_topo.yaml:96`, DHN-B 73,6 °C in `Memmingen_P2_base.yaml:110`). In den Läufen lowered supply sinkt die Vorlauftemperatur bis auf 60,0 °C (am fernsten Verbraucher 59,94 °C); sie liegt in **4 652 Stunden** (am fernsten Verbraucher 4 697) unter 70 °C; bei gemessenen Temperaturen nie (Minimum 87,4 °C). Das gilt gleich für die T0-Läufe mit 45, 40 und 35 °C Rücklauf. Die Absenkung wird also nicht durch die Mindesttemperatur der Verbraucher begrenzt.
3. **Wirksames h/d:** DHN-A Hub-Speicher 3 452 m³ bei 21,46 m Höhe ergibt einen Durchmesser von 14,31 m und h/d = 1,4995; DHN-B 573 m³ bei 11,80 m: h/d = 1,5001. Das Modell setzt in beiden Netzen 1,5 (`r_hd`), ein Tank.
4. **Wirkungsgrad DHN-B:** `eff_charge` 0,98 und `eff_discharge` 0,98 (`Memmingen_P2_base.yaml:555–556`), Standverlust 0,9999 je Stunde; DHN-A identisch (`Stadtbach_topo.yaml:824–826`).

## 6. Punkt 9 (nur Bericht): Portfolio und Preise DHN-A mit Fundstelle

Datei `configs/paper_2/Stadtbach_topo.yaml`:

| Anlage (Pseudonym) | Daten | Zeile |
|---|---|---|
| `hkw` (GCHP, Gas-KWK am Hub) | 127 MW thermisch, η_th 0,743, η_el 0,177, Mindestlast 0,1, O&M 2 500 EUR/MW/a, 1,9 EUR/MWh | 547–563 |
| `gtost` (GT) | 35 MW, η_th 0,466, η_el 0,36, 6,18 EUR/MWh | 565–576 |
| `bmhkw` (BCHP) | 14,5 MW, Biomasse, η_th 0,485, η_el 0,177, 60 000 EUR/MW/a | 578–599 |
| `ava_feed` (WI) | 45 MW, Abwärme, η = 1,0 | 602–607 |
| `hws_boiler`, `hww_boiler` (GB) | 32 MW und 104 MW, Gas, η 0,936 / 0,924 | 609–633 |
| `p2h_existing` (EB, Bestand) | 9,9 MW, η 0,99 | 635–647 |
| `hp_sb` (HP, investierbar) | CAPEX 1,3 Mio. EUR/MW (Z. 691), Lebensdauer 20 a, O&M 3 000 EUR/MW/a, 2,5 EUR/MWh, bis 50 MW | 658–714 |
| `ek_sb` (EB, investierbar) | CAPEX 150 000 EUR/MW (Z. 727), Lebensdauer 20 a, bis 50 MW | 716–739 |
| Speicher (`tes_sb`) | Wirkungsgrade 0,98/0,98, Standverlust 0,9999, Zyklenstrafe 2 EUR/MWh | 824–836 |
| Knotenzuordnung | Hub: hkw, p2h_existing, ek_sb, hp_sb, tes_sb; je ein Knoten für gtost, bmhkw, ava_feed, die beiden Boiler an `j_pss` und `j_psw` | 149–191 |
| Preise | Netzentgelt 61,6 EUR/MWh (885), Leistungspreis 127 240 EUR/MW/a (890), Gas 58,6 (894), Biomasse 20,0 (897), Abwärme 10,0 (902), CO₂ 100 EUR/t (908), Wärmeabfuhr 5 EUR/MWh (913) | 885–913 |

Summe der Bestandsanlagen (ohne investierbare HP und EB): 127 + 35 + 14,5 + 45 + 32 + 104 + 9,9 = 367,4 MW thermisch; davon Gaskessel (GB) 32 + 104 = 136 MW. Die Spitzenlast und der Vergleich mit Angaben aus dem Review-Paper sind in diesem Bericht nicht geprüft.

## 7. Offene Punkte

1. **B2 ist `imprecise` (0,194 %).** Das Intervall der TAC-Differenz [1 081; 1 166] enthält die Breite bereits; ein Nachlauf mit längerem Limit würde nur das Intervall verengen, nicht verschieben. Nicht wiederholt, wie angeordnet.
2. **Pumpkosten sind ex post zugeordnet** (Preis der Stunde, Leistungsspitze mit/ohne Pumpe), keine Neuoptimierung; der Vergleich „verbleibender Nachteil ≈ Pumpkostenunterschied“ (456 kEUR/a gegen [390; 454]) ist eine Größenordnung, kein Beweis.
3. **Unveränderte Verlustwärme** zwischen Basis und geweitetem Lauf: ob das Modell die Leitungsverluste der Einspeisungen nicht aus dem Durchmesser ableitet, habe ich nicht geprüft.
4. **Noch ausstehend:** B4 und B5 geweitet, dann die DHN-B-Reihe (sechs Punkte), DHN-A lowered 4/1/8 h, A2, DHN-A gemessen 4 h und 35 °C 4 h, danach Teil D (`v17_eval.py`, `REPORT_v17_teilD.md`), STOPP nach Teil D.

## 8. Nachtrag 24.12.2026: B4 und B5 mit geweiteten Einspeiseleitungen

B4 (`SB-HK2-WP8-T0-none-FL`) und B5 (`SB-HK2-WP0-T146-hub-FL`) sind fertig: B4 `imprecise` (Breite 0,156 %, nicht wiederholt), B5 `ok` (0,047 %). Die Tabellen `v17_2_teil_b_effekt`, `v17_2_pumpen_teil_b` und `v17_2_linienstunden` sind neu gerechnet (Skript `v17_teil2.py --only pumps,lines`, CPU 32).

| Paar | TAC-Differenz Basis − geweitet kEUR/a | Pumpe MWh/a Basis → geweitet | Pumpkosten kEUR/a Basis → geweitet | Effekt ohne Pumpkostenänderung kEUR/a | Stationsgrenze bindend, Stunden Basis → geweitet |
|---|---|---|---|---|---|
| B4 lowered supply, HP 8 MW | [895; 964], aufgelöst | 6 180 → 5 473 | 688 → 623 | [831; 899], aufgelöst | 5 087 → 6 046 |
| B5 lowered supply, Hub 146 MWh | [1 022; 1 036], aufgelöst | 6 448 → 5 595 | 620 → 641 | [1 043; 1 057], aufgelöst | 34 → 3 526 |

- **Leitungsstunden:** In B4 und B5 geweitet 0 Stunden bei ≥ 99 % je Leitung; größte Auslastung 68 / 71 / 87 % (WI / BCHP / GT), gleich wie in B2 geweitet. Das ist plausibel: in der Spitzenstunde laufen die drei Anlagen bei gleicher Temperaturlage mit Volllast, der Massenstrom ist dann durch Leistung und Spreizung festgelegt. Die Weitung ist in allen vier Läufen ausreichend, der Faktor 2,5 bleibt.
- **Pumpkosten:** Die Weitung senkt den Pumpenstrom in allen vier Paaren (−0,7 bis −0,9 GWh/a bei lowered supply). Die Pumpkosten sinken nur bei gemessener Temperatur (B1) und mit Wärmepumpe (B4); in B2 und B5 steigen sie leicht, weil der Leistungspreis aktiv wird (23 kEUR/a) und die Pumpstunden teurer liegen.
- **Zwischenauswertung Teil D (`v17_eval.py`, noch nicht abgeschlossen, Tabellen D1–D7 sind Zwischenstände):** Der Nachteil von lowered supply gegenüber gemessen ohne Speicher beträgt mit Engpass [1 439; 1 500] kEUR/a und ohne Engpass [390; 454] kEUR/a; der Anteil am Engpass liegt bei 68–74 % (Tabelle `teil_b_nachteil`). Wärmepumpenwert bei lowered supply [779; 851] mit Engpass gegen [580; 661] ohne Engpass; Speicherwert (Hub 146 MWh) [340; 382] gegen [238; 295]. Alle vier Intervalle sind gegen null aufgelöst, an den Intervallmitten sinkt der Wärmepumpenwert ohne Engpass um 194 kEUR/a (24 %) und der Speicherwert um 95 kEUR/a (26 %).
- **Offen:** Teil D wird abgeschlossen, sobald A1-P3 und A1-P4 fertig sind (nach den Rechenzeitvorlagen 17,3 h für gemessen und 11,7 h für 35 °C Rücklauf voraussichtlich gegen 19 Uhr und 22 Uhr des 24.12.); danach STOPP.
