# REPORT v12 — Bilanzfix + Ergebniskampagne

Antwort auf `docs/paper_2/agent_prompts/v12_Bilanzfix.md` (Fassung v12.3, 2026-11-06). Branch `p2_v9_consolidation`, Basis 7aa6a49.
Dieser Report wird fortlaufend ergänzt. Stand 2026-11-09 23:30: Teil 0, A, B abgeschlossen (B9 gebaut); Sammelknoten-Fix; C0 MM fertig; C0 SB (Weg A) neu gestartet; C1 über Weg B läuft.

---

## 0 — Laufende Läufe

Prüfung aller Paper-2-Prozesse von Lukas am 2026-11-06 ab 15:55 (`Win32_Process`, Kommandozeilen).

| Prozess (Wurzel-PID) | Lauf | Branch / Worktree | Betroffen nach Teil-0-Kriterium? | Maßnahme |
|---|---|---|---|---|
| 95836 `ac_scheduler.py` | Scheduler AC-Block | `Loc_TES_Study_P2` (Haupt-Worktree) | — | weiterlaufen lassen, `PAUSE` gesetzt |
| 70076 `ac_run.sh` → 73544 python | `ac7_c20_k100` SB-S1-HK0 | `Loc_TES_Study_P2` | nein (s. u.) | läuft bis Zeitlimit 86.400 s (Start 05.11. 23:06 → Ende ≈ 06.11. 23:07) |
| 25504 `ac_run.sh` → 62508 bash → 98828 python | `ac7_c20_k000` SB-S1-HK0 | `Loc_TES_Study_P2` | nein (s. u.) | **beendet 16:14:37** (Auftrag 0.3) |

Python-Prozesse mit leerer Kommandozeile und nicht lesbarem Besitzer (Wurzel 55072 u. a., gestartet 04.11. 11:14) gehören nicht zu
Lukas' Konto (`GetOwner` liefert leer) und wurden nicht angefasst. Auf `p2_v9_consolidation` lief kein Solve.

**Begründung „nicht betroffen“ (belegt):**
- `output/_ac/ac7_c20_k100/logs/scenario_runner.log` bzw. `.out`: `Pipe hkw_to_man: max flow = 333.11 kg/s (... bidirectional=False)`.
  Die Umstellung auf bidirektional existiert nur in `p2_v9_consolidation:scripts/paper_2/scenario_runner.py:337-352` („v9 E5“).
- TES an j_hkw (Primärknoten, `Placed tes_sb at node j_hkw (S1)`), WP/EK an j_man ohne Rückflussmöglichkeit.
- `hkw_to_ost` → j_ost ist bidirektional, j_ost hat keine Anlagen (`Stadtbach_topo.yaml:166`, `j_ost: {}`) und fällt nicht in den
  `Q_consumer`-Zweig.
- Die Läufe nutzen den WP-Default-Kanal (Warmstart-Referenz SB-S0: `Q_hp_def_MW` Σ 3.298,6 MWh) und das Investitions-MILP: alter Rahmen,
  kein Rechenfehler. Ergebnisse gehen nicht ins Paper.

**Durchgeführte Schritte:**
1. `output/_ac/PAUSE` angelegt 2026-11-06 16:09 (Inhalt: Begründung v12 Teil 0). Scheduler-Log 16:09:24:
   `PAUSED (output/_ac/PAUSE): no new launch; botRAM=48GB solves=2 pending=8`.
2. `ac7_c20_k100` läuft weiter (Gap zuletzt 0,154 % > Ziel 0,15 %, Schranke stagniert; Ende am Zeitlimit erwartet).
3. `ac7_c20_k000` beendet. Vorher: seit 15:27:14 kein Logeintrag (letzte Zeile: Inkumbent 2,3311e7 = TES-freie Referenz, Schranke 2,3258e7,
   Gap 0,22 %, 14.307 s), CPU-Messung 15:59: 21 CPU-s in 20 s ≈ 1 Kern (k100 im selben Fenster ≈ 15 Kerne).
   `taskkill /T /F /PID 25504` um 16:14:25 → beendet 98828 (python), 62508 (bash), 25504 (bash).
   Nachprüfung 16:14:37: **kein Prozess** mit PID oder Eltern-PID aus {25504, 62508, 98828}. Ausgabe `output/_ac/ac7_c20_k000/` (446 MB)
   nicht gelöscht; Node-File-Verzeichnis leer. Der Scheduler setzt den Job beim nächsten Zyklus selbst auf `failed` (kein `meta.json`,
   `ac_scheduler.py` `main()`), ein Neustart ist ausgeschlossen (nur `queued` wird gestartet, zudem `PAUSE`).
4. `output/_ac/queue.json`: `ac10_k010_resume` und `ac10_s20_resume` von `running` auf `aborted` (mit Notiz). Backup:
   `output/_ac/queue.json.bak_v12_teil0`.
5. Die 8 wartenden Jobs (`ac6_c20_k025_hd2`, `ac7_netz50_c20_k025`, `ac4_ref_netz50`, `ac3_monthly_free_old`, `ac7_c10_k025`,
   `ac7_c15_k025`, `ac6_c20_k025_ep8`, `ac6_c20_k025_ep12`) bleiben `queued` und durch `PAUSE` gesperrt.

Hinweis an die AC-Session: Die drei anderen lokalen Claude-Sessions (`planing-framework-for-heat-84`, `-91`, `-6f`, alle idle) erhielten
16:15 eine Nachricht, dass `PAUSE` und `queue.json` ab jetzt bei der v12-Session liegen und nichts gestartet wird. Welche davon die
AC-Session ist, ist aus der Sitzungsliste nicht ersichtlich.

`output/` ist in `.gitignore` (Zeile 38); Teil 0 ist daher nur hier dokumentiert.

---

## Widersprüche

**W1 — Änderungsliste v12 Punkt 1 vs. E6.** Punkt 1 begründet die Zeitzerlegung damit, ein engeres Ganzjahres-Gap sei „in 8–12 h nicht
erreichbar“. E6 (bindend) macht dagegen den Ganzjahreslauf (Weg A) zum bevorzugten Weg und B9 zum Ausweichweg. Umgesetzt wird E6;
Punkt 1 ist durch die Änderungen v12.1 → v12.2 überholt.

**W2 — „Warmstart je Block aus C0“ (Teil D) bei Weg A.** Weg A hat keine Blöcke. Umsetzung: Warmstart je Lauf aus dem C0-Dump derselben
Netz/HK-Stufe; „je Block“ gilt nur, falls Weg B nötig wird.

**W3 — TES an der Quelle (j_man / j_12) ist in v12 als Rasterachse gesetzt, der Code lässt dort seit v10-B2 aber nur heiße
WP-Ladung zu (S3).** Knotenladung („S2“) bricht ab (`scenario_runner.py`, v10 B2: ΔT-Annahme ≈ t_store_max_c, Netzladung oft kälter).
Folge für S3: ohne WP kann der Speicher an der Quelle nicht laden, sein Wert ist dann konstruktionsbedingt 0.
**Entscheidung Lukas (2026-11-09): S3, heiße WP-Ladung.** Die Rasterpunkte (WP 0, TES > 0, Quelle) werden nicht gerechnet, sondern als
„strukturell 0“ berichtet; B5 lehnt diese Kombination ausdrücklich ab. Stufe 1 hat damit je Netz und HK 5 statt 6 Läufe (SB 10, MM 10).
RQ2 (Hub vs. Quelle) wird nur bei WP > 0 verglichen.

---

## Meldepflichten

**v12-M1 (NEU) — Die Primärbilanz enthält die lokale Last des Primärknotens nicht (Phantomwärme in jedem MM-Lauf).**
Im Knotenbilanz-Pfad wird die Liste der Lastknoten vollständig geleert (`calion/models/constraint_builder.py:479`,
`_all_consumer_demand_nodes = []`). Der Legacy-Pfad nimmt einen gemischten Primärknoten ausdrücklich auf (`:357-359`,
`is_primary_mixed`), der Knotenbilanz-Pfad verliert ihn. Die Primärbilanz (`:595-598`) hat danach keinen Lastterm für den eigenen
Knoten. Folge (berechnet, A1): MM j_9 (Verbraucher V_15/V_16) wird ohne Erzeugung versorgt, **252,2 MWh/a**, R_min = −0,21 MW,
1.382 h mit R < −0,05 MW (MM-PIN0 v9). SB nicht betroffen (j_hkw ohne lokale Last, belegt: `nodes_state_hourly.parquet` j_hkw = 0;
Σ Knotenlast 622.193 + j_man 17.780 = 639.973 MWh = Systemlast). Betroffen sind alle MM-Läufe seit Einführung des
Knotenbilanz-Pfads, nachweislich v7_final (MM-PIN0, MM-S1: R = −196 MWh/a), v9 und v10 (−180 MWh/a). Ohne Behebung wäre die
B1-Pflichtbedingung „MM-PIN0 → ok“ nicht erfüllbar (D0 verletzt). Behebung als **B2b** (eigener Commit, eigener Test), da
gleiche Fehlerklasse wie B2 („Bilanzfix“). Größenordnung im Zielwert (vermutet): 252 MWh × 50–70 €/MWh ≈ 13–18 k€/a, also 3–4 % des
MM-Zielwerts von rund 419 k€. In ΔTAC fällt der Term weitgehend heraus (gleiche Last in allen Designs), in absoluten MM-Werten nicht.

**v12-M2 — Grundversatz R > 0 ist ein Modelleffekt an Sammelknoten ohne Wärmebilanz (konservativ, keine Behebung nötig).**
Siehe A1. Er bleibt unter allen B1-Schwellen.

**v12-M2 — Entscheidung Lukas (2026-11-09): Sammelknoten im Modell fixen.** Umgesetzt (`0821421`): Knoten ohne eigene
Wärmebilanz liefern E_j(t) = Σ Zufluss − Σ Abfluss − Last; die Primärbilanz verrechnet Σ_j E_j(t), jeder Vorlaufverlust zählt genau
einmal. Test `tests/v12/test_junction_energy.py` (SB und MM 48 h: max |R| < 1e-5 MW; Legacy-Schalter `CALION_LEGACY_JUNCTION_ENERGY=1`
zeigt den alten Versatz). Auslöser: C0 MM vor dem Fix `balance_fail` über das Summenkriterium (+72,4 MWh = 0,77 % der Last, ausschließlich
die 8 Durchgangsknoten j_11/j_5/j_4/j_2/j_10/j_3/j_13/j_7, belegt mit `a1_node_residual.py`). Alle C0-Ergebnisse vor dem Fix liegen unter
`output/v12/_superseded_prejunction/`.

**v12-M3 (NEU) — Speicher-Zyklierkosten 2 €/MWh ohne Quelle, Größenordnung des Speicherwerts.** Ursache des v10-C2-Residuums
(B4): `cycling_cost_eur_per_mwh: 2.0` (`Stadtbach_topo.yaml:836`, `Memmingen_P2_base.yaml:556`, eingeführt mit `2a971f2`,
2026-08-07, ohne Quellenangabe) wird je MWh Lade- **und** Entladeleistung angesetzt. In v10-C2: 2 × 41.102 MWh = **82.204 €/a**.
Das liegt in der Größenordnung des bisher gemessenen Speicherwerts [96; 160] k€/a und senkt jeden Speicherwert entsprechend.
Wert **nicht geändert** (Autorenentscheidung, Kostenanker brauchen eine Primärquelle). Er steht jetzt als eigene Hilfszeile
`Storage_cycling_cost_EUR` in `cost_breakdown.json`. Frage an Lukas: 2 €/MWh beibehalten (mit Quelle), auf 0 setzen oder als
Sensitivität führen? **Entscheidung Lukas (2026-11-09): beibehalten (2 €/MWh); Lukas sucht die Quelle.** Im Paper bis dahin als
Modellparameter ohne Quelle kennzeichnen.

**v12-M4 (NEU) — Weg A erreicht 0,05 % im einfachsten Design nicht.** C0 SB-PIN0 (WP 0, TES 0): nach 12 h Gap 0,112 %
(Intervallbreite 26,0 k€ statt ≤ 12 k€). Die Schranke steht ab ≈ 14.000 s bei 2,3279e7, danach verbessert sich nur der Inkumbent
(Verlauf in C). Die freien Binärvariablen bestehen zu 93 % aus Pumpen-PWL-Segmenten (`*_pp_seg`, 128 von 138 je Stunde, B5-Zählung).
Ob B9 nötig wird, entscheidet laut Auftrag C1; die Vorbereitung von B9 läuft parallel.

---

## A — Diagnose

Skripte: `scripts/paper_2/v12/a1_balance_from_dump.py` (R(t) aus Modellvariablen), `scripts/paper_2/v12/a1_node_residual.py`
(Residuum je Knoten). Ergebnisse je Lauf zusätzlich als `output/<lauf>/v12_a1_balance.json`.

### A1 Systembilanz

**Zeitachse (belegt).** Der Modellindex ist 1-basiert: Schlüssel in `full_solution_dump.json` sind `'1'…'8760'`,
`dump_audit.json` schreibt `str(t)` (`calion/run/result_collector.py:1489-1494`). `dispatch_hourly.csv` ist 0-basiert. Zuordnung
daher: Zeile i ↔ Modell-t = i+1. Ohne Ausrichtung entstehen scheinbare Ausschläge von ±49 MW (SB-S0, AC-Zweig); mit Ausrichtung
verschwinden sie vollständig (R ∈ [+0,02; +0,26] MW).

**Grundversatz der sauberen Referenz — Ergebnis: Modell, nicht Export (belegt).**
R aus den Modellvariablen (nicht aus den Exportspalten) für SB-PIN0 (v9):

| Größe | MWh/a |
|---|---|
| Erzeugung (8 Anlagen + hp_sb_Q) | 661.209,4 |
| Last (Modellreihe) | 639.973,5 |
| Verluste Vorlauf / Rücklauf (Σ `Q_loss_supply` / `Q_loss_return`) | 12.183,7 / 7.483,8 |
| Export `Q_loss_total_MW` | 19.667,5 (= Modellsumme, identisch) |
| Dump | 537,8 |
| **R** | **+1.030,7** (min +0,038 MW, max +0,250 MW, p50 +0,116 MW, 0 h < −0,05 MW) |

Lokalisierung je Knoten (Zufluss `Q_consumer` − Abfluss `Q_delivered` ± Erzeugung/Dump/Last; bidirektionale Leitungen
vorzeichenrichtig): j_hkw 0, j_man 0 (nach Abzug seiner in der Parquet-Datei fehlenden Last von 17.780,1 MWh),
**j_ost +884,2, j_hww +102,5, j_hws +44,0** MWh/a; Summe 1.030,7 = R. Alle drei sind reine Sammelknoten ohne Wärmebilanz
(nur Massenbilanz). Ursache (belegt, Stunde 100 / 4000): Zuleitungen in j_ost rechnen mit ΔT_eff = 53,50 / 27,10 K, Ableitungen mit
53,35 / 26,95 K (`Q_delivered·1000/(|m_dot|·cp)`). Bei erhaltener Masse geht am Knoten 0,15 K × Durchsatz an Energie verloren. Das
ist der knotenweise Vorlauftemperaturabfall (L3+-Offset), der zusätzlich zu den explizit angesetzten Vorlaufverlusten wirkt, also ein
**kleiner Doppelansatz von Verlusten in konservativer Richtung** (mehr Erzeugung als nötig). 1.031 MWh = 8,5 % der Vorlaufverluste,
0,16 % der Last. Für die AC-Referenz SB-S0 (export-basiert) ergab sich 915 MWh/a, gleiche Größenordnung.
Bewertung: keine Phantomwärme, unter allen B1-Schwellen (max |R| 0,25 < 0,5 MW; |Σ R| 0,16 % < 0,2 %); Anteil hängt nur über die
Durchsätze am Design und fällt in ΔTAC weitgehend heraus. Keine Behebung im Rahmen von v12 (Meldepflicht v12-M2).

**C1/C2 (v10) — Phantomwärme quantifiziert (berechnet, Modellvariablen):**

| Lauf | R Σ [MWh/a] | R min [MW] | h mit R < −0,05 | Dump [MWh/a] | Rückflussstunden `HKW_TO_MAN_m_dot` < 0 |
|---|---|---|---|---|---|
| SB-PIN0 (v9) | +1.030,7 | +0,038 | 0 | 537,8 | 0 |
| SB-C1 = SB-REF-HK0 (v10) | **−93.649,3** | −23,72 | 4.900 | 79.038,6 | 4.900 |
| SB-C2 = SB-S1-HK0 (v10) | **−101.070,7** | −27,49 | 4.779 | 86.067,4 | 4.779 |
| MM-PIN0 (v9) | −179,7 | −0,21 | 1.382 | 9,6 | (keine bidirektionale Leitung) |

Die Stunden mit R < −0,05 MW sind in SB-C1/C2 exakt die Rückflussstunden aus v11-A1.

Verdrängte Erzeugung gegenüber PIN0 (MWh/a, Modellvariablen):

| Anlage | C1 − PIN0 | C2 − PIN0 |
|---|---|---|
| HKW (KWK) | −43.730 | −41.674 |
| BMHKW / GTOST / AVA | −1.043 / −1.563 / −233 | −1.057 / −1.799 / +1.149 |
| Kessel HWS + HWW | −12.965 | −21.520 |
| P2H Bestand | −3.936 | −1.624 |
| **konventionell gesamt** | **−63.470** | **−66.605** |
| WP `hp_sb_Q` (davon Default-Kanal) | +47.292 (42.350) | +51.009 (46.841) |
| Dump | +78.501 | +85.530 |
| HKW-Strom | −10.418 MWh_el | −9.928 MWh_el |

In € (berechnet aus `cost_breakdown.json`, C1 − PIN0): Brennstoff −4.509.541, CO2 −1.115.927, Stromerlös +2.573.846 (weniger
Verkauf), O&M var +9.698 € → vermiedene Betriebskosten der konventionellen Erzeugung 3.042 k€ für 63.470 MWh = **48 €/MWh**.
Zielwert C1 − PIN0 = −1.364.696 €. Eine saubere Trennung „Phantom vs. echte WP-Wirkung“ ist ohne Neurechnung nicht möglich.
Untere Abschätzung des phantomgetragenen Anteils: Verdrängung über die WP-Erzeugung hinaus 63.470 − 47.292 = 16.178 MWh
(C2: 15.596 MWh) × 48 €/MWh ≈ **0,78 M€/a** (C2 ≈ 0,75 M€/a). Obergrenze: der gesamte ΔZielwert. Die Klärung kommt mit C1 (v12),
das mit B2 dieselbe Kombination ohne Fehler rechnet.

