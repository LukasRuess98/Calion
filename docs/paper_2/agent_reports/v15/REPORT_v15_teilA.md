**SPUR_LEER_NICHTS_FREIGEGEBEN:** Spur B leer seit 10.12. 21:50 (rund 16 h), bleibt nach Auftrag v15 bis zum Ende von Teil B frei für Memmingen. Spur A war leer von 11.12. 05:30 bis 13:50 (8 h 20 min) und rechnet seit 13:50 den Maskenpunkt (Stufe 5, siehe unten).

# v15 Teil A — Entlademodus und Hub-Mechanismus (ohne Solver, Stand 2026-12-11, 14:20)

Geschrieben für: Lukas, als Antwort auf Teil A des Auftrags v15 (`docs/paper_2/agent_prompts/v15_Memmingen_Hubmechanismus.md`). Tabellen: `docs/paper_2/agent_reports/v15/tables/hub_mechanismus.md/.csv`, erzeugt von `scripts/paper_2/v15_hubmechanismus.py` (5 Tests grün).

## A1  Entlademodus je Standort

**Wo festgelegt.** Eine einzige Umgebungsvariable für alle Standorte, Netze und Szenarien, kein Eintrag in `scenarios.yaml` oder in einer Designdatei:

| Stelle | Inhalt |
|---|---|
| `scripts/paper_2/scenario_runner.py:1011` | `CALION_TES_DISCHARGE_MODE`, Standard `preheat`, sonst `mask`; geschrieben als Asset-Parameter `discharge_mode` (:1012) |
| `scenario_runner.py:985–993` | Maske `mask[t] = 1`, wenn `T_VL(t) ≤ t_store_max_c − HX-Annäherung` = 95 − 3 = **92 °C**; der ganze Block (Maske und Modus) entfällt mit `CALION_TES_NO_DISCHARGE_MASK=1` |
| `scenario_runner.py:1013–1032` | Vorwärmbetrieb: `alpha(t) = max(0, (T_VL(t) − 92) / (92 − T_RL(t)))` |
| `calion/models/blocks/geometric_storage.py:658–664` | Modus `mask`: `Qd[t] ≤ cap_p · mask[t]` |
| `calion/models/component_assembler.py:635–712` | Modus `preheat`: Wärme der anderen Erzeuger am selben Knoten `≥ alpha(t) · Qd(t)` |

Die v14-Läufe laufen alle ohne gesetzte Variable, also mit `preheat`. Die Variable wird nicht in den Ergebnissen mitgeschrieben (`tank_config` enthält `discharge_mask_hours_blocked`, aber nicht den Modus): wer es später nachlesen will, sieht den Modus nur am Log („discharge mask ON …“ gegen „v9 E3b preheat mode“).

**Physik oder Wahl.** Physik (Technologie, `configs/paper_2/storage_geometry.yaml`): Der atmosphärische Tank hat 95 °C Obergrenze und liefert nach dem Wärmetauscher höchstens 92 °C. Wahl (Konfiguration): wie Stunden behandelt werden, in denen der Netzvorlauf über 92 °C liegt. `mask` verbietet die Entladung (Untergrenze des Speicherwerts), `preheat` erlaubt sie mit Nachheizung, `NO_DISCHARGE_MASK` hebt jede Einschränkung auf (Obergrenze).

**„Vorwärmung“ physikalisch.** Der Tank heizt den Rücklauf von `T_RL` auf 92 °C vor, ein Erzeuger am selben Knoten heizt von 92 °C auf `T_VL` nach. Der Anteil der Tankwärme, der so nachgeheizt werden muss, ist `alpha`. Am Hub (`j_hkw`) können nur die Anlagen am selben Knoten nachheizen: HKW (KWK), P2H bestehend, EK und Wärmepumpe (soweit gebaut); die Kessel hängen an anderen Knoten (`j_pss`, `j_psw`) und zählen nicht.

**Gibt es einen Modus, der beides erlaubt?** Ja, `preheat` selbst: Stunden mit `alpha = 0` (Vorlauf ≤ 92 °C) sind reine Direktentladung, Stunden mit `alpha > 0` sind Entladung mit Nachheizung. Wie oft was gilt, hängt nur von der Heizkurve ab, nicht vom Standort:

