# Prüfbericht vor dem Writing — Paper 2 (2026-12-21)

Unabhängige Prüfung aller Ergebnisse, die ins Paper gehen, auf Stand `p2_v9_consolidation@9a3975c`. Grundlage: `agent_reports/v14/runs_v14.csv`
(44 Läufe), Endtabellen v14/v15, Sensitivitäten, Configs `configs/paper_2/`. Nachgerechnet mit eigenem Skript direkt aus den
Schranken UB/LB der Laufliste, nicht aus den Tabellen des Agenten.

## 1  Bestätigt (nachgerechnet, Abweichung ≤ 1 €)

| Prüfung | Ergebnis |
|---|---|
| Breite (UB−LB)/UB und Status `ok`/`imprecise` gegen Toleranz (SB 0,10 %, MM 0,20 %), 44 Läufe | stimmt in allen Läufen |
| Summe aller Kostenzeilen = UB | Abweichung ≤ 5·10⁻⁶ € |
| Systembilanz | `ok` in allen Läufen, max \|R\| ≤ 6·10⁻⁷ MW |
| Hilfsterme der Zielfunktion (Tie-Breaker, Druck-/Lateral-Regularisierung, Slacks, Dump) | vernachlässigbar (MM ≤ 0,9 k€/a, je Paar fast gleich; SB nur Dump ≤ 12 k€/a); einziger großer Term ist die ausgewiesene Zyklenstrafe |
| S_T Variante (i) und (ii) für alle 14 gerechneten Speicherpunkte (SB + MM) | stimmt |
| A_conn = 28.200 €/MW · P_genutzt · 0,0701; A_tank = Kostenkurve · 0,0701 | stimmt |
| Annuitätsfaktor 0,0701 = ANF(5 %, 30 a) 0,06505 + O&M 0,005 | stimmt (Config: discount_rate 0,05, lifetime 30) |
| Tankkosten: C_unit = 2,5 M€·(v/10.000 m³)^0,70 → 299 / 344 / 366 / 589 / 665 €/m³ | stimmt |
| Volumen V = E/(η·ρ·c_p·ΔT), η 0,85, ρ 971,8, c_p 4,189 → 5.530 / 3.452 / 2.813 m³ | stimmt |
| ΔT_TES = 95 − T_RL,ref − 2·3 K: SB 27,47 / 44 / 54 K, MM 25,4 / 38 K | stimmt |
| Standortvergleich SB (S_T Hub − Quelle, ii): HK0 [75; 151], HK2 [271; 299] k€/a | stimmt |
| Temperaturstufen SB (TAC gegen HK0): HK2 +1,44…+1,50, RL40 +0,10…+0,14, RL35 −0,26…−0,31 M€/a (WP0); WP8: +0,79…+0,85 / −0,26…−0,32 / −0,65…−0,69 | stimmt |
| Maske gegen Vorwärmung [−2,8; 2,5] k€/a; 100 MW − 50 MW [44,5; 58,0] k€/a | stimmt |
| MM Mindestlast 0/10/25 % und ±30 % (S_T am Hub) | stimmt |
| Referenzläufe T0 ohne Speicher (TES 0 MWh, 0 Zyklen) | stimmt |
| Parameter in Config: η_strat 0,85, δ 3 K, e_min 0,05, Zyklenstrafe 2 €/MWh, Kessel-Mindestlast 0,1, HK2 k = 0,6, T_RL 45/40/35 (SB), 51 (MM HK2), 63,6 (MM HK0), Lorenz-η 0,75, Luft-WP Ruhnau c0 6,08 / c1 −0,0941 / c2 0,000464 / Korrektur 0,85 | stimmt |

## 2  Korrekturen an der Übergabe (eingearbeitet)

1. **I_S am SB-Hub:** HK2 = **[−137; −50]** k€/a (Substitute), HK0 [−125; 21], RL35 [−66; 11] (nicht aufgelöst). Die Übergabe nannte
   den v13-Wert [−113; −30].
2. **„86–91 % Transportkapazität“** stammt aus der v13-Zerlegung (3-h-Daten) und ist für v14 nicht nachgerechnet. Gestrichen; v14 belegt
   nur die Richtung (Engpassstunden 314 → 4.554, AVA 341,6 → 320,5 GWh).
3. **SCOP:** HK0 2,86, HK2 3,94, RL40 3,99, RL35 4,07. **Neu hervorgehoben:** Wert der WP (8 MW) HK0 [144; 185], HK2 [779; 851],
   RL40 [541; 606], RL35 [520; 575] k€/a — die WP wird mit niedrigerem Vorlauf etwa fünfmal wertvoller.
