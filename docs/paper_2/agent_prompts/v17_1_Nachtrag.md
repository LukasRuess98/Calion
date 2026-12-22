# NACHTRAG v17.1 zu „Speichergröße und Kausalität des Engpasses“ (2026-12-22)

Liegt unter `docs/paper_2/agent_prompts/v17_1_Nachtrag.md`. Unverändert committen. Gilt zusätzlich zu v17, Fassung 3.
Anlass: Prüfschleife der Writing-Session zu den Stichpunkten (22.12.), Abgleich mit dem Modellcode. Kein Solver für die Punkte 2–7.
Wo ein Punkt Teil 0 erweitert, gehört er in den Kurzreport nach Teil 0.

## 1. Faktor für Teil B korrigiert: 3,0 statt 2,5
Der Code rechnet die Massenstromgrenze mit d_i = 0,94·DN, ρ = 1000 kg/m³ und c_p = 4,186 kJ/(kg K) (`pipe_pair.py:109–110, :183–186`).
Bei 15 K Spreizung tragen die Einspeiseleitungen damit 26,5 / 8,2 / 16,0 MW (WI / BCHP / GT). Für ≥ 1,25 × Nennleistung braucht GT den Faktor 2,73.
**Faktor 3,0 auf den Massenstrom** (Durchmesser × √3 ≈ 1,732) für alle Läufe von Teil B. Kapazität bei 15 K dann 79,4 / 24,5 / 48,0 MW.
Rechnung im Report mit den Konstanten des Codes nachvollziehen. Ergibt sie etwas anderes: STOPP vor Teil B.

## 2. Druckverlust und Pumpleistung (vor Teil B klären)
`Stadtbach_topo.yaml:79–90` setzt `pressure_drop` und `transport_delay` auf true, `pipe_pair.py:168` hat `pressure_drop_enabled` standardmäßig an,
`model_finalizer.py:242–247` hängt Pumpenstrom an die Strombilanz. Die Übergabe sagt dagegen, Druck sei in Paper 2 nicht modelliert.
- Sind Druckverlust, Druckgrenzen und Pumpleistung in den v14/v15-Läufen aktiv? Beleg aus Log, `scenario_meta.json` oder LP (Datei:Zeile).
- Wenn ja, je T0-Lauf DHN-A (measured, lowered supply, 40 °C und 35 °C return, WP0): Pumpenstrom [MWh/a] und Kosten [k€/a], Stunden mit bindender
  Druckgrenze, Druck-Schlupfterme. Dasselbe für die zwei DHN-B-T0-Läufe.
- In Teil B den Pumpenstrom und seine Kosten getrennt ausweisen. Der größere Durchmesser senkt den Druckverlust, das gehört nicht zum Effekt der
  Transportkapazität. Bindet in den Basisläufen eine Druckgrenze vor der Geschwindigkeitsgrenze: melden.

## 3. Transportverzug
Für die drei Einspeiseleitungen und die Haupttrasse: Verzug τ in Zeitschritten aus dem Log („MILP linear delay τ=… steps“), vor und nach der
Durchmesseränderung in Teil B. Ändert sich τ, melden.

## 4. Ladeweg des Hub-Speichers (zu Teil 0.4, ohne Solver)
Aus `dispatch_hourly` der Basispunkte (DHN-A Hub, WP0, alle drei Stufen; DHN-B Hub, beide Stufen): Anteile der Ladeenergie nach Herkunft
(GCHP, GT, EB, GB, Zufluss über Rohre, WP) über eine stündliche Bilanz am Hubknoten. Verfahren nennen. Die Ladetemperatur ist im Modell
nicht aufgelöst (nur Energie mit ΔT_TES), das bestätigen.

## 5. Weitere Belege (ohne Solver)
- Bodentemperatur der Rohrverluste: 10 °C oder Außentemperatur (`model_finalizer.py:220`, `pipe_pair.py:128–129`)? Beleg aus dem Lauf.
- `consumer_min_temp_c` 70 °C (`Stadtbach_topo.yaml:96`) liegt über dem Boden der abgesenkten Heizkurve (60 °C). Wirkt das im MILP?
- Wirksames h/d des Speichers in den Läufen (`per_asset` 1,5 oder Standard 2,0), Beleg aus `scenario_meta.json`.
- Lade- und Entladewirkungsgrad für DHN-B (DHN-A: 0,98 / 0,98, `Stadtbach_topo.yaml:824–825`).
- Mittlere Spreizung in DHN-B bei measured und lowered supply (Rücklauf sinkt dort von 63,6 auf 51 °C, die Spreizung wird womöglich weiter).

## 6. Erzeugerportfolio DHN-A (nur berichten)
Leistung, Mindestlast und Knoten jeder Anlage im Modell, insbesondere `hws_boiler` (32 MW), `hww_boiler` (104 MW) und `p2h` (9,9 MW), mit
Datei:Zeile. Keine Änderung, die Writing-Session gleicht mit dem Review-Paper ab.

## 7. Preise (nur berichten)
Gas, CO₂, Biomasse, WI, Dump, Netzentgelt, Leistungspreis und Verkaufspreisregel (Boden bei 0 €/MWh) aus Config und Code, mit Datei:Zeile.