### A2 Kontaminationsinventar

| Lauf | `hkw_to_man` | Rückfluss-h | v11-M1 (j_man) | v12-M1 (Primär-Eigenlast) | Verwendbar? |
|---|---|---|---|---|---|
| v9 SB-S0-HK0-PIN0 | bidirektional (v9-E5) | **0** | nein | nein (j_hkw ohne Last) | ja, Referenz für C0 |
| v10 SB-REF-HK0 (C1) | bidirektional | 4.900 | **ja**, R = −93,6 GWh/a | nein | nein |
| v10 SB-S1-HK0 (C2) | bidirektional | 4.779 | **ja**, R = −101,1 GWh/a | nein | nein |
| v9 MM-S0-HK0-PIN0 | — (keine bidirektionale Leitung) | — | nein | **ja**, −179,7 MWh/a | nur ΔTAC-nah, nicht absolut |
| v10 MM-REF-HK0 | — | — | **nein** | **ja**, −179,8 MWh/a | dto. |
| v10 MM-S1-HK0 | — | — | **nein** | **ja**, −179,8 MWh/a | dto. |
| v7_final MM-S0-HK0-PIN0 / MM-S1-HK0 (AC-Zweig) | — | — | nein | **ja**, −196,2 / −196,3 MWh/a | dto. |
| AC-Läufe SB (`Loc_TES_Study_P2`) | unidirektional | — | nein | nein | alter Rahmen |

**Nachtrag 2026-11-11 (C2-IIS dca5cff, Korrektur c4f50cc): MM-Läufe seit 1be61ce (6.10.) mit Speicheroption.**
Von 1be61ce bis c4f50cc galt in MM `tes_pressure_coupling: true` mit p_max_bar = 5,5 bar; der Speicherknoten j_9 (S1) ist
als Primärerzeuger auf 6,38 bar fixiert → gebauter Speicher unzulässig, build = 0 erzwungen (belegt: Code
`network_manager.py` `_p_rating_rule` gilt an jedem Speicherknoten, `tank_config.p_max_bar` = 5,5 in den Läufen unten).
Gesucht wurde in allen Worktrees (`output/`, ohne exports), 159 MM-Ergebnisordner seit 6.10.

| Lauf | Ort | Knoten | p_max_bar | tes_main build | Vermerk |
|---|---|---|---|---|---|
| v10 MM-S1-HK0 | p2_v9_consolidation | S1 = j_9 | 5,5 | 0 | **Speicher unzulässig** |
| _z3 MM-S1-HK0-MONTHLY | Loc_TES_Study_P2 | S1 = j_9 | 5,5 | 0 | **Speicher unzulässig** |
| _z3 MM-S1-HK0-NETZ50 | Loc_TES_Study_P2 | S1 = j_9 | 5,5 | 0 | **Speicher unzulässig** |
| _z3b MM-S1-HK0-SPREIZ15 | Loc_TES_Study_P2 | S1 = j_9 | 5,5 | 0 | **Speicher unzulässig** |
| _z3b MM-S1-HK0-SPREIZ20 | Loc_TES_Study_P2 | S1 = j_9 | 5,5 | 0 | **Speicher unzulässig** |
| _z3b MM-S1-HK0-VERMARKT2 | Loc_TES_Study_P2 | S1 = j_9 | 5,5 | 0 | **Speicher unzulässig** |
| v12 C2 MM-HK0-WP1-T14-source (03:44) | p2_v9_consolidation | S3 = j_12 | 5,5 | — (fest 1) | **Speicher unzulässig** → Modell unzulässig, kein Ergebnis |

Ohne Speicheroption (TES hart 0, nicht betroffen, aber als Bezug): v10 MM-REF-HK0 (Referenz für den Speicherwert von MM-S1 →
die Differenz S1 − REF ist durch die Grenze auf 0 gezwungen, **Speicherwert MM nicht verwendbar**), die PIN0-Läufe
(_z3/_z3b je 3, v9/v12 MM-S0-HK0-PIN0) und die 144 C0-MM-Blöcke (`_b9/c0_mm`).
**Ergebnisse vor dem 6.10. werden nicht wiederverwendet** (andere Speicherparameter, Autor 2026-11-11).

v9-PIN0 hat **0 Rückflussstunden** (belegt: `HKW_TO_MAN_m_dot` min 0,0, `HKW_TO_MAN_flow_dir` = 1 in allen 8.760 h). MM-REF/MM-S1 sind
von v11-M1 nicht betroffen (keine `*_flow_dir`-Variable im Dump), wohl aber von v12-M1.

### A3 Default-Kanal

- Herkunft: Commit `6b17bd9` (LukasRuess98, 2025-11-14, „Add WRG-aware heat pump COP handling and tests“), damals
  `energis/models/blocks/heat_pump.py`. Kommentar im Code: `# fallback heat` (heute `calion/models/blocks/heat_pump.py:97`).
- Formulierung: `Q = Q_wrg + Q_def` (`:239`), Strom `P_el = Q_wrg/COP(t) + Q_def/COP_default` (`:243`), COP_default = 3,0
  (`Stadtbach_topo.yaml:657` `cop_default`, `:851` `cop_fallback`; MM `Memmingen_P2_base.yaml:455/569`).
- Zweck (vermutet aus Name und Commit): Rückfallkanal, damit die WP auch in Stunden ohne WRG-Quelldaten oder bei erschöpfter
  Quelle betrieben werden kann.
- Physikalische Quelle: keine. `Q_wrg` ist durch `wrg_limit` an `WRG1Q_MW` gebunden (`:316-323`), `Q_def` hat keine
  Quellbegrenzung und keinen temperaturabhängigen COP. In C1 lieferte er 42.350 von 47.292 MWh WP-Wärme (89,6 %).

### A4 Leistungspreis — abgeschlossen

Korrekturnotiz zu v11-M2: `REPORT_v11.md:230` rechnete mit 63.620 €/MW/a. Das ist der Satz des Szenarios „Netzentgelt −50 %“
(`configs/paper_2/scenarios.yaml:425`). Der Basislauf nutzt 127.240 €/MW/a (`Stadtbach_topo.yaml:883`). (2,960 − 0,329) MW ×
127.240 €/MW = 334.768 € = berichtete Differenz (+334.769 €; in den Kostenzeilen oben C2 − PIN0 = +338.372 €, gegen PIN0 mit
dessen Spitze 0,301 MW). **Kein Doppelansatz, B3 entfällt.**
Abrechnungsart (belegt): Basis ist die **Jahresspitze**. `P_buy_peak >= P_buy[t]` für alle t (`constraint_builder.py:1067`), ein
Satz je MW und Jahr (`demand_charge_eur_per_mw_y`). Monatsabrechnung nur im Szenario `…-MONTHLY` (`scenarios.yaml:268`).
`result_collector.py:1400-1410` weist die Monatsspitzen nur zur Information aus.

### A5 WP-Strom

- `hp_sb_Pel` ist ein `pyo.Expression` (`heat_pump.py:242-249`), als `P_el_in` exportiert (`:366`) und in die globale Strombilanz
  eingetragen (`component_assembler.py:780`, `sys_buses.el_in.append(fs["P_el_in"])`).
- Strombilanz (`constraint_builder.py:27-32`): `P_buy[t] + Σ el_out[t] == Σ el_in[t] + P_sell[t]`. el_out = KWK-Strom,
  el_in = WP, P2H, EK, Pumpen (`model_finalizer.py:244`).
- WP-Strom wird damit zuerst aus KWK-Eigenstrom gedeckt (verringert `P_sell`) und erst dann aus dem Netz (`P_buy`).
  Das erklärt, warum in C1 trotz 15,7 GWh_el WP-Strom (`P_hp_el_MW` Σ 15.736 MWh) die Netzbezugskosten nur um +426 € steigen, der Stromerlös aber um 2,57 M€ sinkt.
- **Vorzeichen `Grid_sell_revenue_EUR`:** im Ergebnis-Dictionary von `result_collector.py` **positiv** (`:1417`, Erlös;
  `Grid_net_cost_EUR = energy_cost − energy_revenue`, `:1418`). In `cost_breakdown.json` (`real_costs_EUR`) **negativ** als Kostenzeile
  gespeichert (`scripts/paper_2/extract_artefacts_p2.py:293-297`, Vorzeichenkorrektur 2026-09-22). Beispiel SB-PIN0: −11.345.675 €.

### A6 Kopplungen über die Zeit (nur für Weg B relevant)

| Kopplung | Ort | in SB/MM aktiv? |
|---|---|---|
| Speicher-SOC `E[t] = E[t-1] + …` | `geometric_storage.py:586-588` | ja, sobald TES > 0 |
| Speicher zyklisch `E[last] == E0` | `geometric_storage.py:675-676` | ja |
| Leistungspreis-Jahresspitze `P_buy_peak ≥ P_buy[t]` | `constraint_builder.py:1067` | ja (Jahresspitze, A4) |
| Datenschluss-Dump-Deckel Σ_t Q_dump ≤ 0,25 % Jahreslast | `constraint_builder.py:228-276` | nur `CALION_DUMP_MODE=chp_only` |
| WP Mindestlauf-/Stillstandszeit | `heat_pump.py:269-314` | nur bei `min_uptime_h`/`min_downtime_h` > 0; in beiden Configs nicht gesetzt |
| Thermische Erzeuger Rampen / Mindestlaufzeiten | `thermal_gen.py:102-126` | nicht gesetzt (kein `max_ramp_*`, `min_uptime_h` in den Configs) |
| DSM-Rand | `dsm.py:74-75` | nicht verwendet |
| Leitungsverzögerung | `pipe_pair.py` | τ = 0 im MILP (Log: „MILP linear delay τ=0, no delay applied“); bidirektionale Leitungen ohne Verzögerung |

Fazit: Für Weg B sind nur SOC (inkl. zyklischem Rand) und die Jahresspitze echte Kopplungen.

---

## B — Code (je Punkt eigener Commit und Test)

Alle Tests: `tests/v12/` (18 Tests zu B1/B2/B2b/B4/B5/B6/B7; zusammen mit bestehenden Bilanz-, Investitions- und Collector-Tests 40 grün).
Bestehender Fehlschlag ohne Bezug zu v12: `tests/test_model_finalizer_passthrough.py::test_unified_network_cfg_preserves_return_v2_and_warmup_overrides`
schlägt vor und nach allen v12-Änderungen gleich fehl (`model_finalizer.py:389`).

| Punkt | Commit | Inhalt | Test (Ergebnis) |
|---|---|---|---|
| B2b (v12-M1) | `58cb569` | Primärknoten-Eigenlast als eigener Term in der Primärbilanz (nicht über `_all_consumer_demand_nodes`, sonst würde `network_loss` doppelt zählen) | `test_b2b_primary_demand.py`: 2-Knoten-Netz aus der SB-Config, 48 h, max abs(R) < 1e-6 MW (vorher 26,84 MW) |
| B2 (v11-M1) | `0dd0165` | Zu- **und** Ableitung bidirektionaler Leitungen an Sekundärknoten vorzeichenrichtig (`_make_signed_q_fn`, Param-Assertion bleibt), beide Zweige (Mischknoten, Verbraucher mit Anlagen); kein Rückfall auf `Q_consumer` (Assertion); Verluste unverändert genau einmal in der Primärbilanz | `test_b2_bidi_balance.py`: 9 Rückfluss- + 39 Vorwärtsstunden, max abs(R) = 1e-13 MW (vorher 48/48 h Rückfluss, R bis −27 MW) |
| B1 | `36f84f0`, Fix `dbaea76` | `calion/run/balance_check.py`: R(t) aus dem Modell (Terme registriert in `add_per_node_heat_balance`) und aus Dumps; `validation.json` → `system_balance`; `status = balance_fail` bei min R < −0,05 MW, max abs(R) > 0,5 MW oder abs(Σ R) > 0,2 %; `system_balance_hourly.json`. Fix: Dump-Variante zählt den heißen WP-Kanal (`Q_hot`) mit | `test_b1_balance_check.py` (6): SB-PIN0 v9 → ok; SB-C1 v10 → balance_fail (4.900 h); MM-PIN0 v9 (vor B2b) → balance_fail; Modellvariante = unabhängige Rechnung |
| B6 | `7158707` | `CALION_HP_DEFAULT_CHANNEL=off/on`, Default off: `Q_def` je Stunde auf 0 fixiert | `test_b6_hp_default_channel.py` (3): Default → `Q_def` = 0, WP-Wärme ≤ WRG-Kapazität (gelöst, 48 h); on → frei; ungültig → Fehler |
| B5 | `101b841` | `CALION_FIXED_DESIGN=<yaml>` (run_id, hp_mw, ek_mw, tes_mwh, tes_power_mw, tes_site); Standort gegen Basisszenario geprüft (S0/S1/S3); Größen fix, CAPEX weiter angesetzt; `binary_census.json` | `test_b5_fixed_design.py` (6): 4 Validierungsfälle; 48 h volles SB-Netz, C1-Design (27/48 h Rückfluss, Bilanz ok) und Hub-Design: keine `*_build`/`*_size_sel` frei, WP 8 MW, `Q_def` 0, CAPEX > 0 |
| B4 | `7051e29` | Ursache 82.204 € = TES-Zyklierkosten (2 €/MWh × 41.102,2 MWh) im Brennstofftopf der Zielfunktion ohne eigene Kostenzeile; dieselbe Klasse: Anfahr- und KWK-Dump-Kosten. Alle drei benannt registriert und berichtet; Residuum > 1 € → Fehler in Log und `validation.json` | `test_b4_objective_residual.py` (2): v10-C2-Residuum = 2 × TES-Durchsatz (±1e-3 €); 48-h-C1-Design: Zyklierzeile = 2 × Durchsatz, Residuum ≤ 1 € (alter Code: 652,37 € = 2 × Durchsatz) |
| B7 | `91a3ecb` | `scripts/paper_2/v12/runs_log.py` → `runs_v12.csv` (Teil-E-Spalten) | `test_b7_runs_log.py` |
| B8 | `a16c188` | Kopf- und WP-Kommentar `Stadtbach_topo.yaml` (nur Kommentare) | — |
| Logs | `515101b` | Getaggte Kampagnen schreiben Gurobi-Log, SolFiles und Runner-Log nach `output/<tag>/_logs` (v12-C0 hätte sonst das v9-Log überschrieben) | — |

**B5 — verbleibende Binärvariablen nach Block** (48-h-Test, C1-Design; Jahreswerte = × 182,5):

| Block | je Stunde | Anteil |
|---|---|---|
| Pumpen-PWL-Segmente `*_pp_seg` (32 Leitungen × 4) | 128 | 92,8 % |
| Ein/Aus thermische Erzeuger + P2H (`HKW_on`, `GTOST_on`, `BMHKW_on`, `HWS_BOILER_on`, `HWW_BOILER_on`, `P2H_EXISTING_on`) | 6 | 4,3 % |
| WP `hp_sb_on` | 1 | 0,7 % |
| Flussrichtung `HKW_TO_MAN_flow_dir`, `HKW_TO_OST_flow_dir` | 2 | 1,4 % |
| Netzmodus `grid_mode` | 1 | 0,7 % |
| Investition/Größe (`*_build`, `*_size_sel`) | 0 (2 fixiert) | — |

Jahresmodell: ≈ 1,21 Mio. freie Binärvariablen.

---

## C — Validierung (Zwischenstand)

**C0 SB-S0-HK0-PIN0** (Weg A, `MIPGap=0.0005`, 12 h, MIPFocus 3, Warmstart v9-PIN0-Dump, Commit `515101b`; Start 06.11. 16:45, Ende
07.11. 05:07): `maxTimeLimit`, UB **23.305.437 €**, Gap **0,1117 %**, LB 23.279.411 €, Breite 26.026 €. Regression: v9-PIN0 23.314.348 €
(Gap 0,146 %), Differenz −8.911 € innerhalb der alten Lücke → bestanden. `validation.json` status **ok**: R ∈ [+0,038; +0,250] MW,
Σ 1.030,7 MWh (identisch mit A1, nur Sammelknoten-Versatz v12-M2), Residuum 0 €.
Breite über die Zeit (Gurobi-Log `output/v12/_logs/gurobi_SB-S0-HK0-PIN0.log`):

| t [s] | Inkumbent | Schranke | Gap |
|---|---|---|---|
| 1.319 | 2,3314e7 | 2,3264e7 | 0,22 % |
| 5.071 | 2,33131e7 | 2,3277e7 | 0,15 % |
| 14.374 | 2,33104e7 | 2,3279e7 | 0,14 % |
| 26.027 | 2,33079e7 | 2,3279e7 | 0,12 % |
| 40.484 | 2,3306e7 | 2,3279e7 | 0,11 % |
| 43.200 (Ende) | 2,330544e7 | 2,327941e7 | 0,1117 % |

**C0 MM-S0-HK0-PIN0**: läuft seit 09.11. 08:16 (4 h). Warmstart aus v9 abgelehnt (erwartet: B2b ändert die Bilanz an j_9).

**C1** (WP 8 MW + TES 146 MWh an j_man, S3, HK0, Weg A 12 h): läuft seit 09.11. 08:22
(`output/v12/_designs/SB-HK0-WP8-T146-source.yaml`).

### Stand 2026-11-09 23:30 (nach Sammelknoten-Fix)

**Weg B gebaut (B9) und am C0-SB-Design getestet** (`scripts/paper_2/v12/decompose.py`, Commits `946ffb4` … `5b48b45`):
- Monatsblöcke mit Spitzenkappung P̄ (Leistungspreis in den Blöcken aus), Jahresreferenzen der Temperatur fest (gemessene SB-Reihe per
  Zeitstempel geschnitten; T_RL,ref = 61,528991 °C, T_avg = 99,876927 °C). Ohne diese Korrektur war ein Monatsblock ein anderes Modell als das
  Jahr (Heizkurve statt Messung; Januar-Block unzulässig).
- LB = min über Intervalle [c_i; c_{i+1}] von r·c_i + Σ_k Schranke_k(c_{i+1}). UB ohne Speicher: Block-Inkumbenten einer Kappung sind ein
  zulässiger Jahresfahrplan, UB = r·(Jahresspitze) + Σ_k obj_k. Mit Speicher: Wasserwerte per Subgradient (LB), sequentielle Übergabe mit
  geschlossenem Jahreszyklus (UB).
