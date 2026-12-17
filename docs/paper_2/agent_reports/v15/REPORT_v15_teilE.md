**SPUR-STAND:** **beide Spuren belegt, keine leer.** Spur A: `MM-HK2-WP0-T0-none-plus30` seit 17.12. 09:49, Spur B: `MM-HK0-WP0-T0-none-plus30` seit 17.12. 09:49. Davor waren die Spuren leer, weil nichts Freigegebenes übrig war (Spur B seit 05:20, Spur A seit 07:22); mit der Freigabe der ±30 %-Läufe sind beide Spuren innerhalb weniger Minuten gestartet (Start­prüfung 8 von 8 Punkten ok). Alle acht Punkte sind in der Warteschlange `stufe7`; mit je rund 2,4 h Rechenzeit je Punkt sind sie voraussichtlich am 17.12. gegen 19:30 fertig.

# v15 Teil E — ±30 %-Läufe, Buchung, Direktanteil, Mechanismus Memmingen (Stand 2026-12-17, 10:08)

Geschrieben für: Lukas, als Antwort auf die Anordnung vom 17.12. (vier Punkte, danach Stopp). Zwei Punkte sind fertig (Buchung, Direktanteil), einer ist ohne Solver beantwortet (Mechanismus mit der Frage nach den 120 €/MWh), einer läuft (±30 %).

## 1  ±30 %-Läufe: laufen, Auswertung bereit

- **Punkte:** WP0-T0 und WP0-T14-hub, je HK0 und HK2, je `plus30` und `minus30`, Weg A (2,5 h, Seed = WP0-T0 derselben Variante), Start­prüfung vor dem Start. Eigene Lauf-IDs (`MM-HK2-WP0-T0-none-plus30` usw.) und eigene Ergebnisordner; die Basispunkte sind unberührt.
- **Wie die Variante gewählt wird:** über die vorhandene Umgebungsvariable `ENERGIS_INPUT_ROOT` (der Lader sucht dort vor dem Repository). Je Variante liegt eine geprüfte Kopie der Datei unter `output/v15_sens/<variante>/inputs_v15/mm/Import_Data_Memmingen_v15.csv` (SHA-256 gleich der Quelldatei). **Konfiguration, Modellcode und Modell-Schlüssel (`e070833f6bff1f68`) sind unverändert**; geändert sind nur Skripte (Warteschlange, Entwürfe, Watcher) und Tests (Commit 53b529b).
- **Nachweis, dass die Variante wirklich geladen wird:** der Zielwert von HK2 plus30 liegt bei 523 764 €/a gegen 494 383 €/a der Basis (+5,9 %, bei +5,0 % Jahreswärme); die Auswertung prüft außerdem die Jahreswärme jedes Laufs gegen 12,33 / 11,15 GWh.
- **Ein Fehlstart, behoben:** Die erste Startprüfung hat alle acht Punkte markiert, weil die Entwurfsdatei einen unbekannten Schlüssel (`input_variant`) enthielt. Das ist ein Fehler meines Skripts, nicht des Modells; Schlüssel entfernt, Marken gelöscht, Neustart um 09:48 (Log des ersten Versuchs: `output/v14/_launch/stufe7_queue_try1_design_key.log`).
- **Auswertung:** `python scripts/paper_2/v15_sens_eval.py` (ohne Solver) → `tables/mm_sens30.md` / `.csv`: S_T am Hub je Variante mit denselben Formeln wie die Endtabelle und die Verschiebung gegen die Basis. Die Basiszeilen reproduzieren die Endtabelle exakt (HK0 [7,0; 8,5], HK2 [10,6; 11,6] k€/a); die Variantenzeilen stehen auf „ausstehend“, bis die Punkte fertig sind.

## 2  HK2-Quellpunkt in `runs_v14.csv` neu erzeugt und geprüft

