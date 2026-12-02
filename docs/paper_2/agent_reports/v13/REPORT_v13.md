# REPORT v13 — Neustart nach manuellem Stopp (Stand 2026-12-02, Teil 0 + 1 + Gate Teil 2)

Beweisregel: **belegt** (Datei / Befehlsausgabe), **berechnet**, **vermutet**.
Auftrag: `docs/paper_2/agent_prompts/v13_Neustart.md` (unverändert abgelegt).

## Kurzfazit

1. **Es gibt in der Kampagne nichts neu zu starten.** Stufe 1c ist am **20.11.2026 00:41 vollständig durchgelaufen**
   (20 von 20 Punkten, Queue-Log: „stufe1c queue finished -- both slots idle“). Es gibt keinen abgebrochenen Punkt, keine
   unvollständigen Monatsblöcke und keine freigegebene Restwarteschlange. Die Slots stehen seit 12 Tagen leer.
2. **Gesichert:** Branch `p2_v9_consolidation` war auf `origin` schon aktuell (`9dc5231`). Die Erwartung `8e8f2c7` stimmt nicht mehr.
   Neu gepusht: die drei Tags `p2-v12-stufe1`, `-1b`, `-1c`. Kein Force-Push, kein Konflikt.
3. **Gate Teil 2 ausgelöst (wörtlich gelesen):** Der Diff `p2-v12-stufe1c → HEAD` ist für `calion/models` und `configs/paper_2`
   **leer**, für `scripts/paper_2` aber **nicht leer** (4 Orchestrierungsskripte, unten). Ich melde das und starte nichts.
4. **Welcher „laufende Lauf“ gestoppt wurde, lässt sich nicht belegen.** Kandidaten und Befund in 0.3. Rückfrage unten.
5. **NACHTRAG 2026-12-02 — Befund zum Preisansatz der Festauslegung (belegt, nicht bewertet, nichts geändert):** Die v12-Festauslegungsläufe bepreisen den Tank mit dem Altmodell
   α·V + β·N = **1.200 €/m³ + 100 k€** statt mit der degressiven Kurve, und die Anbindung mit **146 MW (SB)** statt der 51,8-MW-Einzelleitung. Das verschiebt die Speicherwerte um
   Größenordnungen ihrer Intervallbreite, in SB-HK2 bis über das Vorzeichen. Details im Abschnitt „Nachtrag“ am Ende.

## Teil 0 — Stand

### 0.1 Repo
- Kampagnen-Worktree: `C:\Users\LKR\Documents\GitHub\Energy_Framwork\p2_v9_consolidation`, Branch `p2_v9_consolidation`,
  **HEAD `9dc5231`** (2026-11-19). (`git worktree list`)
- Das Arbeitsverzeichnis dieser Session (`…\Planing-Framework-for-Heat`) steht auf **`Loc_TES_Study_P2`** (`295f1f2`, sauber). Dort nichts geändert.
- Tags (lokal): `p2-v12-stufe1` = `2fe873f` (11-12), `p2-v12-stufe1b` = `24d7a18` (11-16), `p2-v12-stufe1c` = `e247469` (11-16), `p2-v9-model` (schon auf origin).
- **`origin/p2_v9_consolidation` = `9dc5231` = HEAD** (`git ls-remote` und `git log origin/p2_v9_consolidation..HEAD` leer). `8e8f2c7` (11-09) ist Vorfahr von HEAD.
  Auf `origin` fehlten nur die drei `p2-v12*`-Tags.
- Uncommittet: nur `docs/paper_2/agent_reports/v12/runs_v12.csv` (+1 Zeile: **SB-HK2-WP0-T146-hub, der 20. Punkt**). Kein Modellcode → kein `p2_v13_wip`.
  Weder committet noch verworfen. Neu und untracked: `agent_prompts/v13_Neustart.md`, dieser Report.

