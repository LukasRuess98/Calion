# HK2-Herleitung (nur gelesen und nachgerechnet, kein Solver) — Stand 2026-12-02

Beweisregel: **belegt** (Datei:Zeile), **berechnet** (aus den gelösten Jahresläufen, Skript `scripts/paper_2/v12/hk2_mechanism.py`,
vollständige Tabellen in `hk2_mechanism_tables.md`), **vermutet**. Datengrundlage: Jahreslauf (`year/`) der Stufe-1c-Punkte
WP0-T0 und WP8-T0 (SB) bzw. WP0-T0 und WP1-T0 (MM), jeweils HK0 und HK2. Es ändert sich nichts an Reihen, Configs oder Code.

## 1. Wie entstehen Vor- und Rücklauf unter HK2?

**Vorlauf an der Anlage** (Heizkurve, `calion/utils/heizkurve.py:60-61`, Konstanten `:31-32`):

    T_VL(t) = clip( T_VL_min + k · (T_VL_max − T_VL_min) · (T_heiz − T_aus(t)) / (T_heiz − T_aus_design) ,  T_VL_min , T_VL_max )
    T_heiz = 15 °C,  T_aus_design = −12 °C

| Netz | Stufe | k | T_VL_min | T_VL_max | T_RL_c | Fundstelle |
|---|---|---|---|---|---|---|
| MM | HK0 | 1,0 | 74,0 | 100,0 | — | `configs/paper_2/scenarios.yaml:36-39` |
| MM | HK2 | 0,6 | 66,0 | 100,0 | 51,0 | `scenarios.yaml:47-51` |
| SB | HK0 | 1,0 | 70,0 | 122,0 | — | `scenarios.yaml:55-58` (im Lauf durch die Messreihe ersetzt, s. u.) |
| SB | HK2 | 0,6 | 60,0 | 122,0 | 45,0 | `scenarios.yaml:66-70` |

Der Runner liest die Stufe (`scripts/paper_2/scenario_runner.py:567-574`), rechnet `T_VL_ts = compute_heizkurve(...)` (`:593-598`) mit der Außentemperatur
des Lastprofils und setzt danach einen **Boden** (`:602-605`):

    T_VL_min_effektiv = max( T_VL_min , T_RL + min_supply_delta_T_k )          min_supply_delta_T_k = 15 K
    T_VL(t) = max( T_VL(t) , T_VL_min_effektiv )

`min_supply_delta_T_k = 15,0` steht in beiden Basis-Configs (`Memmingen_P2_base.yaml:105`, `Stadtbach_topo.yaml:95`); der Default im Runner (10 K, `:603`) greift nicht.
- **HK2:** Boden = 60 °C (SB, 45 + 15) bzw. 66 °C (MM, 51 + 15) = genau T_VL_min. Der Boden ändert nichts; die kleinste Spreizung ist 15,0 K (berechnet, Tab. A).
- **MM-HK0:** Der Boden greift: 63,6 + 15 = 78,6 °C > 74 °C. Das erklärt T_VL_min = 78,6 °C und Spreizung_min = 15,0 K im HK0-Lauf (berechnet).
- Bestätigung der Formel am Maximum (SB-HK2): 60 + 0,6 · 62 · (15 − (−11,4)) / 27 = 96,373 °C = beobachtetes Maximum 96,373 °C (berechnet; die Außentemperatur −11,4 °C ist aus dem Maximum zurückgerechnet, nicht aus der Lastdatei gelesen).

**Rücklauf an der Anlage:**
- HK2 (und HK1): konstant. Der Stufenwert `T_RL_c` überschreibt `network.return_temp_c` (`scenario_runner.py:581-583`). Ohne Stufenwert gilt der Netzwert (MM 63,6 °C, `Memmingen_P2_base.yaml:98`; SB 60,0 °C, `Stadtbach_topo.yaml:93`).
- Als Reihe: `T_RL_ts = np.full(len(T_VL_ts), return_temp_c)` (`:703-709`).
- **Ausnahme SB-HK0:** gemessene Reihe 2025 für Vor- **und** Rücklauf (`:684-695`, `_load_measured_sb_temperatures`). Deshalb ist der SB-HK0-Rücklauf zeitveränderlich (35,4 … 72,5 °C), der HK2-Rücklauf nicht.
- Begründung im Code (`scenarios.yaml:45`/`:70`, Runner `:575-580`): Ein Umbau der Übergabestationen senkt den Rücklauf mit; sonst schrumpfe die Spreizung in milden Stunden auf den Boden.
  Die Werte 51 °C (MM) und 45 °C (SB) sind **gesetzte Annahmen**, nicht berechnet. Eine Herleitung aus Wärmeübertrager-Daten habe ich nicht gefunden.

