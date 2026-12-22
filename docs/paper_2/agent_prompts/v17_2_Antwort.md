# ANTWORT v17.2 auf `REPORT_v17_teil0.md` (2026-12-22, Writing-Session, Freigabe durch Lukas)

Liegt unter `docs/paper_2/agent_prompts/v17_2_Antwort.md`. Unverändert committen. **Ersetzt den Nachtrag v17.1** (`v17_1_Nachtrag.md`):
dessen Punkte 3 und 4 hat Teil 0 schon beantwortet, Punkt 1 wird hier anders entschieden, die übrigen stehen unten neu.
Laufende Punkte nicht abbrechen.

## Entscheidungen zu den Fragen aus Teil 0
1. **Laufzeit kürzen.** Damit fallen 4 Läufe weg, der Rest bleibt unter 4 Tagen. Die Warteschlange bleibt sonst wie geplant.
   - DHN-A *measured*: nur 4 h. 1 h und 8 h entfallen. Grund: Die Basispunkte bei *measured* waren `imprecise`, kleine Schritte wären dort nicht auflösbar.
   - DHN-A 35 °C Rücklauf: nur 4 h, 8 h entfällt.
   - A3 (Fall mit WP) entfällt.
   - DHN-A *lowered supply* (1 / 4 / 8 h) und A2 bleiben vollständig, ebenso DHN-B (2 / 4 / 20 h).
2. **B3 entfällt.** Keine Codeänderung. Das Paper sagt „Rücklauf zusammen mit dem Vorlauf senken“ und braucht den Fall nicht.
3. **Faktor 2,5 bleibt** für alle Läufe von Teil B, auch für die laufenden B1/B2. Bei 15 K trägt die GT-Leitung damit 39,98 MW und liegt in 0 h unter
   ihrer Nennleistung (35 MW). Die Prüfung erfolgt nachträglich in B2: Stunden ≥ 99 % je Leitung, wie im Auftrag. Bindet eine der drei Leitungen
   in ≥ 50 h: melden, dann entscheidet Lukas über einen Nachlauf mit 2,73.
4. **Adaptive Regel** wie von Ihnen beschrieben (TAC-Schranken, Anschluss 50 MW). Einverstanden.
5. **Paper 1 (9,9 GWh):** zur Kenntnis genommen. Kein Handlungsbedarf beim Coding-Agent.

## Zusätzlich ohne Solver (Kurzbericht, sobald B1 und B2 fertig sind)
6. **Druck und Pumpen:** Ihr LP-Diff zeigt, dass Druckverlust und Pumpleistung im Modell aktiv sind (`pressure_drop_supply`, `pump_power`, `P_pump`).
   - Je T0-Lauf DHN-A (alle vier Stufen, WP0) und DHN-B (beide Stufen) angeben: Pumpenstrom [MWh/a], seine Kosten [k€/a] und Stunden mit bindender
     Druckgrenze. Zu den Kosten Energie- und Leistungspreis getrennt ausweisen.
   - In Teil B (B1/B2/B4/B5) dieselben Größen ausweisen. Der Effekt der Transportkapazität ist die TAC-Differenz ohne die Änderung der Pumpkosten.
     Beide Zahlen nennen.
7. **Ladung aus Netzwasser am Hub, ex post:**
   - Für die drei Hub-Basispunkte (WP0) die Ladeenergie aus dem Netz (Ihre Untergrenze 15–19 %) mit der Spreizung bewerten, die das Netzwasser
     in der Stunde tatsächlich hätte (Vorlauf der Stunde − Referenzrücklauf − 2δ), statt mit ΔT_TES.
   - Angeben, wie viel MWh/a der Speicher damit weniger hätte laden können. Wie viel B davon grob abhängt, als Spanne mit Annahme angeben.
   - Nur Auswertung, kein Lauf. Zweck: die Verzerrung im Grenzenteil des Papers beziffern.
8. **Belege:**
   - Bodentemperatur der Rohrverluste (10 °C oder Außentemperatur).
   - Wirkung von `consumer_min_temp_c` 70 °C bei *lowered supply* (Boden 60 °C).
   - Wirksames h/d.
   - Lade- und Entladewirkungsgrad in DHN-B.
9. **Portfolio und Preise DHN-A** (nur berichten, Datei:Zeile): Leistung, Mindestlast und Knoten jeder Anlage, besonders `hws_boiler` 32 MW,
   `hww_boiler` 104 MW und `p2h_existing` 9,9 MW. Dazu Gas, CO₂, Biomasse, WI, Dump, Netzentgelt, Leistungspreis und die Regel für den
   Verkaufspreis.