### 0.2 Prozesse
- In Lukas’ Sitzung (ID 6, `lkr`) läuft **kein** Gurobi-/Python-Rechenprozess; einzig der VS-Code-isort-LSP (PID 55596). Keine Zombies sichtbar.
- **11 `python.exe` in Sitzung 2** (Konto `lxj`, getrennt seit 21.11., Elternprozess `Code.exe` PID 9536), u. a. PID 10200 (32,7 GB, 50 Threads, seit 02.12. 20:20)
  und PID 59456 (5,2 GB, seit 01.12. 19:11). Zuordnung über Sitzungs-ID (`query user`, `Win32_Process.SessionId`); Kommandozeilen sind nicht lesbar.
  **Nicht angefasst.** Sie belegen Rechenleistung und RAM: frei 100,6 von 192 GB, 66 logische Kerne.

### 0.3 Gestoppter Lauf
- **Kampagne (v12 / Stufe 1c): kein gestoppter Punkt.** `output/v12/_launch/stufe1c_queue.log`, letzte Zeilen:
  - 11-19 12:14 SB-HK2-WP0-T146-hub gestartet; 22:17 voller Start abgelehnt → nur Binärwerte; **11-20 00:37 fertig** (Breite 0,0107 % im Log, 0,0101 % in der CSV als bester Ganzjahreslauf);
  - 11-20 00:41 „lane A: SB queue empty -- slot A idle“ / „stufe1c queue finished -- both slots idle“.
- Nichts in `output/` (Tiefe ≤ 3) ist neuer als 20.11. 01:00. Kein Wrapper-Prozess.
- **Weg AB (berechnet aus `runs_v12.csv`):** alle 12 Weg-AB-Punkte haben **12/12 Monatsblöcke** (Status optimal oder maxTimeLimit, keine fehlenden).

| Punkt | schlechtester Endblock | Zweitdurchgang | Erstdurchgang max. |
|---|---|---|---|
| SB-HK0-WP0-T146-hub | 1,680 % | m04, m05 | 3,994 % |
| SB-HK0-WP8-T146-hub | 2,659 % | m04, m05 | 44,394 % |
| SB-HK0-WP8-T146-source | 0,390 % | m07, m08 | 2,200 % |
| übrige 9 Weg-AB-Punkte | ≤ 0,278 % | — | — |

- **Commit:** Modellcode-Schlüssel `c824a19015e3112f` (`calion/` + `configs/paper_2/`) gilt für alle Stufe-1c-Punkte (Queue-Start-Log; identisch zu Tag `e247469`).
  Das Queue-Skript wurde während des Laufs geändert (`988fcde`, `d091a0b` am 11-17, `680e622` am 11-19); welcher Punkt unter welchem Skriptstand lief, ist **nicht je Punkt belegt**.
- **Zweiter Kandidat:** AC-Scheduler auf `Loc_TES_Study_P2` (`Planing-Framework-for-Heat/output/_ac/`): Datei `PAUSE` vom 11-06, `scheduler.log` bis
  **11-20 11:46** „PAUSED … solves=0 pending=8“, danach nichts. Läuft nicht. Laut Auftrag Teil 3.3 ohne neue Freigabe tabu.
- `repaired_start` (SB-HK0-Hubs, 4 h MIP): `repaired.cmd` scheiterte am Quoting („C:\Program“), laufen konnte nur Stufe A (LP-Prüfung, WP0-T146-hub, 1.226 s, rc 0). Die 4-h-Läufe wurden nicht gerechnet.

### 0.4 Freigaben und Stand der Fragen
- `v12/REPORT_v12.md` endet mit „Stand 2026-11-16 13:20“ (Stufe 1c gestartet). Für 11-17 bis 11-20 gibt es **keinen Reporttext**, nur Commits und das Queue-Log.
- **Stufe 1c vollständig: 20/20 Zeilen** in `runs_v12.csv` (MM 10, SB-HK0 5, SB-HK2 5). Status: 6 optimal, 14 maxTimeLimit. `balance_status` ok 20/20, max |R| = 5,4·10⁻⁷ MW (berechnet).
- **4 Punkte über Toleranz** (SB 0,10 %, MM 0,20 %), `point_status = imprecise`:

