# REPORT v13.2 — Anbindung, Tankpreis im Code, zwei Neurechnungen, HK2-RL

Stand 2026-12-02. Auftrag: `docs/paper_2/agent_prompts/v13_2_Anbindung_HK2RL.md`. Dieser Teil ist der **Kurzreport nach Teil A/B, vor den Läufen**; der Abschnitt „Fortschritt" unten wird während der Läufe fortgeschrieben. Branch `p2_v9_consolidation`, jeder Teil sofort gepusht.

> **WARNUNG 2026-12-04 (Abschnitt 12): Alle Läufe dieser Kampagne haben mit Eingangsdaten gerechnet, die jeweils 3 Stunden konstant sind.** Bedarf, Strompreis, CO₂, Außentemperatur und Abwärme stammen nur aus den Stunden 0, 3, 6 … 21. Alle Zahlen in den Abschnitten unten sind davon betroffen. Zusätzlich liefert die WP am Quellstandort Wärme über die Abwärmegrenze hinaus (Abschnitt 14). Außerdem enthält die Memmingen-Datei die Wetter- und Abwärmereihen von Stadtbach (Abschnitt 12, bitte prüfen). Vor jeder Verwendung im Paper ist eine Entscheidung nötig.

## Kurzfazit

- **Abschluss 05.12.: alle 10 Läufe fertig, Teil D in Abschnitt 16, danach STOPP.** Die Punkte darunter sind der Stand vor den Läufen.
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
| 2026-12-03 00:36 | Beide C1-Spuren lösen (Monatsblöcke, Spur A m01 bei Lücke 0,03 %, Spur B m02 bei 0,02 %), je ca. 6 GB, 92,6 GB RAM frei, keine Eingriffe in die Warteschlange. Antworten zu Mindestfüllstand, IIS und η_strat: Abschnitte 3–6; Code und Tests (28 grün) committet. |
| 2026-12-03 | Entscheidung des Autors: η_strat = 0,85 bleibt Basis; DEA-Tankpreis (213 €/m³ bei 5.530 m³) als Sensitivitätsspalte ohne Solver ergänzt (Abschnitt 7, 30 Tests grün). Warteschlange unberührt. |
| 2026-12-03 15:08 | Jahresschritt SB-HK0-WP0-T146-Hub: „Out of memory in LP reader“ (fremde Prozesse belegten den Speicher), Monate gültig; Warteschlange ging weiter (Abschnitt 8). |
| 2026-12-03 20:12 | Fortsetzung des Jahresschritts abgeschlossen (Breite 0,158 %). |
| 2026-12-03 22:40 | SB-HK0-WP8-T146-Hub fertig (0,173 %): **C1 abgeschlossen**. |
| 2026-12-04 03:15 | C3 SB-HK2-WP8-T146-Hub-cap42 fertig (0,051 %). |
| 2026-12-04 07:55 | C2 SB-HK2RL40-WP0-T0 fertig (0,095 %). |
| 2026-12-04 10:40 | Laufen: SB-HK2RL40-WP8-T0 (Jahresschritt), SB-HK0-WP8-T146-Hub-cap25 (Monat 7 von 12). C1-Bericht siehe Abschnitt 8. |
| 2026-12-04 10:48 | Zwei Schutzregeln aktiv (Abschnitt 9), Commit `2c5dcd0`. |
| 2026-12-04 11:00 | HK2-RL zerlegt und Ladequellen ausgewertet, ohne Solver (Abschnitte 10 und 11). SB-HK2RL40-WP8-T0 im Jahresschritt; cap25: Monate 1–6 von 12 fertig. |
| 2026-12-04 12:00 | Zusagelimit-Regel vom Autor bestätigt. Eingangsdatenfehler gefunden (Abschnitt 12), COP-Kopplung (13), Durchleiten (14), Zeitprotokoll (15). Wächter mit neuem Protokoll neu gestartet (11:49). Warteschlange läuft unverändert, Entscheidung offen. |
| 2026-12-04 12:50 | `SB-HK2RL40-WP8-T0-none` fertig (0,123 %, ungenau); `SB-HK2RL35-WP0-T0-none` läuft seit 12:37. cap25: Monate 1–8 von 12 fertig. |
| 2026-12-04 21:00 | `SB-HK0-WP8-T146-hub-cap25` fertig (0,153 %, ungenau): C3 vollständig. `SB-HK2RL35-WP0-T0-none` fertig (0,090 %). Es laufen `SB-HK2RL35-WP8-T0-none` und `SB-HK2RL40-WP8-T146-source`; danach fehlt noch `SB-HK2RL35-WP8-T146-source`. |
| 2026-12-04 22:18 | `SB-HK2RL35-WP8-T0-none` fertig (0,121 %, ungenau). |
| 2026-12-05 18:29 | `SB-HK2RL35-WP8-T146-source` fertig (0,502 %, ungenau). |
| 2026-12-05 19:14 | `SB-HK2RL40-WP8-T146-source` fertig (1,158 %, ungenau): **C2 vollständig.** Warteschlange leer (19:16), Wächter beendet. |
| 2026-12-05 | Teil D ausgewertet (Abschnitt 16). **STOPP laut Auftrag.** |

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

**Quelle von 0,85, ehrlich eingeordnet:** Der Kommentar in der Config nennt „Danish TTES/PTES monitoring, DEA Tech Data“ und beschreibt den Faktor als **nutzbaren Anteil von ρ·c_p·V·ΔT wegen Thermokline und Vermischung**. **Korrektur (2026-12-03):** Meine erste Fassung dieses Absatzes behauptete „es gibt keinen Mindestfüllstand im Speicherblock“. Das war **falsch** (ich hatte nur nach `soc_min`/`min_soc` gesucht, der Parameter heißt `e_min_fraction`). Beleg und Einordnung stehen in Abschnitt 3. Die Prüfung gegen das DEA-Original steht in Abschnitt 5: **0,85 steht dort nicht**, gilt also als **Annahme**. Der Faktor ist außerdem unabhängig von H/D (Limitation in MODEL_AND_DOE_CONTROL, AC2).

### 3  Mindestfüllstand: Beleg (SB und MM, Festauslegung) und Korrektur der Aussage vom 12.11.

**Ja, beide Speicher haben eine untere Füllstandsgrenze von 5 % der nutzbaren Energie.** Der Faktor η_strat und die Grenze sind zwei getrennte Parameter.

| Beleg | Ort |
|---|---|
| Parameter und Standardwert 0,0 (aus) | `calion/models/blocks/geometric_storage.py:143` (Konstruktor), `:204` (`self.e_min_fraction`) |
| Einlesen aus der Config | `calion/models/component_assembler.py:1504` (`p.get("e_min_fraction", 0.0)`), `:1550` (Übergabe an den Block) |
| Ungleichung je Stunde `E[t] ≥ e_min_fraction · E_max` | `geometric_storage.py:626-629` (Zeilen `{comp}_soc_lo`) |
| Dasselbe für den freien Anfangsfüllstand `E0 ≥ e_min_fraction · E_max` | `geometric_storage.py:599-600` (`{comp}_soc_lo_0`) |
| SB: `e_min_fraction: 0.05` | `configs/paper_2/Stadtbach_topo.yaml:835` (Block `tes_sb`) |
| MM: `e_min_fraction: 0.05` | `configs/paper_2/Memmingen_P2_base.yaml:559` (Block `tes_main`) |
| Kommentar dort | „5% is a generic literature range (typically 5-10%), not a measured value for this specific tank“ |
| Im erzeugten Modell | Zeilen `c_u_tes_main_soc_lo_0_` und `c_u_tes_main_soc_lo(1..168)_` in der LP-Datei des MM-Wochenmodells (169 Zeilen) |

`E_max` ist die **nutzbare** Energie (η_strat steckt schon im Energiekoeffizienten, siehe 2). Der Betriebsbereich ist daher **5 bis 100 % der nutzbaren Energie**, bei 146 MWh also 7,3 bis 146 MWh (**138,7 MWh** schaltbar), bei 14 MWh 0,7 bis 14 MWh (13,3 MWh). Die Grenze wirkt in den gelösten Läufen: Aus den Lösungsdateien (`stitched/full_solution_dump.json`, Jahr, 8.760 h) neu gerechnet, ist der Minimalfüllstand in **jedem** gelösten Speicherpunkt genau 5,0 % (7,3 MWh bzw. 0,7 MWh); Stunden auf der Grenze (± 0,001 MWh):