- **C0 SB-PIN0 (nach Fix): LB 23.237.359 €, UB 23.241.823 €, Breite 4.464 € = 0,019 %** (168 Blöcke, alle optimal, max. 145 s, Wandzeit 30 min).
  Bindendes Intervall P ∈ [0,25; 0,28] MW. Ohne Kappung kaufen die Blöcke bis 10 MW Netzstrom für den Bestands-Elektrokessel (r·10 MW =
  1,27 M€), deshalb braucht es Kappungen oberhalb der Spitze.

**C0 MM-PIN0 (Weg A, nach Fix):** optimal, Zielwert **428.672 €**, Gap **0,043 %** (Breite 183 €) in 4.208 s → Weg A erfüllt das Ziel für
MM. Bilanz ok. Weg B für MM war schlechter (1.717 € = 0,40 %, Raster nahe 0 zu grob) und wird für MM nicht verwendet.

**C0 SB (Weg A, nach Fix):** erster Neulauf um 13:12 mit „Out of memory“ abgebrochen (2 h, parallel zu 16 B9-Blöcken). Erst um 22:58
bemerkt — Slot A stand 10 h leer. Neu gestartet 23:0x mit `CALION_NODEFILE_START=4` (Ende ≈ 11:00). Er wird für C3 (Vergleich Weg A vs. B)
gebraucht.

**C1 über Weg B, erster Versuch (1 Thread je Block, 14 Kappungen, λ₀ = 40 €/MWh):** Blöcke mit Speicher brauchen im Median 30 min
(max. 62 min) statt 2 min ohne Speicher; 168 Blöcke 6,8 h. LB 23.372.606 €, bindend das unterste Intervall [0; 0,25] → Raster nach unten zu
grob. Hochrechnung ≈ 13–15 h je Speicher-Design → Stufe 1 (SB: 6 Speicher-Designs) würde die 4-Tage-Bedingung reißen.
**Entscheidung Lukas (2026-11-09 23:xx):** 4 Threads je Block (4 Blöcke parallel), Blocklücke 0,02 %, Raster 6–8 Stufen um die bindende
Spitze; MM über Weg A, SB über Weg B; C1 neu messen und die Laufzeit je Speicher-Design vor Stufe 1 melden. C1 v2 läuft
(`output/v12/_b9/c1v2`, Raster {0; 0,05; 0,1; 0,15; 0,2; 0,25; 0,3; 0,4} MW, 4 λ-Iterationen an 0,25 MW, sequentielle UB), danach C2 (MM,
WP 1 MW + TES 14,0 MWh an j_12, Weg A).

**W4 — C2-Standort und Median-Stufe.** Der Auftrag nennt für C2 keinen Speicherstandort; gewählt: Quelle j_12 (S3), analog zu C1.
Median der MM-Leiter ohne 0 (10 Stufen 1,4 … 67,2 MWh) = (11,2 + 16,8)/2 = **14,0 MWh** (keine Leiterstufe; die Festauslegung erlaubt jeden
Wert). m³ folgt aus dem Lauf.

### Stand 2026-11-10 01:20 — C1 v2: gemessene Laufzeit je Speicher-Design (belegt: 1 Runde; Rest berechnet)

λ-Runde 0 an der Kappung 0,25 MW (4 Blöcke parallel × 4 Threads, Blocklücke 0,02 %, Zeitlimit 3600 s): 12 Blöcke in **8.085 s (2,25 h)**,
L = 23.372.496 €. Oktober bis April 570–960 s und optimal. **Mai bis September brechen alle am Zeitlimit ab** (Lücke 0,03–0,50 %),
absolut aber klein (zusammen ≈ 5.100 €). Restlücke aller Blöcke zusammen ≈ 7.000 € ≈ 0,030 % des Jahres; für λ-Dualitätslücke und
Übergabe-UB bleiben ≈ 0,02 %.

Hochrechnung (berechnet) mit den jetzigen Einstellungen: 4 λ-Runden ≈ 9 h + Schlussdurchlauf 9 Kappungen × 12 Blöcke ≈ 15 h
+ sequentielle UB, 12 Blöcke nacheinander ≈ 6,7 h → **≈ 31 h je Speicher-Design auf einem 16-Kern-Slot**. SB Stufe 1 mit 6
Speicher-Designs ≈ 3,9 Tage auf beiden Slots, ohne MM und ohne Designs ohne Speicher → **D0 (≤ 4 Tage) mit diesen Einstellungen nicht
erfüllt.** Meldung an Lukas vor Stufe 1; C1 v2 läuft weiter (Ende ≈ 11-11 morgens), danach C2.

**05:00 — λ-Runden 1–2 (belegt).** L: 23.372.496 → 23.386.215 (+13.719 €) → 23.389.702 € (+3.487 €); Runden 1,9 h bzw. 1,9 h.
max|g| bleibt 138,7 MWh: In den Wintermonaten (Feb–Apr, Nov–Dez) startet jeder Block voll (146 MWh) und endet leer (7 MWh) — der
Speicher wird je Monat einmal „geschenkt“. Der verminderte Schritt 0,1/(it+1) bewegt λ in 4 Runden höchstens ≈ 29 €/MWh; die Wasserwerte
sind damit nicht konvergiert (vermutet: nötiger Abstand Winter-λ größer). Vorschlag statt mehr Runden: λ aus den Dualen der
Speicherbilanz an den Monatsgrenzen einer Jahres-LP-Relaxation bzw. aus LPs mit fixierten Binärvariablen der Blocklösungen (nicht gebaut).

**11:24 — C0 SB Weg A fertig (belegt), C3 für C0.** Zeitlimit 12 h: Zielwert 23.251.537 €, Schranke 23.222.199 €, Gap 0,126 %
(Breite 29.338 €), RAM-Spitze 10,3 GB, Bilanz ok (max |R| 6e-10 MW), Zielfunktions-Rest 1e-7 € (B4 bestanden).
**Vergleich mit Weg B auf demselben Design:** Weg B [23.237.359; 23.241.823] liegt vollständig in Weg A [23.222.199; 23.251.537];
Weg B ist um den Faktor 6,6 enger (4.464 € statt 29.338 €) bei 30 min statt 12 h. → Für SB ohne Speicher ist Weg B der Referenzweg.
Für C1 (mit Speicher) steht der Vergleich aus.

### Stand 2026-11-10 23:15 — Plattenvoll, C1 v2 Schlussdurchlauf, Raster-Fehler

**Platte voll (16:50).** Ursache (belegt): scenario_runner schreibt standardmäßig Gurobi-`SolFiles` (eine .sol je
verbessertem Inkumbenten, 13 MB je SB-Monatsblock); die B9-Blöcke erzeugten in zwei Tagen 255 GB. Folge: C1 v2 brach im
Schlussdurchlauf ab (WinError 112), 27 Blöcke unvollständig. Behoben: Blöcke laufen mit `CALION_NO_SOLFILES=1`, ein Block gilt
nur mit allen Schrankendateien als fertig (`3bc9c81`); alle älteren Checkpoints (neuester je Lauf bleibt) und alte Gurobi-Nodefiles
gelöscht → 366 GB frei. Neustart als `slotB_chain4.sh`: λ-Runden aus den Laufordnern übernommen (identische L-Werte).
C2-Saat korrigiert (`CALION_SEED_SKIP` statt `FILL_ZERO`, gleicher E_min-Fehler wie C1).

**C1 Weg A (Saat).** Der C0-Dump trägt tes_sb_E = 0 < E_min (7,3 MWh) → Start verworfen. `CALION_SEED_SKIP` (`3903c42`) lässt die
Speicher- und HP-Größenvariablen offen; Gurobi vervollständigt den Start trotzdem nicht (Sub-MIP 0 Knoten). Stand 22:59: Schranke
23.430.000 €, Inkumbent 34,1 Mio. € (Gap 31 %).

**C1 v2 Schlussdurchlauf (belegt, 108 Blöcke, 20.186 s):**

| Intervall P [MW] | LB [€] | Blockrestlücke [€] |
|---|---|---|
| [0; 0] | 23.443.715 | 6.456 |
| [0; 0,05] | 23.429.417 | 16.760 |
| [0,05; 0,1] | 23.425.507 | 23.103 |
| [0,1; 0,15] | 23.421.249 | 38.883 |
| [0,15; 0,2] | 23.418.637 | 21.471 |
| [0,2; 0,25] | 23.419.867 | 5.909 |
| [0,25; 0,3] | 23.422.674 | 3.745 |
| [0,3; 0,4] | 23.423.161 | 3.961 |
| **[0,4; ∞)** | **23.091.526** | 2.965 |

**Fehler meinerseits:** Das Raster endet bei 0,4 MW. Ohne Kappung kaufen die Blöcke Netzstrom für den Elektrokessel
(Blocksumme 23.040.630 €), r·0,4 MW = 50.896 € reicht nicht → [0,4; ∞) bindet mit 23,09 Mio. € (1,4 % unter den übrigen Intervallen).
Nötig r·c ≥ ≈ 0,38 Mio. € → c ≥ 3 MW. **Zusatzstufen 0,5/0,6/0,75/1,0/1,5/2,0/3,0 MW** (84 Blöcke) laufen ab Ende von Weg A (≈ 02:00)
auf Slot A (`slotA_c1_extracaps.sh`, gleicher Arbeitsordner, eigene Ergebnisdatei). Schätzung aus c1_pass1 (+24 k€ durch bessere
λ): alle Zusatzintervalle ≥ 23,417 Mio. €. Die sequentielle UB läuft auf Slot B an 0,4 MW.
Zwischenstand LB Weg B ohne [0,4; ∞): 23.418.637 € ([0,15; 0,2]); Weg A Schranke 23.430.000 € ist derzeit höher.

### Stand 2026-11-11 03:40 — erste C1-Breite

- **C1 Weg A (Ende 02:14, 12 h):** Schranke **23.430.285 €**, Inkumbent 32.232.742 € (Gap 27,3 %); Bilanz ok, B4 bestanden.
- **C1 Weg B, sequentielle UB bei 0,4 MW:** **23.450.729 €** (Jahresspitze 0,400 MW, E_start 124,3 MWh; 11 Monate optimal,
  Juni am Zeitlimit mit 0,17 %; 3,6 h). λ (€/MWh): Jan 39,6 · Feb–Apr 65,4 · Mai–Sep 25–31 · Okt 40,2 · Nov–Dez 65,4.
- **Beste Kombination (belegt):** LB aus Weg A, UB aus Weg B → Breite **20.444 € = 0,087 %** (Ziel 0,05 % nicht erreicht).
- Die UB bei 0,4 MW trägt r·0,4 = 50.896 € Leistungspreis; die bindende LB-Region ist 0,15–0,25 MW. Schätzung aus den Blocksummen:
  UB bei 0,2 MW ≈ 11 k€ niedriger → Breite ≈ 0,04 % (vermutet). Läuft: drei UB-Instanzen 0,15/0,2/0,25 MW parallel auf Slot A
  (`slotA_c1_ubcaps.sh`, je 4 Threads), Zusatzstufen-LB mit 1 Worker daneben; C2 (MM, Weg A) seit 03:21 auf Slot B (CPUs 16–31).

### Stand 2026-11-11 07:50 — C2 unzulässig: Speicher-Druckgrenze gegen Erzeugerdruck (MM)

- **C2 (MM Weg A, WP 1 MW + TES 14 MWh an j_12, S3)** endet 03:44 im Presolve mit „infeasible or unbounded“ (0 Simplex-Iterationen).
  Slot B steht seitdem leer.
- **IIS (belegt, `_launch/c2_iis.out`, 0,3 s):** genau 2 Zeilen —
  `producer_j_12_P_supply_floor` (P_supply[j_12] ≥ 6,38 bar, Sekundärerzeuger) und `tes_main_p_rating`
  (P_supply[j_12] ≤ p_max_bar 5,5 + 20·(1−build), build = 1 fest).
- **Ursache (belegt, Code + Konfiguration):** `Memmingen_P2_base.yaml` hat `tes_pressure_coupling: true` /
  `same_circuit_buffer` (Speicher hängt hydraulisch direkt im Netz). Seit 1be61ce (2026-10-06, V2f) ist p_max_bar = 5,5 bar
  (45-m-Säule, atmosphärischer Tank). Beide MM-Erzeugerknoten (j_9 fest, j_12 Untergrenze) liegen auf 6,38 bar → ein **gebauter**
  Speicher an einem MM-Erzeugerknoten ist strukturell unzulässig. `Stadtbach_topo.yaml` setzt `tes_pressure_coupling` nicht
  (Standard false) → in SB gibt es die Grenze nicht (sonst wäre C1 bei 16 bar ebenfalls unzulässig). **Asymmetrie SB/MM.**
- `storage_geometry.yaml` (V2b, „still valid“) begründet ausdrücklich das Gegenteil: der atmosphärische Speicher ist über
  Wärmeübertrager / eigenen Niederdruckkreis **hydraulisch entkoppelt** vom Netzdruck.
- **Reichweite (berechnet / vermutet):** v10 MM-S1-HK0 (Speicher an j_9 = S1) hat tes_main_build = 0 — mit der Grenze war build = 1
  dort gar nicht zulässig; ob 0 auch ökonomisch gewählt worden wäre, ist offen (vermutet: Ergebnis durch die Grenze erzwungen).
  Betrifft alle MM-Läufe seit 2026-10-06 mit Speicherstandort an j_9 oder j_12.
- **Keine Konfigurationsänderung ohne Autor.** Vorschlag: MM `tes_pressure_coupling: false` (Parität zu SB, entspricht der
  dokumentierten Entkopplung). Beim Neustart zusätzlich `CALION_NO_SOLFILES=1` (C2 lief mit SolFiles).

### Stand 2026-11-11 09:00 — Druckkopplung MM aus, Grädigkeit, Integritätsprüfung, untere Schranke C1

- **c4f50cc:** `Memmingen_P2_base.yaml` `tes_pressure_coupling: false` (Autor): Speicher über Übergabestation mit
  Plattenwärmeübertrager vom Netzdruck getrennt, gleich wie SB; Anbindungskosten in `storage_geometry.yaml` enthalten die Station.
- **Grädigkeit (geprüft, nicht geändert; belegt aus Code):** Das Modell rechnet **keine** Grädigkeit eines Wärmeübertragers ein,
  weder beim Laden noch beim Entladen, in beiden Netzen gleich (gemeinsamer Codepfad, `t_store_max_c` = 95 °C aus
  `storage_geometry.yaml`):
  - Speicher-ΔT = t_store_max_c − T_RL,ref (`scenario_runner.py:880`, v9 E2): MM 95 − 63,60 = 31,40 K; SB 95 − 61,53 = 33,47 K.
    Oben 95 °C, unten Netzrücklauf ohne Aufschlag.
  - **Abweichung bei Heißladung (S3, belegt aus den Logs):** der Heißlade-Zweig (`:1022-1024`) überschreibt das ΔT mit
    T_charge − `network.return_temp_c` (Konfigurationswert, nicht T_RL,ref): **SB 95 − 60,0 = 35,0 K** (C1: „HOT CHARGING … TES dT=35.0 K“,
    146 MWh → 4.340 m³), MM 95 − 63,6 = 31,4 K (fällt mit E2 zusammen). SB-S3-Speicher sind damit je m³ 4,6 % „größer“ als nach E2.
    Nicht geändert, Entscheidung beim Autor.
  - Heißladung: WP liefert direkt T_charge = min(T_VL,max; 95 °C) in den Speicher (`:986-1030`), COP_hot bei 95 °C ohne Aufschlag.
  - Entladen: Maske/Vorheizanteil α(t) = max(0, (T_VL − 95)/(95 − T_RL)) (`:927-931`), Speicher speist mit 95 °C ins Netz.
  - Für den Methodenteil (berechnet, nur zur Einordnung): eine Grädigkeit δ je Übertrager senkt das nutzbare ΔT um 2δ
    (Vorlauf 95 − δ, Rücklauf T_RL + δ); δ = 3 K → MM 25,4 K (−19 %), SB 27,5 K (−18 %; bei S3-Heißladung 29,0 K, −17 %) Energie je m³; zusätzlich mehr
    Stunden mit Vorheizbedarf (T_VL > 95 − δ).
- **Integritätsprüfung (5576f2f):** alle Weg-B-Blöcke trugen `FAILED_INTEGRITY.txt` — Fehlalarm: das Netz wurde aus der Lauf-ID
  abgeleitet („B9-…“ enthält kein „SB“ → MM erwartet). Jetzt aus `scenario_meta.json`; Nachfrage-Klassifikator logarithmisch
  (SB-Sommermonat ≈ 30 MW/h lag linear näher am MM-Jahresmittel). Neuprüfung: **704/704 ok**, inkl. Abgleich P_buy/P_sell gegen
  economics.csv; 448 Fehlmarker entfernt. Bilanz- und Kostenwerte waren nie betroffen.
- **C1 Weg B, untere Schranke beschleunigen:** Zusatzstufen-Lauf (0,6…3,0 MW, stand bei 0,6 MW Monat 5) gestoppt.
  - Regel des Autors mit der Stufe **ohne Kappung**: überspringe P_i, wenn r·P_i + Σ_k LB_k(∞) ≥ UB*. Σ_k LB_k(∞) = 23.040.630 €,
    UB* = 23.450.729 € → Schwelle P ≥ 3,223 MW. **Keine der Stufen 0,6–3,0 MW entfällt** (berechnet). Grund: ungekappt beziehen
    die Monatsblöcke bis 7,9–13,1 MW Strom (belegt, `final/cap_inf/*/dispatch_hourly.csv`), Σ_k LB_k(∞) liegt weit unter allen
    gekappten Summen.
  - Daher dieselbe Regel mit der **3-MW-Stufe** als Bezug (gültig: für jede Jahresspitze in [P_i; 3] gilt
    Kosten ≥ r·P_i + Σ_k LB_k(3)); [3; ∞) bleibt mit Σ_k LB_k(∞): r·3 + 23.040.630 = 23.422.350 €.
    3-MW-Stufe läuft (`slotA_c1_cap3.sh`, 12 Blöcke, CPUs 12–15); danach Liste der ausgelassenen Stufen, dann nur der Rest.
  - Bisher (belegt, Cache): Σ_k LB_k(0,5) = 23.379.062 € → Intervall [0,4; 0,5) = 23.429.958 €.
  - Einordnung: das kleinste Weg-B-Intervall ist 23.418.637 € ([0,15; 0,2)) < Weg-A-Schranke 23.430.285 €. Für die **kombinierte**
    C1-Breite (LB aus Weg A) ändern die Zusatzstufen nichts; sie dienen nur der eigenständigen Weg-B-Schranke für C3.
