**SPUR_LEER_NICHTS_FREIGEGEBEN:** **beide Spuren leer.** Spur B seit 17.12. 05:20 (HK2-Quellpunkt fertig, rund 2 h), Spur A seit 17.12. 07:22 (HK0-Quellpunkt fertig). Es ist nichts Freigegebenes übrig: Teil C ist vollständig, nach Auftrag v15 endet die Arbeit mit Teil D. Die ±30 %-Varianten der Memmingen-Eingangsdatei (`_plus30.csv`, `_minus30.csv`) liegen bereit, sind aber **nicht freigegeben**; es läuft nichts darauf (Entscheidung bei Lukas, siehe „Offen“).

# v15 Teil D — Memmingen-Endtabelle, Stadtbach gegen Memmingen, Ergebnis Teil A2 (Stand 2026-12-17, 07:30)

Geschrieben für: Lukas, als Abschlussmeldung zu Teil C und D des Auftrags v15 (`docs/paper_2/agent_prompts/v15_Memmingen_Hubmechanismus.md`). Ohne Solver erzeugt aus `docs/paper_2/agent_reports/v14/runs_v14.csv` (28 Läufe) mit `scripts/paper_2/v15_eval.py`; alle Tabellen in `docs/paper_2/agent_reports/v15/tables/`.

## Kurzfassung

- **Teil C ist fertig:** alle 10 Memmingen-Punkte, plus `SB-HK2-WP0-T146-hub-100MW` (Breite 0,043 %, ok). Alle Bilanzprüfungen ok, keine Abweichung bei der Abstimmung der Tabellen (`balance gate []`, `reconciliation deviations []`). Modell-Schlüssel unverändert `e070833f6bff1f68`; Änderungen dieses Abschnitts nur an Skripten und Tests (21 Tests der Dateien `test_v15_eval.py` und `test_v15_cap_retry.py` bestanden).
- **Memmingen, Speicher am Hub (14 MWh, Anschluss 4,8 MW, Variante ii): lohnt knapp.** S_T [k€/a]: HK0 ohne Wärmepumpe [7,0; 8,5], mit Wärmepumpe [4,2; 9,1]; HK2 ohne [10,6; 11,6], mit [5,9; 11,7]. Alle untere Schranken über 0. Das sind 0,7–2,3 % der Kosten der Referenz ohne Speicher.
- **Memmingen, Speicher an der Quelle: lohnt nicht, sicher.** S_T mit Wärmepumpe HK0 [-23,8; -10,7], HK2 [-24,4; -3,6] k€/a; die obere Schranke liegt in beiden Fällen unter 0, obwohl beide Punkte imprecise sind. Hub gegen Quelle (gleiche Wärmepumpe, gleicher Anschluss): Hub höher um [18,1; 29,6] (HK0) und [14,5; 31,2] k€/a (HK2), die Intervalle überlappen nicht.
- **Stadtbach gegen Memmingen:** Der Betriebswert je MWh Kapazität (B/E) liegt bei HK0 ähnlich hoch (Intervalle überlappen), bei HK2 in Memmingen ein Fünftel bis ein Drittel niedriger; der **Tank je MWh ist in Memmingen etwa doppelt so teuer** (A_tank/E 1 691 / 1 276 gegen 792 / 570 €/(MWh·a)). Deshalb bleibt je MWh weniger übrig (Hub ohne Wärmepumpe: S_T/E 502–609 gegen 919–1 344 bei HK0, 760–828 gegen 2 329–2 619 bei HK2).
- **Teil A2 (Stadtbach-Hub):** Maske „nur direkt“ gegen Vorwärmung: kein messbarer Unterschied (TAC-Differenz [-2,8; 2,5] k€/a). 100 MW gegen 50 MW Anschluss: 100 MW sind **teurer**, TAC [44,5; 58,0] k€/a mehr; die zusätzlichen 50 MW sparen im Betrieb nur [33,7; 47,2] k€/a gegen 91,7 k€/a Mehrinvestition.