| Punkt | Stunden auf der Grenze |
|---|---|
| SB-HK0-WP8-T146-Quelle | 118 |
| SB-HK0-WP0-T146-Hub (v12, ungültige Anbindung) | 280 |
| SB-HK0-WP8-T146-Hub (v12, ungültige Anbindung) | 264 |
| SB-HK2-WP8-T146-Quelle | 54 |
| SB-HK2-WP0-T146-Hub | 408 |
| SB-HK2-WP8-T146-Hub | 342 |
| MM-HK0-WP1-T14-Quelle | 10 |
| MM-HK2-WP1-T14-Quelle | 23 |

(Die MM-Hubs liegen in einer anderen Ordnerstruktur; ich habe sie hier nicht einzeln ausgewertet.) Für den Methodenteil: η_strat reduziert die **Größe** (Volumen je nutzbarer MWh), `e_min_fraction` reduziert den **schaltbaren Bereich innerhalb** der nutzbaren Energie. Beides gleichzeitig zu nennen ist richtig, „Mindestfüllstand“ gehört aber nicht in die Herleitung von 0,85. Die 5 % sind wie η_strat eine Annahme (Config-Kommentar: Literaturbereich 5–10 %).

**Korrektur der Aussage vom 12.11.** (`REPORT_v12.md`, Abschnitt „Schnelltest WP0-T14-Quelle (MM-HK0)“): Dort steht, ohne WP gebe es wegen „E ≥ 5 % · E_max = 0,7 MWh, Oberflächenverlusten und zyklischem Füllstand“ keinen zulässigen Betrieb. Der **Mindestfüllstand gehört nicht zur Ursache**; er war nur als Mitursache genannt, ohne IIS. Die Grundaussage (Punkt unzulässig, Ecke strukturell Wert 0) bleibt richtig. Ich habe einen Korrekturvermerk unter die Passage in `REPORT_v12.md` gesetzt (der Originaltext bleibt stehen).

### 4  Warum MM-WP0-T14-Quelle unzulässig war (IIS)

Der 870-MB-Schnappschuss des 12.11. wurde damals nicht analysiert (die eingebaute IIS scheiterte). Ich habe das gleiche Modell für ein **Wochenfenster** (168 h, MM-S3-HK0, Festauslegung WP0 / T14 / Quelle, nur im Skript ohne den Runner-Wächter `scenario_runner.py:295-299`, der hp_mw = 0 an der Quelle ablehnt) erzeugt (`wp0src/week.lp`, 92.574 Zeilen, 84.171 Variablen) und die IIS auf der **LP-Relaxation** gerechnet (3,6 s, Status „infeasible“):

| Bestandteil der IIS | Anzahl | Code |
|---|---|---|
| Füllstandsbilanz `E[t] = E[t−1] + η_c·Q_c − Q_d/η_d − q_loss` (`c_e_tes_main_soc`) | 168 | `geometric_storage.py:606-610` |
| Zyklischer Abschluss `E0 − E[168] = 0` (`c_e_tes_main_terminal_`) | 1 | `geometric_storage.py:694` |
| Ladeverbot ohne WP: `Q_c[t] = 0` (`c_e_tes_main_hot_charge_blocked`) | 168 | `component_assembler.py:622` |
| Untere Schranke `Q_d[t] ≥ 0` | 168 | Variablengrenze |

**Die Mindestfüllstandszeilen (`soc_lo`) und die Obergrenzen sind nicht Teil der IIS.** Mechanismus: Ohne Ladung (`Q_c = 0`) und mit konstantem Standverlust `q_loss > 0` (MM: 0,0061429 MW) fällt `E` in jeder Stunde mindestens um `q_loss`; die zyklische Gleichung `E[168] = E0` verlangt aber Gleichheit. Das ist für **jede** Verlustrate > 0 unzulässig, unabhängig von Grenzen. Auch ohne `e_min_fraction` wäre der Punkt unzulässig. Einschränkung: Die IIS gilt für das Wochenmodell (LP-Relaxation, gleiche Blockstruktur); das Jahresmodell des Schnelltests selbst habe ich nicht neu analysiert (ein drittes Gurobi-Verfahren auf 870 MB hätte die Lizenz belastet). Die Struktur ist zeitlich identisch, die Ursache ist stundenweise.

### 5  η_strat gegen den DEA-Katalog

**Dokument:** Danish Energy Agency / Energinet, *Technology Data – Energy storage*, Version 0011, ISBN 978-87-94447-46-1, www.ens.dk/technologydata (heruntergeladen 2026-12-03, PDF 16,6 MB; Änderungsblatt: „July 2026, 141, 142: Updated technology descriptions and datasheets for Tank Thermal Energy Storage“).

| Fund | Stelle |
|---|---|
| „It should also be noted that in practice, only **approximately 90 %** of the storage capacity can be used.“ [Quelle 7 des Katalogs] | **Kapitel 141 (Tank Thermal Energy Storage), S. 57**, Fließtext vor der Tabelle „Typical capacity“ |
| Tabelle (Fußnote 14: „Considering 55 K of temperature difference in the tank and **90 % availability**“): 500 / 1.000 / 2.500 / 5.000 / 10.000 / 50.000 m³ → 29 / 58 / 144 / **288** / 576 / 2.878 MWh | Kapitel 141, S. 57 |
| Formel Q = ρ·V·c·ΔT, c ≈ 4.180 J/(kg·K) | Kapitel 141, S. 57 |
| Nachrechnung | 5.000 m³ · 4.180 · 55 K / 3,6·10⁹ · 0,90 = 287,5 MWh ≈ 288 (Test `test_dea_capacity_table_is_reproduced_by_the_formula`) |

**Ergebnis:** Der DEA-Katalog nennt als einzigen Anker **≈ 90 %** („availability“ bzw. nutzbarer Anteil der Speicherkapazität), nicht 85 %. **0,85 steht im Katalog nicht** (Volltextsuche nach „0,85“, „0.85“, „85 %“, „usable“, „stratif“, „thermocline“ in Katalog und zugehörigem Technology Brief: kein Treffer für 0,85; „usable capacity“ nur als Beispiel auf einer anderen Seite); 0,85 gilt daher als **Annahme** (Modellwert, Config-Kommentar nennt „Danish TTES/PTES monitoring“ als Familie). Der Katalog ist außerdem keine Aussage über Thermokline/Vermischung im Betrieb; er sagt nur, dass im Mittel etwa 90 % der Kapazität nutzbar sind. Für den Methodenteil: „η_strat = 0,85 (Annahme; DEA-Katalog Kap. 141, S. 57, nennt ≈ 90 % nutzbar, deshalb Sensitivität 0,75–0,95 einschließlich 0,90)“.

**Nebenbefund, nur gemeldet, nicht verfolgt:** Kap. 141, S. 62 gibt für TTES eine Potenzfunktion der spezifischen Investition P = 3.055 · V^−0,309 €/m³, nur gültig für 900–12.000 m³. Das ergibt bei V = 5.530 m³ **213 €/m³**, bei 3.452 m³ 246 €/m³ (Modell: 299 bzw. 344 €/m³ aus der degressiven Kurve des Projekts). Die MM-Tanks (343–650 m³) liegen unter dem Gültigkeitsbereich. Das ist eine Preisanker-Frage (Preisjahr, Umfang), keine Änderung in diesem Auftrag; ich habe nichts angepasst.

### 6  Sensitivität η_strat = 0,75 / 0,85 / 0,95 (ohne Solver; zusätzlich 0,90 als dokumentierter Anker)

Basis bleibt η = 0,85 (Entscheidung des Autors, siehe 7).

`scripts/paper_2/v13_eval.py`, Tabelle `tables/eta_sensitivity.md` und `.csv`. Methode: Die nutzbare Energie ist fest (146 bzw. 14 MWh). η ändert nur `V = E/(η·ρ·c_p·ΔT/3,6·10⁶)` und damit den Tankpreis auf der degressiven Kurve. Betriebseinsparung B und Anbindungsannuität (genutzte Spitze, 28,2 k€/MW) sind die der gelösten Läufe; Variante (ii). Die Spalte η = 0,85 reproduziert die Endtabelle (Test). Break-even-Preis = (B − A_conn)/(f·V), mittlerer Tankpreis über das ganze Volumen.