| Punkt | Breite | Entscheidung |
|---|---|---|
| SB-HK0-WP0-T146-hub | 0,164 % | Autor 2026-11-19: bleibt ungenau, „Methode und Toleranzen abgeschlossen“ (`runs_log.py`, `NOTES`) |
| SB-HK0-WP8-T146-hub | 0,198 % | wie oben |
| SB-HK2-WP0-T0-none | 0,146 % | **keine Entscheidung gefunden** |
| SB-HK2-WP8-T0-none | 0,149 % | **keine Entscheidung gefunden** |

- **HK2-Mechanismus (Rücklauf, Spreizung, Massenstromgrenze, KWK):** Rohdaten existieren, **kein Reporttext, Erzeugungsskript nicht im Repo**:
  `output/v12/_hk2_mech/mechanism.json` (11-19 14:51) und `feeder_trl_sensitivity.json` (15:40). Die Daten gehören zu Stufe 1c (Gaskesselwärme SB-WP0: 58.900,72 MWh HK0 und 67.950,79 MWh HK2, identisch zur CSV).
  Inhalt, **belegt aus der Datei, nicht neu berechnet**:

| Größe | SB HK0 | SB HK2 | MM HK0 | MM HK2 |
|---|---|---|---|---|
| T_VL mittel [°C] | 99,9 (87,4–124,4) | 70,2 (60,0–96,4) | 82,5 | 71,6 |
| T_RL | 61,5 (35,4–72,5) | **45,0 konstant** | 63,6 konstant | **51,0 konstant** |
| Spreizung mittel [K] | 38,3 | 25,2 | 18,9 | 20,6 |
| Stunden ≥ 1 Leitung > 99 % m_max (WP0) | 298 | **4.608** | 0 | 0 |
| Netzverluste [MWh/a] (WP0) | 19.667 | 13.245 | 2.425 | 1.968 |
| Gaskesselwärme [MWh/a] (WP0) | 58.901 | 67.951 | 210,6 | 167,7 |

  - SB-HK2 gesättigt: `ava_to_ost` 3.186 h, `bmhkw_to_ost` 3.024 h, `gtost_to_ost` 168 h.
  - **KORREKTUR 2026-12-02:** Hier stand zuerst, HKW/Kessel/P2H liefen in diesen Stunden mit 5,0 / 2,1 + 2,3 / 0,7 MW „gegen praktisch 0 in HK0-Sättigungsstunden“. Der Vergleich war falsch (HK2-Stunden gegen die anderen 298 HK0-Stunden). Richtig ist der Vergleich **derselben** Stunden: HKW +1,8, Kessel +1,7, P2H +0,2 MW; AVA −4,2 MW. Siehe `HK2_Herleitung.md` Abschnitt 4.
  - Rücklauf-Sensitivität der Einspeiseleitungen (`feeder_trl_sensitivity.json`): `ava_to_ost` überschreitet bei T_RL = 45 °C die Massenstromgrenze an 3.482 h (Defizit 24,4 GWh), bei 30 °C an 0 h.
  - KWK Strom/Wärme: **MM fix 0,50** in beiden HK (70,43/140,86 und 67,76/135,53). **SB im Aggregat 0,362 (HK0) gegen 0,350 (HK2)** (CSV, berechnet).
    Die Konfiguration setzt je Anlage **konstante** `el_eff` (HKW 0,177, GTOST 0,36, BMHKW 0,177; `configs/paper_2/Stadtbach_topo.yaml:552/570/583`) → **kein temperaturabhängiges Strom/Wärme-Verhältnis je Anlage (belegt, Konfiguration)**.
    Die Aggregatänderung ist damit Anlagenmix (abgeleitet, nicht einzeln nachgerechnet).
