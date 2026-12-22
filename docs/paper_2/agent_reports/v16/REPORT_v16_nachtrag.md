**SPUR-STAND:** Kein Solver in diesem Nachtrag. Die beiden Spuren sind zum Zeitpunkt des Schreibens leer (nichts gestartet); die v17-Läufe (Teil B/A) starten erst nach dem Kurzreport `../v17/REPORT_v17_teil0.md`. Nur Bauprüfungen ohne Solver liefen (v17 Teil 0).

# v16 Nachtrag — Teil 0.2 (a–d) und Ergänzung F3 (Stand 2026-12-22)

Geschrieben für: Lukas, als Antwort auf den ergänzten Auftrag `docs/paper_2/agent_prompts/v16_Abbildungen.md` (Nachtrag zu Teil 0.2 und zu F3). Basis ist `REPORT_v16_teil0.md` (Commit 12e8007) und `REPORT_v16_teilA.md` (Pilot F3). Skript: `scripts/paper_2/figures_v16/teil0_nachtrag.py`; Tabellen `tables/nachtrag_basis.csv`, `nachtrag_feeder.csv`, `nachtrag_charge.csv`, `nachtrag_rohdaten.json` (dieselben Dateien liegen unter `../v17/tables/`). Stil- und Schriftfreigabe von Teil A bleibt offen, Teil B und C beginnen erst danach.

## Ergebnis in Kürze