| Punkt | V [m³] bei 0,75 / 0,85 / 0,95 | S_T (ii) [k€/a] bei 0,75 | 0,85 | 0,95 | Break-even [€/m³] bei 0,75 | 0,85 | 0,95 |
|---|---|---|---|---|---|---|---|
| SB-HK0-WP8-Quelle | 6.267 / 5.530 / 4.948 | [143,7; 176,3] | [154,3; 186,9] | [162,9; 195,6] | [615; 689] | [697; 781] | [779; 873] |
| SB-HK2-WP8-Quelle | 3.912 / 3.452 / 3.089 | [161,8; 216,0] | [169,4; 223,6] | [175,6; 229,9] | [922; 1.119] | [1.044; 1.269] | [1.167; 1.418] |
| SB-HK2-WP0-Hub | 3.912 / 3.452 / 3.089 | [166,6; 205,3] | [174,3; 212,9] | [180,5; 219,2] | [939; 1.080] | [1.065; 1.225] | [1.190; 1.369] |
| SB-HK2-WP8-Hub | 3.912 / 3.452 / 3.089 | [78,4; 122,9] | [86,0; 130,5] | [92,2; 136,7] | [617; 780] | [699; 884] | [782; 988] |

Modell-Tankpreis (durchschnittlich, degressiv): SB-HK0 288 / 299 / 309 €/m³, SB-HK2 331 / 344 / 356 €/m³. η = 0,90: SB-HK0-WP8-Quelle S_T [158,8; 191,5] k€/a, Break-even [738; 827] €/m³; SB-HK2-WP8-Quelle [172,7; 226,9] k€/a, [1.106; 1.343] €/m³.

Aussagen:
- **Das Vorzeichen und die Rangfolge ändern sich nirgends.** η 0,75 → 0,95 verschiebt S_T bei SB um −7,6 / −10,6 bis +6,2 / +8,7 k€/a gegenüber 0,85 (rund ± 5 %); beide Schranken verschieben sich gleich (η wirkt nur über die Tankannuität).
- **Der Break-even-Preis liegt in allen SB-Speicherpunkten beim mindestens 1,86-fachen des Modellpreises** (SB-HK0-Quelle 2,1 bis 2,5, SB-HK2-Quelle 2,8 bis 3,3, SB-HK2-Hub 1,9 bis 2,2, jeweils untere Schranke). Auch bei η = 0,75 trägt der Speicher den Tank.
- Der Break-even-Preis in €/m³ hängt direkt von η ab (V ∝ 1/η, daher Preis ∝ η); **je nutzbarer MWh ist er η-unabhängig** (SB-HK0-Quelle [26,4; 29,6] k€/MWh, SB-HK2-Quelle [24,7; 30,0], SB-HK2-Hub WP8 [16,5; 20,9], WP0 [25,2; 29,0]). Für den Methodenteil ist die €/MWh-Angabe die robustere; €/m³ ist verlangt und steht in der Tabelle.
- **MM:** Alle MM-Punkte haben bei jedem η negativen Speicherwert (−13 bis −30 k€/a). Break-even-Preise der Quellpunkte [57; 111] €/m³ (HK0) bzw. [73; 141] (HK2) liegen weit unter dem Modellpreis (568–688 €/m³). Die MM-WP1-Hubs haben **negative** Break-even-Preise (B < Anbindungsannuität: auch ein kostenloser Tank trägt sie nicht); die Tabelle kennzeichnet sie mit „(< 0)“. Dieser Befund ändert sich mit η nicht.
- **Nebenwirkung auf den Betrieb, nicht eingerechnet:** Die Standverluste (Oberflächenmodell, ∝ V^(2/3)) wachsen bei kleinerem η leicht. Gegenüber dem gerechneten η = 0,85: SB +21,2 (HK0) bzw. +15,5 (HK2) MWh/a bei η = 0,75, −17,4 bzw. −12,7 MWh/a bei η = 0,95; MM ±3 bis 5 MWh/a. Bewertet mit einer **Obergrenze** von 100 €/MWh (Annahme, kein Modellparameter) sind das höchstens 2,1 k€/a bei SB und 0,5 k€/a bei MM, also kleiner als die Verschiebung durch den Tankpreis. Die Sensitivität „η verändert nur Volumen und Tankkosten, nicht den Betrieb“ gilt daher bis auf diese Randgröße; der Betrieb wurde **nicht neu gerechnet**.
- Die Sensitivität verändert **nichts an den Läufen oder an der Warteschlange**; sie rechnet aus den vorhandenen Ergebnissen. Die C1-Hubs (SB-HK0) kommen in die Tabelle, sobald die Läufe fertig sind (`python scripts/paper_2/v13_eval.py`).

**Nachtrag 05.12. (Aussagen oben gelten nur für die am 03.12. vorhandenen Punkte):** Mit C1, C3 und C2 halten die ersten drei Punkte nicht mehr allgemein. (1) `SB-HK0-WP8-T146-hub` wechselt das Urteil: bei η = 0,75 und 0,85 nicht aufgelöst, bei 0,95 positiv ([7,2; 66,0] k€/a). (2) Der Break-even-Preis (untere Schranke) liegt nicht überall beim 1,86-fachen: HK0-Hub WP0 1,31, HK0-Hub WP8 0,99, HK0-Hub-cap25 1,71, HK2-RL35 1,49, HK2-RL40 nicht aufgelöst. (3) Bei HK0-Hub WP8 und HK2-RL40 ist auch beim Basiswert offen, ob der Speicher den Tank trägt. Werte: `tables/eta_sensitivity.md`.

### 7  Entscheidung des Autors (2026-12-03) und DEA-Tankpreis als Sensitivitätsspalte

**Entscheidung:** η_strat bleibt **0,85** als Basis (konservativ gegenüber DEA ≈ 0,90: kleinerer nutzbarer Anteil, größerer Tank, höhere Kosten). Die Läufe und die Endtabelle sind unverändert. 0,75 / 0,90 / 0,95 bleiben als Sensitivität (Abschnitt 6).

**Neue Spalte (ohne Solver):** Der degressive Modellpreis wird durch die DEA-Potenzfunktion `P = 3.055 · V^−0,309` €/m³ ersetzt (Kap. 141, S. 62, gültig 900–12.000 m³), mit dem Volumen des gerechneten Punktes (η = 0,85). Alles andere bleibt: Betriebseinsparung B, Anbindung (genutzte Spitze, 28,2 k€/MW), Volumen. Beide Schranken von S_T verschieben sich um dieselbe Konstante `f · (Tank_Modell − Tank_DEA)` mit f = 0,070051; der Break-even-Preis hängt nicht vom Preismodell ab und ändert sich nicht. Code: `dea_tank_eur`, `eta_rows` in `scripts/paper_2/v13_eval.py`; Tabelle `tables/eta_sensitivity.md` (Blöcke „Tankpreis Modell → DEA-Formel“ und „Speicherwert S_T (ii) mit DEA-Tankpreis“, für alle vier η-Werte), `.csv` mit den Spalten `tank_dea_EUR_per_m3`, `S_T_dea_lo/hi`, `dea_in_range`. Tests: `test_dea_power_law_matches_the_catalogue_formula`, `test_dea_column_is_a_constant_shift_of_both_bounds` (30 Tests grün).

| Punkt (η 0,85) | Tankpreis Modell → DEA [€/m³] | S_T (ii) Modell [k€/a] | S_T (ii) mit DEA-Tankpreis [k€/a] | Verschiebung [k€/a] |
|---|---|---|---|---|
| SB-HK0-WP8-T146-Quelle (5.530 m³) | 299 → **213** | [154,3; 186,9] | [187,4; 220,1] | +33,1 |
| SB-HK2-WP8-T146-Quelle (3.452 m³) | 344 → 246 | [169,4; 223,6] | [193,0; 247,2] | +23,6 |
| SB-HK2-WP0-T146-Hub | 344 → 246 | [174,3; 212,9] | [197,8; 236,5] | +23,5 |
| SB-HK2-WP8-T146-Hub | 344 → 246 | [86,0; 130,5] | [109,6; 154,1] | +23,6 |
| MM-HK0-WP1-T14-Quelle (573 m³) * | 589 → 429 | [−21,1; −19,7] | [−14,6; −13,3] | +6,5 |
| MM-HK2-WP1-T14-Quelle (383 m³) * | 665 → 486 | [−15,6; −14,5] | [−10,8; −9,7] | +4,8 |

\* Das MM-Tankvolumen liegt unter dem Gültigkeitsbereich der DEA-Formel (900 m³); der Wert ist extrapoliert und nur als Richtung zu lesen. Alle MM-Zeilen (auch Hubs und WP0) stehen in der Tabelle.