- **Widerspruch, aufgelöst:** Report 11-16 sagt „HK2 hydraulisch fahrbar, 0 Stunden über 97 % m_max, kleinste Reserve 1,03 K“. `mechanism.json` zeigt dagegen bis 100 % Auslastung der Einspeiseleitungen in **4.608 h** (SB-HK2).
  **Belegt (Docstring `scripts/paper_2/scenario_runner.py:1608-1617`):** `_hk2_hydraulic_check` prüft nur Leitungen mit Lastfluss, die von `network.primary_producer` aus entlang from→to erreichbar sind, und rechnet „Generation downstream is not credited“.
  Die gesättigten Einspeiseleitungen (`ava_to_ost`, `bmhkw_to_ost`, `gtost_to_ost`) liegen außerhalb dieses Prüfumfangs (Zuordnung der drei Leitungen zum Erreichbarkeitsbaum nicht einzeln nachvollzogen).
  **Folge für das Paper:** „HK2 hydraulisch fahrbar“ nur mit dem Zusatz „für die Lastleitungen ab dem Haupterzeuger“; für die Einspeiseleitungen ist HK2 im SB-Netz in 4.608 h an der Grenze.

### 0.5 Lizenz und Platte
- Gurobi: akademische WLS-Lizenz 2602149 verfügbar. Testmodell mit 3.000 Binärvariablen (über der Größengrenze der freien Lizenz) in 0,24 s optimal (gurobipy 13.0.2). Frühere Verweigerungen (11-17/18, „WLS overage“) vermutlich durch gleichzeitige Sitzungen; nicht belegt.
- Platte: `C:` 388 GB frei (2,0 TB, 82 %). `D:` 0 GB frei (4,7 GB belegt), nicht genutzt.

## Teil 1 — Sichern (erledigt)
- `git push origin p2_v9_consolidation` → „Everything up-to-date“.
- `git push origin refs/tags/p2-v12-stufe1 refs/tags/p2-v12-stufe1b refs/tags/p2-v12-stufe1c` → drei neue Tags. Kein `--tags`, kein Force. Prüfung `git ls-remote`: `2fe873f…`, `24d7a18…`, `e247469…` stehen auf origin.
- Uncommittete Änderung: nur CSV (Dokument, kein Modellcode) → kein WIP-Branch. `output/`: nichts gelöscht.

## Teil 2 — Konsistenz (Gate)
`git diff --stat p2-v12-stufe1c HEAD -- calion/models configs/paper_2 scripts/paper_2`:
- `calion/models`: **leer**. `configs/paper_2`: **leer**.
- `scripts/paper_2`: **4 Dateien, +198/−9**, alle Orchestrierung oder Reporting, keine Netzphysik:
  - `v12/stufe1c_queue.py` (+86/−8): Wiederholung nach Lizenzverweigerung, Fortsetzung nach abgelehntem Vollstart (nur Binärwerte), Wiederherstellung eines fertigen Erstdurchgangs;
  - `v12/weg_ab.py` (+9/−1): Neustart-Fix, ein fertiger Block aus `months/_first_pass` zählt als Zweitdurchgang statt eines dritten;
  - `v12/runs_log.py` (+39): Punktintervall = beste UB/LB über alle gültigen Ganzjahresläufe des Punkts, Notizen für die SB-HK0-Hubs;
  - `v12/repaired_start.py` (+64, neu).
- **Bewertung:** Wörtlich ist der Diff nicht leer, also STOPP und Meldung. Inhaltlich berührt er kein Modell. `weg_ab.py` ist aber der Methodentreiber von Weg AB. Vor einem Weg-AB-Neustart bitte bestätigen, dass die vier Dateien zulässig sind.
- Pflichttests: Ausrichtungstest — für den **aktuellen** Modellcode-Schlüssel `c824a19015e3112f` liegt ein bestandener Test vor (12/12, Head `91df70e`; `align_test.require()` liefert den Schlüssel, nur lesend geprüft). **Nicht neu gelaufen** (kein Modellwechsel, kein Neustart). Systembilanz R(t): aus der CSV 20/20 ok (berechnet), nicht neu gelaufen. Testmodell der Festauslegung: **nicht ausgeführt**.

## Teil 3 — Fortsetzen
**Nichts gestartet.** Es gibt keinen gestoppten Punkt und die freigegebene Warteschlange ist leer. Nach der stehenden Regel melde ich das hiermit sofort.

