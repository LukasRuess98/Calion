# REPORT v13.2 — Anbindung, Tankpreis im Code, zwei Neurechnungen, HK2-RL

Stand 2026-12-02. Auftrag: `docs/paper_2/agent_prompts/v13_2_Anbindung_HK2RL.md`. Dieser Teil ist der **Kurzreport nach Teil A/B, vor den Läufen**; der Abschnitt „Fortschritt" unten wird während der Läufe fortgeschrieben. Branch `p2_v9_consolidation`, jeder Teil sofort gepusht.

## Kurzfazit

- **Teil A fertig.** Tankpreis-Pfad korrigiert (Commit `5239ec3`), `cap_p`-Pfad erzwingt die ΔT-skalierte Grenze (`6523794`), 18 neue Tests (7 davon mit echtem Modell-Build, alle ohne Solve). **Ausrichtungstest 18 von 18 Fällen bestanden, Schlüssel `16deddabc055e45c`.** Die 3 Bilanztests ohne v9-Archivdatei überspringen jetzt mit Begründung; der Bilanztest für neue Läufe ist davon nicht berührt und belegt (A3).
- **Teil B fertig.** SB-HK2-Hub ist gültig (Spitze 120,2 / 127,0 MW ≤ 146 MW): Speicherwert Hauptvariante (ii) **[174,3; 212,9]** k€/a (WP0) und **[86,0; 130,5]** k€/a (WP8). Alle übrigen Punkte liegen unter ihrer wirksamen Grenze, nur die beiden SB-HK0-Hubs nicht (130,7 / 131,3 MW gegen 94,86 MW).
- **Standortvergleich bei HK2/WP8: Quelle höher, Intervalle getrennt** ([169,4; 223,6] gegen [86,0; 130,5]). Betrieblich spart der Hub mehr (B [420; 465] gegen [336; 390] k€/a), braucht aber 127 statt 42 MW Anschluss. Die Entscheidung kippt erst bei einem Anschlusspreis unter 5–22 k€/MW; die Bottom-up-Spanne der Konfiguration ist 22,2–34,2 k€/MW (Mitte 28,2, angesetzt). **C2 rechnet deshalb WP8-T146 an der Quelle.**
- **Wirksame Grenzen HK2-RL (aus dem echten Vorberechnungspfad des Laufs):** RL40 ΔT 49,0 K → Leitungsgrenze **169,21 MW**, RL35 ΔT 54,0 K → **186,48 MW**; beide über den 151,95 MW von HK2, wie erwartet. Die wirksame Betriebsgrenze bleibt **146 MW** (P/E-Kopplung greift vorher). Die 134,68 MW stammten aus dem fehlerhaften Testlauf mit fester Referenz 50 °C (A2).
- **Rangfolge der Standorte bei HK2/WP8 über den Anschlusspreis (ohne Solver, E8):** bei 22,1 / 28,2 / 76,3 k€/MW liegt die **Quelle höher** (Intervalle getrennt), bei 8,8 k€/MW sind die Intervalle **nicht getrennt**; die schärfere Differenz über die gemeinsame Referenz ([+13,2; +40,5] k€/a) spricht bei 8,8 für den Hub. Der Wechsel liegt also zwischen 8,8 und 22,1 k€/MW (B5).
- **I_S am Hub nur aus Punkten mit gleicher Anschlussleistung** (Regel des Autors, umgesetzt): HK2 beide Hubs 146 MW → I_S **[−113,4; −30,2]**, Substitute; HK0 bis C1 ungültig, danach beide 94,86 MW (B4).
- **Läufe in dieser Reihenfolge:** C1 (2 Punkte HK0-Hub, cap_p 94,86), **C3 (2 Punkte, Vergleich bei gleicher Anschlussleistung, neu)**, C2 (6 Punkte HK2-RL), zwei Spuren. Schätzung unten: **ca. 1,1 bis 1,6 Tage**.
- **Abweichungen/Hinweise** (Abschnitt unten): (1) additive Konfiguration für die HK2-RL-Stufen, damit ist die Prüfung A.4 nicht „nur Tankpreis und cap_p"; (2) C2 und C3-HK2 starten direkt im Binärmodus; (3) 151,95 MW ist die Leitungsgrenze von HK2, die Betriebsgrenze der Läufe ist 146 MW; (4) die Jahresfälle der Ausrichtungsprobe leiten T_RL,ref selbst ab (40,44 °C, immer so gewesen); die echten Läufe nicht.

## 0  Git