1. **Spreizung je Netz und Stufe (a):** DHN-A *measured* 38,3 K (lastgewichtet 43,6 K), *lowered supply* 25,2 K (29,5 K), 40 °C Rücklauf 30,2 K, 35 °C Rücklauf 35,2 K. DHN-B 18,7 K (21,8 K) bei *measured* und 20,3 K (23,5 K) bei *lowered supply*. **Die Spreizung von DHN-B wird bei *lowered supply* nicht kleiner, sondern größer** (Vorlauf −11,0 K, Rücklauf −12,6 K). Das ändert die Aussage des DHN-B-Kontrollfalls in F3 (siehe unten).
2. **Rücklauf bei *measured*:** DHN-A: Messreihe (Mittel 61,5 °C, σ 3,3 K, 35,4 bis 72,5 °C). DHN-B: **keine Messreihe, konstant 63,6 °C** (Vorgabe der Konfiguration, σ = 0). Bei *lowered supply* sind beide Rückläufe Konstanten (45,0 °C DHN-A, 51,0 °C DHN-B).
3. **DHN-B, 9,9 gegen 11,74 GWh/a (b):** Die 11,74 GWh/a bestehen aus **9,503 GWh** der 25 Verbraucher mit Messwerten (mit Regressionsfüllung kleiner Lücken) und **2,238 GWh (19,1 %)** der beiden profilgefüllten Verbraucher V_22 (2,008) und V_15 (0,230). **9,503 GWh / 8.760 h = 1,085 MW ist die Leiter von DHN-B** (1,084 MW), also Bedarf *ohne* die zwei profilgefüllten Verbraucher (11,74 × (1 − 0,191) = 9,50 ✓). Die 9,9 GWh aus Paper 1 (`docs/paper_1/Revision_08092026/main.tex:1411`, „measured / simulated 9,9 / 9,8 GWh“) lassen sich **nicht exakt rekonstruieren**: Die Rohsumme der bereinigten Messreihen 2025 (27 Verbraucher, Lücken als 0) ist **9,51 GWh**, die Summe aller beobachteten Stunden im v15-Eingang 9,52 GWh; zu 9,9 fehlen 0,38 GWh (4 %). Die Herkunft der 9,9 (andere Bereinigung, anderer Zeitraum oder anderer Verbrauchersatz in der Paper-1-Rechnung) ist im Repository nicht belegt. Für Paper 2 gilt 11,74 GWh/a (Bilanzgrenze Verbraucher), die Lücke zu Paper 1 ist ein Hinweis für die Writing-Session, kein Fehler im Modell.
4. **Einspeiseleitungen DHN-A (c):** Massenstromgrenzen **421,6 kg/s (WI, DN450), 130,1 kg/s (BCHP, DN250), 255,0 kg/s (GT, DN350)**. Herkunft: Geschwindigkeitsgrenze 3,0 m/s **global** (`Stadtbach_topo.yaml:132, :134, :137`), Innendurchmesser 0,94 · DN (`pipe_pair.py:177, :184–190`), Dichte 1000 kg/m³, c_p = 4,186 kJ/(kg K) (`pipe_pair.py:110`). Leistung bei ΔT = 15 K: 26,5 / 8,2 / 16,0 MW; bei der kleinsten Stundenspreizung der Stufe liegt das Verhältnis zur Nennleistung (45 / 14,5 / 35 MW) bei *measured* bei 0,78 / 0,75 / 0,61 und bei *lowered supply* bei 0,59 / 0,56 / 0,46.
5. **Ladeweg des Hub-Speichers (d):** Der Speicher am Hubknoten wird über die **generische Knotenwärmebilanz** geladen (`component_assembler.py:1620–1623`), nicht über einen Erzeuger mit Temperatur. Die Ladung wird mit der vollen ΔT_TES gutgeschrieben, unabhängig von der Netztemperatur am Knoten. Am Hubknoten stehen GCHP (127 MW) und EB (9,9 MW); die Ladung übersteigt deren Leistung in **898 h (4.194 MWh, 15,6 % der Ladeenergie) bei *measured*, 1.495 h (6.972 MWh, 18,9 %) bei *lowered supply* und 958 h (4.718 MWh, 15,3 %) bei 35 °C Rücklauf**. Dann stammt die Ladung aus dem Netz (Ostast, Fluss zum Hub in rund 8.680 h/a, 204 bis 227 GWh/a). Mittlere Vorlauftemperatur in den Ladestunden: 100,6 / 69,9 / 71,7 °C gegen 95 °C Speicherkopf. **Das Laden aus Netzwasser wird nicht auf die örtliche Vorlauftemperatur begrenzt** (nur die Entladeseite hat die Maske beziehungsweise die Nachheizung, `geometric_storage.py:642–658`, Standard *preheat*). Das betrifft den Hub-Speicher, nicht die Hauptaussagen zu den Differenzen; es ist für F5 und für Teil C der Writing-Session ein Hinweis, dass der Speicherwert bei *lowered supply* eine Untergrenze des Ladewegs „aus Netzwasser“ ist.

## (a) Bezugsbasis (`tables/nachtrag_basis.csv`)

| Netz | Stufe | Vorlauf mittel (gew.) [°C] | Rücklauf mittel (gew.) [°C] | Rücklauf | Spreizung mittel (gew.) [K] | kleinste Stundenspreizung [K] |
|---|---|---|---|---|---|---|
| DHN-A | *measured* | 99,9 (103,6) | 61,5 (60,1) | Messreihe | 38,3 (43,6) | 20,0 |
| DHN-A | *lowered supply* | 70,2 (74,5) | 45,0 | konstant | 25,2 (29,5) | 15,0 |
| DHN-A | *lowered supply*, 40 °C Rücklauf | 70,2 (74,5) | 40,0 | konstant | 30,2 (34,5) | 20,0 |
| DHN-A | *lowered supply*, 35 °C Rücklauf | 70,2 (74,5) | 35,0 | konstant | 35,2 (39,5) | 25,0 |
| DHN-B | *measured* | 82,3 (85,4) | 63,6 | konstant | 18,7 (21,8) | 15,0 |
| DHN-B | *lowered supply* | 71,3 (74,5) | 51,0 | konstant | 20,3 (23,5) | 15,0 |