`runs_log.py` neu über alle Ergebnisordner laufen lassen (in eine Prüfdatei, nicht über die gebuchte Datei): **alle 28 Zeilen sind in jeder Zelle gleich der gebuchten Datei** (Zahlen mit relativer Toleranz 10⁻⁹, Text exakt). Die Zeile `MM-HK2-WP1-T14-source` stimmt mit der Primärdatei `wega.json` auf alle Stellen überein (UB 632 903,0039, LB 617 086,8845, Breite 2,49898 %); die Kostenspalten summieren sich auf 632 903,0039 €/a (Abweichung 3·10⁻⁷ €). Die Zeile war also nie von Hand getippt: von Hand war nur der Aufruf, weil der Wrapper der Warteschlange beim Umstellen beendet worden war.

## 3  `TES_direct_share` aus den Paper-Tabellen gestrichen

Spalte und Hinweis sind aus den Generatoren `v14_eval.py` und `v15_eval.py` entfernt; neu erzeugt sind `v14/tables/endtabelle.csv|md` und `v15/tables/endtabelle_mm.csv|md`. Alle anderen Zellen sind unverändert (Zelle für Zelle gegen den vorigen Stand geprüft); Entlademenge und Zyklen bleiben. Commit a80f1fe. **Nicht angefasst, falls Sie es auch dort wollen:** die Rohspalte `TES_direct_share` in den Lauftabellen (`runs_v12|13|14.csv`, von `runs_log.py` geschrieben, Rohdaten), die alte v12-Tabelle `v12/tables/t4_discharge_mode.csv` und der Berichtstext Teil A.

## 4  Mechanismus Memmingen (M1–M5, ohne Solver) — und die 120 €/MWh

Tabellen: `tables/mm_mechanismus.md` / `.csv` (Skript `v15_mm_mechanismus.py`, Commit 8fb8b60). Sechs Paare: HK0 und HK2 je WP0 Hub (wie Stadtbach), WP1 Hub, WP1 Quelle. M1 Kostenzeilen, M2 Wärme und Strom je Erzeugerklasse, M3 Spitzen und Leistungspreis, M4 Laden und Entladen nach Preisquartil und Spitzenstunden, M5 Wert je entladener MWh. Die Zeilen schließen auf den Euro genau auf die Zielwert-Differenz, der Betriebswert B aus den Zeilen liegt in jedem Paar im zertifizierten Intervall der Endtabelle.

**Warum rund 120 € je entladene MWh (Hub, WP0):** B/Entladung ist 121,0 €/MWh bei HK0 (zertifiziert [119,9; 124,8]) und 126,6 bei HK2 ([125,7; 129,1]).