| Commit | Inhalt |
|---|---|
| `f3717cb` | Auftrag v13.2 abgelegt |
| `5239ec3` | A1: fester Tank degressiv bepreist (`geometric_storage.py`, +18 Zeilen) + Test |
| `6523794` | A2: `cap_p` der Festauslegung durch die ΔT-skalierte Grenze begrenzt (`scenario_runner.py`) + Tests |
| `a39241a` | B: Endtabelle mit ΔT-skalierter Grenze, SB-HK2-Hub, Standortvergleich |
| `640270d` | C2-Vorbereitung: additive HK2-RL-Stufen, Warteschlange, Vorab-Auswertung, Ausrichtungsfälle |
| `6f05310`, `e7b10d4` | Ausrichtungstest: Blockreferenz je Fall; Warteschlange: Startmodus je Teil |
| `f9231d1` | Bilanztest: archivierte Läufe ohne `balance_terms.json` überspringen; Nachweis für neue Läufe |
| `62a4d1f` | Auswertung: I_S nur bei gleicher Anschlussleistung; Standortrangfolge über den Anschlusspreis (E8) |
| *folgt* | C3 in der Warteschlange, Report, Tag `p2-v13-stufe1d` |

## A  Code

### A1  Tankpreis im Festauslegungspfad
`geometric_storage.py`: ein fester Tank (`investable=False`) fiel bisher in den alten Zweig α·V + β·N (1.200 €/m³ + 100 k€). Jetzt gilt dieselbe Kurve wie bei der investierbaren Leiter, `N·c0·((V/N)/v0)^b`, als Konstante (Modell bleibt linear).

Test (Build-Only, kein Solve; `tests/v12/test_v13_2_fixed_tank_price.py`): derselbe Lauf mit neuem und mit altem Tankpreis gebaut, der konstante Teil der Zielfunktion zurückgelesen.

| Fall | Ziel_neu − Ziel_alt | Tank-Annuität (degr.) − (alt) | Abweichung |
|---|---|---|---|
| SB-HK2-WP8-T146-hub, **volles Jahr** | −214.022,3011 € | −214.022,3011 € | **7·10⁻¹⁰ €** |
| SB-HK2-Hub, Wochenhorizont (168 h) | gleich, ×168/8760 | | < 1 € · 168/8760 |
| MM-HK2-Hub, Wochenhorizont | gleich, ×168/8760 | | < 1 € · 168/8760 |

Der lineare Teil der Zielfunktion (Betrieb) ist in beiden Builds identisch (gleiche Anzahl und Summe der Koeffizienten). Außerdem getestet: der Modellpreis ist genau die Kurve (`capex_raw`), 2,2- bis 4,1-mal billiger als der alte Ansatz; ein Config ohne `degressive` behält den alten Zweig. Vorhandene Läufe sind unberührt.