**Einspeisung ins Netz:** Beide Reihen gehen als `supply_temp_dict` / `return_temp_dict` (0-basierte Schlüssel, `scenario_runner.py:720-725`) in die Netzphysik. Die Zuordnung zur Modellzeit ist seit `91df70e` Position für Position (`network_manager.py::_coerce_profile_dict`).
Entlang des Netzes sinkt der Vorlauf je Leitung um einen Knotenoffset (`network_manager.py:951-970`, Log `[T_OFFSET]` in `:956`).
Der Massenstrom je Leitung folgt aus Wärmefluss / (c_p · (T_Vorlauf,Leitung − T_RL)); die Grenze `m_dot_max` je Leitung kommt aus der Geschwindigkeitsgrenze (ρ · v_max · π/4 · (0,94 d)², gedeckelt durch `max_flow_kg_s`, laut Docstring `scenario_runner.py:1608-1617`).

## 2. Spreizung T_VL − T_RL an der Anlage [K], Mittel / Min / Max (berechnet)

| Netz | HK | T_VL [°C] | T_RL [°C] | Spreizung [K] |
|---|---|---|---|---|
| SB | HK0 | 99,9 / 87,4 / 124,4 | 61,5 / 35,4 / 72,5 | **38,3 / 20,0 / 64,5** |
| SB | HK2 | 70,2 / 60,0 / 96,4 | 45,0 / 45,0 / 45,0 | **25,2 / 15,0 / 51,4** |
| MM | HK0 | 82,5 / 78,6 / 99,4 | 63,6 / 63,6 / 63,6 | **18,9 / 15,0 / 35,8** |
| MM | HK2 | 71,6 / 66,0 / 85,9 | 51,0 / 51,0 / 51,0 | **20,6 / 15,0 / 34,9** |

- **SB:** HK2 senkt den Vorlauf im Mittel um 29,7 K, den Rücklauf aber nur um 16,5 K → Spreizung **−13,1 K (−34 %)**.
- **MM:** HK2 senkt den Vorlauf um 10,9 K und den Rücklauf um 12,6 K → Spreizung **+1,7 K (+9 %)**.
- Die Spreizung gilt für den Jahreslauf mit WP0 (T0). Mit WP8 bzw. WP1 sind die Reihen identisch (T_VL und T_RL sind Eingaben, nicht Entscheidungen).

## 3. Einspeiseleitungen an der Grenze (≥ 99 % von m_dot_max)

**Mindestens eine Leitung ≥ 99 %:** SB-HK0 **298 h**, SB-HK2 **4.608 h** (WP0; WP8: 298 / 4.578 h). MM: **0 h** in beiden Stufen.

| Leitung (SB) | m_dot_max [kg/s] | h HK0 | h HK2 (WP0) | h HK2 (WP8) |
|---|---|---|---|---|
| `ava_to_ost` (j_ava → j_ost) | 421,6 | 0 | **3.186** | 3.201 |
| `bmhkw_to_ost` (j_bmhkw → j_ost) | 130,1 | 286 | **3.024** | 2.946 |
| `gtost_to_ost` (j_gtost → j_ost) | 255,0 | 12 | **168** | 168 |
| alle übrigen (z. B. `hkw_to_hoher_weg`, `hww_to_hooverstr`) | — | 0 | 0 | 0 (größte Auslastung 0,905–0,910) |

**Mechanismus (berechnet):**
- Die Massenstromgrenze ist eine **Wärmeleistungsgrenze proportional zur Spreizung**: Kapazität = m_dot_max · c_p · (T_ein − T_RL).
- HK2 verkleinert die Spreizung (Abschnitt 2) und damit die Kapazität der Einspeiseleitungen im Jahresmittel: `ava_to_ost` **67,7 → 44,5 MW**, `bmhkw_to_ost` 20,9 → 13,7 MW, `gtost_to_ost` 40,9 → 26,9 MW.
- In den Sättigungsstunden ist die Kapazität gleich der tatsächlichen Last (`ava_to_ost` 33,1 = 33,1 MW, `bmhkw_to_ost` 10,9 = 10,9 MW): die Leitung läuft exakt an der Grenze.
- Die Sättigung tritt **im milden Teil des Jahres** auf, nicht in der Spitze (Stunden je Monat Jan…Dez: 78, 102, 294, 480, 591, 618, 588, 546, 495, 501, 225, 90). In diesen Stunden ist T_VL im Mittel 64,2 °C, die Spreizung 19,2 K und der Bedarf 50,9 MW (übrige Stunden: 76,9 °C, 31,9 K, 97,7 MW).
- Warum nicht im Winter: Im Winter steigt der HK2-Vorlauf (bis 96,4 °C), die Spreizung wächst, die Leitung hat Reserve.