Gewichtet mit der Verbraucherlast je Stunde. Mittlere Last (gleiche Bilanzgrenze, Verbraucherwärme `Q_demand_total`): **DHN-A 73,10 MW** (75,34 MW mit Netzverlusten, *measured*: 19,7 GWh/a Verluste), **DHN-B 1,340 MW** (1,617 MW mit 2,42 GWh/a Verlusten = 20,6 % des Bedarfs). Die 73,06 MW aus dem Auftragstext sind 640 GWh/8.760 h gerundet, 640,35 GWh ergeben 73,10 MW.

## (c) Einspeiseleitungen (`tables/nachtrag_feeder.csv`)

Je Stufe und Erzeuger Kapazität bei der kleinsten Stundenspreizung (Ausführung *base*) gegen Nennleistung, mit Stunden unter der Nennleistung: *measured* WI 439 h, BCHP 784 h, GT 3.393 h; *lowered supply* WI 4.815 h, BCHP 5.177 h, GT 6.727 h. Die Leitungen sind also bei *lowered supply* der Engpass (bestätigt die Stunden ≥ 99 % aus F3b).

## (d) Ladeweg (`tables/nachtrag_charge.csv`)

Siehe Ergebnis 5. Die Zahlen sind aus den Stundenwerten der drei Hub-Basisläufe (HK0, HK2, HK2RL35, ohne WP) gerechnet.

## F3-Ergänzung (`fig_f3_temperature_levels.py`, beide Schriftvarianten neu gerendert)

- **(b) und (c):** Unter jeder Stufenbeschriftung steht jetzt als vierte Zeile „spread NN K“ (mittlere Spreizung, nicht gewichtet), in `figure_data_F3.csv` als Zeile „mean spread“.
- **(a) Kontrollfall DHN-B:** Ein dünner Balken rechts, abgesetzt durch eine gepunktete Trennlinie, mit den Überschriften „DHN-A (feeder bottleneck)“ und „DHN-B (control, no bottleneck)“. Wert: ΔTAC *lowered supply* gegen *measured*, ohne WP, ohne Speicher, Gaskessel-Mindestlast 10 %, aus `v15/tables/mm_minlast_0_10_25.csv` (gegen `runs_v14.csv` der Läufe `MM-HK0/HK2-WP0-T0-none` abgeglichen): **−18,1 bis −17,5 k€/a** (Vorteil, aufgelöst), gegen +1,44 bis +1,50 M€/a bei DHN-A.
- Geprüft: Layout lesbar, keine Überlappung, PDF 190 mm, Schriften eingebettet; 35 Tests (v16 Daten und Stil, v17 Entwürfe) grün.

### Zu beachten: Was der Kontrollfall belegt und was nicht

DHN-B hat bei *lowered supply* **keine kleinere, sondern eine größere Spreizung** (18,7 → 20,3 K), weil der Rücklauf dort stärker sinkt als der Vorlauf. Der Kontrollfall zeigt deshalb: **Ein gesenkter Vorlauf kostet ohne Engpass nichts** (hier −18 k€/a). Er zeigt **nicht**, dass eine kleinere Spreizung ohne Engpass nichts kostet, denn die Spreizung wird bei DHN-B gar nicht kleiner. Der vorgeschlagene Satz „Eine kleinere Spreizung kostet über die Transportkapazität, ohne Engpass nicht“ ist damit nur für den Vorlauf belegt. Vorschlag für die „Aussage“ von F3:

> *Lowering the supply temperature costs through transport capacity where a bottleneck exists and not where none exists. Lowering the return temperature restores the capacity. The value of the heat pump follows the bottleneck more than the COP.*

Den Beleg für „kleinere Spreizung kostet“ liefert erst v17 Teil B (Leitungen angehoben, DHN-A): B2 gegen den Basislauf bei *lowered supply* trennt Spreizung und Engpass im selben Netz. Ich habe den Satz in der Abbildung selbst nicht geändert, die Wahl liegt bei Ihnen.