### A2  `cap_p` und die ΔT-skalierte Grenze
`_fixed_tes_power_mw` liest die Leitungsgrenze aus der Asset-Konfiguration, die `run_single_scenario` vorher mit ΔT/15 skaliert (v9 E2, Logzeile „hydraulic connection cap rescaled"), und lehnt Designwerte darüber ab. Ohne Wert in der Designdatei gilt die Grenze selbst.

| Stufe | ΔT_TES | Leitungsgrenze 51,8·ΔT/15 | P/E·E | wirksame Grenze |
|---|---|---|---|---|
| SB-HK0 | 27,47 K | 94,86 MW | 146 MW | **94,86 MW** |
| SB-HK2 | 44,00 K | 151,95 MW | 146 MW | **146 MW** |
| MM | 25,4 / 38,0 K | keine | 3,5 MW | 3,5 MW |

**Wirksame Grenzen der HK2-RL-Stufen** (Vorberechnungsschritt des Laufs, `CALION_PRECOMPUTE_ONLY`, also derselbe Pfad wie `refs.json` von Weg AB; ΔT_TES = 95 − T_RL,ref − 2·3 K, Grenze = 51,8·ΔT/15):

| Stufe | T_RL,ref | ΔT_TES | Leitungsgrenze | P/E·E | **wirksame Grenze** |
|---|---|---|---|---|---|
| SB-HK0 | 61,53 °C | 27,47 K | 94,86 MW | 146 MW | 94,86 MW |
| SB-HK2 | 45,0 °C | 44,00 K | 151,95 MW | 146 MW | 146 MW |
| **SB-HK2-RL40** | 40,0 °C | 49,00 K | **169,21 MW** | 146 MW | 146 MW |
| **SB-HK2-RL35** | 35,0 °C | 54,00 K | **186,48 MW** | 146 MW | 146 MW |

Beide HK2-RL-Grenzen liegen über 151,95 MW, weil ΔT_TES mit sinkendem Rücklauf steigt (Erwartung bestätigt). Der Wert 134,68 MW stammte aus dem fehlerhaften Testlauf, in dem die Blockfälle den Rücklauf fest auf 50 °C setzten (ΔT 39 K); er gehört zu keinem Lauf. Die Protokollzeile des echten RL40-Aufbaus im Ausrichtungstest (Jahresfall) nennt „rescaled 51.8 → 169.2 MW (ΔT 49,00 K)".

Tests (`test_v13_2_fixed_cap_power.py`): reine Funktion; zwei echte Builds durch die v9-E2-Skalierung (SB-HK0: Standard 94,86, 100 MW abgelehnt; SB-HK2: 146 angenommen, 150 abgelehnt). Der Test von v13.1 bleibt als Rückfall ohne ΔT erhalten (51,8).

### A3  Ausrichtungstest und weitere Tests
- Schlüssel des Modellcodes (`calion`, `configs/paper_2`, `scenario_runner.py`): **`16deddabc055e45c`** (HEAD `640270d` bzw. ohne Modelländerung danach). Der Schlüssel `c824a19015e3112f` aus Stufe 1c ist damit nicht mehr gültig, wie angekündigt.
- **Ausrichtungstest: bestanden, alle 18 Fälle** (SB-HK0/HK2, MM-HK0/HK2 je Jahr, Februar-Block, Dezember-Block, dazu die neuen Fälle SB-HK2-RL40 und SB-HK0-Hub), je 163–237 geprüfte Reihen, 0 Abweichungen; `output/v12/_align/16deddabc055e45c/summary.json`. Der Schlüssel bleibt `16deddabc055e45c`: danach änderte sich nur Code außerhalb von `calion`, `configs/paper_2`, `scenario_runner.py` (Skripte, Tests, Auswertung).
- **Festauslegungs- und Bilanztests:** `tests/v12` komplett grün bis auf drei Fälle von `test_b1_balance_check.py`, die jetzt **überspringen**: sie lesen archivierte Läufe (`output/v9/SB-S0-HK0-PIN0`, `output/v10/SB-REF-HK0`, `output/v9/MM-S0-HK0-PIN0`), die vor dem Export der Bilanzspezifikation gelöst wurden; ihre `balance_terms.json` gibt es nicht, der Test konnte für sie nie bestehen (vorher `FileNotFoundError`, nicht von dieser Änderung). **Neue Läufe sind nicht betroffen, belegt auf zwei Wegen:** (1) der neue Test `test_new_format_runs_balance_ok` prüft drei Läufe im neuen Format (SB-HK2-Quelle, SB-HK0-Hub, MM-HK2-Hub aus Stufe 1c): Status ok, R_abs_max < 10⁻⁶ MW (tatsächlich ca. 10⁻¹¹), Übereinstimmung mit `validation.json`; (2) jeder neue Lauf schreibt `system_balance` in `validation.json`, und die Auswertung der v13-Läufe (Teil D) prüft `balance_status == ok` für jeden neuen Punkt und bricht sonst ab (wird dort gebaut und getestet). Ergebnis: 6 bestanden, 3 übersprungen in dieser Datei.
- **Ausrichtungsprobe, Jahresfälle:** die Probe setzt dort keine Referenz und leitet T_RL,ref selbst ab (in allen Fällen 40,44 °C, auch bei den Schlüsseln früherer Stufen); die echten Läufe zeigen im Protokoll 61,53 °C (HK0) bzw. 45,00 °C (HK2). Das betrifft nur die Grenzberechnung der Probe, nicht den Zeitreihenvergleich; die tatsächlichen Grenzen stehen in der Tabelle oben (echter Vorberechnungspfad).

### A4  Prüfung Modelldiff gegen `p2-v12-stufe1c`
`git diff --stat p2-v12-stufe1c HEAD -- calion/models configs/paper_2`:

```
 calion/models/blocks/geometric_storage.py | 18 ++++++++++++++   (Tankpreis-Pfad)
 configs/paper_2/scenarios.yaml            | 57 ++++++++++++++++++++ (nur neue HK2-RL-Stufen und -Szenarien, 0 Löschungen)
```
`scenario_runner.py` (außerhalb der geprüften Pfade, aber Modellcode): nur `_fixed_tes_power_mw` und sein Aufruf (cap_p-Pfad). **Die Konfigurationsänderung ist nicht im Wortlaut der Prüfung** (siehe „Abweichungen"); ein Test beweist, dass jede vorhandene Stufe, jedes vorhandene Szenario und jeder andere Abschnitt von `scenarios.yaml` mit dem Tag identisch ist (`test_v13_2_hk2rl_stage.py`).

### A5  Tag
`p2-v13-stufe1d` auf den Commit mit diesem Report (nach dem Ausrichtungstest), vor dem Start von C1. Der Schlüssel `16deddabc055e45c` gilt für den Tag.

## B  Endtabelle, genutzte Spitze, Standortvergleich (ohne Solver)

Erzeugt von `scripts/paper_2/v12_eval.py`; vollständige Tabellen `docs/paper_2/agent_reports/v12/tables/endtabelle.md` (E1–E7). k€/a, Intervalle aus den zertifizierten Schranken.

### B1  SB-HK2-Hub, Varianten (ii) und (iii)

| WP | genutzte Spitze | A_tank | A_conn (ii) | Strafe | B | **S_T (ii)** Haupt | S_T (iii) | S_T (i) wie gerechnet | Punkt ohne Strafe | Break-even Tank [€/m³] |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 120,2 MW | 83,2 | 237,4 | 136,8 | [494,9; 533,5] | **[174,3; 212,9]** | [111,5; 150,2] | [−90,8; −52,1] | 347,2 | [1.065; 1.225] |
| 8 | 127,0 MW | 83,2 | 251,0 | 125,9 | [420,1; 464,7] | **[86,0; 130,5]** | [36,8; 81,3] | [−165,5; −121,0] | 247,6 | [699; 884] |

Variante (iii) bepreist die Anbindung an der ΔT-skalierten Leitungsgrenze 151,95 MW (ersetzt die 51,8 MW). Angesetzter Tank 344 €/m³ (degressiv) gegen 1.229 €/m³ (alt). Beide Punkte sind aufgelöst positiv; das Urteil „Speicher lohnt" gilt für (ii) und (iii). Die beteiligte Referenz (WP8-T0) ist `imprecise` (0,149 %), die Breite steckt in den Intervallen.

### B2  Genutzte Spitze gegen ΔT-skalierte Grenze, alle Speicherpunkte

| Netz | HK | WP | Standort | Spitze [MW] | wirksame Grenze [MW] | Reserve [MW] | Auslastung | Stunden > Grenze | gültig |
|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | 0 | hub | 130,7 | 94,86 | −35,8 | 138 % | 71 | **nein** |
| SB | HK0 | 8 | hub | 131,3 | 94,86 | −36,5 | 138 % | 66 | **nein** |
| SB | HK0 | 8 | Quelle | 24,9 | 94,86 | 69,9 | 26 % | 0 | ja |
| SB | HK2 | 0 | hub | 120,2 | 146,0 (Leitung 151,95) | 25,8 | 82 % | 0 | ja |
| SB | HK2 | 8 | hub | 127,0 | 146,0 (151,95) | 19,0 | 87 % | 0 | ja |
| SB | HK2 | 8 | Quelle | 42,3 | 146,0 (151,95) | 103,7 | 29 % | 0 | ja |
| MM | HK0 | 0 / 1 / 1 | hub / hub / Quelle | 3,1 / 3,2 / 1,1 | 3,5 | 0,4 / 0,3 / 2,4 | 89 / 90 / 30 % | 0 | ja |
| MM | HK2 | 0 / 1 / 1 | hub / hub / Quelle | 3,2 / 3,0 / 1,0 | 3,5 | 0,3 / 0,5 / 2,5 | 93 / 85 / 29 % | 0 | ja |

Die Spitze ist `max_t(Qc + Qd)` (ein gemeinsamer Anschluss). MM hat keine Leitungsgrenze; seine Obergrenze ist die P/E-Kopplung des Modells (3,5 MW), die Hubs sind dort zu 85–93 % ausgelastet.

### B3  Standortvergleich bei WP8 (Variante ii)

| Netz | HK | S_T Hub | S_T Quelle | Überlappung | Urteil | S_T(Hub) − S_T(Quelle) (gemeinsame Referenz) |
|---|---|---|---|---|---|---|
| SB | HK0 | **ungültig** (Spitze 131,3 MW > 94,86) | [154,3; 186,9] | – | nicht entscheidbar bis C1 | – |
| SB | HK2 | [86,0; 130,5] | [169,4; 223,6] | **nein** | **Quelle höher** | [−101,9; −74,6] |

Warum die Quelle bei HK2 gewinnt: der Hub spart im Betrieb mehr (B [420,1; 464,7] gegen [336,2; 390,4]), braucht aber 127,0 gegen 42,3 MW Anschluss (A_conn 251,0 gegen 83,6 k€/a, bei gleichem Tank 83,2 k€/a). Anschlusspreis, bei dem beide gleichauf liegen: **5,0 bis 21,6 k€/MW** (aus den B-Intervallen); angesetzt sind 28,2; die Bottom-up-Spanne der Konfiguration (AE2) reicht von 22,2 bis 34,2, wobei die Übertragung der Pumpen-/Armaturenkosten dort laut Konfiguration ungestützt ist. Innerhalb dieser Spanne bleibt die Quelle vorn. Für HK0 entscheidet erst der Neulauf von C1.

Für **C2 gilt damit: WP8-T146 an der Quelle** (HK2 getrennt, Quelle höher).

### B4  Interaktion I_S am Hub: nur aus Punkten mit gleicher Anschlussleistung
Regel (Auftragsantwort): I_S = TAC_W + TAC_T − TAC_0 − TAC_WT wird nur aus Punkten mit **identischem as-run cap_p** gebildet; dann heben sich Tank- und Anschlussannuität exakt auf, I_S ist preisunabhängig, und die Auswertung prüft die Gleichheit (`equal_cap`). Ein ungültiger Punkt oder ungleiches cap_p liefert kein I_S. Die bisherige Zeile „je Punkt an der genutzten Spitze bepreist" bleibt nur als Informationsspalte.

| Netz | HK | Standort | cap_p T / WT | I_S (gleiche Anschlussleistung) | Urteil |
|---|---|---|---|---|---|
| SB | HK2 | Hub | 146 / 146 MW | **[−113,4; −30,2]** | **Substitute** (die bisherigen Hubs haben dieselbe Kappung, passt) |
| SB | HK0 | Hub | 146 / 146 MW (alte, ungültige Läufe) | nicht gebildet | ungültig; nach C1 beide 94,86 MW |
| SB | HK0 / HK2 | Quelle | 146 / 146 MW | [297,6; 373,5] / [300,0; 426,6] | strukturell |
| MM | HK0 / HK2 | Hub | 3,5 / 3,5 MW | [−9,0; −7,1] / [−7,6; −5,5] | Substitute |

T-Punkt = WP0-T146-hub, WT-Punkt = WP8-T146-hub je HK-Stufe (wie im Auftrag); die Referenzen WP0-T0 und WP8-T0 tragen keinen Tank und keine Anbindung.

### B5  Rangfolge der Standorte bei HK2/WP8 über den Anschlusspreis (bestehende Läufe)
Preis aus der dokumentierten Spanne (8,8 / 22,1 Skalenregel, **28,2 angesetzt**, 76,3 obere Verankerung). Jeder Standort mit Tank degressiv und Anschluss an seiner eigenen genutzten Spitze (Hub 127,0 MW, Quelle 42,3 MW; die Spitze bleibt, nur der Preis variiert). k€/a.

| Preis [k€/MW] | S_T Hub | S_T Quelle | Urteil | S_T(Hub) − S_T(Quelle), gemeinsame Referenz |
|---|---|---|---|---|
| 8,8 | [258,6; 303,2] | [226,9; 281,2] | **nicht getrennt** | [+13,2; +40,5] (Hub höher) |
| 22,1 | [140,3; 184,8] | [187,5; 241,7] | **Quelle höher** | [−65,7; −38,4] |
| 28,2 | [86,0; 130,5] | [169,4; 223,6] | **Quelle höher** | [−101,9; −74,6] |
| 76,3 | [−342,1; −297,5] | [26,8; 81,0] | **Quelle höher** | [−387,4; −360,0] |

Bei 8,8 überlappen die Einzelintervalle (Hub und Quelle haben unterschiedliche Referenzen mit eigenen Breiten), die gemeinsame Referenz trennt dennoch: dann liegt der Hub vorn. Der Kipppunkt liegt zwischen 8,8 und 22,1 k€/MW, also unterhalb der gesamten Bottom-up-Spanne (22,2–34,2). Für SB-HK0 nicht entscheidbar (Hub ungültig bis C1); ab C3 und C1 kommt die Rangfolge mit den neuen Punkten (Teil D). Tabelle: `standort_vs_anschlusspreis.csv`, E8 in `endtabelle.md`.

## C3 (neu): Standortvergleich bei gleicher Anschlussleistung

Zwei zusätzliche Hub-Punkte, in der Warteschlange nach C1 und vor C2; Designdateien `output/v13/_designs/`:

| Punkt | cap_p | Herkunft | Start |
|---|---|---|---|
| `SB-HK2-WP8-T146-hub-cap42` (Szenario SB-S1-HK2) | **42,3269 MW** | genutzte Spitze des Quellpunkts HK2: max(Qc+Qd) = 42,326879325376 MW | direkt Binärmodus |
| `SB-HK0-WP8-T146-hub-cap25` (Szenario SB-S1-HK0) | **24,9403 MW** | genutzte Spitze des Quellpunkts HK0: max(Qc+Qd) = 24,940258134996 MW | Vollstart, Rückfall Binär (wie C1) |

Die Läufe runden `tes_power_mw` auf 4 Stellen; ich runde **auf**, damit die Lösung des Quellpunkts am Hub zulässig bleibt (Aufrundung 2·10⁻⁵ bzw. 4·10⁻⁵ MW). Methode wie C1 (Weg AB mit zweitem Durchgang, 0,10 %), Anbindung an der genutzten Spitze bepreist, Tank degressiv. Der Startmodus von C3-HK2 weicht vom Wortlaut „wie C1" ab (Begründung unter Abweichung 2).

## Vorab-Auswertung HK2-RL (nur Lesen/Rechnen, `hk2rl_preanalysis.md`)

Vorlauf ist bei beiden Rücklaufstufen die HK2-Heizkurve; der Boden T_VL ≥ T_RL + 15 K ist erfüllt (60 ≥ 55 / 50). Nichts neu optimiert.

| Größe | HK0 (Messung) | HK2 (RL 45) | HK2-RL40 | HK2-RL35 |
|---|---|---|---|---|
| Spreizung Ø / min / max [K] | 38,3 / 20,0 / 64,5 | 25,2 / 15,0 / 51,4 | 30,2 / 20,0 / 56,4 | 35,2 / 25,0 / 61,4 |
| Stunden ≥ 99 % m_max, mind. eine Einspeiseleitung | – | 4.608 | 0 (statisch) | 0 (statisch) |
| darunter ava / bmhkw / gtost | – | 3.186 / 3.024 / 168 | 0 / 0 / 0 | 0 / 0 / 0 |
| direkte Entladung erlaubt [h] (T_VL ≤ 92 °C) | 413 | 8.718 | 8.718 | 8.718 |
| Entladestunden des HK2-Quellenlaufs | – | 2.003 | nach dem Lauf | nach dem Lauf |
| ΔT_TES [K] | 27,47 | 44,00 | 49,00 | 54,00 |
| Anbindungsgrenze ΔT-skaliert [MW] | 94,86 | 151,95 | 169,21 | 186,48 |
| wirksame Grenze min(146, Leitung) [MW] | 94,86 | 146,00 | 146,00 | 146,00 |
| Tankvolumen 146 MWh [m³] | 5.530 | 3.452 | 3.100 | 2.813 |

Die Zahlen für RL40/35 bei den Einspeiseleitungen sind eine **statische Rechnung mit der Wärme des HK2-Laufs** (gleiche Wärme, größere Spreizung, kleinerer Massenstrom). Sie sagen, dass die HK2-Wärmeströme bei 40 °C Rücklauf in keiner Stunde mehr an der 99-%-Marke liegen; ein neu gelöster Lauf kann mehr Wärme durch die Leitungen schieben, die Zahl ist eine Untergrenze der Entlastung. Die Stundenzahl direkter Entladung ist für alle Rücklaufstufen gleich, weil der Vorlauf gleich ist; ob mehr oder weniger davon genutzt wird, zeigt erst der Lauf.

## Laufzeitschätzung

Gemessen an den Stufe-1c-Läufen (`runtime_s`, Weg AB): SB-HK0-Hub 5,8 h (WP0) und 9,7 h (WP8); SB-HK0-Quelle 18,1 h; SB-HK2: je 2,0 bis 4,4 h für WP0-T0, WP8-T0 und die Quelle. Dazu kommt bei Punkten mit abgelehntem Vollstart bis zu ein zusätzliches Jahr-Lösen.

| Teil | Punkte | Schätzung (Maschinenstunden) | Spur-Zeit (2 Spuren) |
|---|---|---|---|
| C1 | 2 (HK0-Hub WP0, WP8, Vollstart, Rückfall Binär) | 6–10 h je Punkt, 16–20 h | **6–10 h** (parallel) |
| C3 | 2 (HK2-Hub-cap42 direkt Binär; HK0-Hub-cap25 Vollstart) | HK2 3–6 h, HK0 8–18 h (der HK0-Quellpunkt brauchte 18,1 h), 11–24 h | läuft nach C1 auf den freien Spuren, **ca. 4–6 h und 8–18 h** |
| C2 | 6 (je RL-Stufe WP0-T0, WP8-T0, WP8-T146-Quelle), direkt Binärmodus | 4,4–6 h je Punkt, 26–36 h | **13–18 h** |
| gesamt | 10 | 53–80 h | **ca. 1,1 bis 1,7 Tage** (jede Spur nimmt den nächsten Punkt der Warteschlange, keine leere Spur; die Reihenfolge C1, C3, C2 bleibt) |

Risiken: Lizenzablehnung (wartet und wiederholt automatisch), Punkte über 0,10 % werden als `imprecise` markiert und nicht wiederholt, die andere Kontonutzung auf dem Server (Sitzung 2, ca. 38 GB RAM). Jede Spur nutzt 16 Kerne wie in Stufe 1c.

## Abweichungen und Hinweise

1. **Konfiguration für HK2-RL (additiv).** C2 braucht Stufen mit konstantem Rücklauf 40 und 35 °C. Es gibt dafür keinen Schalter, also neue Stufen `HK2RL40` / `HK2RL35` und vier Szenarien (`SB-S0/S3-HK2RL40/35`) in `scenarios.yaml`: 57 Zeilen hinzugefügt, 0 geändert; Stadtbach only. Damit ist die Prüfung A.4 dem Wortlaut nach („darf nur Tankpreis- und cap_p-Pfad betreffen") nicht erfüllt. Ich habe nicht gestoppt, weil die Zeilen eine direkte Folge des Auftrags (Entscheidung 4, Teil C2) sind und ein Test beweist, dass nichts Bestehendes berührt ist. Sag Bescheid, wenn du es anders wolltest; die C1-Läufe sind davon nicht betroffen.
2. **Startmodus C2 und C3-HK2.** Alle SB-HK2-Vollstarts wurden in Stufe 1c abgelehnt (McCormick-Untergrenze der Monatsblöcke gegen das Jahresmodell, mit dem Build-Only-Test bestätigt); die Ursache hängt nur an der Vorlaufreihe, die HK2-RL von HK2 erbt, und gilt ebenso für `SB-HK2-WP8-T146-hub-cap42`. Ein abgelehnter Vollstart kostet ein Jahr-Lösen (ca. 4 h). Beide starten deshalb **direkt im bereits genehmigten Binärmodus**, derselben Startmethode wie die HK2-Referenzpunkte; für C3-HK2 ist das eine Abweichung vom Wortlaut „Methode wie C1", die ich hiermit melde (nur der Startmodus, nicht Toleranz, zweiter Durchgang oder Deckel). C1 und C3-HK0 laufen mit Vollstart und Rückfall wie in Stufe 1c.
3. **151,9 MW gegen 146 MW.** Die Leitungsgrenze SB-HK2 ist 151,95 MW; die Betriebsgrenze der Läufe ist 146 MW, weil die P/E-Kopplung (1 MW je MWh) bei 146 MWh vorher greift. Variante (iii) bepreist die Leitungsgrenze (151,95), die Gültigkeitsprüfung nutzt die wirksame Grenze (146). Alle genutzten Spitzen liegen unter beiden.
4. **Ausrichtungstest.** Die Blockfälle setzten die Referenzrücklauftemperatur fest auf 50 °C; mit der ΔT-abhängigen Grenze wurde dadurch der Entwurf SB-HK2RL40 (146 MW) bei ΔT 39 K abgelehnt (Grenze 134,68). Die echten Weg-AB-Blöcke nutzen die Jahresreferenz; der Test nutzt jetzt den Jahresmittelwert je Fall (reine Teständerung, nicht im Modellschlüssel).
5. **Alte Läufe.** Die beiden SB-HK0-Hub-Läufe bleiben unverändert in `output/v12/stufe1/SB/`; jeder trägt eine Datei `INVALID_connection_gt_limit.txt` mit den Zahlen. Die neuen Läufe liegen in `output/v13/stufe1/SB/`.
6. **Ausrichtungsprobe (Jahresfälle).** Siehe A3: T_RL,ref wird dort selbst abgeleitet (40,44 °C), die Grenzen der echten Läufe stehen in der Tabelle in A2. Beim Start von C1 kontrolliere ich in `refs.json` und im ersten Protokoll die echten Werte (61,53 °C, Grenze 94,9 MW) und melde Abweichungen sofort.
7. **Aufrundung der cap_p-Werte von C3** auf die 4. Stelle (siehe C3).
8. **Nicht gestartet:** Stufe 2, MM-Neurechnungen, Neurechnung ungenauer Punkte, Läufe ohne Strafe.

## Fortschritt

| Zeit | Stand |
|---|---|
| 2026-12-02 23:49 | Tag `p2-v13-stufe1d` (Commit `deb418f`) gesetzt und gepusht. Warteschlange gestartet (Schlüssel `16deddabc055e45c`, 10 Punkte, Reihenfolge C1, C3, C2), Log `output/v13/_launch/stufe1d_queue.log`. Spur A: `SB-HK0-WP8-T146-hub` (CPUs 0–15), Spur B: `SB-HK0-WP0-T146-hub` (CPUs 16–31), Vollstart. RAM frei 107,6 GB, Platte 388 GB frei; die Prozesse der Sitzung 2 (anderes Konto, 36 GB) sind unberührt. |
| 2026-12-02 23:52 | Echte C1-Aufbauten kontrolliert: `refs.json` T_RL,ref = 61,529 °C (wie Stufe 1c), Protokoll „TES tes_sb = 146,00 MWh / **94,860 MW** at S1 (hub)", „rescaled 51.8 → 94.9 MW (ΔT 27,47 K)", Tank degressiv V = 5.530 m³ → 1.651.290 € (299 €/m³). Die Grenze und der Tankpreis gelten im echten Lauf. |

## Antworten auf die Rückfragen des Autors (2026-12-03)

### 1  Dokumentierte Preisspanne für den Anschluss (`storage_geometry.yaml`, Kopfkommentar zu `power_capex_eur_per_mw`)

Es gibt zwei Schichten, die der Report bisher vermischt hat:

| Schicht | Werte [k€/MW] | Status in der Datei | Quelle / Herleitung |
|---|---|---|---|
| Skalenregel (AD1/AD2, 2026-10-22) | LOW **8,8** · MID **22,1** · HIGH **76,3** | 8,8 und 22,1 laut AE2 **überholt** („SUPERSEDED“); 76,3 einzige *gemessene* Verankerung | HIGH = 70 €/kW (DEA Heating Installations, Kap. 203, Hausstation bei 320 kW, **nicht** auf MW-Größe skaliert) + 6,32 k€/MW Leitung (100 m); MID/LOW = angepasste Skalenregel, 31- bzw. 340-fach über die Daten hinaus extrapoliert |
| Bottom-up (AE2, 2026-10-22) | **22,2 – 34,2**, Mitte **28,2** (Standardwert) | gilt als Standardwert; Ergebnisachse ist laut Datei die Kostenvariation 0 / 10 / 25 / 50 / 100 / 280 k€/MW | Leitung 50–100 m (DEA Energy Transport 3.1, 1,7–3,5 k€/MW) + Pumpen/Armaturen/Druckhaltung/Regelung = 25 % „Ausrüstungsanteil“ der Pumpstation (KWW Technikkatalog 2026, Tab. 39) = 20,5–30,8 k€/MW. Die Datei nennt die Übertragung **ungestützt** und die **dominante Unsicherheit** |
| Stresstest | 280 | als Anschlusskosten zurückgezogen (AD1), nur Obergrenze eines Stresstests | DEA Transmission-Stationen, Übertragungsnetz-Schnittstelle |

Die Auftragsspanne 8,8 / 22,1 / 28,2 / 76,3 mischt also beide Schichten; sie ist die Spanne, die die Datei insgesamt dokumentiert. **Gleichstand Hub gegen Quelle bei HK2/WP8** (bestehende Läufe, gemeinsame Referenz, Differenz S_T(Hub) − S_T(Quelle) ist linear im Preis mit 5,93 k€/a je k€/MW, weil der Hub 84,7 MW mehr Spitze trägt):

| Preis | Aussage (zertifiziert) |
|---|---|
| ≤ **11,0** k€/MW | Hub höher |
| **11,0 bis 15,6** k€/MW | nicht getrennt (Gleichstand liegt hier) |
| ≥ **15,6** k€/MW | Quelle höher |

Der Gleichstand liegt damit **zwischen 8,8 und 22,1**, wie vermutet. **„Quelle besser“ ist robust über 22,1 bis 76,3 k€/MW, also über die gesamte AE2-Bottom-up-Spanne 22,2–34,2 und die HIGH-Verankerung; nicht robust bei 8,8** (dort Hub höher, +13,2 bis +40,5 k€/a). 8,8 ist aber der Wert, den die Datei selbst als überholt kennzeichnet. Die frühere Angabe „5,0 bis 21,6“ in B3 stammte aus den Einzelintervallen ohne gemeinsame Referenz; die Zahl 11,0 bis 15,6 ist die schärfere und ersetzt sie. C3 liefert den Vergleich bei gleicher Spitze (dann entfällt der Preiseffekt auf die Standortfrage).

### 2  Volumenfaktor (MWh → m³)

`V = E / (η_strat · ρ · c_p · ΔT_TES / 3,6·10⁶)` (`geometric_storage.py`, `_energy_coeff_mwh_per_m3`; Kommentar in `storage_geometry.yaml`: „Ladders are in USABLE ENERGY [MWh]; volumes are derived at the scenario's ΔT“).

| Größe | Wert | Ort |
|---|---|---|
| ρ | 971,8 kg/m³ (Heißwasser) | `calion/constants.py:127` |
| c_p | 4,189 kJ/(kg·K) | `calion/constants.py:130` |
| η_strat | **0,85** | `storage_geometry.yaml:49` |
| ΔT_TES | 95 − T_RL,ref − 2·3 K | v9 E2, Grädigkeit 3 K (v12) |

Nachrechnung 146 MWh: SB-HK0 (ΔT 27,47 K) Koeffizient 0,03106 MWh/m³ → roh **4.700 m³**, mit 0,85 **5.530 m³**; SB-HK2 (44 K) 2.934 → **3.452 m³**; RL40 (49 K) 2.635 → **3.100 m³**; RL35 (54 K) 2.391 → **2.813 m³**. Das stimmt mit den Läufen überein (5.530 / 3.452).

**Quelle von 0,85, ehrlich eingeordnet:** Der Kommentar in der Config nennt „Danish TTES/PTES monitoring, DEA Tech Data“ und beschreibt den Faktor als **nutzbaren Anteil von ρ·c_p·V·ΔT wegen Thermokline und Vermischung**. Es gibt **keinen Mindestfüllstand** im Speicherblock (Suche nach SOC-Untergrenzen im Block ohne Treffer); „Mindestfüllstand“ sollte im Methodenteil also nicht als Teil des Faktors genannt werden. Kapitel, Tabelle und Seite für 0,85 stehen **nirgends im Repository** (REPORT_v9 nennt nur die Quellenfamilie „DEA/Energinet Technology Data“, das DEA-PDF liegt nicht auf der Platte). Ich habe die Zahl daher **nicht gegen die Primärquelle geprüft** und sie sollte im Methodenteil bis zur Prüfung nicht als belegt geführt werden. Vorschlag: das Originaldokument von ens.dk (Technology Data – Energy storage, Kapitel Large TTES/PTES) laden und Kapitel und Tabelle nachtragen; die Rechnung braucht keinen Solver und stört die Warteschlange nicht. Der Faktor ist außerdem unabhängig von H/D (Limitation in MODEL_AND_DOE_CONTROL, AC2).