Aussagen:
- **SB: S_T steigt um 24 bis 33 k€/a** (+14 bis +21 % bei den Quellpunkten und dem HK2/WP0-Hub, +27 % beim HK2/WP8-Hub, bezogen auf die untere Schranke). Vorzeichen und Rangfolge der Punkte ändern sich nicht. Die Standortdifferenz Hub minus Quelle bleibt unverändert, weil beide Standorte dasselbe Volumen und damit dieselbe Preisverschiebung haben; der Tankpreis spielt für RQ2 keine Rolle.
- **MM: S_T bleibt bei jedem Preismodell negativ** (bei η = 0,85 zwischen −21 und −10 k€/a); die Schlussfolgerung „MM trägt den Speicher nicht“ hängt nicht am Tankpreis.
- Beide DEA-Anker zusammen (Preis 213 € und η = 0,90): SB-HK0-Quelle [190,6; 223,3] k€/a, SB-HK2-Quelle [195,3; 249,5] k€/a. Das ist die günstigste Lesart; die Basis liegt in beiden Parametern auf der konservativen Seite.
- **Grenzen der Vergleichbarkeit (nicht geprüft, nur benannt):** (1) Umfang: DEA gilt für Tank mit Fundament, Planung und tanknahe Armaturen, **ohne** Technikgebäude, Pumpen, Wärmeübertrager, Rohre und Netzanschluss (S. 61); was die degressive Modellkurve umfasst, habe ich nicht gegen diesen Umfang abgeglichen. (2) Preisjahr: An der Formel steht kein Preisjahr; der Leitfaden des Katalogs (S. 19) nennt reale Preise auf dem Niveau 2020 ohne MwSt. Eine Teuerung seit 2020 würde den DEA-Preis anheben und die Spalte zur Basis hin verschieben. (3) Nur atmosphärische Tanks (S. 61), passend zur Kampagne. Deshalb bleibt die DEA-Spalte eine Sensitivität und die degressive Modellkurve der Hauptwert.

**Nachtrag 05.12. zum DEA-Preis:** Mit den später gerechneten Punkten verschiebt er S_T bei SB um 20 bis 33 k€/a. `SB-HK0-WP8-T146-hub` wechselt dabei von nicht aufgelöst ([−1,5; 57,3]) zu positiv ([31,6; 90,5]); der Tankpreis ist für diesen Punkt also doch urteilsrelevant. HK2-RL40 bleibt nicht aufgelöst.

### 8  C1-Bericht (Stand 2026-12-04 10:40) und erste C3- und C2-Ergebnisse

Quelle: `runs_v13.csv`, `tables/` (`endtabelle.md`, `c3_gleiche_anbindung.md`, `hk2rl.md`), Auswertung ohne Solver (`v13_eval.py`; Balance-Gate ok, Abgleich der Annuitäten ohne Abweichung). Alle vier fertigen v13-Läufe: `balance_status = ok`.

**C1: die HK0-Hubs sind bei 94,86 MW gültig.** Die genutzte Spitze max(Q_lade + Q_entlade) ist in beiden Läufen exakt 94,860 MW, die Grenze bindet also.

| Punkt | Intervallbreite | Status | S_T (ii) [k€/a] | Urteil | B [k€/a] | S_T ohne Zyklusstrafe (Punktschätzung) |
|---|---|---|---|---|---|---|
| SB-HK0-WP0-T146-Hub | 0,158 % | ungenau (nicht wiederholt) | [35,3; 93,7] | Speicher lohnt | [338,4; 396,8] | 153,9 |
| SB-HK0-WP8-T146-Hub | 0,173 % | ungenau (nicht wiederholt) | [−1,5; 57,3] | **nicht aufgelöst** | [301,6; 360,4] | 106,8 |
| zum Vergleich: SB-HK0-WP8-T146-Quelle (genutzt 24,9 MW) | – | – | [154,3; 186,9] | Speicher lohnt | [319,2; 351,9] | 243,2 |

Tankannuität 115,7 k€/a, Anbindungsannuität am Hub 187,4 k€/a (94,86 MW), an der Quelle 49,3 k€/a (24,9 MW). Beide Hub-Läufe liegen über der Toleranz 0,10 %; nach der Regel werden sie nicht wiederholt.

**I_S am HK0-Hub bei WP8: nicht aufgelöst, [−95,2; +22,0] k€/a** (T- und WT-Punkt beide bei 94,86 MW). Ursache ist die Breite der beiden ungenauen Hub-Läufe (36,7 und 40,0 k€/a) zusammen mit den Referenzpunkten.

**C3 bei HK2: bei gleicher Anschlussleistung ist der Hub besser.** `SB-HK2-WP8-T146-hub-cap42` (Breite 0,051 %, ok):

| HK2 / WP8 | genutzte Spitze [MW] | S_T (ii) [k€/a] |
|---|---|---|
| Hub, cap_p = Quellspitze (C3) | 42,3 | [236,8; 284,7] |
| Quelle | 42,3 | [169,4; 223,6] |
| Hub unbeschränkt (v12) | 127,0 | [86,0; 130,5] |

Differenz Hub − Quelle über die gemeinsame Referenz: **[+48,9; +79,6] k€/a**. Bei gleicher Spitze hebt sich die Anbindungsannuität auf, deshalb ist die Differenz bei 8,8 / 22,1 / 28,2 / 76,3 k€/MW dieselbe. **Die frühere Aussage „Quelle besser bei HK2“ war damit ein Effekt der Anschlussgröße des Hubs**, nicht des Standorts. Einschränkungen: Die Grenze 42,3 MW ist die Spitze des Quellpunkts und für den Hub nicht optimiert. Der Hub lädt und entlädt deutlich mehr (29,3 gegen 11,0 GWh/a entladen); ohne Zyklusstrafe liegt er in der Punktschätzung weiter vorn (392,5 gegen 250,3 k€/a). Die Referenz HK2-WP8-T0 ist ungenau, sie kürzt sich in der Differenz heraus. HK0 folgt im nächsten Absatz.

**C3 bei HK0 (Stand 04.12. 20:50): bei gleicher Anschlussleistung liegt die Quelle vorn.** `SB-HK0-WP8-T146-hub-cap25` (Breite 0,153 %, ungenau, nach der Regel nicht wiederholt; Monate 4 bis 6 mit zweitem Durchgang):

| HK0 / WP8 | genutzte Spitze [MW] | S_T (ii) [k€/a] | B [k€/a] |
|---|---|---|---|
| Hub, cap_p = Quellspitze (C3) | 24,9 | [81,7; 135,8] | [246,6; 300,8] |
| Quelle | 24,9 | [154,3; 186,9] | [319,2; 351,9] |
| Hub unbeschränkt (C1) | 94,9 | [−1,5; 57,3] | [301,6; 360,4] |

Differenz Hub − Quelle über die gemeinsame Referenz: **[−86,4; −37,3] k€/a**. **Dieses Urteil ist offen:** der Quellpunkt enthält WP-Wärme über der Abwärmegrenze (Abschnitt 14: 4,7 GWh/a nach Modellregel, 1,9 GWh/a physikalisch). Wie viel Speicherwert daran hängt, lässt sich ohne Solver nicht beziffern. Bei HK2 ist das anders: dort gewinnt der Hub trotz des Vorteils der Quelle.

**Nachtrag C2 (04.12. 17:20):** `SB-HK2RL35-WP0-T0-none` fertig (0,090 %, ok): TAC [22,932; 22,953] M€/a, also **[0,267; 0,309] M€/a billiger als HK0** und [1,716; 1,773] billiger als HK2; Einspeiseleitungen 822 Stunden voll (RL40: 2.028, HK2: 4.608).

**C2, erster Punkt (HK2-RL40, WP0-T0, Breite 0,095 %, ok):** TAC(RL40) − TAC(HK0) = [0,096; 0,140] M€/a. Vom HK2-Nachteil (1,43 bis 1,49 M€/a) bleiben **6 bis 10 %**. AVA-Wärme 336,5 GWh/a (HK2: 320,5; HK0: 341,5). WP8 und RL35 stehen noch aus.

