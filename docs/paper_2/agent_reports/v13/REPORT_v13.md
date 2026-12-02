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

  - SB-HK2 gesättigt: `ava_to_ost` 3.186 h, `bmhkw_to_ost` 3.024 h, `gtost_to_ost` 168 h. In diesen Stunden laufen im Mittel HKW 5,0 MW, Kessel 2,1 + 2,3 MW und P2H 0,7 MW (WP0) — in HK0-Sättigungsstunden praktisch 0.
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