- **48-h-Vorprüfung C2 (belegt, `_launch/c2_test48.out`, Ausgabe `output/v12/_test48/`):** C2-Umgebung, 16.–17.01., `CALION_NO_SOLFILES=1`.
  Optimal (Gap 0,032 %, 183 s). Kein `Set parameter SolFiles`, kein Checkpoint-Ordner. Geschrieben: `full_solution_dump.json`
  (357 Variablen, tes_main_E 48 Werte, build = 1), `dispatch_hourly.csv` (48 Zeilen), `system_balance_hourly.json`,
  `nodes_state_hourly.parquet`, `pipe_state_hourly.parquet`, `validation.json`; Integritätsprüfung ok. Keine Zeile
  „TES pressure coupling“/„rating only“ im Build-Log → `tes_main_p_rating` wird nicht mehr erzeugt.
- **Bilanzskript `a1_balance_from_dump.py` (c388681):** zählte den WP-Heißladekanal `hp_*_Q_hot` nicht als Erzeugung, zog aber
  `Qc` ab → R = −Qc in jeder Ladestunde (48-h-Test: R_sum −0,530 MWh = Σ Q_hot; C1: −29.625 MWh). Korrigiert: beide R ≡ 0.
  Die bisher berichtete C1-Bilanz („ok“) stammt aus `validation.json` (modellintern, Q_hot korrekt) und bleibt gültig.
- **C2 Weg A neu gestartet** (`slotB_c2_relaunch.sh`, CPUs 16–31, 4 h, Design unverändert) → `c2_mm_v2.out`.
  Build-Log (belegt, `c2_mm_v2.out`): 0 Zeilen „TES pressure coupling“/„rating only“/`p_rating`, 0× `SolFiles`; Modell
  4.870.566 Zeilen gegen 4.879.326 im gescheiterten Lauf (−8.760 = eine `tes_main_p_rating`-Zeile je Stunde). Presolve
  durchlaufen (854.516 Zeilen), keine Unzulässigkeit. Die Erzeugerdrücke (j_9 = 6,38 bar fest, j_12 ≥ 6,38 bar) bleiben unverändert.
  Warmstart aus MM-S0-PIN0 (98,5 % gesetzt) lieferte keinen Inkumbenten („did not produce a new incumbent“), Lauf ohne Start.

### Stand 2026-11-11 10:40 — Weg A C1, Entscheidungsregel, Grädigkeit, Bilanz vereinheitlicht, Warmstart

**Weg A C1 (belegt, `c1_sb_wegA.out`, SB-HK0-WP8-T146-source, 16 Threads, MIPGap 0,0005):**
Rechenzeit 43.221 s (Zeitlimit 12 h erreicht, 13.097 Knoten). LB 23.430.285 €, UB (Inkumbent) 32.232.742 €,
**Breite 8.802.457 € = 27,3 %**.

| Zeit | Inkumbent [€] | Schranke [€] | Gap |
|---|---|---|---|
| 0:20 (Wurzel-LP fertig) | – | 23.424.290 | – |
| 0:30 | – | 23.424.000 | – |
| 1:00 | – | 23.430.000 | – |
| 2:00 | – | 23.430.000 | – |
| 2:54 (erster Inkumbent) | 772.550.000 | 23.430.000 | 97,0 % |
| 4:00 | 51.522.700 | 23.430.000 | 54,5 % |
| 6:00 | 47.234.000 | 23.430.000 | 50,4 % |
| 8:00 | 40.811.000 | 23.430.000 | 42,6 % |
| 10:00 | 32.880.710 | 23.430.000 | 28,7 % |
| 12:00 | 32.233.000 | 23.430.285 | 27,3 % |

Die Schranke steht nach ≈ 1 h und bewegt sich danach nicht mehr; Weg A findet in 12 h keine brauchbare zulässige Lösung
(Warmstart abgelehnt, siehe unten).

**Entscheidungsregel des Autors:** Weg A allein 27,3 % > 0,10 % → **STOPP, keine Kampagne.**
Zur Einordnung (belegt, nicht entschieden): LB aus Weg A + UB aus der sequentiellen Weg-B-Übergabe bei 0,25 MW
(23.441.675 €, `decomposition_ub0.25.json`) ergibt **11.390 € = 0,0486 %**. UB bei 0,2 MW: 23.466.394 € (schlechter),
bei 0,4 MW 23.450.729 €, bei 0,15 MW läuft noch. Ob diese kombinierte Breite als „Weg A“ zählt, entscheidet der Autor.

**Weg B kann Weg A nicht schlagen (berechnet):** Spitzenintervall [3; ∞): r·3 + Σ_k LB_k(ohne Kappung) =
381.720 + 23.040.630 = **23.422.350 €**. Die Weg-B-Schranke ist das Minimum über alle Intervalle, also ≤ 23.422.350 € und schon
≤ 23.418.637 € ([0,15; 0,2)). Eigenständige Weg-B-Breite damit mindestens UB* − 23.422.350 € = **28.379 €** mit UB* aus
0,4 MW (0,121 %), bzw. 19.325 € mit der besten UB* (0,25 MW, 0,082 %); mit dem kleinsten Intervall ≥ 23.038 € (0,098 %).
Ziel 0,05 % ≈ 11,7 k€ ist unerreichbar, und jede Weg-B-Schranke liegt unter der Weg-A-Schranke 23.430.285 €.
Die 3-MW-Stufe (5/12 Blöcke) wurde gestoppt; C3 entfällt.

**Strombezug ohne Kappung bis 13 MW (belegt, `final/cap_inf`, nur Plausibilität):** In der Spitzenstunde (Mai) laufen der
**vorhandene Elektrokessel P2H_EXISTING mit 9,9 MW** und die WP mit 2,8 MW Strom, Preis 9,02 €/MWh; KWK-Strom 0. Der Kessel läuft
im Mai in 153 von 744 h. Bei 0,4 MW Kappung läuft er nicht (P_ek = 0), die WP nur mit 1,65 MW auf KWK-Eigenstrom. Fällt der
Leistungspreis weg, kauft das Modell billigen Netzstrom für den bestehenden Elektrokessel — keine Standortlast.

**Grädigkeit (27ac444):** `tes_hx_approach_k: 3.0` in `storage_geometry.yaml`, beide Netze. ΔT_TES = t_store_max − T_RL,ref − 2δ für
normale und Heißladung (behebt 35,0 K gegenüber 33,47 K); Entladetemperatur ins Netz = T_oben − δ für die Direktentlade-Prüfung und den
Vorheizanteil α(t). Test mit `CALION_PRECOMPUTE_ONLY=1` (neu, nur Vorberechnung, kein Modell):

| Netz | HK | Ort | Heißladung | T_RL,ref [°C] | ΔT_TES neu [K] | ΔT ohne δ [K] | direktes Entladen gesperrt [h] |
|---|---|---|---|---|---|---|---|
| SB | HK0 | S1 | nein | 61.53 | 27.47 | 33.47 | 8347 |
| SB | HK0 | S3 | ja | 61.53 | 27.47 | 33.47 | 8347 |
| SB | HK1 | S1 | nein | 50.00 | 39.00 | 45.00 | 1116 |
| SB | HK1 | S3 | ja | 50.00 | 39.00 | 45.00 | 1116 |
| SB | HK2 | S1 | nein | 45.00 | 44.00 | 50.00 | 42 |
| SB | HK2 | S3 | ja | 45.00 | 44.00 | 50.00 | 42 |
| MM | HK0 | S1 | nein | 63.60 | 25.40 | 31.40 | 414 |
| MM | HK0 | S3 | ja | 63.60 | 25.40 | 31.40 | 414 |
| MM | HK1 | S1 | nein | 55.00 | 34.00 | 40.00 | 27 |
| MM | HK1 | S3 | ja | 55.00 | 34.00 | 40.00 | 27 |
| MM | HK2 | S1 | nein | 51.00 | 38.00 | 44.00 | 0 |
| MM | HK2 | S3 | ja | 51.00 | 38.00 | 44.00 | 0 |

SB HK0 = 27,47 K wie erwartet; S1 (normal) und S3 (heiß) gleich. Vorher gesperrte Stunden (δ = 0): SB HK0 4.976, MM HK0 84
(C1-/C2-Logs). **Folge:** in SB HK0 darf der Speicher in 95 % der Stunden nicht mehr direkt entladen, nur vorwärmen (T_VL liegt in
≈ 3.370 h zwischen 92 und 95 °C). Das wird den SB-Speicherwert deutlich senken (vermutet). Die WP lädt weiter mit T_charge = 95 °C
(COP_hot unverändert, geschlossene Ladeleitung WP→Speicher). C0 bleibt gültig (kein Speicher); C1 und C2 sind Tests, Stufe 1 rechnet alle
Speicherpunkte mit dem neuen Code.

**Bilanzprüfung vereinheitlicht (5558b2f):** `balance_check.balance_spec` zerlegt die beim Modellaufbau registrierten Knotenterme
(Wärme-Aus: Erzeuger und Entladen; Wärme-Ein: Laden; Dump; Rohrverluste; Knotenlast und Schlupf) automatisch in Variablen × Koeffizient
und schreibt sie je Lauf als `balance_terms.json`. `compute_R` rechnet R(t) daraus — aus dem Modell (validation.json) und aus dem Dump
(Teil-A-Skript, jetzt nur Hülle) mit derselben Funktion. Test (belegt):
- MM-48 h (C2-Design, neuer Code): Modell gegen Dump max |ΔR| = 0,0; Nachfrage aus dispatch_hourly statt Spec: 9·10⁻¹⁶.
- SB-48 h (C1-Design): max |ΔR| = 0,0.
- C1 ganzes Jahr (Spec aus dem 48-h-Bau desselben Designs, Variablennamen horizontunabhängig): gegen die damalige Modell-Reihe
  max |ΔR| = 3·10⁻¹⁴, keine fehlenden Variablen.
- A1 neu für v10: **C1 (SB-REF-HK0) R_sum −93.649 MWh, 4.900 h < −0,05 MW; C2 (SB-S1-HK0) −101.071 MWh, 4.779 h** — gleich wie bisher
  (−93,6 / −101,1 GWh/a; 4.900 / 4.779 Rückfluss-h). Phantomwärme bestätigt.
- Die Speicherladung bei Heißladung läuft nicht über den Knoten (Qc = Q_hot direkt), daher stehen weder Qc noch Q_hot in den
  Knotentermen — konsistent, ohne Sonderregel.

**Warmstart:** Grund der Ablehnung in C2 (berechnet aus den Nebenbedingungen, nicht per IIS): PIN0 setzt `hp_main_on = 0` in allen
8.760 h (auch `hp_main_Q`, `Q_wrg` = 0). Bei Heißladung gilt Qc = Q_hot ≤ cap·on → der Speicher kann nie geladen werden, verliert aber
stündlich Wärme; mit E ≥ E_min und zyklischem Rand ist der fest gesetzte Teil unzulässig. Gurobi brach die Ergänzung nach 3,8 s ab.
Neu (f7f24ca): **design-abhängige Teil-Startlösung** — alle Variablen einer Anlage, deren Größe im Startlauf 0 ist (*_build, *_cap_mw,
*_V_m3, *_cap_power), bleiben ungesetzt (PIN0: hp_main/tes_main bzw. hp_sb/tes_sb; Bestandsanlagen behalten ihre Werte).
Abschaltbar mit `CALION_SEED_DESIGN_AWARE=0`. Test auf dem C1-Design über das ganze Jahr läuft (`seedtest_c1.sh`, CPUs 0–7, 30 min).

**Laufend:** C2 (MM Weg A, alter Code, Laufzeittest) Gap 5,6 % nach 1 h; UB 0,15 MW (10/12); Warmstart-Test.

### Stand 2026-11-11 11:00 — Weg-B-UB komplett, Teil-Startlösung noch nicht angenommen

- **Sequentielle Weg-B-UB (belegt):** 0,15 MW 24.424.568 € · 0,2 MW 23.466.394 € · **0,25 MW 23.441.675 €** · 0,4 MW 23.450.729 €.
  Beste UB* = 23.441.675 € → kombinierte Breite gegen Weg-A-LB 11.390 € = 0,0486 % (unverändert).
- **Teil-Startlösung (f7f24ca), C1-Design, ganzes Jahr, neuer Code (`seedtest_c1.out`):** hp_sb/tes_sb automatisch ausgelassen (13
  Variablenkomponenten), 98,3 % gesetzt — Gurobi: **„User MIP start did not produce a new incumbent solution“** nach 6,5 s.
  Meine Erklärung (WP-Binärvariablen = 0) war damit **unvollständig**.
- **Gegenprobe 48 h (1.–2.01., Stundenindex deckt sich mit dem Startlauf):** alle 6.576 PIN0-Binärvariablen fixiert (WP/Speicher frei)
  → zulässig, optimal in 18 s. Der fest gesetzte Teil ist mit dem Design verträglich (48 h).
- Vermutet: Gurobi bricht die Ergänzung (122.646 offene Einträge, darunter 8.760 WP-Binärvariablen) am internen Knotenbudget ab.
  Neu `CALION_START_NODE_LIMIT` → `StartNodeLimit` (1cb0ece). Kette `seedtest2_chain.sh`: (1) Teil-Start mit StartNodeLimit 20.000;
  (2) nur falls abgelehnt: ganzes Jahr mit fixierten PIN0-Binärvariablen — zeigt, ob eine Ergänzung überhaupt existiert.
- Die 3-MW-Stufe ist gestoppt, Weg B beendet (alle UB-Läufe fertig).

### Stand 2026-11-11 13:50 — Warmstart gelöst (zweistufig), C2 fertig

- **Teil-Start mit StartNodeLimit 20.000** (`seedtest2_snl.out`): wieder abgelehnt, 6,0 s, **gleiche 4,39 Arbeitseinheiten** wie ohne
  → das Knotenbudget ist nicht der Grund. Die Startergänzung von Gurobi scheitert, obwohl eine Ergänzung existiert (nächster Punkt);
  warum, ist offen (vermutet: Abbruch in der Vorverarbeitung des Ergänzungs-Teil-MIP).
- **Ganzjahreslauf mit allen 1.200.120 PIN0-Binärvariablen fixiert** (WP/Speicher frei, neuer Code, `seedtest2_fixbin.out`):
  zulässig, **24.595.026 € in ≈ 10 min** (Gap 0,03 %). Eine designverträgliche Vervollständigung existiert.
- **Zweistufiger Start** (`seedtest3_twostage.out`): Stufe 1 = dieser Lauf, Stufe 2 = echter C1-Lauf mit dessen Dump als vollständiger
  Start → **„Loaded user MIP start with objective 2.4595e+07“** (belegt). Gegenüber Weg A ohne Start (erster Inkumbent nach 2,9 h,
  772 Mio. €) liegt damit ab Sekunde 0 eine Lösung 4,3 % über der Wurzelschranke (23,534 Mio. €, neuer Code) vor.
  Vorschlag für die Kampagne: je Speicherpunkt Stufe 1 (PIN0-Binärvariablen fixiert, ≈ 10 min, WP/Speicher frei) → Stufe 2 mit
  vollständigem Start. Die design-abhängige Auslassung (f7f24ca) bleibt Voraussetzung für Stufe 1.
- **C2 fertig (MM Weg A, alter Code: ohne Grädigkeit, Startwert abgelehnt):** 15.246 s; UB 577.390 €, LB 576.302 €, **Breite 1.087 € =
  0,188 %**. Verlauf: Schranke ab 15 min 576,28 k€; erster Inkumbent ≈ 1 h 610.489 € (5,6 %); 2,9 h 577.576 € (0,22 %); 4 h 577.390 €.
  Bilanz ok (R ≡ 0, Modell- und Dump-Weg), Integrität ok. Nach der Regel des Autors ebenfalls > 0,10 %.

## Stand 2026-11-11 21:45 — Zweistufiger Start, Ergebnis nach 30 min (seedtest3)

Lauf: SB-HK0-WP8-T146 (C1-Design), **neuer Code** (Grädigkeit 3 K, ΔT 27,47 K), 8 Threads, TimeLimit 1800 s, Start = Lösung der Fixbin-Stufe (24.595.026 €). Log: `output/v12/_launch/seedtest3_twostage.out`. (belegt)

| Zeit | Ereignis |
|---|---|
| 13:46 | „Loaded user MIP start with objective 2.4595e+07“ |
| 14:03 | Wurzelrelaxation fertig (Barrier 991 s): 23.534.235 € |
| 14:09 | Erster Knoten: Gap 4,31 % |
| 14:16 | Time limit, 1 Knoten exploriert, Schnittrunden hoben LB auf 23.541.923 € |

Ergebnis: UB 24.595.021 €, LB 23.541.923 €, **Gap 4,28 %**. In 30 min keine bessere Lösung als der Start; die Zeit ging fast vollständig in die Wurzel (Barrier + Schnitte). (belegt)

Bewertung: Der zweistufige Start ersetzt die 2,9 h bis zur ersten Lösung von Weg A, schließt den Gap in 30 min aber nicht. Ob er bei 12 h unter 0,10 % kommt, ist offen. Der Abstand Start–Wurzelschranke (1,05 M€) liegt deutlich über der Zielbreite von ~23 k€, d. h. die PIN0-Fahrweise ist für das C1-Design nicht nahe optimal. (berechnet / vermutet)

## Stand 2026-11-12 — D0 neu (Weg AB), Prüfung der Grädigkeit

### D0 neu: Weg AB (Vorgabe Autor 2026-11-12)

Obere Schranke = Monatsfolge (eine Spitzenkappung, 7 Tage Vorausschau, zyklischer Füllstand: Ende Dezember = Start Januar), zusammengesetzt als vollständige Startlösung des Ganzjahresmodells; untere Schranke = Gurobi-Schranke des Ganzjahresmodells. Beides läuft in einem Skript (`scripts/paper_2/v12/weg_ab.py`), also mit demselben Commit und derselben Config. Zielbreite 0,05 %, zulässig bis 0,10 %.

Die unteren Schranken von Weg B (alle Kappungsstufen, Wasserwerte) und der Vergleich C3 entfallen. Begründung (berechnet, Zahlen aus `output/v12/_b9/c1v2`): Das Spitzenintervall [3 MW, ∞) hat LB = r·3 + Σ LB_k(ohne Kappung) = 381.720 + 23.040.630 = 23.422.350 €. Jede Kappungsstufe unter 3 MW liefert eine untere Schranke ≥ min über alle Intervalle; die kleinste Intervall-LB ist 23.418.637 €. Gegen die beste obere Schranke von Weg B (0,25 MW: 23.441.675 €) bleiben ≥ 19.325 €, gegen die UB bei 0,4 MW (23.450.729 €) ≥ 28.379 €. Weg B kann die Breite also nicht unter ≈ 20–28 k€ (≈ 0,08–0,12 %) drücken, egal wie fein das Kappungsraster ist. Die Schranke des Ganzjahresmodells umgeht diese Lücke, weil sie die Kopplung über die Jahresspitze exakt enthält.