**Abweichungen bei den Läufen**
1. **Speichermangel im Jahresschritt.** Der Jahresschritt von `SB-HK0-WP0-T146-hub` brach am 03.12. um 15:08 mit „Out of memory in LP reader“ ab. Ein Prozess eines anderen Kontos hatte zeitweise rund 300 GB zugesagt, frei waren 12 GB Zusagelimit. `scenario_runner` endet dabei mit rc 0, die Warteschlange meldete deshalb „done rc=0 width None“ und ging zum nächsten Punkt. Die 12 Monatsblöcke blieben gültig.
2. **Fortsetzung.** Neues Betriebsskript `scripts/paper_2/v12/stufe1d_year_resume.py`: wartet auf freien Speicher (RAM ≥ 60 GB und Zusagelimit ≥ 80 GB, drei Messungen) und wiederholt dann denselben `weg_ab.py`-Aufruf; fertige Monate werden wiederverwendet. Wiederholung 03.12. 15:48 bis 20:12, Start akzeptiert, Breite 0,158 %. Währenddessen liefen drei SB-Rechnungen statt zwei (zwei Monatsspuren und ein Jahresschritt). Modell, Methode und Startmodus sind unverändert. Der erste Versuch liegt als `year_oom_attempt1*` im Arbeitsordner. **Seit 04.12. gelten die Regeln aus Abschnitt 9** (die Schwellen 60/80 GB sind ersetzt).
3. **`runs_log.py`** brach bei relativem `--out-base` ab, `runs_v13.csv` blieb deshalb nach dem 03.12. 15:08 leer bzw. ohne Aktualisierung. Behoben (`work.resolve()`), Tabelle neu erzeugt. Keine Rechenergebnisse betroffen.

### 9  Zwei Schutzregeln für die geteilte Maschine (Autor, 2026-12-04)

| Regel | Umsetzung (Datei:Zeile, `scripts/paper_2/v12/`) | Test (`tests/v12/test_stufe1d_guards.py`) |
|---|---|---|
| **(a)** Wiederholung nur auf einem freien Slot, nie als dritte Rechnung | `run_guards.py:23` `MAX_COMPUTATIONS = 2`; `:61` zählt Rechnungen (Treiber + sein Löser = eine); `:69` `free_slot`: bei zwei laufenden nie, eine Spur der Warteschlange gilt erst nach „slot … idle“ als frei; `stufe1d_year_resume.py:79` `wait_for_slot` prüft den Slot vor **und nach** dem Warten auf Speicher | `test_rule_a_no_third_computation`, `test_a_driver_and_its_runner_are_one_computation` |
| **(b)** vor jedem Jahresschritt freien RAM prüfen, unter 50 GB warten | `run_guards.py:19` `MIN_FREE_RAM_GB = 50`; `:44` `wait_for_memory` (drei Messungen in Folge, Abstand 60 s); `weg_ab.py:405` Aufruf unmittelbar vor `year_solve` (Zeile 406), Messwerte landen in `weg_ab.json` unter `year_memory_gate` | `test_limits_ram_and_commit`, `test_wait_needs_three_good_readings_in_a_row`, `test_every_year_step_of_a_new_driver_waits_first` |

**Zusatz von mir, bitte bestätigen oder streichen:** Zusätzlich zum RAM wird das freie Zusagelimit (Commit) verlangt, ebenfalls ≥ 50 GB (`run_guards.py:20`). Der Abbruch vom 03.12. passierte bei rund 55 GB freiem RAM und rund 12 GB freiem Zusagelimit; eine reine RAM-Prüfung hätte ihn nicht verhindert.

**Beleg im Betrieb** (`output/v13/_launch/stufe1d_year_resume.log`):

```
[2026-12-04 10:47:47] slot check: 2 computation(s) running, queue running -> no free slot, wait
[2026-12-04 10:47:47] memory now: free RAM 70.6 GB, free commit 212.3 GB -> ok
[2026-12-04 10:48:15] year-step resume watcher start (dry=False); rules: <= 2 computations, RAM >= 50 GB, commit >= 50 GB, 3 readings
```

Das zeigt Regel (a) im Betrieb (Speicher reichte, trotzdem kein Start). Einen Wartefall von Regel (b) gab es seit 10:48 noch nicht; er ist nur durch die Tests belegt.

**Reichweite:**
- Jeder Treiber, den die Warteschlange **ab jetzt** startet, liest die neue `weg_ab.py` und wartet vor seinem Jahresschritt; Nachweis je Lauf: `year_memory_gate` in `weg_ab.json`.
- Der schon laufende Treiber `cap25` hat den alten Code. Für ihn hält `year_step_guard.py` (PID 15540) **unseren eigenen** Jahresprozess in den ersten 120 s an, falls der Speicher nicht reicht, und gibt ihn danach wieder frei (Test `test_suspend_and_resume_really_stop_a_process`). Fremde Prozesse werden nicht berührt. Falls das nicht gewünscht ist: Guard beenden.
- Der Jahresschritt von `SB-HK2RL40-WP8-T0` lief seit 08:20, also vor der Regel, und ist nicht abgedeckt.
- Die Wiederholung vom 03.12. lief vor diesen Regeln als dritte Rechnung (Abschnitt 8, Abweichung 2).

Modellcode, Konfigurationen und Abgleichschlüssel (`16deddabc055e45c`) sind unverändert; `weg_ab.py` gehört nicht zum Schlüssel.

### 10  HK2-RL zerlegt (ohne Solver; Stand: RL 40; Tabelle WP 0, WP 8 darunter)

Skript `scripts/paper_2/v13_decomp.py`, vollständige Tabellen `tables/hk2rl_zerlegung.md` / `.csv` (je Stufe auch WP 8, sobald gerechnet; RL 35 ebenso).

| WP 0 | HK0 | HK2 (RL 45) | HK2-RL40 |
|---|---|---|---|
| AVA-Wärme [GWh/a] | 341,5 | 320,5 | 336,5 |
| Stunden ≥ 99 %: ava / bmhkw / gtost → Ost | 0 / 286 / 12 | 3.186 / 3.024 / 168 | 840 / 1.524 / 60 |
| Stunden mit mindestens einer vollen Einspeiseleitung | 298 | 4.608 | 2.028 |
| Netzverluste [GWh/a] | 19,67 | 13,24 | 12,52 |
| Mittlerer COP | keine WP | keine WP | keine WP |
| Stromerlös [M€/a] | 11,320 | 10,517 | 10,814 |
| Brennstoff [M€/a] | 25,547 | 26,048 | 25,235 |
| CO₂ [M€/a] | 6,729 | 6,949 | 6,649 |

Keine andere Leitung erreicht in einem der Läufe 99 %. Bei WP 8 (ohne Speicher): COP 2,85 (HK0) und 3,65 (HK2).

**Gegen HK2: Erholung [1,308; 1,367] M€/a.** Aufteilung der verdrängten Nicht-AVA-Wärme (17,63 GWh/a, exakte Wärmebilanz):

| Anteil | Menge | Beitrag |
|---|---|---|
| **Transportkapazität** (mehr AVA-Wärme im Netz) | +15,94 GWh AVA | **90,4 %** |
| weniger Überschuss | −0,97 GWh | 5,5 % |
| **Netzverluste** | −0,73 GWh | **4,1 %** (in Geld höchstens 62 k€/a = 4,7 %) |
| **COP** | – | **0** |

- Von den 15,94 GWh zusätzlicher AVA-Wärme fallen **14,74 GWh in die 4.608 Stunden**, in denen unter HK2 eine Einspeiseleitung voll ist.
- Kostenzeilen RL40 − HK2: Brennstoff −0,813, CO₂ −0,300, Stromerlös +0,297, übrige +0,066 M€/a.
- Die Anteile sind **Mengenanteile**. Eine additive Aufteilung in Geld gibt die Rechnung ohne Solver nicht her; nur für die Verluste ist eine Obergrenze angegeben (jede MWh zum teuersten Gaskessel, 85,06 €/MWh).
- **COP = 0 folgt aus der Modellannahme**, es ist kein Befund: Der Rücklauf geht nicht in den COP ein (COP aus Vorlauf-Heizkurve und Quellentemperatur), HK2-RL hat den HK2-Vorlauf. Kontrolle an den 12 Monatsblöcken von RL40-WP8: in 5.253 gemeinsamen WP-Stunden Abweichung der COP-Reihe < 1e-15. Real würde ein niedrigerer Rücklauf den COP eher verbessern; das fehlt im Modell.

**Gegen HK0: RL40 bleibt [0,096; 0,140] M€/a teurer**, obwohl es 7,15 GWh weniger Netzverluste hat. AVA −5,04 GWh, Einspeiseleitungen 2.028 statt 298 Stunden voll, Überschuss +0,57 GWh. Stromerlös −0,506, Brennstoff −0,313, CO₂ −0,081 M€/a: weniger KWK im Osten (GTOST −2,8, BMHKW −0,7 GWh), mehr Gaskessel (+1,6 GWh). Gegen HK0 ändern sich Vorlauf und Rücklauf gleichzeitig und die Teile haben verschiedene Vorzeichen; Prozentanteile gebe ich dort nicht an.