## Memmingen-Punkte und Genauigkeit

Weg A (9 000 s, zwei Stufen), Toleranz 0,20 %; nicht wiederholt, wenn imprecise.

| Punkt | Breite [%] | Urteil |
|---|---|---|
| HK0 WP0 ohne Speicher | 0,067 | ok |
| HK0 WP0 T14 Hub | 0,228 | imprecise |
| HK0 WP1 ohne Speicher | 0,528 | imprecise |
| HK0 WP1 T14 Hub | 0,262 | imprecise |
| HK0 WP1 T14 Quelle | 1,512 | imprecise |
| HK2 WP0 ohne Speicher | 0,049 | ok (optimal) |
| HK2 WP0 T14 Hub | 0,145 | ok |
| HK2 WP1 ohne Speicher | 0,811 | imprecise |
| HK2 WP1 T14 Hub | 0,148 | ok |
| HK2 WP1 T14 Quelle | 2,499 | imprecise |

Die Intervalle der Endtabelle sind aus den zertifizierten Schranken gebildet; die Breite der Referenz ohne Speicher (WP1: 0,53 % / 0,81 %) macht die Wärmepumpen-Intervalle am Hub breit, die Vorzeichen bleiben davon unberührt. Rechenzeit je Punkt rund 8 500 s (`compute_eff_s`), der 100-MW-Punkt 31 396 s.

## Mechanismus nach Kostenzeilen (`kostenzeilen.md`)

Ersparnis je Zeile = Referenz − Speicherpunkt, k€/a, obere Schranken, Summe exakt gleich der Differenz der Zielwerte.

- **Memmingen Hub (WP1):** Der Speicher spart **Brennstoff (+24 bis +26)** und **CO₂ (+12 bis +13)**; dagegen stehen Investition (−25 bis −31), fester Betrieb (−2), Zyklenstrafe (−1). Stromerlös und Leistungspreis bewegen sich kaum (< 1 k€/a).
- **Stadtbach Hub:** anderes Bild. Der Speicher bringt **Stromerlös (+529 bis +789)**, aber **Brennstoff und CO₂ steigen** (Brennstoff −76 bis −102), dazu Zyklenstrafe −99 bis −144 und Investition −159 bis −199. Das Vorzeichen der Brennstoffzeile ist in beiden Netzen entgegengesetzt. Ich lese das als Hinweis auf unterschiedliche Hebel (Stadtbach: Stromverkauf, Memmingen: Brennstoffverschiebung); eine Ursache ist damit **nicht** getestet, die Netze unterscheiden sich in Erzeugern, Daten, Wärmepumpenart und Methode.
- **Memmingen Quelle:** Brennstoff und CO₂ sparen zusammen +31 bis +32 k€/a (WP1), aber der Leistungspreis steigt um 22,0 (HK0) / 25,1 k€/a (HK2). Bei 127 240 €/(MW·a) sind das rund 0,17 / 0,20 MW zusätzliche Netzbezugsspitze (abgeleitet), weil der Tank über die Wärmepumpe geladen wird. Das, plus Investition −31 / −25, macht den Quellpunkt zu −28,0 / −27,2 k€/a (UB-Basis).

## Interaktion Wärmepumpe × Speicher (I_S, gleicher Anschluss 4,8 MW)

- Hub: HK0 [-4,9; 1,6], HK2 [-5,7; 1,0] k€/a — **nicht aufgelöst** (0 liegt im Intervall; Referenz WP1 ist imprecise).
- Quelle: strukturell (WP0-Punkt ist die analytische Ecke, Tank ohne Wärmepumpe nicht ladbar): HK0 [1,5; 15,3] (Komplemente, aufgelöst), HK2 [-5,0; 16,2] (nicht aufgelöst).

