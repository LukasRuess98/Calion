# AGENT-AUFTRAG Paper 2 — v15 „Memmingen freigegeben, Mechanismus am Hub“ (2026-12-11)

Zuerst: unverändert als `docs/paper_2/agent_prompts/v15_Memmingen_Hubmechanismus.md` ablegen. Antwort auf `REPORT_v14_teilC.md` (c01fd51).
Lukas hat am 11.12. um 13:42 freigegeben. Jeder abgeschlossene Teil: sofort committen und pushen. Beweisregel wie bisher.
Regel gegen Leerlauf gilt: `SPUR_LEER_NICHTS_FREIGEGEBEN` zuoberst in jedem Report.

## Freigegebene Annahmen (Lukas, 11.12.)
| Nr | Annahme |
|---|---|
| F1 | `WRG1Q_MW` gilt als **MW, wie beschriftet** (Stundenmittel der 15-min-Reihe, Abgleich Kataster). Bestätigung beim Datenlieferanten läuft parallel. Flag `wrg_unit_unconfirmed` bleibt bis dahin; `WRG_UNIT_CONFIRMED.txt` wird **nicht** angelegt. Im Paper als Datenannahme. |
| F2 | **Memmingen-WP = Luft-Wasser-WP**, keine Abwärmereihe aus Stadtbach, keine Quellengrenze (nur Leistung 1 MW). |
| F3 | **Memmingen-Lücken:** ≤ 30 % fehlend → Regression; > 30 % (V_22, V_15) → Profil, skaliert. Details Teil B. |
| F4 | Strompreis und CO₂-Faktor in Memmingen: wie bisher (bundesweit identisch, korrekt). |

## Teil A — Hub-Mechanismus (ohne Solver, sofort)
1. **Entlademodus je Standort:** Wo festgelegt (Datei:Zeile, Env-Variable, Szenario)? Physik oder Konfigurationswahl? Was heißt
   „Vorwärmung“ am Hub physikalisch (wohin, welche Temperatur)? Gibt es einen Modus, der beides erlaubt (direkt und Vorwärmung)?
   Grund: Direktanteil am Hub ist in allen v14-Läufen 0,00, an der Quelle bei HK2 0,99 — Standort und Modus sind im Vergleich vermischt.
2. **Mechanismus des Speicherwerts am Hub, WP0, HK0 / HK2 / RL35:** Zerlegung von B nach Kostenzeilen (KWK-Stromerlös, Brennstoff,
   Kessel, AVA, CO₂, Netzbezug, Dump). Stunden mit voller Einspeiseleitung (≥ 99 %) **mit gegen ohne** Speicher. Laden/Entladen gegen
   Strompreis-Quartile und gegen Engpassstunden. Frage: Löst der Speicher bei HK2 den Transportengpass, und erklärt das, warum sein
   Wert bei HK2 am höchsten ist und mit sinkendem Rücklauf (RL35) fällt?

## Teil B — Memmingen-Daten (ohne Solver; vor jedem MM-Lauf)
1. **Vorverarbeitung als eigenes Skript** (`scripts/paper_2/mm_prepare_inputs.py`), Ausgabe als neue versionierte Eingangsdatei;
   der Lader bleibt streng (keine Lockerung). Jede gefüllte Stunde trägt ein Flag (Quelle: gemessen / Regression / Profil).
2. **Außentemperatur:** DWD-Station Memmingen (CDC Open Data), falls abrufbar; sonst Stadtbach-Reihe als Näherung, im Report vermerkt.
   Die MM-Heizkurven (HK0, HK2) werden mit der gewählten Reihe neu gebildet.
3. **Lücken ≤ 30 %:** je Verbraucher Regression auf die verfügbaren Stunden: Q = a + b·max(0, T_HG − T_außen) + Wochenstunden-Faktor
   (168 Klassen), T_HG = 15 °C. Güte (R², MAPE) je Verbraucher im Report.
4. **Lücken > 30 % (V_22, V_15):** normiertes Mittelprofil der vollständigen MM-Verbraucher, skaliert auf eine Jahresenergie,
   die aus den vorhandenen Stunden über den Energieanteil dieser Stunden im Mittelprofil hochgerechnet wird. Anteil von V_22 und V_15
   an der MM-Jahreswärme ausweisen. Ist er > 15 %: melden (dann Sensitivität ±30 % nötig).
5. **Luft-WP-COP (F2):** Regression nach Ruhnau et al. (2019, *Scientific Data*, when2heat) für Luft-Wasser-WP,
   COP = 6,08 − 0,09·ΔT + 0,0005·ΔT², ΔT = T_Senke − T_außen, mit Korrekturfaktor 0,85. Koeffizienten gegen die Originalquelle
   prüfen und mit Seite/Tabelle belegen; weicht etwas ab, die Quelle gilt. Senke = Vorlauf der Stufe (Netzkanal) bzw. 95 °C (Heißkanal).
6. **Konfiguration:** MM-Config auf die neue Datei und den Luft-WP-COP umstellen. Neuer Schlüssel. **Beleg der Unverändertheit für SB**:
   alle SB-Designs bitgleich (LP-Hash) wie bei `p2-v14-freeze-b`. Neuer Tag `p2-v15-mm`.
7. Pflichttests: Dateitest Stunde für Stunde (gegen die neue Datei), Ausrichtung, Bilanz, Startprüfung.

## Teil C — Läufe
**Spur A, sofort:** `SB-HK2-WP0-T146-hub` mit **direkter Entladung** (bzw. Modus „beide“, falls vorhanden) statt Vorwärmung,
50 MW. Nur wenn Teil A1 zeigt, dass das über eine vorhandene Einstellung geht. Braucht es Code: nicht starten, melden.
**Spur B:** bleibt frei für Memmingen (kritischer Pfad). Bis Teil B fertig ist, darf sie leer stehen.
**Memmingen (nach `p2-v15-mm`, beide Spuren, sobald frei), je HK0 und HK2:**
WP0-T0, WP1-T0, WP1-T14-hub, WP1-T14-source, WP0-T14-hub (WP0-T14-source analytisch). Speicher 14 MWh, Anschluss 4,8 MW.
Methode: Weg A; Quellpunkte Weg AB. Toleranz MM 0,20 %.
**Danach (nach MM):** `SB-HK2-WP0-T146-hub` mit 100 MW Anschluss (Wert der 50-MW-Grenze).

## Teil D — Auswertung (ohne Solver)
Endtabelle MM wie SB (Variante ii, Aufteilung, Break-even, I_S). Vergleich SB gegen MM: Speicherwert je MWh Kapazität,
Mechanismus (Kostenzeilen). Ergebnis Teil A2 als eigene Tabelle.

## Ablieferung
Kurzreport nach Teil A und nach Teil B (vor den MM-Läufen), dann Fortschritt. STOPP nach Teil D.