## 4. Welche Erzeuger fahren in diesen Stunden hoch?

Vergleich **in denselben 4.608 Stunden** (HK2-Sättigungsstunden), HK2 gegen HK0, SB-WP0 (berechnet):

| Erzeuger | HK2 [MW] | HK0 selbe Stunden [MW] | Δ [MW] | Jahr Δ [GWh/a] |
|---|---|---|---|---|
| AVA (Abwärme, `AVA_FEED`) | 31,53 | 35,68 | **−4,15** | **−21,0** |
| GTOST | 1,67 | 2,11 | −0,44 | −5,0 |
| HKW (KWK) | 4,96 | 3,19 | **+1,77** | +8,1 |
| Kessel HWW | 2,29 | 1,30 | **+0,99** | +5,0 |
| Kessel HWS | 2,05 | 1,33 | **+0,72** | +4,0 |
| BMHKW | 9,54 | 9,10 | +0,44 | +3,2 |
| P2H | 0,71 | 0,50 | +0,22 | +0,8 |

- Die Einspeiseleitungen drosseln die billige Abwärme (AVA, GTOST). Ersatz liefern **HKW, die beiden Gaskessel, BMHKW und P2H**. Gaskessel und HKW zusammen +17,1 GWh/a.
- Mit WP8 gleiches Bild, kleiner: AVA −20,6 GWh/a, HKW +3,9, Kessel +6,8, hp_sb +8,0 GWh/a (Tab. C in `hk2_mechanism_tables.md`).
- **Korrektur zu `REPORT_v13.md` 0.4:** Dort stand, in den HK2-Sättigungsstunden liefen HKW/Kessel/P2H im Mittel 5,0 / 2,1 + 2,3 / 0,7 MW „gegen praktisch 0 in HK0-Sättigungsstunden“. Der Vergleich war falsch (er stellte HK2-Stunden gegen die anderen 298 HK0-Stunden). Richtig ist der Vergleich derselben Stunden in der Tabelle oben: Mehrleistung HKW +1,8, Kessel +1,7, P2H +0,2 MW.

## 5. Netzverluste [MWh/a]

| Netz | HK0 | HK2 | Δ | Δ % | Anteil am Bedarf HK0 → HK2 |
|---|---|---|---|---|---|
| SB (Bedarf 639.973 MWh/a) | 19.667 | 13.245 | **−6.422** | −32,7 % | 3,07 % → 2,07 % |
| MM (Bedarf 9.433 MWh/a) | 2.425 | 1.968 | **−456** | −18,8 % | 25,70 % → 20,87 % |

Kontrolle (Wärmebilanz, berechnet): SB-WP0: Δ Erzeugung −4.882 = Δ Verlust −6.422 + Δ Dump +1.541 MWh/a. Der Dump 2.067 MWh/a (HK2) stimmt mit `runs_v12.csv` (2.066,7) überein.

## 6. Was das für die Entscheidung „HK2-Rücklaufreihe“ heißt (keine Änderung vorgenommen)

- **Belegt:** Der SB-HK2-Nachteil entsteht an den drei Einspeiseleitungen im Ostarm und hängt an der **Spreizung** (T_RL = 45 °C gesetzt).
- **Berechnet:** HK2 kostet im SB-Netz gegen HK0 (gleiches Design, Intervall aus UB/LB): WP0 **+1,43 … +1,48 M€/a**, WP8 **+0,88 … +0,94 M€/a**. In MM ist HK2 nicht teurer (WP0: UB 408.455 gegen 427.560 € bei HK0, `runs_v12.csv`); die Ursache dort habe ich nicht ausgewertet (vermutet: keine Sättigung, kleinere Verluste).
- **Nicht nachgerechnet:** `output/v12/_hk2_mech/feeder_trl_sensitivity.json` (11-19, Skript fehlt) nennt für `ava_to_ost` bei T_RL = 45 °C 3.482 h über der Grenze (HK0-Fluss gegen Kapazität), bei 30 °C keine. Die Richtung ist plausibel zu Abschnitt 3; die Zahlen habe ich nicht reproduziert.
- **Offen für die Freigabe:** Ob 45 °C (SB) und 51 °C (MM) als Annahme tragen. Sie sind gesetzte Werte (`scenarios.yaml:51/70`); jede Änderung ändert die Netzphysik aller HK2-Punkte und erfordert Neurechnung. Das ist nicht freigegeben und nicht begonnen.