Umsetzung (Commit 4ff164c):
- Fenster Monat k = [Monatsbeginn, Monatsende + 7 d]; Dezember ohne Vorausschau (schließt das Jahr).
- Januar: Füllstand zyklisch über sein Fenster (E0 frei, E[Ende] = E0) → E_ref := E0. Monat k > 1: E0 = E der letzten Stunde von Monat k−1 (aus Block k−1), E[Fensterende] = E_ref. Damit beginnt und endet das zusammengesetzte Jahr bei E_ref.
- Jeder Block: P_buy ≤ Kappung, Leistungspreis im Block aus; zusammengesetzt wird `P_buy_peak` = tatsächliche Jahresspitze.
- Bezugstemperaturen der Blöcke (T_RL,ref, mittlerer Vorlauf für die Knoten-Offsets) aus einem Ganzjahres-Precompute in voller Gleitkommagenauigkeit (vorher 6 Nachkommastellen).
- Neu `CALION_SEED_CHECK`: Das Ganzjahresmodell wertet vor dem Solve die Zielfunktion am eingesetzten Punkt aus und listet jede verletzte Bedingung (je Komponente gezählt). So ist die Abweichung „Gurobi-Startwert minus Bewertung“ direkt ablesbar, und bei Ablehnung ist die verletzte Bedingung benannt.
- Vorab geprüft (belegt, Build-Logs C1/C2): alle Rohre τ = 0 (keine Transportverzögerung wirksam), keine Rampen, keine Mindestlauf-/Stillstandszeiten; die einzige zeitliche Kopplung über die Monatsgrenze ist der Speicherfüllstand. Zusammensetzen an den alten Monatsblöcken (0,25 MW) getestet: 629 Variablenkomponenten, alle Längen 8760 bzw. 35040, Variablenmenge identisch mit dem Ganzjahresdump.

Tests gestartet 2026-11-12 08:37, Commit 4ff164c:
- C1 (SB, Slot B, CPUs 16–31, 16 Threads): Kappung 0,25 MW (beste der alten oberen Schranken 0,15/0,2/0,25 MW). Log `output/v12/_launch/wegab_c1_slotB.log`, Ergebnis `output/v12/_wegab/c1/weg_ab.json`.
- C2 (MM, Slot A, CPUs 0–15, 16 Threads): für MM gibt es keine alten oberen Schranken mit Kappung. Gewählt 0,0754 MW = Jahresspitze der C2-Weg-A-Lösung (0,07535 MW, 0,188 % über ihrer Schranke), aufgerundet. Log `output/v12/_launch/wegab_c2_slotA.log`.

### Prüfung der Grädigkeit (nur gelesen, kein Doppelabzug)

Vorlauf-Histogramm (Anlagenvorlauf T_VL(t), 8760 h, aus `CALION_PRECOMPUTE_ONLY`, `output/v12/_tvl_hist/*.out`), belegt:

| Bin [°C] | SB-HK0 | SB-HK2 | MM-HK0 | MM-HK2 |
|---|---|---|---|---|
| < 88 | 1 | 8.598 | 7.239 | 8.760 |
| 88–89 | 1 | 42 | 267 | 0 |
| 89–90 | 10 | 27 | 318 | 0 |
| 90–91 | 24 | 42 | 309 | 0 |
| 91–92 | 276 | 9 | 213 | 0 |
| 92–93 | 894 | 6 | 210 | 0 |
| 93–94 | 1.031 | 9 | 69 | 0 |
| 94–95 | 1.315 | 9 | 51 | 0 |
| 95–96 | 849 | 15 | 36 | 0 |
| 96–97 | 249 | 3 | 12 | 0 |
| 97–98 | 192 | 0 | 12 | 0 |
| 98–99 | 169 | 0 | 18 | 0 |
| 99–100 | 224 | 0 | 6 | 0 |
| ≥ 100 | 3.525 | 0 | 0 | 0 |
| Min / Max | 87,4 / 124,4 | 60,0 / 96,4 | 78,6 / 99,4 | 66,0 / 85,9 |
| **Stunden ≤ 92 °C** | **413** | 8.718 | 8.346 | 8.760 |
| **Stunden ≤ 95 °C** | **3.784** | 8.742 | 8.676 | 8.760 |
| Stunden mit α > 0 (δ = 3 K) | 8.347 | 42 | 414 | 0 |
| mittleres α, wo > 0 | 0,255 | 0,052 | 0,062 | — |

Die Stundenzahl mit α > 0 ist genau 8760 − (Stunden ≤ 92 °C) in allen vier Fällen (belegt). Die Kante (T_VL ≤ 92 °C) ist also dieselbe, die das Histogramm zeigt, kein zweiter Abzug.

δ im Code, Datei und Zeile (belegt, `scripts/paper_2/scenario_runner.py`, Stand 4ff164c):
- Z. 882: `_hx_dk = tes_hx_approach_k` (3,0 aus `storage_geometry.yaml`), einmal gelesen.
- Z. 885: ΔT_TES = t_store_max − T_RL,ref − 2·δ (nach Vorgabe; Laden und Entladen je eine Übertragerstufe).
- Z. 904: `_t_deliv = t_store_max − δ` — die einzige Stelle, an der δ von der Liefertemperatur abgezogen wird.
- Z. 906 (Sperrmaske): `1 if T_VL ≤ _t_deliv` — nutzt `_t_deliv`, kein weiterer Abzug.
- Z. 934 (Vorheizanteil): `α = max(0, (T_VL − _t_deliv)/(_t_deliv − T_RL))` — nutzt `_t_deliv`, kein weiterer Abzug.
- Z. 1035–1036 (Heißladen S3): ΔT = T_charge − T_RL,ref − 2·δ mit T_charge = min(T_VL,max, 95 °C) (Z. 1001/1007); δ geht nur hier ein, nicht in Maske und α.
- Verbraucher: `calion/models/component_assembler.py:702-704` nimmt α unverändert (`Σ topping[t] ≥ α[t]·Qd[t]`), `calion/models/blocks/geometric_storage.py:643` nimmt die Maske unverändert. In `calion/` kommt `tes_hx_approach_k` nicht vor (grep, belegt).

Gilt für alle vier Fälle gleich (eine Codestelle, je Netz nur t_store_max = 95 °C und T_VL/T_RL verschieden). Kein Doppelabzug, keine Korrektur.

**Korrektur meiner Meldung vom 11.11.:** „In SB-HK0 direktes Entladen in 95 % der Stunden gesperrt“ stimmt so nicht. Standard ist `discharge_mode = preheat` (Z. 928); die binäre Maske wird dann nicht angewandt. In 8.347 h darf der Speicher entladen, muss aber im Mittel 25,5 % der entladenen Wärme durch Nachheizung am selben Knoten ergänzen lassen (ohne δ: 4.976 h, Nachheizanteil kleiner). Das senkt den Speicherwert in SB-HK0 (vermutet), sperrt ihn aber nicht.

Nebenbefund (vermutet, nicht geändert): Beim Heißladen rechnet die WP ihren COP mit 95 °C Senkentemperatur. Liegt der Speicher hinter einem Übertrager mit δ = 3 K, müsste die WP auf 98 °C liefern, damit oben 95 °C ankommen. Der COP ist dadurch leicht zu günstig. Nicht Teil der Prüfung, nur zur Entscheidung.

### Stand 2026-11-12 14:00 — Weg AB, zwei Korrekturen während der Tests, Zwischenstand C1/C2

**Korrektur 1 (Commit bc3cb29): Monatsblöcke von MM brauchen die Durchfluss-Obergrenzen des Ganzjahres.**
- C2 v1 (Commit 4ff164c): zusammengesetzter Start mit **230.605 verletzten Bedingungen** (SEED-CHECK, belegt). Alle stammen aus den Lateral-PWL-Familien `J_*_lateral_flow_link`, `J_*_lateral_dp_extra_def` und `J_*_P_pump_lateral_def`; die größte Verletzung beträgt 27,4 kg/s an J_13.
- Ursache (belegt, `calion/models/blocks/thermal_node.py` ≈ Z. 364/432): Die Verbraucher-Durchflussgrenze `_mdot_ub = 1,5 · q_peak(Horizont)/(c_p·ΔT_min)` setzt die Stützstellen der Lateral-PWL. Sie hängt von der Spitzenlast **des Rechenhorizonts** ab. Im Januarblock ist sie für J_10 und J_11 gleich 0 kg/s (Ganzjahr: 28,1 bzw. 32,3 kg/s). Die Blöcke rechnen also mit anderen Stützstellen als das Ganzjahresmodell. SB ist nicht betroffen (keine Laterals).
- Korrektur: Ein Ganzjahres-Build ohne Solve (`CALION_BUILD_ONLY`) exportiert die Grenzen je Knoten (`CALION_MDOT_UB_EXPORT`). Die Blöcke übernehmen sie (`CALION_MDOT_UB_REF`, Log-Zeile „[v12 AB] … (full-year, CALION_MDOT_UB_REF)“).
- C2 v2 (bc3cb29): **0 verletzte Bedingungen**.
- C2 v1 ist nach `output/v12/_wegab/c2_v1_lateral_mismatch/` verschoben (nicht gelöscht).

**Korrektur 2 (Commit 74667bc): Monatsblöcke mit MIPFocus = 1 statt 3.**
- C1, Mai-Block mit MIPFocus = 3 (Schrankenfokus): nach 1 h Inkumbent 2.196.743 € gegen Schranke 812.632 € (63 %). Für eine obere Schranke ist das unbrauchbar.
- Derselbe Block mit MIPFocus = 1: **814.630 €, Breite 0,26 %** (Zeitlimit 1 h; Wurzel-LP 811.546 €).
- Ausgeführte Monate von C1 bei MIPFocus 3 (wiederverwendet): Januar bis März optimal, April Zeitlimit mit 0,07 %.
- Alle zwölf C2-Blöcke liefen noch mit MIPFocus 3. Sie sind trotzdem optimal (≤ 1·10⁻⁴), je 4–6 min Solve.
- C1-Mai/Juni-Blöcke mit MIPFocus 3 sind nach `output/v12/_wegab/c1_superseded_mipfocus3/` verschoben.

**C2 (MM, Slot A), Ergebnisse a) und b) (belegt, `output/v12/_wegab/c2/`):**
- a) Monatsfolge: zwölf Blöcke optimal mit Gap ≤ 1·10⁻⁴ (Summe Gap × Blockziel ≈ 46 €, berechnet).
  - Kappung 0,0754 MW, erreichte Jahresspitze **0,0754 MW**.
  - E_ref = E_Dez,Ende = 1,7994 MWh (zyklisch geschlossen).
  - Bewertung am zusammengesetzten Punkt im Ganzjahresmodell: **586.892,5531 €, 0 verletzte Bedingungen**.
- b) Gurobi: „Loaded user MIP start with objective 586893“, also **Start unverändert angenommen** (keine Reparatur). Abweichung zur Bewertung unter 0,5 € (Gurobi rundet die Anzeige auf 1 €).
- Breite über die Zeit:

  | t (s) | Schranke (€) | Breite |
  |---|---|---|
  | 456 (Wurzel-LP) | 585.503 | 0,24 % |
  | 636 | 585.721 | 0,20 % |
  | 951 (Verzweigung beginnt) | 585.723 | 0,20 % |
  | 3.434 | 585.741 | 0,20 % |

  Der Inkumbent ist bisher der Start. Eingestellt sind MIPFocus 3 und Heuristics 0,1 (der Lauf sucht kaum eigene Lösungen). Ende ≈ 16:36.
- c) Rechenzeit:

  | Teil | Zeit |
  |---|---|
  | Bezugstemperaturen | 194 s |
  | Ganzjahres-Build für die Durchflussgrenzen | 499 s |
  | Monatsfolge (Solve 3.422 s, Rest Build/Export) | 5.830 s |
  | Ganzjahr bis Wurzel-LP | ≈ 7,5 min (Presolve 38 s, Barrier 362 s) |
  | Ganzjahr bis Wurzelende | ≈ 16 min |

**C1 (SB, Slot B), Zwischenstand:** Neustart 12:32 mit MIPFocus 1. Januar bis April sind wiederverwendet. Mai ist fertig (Zeitlimit, 0,26 %), seitdem läuft Juni. SB-Blöcke brauchen je ≈ 1 h (Zeitlimit) statt 7–10 min bei MM. Monatsfolge fertig ≈ 20–21 h, Ganzjahr danach 4 h.

### HK2-Herleitung, beide Netze (Pflicht vor Stufe 1)

**Formel** (belegt, `calion/utils/heizkurve.py:57-61`, Parameter `configs/paper_2/scenarios.yaml:29-73`):

T_VL(t) = clip( T_min + k·(T_max − T_min)·(15 − T_aus(t))/(15 − (−12)), T_min, T_max )

Danach gilt die Untergrenze T_VL ≥ max(T_min, T_RL + 10 K) (`scenario_runner.py:597-600`; bei HK2 nicht bindend). Der Rücklauf ist je Stufe konstant: `T_RL_c` (`scenario_runner.py:576-578`), als Reihe verteilt in Z. 697. Für HK2 gibt es keine gemessene Reihe.

| | SB-HK2 | MM-HK2 | zum Vergleich SB-HK0 | MM-HK0 |
|---|---|---|---|---|
| k / T_min / T_max (Konfig) | 0,6 / 60 / 122 °C | 0,6 / 66 / 100 °C | Messreihe 2025 | 1,0 / 74→78,6 / 100 °C |
| T_VL Min / Mittel / Max | 60,0 / 70,2 / 96,4 °C | 66,0 / 71,6 / 85,9 °C | 87,4 / 99,9 / 124,4 °C | 78,6 / 82,6 / 99,4 °C |
| T_RL Min / Mittel / Max | 45 / 45 / 45 °C | 51 / 51 / 51 °C | gemessen, Mittel 61,5 °C | 63,6 (konstant) |
| Speicher-ΔT = 95 − T_RL,ref − 2δ | 44,0 K | 38,0 K | 27,47 K | 25,40 K |
| Stunden mit α > 0 | 42 | 0 | 8.347 | 414 |
| COP Netz (Mittel) / COP Heißladen 95 °C | 3,76 / 3,01 | 3,87 / 3,14 | 2,92 / 3,01 | 3,48 / 3,14 |

**Eine Reihe für alle Verbraucher** (belegt):
- **Netzphysik:** `scenario_runner.py:704-710` schreibt T_VL_ts/T_RL_ts als `supply_temp_dict`/`return_temp_dict`. `thermal_node.py:200-202/214-216` und `pipe_pair.py:349-356` lesen sie.
- **COP:** `scenario_runner.py:977-989` ruft `precompute_cop(T_VL_ts=T_VL_ts, …)` auf und injiziert die Reihe als `cop_series_override` (Z. 1696). Das Modell nimmt sie: Log „[ASSEMBLE] hp_sb/hp_main: using scenario-injected COP series“ in den Builds ohne Solve SB-S3-HK2 und MM-S3-HK2 (`output/v12/_hk2_buildcheck/*.out`, 2026-11-12 13:43/13:53). Der zweite Pfad `component_assembler._compute_heating_curve_sink_temps` (eigene Heizkurve 20/−10 °C ohne k) ist **nicht** aktiv: Es gibt keine WP aus der `heat_pumps`-Liste.
- **Maske / Vorheizanteil:** α(t) aus T_VL_ts und T_RL_ts (`scenario_runner.py:931-936`).
- **Speicher-ΔT:** T_RL,ref = Jahresmittel von T_RL_ts (Z. 746-750), ΔT in Z. 885.

**Hinweise (berechnet aus Log, nicht geändert):**
- Unter HK2 meldet das Modell „CONSUMER TEMP VIOLATION“, und zwar gemessen an der Mindesttemperatur der heutigen Übergabestationen: SB T_VL < 70 °C in 4.638 h, MM < 73,6 °C in 5.763 h. Das ist die Annahme von HK2 (alle Stationen umgebaut), kein Fehler. Im Paper muss sie aber ausdrücklich genannt werden.
- Heißladen lädt auch unter HK2 auf 95 °C (`min(T_max, 95)`, T_max aus der Konfig: 122/100 °C). Die WP zahlt dafür einen COP von 3,01 statt 3,76 (SB). Dafür bekommt der Speicher 44 K statt 25 K Spreizung. Das ist so modelliert; ein Laden auf niedrigerer Temperatur ist nicht vorgesehen.

### Stand 2026-11-12 16:45 — C2 Weg AB fertig: 0,173 % → D0 nicht erfüllt, STOPP

**C2 (MM-HK0, WP 1 MW, TES 14 MWh an j_12), belegt (`output/v12/_wegab/c2/weg_ab.json`, `year.out`):**
- **Start:** Gurobi meldet „Loaded user MIP start with objective 586893“. Die Bewertung aus a) ergab 586.892,553 €, Abweichung **+0,45 €** (< 1 €). Der Start wurde vollständig angenommen, nicht repariert. Die Bedingungsprüfung ergab 0 Verletzungen.
- **R(t) der Startlösung:** `ok`.
  - min R = −1,7·10⁻¹⁰ MW, max |R| = 2,9·10⁻⁸ MW, Σ|R| = 1,0·10⁻⁹ % der Nachfrage.
  - 0 Stunden unter −0,05 MW.
- **Ergebnis nach 4 h:** obere Schranke 586.788,65 €, untere Schranke 585.771,66 €, **Breite 1.017 € = 0,173 %**. Ziel 0,05 %, zulässig 0,10 %: **nicht erreicht**.
- **Breite über die Zeit:**

  | t | Inkumbent (€) | Schranke (€) | Breite |
  |---|---|---|---|
  | 7,6 min (Wurzel-LP) | 586.893 (Start) | 585.503 | 0,24 % |
  | 31 min | 586.893 | 585.740 | 0,20 % |
  | 1,1 h | 586.893 | 585.741 | 0,20 % |
  | 1,3 h | 586.815 | 585.756 | 0,18 % |
  | 2,0 h | 586.791 | 585.768 | 0,17 % |
  | 3,9 h | 586.789 | 585.771 | 0,17 % |
  | 4,0 h | 586.789 | 585.772 | 0,173 % |

  - In den letzten 2 h stieg die Schranke um 4 €, der Inkumbent fiel um 2 €.
  - Der Start lag nur 104 € über dem Endinkumbenten. Die Monatsfolge ist also gut; die Lücke ist zu ≥ 90 % die Differenz zwischen Inkumbent und Schranke, die Gurobi in 4 h nicht schließt.
  - Weg A (alter Code, 11.11.) blieb ebenso bei 0,188 % stehen (berechnet).
  - Ob die Schranke schwach ist oder das Optimum näher an der oberen Schranke liegt, ist nicht unterschieden (vermutet: Schranke; Wurzel-Gap 0,24 % bei ≈ 3.600 ganzzahlig unzulässigen Variablen).