| Punkt | Stunden mit alpha > 0 | mittleres alpha dann | Anteil Direktentladung nach alpha | Anteil nachgeheizter Tankwärme | `runs_log` „Direktanteil“ |
|---|---|---|---|---|---|
| HK0 Hub WP0 / WP8 | 8.347 | 0,255 | 0,02 | 0,40 / 0,39 | 0,00 |
| HK0 Quelle WP8 | 8.347 | 0,255 | 0,00 | 0,40 | 0,10 |
| HK2 Hub WP0 / WP8 | 45 | 0,047 | 0,99 | 0,00 | 0,00 |
| HK2 Quelle WP8 | 45 | 0,047 | 0,98 | 0,00 | 0,99 |
| HK2RL35 Hub WP0 / WP8 | 45 | 0,047 | 0,99 | 0,00 | 0,00 |

**Befund: Der „Direktanteil 0,00 am Hub“ ist ein Kennzahlfehler, kein Betriebsunterschied.** `scripts/paper_2/v12/runs_log.py:68–75` zählt eine Entladung als direkt, wenn die Knotentemperatur am Speicherknoten ≤ `t_store_max` ist. Der Hubknoten `j_hkw` steht in `node_temperatures.csv` in jeder Stunde jedes Laufs bei 130,0 °C, der Quellknoten `j_man` folgt der Heizkurve (HK2: Mittel 70,2 °C). Die Spalte vergleicht also Knotentemperaturen, nicht Modi; am Hub ist sie per Konstruktion 0. Die Entladeregel (Maske/alpha) benutzt dagegen die Netz-Vorlaufreihe `T_VL`, nicht die Knotentemperatur, und ist an beiden Standorten dieselbe. **Bei HK2 und HK2RL35 entlädt der Hub damit zu 99 % direkt, wie die Quelle; Standort und Modus sind dort nicht vermischt.** Bei HK0 gilt an beiden Standorten, dass etwa 40 % der Tankwärme nachgeheizt werden müssen. Offen: ob der feste Wert 130 °C am Hubknoten physikalisch gemeint ist (Erzeuger-Einspeisetemperatur) habe ich nicht verfolgt; die Entladeregel hängt nicht davon ab.

Folgerung für die Spalte „Direktanteil“ in E3 der Endtabelle v14: Sie sollte nach alpha neu definiert werden (Entladeenergie in Stunden mit alpha = 0), das geht aus den Dateien ohne Solver. Ich habe sie noch nicht geändert; sag Bescheid.

**Spur A (Stufe 5), jetzt laufend.** Der Modus ist über die vorhandene Variable umstellbar, es braucht keinen Modellcode. `SB-HK2-WP0-T146-hub-mask` (Szenario `SB-S1-HK2`, WP 0, 146 MWh, 50 MW) läuft seit 13:50 mit `CALION_TES_DISCHARGE_MODE=mask` auf Spur A (CPU 0–15), eigener Arbeitsordner, der fertige Referenzpunkt bleibt unberührt. Beleg: Startprüfung 1 von 1 ok (mit der Variable gebaut), Code-Schlüssel unverändert `a7d67f6d2f31f5fe`, Log des Laufs „discharge mask ON … 45/8760 h blocked“ (Jahr) und „9/912 h blocked“ (Block 1). Vorab-Erwartung aus der Tabelle oben: **Die Maske unterscheidet sich vom Referenzmodus bei HK2 nur in 45 von 8.760 Stunden** (statt Nachheizung dort Entladeverbot, mittleres alpha 0,047), das Ergebnis sollte also fast gleich sein. Der Lauf bestätigt das mit einer Zahl; er zeigt keinen Standorteffekt. Für die Frage „was kostet die Nachheizung?“ wäre der HK0-Hub der aussagekräftige Punkt (Maske sperrt dort 8.347 Stunden, 95 %); das ist eine eigene Freigabe, ich starte ihn nicht ohne Wort.
Prüfgrenze: Die Ausrichtungsprobe (Modul `align_test`, 3 Fenster Jahr / Februar / Dezember, Fall `SB-S1-HK2` Hub) wurde in Maskenmodus zur Kontrolle als Aufbau ohne Solve gelaufen: Blöcke bestehen (235 von 235 geprüften Größen ok, `preheat` 236 von 236; die eine fehlende Größe ist die alpha-Reihe, die es in `mask` nicht gibt). Die Maskenreihe selbst ist keine geprüfte Größe der Probe; sie wird aus derselben `T_VL`-Reihe wie alpha abgeleitet und gleich indiziert. Alle drei Fenster (Jahr, Februar, Dezember) bestehen (235 von 235), Ergebnis liegt im Scratchpad der Sitzung, die gespeicherte Probe des Schlüssels ist nicht angefasst.