### 11  Speicher an Hub und Quelle: Entlademenge, Ladequellen, Zyklen (ohne Solver)

146 MWh, WP 8 MW. Tabelle `tables/speicher_ladequellen.md` / `.csv`. **HK0-Hub bei 25 MW (fertig 04.12. 20:50, ungenau):** entladen 17,05 GWh/a, 116,8 Zyklen (an der Quelle 17,06 und 116,8; getrennte Läufe mit verschiedenen Fahrplänen), kein gleichzeitiges Laden und Entladen; Ladestrom KWK 62,9 %, AVA 34,3 %, WP 2,7 %; zusätzlich erzeugt in Ladestunden WP +0,8 / KWK +15,1 / AVA +2,0 GWh bei 18,0 GWh Netto-Ladung.

| | HK2 Hub 42,3 MW | HK2 Quelle (42,3 MW) | HK0 Quelle (24,9 MW) |
|---|---|---|---|
| entladen [GWh/a] | 29,31 | 10,99 | 17,06 |
| Zyklen | 200,7 | 75,3 | 116,8 |
| davon ohne gleichzeitiges Laden und Entladen | 200,7 | 59,3 | 98,2 |
| Ladestrom: WP | 3,2 % | 100 % | 100 % |
| Ladestrom: KWK | 64,2 % | 0 | 0 |
| Ladestrom: AVA | 32,5 % | 0 | 0 |
| Ladestrom: sonstige | 0 | 0 | 0 |
| zusätzlich erzeugt in Ladestunden gegen „ohne Speicher“: WP / KWK / AVA [GWh] | +1,4 / +25,3 / +4,1 | +7,1 / +3,0 / 0,0 | +6,9 / +9,1 / −0,1 |
| Netto-Ladung in diesen Stunden [GWh] | 30,7 | 9,3 | 15,3 |

- **Quelle:** „100 % WP“ ist eine Modell-Nebenbedingung (Speicher lädt nur aus dem Heißkanal, im Dump geprüft). Gegen den Lauf ohne Speicher steigt die WP-Erzeugung in den Ladestunden nur um 77 % (HK2) bzw. 45 % (HK0) der Netto-Ladung; den Rest liefert zusätzliche KWK, die die ins Netz fehlende WP-Wärme ersetzt. Für den Text: Ladequelle **bilanziell** WP, **wirtschaftlich** zu einem großen Teil KWK.
- **Hub:** stündliche Rückverfolgung mit proportionaler Mischung an den Knoten. Das ist eine Zuordnungskonvention; die zweite Sicht (Differenzerzeugung) zeigt dasselbe Bild mit noch mehr KWK. Die Knotenbilanzen schließen (kleinster Rest ≥ 0 bis auf Rundung).
- **Zyklen an der Quelle:** 2,3 (HK2) bzw. 2,7 GWh/a werden in derselben Stunde geladen und entladen. Warum das optimal ist, habe ich nicht untersucht; im Modell ist es erlaubt (Qc + Qd ≤ Anschlussleistung). Deshalb beide Zyklenzahlen.
- Die Referenz HK2-WP8-T0 ist ungenau (0,149 %); das betrifft nur die zweite Sicht bei HK2.

**Nachtrag WP 8** (Lauf `SB-HK2RL40-WP8-T0-none` fertig 04.12. 12:36, Breite 0,123 %, ungenau, nach der Regel nicht wiederholt):

- Gegen HK2: Erholung [1,065; 1,129] M€/a; Mengenanteile Transport 91,0 %, Netzverluste 4,2 %, weniger Überschuss 4,9 %.
- **Gegen HK0 dreht das Vorzeichen:** mit WP 8 ist RL40 um [0,163; 0,211] M€/a **billiger** als HK0 (ohne WP um [0,096; 0,140] teurer). Die WP spart bei RL40 [0,387; 0,438] M€/a, bei HK0 [0,087; 0,128] M€/a (SCOP 3,59 gegen 2,85, Folge des niedrigeren Vorlaufs).
- Beides unter dem Vorbehalt der Abschnitte 12 (Eingangsdaten) und 13 (Rücklauf nicht im COP).
- Tests zu 10 und 11: `tests/v12/test_v13_decomp.py` (5 Tests; mit den 7 Tests der Schutzregeln 12 grün).

### 12  Befund: Die Eingangsdaten sind in allen Läufen je 3 Stunden konstant (2026-12-04)

**Ursache (zwei Stellen zusammen):**
1. Die Datumsseriennummern in der Eingangsdatei stehen mit 16 Stellen drin (z. B. `45658.04166666666`). `calion/utils/xlsx.py:56` rechnet sie ohne Runden um: 01:00 wird zu `00:59:59.999999`, 02:00 zu `02:00:00.000001`. Exakt bleiben nur die Stunden, die ein Vielfaches von 3 sind (k/8 Tag ist binär exakt).
2. `calion/io/loader.py:360-380` (`_resample_regular`) sucht jeden Rasterzeitpunkt **exakt** und schreibt sonst den letzten gefundenen Wert fort.

Ergebnis: 5.840 von 8.760 Zeitstempeln (66,7 %) werden nicht gefunden; diese Stunden tragen den Wert einer früheren Stunde. `openpyxl` rundet und liest dieselbe Datei richtig. Beide Codestellen sind unverändert seit dem 14.11.2025 (`git blame`).

Skript `scripts/paper_2/v13_input_check.py`, vollständig in `tables/eingangsdaten_3h.md`.

**Beleg in den Läufen:** In `dispatch_hourly.csv` sind Bedarf, Strompreis und CO₂-Faktor in **allen 28 Läufen** aus `runs_v12`/`runs_v13` (Stand 05.12.) in **100 % der 3-Stunden-Blöcke** konstant. Der Jahresbedarf der Läufe ist genau der der gehaltenen Reihe (SB 639,973, MM 9,433 GWh).

| Größe | SB Datei | SB Modell | MM Datei (Stundenmittel) | MM Modell |
|---|---|---|---|---|
| Wärmebedarf der Knoten, Jahr [GWh] | 640,35 | 639,97 | 9,567 | 9,433 |
| Wärmebedarf, Spitze [MW] | 200,7 | 195,3 | 4,36 | 4,27 |
| Wärmebedarf, mittlere Abweichung je Stunde [MW] | – | 2,81 (Mittel 73,1) | – | 0,18 (Mittel 1,09) |
| Strompreis, Spitze [€/MWh] | 583 | 473 | 583 | 473 |
| Strompreis, mittlere Abweichung je Stunde [€/MWh] | – | 11,8 | – | 14,2 |
| Abwärmeleistung, mittlere Abweichung je Stunde [MW] | – | 0,41 | – | 0,65 |
| Preis, Tagesspanne max − min, Jahresmittel [€/MWh] | 124,1 | 102,7 (−17 %) | 124,1 | 103,4 (−17 %) |
| Preis, 4 höchste − 4 tiefste Stunden [€/MWh] | 100,4 | 93,6 (−7 %) | 100,4 | 94,4 (−6 %) |

Die Jahressummen stimmen fast (SB −0,1 %, MM −1,4 %), die **Stundenwerte** nicht, und die Preisspanne ist kleiner.

- **MM, zweiter Fehler:** Die Datei hat 15-Minuten-Werte. Das Raster nimmt **einen** Viertelstundenwert statt des Stundenmittels; mit dem Rundungsfehler gilt er dann 3 Stunden.
- **Gemischte Auflösung bei SB-HK0:** Die gemessene Vorlauf-/Rücklaufreihe kommt aus einer anderen Datei und ist stündlich; Bedarf und Preis sind 3-stündig.
- **Betroffen:** alle Punkte in `runs_v12.csv` und `runs_v13.csv`, die am 04.12. noch laufenden Rechnungen und alles daraus Abgeleitete. **Besonders** Speicherwert (Preisspanne), Spitzen und genutzte Anschlussleistung, Sättigungsstunden, COP- und Abwärmereihen.
- **Paper 1:** benutzt denselben Lader. **Nicht geprüft.**
- **Warum der Ausrichtungstest das nicht sah:** Er kodiert die Tabelle erst **nach** dem Einlesen und Rastern.