## Rückfragen / Freigaben nötig
1. **Was war der gestoppte Lauf?** Kampagne: nichts offen. `Loc_TES_Study_P2`-AC-Scheduler: pausiert seit 11-06, tabu. Die laufenden Prozesse in Sitzung 2 gehören `lxj`.
2. **Nächste Arbeit** (jeweils neue Freigabe nötig): (a) Neurechnung oder Akzeptanz von SB-HK2-WP0-T0 und SB-HK2-WP8-T0 (0,146 / 0,149 %); (b) Änderung der HK2-Rücklaufreihe (45 °C SB, 51 °C MM) — die Sensitivitätsdatei deutet auf starken Einfluss; (c) Stufe 2.
3. **Commit** von `runs_v12.csv` (20. Punkt), `v13_Neustart.md` und diesem Report auf `p2_v9_consolidation`? Empfehlung ja.
4. **Endtabelle (Ablieferung):** fällig, weil Stufe 1c fertig ist. `scripts/paper_2/v12_eval.py` und `v12/tables/` existieren noch nicht. Teil E definiert S und I_S (Intervall-Formel mit Unit-Test), aber **nicht die Aufteilung des Speicherwerts** in Betriebseinsparung / Speicher-Annuität / Anbindungs-Annuität. Die CSV hat nur `cost_Capex_cost_EUR` gesamt und `cost_Storage_installation_cost_EUR`. Bitte die Zuordnung der Kostenzeilen bestätigen; die Berechnung braucht keinen Solver.
5. **HK2-Leseaufgaben:** Rohdaten liegen vor, Widerspruch und KWK-Frage sind in 0.4 geklärt. Offen ist nur der Reporttext mit Herleitung des HK2-Rücklaufs aus `configs/paper_2/scenarios.yaml` (Stufenwert `T_RL_c`: Zeile 51 = 51,0 °C MM, Zeile 70 = 45,0 °C SB; belegt) und die Quelle der HK2-Vorlaufreihe; das ist reine Leseaufgabe, ich schreibe sie, sobald Punkt 1 geklärt ist.

## Freigaben und Beschlüsse (Lukas, 2026-12-02, nach Teil 0 + 1)

1. **Gestoppter Lauf:** Für Paper 2 nichts neu zu starten. Fremde Prozesse (Konto `lxj`) und der AC-Scheduler bleiben unberührt.
2. **Commit:** CSV (20. Punkt), Prompt und Report v13 sind committet und gepusht. Der Commit `3b79fc8` („edits“, 2026-12-02 22:00) stammt von Lukas; `origin/p2_v9_consolidation` = `3b79fc8` (`git ls-remote`).
3. **SB-HK2-WP0-T0 (0,146 %) und SB-HK2-WP8-T0 (0,149 %):** als **imprecise akzeptiert, nicht neu gerechnet.** Begründung des Autors: nicht entscheidungsrelevant, die Speicherwerte unter HK2 sind trotz dieser Breiten aufgelöst.
   Nachgerechnet aus `runs_v12.csv` (S = [LB_0 − UB_A ; UB_0 − LB_A], WP8 als Basis): **Hub [−165,5 ; −121,0] k€/a, Quelle [−249,4 ; −195,2] k€/a** → deckt sich mit den Zahlen des Autors; beide Intervalle enthalten die 0 nicht.
4. **HK2-Rücklaufreihe:** keine Änderung. Herleitung (nur lesen) in `HK2_Herleitung.md`, Tabellen in `hk2_mechanism_tables.md`, Skript `scripts/paper_2/v12/hk2_mechanism.py`.
5. **Stufe 2:** noch nicht.
6. **`v12_eval.py`:** jetzt bauen, ohne Solver. Die Vorgaben fehlten in der Nachricht (sie endete bei „Vorgaben unten.“); gebaut nach Teil E von `v12_Bilanzfix.md` und dem v13-Auftrag, siehe Nachtrag.

## Nachtrag 2026-12-02 (abends) — HK2-Herleitung, `v12_eval.py`, Befund Preisansatz