4. **Speicher als Teilabsicherung, richtig gerechnet (gleiches Design):** Der HK2-Nachteil sinkt mit Hub-Speicher von 1,44–1,50 auf
   **1,25–1,30 M€/a** (WP0) bzw. von 0,79–0,85 auf 0,63–0,70 M€/a (WP8). Die frühere Angabe „0,38 von 1,4 M€/a“ hat den Speicherwert bei
   HK2 gegen den HK2-Nachteil gestellt, obwohl der Speicher auch bei HK0 Wert hat.
5. **MM:** Außentemperatur = DWD-Station Memmingen (nicht SB-Näherung); Erzeuger zusätzlich KWK 0,2 MW (Mindestlast 30 %).
6. **AVA:** bis 45 MW in jeder Stunde verfügbar (Mindestlast 0), nicht konstant erzeugt.

## 3  Neue Befunde (offen, Entscheidung nötig)

**B1 Wärmeübertrager im Anschluss — Widerspruch zwischen Kosten und Modell.** Die Anschlusskosten 28,2 k€/MW (bottom-up) enthalten
ausdrücklich **keinen Wärmeübertrager** („tank connected directly, DEA ch. 141“, `storage_geometry.yaml` beim power_capex), wohl aber
Pumpen, Armaturen, Druckhaltung, Regelung. Das Modell setzt dagegen δ = 3 K Grädigkeit eines Übertragers an, und die Druckentkopplung in MM
wurde am 11.11. mit „Übergabestation mit Plattenwärmeübertrager in den Anschlusskosten“ begründet — **das war falsch** (diese Station gehört
nur zum oberen Anker 76,3 k€/MW). Zwei konsistente Lesarten:
- (a) **Direkter Anschluss mit Druckhaltestation** (so sind die Kosten gebildet; Druckentkopplung über die Druckhaltung). δ = 3 K bleibt als
  konservativer Zuschlag für Misch- und Anschlussverluste. **Empfohlen, keine Neurechnung.**
- (b) Indirekter Anschluss mit Übertrager: dann fehlen Übertragerkosten. Sensitivität ohne Solver (zusätzlich c_HX · P_genutzt · 0,0701):

| Punkt (S_T, k€/a) | Basis | +10 k€/MW | +20 k€/MW | +30 k€/MW |
|---|---|---|---|---|
| SB HK0 Hub WP8 | [72; 155] | [37; 120] | [1; 85] | [−34; 50] |
| SB HK2 Hub WP8 | [246; 290] | [211; 255] | [175; 220] | [140; 185] |
| SB HK2 Hub WP0 | [340; 382] | [305; 347] | [270; 312] | [235; 277] |
| MM HK0 Hub WP0 | [7,0; 8,5] | [4,8; 6,3] | [2,7; 4,2] | [0,5; 2,0] |

  Hub bleibt in allen Fällen vor der Quelle (Quelle hat kleinere genutzte Leistung, der Abstand schrumpft um höchstens ≈ 54 k€/a).

**B2 Quellgrenzen-Nachprüfung nicht protokolliert.** `source_status` ist in `runs_v14.csv` für alle Läufe leer, d. h. `validation.json` enthält
keinen Schlüssel `source_limit`. Die Grenze selbst ist im Modell (A2), die unabhängige Nachprüfung (`calion/run/source_check.py`) wurde für die
Kampagne nicht ausgeführt. → **Erledigt 21.12.** (Commit 5434951): alle 9 SB-WP8-Läufe `ok`, keine Stunde über der Grenze, Negativkontrolle schlägt an.

**B3 Bestandsspeicher.** In SB wurde `tes_existing` (500 MWh) am 08.07. entfernt, weil nicht belegt; MM-Kommentare nennen ein „existing TES“
an j_9. Alle Referenzläufe rechnen ohne Speicher. Gibt es real einen Speicher in einem der Netze, ist „Speicherwert“ der Wert gegenüber einem
kontrafaktischen Netz ohne Speicher — im Paper klar so benennen.

**B4 Bezeichnung `confirmed`** für `WRG1Q_MW` in der Laufliste bedeutet: von Lukas als Annahme freigegeben, nicht vom Datenlieferanten
bestätigt. Im Paper als Datenannahme formulieren.

**B5 Paper 1:** Auswirkungsmessung des Laderfehlers weiterhin offen (`docs/paper_1/CHECK_3h_wirkung.md` fehlt).

## 4  Gesamturteil
Alle Zahlen, die die Kernaussagen tragen, sind aus den Schranken reproduzierbar. Vier Angaben der Übergabe waren falsch oder veraltet und sind
korrigiert. Kein Befund kippt eine Kernaussage. Nachtrag 21.12.: B1 entschieden (direkter Anschluss), B2 erledigt (ok), B3 entschieden (Bestandsspeicher außen vor, als Grenze benennen).