**Zwei weitere Auffälligkeiten in den Daten selbst (nicht Teil des Zeitstempelfehlers, bitte prüfen):**
- Die **MM-Eingangsdatei enthält dieselben Außentemperatur-, Abwärmeleistungs- und Abwärmetemperaturreihen wie die SB-Datei** (100 % der Stunden; Abwärme im Mittel 7,84 MW bei 41,7 °C, mittlerer MM-Bedarf 1,09 MW). Ob das eine bewusste Annahme ist, steht für mich nicht fest.
- In der MM-Datei fehlen bei `V_22` 94 % der Werte, bei `V_15` 50 %, bei `V_25` 27 %, bei drei weiteren 15 bis 18 %; der Lader schreibt den letzten Wert fort.

**Nichts geändert** (Code-Stand eingefroren). Vorschlag zur Korrektur, wenn du zustimmst: (1) Zeitstempel beim Einlesen auf ganze Sekunden runden, (2) feinere Daten als das Raster mitteln, (3) fehlende Rasterpunkte zählen und melden statt still fortzuschreiben (Zeitumstellung ausgenommen), (4) Test „Modelltabelle = Datei, Stunde für Stunde“. Das ändert den Abgleichschlüssel; die Punkte müssen neu gerechnet werden. Rechenzeit (**korrigiert 05.12.**; die frühere Angabe „rund 150 Stunden, gut 3 Tage“ war zu niedrig): die 28 gültigen Punkte aus `runs_v12`/`runs_v13` haben zusammen 232 Stunden effektiv gerechnet (SB 204, MM 28), bei zwei Spuren knapp 5 Tage; mit stündlichen Daten kann das Lösen schwerer werden.

Test, der den Fehler festhält: `tests/v12/test_v13_cop.py` (beim Korrigieren umzudrehen).

### 13  COP-Kopplung (nur gelesen und nachgerechnet)

Skript `scripts/paper_2/v13_cop.py`, vollständig mit Formel und Datei:Zeile in `tables/cop_kopplung.md`. Nachgerechnete und exportierte Reihen stimmen auf 5·10⁻⁵ überein.

| Kanal | Senkenaustritt | Senkeneintritt | Quelle |
|---|---|---|---|
| Netz `Q` | Vorlaufreihe der HK-Stufe (`scenario_runner.py:1038-1044`) | **Konstante 60 °C** (`Stadtbach_topo.yaml:855`, `cop_calculator.py:195`) | `WRG_1_Celsius` |
| Heiß `Q_hot` | Konstante 95 °C (`scenario_runner.py:1060-1076`) | Konstante 60 °C | dieselbe |

99 °C (`Tsink_out_K`) wird nicht benutzt. **Der Vorlauf geht ein, die Rücklaufreihe der Stufe nicht.** Der Heißkanal ist für alle Stufen identisch.

| | HK0 | HK2 | HK2-RL40 |
|---|---|---|---|
| Eingangsreihe COP, Jahresmittel | 2,919 | 3,756 | 3,756 |
| SCOP WP8 ohne Speicher | 2,853 | 3,651 | 3,589 |
| SCOP WP8, Speicher an der Quelle | 2,927 | 3,447 | 3,376 |
| SCOP WP8, Hub (gleiche Anbindung) | 2,849 | 3,640 | – |

HK2 und RL40 haben dieselbe COP-Reihe: **keine Kopplung an den Rücklauf.** Unterschiede im SCOP kommen aus den Betriebsstunden. Nachtrag 05.12.: RL35 hat ebenfalls dieselbe Reihe (SCOP ohne Speicher 3,574, Speicher an der Quelle 3,368; `tables/cop_kopplung.md`).

**Wenn der Rücklauf einginge** (Wärmeprofil des HK2-Laufs festgehalten):

| Rechenweg | SCOP RL 45 | SCOP RL 40 | Zuwachs RL40 gegen HK2 | Strom weniger |
|---|---|---|---|---|
| Rücklauf als Senkeneintritt der Formel | 3,949 | 4,059 | **+0,110 (+2,8 %)** | 251 MWh/a (22 k€/a zum Spotpreis) |
| Rücklauf nur in der mittleren Senkentemperatur | 4,005 | 4,144 | +0,140 (+3,5 %) | 309 MWh/a (26 k€/a) |

Gegenüber der Erholung von 1,31 M€/a sind das rund 2 %. **Größer ist die Verschiebung gegen das heutige Modell:** Mit dem Rücklauf der Stufe statt 60 °C läge der SCOP bei HK2 um 8 % höher (3,95 statt 3,65), bei RL40 um 11 %; HK0 (gemessen 61,5 °C) fast unverändert (2,84 statt 2,85). Die Konstante benachteiligt also HK2 und RL40 gegenüber HK0.

### 14  Gleichzeitiges Laden und Entladen an der Quelle

**Ja, es ist ein Durchleiten von WP-Wärme, möglich durch eine Lücke im Modell.** Die Abwärmegrenze `Q_wrg ≤ WRG1Q_MW` (`heat_pump.py:334-337`) gilt nur für den Netzkanal; der Heißkanal hat nur die Leistungsgrenze `Q + Q_hot ≤ 8 MW` (`heat_pump.py:226-230`). In den Stunden mit Laden und Entladen steht der Netzkanal zu 99,5 % (HK2) bzw. 89 % (HK0) an der Abwärmegrenze; die WP erzeugt dann über den Heißkanal zusätzliche Wärme, und der Speicher gibt sie in derselben Stunde ins Netz ab (durchgeleitet 2,3 bzw. 2,7 GWh/a). Wie viel davon keine Quelle hat, hängt von der Lesart der Grenze ab:

| Wärme über der Abwärme [GWh/a] | HK0 Quelle | HK2 Quelle | Referenz und Hub |
|---|---|---|---|
| Modellregel (abgegebene WP-Wärme beider Kanäle gegen die Grenze) | 4,67 (von 18,0 Heißkanal) | 6,52 (von 11,6) | 0,00 |
| physikalisch (Entnahme = Wärme − Strom gegen die Grenze) | 1,86 in 851 h | 3,03 in 1.088 h | 0,00 |

In beiden Lesarten bekommt der Quellstandort Wärme, die es nicht gibt. **Sein Speicherwert ist damit überschätzt.** Folge für frühere Aussagen: „Quelle besser bei HK2“ (B3, B5, Antwort 1, auch die Robustheit über 22,1 bis 76,3 k€/MW) stützt sich auf diesen Quellpunkt und ist so nicht belastbar. Der C3-Befund bei HK2 (bei gleicher Anschlussleistung Hub besser) wird durch den Fehler eher stärker; der C3-Befund bei HK0 (Quelle besser, [37,3; 86,4] k€/a) ist dadurch offen. Korrektur: Heißkanal in dieselbe Grenze nehmen, am besten als Entnahme `Q_wrg·(1−1/COP) + Q_hot·(1−1/COP_hot) ≤ WRG` (ändert auch den Netzkanal) oder nach der heutigen Regel `Q_wrg + Q_hot ≤ WRG`. Nichts geändert.

**Nachtrag 05.12., Quellpunkte HK2-RL:** Sie haben denselben Fehler. RL40 / RL35: Wärme über der Grenze 6,08 / 5,77 GWh/a (Modellregel), 2,82 / 2,66 GWh/a (physikalisch), durchgeleitet 2,15 / 1,99 GWh/a. Auch ihr Speicherwert ist überschätzt.

Nebenbefund: Die Spalte `COP_hp_wrg` in `dispatch_hourly.csv` ist bei Quell-Läufen Netzwärme durch Gesamtstrom und damit zu niedrig. `HP_SCOP` in den Lauf-Tabellen ist richtig (mit Heißkanal).

### 15  Unterbrechungen, Wanduhrzeit, effektive Rechenzeit