1. **Was verdrängt wird:** Gaskesselwärme (Brennstoff + CO₂ 87,3 €/MWh) wird durch Biomassewärme (25,9 €/MWh) ersetzt, Unterschied 61,4 €/MWh.
2. **Wie viel pro entladener MWh:** je entladener MWh sinkt die Kesselwärme um **2,17 MWh** (HK2: 2,23), davon 0,97 MWh Spitzendeckung und **1,20 MWh Mindestlast-Überhang**; die Biomassewärme steigt um 2,40 MWh (darin 0,22 MWh Speicherverlust).
3. **Der Mindestlast-Überhang:** Der Gaskessel hat 13 MW und eine Mindestlast von 10 % = 1,3 MW (Konfiguration `min_load: 0.1`). Ohne Speicher läuft er in 529 Stunden (HK0), in 503 davon genau auf 1,3 MW. Nur 323 von 693 MWh Kesselwärme decken Bedarf über der Biomassegrenze von 3,3 MW; **370 MWh (53 %) verdrängen Biomassewärme, die verfügbar wäre** (die Biomasse liegt in diesen Stunden 368 MWh unter ihrer Grenze). Der Speicher entlädt 307 MWh, alle in Stunden mit Bedarf über 3,3 MW (293 MWh in Kesselstunden der Referenz); damit bleibt der Kessel nur noch 18 Stunden an.
4. **Rechnung:** 2,17 × 87,3 = 189,7 € eingespart, 2,40 × 25,9 = 62,2 € mehr Biomasse, bleibt 127,5; abzüglich Zyklenstrafe 4,4, variabler Betrieb 1,5 und die kleinen Zeilen für KWK, Strom, Leistungspreis und übrige (zusammen −0,6) ergibt 121,0. **Mehr als die Hälfte** des Bruttowerts (1,20 × 61,4 = 73,7 von 127,6 €/MWh, 58 %) kommt aus dem Mindestlast-Überhang, nicht aus der verdrängten Spitzenenergie.
5. **Kein Preisgeschäft:** mittlerer Preis beim Laden 121 €/MWh, beim Entladen 130 €/MWh; Laden und Entladen verteilen sich gleich auf die Preisquartile (Q4: 51 % / 56 %); die Änderung des KWK-Stroms liegt unter ±10 MWh/a, Stromerlös und Netzbezug zusammen unter 1 k€/a. Anders als bei Stadtbach (Stromerlös der KWK ist dort der größte Hebel) ist der Hebel in Memmingen die **Spitzenrasur des Gaskessels**.
6. **Die Luft-Wärmepumpe läuft am Hub nie** (0 MWh Wärmepumpenwärme in WP1-T0 und im Hubpunkt); WP1 Hub ist dispatch-gleich zu WP0 Hub (B 36,8 gegen 37,2 k€/a). Das erklärt, warum I_S am Hub nicht aufgelöst ist.
7. **Quelle:** Die Wärmepumpe lädt den Speicher (302 / 264 MWh Strom); die Netzbezug-Spitze steigt um 0,17 / 0,20 MW, der Leistungspreis kostet 22,0 / 25,1 k€/a (−113 / −131 €/MWh entladen) und frisst den Brennstoffgewinn auf. B bleibt bei 5,1 / 0,1 k€/a gegen 33 / 27 k€/a Speicherkosten.

**Vorbehalt, der Sie betrifft:** Der Faktor 2,17 und damit mehr als die Hälfte des Hubwerts beruht auf der Mindestlast des Gaskessels von 10 % (1,3 MW), einem Konfigurationswert ohne Quelle im Kommentar. Ohne Mindestlast bliebe aus den Tabellen gerechnet nur die Spitzendeckung: 0,97 × 61,4 − 0,22 × 25,9 ≈ 54 €/MWh brutto, also grob 40 % des jetzigen Werts. Das ist eine Rechnung aus den Tabellen, **kein Lauf**. Ist die Mindestlast des Kessels belegt?

## Offen (Entscheidung bei Lukas)

- Mindestlast des Gaskessels (10 % von 13 MW) belegen oder zur Sensitivität machen (neuer Lauf nötig, nicht gestartet).
- Methode der Quellpunkte (Weg A statt Weg AB, siehe Teil D) und erneuter Lauf der imprecise Punkte.
- Einheit `WRG1Q_MW` bleibt unbestätigt (nur Stadtbach-Punkte mit Abwärmequelle).
- Rohspalte `TES_direct_share` in den Lauftabellen: lassen oder streichen.

Nach den ±30 %-Läufen und der Auswertung **Stopp**; die Tabelle `mm_sens30.md` wird beim Ende des letzten Punktes erzeugt und der Bericht dann um einen kurzen Abschnitt ergänzt.

## Hinweis zum Wächter

Der Wächter (`v14_watch`) lief seit dem 11.12. mit altem Code und kannte weder das Log der Stufe 6b noch das der Stufe 7; das Ende der beiden Quellpunkte hat er deshalb nicht selbst gemeldet (ich habe die Läufe mit einem eigenen Monitor verfolgt). Er ist jetzt neu gestartet (Prozess seit 09:51, Zustandsdatei und Offsets erhalten), kennt `stufe6b` und `stufe7` und hat die Ereignisse der Stufe 6b nachgetragen.
