# AGENT-AUFTRAG Paper 2 — v14 „Datenfix, Modellfix, Neurechnung“ (2026-12-06)

Zuerst: unverändert als `docs/paper_2/agent_prompts/v14_Datenfix_Neurechnung.md` ablegen. Antwort auf `REPORT_v13_2.md` §12–16 (4cc8b73).
Jeder abgeschlossene Teil sofort committen und pushen. Beweisregel wie bisher. Teil 0 und Teil A ohne Solver.

## Teil 0 — Paper 1 prüfen (Vorrang, nur lesen)
Paper 1 ist bei Applied Energy in Minor Revision. Prüfen:
1. Welche Eingangsdateien und welchen Lader nutzten die Paper-1-Läufe (Commit, Datei:Zeile)? Gleiche Seriennummer-Zeitstempel?
2. Ist die Modelltabelle der Paper-1-Läufe je 3 h konstant (aus gespeicherten Ergebnissen, sonst durch Laden der Paper-1-Config ohne Solve)?
3. Gleiche MM-Datei (SB-Reihen für Außentemperatur/Abwärme, fehlende Verbraucherwerte)?
4. Kurzbewertung (vermutet, klar markiert): welche Paper-1-Kennzahlen hängen an Stundenauflösung bzw. Preisspanne?
Ergebnis als eigener Kurzreport `docs/paper_1/CHECK_3h_2026-12.md`, **vor** allem anderen pushen. Nichts an Paper 1 ändern.

## Teil A — Korrekturen (Code, je eigener Commit mit Test)

**A1 Lader.**
- Zeitstempel beim Einlesen auf ganze Sekunden runden (`calion/utils/xlsx.py:56`).
- Feinere Daten als das Raster mitteln (MM 15 min → Stundenmittel), nicht einen Wert nehmen.
- Fehlende Rasterpunkte zählen und melden; mehr als 2 fehlende Stunden je Reihe (Zeitumstellung ausgenommen) → Fehler, nicht still fortschreiben.
- Test „Modelltabelle = Datei, Stunde für Stunde“, Referenz über einen **unabhängigen** Lesepfad (openpyxl), für jede Reihe beider Netze. Der bisherige Ausrichtungstest kodiert nach dem Einlesen und hätte den Fehler nicht gesehen — dieser neue Test ist Pflicht.

**A2 Heißkanal unter die Abwärmegrenze (physikalische Lesart).**
Entnahme aus der Quelle begrenzen, beide Kanäle:
`Q_net·(1 − 1/COP_net) + Q_hot·(1 − 1/COP_hot) ≤ WRG_avail(t)` (COP sind Parameter, also linear).
Zuerst belegen, dass `WRG1Q_MW` die verfügbare **Quellenwärme** ist (nicht Senkenwärme); falls Senkenwärme: melden und STOPP.
Test: Kein Lauf darf Wärme über der Grenze erzeugen (Prüfung in validation.json, Status `source_fail`).

**A3 COP an den Rücklauf koppeln.**
- Netzkanal: Senkeneintritt = Rücklaufreihe der HK-Stufe T_RL(t), Senkenaustritt = Vorlaufreihe (wie bisher).
- Heißkanal: Senkeneintritt = Speicherboden T_RL,ref + δ (konsistent mit ΔT_TES), Senkenaustritt 95 °C.
- Formel und η = 0,75 unverändert. Tabelle SCOP-Eingangsreihe je Stufe (HK0, HK2, RL40, RL35) und Netz.

**A4 Audit aller Erzeuger (nur lesen, vor dem Tag).**
Für jeden Erzeuger und jeden seiner Kanäle in beiden Netzen: Leistungsgrenze, Verfügbarkeits-/Quellgrenze, Temperaturabhängigkeit,
Datei:Zeile. Ziel: kein weiterer Kanal, der eine Grenze umgeht (wie der Heißkanal). Tabelle im Report.

**A5 Speicherdesign: einheitliche Anschlussleistung.** Alle Speicherpunkte (Hub und Quelle, beide Netze) mit fixem
`cap_p` = **50 MW (SB)** bzw. dem MM-Äquivalent (gleiche C-Rate 50/146 · 14 MWh ≈ 4,8 MW). Damit sind Standortvergleich und I_S
ohne Anschlusspreis-Effekt. Bepreisung an der genutzten Spitze bleibt Variante (ii).

**A6 MM-Daten: blockiert bis zur Antwort von Lukas** (Abwärme-/Außentemperaturreihe aus SB; fehlende Verbraucherwerte V_22 94 %,
V_15 50 % …). Bis dahin keine MM-Läufe.

**A7** Alle Pflichttests grün (neuer Dateitest, Ausrichtung, Bilanz, Quellgrenze, Festauslegung). Neuer Tag **`p2-v14-freeze`**.

## Teil B — Neurechnung (`p2-v14-freeze`, `CALION_RUN_TAG=v14`), Methoden und Toleranzen unverändert

| Block | Punkte | Zweck |
|---|---|---|
| B1 | SB HK0 und HK2: WP0-T0, WP8-T0 | Referenzen, erste Ablesung |
| B2 | SB HK2: WP8-T146-hub, WP8-T146-source, WP0-T146-hub | RQ2, RQ3 HK2 |
| B3 | SB HK0: WP8-T146-hub, WP8-T146-source, WP0-T146-hub | RQ2, RQ3 HK0 |
| B4 | SB RL40 und RL35: WP0-T0, WP8-T0 | Rücklauf-Effekt (TAC) |
| B5 | SB RL35: WP8-T146 am besseren Standort aus B2 | Speicherwert bei gesenktem Rücklauf |
| B6 | MM HK0 und HK2 (10 Punkte wie Stufe 1), erst nach Freigabe A6 | Kontrast |

WP0 mit Speicher an der Quelle bleibt analytisch. Nicht mehr gerechnet: Hub ohne Anschlussbegrenzung, RL40-Speicherpunkt.
Reihenfolge B1 → B2 → B3 → B4 → B5 (MM einschieben, sobald freigegeben). Vorab Laufzeitschätzung mit den gemessenen v12/v13-Zeiten
(Speicherpunkt SB ≈ 20 h, T0 ≈ 5 h, MM ≈ 2,5 h) und Puffer 30 %.

**Stoppregel:** Findet sich während der Neurechnung ein weiterer Daten- oder Modellfehler, der Ergebnisse ändert: laufende Punkte
zu Ende rechnen, nichts Neues starten, sofort melden.

## Teil C — Auswertung (ohne Solver)
Endtabelle wie v13 (Variante ii führend, ohne Strafe als Spalte, η- und DEA-Spalten), I_S, Standortvergleich, HK2-RL-Zerlegung,
dazu **alt gegen neu** je Punkt (Wirkung von Datenfix + Modellfix).

## Ablieferung
Erst Teil 0 (Paper 1), dann Teil A mit Audit-Tabelle und Laufzeitschätzung — **vor** dem Start von Teil B kurz melden.