## Teil A2 als eigene Tabelle (`teil_a2_ergebnis.md`)

Stadtbach Hub, WP0, 146 MWh, HK2:

| Punkt | Anschluss | UB [k€/a] | Breite [%] | S_T (UB-Basis) [k€/a] |
|---|---|---|---|---|
| Vorwärmung (Standard) | 50 MW | 24 219,2 | 0,013 | 379,4 |
| Maske, nur direkt | 50 MW | 24 218,7 | 0,009 | 379,9 |
| Vorwärmung | 100 MW | 24 274,2 | 0,043 | 324,5 |

Die Vorwärmung (Entladung über Nachheizung) ist für den Speicherwert am Hub nicht nötig (die Maske liefert denselben Wert); die 50-MW-Grenze ist bei dem angesetzten Anschlusspreis nicht der begrenzende Faktor: mehr als 50 MW wären unwirtschaftlich.

## Abweichungen vom Auftrag (bitte prüfen)

1. **Quellpunkte mit Weg A statt Weg AB.** Auftrag: „Methode: Weg A; Quellpunkte Weg AB“. Mit Weg AB war Monat 1 beider Quellpunkte unzulässig: Die Spitzenschranke wird aus dem Netzbezug des Hub-Punkts abgeleitet (12,7 / 18,6 kW) und ist für den Quelldesign zu eng (Test am unzulässigen LP: unzulässig bei ≤ 0,0127 MW, zulässig bei 0,25 MW). Mit `weg_ab.py --cap-retry 0.25` (Monate 1 und 11 brauchten es) liefen die Blöcke, aber der Jahresschritt kam nicht voran (Lücke 4,4–5,3 %, über 3 000 s ohne neuen Incumbent, auch mit Start aus Binärwerten und MIPFocus 2). Deshalb beide Punkte mit Weg A (`--source-method wega`). Die Weg-AB-Versuche sind erhalten in `output/v14/stufe1/MM/_wegab_attempts/`. Die Schranken-Rückfallstufe 0,25 MW betrifft nur diese abgebrochenen Versuche; die Ergebnisse oben nutzen keine Schranke.
2. **Der HK2-Quellpunkt** wurde von Hand in `runs_v14.csv` gebucht, weil der Warteschlangen-Wrapper beim Umstellen beendet worden war (Eintrag in `stufe6b_queue.log`).
3. **Kennzahl „Direktanteil“** (`TES_direct_share`) ist am Hub nicht der Anteil ohne Nachheizung (Fehler der Kennzahl, Bericht Teil A, A2); sie steht in E3 mit Warnhinweis und ist nicht als Aussage gedacht.

## Offen (Entscheidung bei Lukas)

- Methode der Quellpunkte: Weg A (so gerechnet) oder Weg AB mit anderer Schranken-Regel (z. B. Schranke aus dem Quelldesign selbst statt vom Hub). Das Vorzeichen der Quellpunkte ändert sich dadurch voraussichtlich nicht, die Breite könnte kleiner werden.
- Erneuter Lauf der imprecise Punkte mit längerer Zeit (insbesondere die Referenzen WP1 ohne Speicher und die beiden HK0-Hubpunkte), um die Hub-Intervalle mit Wärmepumpe und I_S aufzulösen. Nicht gestartet, da nach Regel imprecise Punkte nicht wiederholt werden.
- ±30 %-Läufe zur Lückenfüllung V_22 / V_15 (19,1 % der Jahreswärme): nicht freigegeben.
- Einheit `WRG1Q_MW` bleibt unbestätigt (nur Stadtbach-Punkte mit Abwärmequelle betroffen, Datei `WRG_UNIT_CONFIRMED.txt` nicht angelegt).
- Neudefinition der Kennzahl „Direktanteil“ in E3.

**Stopp** nach Teil D, wie im Auftrag. Beide Spuren sind leer, der Watcher läuft weiter (Herzschlag alle 2 Minuten).