- **Rechenzeit c):**

  | Teil | Zeit |
  |---|---|
  | Bezugstemperaturen | 194 s |
  | Build für Durchflussgrenzen | 499 s |
  | Monatsfolge (Solve 3.422 s) | 5.830 s |
  | Ganzjahr: Build + Startprüfung | ≈ 990 s |
  | Ganzjahr: Presolve | 38 s |
  | Ganzjahr: Wurzel-LP (Barrier 362 s) | 395 s |
  | Ganzjahr: Wurzelschnitte | 495 s |
  | Ganzjahr: Verzweigung (Zeitlimit) | 13.450 s |
  | **je MM-Punkt** | **≈ 6,2 h** |

- Parser-Korrektur in `weg_ab.py` (dieser Commit): Die Startzeile wurde nicht gelesen, weil der PARTIAL-Hinweis dieselbe Phrase zitiert. Neu wird `year_final` (Schranken aus Gurobis Schlusszeile) ausgegeben. Die C2-Werte sind nachträglich eingetragen (`_note` in der JSON).

**Schätzung Stufe 1 bei 2 Slots (berechnet, Annahmen vermutet):**

| Punkte | Zeit je Punkt | Summe |
|---|---|---|
| 12 MM | 6,2 h | 74 h |
| 8 SB mit Speicher | ≈ 15,5 h (12 Monate à 0,5–1 h Zeitlimit, gemessen C1 Monate 1–6: 27, 27, 29, 62, 63, 62 min; + 4 h Ganzjahr + 0,5 h Build) | 124 h |
| 4 SB ohne Speicher | ≈ 8 h (vermutet: Monate unabhängig, kürzer) | 32 h |
| **gesamt** | | **≈ 230 h / 2 = 4,8 Tage** |

Das liegt über 4 Tagen. Dazu kommt: Mit Ganzjahres-Zeitlimit 4 h und der in C2 gemessenen Konvergenz ist ≤ 0,10 % für MM nicht zu erwarten.

**D0-Prüfung:**

| Bedingung | Stand |
|---|---|
| C2 ≤ 0,10 % | **nein (0,173 %)** |
| C1 ≤ 0,10 % | offen (Ganzjahr startet ≈ 21 h) |
| R(t) Start C2 | ok |
| Grädigkeit | belegt (kein Doppelabzug) |
| HK2-Herleitung | belegt |
| Laufzeit ≤ 4 Tage | **nein (≈ 4,8 Tage)** |

→ **STOPP, Stufe 1 startet nicht.** C1 läuft als Test zu Ende (Ergebnis ≈ 1 Uhr), Slot A ist frei.

**Weg-B-Begründung (Auftrag):**
- Das Spitzenintervall ab 3 MW hat die untere Schranke 23.422.350 € (381.720 + 23.040.630), das kleinste Intervall 23.418.637 €.
- Gegen die beste obere Schranke von Weg B ergibt sich eine Breite von mindestens 19,3 k€ (0,25 MW, 23.441.675 €) bzw. ≈ 28,4 k€ (0,4 MW, 23.450.729 €).
- Weg B kann die Breite also strukturell nicht unter ≈ 28 k€ drücken. Deshalb entfallen alle Stufen der unteren Schranke von Weg B und der Vergleich C3 (siehe Abschnitt D0 neu).

**Vorschläge zur Entscheidung (nicht umgesetzt):**
1. **Schranke für MM:** Grenze für MM auf 0,20 % (absolut ≈ 1,2 k€) setzen. Schranken lockern darf nur Lukas. Maßgeblich wäre, ob 1 k€ gegen den erwarteten Speicherwert in MM klein ist.
2. **Längeres Ganzjahres-Zeitlimit:** bringt nach dem Verlauf wenig (≈ 2 €/h auf die Schranke).
3. **Diagnose an C2 auf dem freien Slot A** (≈ 4–6 h): welche Seite trägt die Lücke? Möglich wären z. B. derselbe Punkt mit MIPFocus 2 oder ein Lauf ohne Speicher (WP 1, TES 0). Liegt die Breite auch ohne Speicher bei ≈ 0,17 %, stammt sie aus dem Netz- und Erzeugermodell, nicht aus dem Speicher; dann hebt sie sich in der Speicherwert-Differenz teilweise auf (vermutet).

## Toleranzen festgeschrieben (Vorgabe Autor 2026-11-12, vor jedem Speicherergebnis der Kampagne aus MM)

| Netz | Verfahren | Toleranz (Breite obere − untere Schranke) | Zeitlimit | über der Toleranz |
|---|---|---|---|---|
| **SB** | Weg AB (Monatsfolge → vollständiger Start → Ganzjahr, untere Schranke = Gurobi-Schranke) | **≤ 0,10 %** | Ganzjahr 4 h | Stadtbach-Stufe stoppt (s. u.) |
| **MM** | Weg A (Ganzjahr ohne Monatsfolge, zweistufiger Start aus C0 derselben HK-Stufe) | **≤ 0,20 %** | **2,5 h gesamt** (Start + Build + Solve) | Status **imprecise**: nicht wiederholt, berichtet |

**Begründung (übernommen aus dem C2-Befund oben):**
- In MM schließt Gurobi die Lücke zwischen Inkumbent und Schranke nicht.
  - Weg AB: 0,173 % nach 4 h, davon in den letzten 2 h +4 € Schranke.
  - Weg A (alter Code): 0,188 % nach 4 h.
- Die Monatsfolge verbessert den Inkumbenten in MM kaum: Der Start lag nur 104 € über dem Endstand. Deshalb läuft MM ohne Monatsfolge und mit kürzerem Limit.
- 0,20 % entsprechen in MM ≈ 1,2 k€/a, gegen eine Speicherannuität von ≈ 30,6 k€/a in der Median-Stufe (≈ 4 %, s. u.).
- Stadtbach: Das Spitzenintervall ab 3 MW begrenzt die Breite von Weg B auf mindestens ≈ 28 k€. Weg AB umgeht das (C1: 0,13 % nach 68 min, Lauf offen).

**Ablauf (Vorgabe):**
- MM-Punkte der Stufe 1 laufen ab dem Ende des Parametertests auf Slot A, unabhängig von C1.
- SB-Punkte starten erst, wenn C1 mit Weg AB ≤ 0,10 % erreicht, dann ohne Rückfrage auf dem Slot, den C1 frei macht.
- Verfehlt C1 die 0,10 %: Stadtbach stoppt, MM läuft weiter, Report mit Breitenverlauf und SB-Binärinventar.

### Leseantworten (2026-11-12 abends)

**1. Breite MM-PIN0 im v12-C0-Lauf** (belegt, `output/v12/_launch/c0_mm_v2.out`, 2026-11-09 12:57):
- Best objective 428.672,45 €, best bound 428.489,00 €. **Breite 183 € = 0,043 %**, Status optimal (MIPGap 0,05 %) nach 56 min.
- Binärvariablen: 525.611 vor dem Presolve, **70.268 danach**.
- Ohne WP und Speicher ist MM also gut lösbar. Die schwache Schranke entsteht erst mit dem Design (s. 2.).

**2. Binärinventar, festes MM-Design C2 (WP 1 MW, TES 14 MWh an j_12)** (belegt, `binary_census.json` und Gurobi-Log `_wegab/c2/year.out`):

| Block | Binärvariablen vor Presolve |
|---|---|
| Rohr-Druckverlust-PWL `*_pp_seg` (14 Rohrpaare × 4 Segmente × 8760 h) | 490.560 (91,8 %) |
| `grid_mode` (Bezug/Einspeisung) | 8.760 |
| `hp_main_on` | 8.760 |
| `CHP_MAIN_on` | 8.760 |
| `BIOMASS_MAIN_on` | 8.760 |
| `GASBOILER_MAIN_on` | 8.760 |
| Speicher | 0 (fest, Vorheizen ohne Lade-/Entladebinär) |
| **gesamt** | **534.360** |
| **nach Presolve** | **130.178** (PIN0: 70.268) |

Gurobi meldet die Aufteilung nach dem Presolve nicht je Block (nur die Summe).
- Das Design bringt vor dem Presolve nur 8.760 Binärvariablen mehr (`hp_main_on`), nach dem Presolve aber ≈ 60.000. Vermutet: Mit WP und Speicher sind die Rohrdurchflüsse weniger festgelegt, sodass der Presolve weniger Segmentbinärvariablen eliminiert.
- Damit liegt die Lücke vermutlich bei den Rohr-PWL-Binärvariablen, nicht beim Speicher.

**3. Speicherannuität MM-Median-Stufe (14 MWh, 3,5 MW)** (berechnet aus `configs/paper_2/storage_geometry.yaml:127-153`, `Memmingen_P2_base.yaml:547,587`, `geometric_storage.py:407-466`, `component_assembler.py:1657-1669`; V aus `_wegab/c2/year/…/geometry.csv`):
- Tank: c0·(V/v0)^b = 2,5 M€·(573,44/10.000)^0,70 = **337.950 €**.
- Leistung: 28.200 €/MW · 3,5 MW = **98.700 €**.
- Investition gesamt **436.650 €**.
- Annuitätenfaktor bei 5 % und 30 a: 0,065051, also **28.404 €/a**.
- O&M 0,5 %/a der Investition: **2.183 €/a**.
- **Summe ≈ 30.590 €/a.** Nicht enthalten: die Zyklierkosten von 2 €/MWh (Betrieb) und der Aktivierungsanteil (4.012 €/a für das ganze Design, nicht nach Anlagen getrennt).
- Einordnung: **1,2 k€ ≈ 3,9 %** der Speicherannuität; die gemessene C2-Breite von 1.017 € ≈ 3,3 %.

**SB-Binärinventar (C1-Design, WP 8 MW, TES 146 MWh an j_man)** (belegt, `output/v12/SB-HK0-WP8-T146-source/binary_census.json`, `_wegab/c1/year.out`):

| Block | Binärvariablen vor Presolve |
|---|---|
| Rohr-PWL `*_pp_seg` (32 Rohrpaare × 4 × 8760) | 1.121.280 (92,8 %) |
| Erzeuger an/aus (BMHKW, GTOST, HKW, P2H_EXISTING, hp_sb, HWS_BOILER, HWW_BOILER; je 8760) | 61.320 |
| Flussrichtung HKW→MAN, HKW→OST | 17.520 |
| `grid_mode` | 8.760 |
| **gesamt** | **1.208.880** |
| **nach Presolve** | **293.093** (SB-PIN0: 1.200.133 → 275.788) |

**C1 Zwischenstand (belegt, `_wegab/c1/year.out`):**
- Monatsfolge: Jahresspitze 0,25 MW, E_ref = E_Ende = 92,08 MWh.
- Startprüfung: 23.575.515,03 € bei 0 verletzten Bedingungen.
- Gurobi meldet „Loaded user MIP start with objective 2.35755e+07“, also unverändert angenommen. Die Anzeige hat 6 Stellen (±50 €); eine Abweichung < 1 € lässt sich daran nicht ablesen, die Startprüfung bestätigt aber einen unveränderten Punkt.
- Wurzel-LP 23.534.230 € (Barrier 863 s).
- Nach 4.063 s: obere Schranke 23.571.760 €, untere ≈ 23,542 M€, Breite **0,13 %**. Ende ≈ 23:22.

### Parametertest MM (Slot A, gestartet 20:30, Commit b8ae0b6)

- Aufbau: C2-Design, Weg A mit zweistufigem Start aus MM-S0-HK0-PIN0 (Stufe 1: PIN0-Binärvariablen fixiert, ≤ 15 min), 2 h gesamt. Treiber: `scripts/paper_2/v12/mm_wega.py`, Ergebnis `output/v12/_mmparam/c2/wega.json`.
- **Hinweis zu den Parametern (belegt):** MIPFocus = 3 und Cuts = 2 sind bereits die Einstellungen aller v12-Läufe, auch des Weg-AB-Ganzjahreslaufs von heute (Log: „Set parameter Cuts to value 2“, „MIPFocus to value 3“).
  - MIPFocus 3 kommt aus `CALION_MIPFOCUS=3` in jedem v12-Starter; Cuts 2, Heuristics 0,1 und NumericFocus 2 kommen aus der Konfig.
  - Der Konfig-Standard selbst ist MIPFocus 2 (`Memmingen_P2_base.yaml:684-685`).
  - Der Vergleich der unteren Schranke mit heute misst also den Unterschied zwischen dem Weg-A-Start (aus C0) und dem Weg-AB-Start, nicht zwischen Parametern.

### Parametertest MM, Ergebnis (2026-11-12 22:31, belegt, `output/v12/_mmparam/c2/wega.json`)

**Start abgelehnt, Ursache und Korrektur (Commit 54086bd):**
- Stufe 1 (PIN0-Binärvariablen fixiert) lief mit MIPFocus 3. Zeitlimit 15 min, Breite 6,34 %, Ziel 641.025 €.
- Gurobi verwarf diese Lösung in Stufe 2 („User MIP start did not produce a new incumbent solution“).
- Startprüfung derselben Lösung im Ganzjahresmodell (`output/v12/_mmparam/seedcheck/run.out`): **66 Verletzungen, alle ≈ 2,0·10⁻⁶**, also knapp über FeasibilityTol 1·10⁻⁶.
  - Betroffen: `producer_j_9_pump_power_agg` (33) und `J11_TO_J12_pump_power` (33).
  - Das ist Rundungsrauschen der Stufe-1-Lösung, keine Modellverletzung.
- Korrektur:
  - Stufe 1 rechnet mit MIPFocus 1.
  - Stufe 2 bekommt **nur die Binärvariablen** der Stufe-1-Lösung (534.360 Werte, alle 19 Komponenten). Gurobi vervollständigt den Rest per LP.
- Test (gleiche Lösung): „User MIP start produced solution with objective 641025 (33.85s)“, danach „Loaded user MIP start“.

**Lauf selbst (ohne angenommenen Start, Stufe 2 mit 4.176 s Zeitlimit):** obere Schranke 639.833 € (Gurobi-Heuristik nach 483 s), untere Schranke 585.742,55 €, **Breite 8,45 %**.

| t | Schranke Parametertest | Schranke Weg AB heute |
|---|---|---|
| ≈ 480 s (Wurzel-LP) | 585.503 | 585.503 |
| ≈ 900 s | 585.722 | 585.721 (636 s) |
| ≈ 1.900 s | 585.742 | 585.740 (1.878 s) |
| ≈ 4.150 s | 585.742,5 | 585.755 (4.107 s) |

- Die untere Schranke verläuft gleich. Sie hängt nicht vom Start ab, und MIPFocus 3 mit Cuts 2 war in beiden Läufen eingestellt.
- ≤ 0,12 % nach 2 h hätte bei dieser Schranke eine obere Schranke ≤ ≈ 586.470 € verlangt. Der Weg-AB-Lauf hatte nach 4 h mit sehr gutem Start 586.789 € (berechnet). Das Kriterium ist mit diesen Parametern unabhängig vom Start nicht erreichbar.
- **Regel angewandt:** Breite > 0,12 % → Standard. Gewählt ist der Konfig-Standard **MIPFocus 2** (Cuts 2, Heuristics 0,1, NumericFocus 2). Zur Bestätigung bei Lukas offen: Alle v12-Läufe hatten bisher MIPFocus 3 per Umgebungsvariable.

**Zeiten (für die 2,5-h-Grenze):**
- Stufe 1 gesamt 2.124 s (Build ≈ 5 min, Solve 15 min, Export ≈ 15 min).
- Stufe 2 Build ≈ 18 min. Overhead also ≈ 40 min. In 2,5 h bleiben ≈ 100 min für die Verzweigung.

**Stufe 1 MM gestartet 22:35** (Warteschlange `scripts/paper_2/v12/stufe1_queue.py`, Log `output/v12/_launch/stufe1_queue.log`, Ergebnisse `output/v12/stufe1/MM/`):
- Reihenfolge: HK0 (WP0-T0, WP1-T0, WP1-T14-source, WP1-T14-hub, WP0-T14-hub), dann HK2 in derselben Folge.
- HK0-Punkte starten aus C0. HK2-WP0-T0 läuft ohne Start und ist danach die Saat für HK2.
- WP0 mit Speicher an der Quelle wird nicht gerechnet (strukturell 0, Entscheidung vom 09.11.).

### Vorgaben 2026-11-12 23:00 (Autor), umgesetzt in der Warteschlange v3 (Commit 0bcf226)

- **WP0 mit Speicher an der Quelle** (MM-HK0/HK2-WP0-T14-source, SB-HK0/HK2-WP0-T146-source) wird **nicht gerechnet**.
  - **Auftrag an `v12_eval.py` (Teil E):** Die Ecke wird analytisch gesetzt: **TAC(WP 0, TES 0) + Speicherannuität**, mit dem Vermerk „nicht ladbar ohne WP, Betriebsnutzen exakt 0“.
  - Die kurzzeitig eingebaute Ausnahme `CALION_ALLOW_SOURCE_WITHOUT_HP` im Runner ist zurückgenommen; der Runner steht wieder auf dem Stand von C1 (74667bc).
  - Der laufende Schnelltest (`output/v12/_wp0src_test/`, MM-HK0, 1 Thread, 15 min) darf fertig werden. Sein Ergebnis kommt in den nächsten Report.
- **Codefreeze:** Sobald C1 besteht und die SB-Punkte starten, setzt die Warteschlange das Tag **`p2-v12-stufe1`** auf HEAD. Danach nur noch Fixes, die die Bilanz R(t) oder die Zulässigkeit betreffen, jeweils mit Meldung.
- **C1 als Punkt SB-HK0-WP8-T146-source:**
  - Gilt nur, wenn zwischen dem C1-Commit (74667bc) und dem Tag keine Modellbau-Datei geändert ist (`calion/models/`, `configs/paper_2/`, `scripts/paper_2/scenario_runner.py`).
  - Beim Öffnen des Tors schreibt die Warteschlange `git diff --stat 74667bc p2-v12-stufe1 -- <diese Pfade>` nach `output/v12/stufe1/freeze.json`.
  - Bei nicht leerem diff wird der Punkt am Ende von Stufe 1 neu gerechnet.
  - Stand 23:05: diff für diese Pfade **leer** (belegt).