## A2  Mechanismus des Speicherwerts am Hub ohne Wärmepumpe (HK0 / HK2 / HK2RL35)

Zielwerte der besten Lösung (nicht die zertifizierten Schranken); die Zeilen summieren auf die Zielwertdifferenz auf weniger als 1 € (Test), S_T = 156 / 379 / 252 k€/a liegt in den zertifizierten Intervallen der Endtabelle E1 ([134; 196] / [340; 382] / [226; 265]).

| k€/a (positiv = der Speicher spart) | HK0 | HK2 | HK2RL35 |
|---|---|---|---|
| **KWK-Stromerlös** | **+579** | **+789** | **+640** |
| Brennstoff + CO₂ zusammen | −110 | −81 | −112 |
| davon Gas KWK (HKW, GT-Ost), Brennstoff + CO₂ | −736 | −870 | −637 |
| davon Gas Kessel, Brennstoff + CO₂ | +675 | +774 | +544 |
| Netzbezug, O&M, Leistungspreis, Dump zusammen | −9 | −15 | +3 |
| = B ohne Zyklenstrafe-Wirkung | +460 | +693 | +532 |
| Zyklenstrafe (2 €/MWh) | −105 | −144 | −121 |
| Investition (Tank + Anschluss) | −199 | −169 | −159 |
| = S_T | **156** | **379** | **252** |

(Das Rest-Glied der Aufteilung Brennstoff/CO₂ gegen die Gesamtzeilen ist −2 / +27 / +15 k€, in der Tabelle M1 ausgewiesen.)

