# AGENT-AUFTRAG Paper 2 — v13.1 „Bepreisung, Endtabelle, HK2-Einordnung“ (2026-12-02)

Zuerst: unverändert als `docs/paper_2/agent_prompts/v13_1_Bepreisung.md` ablegen.
Antwort auf deinen Kurzreport vom 02.12. (Preisansatz, HK2-Herleitung, v12_eval). **Kein Solver-Lauf** in diesem Auftrag, außer
ausdrücklich in Teil A2 beschrieben. Beweisregel wie bisher.

## Teil 0 — Git
- [x] Alle uncommitteten Dateien (REPORT_v13, HK2_Herleitung, hk2_mechanism*, v12_eval.py, v12/tables/, test_v12_eval.py)
  committen und pushen. Ab jetzt jeden abgeschlossenen Teil sofort committen und pushen.

## Teil A — Preisansatz Speicher (Entscheidung)

**A1 Tankpreis.** Gültig ist die dokumentierte Annahme: drucklose Stahltanks mit der **degressiven Kostenkurve** aus
`storage_geometry.yaml` (Technologieentscheidung 04.09.). 1.200 €/m³ + 100 k€/Tank (α·V + β·N) ist der überholte
Druckbehälteransatz vom Juli. Dass der Festauslegungspfad (`investable=False`) ihn noch nutzt, ist ein Fehler im Pfad, kein
gewollter Ansatz. Neu bepreisen (Konstante, kein Solver) mit V und N der jeweiligen Stufe. Belegen: €/m³-Äquivalent je Stufe
und Netz.

**A2 Anbindungsleistung.** 146 MW (P/E × E) war nicht gewollt. Die Anbindung ist physikalisch auf 51,8 MW begrenzt
(Leitungsquerschnitt; Grenze der investierbaren Läufe). Vorgehen:
1. Je Speicherpunkt die tatsächlich genutzte Leistung aus der Lösung: max. Lade- und max. Entladeleistung [MW] und Stunden
   über 51,8 MW.
2. Liegt das Maximum ≤ 51,8 MW: Anbindung mit der **tatsächlich genutzten Höchstleistung** bepreisen (Konstante, gültig,
   weil der Betrieb mit dieser Anbindung zulässig bleibt). Zusätzlich die Variante „51,8 MW“ ausweisen.
3. Liegt es darüber: Der Betrieb verletzt die physikalische Grenze, der Punkt ist **ungültig**. Nicht neu bepreisen, sondern
   melden (Liste der Punkte, Stunden, Höchstwert). Neurechnung mit fixiertem cap_p = 51,8 MW erst nach meiner Freigabe.
4. Den Festauslegungspfad so korrigieren, dass er cap_p aus der Designdatei übernimmt und die 51,8-MW-Grenze erzwingt —
   als eigener Commit mit Test, **nicht** auf die vorhandenen Läufe anwenden (Code-Freeze für Stufe 1c bleibt).

**A3 Zyklenstrafe 2 €/MWh.** Herkunft belegen (Commit, Kommentar, Quelle). Dann:
- Ist sie eine belegte variable Betriebskost (Pumpen, Verschleiß, mit Quelle): bleibt Teil der TAC, im Paper als variable O&M.
- Sonst ist sie eine numerische Regularisierung. Dann bleibt das zertifizierte Intervall **mit** Strafe das Hauptergebnis,
  und zusätzlich wird je Punkt die Punktschätzung **ohne** Strafe ausgewiesen (UB − Strafe der besten Lösung).
- In jedem Fall: Strafe je Punkt als eigene Spalte.

## Teil B — Endtabelle (`v12_eval.py`, ersetzt deine eigene Ableitung, wo sie abweicht)

**B1 Aufteilung des Speicherwerts** S_T = TAC_ref − TAC_T, Referenz = gleiches Design ohne Speicher (gleiche WP, gleiche HK):
| Teil | Definition |
|---|---|
| A_tank | Tankkosten (Volumen-/Stufenterm ohne Leistungsanteil) × (Annuitätenfaktor + O&M-Satz) |
| A_conn | power_capex_eur_per_mw × bepreiste Anbindung (A2) × (Annuitätenfaktor + O&M-Satz) |
| Strafe | Zyklenstrafe der Lösung (A3) |
| B | Betriebseinsparung = S_T + A_tank + A_conn (Intervall wie S_T, verschoben) |

Jede Zeile aus `cost_breakdown.json` genau einer Kategorie zuordnen (Investition Speicher / Investition Anbindung /
Investition sonst / Betrieb / Strafe); Zuordnungstabelle im Report; Residuum = 0.

**B2 Je Speicherpunkt zusätzlich:** B je MWh Kapazität und je MWh entladen; Entladung direkt vs. Vorwärmung [MWh];
Zyklen/a; genutzte Höchstleistung (A2); **Break-even-Tankpreis** [€/m³] = (B − A_conn) / ((Annuitätenfaktor + O&M) · V_m³)
als Intervall, daneben der angesetzte degressive Preis.

**B3 Drei Preisvarianten nebeneinander:** (i) wie gerechnet, (ii) Tank degressiv + Anbindung genutzte Höchstleistung
(**Hauptvariante fürs Paper**), (iii) Tank degressiv + Anbindung 51,8 MW.

**B4 Interaktionsterm** I_S für beide Netze, beide HK, beide Standorte, Intervallformel aus v12 Teil E2, Unit-Test.
- Belegen (Test): I_S ist unabhängig von A_tank und A_conn, solange beide Speicherpunkte dieselbe Stufe und Anbindung haben
  (die Annuitäten heben sich auf). Ist die Anbindung nach A2 punktweise unterschiedlich bepreist, die Differenz ausweisen.
- Quelle: I_S ist dort strukturell (Ecke (0,T) analytisch). In der Tabelle als „strukturell“ führen und stattdessen den
  Speicherwert bei vorhandener WP an der Quelle berichten.

**B5 Form:** `v12/tables/endtabelle.csv` + `.md`; ungenaue Punkte markiert; alle Werte als Intervall; Spalte für
Preisvariante.

## Teil C — HK2 einordnen (nur lesen)
1. Gilt der konstante Rücklauf 45 °C (SB) / 51 °C (MM) nur für HK2 oder auch für HK0? Woher kommt der HK0-Rücklauf
   (Messreihe 2025 oder Konstante)? Mittel des Vorlaufs HK0 SB (frühere Angabe Messung 2025: 99,9 °C — passt das zur
   Spreizung 38,3 K?).
2. `feeder_trl_sensitivity.json` (19.11.): Wer hat es erzeugt, mit welchem Code? Wenn kein Skript auffindbar: nicht verwenden.
3. Vorbereitung (nur Plan, kein Lauf): Was kostet eine Variante **HK2-RL** (HK2 mit abgesenktem Rücklauf, z. B. 40 °C und
   35 °C, Boden T_RL + 15 K unverändert) an Rechenzeit — nur WP0-T0 und WP8-T0 und der bessere Speicherpunkt je Netz?

## Ablieferung
Report `v13/REPORT_v13_1.md`: 0 → A (Tabelle genutzte Leistung je Punkt, Herkunft Strafe) → B (Endtabelle) → C.
Keine Läufe starten. Danach STOPP.