- **Kappung MM bei Weg AB (falls die Regel umstellt):** tatsächliche Jahresspitze (`peak_import_MW`) aus dem Weg-A-Lauf **desselben Designs**, auf 4 Stellen aufgerundet.
  - Gibt es für das Design keinen Weg-A-Lauf (Punkte nach der Umstellung), wird geloggt und der Weg-A-Lauf desselben Designs der anderen HK-Stufe genommen.
  - Fehlt auch der, gilt der Referenzwert (0,0754 MW mit WP aus C2, 0,0103 MW ohne WP aus PIN0).
- **SB-Reihenfolge:** zuerst die vier HK0-Ecken am Standort hub/j_hkw (WP0-T0, WP8-T0, WP8-T146-hub, WP0-T146-hub), dann der Rest. Der hub ist gewählt, weil an der Quelle die Ecke WP0 mit Speicher entfällt.
- **Notiz (nichts geändert):** In MM stammen 92 % der Binärvariablen (490.560 von 534.360) aus der Linearisierung der Druckverluste (`*_pp_seg`), in SB 93 %. Das ist der erste Kandidat, falls später auf ein vereinfachtes Modell umgeplant werden muss.
- **Fehler, der den Start im Parametertest abgelehnt hat (eine Zeile):** Die Stufe-1-Lösung verletzt 66 Pumpenleistungsdefinitionen um ≈ 2·10⁻⁶ > FeasibilityTol 1·10⁻⁶ (Rundungsrauschen eines Solves am Zeitlimit), und Gurobi verwirft den ganzen Start.
  - Für Weg AB in SB: **C1 nicht betroffen** (0 Verletzungen, Start unverändert geladen).
  - Für weitere SB-Punkte möglich. Abgefangen durch einmaliges Nachrechnen mit Start nur aus Binärvariablen; der abgelehnte Lauf wird beiseitegelegt.

### Stand 2026-11-12 23:35 — C1 bestanden, Zeitlimit SB, Laufzeit Stufe 1, direktes Entladen (RQ1)

**C1 (SB-HK0-WP8-T146-source, Weg AB), belegt (`output/v12/_wegab/c1/year.out`):**
- Ergebnis nach 4 h: obere Schranke 23.560.548,19 €, untere 23.541.922,55 €, **Breite 18.626 € = 0,079 %** ≤ 0,10 %.
- Start: 23.575.515 € (Startprüfung, 0 Verletzungen), unverändert geladen.

**Zeitlimit-Prüfung SB (Vorgabe: Verbesserung zwischen 1,5 h und 4 h < 0,005 Prozentpunkte → 1,5 h).** Gurobi-Zeit ab „Optimize“; Wurzel-LP fertig bei 863 s (Barrier). Werte in Gurobis Anzeigegenauigkeit (6 Stellen).

| t | obere Schranke (€) | untere Schranke (€) | Breite |
|---|---|---|---|
| 1 h | 23.573.000 | 23.542.000 | 0,13 % |
| 1,5 h | 23.567.790 | 23.542.000 | 0,109 % |
| 2 h | 23.568.000 | 23.542.000 | 0,110 % |
| 3 h | 23.566.000 | 23.542.000 | 0,102 % |
| 4 h | 23.560.548 | 23.541.923 | 0,079 % |

- Verbesserung zwischen 1,5 h und 4 h: **0,030 Prozentpunkte** ≥ 0,005. **Die Regel greift nicht; SB bleibt bei 4 h.**
- Bei 1,5 h hätte C1 die 0,10 % mit 0,109 % verfehlt (berechnet).
- Die untere Schranke steht ab ≈ 1 h bei ≈ 23,542 M€. Die Verbesserung kommt fast nur von der oberen Schranke.

**Laufzeitschätzung Stufe 1 neu (berechnet aus C1 und MM-Punkt 1):**

| Teil | Zeit |
|---|---|
| Monatsfolge C1, 12 Blöcke, Summe | 32.010 s = 8,9 h (Blöcke 16–63 min, Sommer am 1-h-Limit) |
| Bezugstemperaturen + Build für Durchflussgrenzen | ≈ 0,3 h |
| Ganzjahr: Build + Startprüfung | 0,3 h |
| Ganzjahr: Solve | 4,0 h |
| **je SB-Punkt mit Speicher** | **≈ 13,7 h** |

| Slot | Inhalt | Zeit |
|---|---|---|
| A | 10 MM-Punkte à ≤ 2,5 h | 25 h |
| B | 9 SB-Punkte à ≈ 13,7 h (ohne Speicher vermutlich kürzer, hier gleich angesetzt) | 123 h |

Zusammen 148 Slot-Stunden. Slot A übernimmt nach MM ebenfalls SB-Punkte: **≈ 74 h ≈ 3,1 Tage**, Ende ≈ 16.11. früh. Dazu kommt gegebenenfalls das einmalige Nachrechnen von MM-Punkten mit Status imprecise.

**Direktes Entladen (zentraler Vergleich RQ1).** Der Speicher liefert T_top − δ = 95 − 3 = 92 °C. Direkt entladen darf er in Stunden mit T_VL ≤ 92 °C; sonst nur vorwärmen (α > 0). Belegt aus `output/v12/_tvl_hist/*.out`, 8.760 h:

| Netz / HK | Stunden T_VL ≤ 92 °C (direkt) | Anteil | Stunden mit Vorheizen (α > 0) | mittleres α, wo > 0 | T_VL Min/Max |
|---|---|---|---|---|---|
| **SB-HK0** (Messreihe 2025) | **413** | 4,7 % | 8.347 | 0,255 | 87,4 / 124,4 °C |
| SB-HK2 | 8.718 | 99,5 % | 42 | 0,052 | 60,0 / 96,4 °C |
| **MM-HK0** | **8.346** | 95,3 % | 414 | 0,062 | 78,6 / 99,4 °C |
| MM-HK2 | 8.760 | 100 % | 0 | — | 66,0 / 85,9 °C |

In SB-HK0 darf der Speicher nur in 413 h direkt entladen, in MM-HK0 in 8.346 h. HK2 hebt diese Grenze in SB fast vollständig auf (8.718 h), in MM vollständig.

**Schnelltest WP0-T14-Quelle (MM-HK0), belegt (`output/v12/_wp0src_test/run.out`):**
- Gurobi: „infeasible or unbounded“ nach 1.024 s, wie erwartet.
- Mit dem Speicher nur über den WP-Heißkanal ladbar, E ≥ 5 % · E_max = 0,7 MWh, Oberflächenverlusten und zyklischem Füllstand gibt es ohne WP keinen zulässigen Betrieb.
- Bestätigt die analytische Ecke in `v12_eval.py`.
- Modell-Schnappschuss (`infeasible_model.lp`, 870 MB) von `output/exports/MM-HK0-WP0-T14-source/` nach `output/v12/_wp0src_test/exports/` verschoben.
- Hinweis: In `output/exports/` liegen weitere 336 Exporte (u. a. die Monatsblöcke `AB-*`). Nicht verschoben, da nicht beauftragt.

> **Korrektur 2026-12-03 (v13.2, REPORT_v13_2.md Abschnitt 3 und 4):** Der Mindestfüllstand `e_min_fraction = 0,05` existiert (`geometric_storage.py:626-629`, `Memmingen_P2_base.yaml:559`), er ist aber **nicht Ursache** der Unzulässigkeit dieses Punktes. Die IIS (Wochenmodell, LP-Relaxation, 337 Bedingungen + 168 Schranken) besteht aus Füllstandsbilanz ×168, zyklischem Abschluss ×1, Ladeverbot ohne WP (`hot_charge_blocked`) ×168 und `Q_d ≥ 0`: Ohne Ladung fällt E jede Stunde um den Standverlust, der zyklische Abschluss verlangt Gleichheit. Die Aussage oben („E ≥ 5 % · E_max … gibt es ohne WP keinen zulässigen Betrieb“) nennt den Mindestfüllstand deshalb zu Unrecht als Mitursache; die Folgerung (Punkt unzulässig, Wert strukturell 0) bleibt richtig.

**MM-Punkt 1 (HK0-WP0-T0), Zwischenstand 23:27:** Breite 0,10 % nach 1.000 s Solve, also ≤ 0,20 %. Nach der Regel bleibt es bei 2,5 h je Punkt.

### Tor geöffnet, Codefreeze (2026-11-12 23:33, belegt, `output/v12/stufe1/freeze.json`, `output/v12/_launch/stufe1_queue.log`)

- C1-Tor: Breite 0,0791 % ≤ 0,10 %. R(t) der Startlösung `ok` (min R = −5,6·10⁻⁹ MW, max |R| = 5,6·10⁻⁹ MW, 0 h unter −0,05 MW).
- **Tag `p2-v12-stufe1` auf 2fe873f.**
- `git diff --stat 74667bc p2-v12-stufe1 -- calion/models configs/paper_2 scripts/paper_2/scenario_runner.py`: **leer**. Keine uncommitteten Änderungen in diesen Pfaden.
- → **C1 gilt als Punkt SB-HK0-WP8-T146-source** und wird nicht neu gerechnet.
- Erster SB-Punkt SB-HK0-WP0-T0-none gestartet 23:34 (Slot B, Weg AB, Kappung 0,25 MW, 4 h Ganzjahr).
- Ab hier nur Fixes an R(t) oder Zulässigkeit, jeweils mit Meldung.

### Stufe 1, Fortschritt 2026-11-13 05:10 (belegt, `output/v12/stufe1/`, `queue_state.json`)

| Punkt | Verfahren | Breite | Status | Zeit |
|---|---|---|---|---|
| MM-HK0-WP0-T0 | Weg A | 0,048 % (208 €) | optimal | 1,4 h |
| MM-HK0-WP1-T0 | Weg A | 0,102 % | ok | 2,5 h |
| MM-HK0-WP1-T14-source (= C2-Design) | Weg A | **0,276 % (1.624 €)** | **imprecise** | 2,5 h |
| SB-HK0-WP8-T146-source | = C1, Weg AB | 0,079 % | ok | — |
| SB-HK0-WP0-T0 | Weg AB | 0,090 % (20.987 €) | ok, R(t) Start ok | 5,0 h (Monatsfolge 0,5 h) |

**MM-HK0-WP0-T0:**
- Start aus C0: Binärstart, von Gurobi in 59 s auf 428.673 € ergänzt.
- Ergebnis 428.591,70 €, untere Schranke 428.384,09 €.

**MM-HK0-WP1-T14-source:**
- Stufe 1 (MIPFocus 1, 15 min): 642.203 € bei 6,5 %. Der Start ist schwach.
- Endinkumbent 587.360,76 €, untere Schranke 585.737,23 €.
- Zum Vergleich derselbe Punkt mit Weg AB (C2, 4 h): 586.788,65 € / 585.771,66 €, also 0,173 %. Die Weg-AB-Lösung ist um 572 € besser.

**SB-HK0-WP0-T0:**
- Der Start wurde von Gurobi **ergänzt**, nicht unverändert geladen: „User MIP start produced solution with objective 2.32454e+07“ in 13 s, dann „Loaded“.
- Grund (belegt, `year.out` Z. 630–631): Die design-abhängige Auslassung (f7f24ca) lässt die Variablen von hp_sb und tes_sb auch dann frei, wenn Saat und Zieldesign beide Größe 0 haben (14 Komponenten, im Modell auf 0 fixiert).
- Folge: Die Startprüfung kann den Zielwert nicht auswerten („UNCOMPUTABLE“, 70.087 Bedingungen nicht auswertbar, 0 verletzt). Die Abweichung zur Bewertung ist für Punkte ohne WP und Speicher deshalb nicht prüfbar.
- Kein Einfluss auf R(t) oder Zulässigkeit, daher keine Änderung (Freeze).
- Die Wurzel dieses Punkts brauchte > 2 h (C1: ≈ 15 min).

## Stand 2026-11-16 10:15 — Stufe 1: Ergebnis der Warteschlange, SB-HK2 unzulässig, Stufe 1b

Die Anweisung des Autors vom 13.11. (b/c) wurde erst am 16.11. umgesetzt. Die Warteschlange war schon am **14.11. 17:31 durch**; die Slots standen seitdem leer. Stand bei Umsetzung (belegt, `output/v12/_launch/stufe1_queue.log`):

| Punkt | Verfahren | Breite | Status |
|---|---|---|---|
| MM-HK0-WP0-T0 | Weg A | 0,048 % | ok |
| MM-HK0-WP1-T0 | Weg A | 0,102 % | ok |
| MM-HK0-WP1-T14-source | Weg A 0,276 % → **übernommen: C2, Weg AB 0,173 %** | 0,173 % | ok |
| MM-HK0-WP1-T14-hub | Weg A | 0,180 % | ok |
| MM-HK0-WP0-T14-hub | Weg A | 0,043 % | ok |
| MM-HK2-WP0-T0 | Weg A (ohne Start) | 0,050 % | ok |
| MM-HK2-WP1-T0 | Weg A | 0,152 % | ok |
| MM-HK2-WP1-T14-source | Weg A | 1,069 % | imprecise → **Weg AB läuft** |
| MM-HK2-WP1-T14-hub | Weg A | 0,186 % | ok |
| MM-HK2-WP0-T14-hub | Weg A | 0,063 % | ok |
| SB-HK0-WP0-T0 | Weg AB | 0,090 % | ok |
| SB-HK0-WP8-T0 | Weg AB | 0,090 % | ok |
| SB-HK0-WP8-T146-source | = C1, Weg AB | 0,079 % | ok |
| SB-HK0-WP8-T146-hub | Weg AB, Start abgelehnt → Binärstart | 1,753 % | → **Neurechnung mit 2. Durchgang** |
| SB-HK0-WP0-T146-hub | Weg AB | 0,319 % | → **Neurechnung mit 2. Durchgang** |
| SB-HK2 (alle 5 Punkte) | Weg AB | — | **Februarblock unzulässig** (s. u.) |

- Das einmalige Nachrechnen der beiden imprecise MM-Punkte mit derselben Methode (14.11. 12:27–17:31) ergab erwartungsgemäß **identische** Breiten (0,276 % / 1,069 %). Rechenzeit ohne Nutzen.

### SB-HK2: Februarblock unzulässig (belegt), Entscheidung nötig

- Alle fünf SB-HK2-Punkte brechen im Monatsblock 2 ab (1.2.–7.3.): Presolve „infeasible“, unabhängig vom Design (auch WP0-T0).
- IIS (`gurobipy.computeIIS` auf `output/exports/AB-0.2500-m02/26fb6d77/solver/infeasible_model.lp`; die eingebaute IIS scheiterte an `'GUROBIFILE' object has no attribute '_solver_model'`): **2 Bedingungen, 1 Schranke**, Blockstunde 492 (21.02.).
  - `link_heat_demand_j_hoher_weg_to_pipe_hkw_to_hoher_weg(492)`
  - `HKW_TO_HOHER_WEG_no_delay(492)`
  - `HKW_TO_HOHER_WEG_m_dot(492) ≤ 255,04 kg/s` (Geschwindigkeitsgrenze der Leitung)
- Ursache (berechnet): Unter HK2 (Vorlauf aus der Außentemperatur, k = 0,6, Rücklauf 45 °C) braucht Hoher Weg in einzelnen Stunden mehr Massenstrom, als die Leitung zulässt. Das sind milde Tage mit hoher Last, z. B. Jahresstunde 1236: 10,4 °C außen, 22,4 MW, Vorlauf 66 °C.
  - Nachrechnung mit c_p = 4,186: m_max ≈ 262 kg/s, ≈ 2 Stunden über 255 kg/s (Stunden 1239, 7596). Der Knotenvorlauf liegt im Modell durch den räumlichen Temperaturabfall etwas tiefer, daher die Unzulässigkeit schon in Stunde 1236.
  - Unter HK0 (gemessen) höchstens 143 kg/s.
- Das ist eine Modellannahme von HK2, kein Codefehler. **Keine Änderung ohne Autor.** Möglichkeiten:
  1. HK2-Vorlauf in diesen Stunden lastabhängig anheben (minimaler Vorlauf, der die Rohrgrenze einhält).
  2. Geschwindigkeitsgrenze für HK2 anheben.
  3. SB-HK2 aus Stufe 1 nehmen.
- Die fünf Punkte sind bis zur Entscheidung nicht in der Warteschlange.

### SB-HK0-WP8-T146-hub: Start abgelehnt, Bilanz-Meldung war ein Auswertungsfehler

- Voller Start: Startprüfung 0 Verletzungen (Pyomo, > 1·10⁻⁶), Gurobi aber: „User MIP start violates constraint c_u_x520909_ by 0.000903“ → abgelehnt. Vermutet: Genauigkeitsverlust beim Schreiben der Startwerte.
- Die Warteschlange hat wie vorgesehen mit Binärstart neu gerechnet: 1,753 %.
- Die Meldung `start_R = balance_fail` war ein **Auswertungsfehler** in `weg_ab.py`: Im Binärmodus wurde R(t) auf dem Nur-Binär-Start ausgewertet (108 Bilanzterme fehlen, Erzeugung = 0).
  - R(t) des vollen Starts: `ok`. Endlösung: validation `ok`, |R| ≤ 3,2·10⁻⁷ MW.
  - Korrigiert in 24d7a18: R(t) des Starts immer auf dem vollen zusammengesetzten Punkt. Das betrifft die Bilanz-Auswertung, daher als Fix nach dem Freeze gemeldet.

### Umsetzung (b) und (c), Tag `p2-v12-stufe1b` (24d7a18)

**(b) Zweiter Durchgang** (`weg_ab.py --second-pass on`, Standard):
- Monatsblöcke mit Breite > 1 % nach dem ersten Durchgang (1 h) werden einmal mit 2 h neu gerechnet.
- Weil der neu gerechnete Block einen anderen Füllstand übergibt, werden alle späteren, schon vorhandenen Blöcke beiseitegelegt (`months/_superseded_pass1/`) und neu gerechnet. Ein aus dem ersten Lauf als schwach bekannter Block bekommt direkt 2 h. Erste Durchgänge liegen in `months/_first_pass/`.
- Angewandt auf die beiden SB-Punkte über 0,10 %:
  - WP8-T146-hub: schwach April 1,02 %, Mai 38,9 %, August 36,1 %.
  - WP0-T146-hub: schwach April 1,95 %, Mai 4,69 %.