### Geliefert (alles ohne Solver, nichts committet)
| Datei | Inhalt |
|---|---|
| `docs/paper_2/agent_reports/v13/HK2_Herleitung.md` | Formeln mit Datei:Zeile, Spreizung je Netz, Einspeiseleitungen an der Grenze, Erzeuger, Netzverluste |
| `docs/paper_2/agent_reports/v13/hk2_mechanism_tables.md` | vollständige Tabellen A–F (erzeugt) |
| `scripts/paper_2/v12/hk2_mechanism.py` | Erzeugungsskript (ersetzt das fehlende), liest nur Ergebnisdateien |
| `scripts/paper_2/v12_eval.py` | Auswertung nach Teil E; Selbsttest eingebaut |
| `docs/paper_2/agent_reports/v12/tables/` | `t1_saving_S` … `t6_breakeven_pricing_probes` (CSV) und `tables.md` |
| `tests/v12/test_v12_eval.py` | 5 Tests, **5 grün** (I_S-Vorzeichen, deine S-Intervalle, Annuität gegen Kostenzeilen, Aufteilung konsistent) |

Der Ausrichtungsschlüssel `c824a19015e3112f` bleibt gültig (`align_test.require()` geprüft): Die neuen Dateien liegen außerhalb von `calion/`, `configs/paper_2/` und `scenario_runner.py`.
**Die Vorgaben zu `v12_eval.py` kamen nicht an** (Nachricht endet bei „Vorgaben unten.“). Gebaut ist nach Teil E (Punkte 1–5, 7) und dem v13-Auftrag; Punkt 6 (Break-even aus Stufe 2) nur als Stufe-1-Näherung; Entwurfsplots (PNG) fehlen.

### HK2 in einem Absatz
Vorlauf = Heizkurve k = 0,6 (`heizkurve.py:60-61`) mit Boden T_RL + 15 K; Rücklauf = gesetzter Wert 45 °C (SB) bzw. 51 °C (MM) (`scenarios.yaml:70/51`), konstant. In SB sinkt der Vorlauf um 29,7 K, der Rücklauf nur um 16,5 K → Spreizung 38,3 → 25,2 K (−34 %).
Die Wärmeleistungsgrenze der drei Einspeiseleitungen `ava_to_ost`, `bmhkw_to_ost`, `gtost_to_ost` (m_dot_max · c_p · Spreizung) fällt entsprechend (`ava_to_ost` 67,7 → 44,5 MW); sie sind in **4.608 h** (HK0: 298 h) an der Grenze, im milden Teil des Jahres (Mär–Okt). Dann fahren HKW (+1,8 MW), Gaskessel (+1,7 MW), BMHKW und P2H hoch; AVA wird um 4,2 MW gedrosselt (−21,0 GWh/a).
Netzverluste: SB −6.422 MWh/a (−32,7 %), MM −456 MWh/a (−18,8 %). Alles Weitere in `HK2_Herleitung.md`. **Korrektur:** Mein erster Vergleich der Erzeuger in den Sättigungsstunden (oben, 0.4) war falsch und ist dort korrigiert.

### Befund Preisansatz der Festauslegung (belegt)
1. **Tank.** Die Festauslegung setzt `investable = False`; damit ist `use_discrete` falsch (`geometric_storage.py:317`) und die degressive Kurve wird übersprungen (`:407`). Es gilt `α·V + β·N` (`:421`) mit α = 1.200 €/m³, β = 100.000 € je Tank (`run_export.json: tank_config`).
   - Beleg (exakt): SB-HK2-WP8-T146-hub: ΔO&M_fix 41.799,2 € ÷ 0,005 = 8.359.840 € Roh-CAPEX = 1.200 · 3.452,2 + 100.000 (= 4.242.640) + 28.200 · 146 (= 4.117.200). Alle 12 gemessenen Paare (SB und MM) stimmen auf 1 € (Spalte „Abgleich“ in `tables.md`, Test grün).
   - Die degressive Kurve (c0 = 2,5 M€ je 10.000 m³, b = 0,7) ergäbe SB 5.530 m³: 299 €/m³-äquivalent, SB 3.452 m³: 344 €/m³, MM 573 m³: 589 €/m³, MM 383 m³: 665 €/m³ (gegen 1.200 €/m³).
   - **Der Report v12 rechnet die MM-Annuität degressiv** (Abschnitt „3. Speicherannuität MM-Median-Stufe“: Tank 337.950 €, Summe ≈ 30,6 k€/a). Die Läufe berechnen 62,1 k€/a (HK0) bzw. 46,1 k€/a (HK2). Die Annahme wurde nicht gegen die Kostenzeilen abgeglichen; jetzt ist sie es.