- **Wächter:** protokolliert jede Unterbrechung eines Jahresprozesses mit Start, Ende und Dauer im Log und in `<Arbeitsordner>/interruptions.csv` (`year_step_guard.py`, `point_times.py`); über 10 Minuten steht ein Hinweis im Log. Der alte Wächter wurde um 11:49 beendet und mit dem neuen Code neu gestartet; er hat bisher nichts angehalten. Das Speicher-Gate vor dem Jahresschritt schreibt `wait_start`, `wait_end` und `short_readings` in `weg_ab.json`.
- **Lauf-Tabellen:** `runs_v12.csv` und `runs_v13.csv` haben die Spalten `wall_clock_s`, `compute_eff_s`, `interrupted_s`, `guard_hold_s`, `interrupted_gt10min` (Definition im Kopf von `point_times.py`). Alle bisherigen Zellen sind unverändert.
- **Punkte mit mehr als 10 Minuten Unterbrechung:** nur **`SB-HK0-WP0-T146-hub` (v13): 41 Minuten** (Warten auf die Wiederholung nach dem Speicherabbruch; Wanduhr 20,4 h, effektiv 19,7 h einschließlich des abgebrochenen Versuchs). Alle anderen unter 3 Minuten.
- **Alte Spalte `runtime_s` nicht verwenden:** bei MM (Weg A) doppelt gezählt, bei fortgesetzten Punkten zu klein.
- Zeiten sind verstrichene Zeit, nicht CPU-Zeit. Tests grün (`test_v13_cop`, `test_stufe1d_guards`, `test_v13_decomp`, `test_v13_eval`; zusammen 35).

### 16  Teil D — Abschluss (2026-12-05, ohne Solver)

Alle 10 Läufe von v13 sind fertig, jeder mit `balance_status = ok` und akzeptiertem Start; Abgleich der Annuitäten ohne Abweichung. **Nach dem Auftrag ist hier STOPP.** Nicht gestartet: Stufe 2, MM-Neurechnungen, Neurechnung ungenauer Punkte, Läufe ohne Strafe.

**Vorbehalt vor allen Zahlen:** Eingangsdaten je 3 Stunden konstant (Abschnitt 12), Quellpunkte mit WP-Wärme über der Abwärmegrenze (Abschnitt 14). Die Zahlen sind so nicht ins Paper übernehmbar; die Entscheidung dazu ist offen.

#### 16.1  Speicherwert SB, 146 MWh, Variante (ii) [k€/a]

| Punkt | S_T mit Strafe (Intervall) | ohne Strafe (Punktschätzung) | Urteil |
|---|---|---|---|
| HK0 Hub, WP 0 | [35,3; 93,7] | 153,9 | lohnt |
| HK0 Hub, WP 8 | [−1,5; 57,3] | 106,8 | nicht aufgelöst |
| HK0 Quelle, WP 8 * | [154,3; 186,9] | 243,2 | lohnt |
| HK2 Hub, WP 0 | [174,3; 212,9] | 347,2 | lohnt |
| HK2 Hub, WP 8 | [86,0; 130,5] | 247,6 | lohnt |
| HK2 Quelle, WP 8 * | [169,4; 223,6] | 250,3 | lohnt |
| HK2-RL40 Quelle, WP 8 * | [−123,1; 174,4] | −49,1 | nicht aufgelöst |
| HK2-RL35 Quelle, WP 8 * | [35,0; 176,3] | 107,4 | lohnt |

\* Quellpunkt: Speicherwert überschätzt (Abschnitt 14). Vollständig mit MM (unverändert, überall negativ), Preisvarianten und Kennzahlen: `tables/endtabelle.md`; HK2-RL: `tables/hk2rl.md`.

#### 16.2  HK2-RL (nur SB)

| Größe | HK0 | HK2 (RL 45) | HK2-RL40 | HK2-RL35 |
|---|---|---|---|---|
| TAC WP0-T0 [M€/a] | [23,220; 23,242] | [24,669; 24,705] ungenau | [23,338; 23,360] | [22,932; 22,953] |
| gegen HK0 [M€/a] | – | [+1,427; +1,485] | [+0,096; +0,140] | [−0,309; −0,267] |
| vom HK2-Nachteil verbleiben | – | 100 % | 6 bis 10 % | nichts (−22 bis −18 %) |
| TAC WP8-T0 [M€/a] | [23,114; 23,133] | [24,016; 24,051] ungenau | [22,922; 22,951] ungenau | [22,571; 22,598] ungenau |
| AVA-Wärme WP 0 / WP 8 [GWh/a] | 341,5 / 341,2 | 320,5 / 320,6 | 336,5 / 336,4 | 338,2 / 337,1 |
| Stunden mit voller Einspeiseleitung (WP 0) | 298 | 4.608 | 2.028 | 822 |
| S_T WP 8, Quelle [k€/a] * | [154,3; 186,9] | [169,4; 223,6] | [−123,1; 174,4] | [35,0; 176,3] |
| Break-even Tankpreis [€/m³] (angesetzt) | [697; 781] (299) | [1.044; 1.269] (344) | [−212; 1.159] (355) | [543; 1.260] (366) |

- **40 °C holt den HK2-Nachteil fast ganz zurück, 35 °C dreht ihn:** RL35 ist ohne WP um 0,27 bis 0,31 M€/a billiger als HK0.
- Mechanismus (Abschnitt 10, `tables/hk2rl_zerlegung.md`): 86 bis 91 % der Erholung gegen HK2 sind Transportkapazität (mehr AVA-Wärme), 4 bis 8 % Netzverluste. Der COP trägt nichts bei, **weil das Modell den Rücklauf nicht in den COP führt** (Abschnitt 13).
- **Speicherwert je Rücklaufstufe: nicht trennbar**, die Intervalle überlappen. RL40 ist nicht aufgelöst, weil der Quellpunkt 1,16 % breit ist (269 k€/a, mehr als der gesuchte Wert); die Monatsblöcke 6 und 7 blieben auch im zweiten Durchgang bei 44 und 48 % Lücke. Nach der Regel nicht wiederholt.

#### 16.3  I_S am Hub (gleiche Anschlussleistung)

| HK | cap_p T / WT | I_S [k€/a] | Urteil |
|---|---|---|---|
| HK0 (neu, C1) | 94,86 / 94,86 MW | [−95,2; +22,0] | nicht aufgelöst |
| HK2 | 146 / 146 MW | [−113,4; −30,2] | Substitute |

#### 16.4  Standort (Hub gegen Quelle, WP 8)

| Vergleich | HK0 | HK2 |
|---|---|---|
| Hub unbeschränkt gegen Quelle, 28,2 k€/MW | Quelle höher [−169,6; −115,8] | Quelle höher [−101,9; −74,6] |
| gleiche Anschlussleistung (C3) | Quelle höher [−86,4; −37,3] | **Hub höher** [+48,9; +79,6] |

Differenz jeweils S_T(Hub) − S_T(Quelle). Weil die Quelle durch den Heißkanal-Fehler bevorzugt ist, hält nur „Hub höher“ bei HK2 / gleicher Anschlussleistung gegen diesen Fehler; alle Zeilen „Quelle höher“ sind offen.

#### 16.5  Genauigkeit und Rechenzeit

| Punkt | Breite | Wanduhr [h] |
|---|---|---|
| SB-HK0-WP0-T146-hub | 0,158 % ungenau | 20,4 |
| SB-HK0-WP8-T146-hub | 0,173 % ungenau | 22,8 |
| SB-HK2-WP8-T146-hub-cap42 | 0,051 % | 12,1 |
| SB-HK0-WP8-T146-hub-cap25 | 0,153 % ungenau | 22,2 |
| SB-HK2RL40-WP0-T0 | 0,095 % | 4,7 |
| SB-HK2RL40-WP8-T0 | 0,123 % ungenau | 4,7 |
| SB-HK2RL35-WP0-T0 | 0,090 % | 4,7 |
| SB-HK2RL35-WP8-T0 | 0,121 % ungenau | 4,9 |
| SB-HK2RL35-WP8-T146-source | 0,502 % ungenau | 20,2 |
| SB-HK2RL40-WP8-T146-source | 1,158 % ungenau | 22,4 |

**Die Laufzeitschätzung war deutlich zu niedrig:** geschätzt 53 bis 80 Punktstunden und 1,1 bis 1,7 Tage, gebraucht 139 Punktstunden und 2,8 Tage (02.12. 23:49 bis 05.12. 19:16). Auch die Angabe zur Neurechnung in Abschnitt 12 war zu niedrig und ist dort korrigiert: 232 Stunden für alle 28 gültigen Punkte, bei zwei Spuren knapp 5 Tage.

#### 16.6  Korrektur zur Vorab-Auswertung HK2-RL

Oben steht, die statisch gerechneten „0 Stunden voll“ bei RL40 und RL35 seien eine Untergrenze der Entlastung. **Das war falsch herum.** Der gelöste Lauf nutzt die frei werdende Kapazität; die Einspeiseleitungen sind bei RL40 in 2.028 und bei RL35 in 822 Stunden voll. Die statische Zahl überschätzte die Entlastung. Die übrigen Vorab-Werte (ΔT_TES, Grenzen, Tankvolumen) stimmen mit den Läufen überein.