- Ergebnisse des ersten Laufs in `<punkt>/pass1_result/`.
- Hinweis: C1 hatte im Juli 3,95 % und hätte unter der neuen Regel einen zweiten Durchgang bekommen. C1 bleibt unverändert (0,079 %), weil die Regel erst ab dem laufenden Punkt gilt.

**(c)**
- MM-HK0-WP1-T14-source = **C2** (Weg AB, 0,173 %). Belege:
  - `git diff --stat bc3cb29 p2-v12-stufe1b -- calion/models configs/paper_2 scripts/paper_2/scenario_runner.py`: **leer**.
  - `fixed_design.yaml` von C2 byte-gleich mit `output/v12/_designs/MM-HK0-WP1-T14-source.yaml`.
  - `scenario_meta.json` C2 vs. Stufe-1-Lauf: keine Abweichung.
  - C2 validation `ok`.
  - Unterschied nur in den Solver-Einstellungen: C2-Ganzjahr MIPFocus 3, Stufe-1-MM MIPFocus 2.
- MM-HK2-WP1-T14-source mit **Weg AB**: Kappung = tatsächliche Spitze des Weg-A-Laufs desselben Designs, 0,07089 MW → 0,0709 MW. Arbeitsordner `…/MM-HK2-WP1-T14-source_wegab`.

**diff-Belege zum Tag:**
- `git diff --stat 74667bc p2-v12-stufe1b -- <Modellpfade>`: **leer**. C1 gilt weiter.
- `git diff --stat p2-v12-stufe1 p2-v12-stufe1b`: nur `weg_ab.py`, `runs_log.py`, `stufe1_rest.py`, `runs_v12.csv`, `REPORT_v12.md`.

**runs_v12.csv** (`scripts/paper_2/v12/runs_log.py`): enthält jetzt alle Stufe-1-Punkte mit `method`, `point_status` (Toleranz SB 0,10 % / MM 0,20 %), `source_dir`, `adopted_from` / `supersedes` und je Weg-AB-Punkt die Breite jedes Monatsblocks (`block_mXX_gap_pct`, `_status`, `_second_pass`, `_first_pass_gap_pct`). Wird nach jedem Punkt neu geschrieben.

### Zeitlimit-Prüfung des Ganzjahresmodells (Antwort auf die Rückfrage)

Aus dem C1-Log (Abschnitt 2026-11-12 23:35):

| t | Breite |
|---|---|
| 1 h | 0,13 % |
| 1,5 h | 0,109 % |
| 2 h | 0,110 % |
| 3 h | 0,102 % |
| 4 h | 0,079 % |

- Verbesserung zwischen 1,5 h und 4 h: 0,030 Prozentpunkte ≥ 0,005. **Die Regel hat das kürzere Limit nicht gestützt.** Deshalb lief der Punkt mit 4 h bis 02:30.
- Mit 1,5 h hätte C1 die 0,10 % verfehlt.

### Laufzeitschätzung Rest Stufe 1 (berechnet, Start 16.11. 10:10)

| Slot | Inhalt | Zeit | Ende |
|---|---|---|---|
| A | MM-HK2-WP1-T14-source Weg AB | ≈ 6 h (Monatsfolge 1,6 h wie C2, Ganzjahr 4,3 h) | ≈ 16:15 |
| A, danach | SB-HK0-WP0-T146-hub (2. Durchgang ab April, ≈ 10 h, + Ganzjahr 4,3 h) | ≈ 14,5 h | ≈ 17.11. 07:00 |
| B | SB-HK0-WP8-T146-hub (2. Durchgang ab April, ≈ 11 h, + Ganzjahr 4,3 h) | ≈ 15,5 h; + 4,3 h, falls der volle Start wieder abgelehnt wird | ≈ 17.11. 02:00–06:00 |

Ohne SB-HK2 ist Stufe 1 damit **≈ 17.11. 07:00** fertig.
- SB-HK2 nach einer Entscheidung, 5 Punkte, beide Slots: WP0-T0 und WP8-T0 je ≈ 5 h, drei Speicherpunkte je ≈ 14–16 h. Zusammen ≈ 55 Slot-Stunden ≈ **1,2 Tage** zusätzlich.

## STOPP 2026-11-16 11:30 — HK2-Regel nicht umgesetzt: Ursache der SB-HK2-Unzulässigkeit ist ein Indexfehler (+1 h) in der Netzphysik

**Befund (belegt):** Die Netzphysik liest die Vor- und Rücklauftemperatur **um eine Stunde versetzt** gegenüber Last, COP und Vorheizanteil.

- `scripts/paper_2/scenario_runner.py:705-710` (v9-E1) übergibt `supply_temp_dict` / `return_temp_dict` mit Schlüsseln **0 … T−1** (`enumerate(T_VL_ts)`).
- `calion/models/network_manager.py:531-536` (`_coerce_profile_dict`) sucht für Modellzeit t (Pyomo, **1 … T**) zuerst den Schlüssel `t`, erst danach `idx = t−1`. Bei 0-basierten Schlüsseln trifft `t` immer → Modellstunde t bekommt `T_VL_ts[t]`, also die **nächste** Stunde. Die letzte Stunde fällt auf `idx` zurück und wiederholt den letzten Wert.
- Richtig ausgerichtet sind dagegen: Last `heatd_*` (`system_builder.py`, Schlüssel i+1), COP (`heat_pump.py:126`, `enumerate(times)`), Vorheizanteil α (`component_assembler.py:703`, `t−1`).
- Beleg am Fall: LP des SB-HK2-Februarblocks, Zeile `HKW_TO_HOHER_WEG_no_delay(492)`.
  - Koeffizient 0,0829758 = c_p · ΔT → ΔT = 19,82 K → Vorlauf 64,82 °C. Das ist der Wert von Daten-Index 492 (21.02. 12:00).
  - Die Last derselben Zeile ist 22,365 MW, der Wert von Index 491 (11:00).
  - Richtig wäre Vorlauf 72,40 °C (11:00). Dann braucht die Leitung 22.365/(4,186 · 27,37) ≈ 195 kg/s < 255 kg/s, also zulässig.
  - Die Tabelle hält Last und Außentemperatur im 3-h-Raster (Lader). Deshalb trifft der Versatz an Rastergrenzen volle 3-h-Sprünge: 72,4 → 64,8 °C.
- **Folgerung:** Die IIS von 11:00 entsteht aus der Kombination „Last 11:00 mit Vorlauf 12:00“. Ohne den Versatz ist SB-HK2 in diesem Punkt zulässig.
- Die HK2-Regel T_hyd (im Runner implementiert, nicht committet, gesichert als `output/v12/_hk2_hyd/hk2_hydraulic_floor_UNCOMMITTED.patch`) ergibt mit richtig ausgerichteten Daten in **beiden Netzen 0 Stunden Anhebung**. Die Reihe bleibt byte-identisch (SHA-256 vor = nach; Precompute 11:18/11:21). Die Regel wäre also wirkungslos; das Problem ist der Versatz.

**Tragweite:** Der Versatz besteht seit v9-E1 (2026-10-23) in **allen** Läufen mit eingespeister Temperaturreihe: SB-HK0 (Messreihe), MM-HK0, beide HK2, C0, C1, C2, alle Stufe-1-Punkte.
- In der Netzphysik (Massenstrom aus Q/(c_p·ΔT), Rohrverluste, Druckverluste über den Durchfluss) wird jede Stunde mit der Temperaturspreizung der Folgestunde gerechnet.
- Bilanz R(t) und Zulässigkeit der bisherigen Lösungen sind davon nicht berührt (innerhalb des Modells konsistent). Es ist ein Eingangsversatz.
- Die Wirkung auf die Zielwerte ist nicht gemessen. Vermutet: klein bei stündlich glatten Reihen, an 3-h-Rastergrenzen größer.
- Die Aussage „HK0-Punkte bleiben gültig“ trägt nach einer Korrektur nicht mehr. Jede Korrektur ändert die Netzphysik aller Punkte.

**Nicht geändert, kein Tag p2-v12-stufe1c.** Arbeitsstand sauber (der Patch ist zurückgenommen; kein laufender Block hat ihn geladen, geprüft per grep auf „HK2 hydraulic floor“ in den Block-Logs).

**Laufend unverändert (Tag p2-v12-stufe1b):** MM-HK2-WP1-T14-source mit Weg AB (Slot A), SB-HK0-WP8-T146-hub mit 2. Durchgang (Slot B), danach SB-HK0-WP0-T146-hub. Diese Läufe haben denselben Versatz wie alle bisherigen und sind damit untereinander vergleichbar.

**Entscheidung nötig (Vorschlag):**
1. Korrektur in `_coerce_profile_dict`: bei 0-basierten Schlüsseln (Schlüsselmenge = 0 … T−1) über `idx` zuordnen. Ein Zwei-Zeilen-Fix in `calion/models/network_manager.py`.
2. Wirkung messen, bevor neu gerechnet wird: ein schneller Punkt (MM-HK0-WP0-T0, ≈ 1,4 h) mit und ohne Fix, Differenz von Zielwert und Schranke. Dazu der SB-HK2-Februarblock mit Fix (Zulässigkeit).
3. Danach entscheiden: Ist die Wirkung kleiner als die Toleranzbreiten, kann Stufe 1 bleiben und der Versatz wird berichtet; sonst werden alle Punkte mit Fix neu gerechnet (Schätzung ≈ 3 Tage auf 2 Slots).

## Stand 2026-11-16 13:20 — Fix des +1-h-Versatzes, Ausrichtungstest (Pflicht), HK2-Prüfung, Stufe 1c gestartet (Tag p2-v12-stufe1c)

**Beendet und archiviert:**
- Die drei Läufe aus p2-v12-stufe1b (MM-HK2-WP1-T14-source Weg AB, SB-HK0-WP8-T146-hub, SB-HK0-WP0-T146-hub, jeweils mit zweitem Durchgang) sind beendet. Beendet wurde die ganze Prozesskette: `stufe1_rest.py` → 2 × `weg_ab.py` → 2 × `scenario_runner`, 5 PIDs, nur eigene.
- **Alle v12-Ergebnisse vor dem Fix** liegen in `output/v12_shifted/` (README dort): `stufe1/`, `_wegab/c1,c2`, C0 und Weg-A-Tests. Sie gehen nicht ins Paper.

**Fix (Commit 91df70e), `calion/models/network_manager.py::_coerce_profile_dict`:**
- Die Schlüsselbasis wird einmal je Dict bestimmt. Ganzzahlige Schlüssel ab 0 werden über die Position zugeordnet, sonst über die Modellzeit t.
- Die Lösung ist allgemein, nicht auf die Temperaturen beschränkt: Sie gilt für jedes Profil, das über diese Funktion läuft (Vorlauf, Rücklauf, Rücklaufband).

**Schnelltest:** Februarblock SB-HK2-WP0-T0 mit Fix (`output/v12/_febtest/`): **optimal**, 4.868.286,93 €, 93 s. Ohne Fix war derselbe Block unzulässig.

**Ausrichtung aller Zeitreihen**

Belegt per Probe `calion/run/align_probe.py` und Code. Schlüsselbasis = Indexierung der übergebenen Struktur; Zuordnung = Stelle, an der Modellzeit t (Pyomo, 1 … T) auf den Wert trifft.

| Reihe | Pfad ins Modell | Schlüsselbasis → Zuordnung | ausgerichtet |
|---|---|---|---|
| Last je Knoten / Verbraucher / gesamt (`heatd_*`, `*_Q_demand(_i)`, `heatd`) | Lader → `system_builder.py:120-193` | Liste → Dict `{i+1}` | ja (Probe) |
| Netz-Vorlauf (Rohr ein/aus, Knoten) | Runner `T_VL_ts` → `supply_temp_dict` → `_coerce_profile_dict` → `pipe_pair` / `thermal_node` | Dict `{0…T−1}` → **war t (+1 h)**, jetzt Position | ja nach Fix (Probe; vorher Fehler, Gegenprobe s. u.) |
| Netz-Rücklauf (Rohr ein/aus, Knoten) | wie Vorlauf, `return_temp_dict` | wie Vorlauf | ja nach Fix (Probe) |
| COP | Runner `precompute_cop` → `cop_series_override` → `heat_pump.py:126` | Liste → `enumerate(times)` | ja (Probe) |
| COP Heißladen | `cop_charge_series_override` → `heat_pump.py:218` | Liste → `enumerate` | ja (Probe) |
| Vorheizanteil α | `preheat_alpha_ts` → `component_assembler.py:703` | Liste → `[t−1]` | ja (Probe) |
| Sperrmaske direkt entladen | `discharge_mask` → `geometric_storage.py:644` | Liste → `[(t−1)]` | ja (Code; nur im Modus `mask`, in v12 nicht aktiv) |
| WRG-Quelltemperatur | nur im Runner → COP-Vorberechnung (Arrays aus derselben Tabelle, Position i) | — | ja (Code; geht über den COP ein, der COP ist geprüft) |
| WRG-Kapazität | `component_assembler.py:756/1180` | Liste → `{i+1}` | ja (Probe) |
| Außentemperatur | `system_builder.py:219/437` → `m.outdoor_temp`; im Runner → Heizkurve | `{i+1}` | ja (Probe) |
| Strompreis | `system_builder` Param `price`; Zielfunktion über `cost_calculator.py` (`enumerate(time_steps)`) | Liste → `enumerate` | ja (Probe: Param + Koeffizient P_sell) |
| Netz-CO2-Faktor | `system_builder.py:302` `{i}` + `emissions_calculator.py:113` `[t−1]`; `model_finalizer.py:732` `[t−1]` | 0-basiert, korrekt mit t−1 | ja (Probe: Param + `_co2_grid_expr`) |
| Leistungspreis | `constraint_builder.py:1193` P_buy_peak ≥ P_buy[t]; keine Zeitreihe. Zonen/dynamisch (`zone_demand_charge_ts`, `cost_resolver.py:146` `timestep−1`) und Monatsspitzen in v12 nicht aktiv | — | nicht zeitabhängig / nicht aktiv |
| Brennstoffpreise, Brennstoff-Emissionsfaktoren, Wirkungsgrade, Verlustfaktoren | Konstanten | — | Probe listet sie als konstante Params |

Über alle Fälle gilt: **kein zeitabhängiger Modellparameter blieb ungeprüft**. Die Probe listet jeden zeitindizierten Param; ungeprüft blieben nur 1–2 konstante.

**Unit-Test (Pflicht), `scripts/paper_2/v12/align_test.py`:**
- Eingabe: jede Tabellenspalte und jede eingespeiste Reihe als Kodierung der Jahresstunde h. Preis: 1000 + h; sonst (h+1)·10⁻³; Vor- und Rücklauf, COP, COP_hot und α mit eigenen Kodierungen.
- Prüfung: Modellparameter[t] trägt h0 + t − 1, für Ganzjahr und Weg-AB-Monatsblöcke (Februar h0 = 744, Dezember h0 = 8016).
- 4 Fälle: SB-S3-HK0, SB-S1-HK2, MM-S3-HK0, MM-S1-HK2, je Jahr + 2 Blöcke.
- **Ergebnis 12/12 ok**, 163–237 geprüfte Reihen je Fall (`output/v12/_align/c824a19015e3112f/summary.json`, Schlüssel = Git-Objekte von `calion/`, `configs/paper_2/`, Runner).
- **Pflicht:** `weg_ab.py` und `mm_wega.py` starten nur mit bestandenem Test für den aktuellen Modellcode-Schlüssel (`align_test.require()`). Uncommittete Änderungen im Modellcode → kein Start.
- **Gegenprobe** (`output/v12/_align/negative_control/`, alte Zuordnung nur im Prozess eingesetzt, SB-S3-HK0 Februarblock): **179 von 237 Reihen fallen durch**, genau alle Netz-Vor- und Rücklauftemperaturen, jeweils um genau eine Stunde (z. B. 70,745 statt 70,744 °C). Die übrigen 58 bestehen. Der Test findet den Fehler.

**HK2-Untergrenze nur als Prüfung** (`scenario_runner._hk2_hydraulic_check`, ändert die Reihe nicht, Ergebnis im Precompute unter `hk2_hydraulic_check`):
- Gegenüber dem gesicherten Patch korrigiert: Die Spreizung am Leitungsausgang nutzt die Absenkung des **Anfangs**knotens (wie `network_manager.py:944-960`).

| Netz | Stunden über 97 % m_max | kleinste Reserve | T_hyd max | geprüfte Leitungen / Lastknoten |
|---|---|---|---|---|
| SB-HK2 | **0** | 1,03 K | 75,0 °C | 29 / 24 |
| MM-HK2 | **0** | 7,17 K | 69,0 °C | 14 / 15 |

- Die HK2-Reihen bleiben unverändert: SB 60,0 / 70,2 / 96,4 °C (Min/Mittel/Max), 8.718 h ≤ 92 °C; MM 66,0 / 71,6 / 85,9 °C, 8.760 h ≤ 92 °C.
- **Aussage für das Paper: HK2 ist im Bestandsnetz hydraulisch fahrbar**: Keine Leitung braucht mehr als 97 % ihres maximalen Massenstroms. In SB ist die Reserve knapp (1 K).

**Tag `p2-v12-stufe1c` (e247469).** Diff der Modellpfade p2-v12-stufe1b → p2-v12-stufe1c: `network_manager.py` (Fix, 15 Zeilen), `align_probe.py` (neu), `solver.py` (+4, Probe-Aufruf im Build-only-Pfad), `scenario_runner.py` (+136: Probe-Hooks, nur mit `CALION_ALIGN_PROBE` aktiv; HK2-Prüfung, nur Meldung).

**Stufe 1c gestartet 12:52** (`scripts/paper_2/v12/stufe1c_queue.py`, Log `output/v12/_launch/stufe1c_queue.log`):
- Slot A: 10 MM-Punkte. Weg A, Quellpunkte mit Weg AB, Kappung = Weg-A-Spitze desselben Designs aus `v12_shifted`. C0 ohne Start, die übrigen aus dem neuen C0.
- Slot B: SB-HK0-Ecken am hub, dann SB-HK0-WP8-T146-source, dann SB-HK2 (5 Punkte). Weg AB mit zweitem Durchgang.
- Slot A übernimmt nach MM SB-Punkte. Analytische Quell-Ecken bleiben analytisch, Basis (0,0) aus diesem Lauf.
- `runs_v12.csv` erhält je Punkt den alten Wert aus `v12_shifted` und die Differenz (`old_*`, `diff_*`).