2. **Anbindung.** `tes_power_mw` ist in keinem Design gesetzt, deshalb `power_mw_fixed = power_to_energy_ratio · E` (`scenario_runner.py:338-339`): SB 1,0 · 146 = **146 MW**, MM 0,25 · 14 = 3,5 MW. In den investierbaren Läufen ist die Leistung eine Variable mit Deckel `power_max_mw: 51,8` (eine DN600-Leitung, `storage_geometry.yaml` `per_asset.tes_sb`).
   Anbindungs-Annuität SB: 288,4 k€/a. Tatsächlich genutzte Spitze im Lauf: Hub 127 MW (Laden), Quelle 35 MW (Entladen).
3. **Zyklenstrafe** (v12-M3, bekannt, von dir am 09.11. beibehalten): Der Hilfsterm steckt mit **45–137 k€/a** im SB-Speicherwert (Hub HK2 WP8: 125,9 k€/a von [−165,5; −121,0]); in MM < 1 k€/a.

**Wirkung (berechnet; Preisproben in `t6_breakeven_pricing_probes.csv`, keine Modellergebnisse):**

| SB, WP 8 als Basis | Modell (so gerechnet) | Probe (a) Tank degressiv (exakt) | Probe (a+b) zusätzlich Anbindung auf Laufspitze (Einschluss) |
|---|---|---|---|
| HK2 Hub | [−165,5 ; −121,0] | **[+48,5 ; +93,1]** | [+86,0 ; +130,5] |
| HK2 Quelle | [−249,4 ; −195,2] | [−35,4 ; +18,8] | [+183,6 ; +237,8] |
| HK0 Hub | [−463,3 ; −397,7] | [−107,1 ; −41,6] | [−78,1 ; −12,6] |
| HK0 Quelle | [−441,0 ; −408,4] | [−84,9 ; −52,2] | [+155,4 ; +188,0] |

- **MM bleibt in allen Proben negativ** (z. B. HK2 Hub: [−44,2 ; −42,6] → Probe (a) [−22,9 ; −21,2]).
- **Break-even-Tankpreis** (Anbindung wie gerechnet, WP 8): SB-HK2 Hub **516 … 700 €/m³**, Quelle 169 … 393 €/m³; SB-HK0 Hub 4 … 173 €/m³. Modell: 1.200 €/m³, degressiv 299–344 €/m³.
- Probe (a) ist exakt, weil die feste CAPEX-Konstante den Betrieb nicht verändert. Probe (b) ist ein Einschluss: Die Laufspitze wäre eine zulässige Auslegung; eine echte Neurechnung mit begrenzter Leistung kann den Betrieb ändern.
- **Aussage zur Lesart:** Die Aussage „Speicherwerte unter HK2 sind aufgelöst“ gilt für das Modell, wie es gerechnet wurde (Hub [−165; −121] k€). Mit degressivem Tank wäre dieselbe Aussage **positiv und ebenfalls aufgelöst** ([+48; +93] k€). Das Vorzeichen hängt also an einer Preisannahme, die der Report v12 anders beschreibt, als sie gerechnet wurde.
- **Nicht entschieden, nichts geändert:** ob 1.200 €/m³ und 146 MW gewollt waren, ist deine Entscheidung. Die Läufe selbst sind davon unberührt; die Betriebsergebnisse bleiben gültig, nur die konstante Investitionsannuität je Design ändert sich. Eine Umbepreisung braucht deshalb **keine Neurechnung**, sondern nur eine feste Preisannahme für Tank und Anbindung in `v12_eval.py`.
