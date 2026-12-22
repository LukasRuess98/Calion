# AGENT-AUFTRAG Paper 2 — v17 „Speichergröße und Kausalität des Engpasses“ (2026-12-22)

Liegt bereits unter `docs/paper_2/agent_prompts/v17_Speichergroesse.md` (Branch `p2_v9_consolidation`). Unverändert committen.
Anlass: Prüfschleife 1 der Writing-Session (21.12.). Die Speichergrößen 146 MWh (DHN-A) und 14 MWh (DHN-B) sind nie dimensioniert
worden (146 MWh = 2 h mittlere Last, 14 MWh ≈ 10 h). Lukas hat am 22.12. eine Größenvariation freigegeben.
Beweisregel wie bisher. `SPUR_LEER_NICHTS_FREIGEGEBEN` zuoberst in jedem Report. Jeder abgeschlossene Teil: committen und pushen.
**Kein Modellcode ändern.** Nur Konfiguration und feste Auslegungen. Braucht etwas Code: STOPP und melden.
Gleiche Methode wie die Kampagne v14/v15 (Weg A bzw. AB, Toleranz SB 0,10 %, MM 0,20 %, gleiche Zeitlimits, Variante ii).
Referenzläufe ohne Speicher (T0) werden wiederverwendet, nicht neu gerechnet.

## Teil 0 — Prüfen ohne Solver (sofort, Kurzreport, danach Teil A und B ohne weitere Freigabe, wenn kein Befund)
1. **Größe einstellbar ohne Code?** Speicherenergie E am Hub über die feste Auslegung setzen, Anschlussleistung **fest** 50 MW (DHN-A) bzw.
   4,8 MW (DHN-B), Volumen und Kosten wie in `storage_geometry.yaml`. Bitgleich-Beleg: Die bestehende Auslegung 146 MWh (DHN-A, lowered supply,
   WP0, Hub) bzw. 14 MWh (DHN-B) neu bauen, LP-Hash gleich dem Kampagnenstand.
2. **Laufzeit je geplantem Punkt** schätzen (Verfahren wie `laufzeitschaetzung.md`) und die Reihenfolge auf den zwei Spuren vorschlagen.
3. **Grenzen der Einspeiseleitungen DHN-A:** Für die drei Leitungen von WI, BCHP und GT zum gemeinsamen Knoten stromab: Nennweite,
   `max_velocity_m_s`, Massenstromgrenze [kg/s] und übertragbare Leistung [MW] bei der mittleren Spreizung jeder Temperaturstufe. Lässt sich
   die Grenze **nur dieser drei Leitungen** über die Konfiguration anheben (ohne Code)? Wie?
4. **Speicher am Knoten stromab der Einspeiseleitungen** (nur lesen, keine Läufe): Welche Ladewege und welche Ladetemperatur erlaubt das Modell
   dort? Wird das Laden aus dem Netzwasser auf die örtliche Vorlauftemperatur begrenzt, oder wird die Energie mit der Spreizung
   95 °C − Rücklauf gutgeschrieben? Mit Datei:Zeile belegen. Hintergrund: Ein Speicher ohne Erzeuger am Knoten, der aus 70-°C-Netzwasser lädt,
   aber mit 95 °C gerechnet wird, wäre im Wert überschätzt (dieser Fehler ist im Review-Paper dokumentiert).
5. Mittlerer Vorlauf, Rücklauf und Spreizung je Netz und Temperaturstufe, und ob der Rücklauf bei *measured* eine Messreihe oder ein fester
   Wert ist (falls Auftrag v16 Teil 0.2 das schon geliefert hat: übernehmen).

## Teil A — Größenvariation am Hub (freigegeben, Lukas 22.12.)
Hub, **ohne WP**, Anschluss fest, sonst alles wie die Basispunkte. Größen in Stunden mittlerer Last (DHN-A 73,06 MW, DHN-B 11,74 GWh/a / 8.760 h
= 1,34 MW; Abweichung zur Leiter in `storage_geometry.yaml` (1,084 MW) im Report erklären).

| Priorität | Netz | Stufe | neue Größen (zusätzlich zum Basispunkt) |
|---|---|---|---|
| 1 | DHN-B | measured, lowered supply | 2 h (2,7 MWh), 4 h (5,4 MWh), 20 h (26,8 MWh) |
| 2 | DHN-A | lowered supply | 1 h (73 MWh), 4 h (292 MWh), 8 h (585 MWh) |
| 3 | DHN-A | measured | 1 h, 4 h, 8 h |
| 4 | DHN-A | lowered supply, 35 °C return | 1 h, 4 h |

DHN-B-Punkte mit GB-Mindestlast 10 % (Basis). Volumen je Punkt aus der Spreizung der Stufe (m³ im Report).
Reihenfolge: Spur B zuerst DHN-B (kurz), Spur A Teil B, dann DHN-A nach Priorität. Größere Speicher zuerst schätzen: Überschreitet ein Punkt
die doppelte Laufzeit des Basispunkts, melden, nicht abbrechen.

## Teil B — Kontrolllauf Einspeiseleitungen (empfohlen von der Writing-Session, startet mit der Weitergabe dieses Auftrags)
DHN-A, WP0, ohne Speicher, je *measured* und *lowered supply*: Grenze nur der drei Einspeiseleitungen so weit anheben, dass keine Stunde mehr
≥ 99 % erreicht (Faktor aus Teil 0.3, im Report nennen). Zwei Läufe. Zweck: Wie viel des Nachteils der kleineren Spreizung
(+1,44 … +1,50 M€/a) verschwindet ohne den Engpass? Differenz der Differenzen als Intervall. Geht es nicht ohne Code: STOPP.

## Teil C — optional, **nicht ohne eigenes Wort von Lukas starten**
- C1: *measured* Vorlauf mit 45 °C Rücklauf, WP0, ohne Speicher (1 Lauf). Zweck: Rücklauf ohne Vorlaufsenkung.
- C2: Speicher am Knoten stromab der Einspeiseleitungen, *lowered supply*, WP0 — **nur**, wenn Teil 0.4 zeigt, dass das Laden aus dem Netz
  temperaturgerecht begrenzt ist.

## Teil D — Auswertung (ohne Solver)
1. Je Netz und Stufe: E [MWh], V [m³], ΔT_TES, Stunden mittlerer Last, B, A_tank, A_conn, S_T (Intervalle, Variante ii), Break-even-Tankpreis,
   Zyklen/a, Stunden am Anschlusslimit. **Grenzwert** zwischen benachbarten Größen: ΔS_T je zusätzlicher MWh als Intervall. Beste Größe im Raster
   mit Kennzeichnung, ob sie gegen die Nachbarn aufgelöst ist.
2. Vergleich DHN-A gegen DHN-B bei **gleichen Stunden mittlerer Last** (2 h und 4 h): S_T, B, A_tank je MWh.
3. Teil B: TAC je Lauf, Nachteil *lowered supply* − *measured* mit und ohne Engpass, Anteil, der am Engpass hängt (Intervall), Engpassstunden.
4. Tabellen als CSV und Markdown unter `agent_reports/v17/tables/`, nur Status `ok`/`imprecise`. Keine Abbildungen in diesem Auftrag.

## Ablieferung
Kurzreport nach Teil 0 (mit Laufzeitplan). Fortschritt je Spur. Zwischenauswertung, sobald DHN-B und DHN-A lowered supply fertig sind.
**STOPP nach Teil D.**