1. **Der Wert ist der Stromerlös der KWK, nicht eingesparter Brennstoff.** Brennstoff und CO₂ sind in allen drei Fällen netto eine Mehrausgabe (−81 bis −112 k€): Der Speicher lässt die KWK mehr Gas verbrennen (+6 bis +8 GWh Wärme, KWK-Strom +1,6 bis +2,0 GWh) und verdrängt dafür Kesselwärme (−6 bis −9 GWh). Der Stromerlös übersteigt das zertifizierte B (mit Strafe, E1: Zielwert 355 / 548 / 411 k€) in allen drei Fällen (163 % / 144 % / 156 %).
2. **Zeitliche Verlagerung in teure Stunden.** Der Speicher wird zu 80–89 % der Ladeenergie im teuersten Preisviertel geladen (HK0 23,9 von 26,9 GWh, HK2 29,5 von 36,9, RL35 26,5 von 30,8) bei mittleren 154–163 €/MWh, und entladen bei 79–87 €/MWh (Spanne rund 75 €/MWh). KWK-Strom wandert um +4,4 / +5,7 / +4,9 GWh ins teuerste Viertel, aus den drei billigeren Vierteln heraus (−2,4 / −4,0 / −3,3 GWh).
3. **Löst der Speicher den Transportengpass bei HK2? Nein.** Die Stunden mit voller Einspeiseleitung (≥ 99 %, irgendeine der drei Leitungen) steigen mit Speicher, sie fallen nicht: HK0 314 → 335, **HK2 4.554 → 4.987**, RL35 815 → 913; die AVA-Leitung bei HK2 von 3.146 auf 3.803 Stunden. Laden und Entladen liegen nicht gezielt in Engpassstunden: bei HK2 41 % der Ladeenergie (15,3 von 36,9 GWh) und 43 % der Entladeenergie in den 52 % Engpassstunden der Referenz, also weniger als anteilig. Es gibt einen kleinen Nebeneffekt: Die AVA-Wärme steigt um +1,3 / +4,3 / +1,8 GWh (HK2 +1,3 %), das ist das einzige, was am Engpass hängt, und es ist im Strom- und Brennstoffsaldo schon enthalten. Der Hubspeicher entlastet die Einspeiseleitungen nicht, weil sie von AVA, BMHKW und GT-Ost nach Ost führen und der Hub an `j_hkw` an anderer Stelle sitzt.
4. **Warum ist der Wert bei HK2 am höchsten?** Die Rangfolge HK2 (379) > RL35 (252) > HK0 (156) folgt zwei Dingen, die die Tabelle zeigt: (a) wie viel Wärme am Hub überhaupt aus teurer Erzeugung (HKW, GT-Ost, Kessel) kommt: HK2 235 GWh, HK0 223, RL35 219; bei HK2 sind die billigen Einspeiseleitungen 52 % der Zeit voll (HK0 4 %, RL35 9 %), dadurch bleibt mehr Last für die KWK und die Kessel, also mehr zu verschieben. (b) Bei HK0 müssen rund 40 % der entladenen Tankwärme nachgeheizt werden (alpha, oben), bei HK2 und RL35 praktisch nichts. Dass RL35 unter HK2 liegt, passt zu (a) (weniger KWK/Kesselwärme am Hub, kaum Engpass); dass HK0 darunter liegt, passt zu (b). **Nicht einzeln getestet:** Ich habe weder (a) noch (b) mit einem getrennten Lauf belegt. Die Rangfolge selbst ist belegt, die Zuordnung der Ursache ist eine Lesart.
5. **Warum fällt der Wert mit sinkendem Rücklauf (RL35)?** Von HK2 (RL45) zu RL35 fällt der Speicherwert um rund 130 k€ (S_T 379 → 252), der Stromerlös um 148 k€, die Engpassstunden von 4.554 auf 815. Der Zusammenhang ist über die Engpassstunden da, aber nicht über eine Entlastung durch den Speicher: Mit weniger Engpass braucht das Netz weniger KWK-/Kesselwärme am Hub (Punkt 4a), das ist das, was der Speicher verschiebt.

**Grenzen.** (1) Zeilenwerte sind Werte der besten Lösung; die HK2- und RL35-Punkte sind „imprecise“ (Intervalle breit), die Aufteilung ist daher eine Größenordnung, keine zertifizierte Zahl. (2) Der Preis ist die Reihe `lambda_buy` des Laufs (Spotpreis, 89 €/MWh im Mittel); der Verkauf der KWK-Elektrizität nutzt im Modell dieselbe Reihe (nicht geprüft). (3) Die Zyklenstrafe (2 €/MWh ohne Quelle) steckt in B; ohne sie wären die S_T-Zielwerte um 105 / 144 / 121 k€ höher (Spalte „ohne Strafe“ der Endtabelle). (4) Die 50-MW-Grenze bindet in 363 / 498 / 442 Stunden; die Aufteilung gilt für den begrenzten Speicher.

## Lauf und Folge

- **100 MW am Hub (`SB-HK2-WP0-T146-hub`, Wert der 50-MW-Grenze):** Die erste Fassung der Anweisung nannte ihn sofort auf Spur B, der Auftrag v15 schreibt ihn **nach Memmingen** und hält Spur B für Memmingen frei. Ich habe den Auftrag v15 befolgt (später und ausführlicher), Spur B bleibt bis Ende Teil B leer. Willst du den 100-MW-Punkt jetzt auf Spur B, sag es: Er braucht eine Designdatei (`tes_power_mw: 100`), keinen Code, und nimmt Spur B für rund 12 Stunden.
- **Nächste Schritte:** Teil B (Memmingen-Daten, ohne Solver), Kurzreport vor den MM-Läufen.
