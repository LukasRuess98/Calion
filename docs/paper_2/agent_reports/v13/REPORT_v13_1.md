# REPORT v13.1 — Bepreisung, Endtabelle, HK2-Einordnung (2026-12-02)

Antwort auf `agent_prompts/v13_1_Bepreisung.md`. **Kein Solver gestartet.** Beweisregel: *belegt* (Datei:Zeile / Log), *berechnet* (aus gelösten Läufen, Skript `scripts/paper_2/v12_eval.py`), *vermutet*.
Alle Tabellen kommen aus `docs/paper_2/agent_reports/v12/tables/` (`endtabelle.md|csv`, `a1_tank_price.csv`, `a2_used_power.csv`, `cost_category_residuals.csv`); dort steht ein Dezimalpunkt, hier ist das Zahlenformat ins Deutsche übertragen.

## Kurzfazit

1. **Die 51,8 MW sind nicht die Grenze, die die investierbaren Läufe im Code anwenden (belegt).** 51,8 MW ist der 15-K-Wert aus `storage_geometry.yaml`; `scenario_runner.py:907-916` skaliert ihn mit ΔT/15 (SB-HK0: 94,9 MW, SB-HK2: 151,9 MW, dazu P/E×E = 146 MW). Nach Deiner Regel (51,8 MW) sind **alle vier SB-Hub-Punkte ungültig**; nach der Code-Grenze nur die beiden HK0-Hub-Punkte. **Das entscheidet über die SB-Hub-Aussage und braucht Deine Festlegung** (Rückfrage 1).
2. **Neu bepreist (Hauptvariante ii, nur gültige Punkte):** SB-Quelle mit WP lohnt sich — HK0 **[154; 187] k€/a**, HK2 **[169; 224] k€/a** (beide aufgelöst). MM lohnt sich nirgends (−14,5 bis −27 k€/a, alle aufgelöst negativ). SB-Hub: nicht entscheidbar ohne Neurechnung (die Obergrenzen unter 51,8 MW sind positiv, 145–348 k€/a, sagen also nichts).
3. **Zyklenstrafe 2 €/MWh hat keine Quelle** (Herkunft belegt, A3) → Hauptergebnis bleibt das zertifizierte Intervall mit Strafe; daneben je Punkt der Punktwert ohne Strafe. In SB-Quelle-WP8 ist die Strafe 70 (HK0) bzw. 45 (HK2) k€/a, ohne Strafe läge der Punktwert bei 243 bzw. 250 k€/a.
4. **Festauslegungspfad korrigiert** (eigener Commit `2375bca`, 10 Tests, nicht auf vorhandene Läufe angewandt): `cap_p` aus der Designdatei, Default = Grenze (SB 51,8 / MM 3,5 MW), Überschreitung wirft. **Der Tankpreis-Pfad (`geometric_storage.py:317/421`) ist nicht geändert** (nicht beauftragt, ändert `calion/models`) — Rückfrage 2.
5. **Endtabelle gebaut**; Residuum der Kostenzeilen-Zuordnung in allen 20 Läufen ≤ 5,3e-06 €, Annuitätenabgleich 12/12 (max. Abweichung 3,7e-01 €), 22 Tests grün.
6. **HK2:** Der konstante Rücklauf gilt nur für HK1/HK2; HK0 hat in SB die Messreihe 2025, in MM die Konstante 63,6 °C. `feeder_trl_sensitivity.json` stammt aus einem nie gespeicherten Inline-Snippet; ich habe den Code aus dem Sitzungsprotokoll wiederhergestellt, er **reproduziert die Datei exakt**. Plan HK2-RL: 12 Punkte ≈ 106 Maschinenstunden (SB allein ≈ 82), Voraussetzungen in C3.

## 0 — Stand und Git

| Commit | Inhalt |
|---|---|
| `93fb124` | Teil 0: alle offenen Dateien (REPORT_v13, HK2-Herleitung, hk2_mechanism*, v12_eval, Tabellen, Test) + Auftrag v13.1 |
| `2375bca` | A2.4: Festauslegungspfad (`scenario_runner.py`) + `tests/v12/test_v13_1_fixed_power.py` |
| `a6bc03c` | A+B: `v12_eval.py` neu, Tabellen, `test_v12_eval.py` umgestellt (12 Tests) |
| `23ecd62` | C2: wiederhergestellte Sonde `hk2_feeder_trl_probe.py` |

- **Konsistenz-Gate** (`git diff --stat p2-v12-stufe1c HEAD`): `calion/models` und `configs/paper_2` **leer** (Stufe-1c-Ergebnisse tragen weiter dieses Modell). Unter `scripts/paper_2` weicht jetzt zusätzlich `scenario_runner.py` ab (A2.4, auftragsgemäß; +29/−3 Zeilen).
- `scenario_runner.py` liegt in `align_test.MODEL_PATHS` → der Modellcode-Schlüssel (`c824a19015e3112f`) ist **nicht mehr gültig**. Vor jedem neuen Lauf muss der Alignment-Test erneut bestanden werden und ein neuer Tag gesetzt werden. Ich habe ihn nicht gestartet (keine Läufe).
- Nicht ausgeführt: die zwei 48-h-Solver-Tests in `test_b5_fixed_design.py` (sie würden jetzt mit 51,8 MW rechnen). Die vier Validierungstests ohne Solver laufen grün.

## A — Preisansatz Speicher

### A1 Tankpreis (degressiv statt α·V+β·N) — belegt und berechnet

Gültig ist die degressive Kurve `N·c0·((V/N)/v0)^b` (`storage_geometry.yaml`: c0 = 2,5 M€ bei v0 = 10.000 m³ = 250 €/m³, b = 0,70, β = 0 turnkey; Quelle IEA-DHC Annex XII). Der Festauslegungspfad ignoriert sie: `geometric_storage.py:317` setzt `use_discrete = self.investable and …`, ohne Investierbarkeit fällt `:407` weg und `:421` rechnet `alpha_tes·V + beta_tes·n_tanks` (1.200 €/m³ + 100 k€). Das Ergebnis je Stufe (V und N aus den gelösten Auslegungen; N = 1 überall):

| Netz | HK | V [m³] | N | ΔT_Szen. [K] | alt α·V+β·N [k€] | alt [€/m³] | degressiv [k€] | degressiv [€/m³] | Faktor alt/degr. | Annuität alt → degr. [k€/a] |
|---|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | 5.530 | 1 | 27,47 | 6.735 | 1.218 | 1.651 | 299 | 4,08 | 471,8 → 115,7 |
| SB | HK2 | 3.452 | 1 | 44,0 | 4.243 | 1.229 | 1.187 | 344 | 3,57 | 297,2 → 83,2 |
| MM | HK0 | 573 | 1 | 25,4 | 788 | 1.374 | 338 | 589 | 2,33 | 55,2 → 23,7 |
| MM | HK2 | 383 | 1 | 38,0 | 560 | 1.461 | 255 | 665 | 2,20 | 39,2 → 17,9 |

- Der alte Ansatz war 2,2- bis 4,1-mal so teuer. Der Faktor wächst mit V: die degressive Kurve wird je m³ mit V billiger (299 €/m³ bei 5.530 m³, 589 €/m³ bei 573 m³), der alte Ansatz bleibt bei rund 1.200–1.460 €/m³.
- MM wertet die Kurve bei 383–573 m³ aus, also 17–26× unter dem Ankervolumen (10.000 m³); der Exponent ist dort extrapoliert (Hinweis, keine Korrektur).
- **Pfadfehler nicht behoben.** Vorschlag (ca. 6 Zeilen, `geometric_storage.py`): im `not self.investable`-Zweig den degressiven Festpreis `N·c0·((V_fixed/N)/v0)^b` mit `N = ceil(V_fixed/unit_tank_m3)` als `capex_raw` setzen, wenn `cost_model == "degressive"`. Ändert `calion/models` und den Modell-Schlüssel; kein Lauf betroffen.

### A2 Anbindungsleistung — belegt und berechnet

Genutzte Leistung je Speicherpunkt aus der Lösung (stündliche Werte, dt = 1 h). Bepreist wird mit max(Laden + Entladen), weil das Modell **einen** gemeinsamen Port annimmt (`geometric_storage.py:665-666`, `Qc + Qd ≤ cap_p`); nach max(Laden, Entladen) allein wäre die Spitze in SB-HK2-Quelle 35,1 statt 42,3 MW.

| Punkt | bepreist wie gerechnet [MW] | max. Laden [MW] | max. Entladen [MW] | max. Laden+Entladen [MW] | Grenze Auftrag [MW] | Stunden über Grenze (Laden / Entladen / gesamt) | **gültig (Auftrag)** | Code-Grenze investierbar [MW] | gültig (Code-Grenze) |
|---|---|---|---|---|---|---|---|---|---|
| SB-HK0-WP0-T146-hub *imprecise* | 146,0 | 130,7 | 68,2 | 130,7 | 51,8 | 191 / 21 / 212 | **NEIN** | 94,9 | NEIN |
| SB-HK0-WP8-T146-hub *imprecise* | 146,0 | 131,3 | 63,8 | 131,3 | 51,8 | 164 / 9 / 173 | **NEIN** | 94,9 | NEIN |
| SB-HK0-WP8-T146-source | 146,0 | 8,0 | 24,4 | 24,9 | 51,8 | 0 / 0 / 0 | **ja** | 94,9 | ja |
| SB-HK2-WP0-T146-hub | 146,0 | 120,2 | 94,4 | 120,2 | 51,8 | 253 / 79 / 332 | **NEIN** | 146,0 | ja |
| SB-HK2-WP8-T146-hub | 146,0 | 127,0 | 99,5 | 127,0 | 51,8 | 214 / 68 / 282 | **NEIN** | 146,0 | ja |
| SB-HK2-WP8-T146-source | 146,0 | 8,0 | 35,1 | 42,3 | 51,8 | 0 / 0 / 0 | **ja** | 146,0 | ja |
| MM-HK0-WP0-T14-hub | 3,5 | 3,1 | 1,2 | 3,1 | 3,5 | 0 / 0 / 0 | **ja** | 3,5 | ja |
| MM-HK0-WP1-T14-hub | 3,5 | 3,2 | 1,2 | 3,2 | 3,5 | 0 / 0 / 0 | **ja** | 3,5 | ja |
| MM-HK0-WP1-T14-source | 3,5 | 0,2 | 1,1 | 1,1 | 3,5 | 0 / 0 / 0 | **ja** | 3,5 | ja |
| MM-HK2-WP0-T14-hub | 3,5 | 3,2 | 1,2 | 3,2 | 3,5 | 0 / 0 / 0 | **ja** | 3,5 | ja |
| MM-HK2-WP1-T14-hub | 3,5 | 3,0 | 1,2 | 3,0 | 3,5 | 0 / 0 / 0 | **ja** | 3,5 | ja |
| MM-HK2-WP1-T14-source | 3,5 | 0,2 | 1,0 | 1,0 | 3,5 | 0 / 0 / 0 | **ja** | 3,5 | ja |

**Ergebnis nach Deiner Regel (51,8 MW):**
- **Gültig:** alle sechs MM-Punkte (Spitze ≤ 3,3 MW bei 3,5 MW), SB-HK0-Quelle (24,9 MW) und SB-HK2-Quelle (42,3 MW).
- **Ungültig (A2.3), nicht neu bepreist:** SB-HK0-WP0-Hub (212 h, max. 130,7 MW), SB-HK0-WP8-Hub (173 h, 131,3 MW), SB-HK2-WP0-Hub (332 h, 120,2 MW Laden, 94,4 MW Entladen), SB-HK2-WP8-Hub (282 h, 127,0 MW Laden, 99,5 MW Entladen). Die Laden-Spitzen liegen beim 2,3- bis 2,5-fachen der Grenze.
- Die SB-Quelle-Punkte laden nur über den WP-Heißkanal (max. 8,0 MW = WP-Größe) und entladen bis 24–35 MW; deshalb bleiben sie unter 51,8 MW.

**Abweichung der Grenze (belegt):** In den investierbaren Läufen gilt nicht 51,8 MW. `scenario_runner.py:889-916` (v9 E2) skaliert `power_max_mw` mit ΔT_Szenario/15, solange keine `CALION_TES_POWER_MAX` gesetzt ist. Die Logs der Stufe-1c-Läufe zeigen es: `tes_sb hydraulic connection cap rescaled 51.8 -> 94.9 MW (… delta_T=27.47K)` (SB-HK0) und `-> 151.9 MW (… delta_T=44.00K)` (SB-HK2). Zusammen mit `cap_p ≤ P/E·E = 146 MW` ist die Code-Grenze bei E = 146 MWh also **94,9 MW (HK0) und 146 MW (HK2)**. Unter dieser Lesart sind die beiden HK0-Hub-Punkte weiter ungültig (131 MW > 94,9), die beiden HK2-Hub-Punkte aber gültig (≤ 127 MW). Die Begründung im Code (AE1-Kommentar in `storage_geometry.yaml`: „the cap follows the same dT“) ist intern konsistent, die 51,8 MW aus Deinem Auftrag stammen dagegen vom 15-K-Mindestwert (DN600, 824 kg/s, 3 m/s). Welche Grenze physikalisch gelten soll, kann ich nicht aus dem Code entscheiden.

**Entscheidungshilfe, kein Ergebnis der Tabelle.** Eine Neubepreisung der ungültigen Punkte unterbleibt. Der Lauf mit 146 MW Anbindung ist eine Relaxation des Betriebs unter 51,8 MW: die Einschränkung kann den Betrieb nur verteuern, nie verbilligen. Die obere Intervallgrenze der Variante (iii) ist daher eine **Obergrenze** des Speicherwerts bei 51,8 MW (die untere Grenze wäre nicht gültig):

| Netz | HK | WP [MW] | genutzte Spitze [MW] | Stunden > 51,8 | Obergrenze S_T bei 51,8 MW [k€/a] (kein Ergebnis) |
|---|---|---|---|---|---|
| SB | HK0 | 0 | 130,7 | 212 | 180,1 |
| SB | HK0 | 8 | 131,3 | 173 | 144,5 |
| SB | HK2 | 0 | 120,2 | 332 | 348,0 |
| SB | HK2 | 8 | 127,0 | 282 | 279,1 |

Alle Obergrenzen sind positiv; ob der Hub bei 51,8 MW überhaupt lohnt, entscheidet erst die Neurechnung mit festem `cap_p` (nicht gestartet, Rückfrage 3).

### A2.4 Festauslegungspfad — Commit `2375bca`

- `_fixed_tes_power_mw()` (`scenario_runner.py`): Wert aus `tes_power_mw` der Designdatei; ohne Angabe **min(P/E·E, `per_asset.<tes>.power_max_mw`)** (SB 51,8 / MM 3,5 MW) statt P/E·E allein (SB 146 MW); ein Wert über der Grenze oder ≤ 0 wirft `ValueError`.
- Die Grenze liest die Funktion aus `storage_geometry.yaml` (den 15-K-Wert 51,8), nicht den ΔT-skalierten; so setzt sie Deine Vorgabe um. Folge: Der Pfad ist strenger als der investierbare Pfad (für SB-HK0 94,9 / HK2 146 MW). Falls Du die Code-Grenze willst, ist es eine kleine Änderung (die skalierte Grenze steht zu diesem Zeitpunkt schon in `a["power_max_mw"]`).
- 10 Tests ohne Solver (`tests/v12/test_v13_1_fixed_power.py`), grün. Vorhandene Läufe und Designdateien bleiben unverändert.

### A3 Zyklenstrafe 2 €/MWh — Herkunft belegt, keine Quelle

- Eingeführt am **2026-05-04** mit `47a44fa` („edits for validation“) in den Paper-1-Konfigurationen (`Memmingen_L3_MILP.yaml`): Kommentar *„wear deterrent; HP arbitrage needs spread > 4 €/MWh_th round-trip“*; im Code (`component_assembler.py:1354-1373`): *„Cycling cost (wear + spurious-arbitrage deterrent) … Keeps arbitrage honest“*. Beide ohne Quelle.
- In die Paper-2-Basis-Konfigurationen kam der Wert am **2026-08-07** mit `2a971f2` (`Stadtbach_topo.yaml:836`, `Memmingen_P2_base.yaml:560`), ebenfalls ohne Quelle.
- Selbst dokumentiert als Modellparameter ohne Quelle: Label in `cost_breakdown.json` (*„2 EUR/MWh ohne Quelle, v12-M3“*), REPORT_v12 v12-M3 (Entscheidung Lukas 2026-11-09: beibehalten, Quelle wird gesucht). Eine Quelle für „Verschleiß/Pumpen“ habe ich in Code, Configs und Reports nicht gefunden.
- **Einordnung:** keine belegte variable Betriebskost → numerische Regularisierung. Hauptergebnis bleibt das Intervall **mit** Strafe; je Punkt steht die Punktschätzung **ohne** Strafe daneben (= UB_ref − UB_T + Strafe; sie nimmt dieselbe Lösung, ein Optimierer ohne Strafe könnte den Speicher mehr nutzen, der Wert ist daher eher eine Untergrenze für den strafenfreien Wert). Die Strafe steht als eigene Spalte in der Endtabelle (`endtabelle.csv`, Tabelle E1).

| Netz | HK | Standort | WP | Strafe [k€/a] | B (mit Strafe, Intervall) | S_T mit Strafe (ii) | S_T ohne Strafe (Punkt, ii) |
|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 0 | 97,0 | [337,5; 398,1] | n/a (ungültig) | n/a |
| SB | HK0 | hub | 8 | 89,3 | [297,0; 362,5] | n/a (ungültig) | n/a |
| SB | HK0 | source | 8 | 70,1 | [319,2; 351,9] | [154,3; 186,9] | 243,2 |
| SB | HK2 | hub | 0 | 136,8 | [494,9; 533,5] | n/a (ungültig) | n/a |
| SB | HK2 | hub | 8 | 125,9 | [420,1; 464,7] | n/a (ungültig) | n/a |
| SB | HK2 | source | 8 | 45,2 | [336,2; 390,4] | [169,4; 223,6] | 250,3 |
| MM | HK0 | hub | 0 | 0,4 | [11,0; 11,4] | [-18,9; -18,5] | -18,3 |
| MM | HK0 | hub | 1 | 0,4 | [2,5; 3,9] | [-27,4; -26,0] | -26,7 |
| MM | HK0 | source | 1 | 0,8 | [4,7; 6,1] | [-21,1; -19,7] | -20,0 |
| MM | HK2 | hub | 0 | 0,3 | [9,1; 9,5] | [-15,2; -14,8] | -14,7 |
| MM | HK2 | hub | 1 | 0,3 | [1,9; 3,6] | [-21,8; -20,2] | -20,8 |
| MM | HK2 | source | 1 | 0,7 | [4,2; 5,4] | [-15,6; -14,5] | -14,2 |

- In SB macht die Strafe 12–28 % von B aus (bezogen auf die Intervallmitte von B; Hub-Punkte wie gerechnet, ungültig). In MM liegt sie unter 1 k€/a.
- Der zertifizierte Ergebnisbefund (SB-Quelle lohnt, MM nicht) ändert sich durch die Strafe nicht, nur die Größe: ohne Strafe läge SB-HK0-Quelle bei 243, SB-HK2-Quelle bei 250 k€/a (Punkt).

## B — Endtabelle

Vollständig in `docs/paper_2/agent_reports/v12/tables/endtabelle.md|csv` (je Punkt und Preisvariante, mit E3 Kennzahlen: B je MWh Kapazität und entladen, direkt/Vorwärmung, Zyklen, Spitze, Break-even-Tankpreis). Hier die Hauptergebnisse.

**Prüfungen (berechnet):**
- Zuordnung der Kostenzeilen: 23 Spalten, jede genau einer Kategorie (Investition → Speicher/Anbindung/sonst, Betrieb, Strafe); Tabelle E5 in `endtabelle.md`. **Residuum** Σ Kategorien − Zielfunktion über alle 20 Läufe: max. 5,3e-06 €.
- **Investition sonst** (HP, EK, Rohr) ist zwischen jedem Speicherlauf und seiner Referenz identisch (< 1 €): die Aufteilung A_tank/A_conn ist exakt.
- **B ist preisunabhängig** (derselbe Betrieb) und gleich in allen drei Varianten; S_T + A_tank + A_conn = B auf 1e-6 €.
- Tests: `tests/v12/test_v12_eval.py` (12) + `test_v13_1_fixed_power.py` (10, inkl. Parametrisierung) = 22 grün.

### B1/B3 Speicherwert, Hauptvariante (ii) und alle drei Varianten

Variante (ii) = Tank degressiv + Anbindung = genutzte Höchstleistung (Hauptvariante fürs Paper); (iii) = Tank degressiv + Anbindung an der Grenze (SB 51,8 MW, MM 3,5 MW); (i) = wie gerechnet. k€/a, Intervalle aus UB/LB.

**Tabelle 1 — Hauptvariante (ii): Aufteilung und Speicherwert**

| Netz | HK | Standort | WP | Status | A_tank | A_conn | Strafe | B (Betriebseinsparung) | **S_T** | Urteil | S_T ohne Strafe (Punkt) | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 0 | ungültig (>51,8 MW) |  |  | 97,0 | [337,5; 398,1] | **n/a** | ungültig |  | ja |
| SB | HK0 | hub | 8 | ungültig (>51,8 MW) |  |  | 89,3 | [297,0; 362,5] | **n/a** | ungültig |  | ja |
| SB | HK0 | source | 0 | Ecke (analytisch) | 115,7 | 49,3 | 0,0 | [-21,7; 21,7] | **[-186,6; -143,3]** | Speicher lohnt nicht | -164,9 |  |
| SB | HK0 | source | 8 | ok | 115,7 | 49,3 | 70,1 | [319,2; 351,9] | **[154,3; 186,9]** | Speicher lohnt | 243,2 |  |
| SB | HK2 | hub | 0 | ungültig (>51,8 MW) |  |  | 136,8 | [494,9; 533,5] | **n/a** | ungültig |  | ja |
| SB | HK2 | hub | 8 | ungültig (>51,8 MW) |  |  | 125,9 | [420,1; 464,7] | **n/a** | ungültig |  | ja |
| SB | HK2 | source | 0 | Ecke (analytisch) | 83,2 | 83,6 | 0,0 | [-36,2; 36,2] | **[-203,0; -130,6]** | Speicher lohnt nicht | -166,8 | ja |
| SB | HK2 | source | 8 | ok | 83,2 | 83,6 | 45,2 | [336,2; 390,4] | **[169,4; 223,6]** | Speicher lohnt | 250,3 | ja |
| MM | HK0 | hub | 0 | ok | 23,7 | 6,2 | 0,4 | [11,0; 11,4] | **[-18,9; -18,5]** | Speicher lohnt nicht | -18,3 |  |
| MM | HK0 | hub | 1 | ok | 23,7 | 6,2 | 0,4 | [2,5; 3,9] | **[-27,4; -26,0]** | Speicher lohnt nicht | -26,7 |  |
| MM | HK0 | source | 0 | Ecke (analytisch) | 23,7 | 2,1 | 0,0 | [-0,2; 0,2] | **[-26,0; -25,6]** | Speicher lohnt nicht | -25,8 |  |
| MM | HK0 | source | 1 | ok | 23,7 | 2,1 | 0,8 | [4,7; 6,1] | **[-21,1; -19,7]** | Speicher lohnt nicht | -20,0 |  |
| MM | HK2 | hub | 0 | ok | 17,9 | 6,4 | 0,3 | [9,1; 9,5] | **[-15,2; -14,8]** | Speicher lohnt nicht | -14,7 |  |
| MM | HK2 | hub | 1 | ok | 17,9 | 5,9 | 0,3 | [1,9; 3,6] | **[-21,8; -20,2]** | Speicher lohnt nicht | -20,8 |  |
| MM | HK2 | source | 0 | Ecke (analytisch) | 17,9 | 2,0 | 0,0 | [-0,2; 0,2] | **[-20,0; -19,6]** | Speicher lohnt nicht | -19,8 |  |
| MM | HK2 | source | 1 | ok | 17,9 | 2,0 | 0,7 | [4,2; 5,4] | **[-15,6; -14,5]** | Speicher lohnt nicht | -14,2 |  |

**Tabelle 2 — drei Preisvarianten nebeneinander (Speicherwert S_T)**

| Netz | HK | Standort | WP | genutzte Spitze [MW] | S_T (i) wie gerechnet | S_T (ii) **Haupt** | S_T (iii) Grenze | P (ii) / (iii) [MW] | imprecise |
|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 0 | 130,7 (ungültig) | [-422,7; -362,2] | **n/a** | n/a | n/a | ja |
| SB | HK0 | hub | 8 | 131,3 (ungültig) | [-463,3; -397,7] | **n/a** | n/a | n/a | ja |
| SB | HK0 | source | 0 |  | [-781,9; -738,6] | **[-186,6; -143,3]** | [-239,7; -196,4] | 24,9 / 51,8 |  |
| SB | HK0 | source | 8 | 24,9 | [-441,0; -408,4] | **[154,3; 186,9]** | [101,2; 133,9] | 24,9 / 51,8 |  |
| SB | HK2 | hub | 0 | 120,2 (ungültig) | [-90,8; -52,1] | **n/a** | n/a | n/a | ja |
| SB | HK2 | hub | 8 | 127,0 (ungültig) | [-165,5; -121,0] | **n/a** | n/a | n/a | ja |
| SB | HK2 | source | 0 |  | [-621,8; -549,4] | **[-203,0; -130,6]** | [-221,7; -149,3] | 42,3 / 51,8 | ja |
| SB | HK2 | source | 8 | 42,3 | [-249,4; -195,2] | **[169,4; 223,6]** | [150,7; 204,9] | 42,3 / 51,8 | ja |
| MM | HK0 | hub | 0 | 3,1 | [-51,1; -50,7] | **[-18,9; -18,5]** | [-19,6; -19,2] | 3,1 / 3,5 |  |
| MM | HK0 | hub | 1 | 3,2 | [-59,7; -58,2] | **[-27,4; -26,0]** | [-28,1; -26,7] | 3,2 / 3,5 |  |
| MM | HK0 | source | 0 |  | [-62,3; -61,9] | **[-26,0; -25,6]** | [-30,8; -30,4] | 1,1 / 3,5 |  |
| MM | HK0 | source | 1 | 1,1 | [-57,4; -56,0] | **[-21,1; -19,7]** | [-25,9; -24,5] | 1,1 / 3,5 |  |
| MM | HK2 | hub | 0 | 3,2 | [-37,1; -36,7] | **[-15,2; -14,8]** | [-15,7; -15,3] | 3,2 / 3,5 |  |
| MM | HK2 | hub | 1 | 3,0 | [-44,2; -42,6] | **[-21,8; -20,2]** | [-22,9; -21,2] | 3,0 / 3,5 |  |
| MM | HK2 | source | 0 |  | [-46,3; -45,9] | **[-20,0; -19,6]** | [-25,0; -24,6] | 1,0 / 3,5 |  |
| MM | HK2 | source | 1 | 1,0 | [-41,9; -40,8] | **[-15,6; -14,5]** | [-20,6; -19,4] | 1,0 / 3,5 |  |

**Lesehilfe.**
- SB-Quelle mit WP: positiv und aufgelöst in (ii) und (iii), auch bei Anbindung 51,8 MW: HK0 [101; 134], HK2 [151; 205] k€/a.
- Ecke (WP = 0 an der Quelle): TES nicht ladbar, Betriebsnutzen 0 ± Breite von TAC(0,0); S_T = −Annuität.
- MM: in jeder Variante negativ. Der Break-even-Tankpreis liegt bei 65–130 €/m³ (WP1 Quelle, WP0 Hub) gegenüber 589/665 €/m³ angesetzt; für WP1-Hub negativ (B deckt die Anbindung allein nicht).
- SB-Quelle-WP8: Break-even-Tankpreis HK0 [697; 781], HK2 [1.044; 1.269] €/m³ gegenüber 299 bzw. 344 €/m³ angesetzt (E3 in `endtabelle.md`).

### B4 Interaktionsterm I_S

**Tabelle 3** — Formel aus v12 Teil E2, I_S = TAC_W + TAC_T − TAC_0 − TAC_WT (> 0: Komplemente). k€/a. **Test:** Die Annuität des Speichers kürzt sich aus I_S heraus, wenn T- und WT-Punkt dieselbe Stufe und Anbindung tragen (`test_interaction_independent_of_annuities`); bei punktweise verschiedener Anbindung verschiebt sich I_S um genau ΔI_S = δ_T − δ_WT (Spalte). An der Quelle trägt die analytische Ecke die Auslegung des gepaarten WT-Punkts, ΔI_S ist dort exakt 0.

| Netz | HK | Standort | I_S (i) wie gerechnet | I_S (ii) Haupt | ΔI_S (ii)−(i) | I_S (iii) | Urteil | S_T bei WP=w (ii) | Hinweis |
|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | [-101,1; 25,0] | n/a | n/a | n/a | **nicht aufgelöst** | n/a | ungültig: Punkte über Anbindungsgrenze; nur (i); imprecise beteiligt |
| SB | HK0 | source | [297,6; 373,5] | [297,6; 373,5] | 0,0 | [297,6; 373,5] | **strukturell** | [154,3; 186,9] | Ecke analytisch |
| SB | HK2 | hub | [-113,4; -30,2] | n/a | n/a | n/a | **Substitute** | n/a | ungültig: Punkte über Anbindungsgrenze; nur (i); imprecise beteiligt |
| SB | HK2 | source | [300,0; 426,6] | [300,0; 426,6] | 0,0 | [300,0; 426,6] | **strukturell** | [169,4; 223,6] | imprecise beteiligt; Ecke analytisch |
| MM | HK0 | hub | [-9,0; -7,1] | [-9,0; -7,1] | -0,0 | [-9,0; -7,1] | **Substitute** | [-27,4; -26,0] |  |
| MM | HK0 | source | [4,5; 6,3] | [4,5; 6,3] | -0,0 | [4,5; 6,3] | **strukturell** | [-21,1; -19,7] | Ecke analytisch |
| MM | HK2 | hub | [-7,6; -5,5] | [-7,0; -5,0] | 0,5 | [-7,6; -5,5] | **Substitute** | [-21,8; -20,2] |  |
| MM | HK2 | source | [4,0; 5,6] | [4,0; 5,6] | -0,0 | [4,0; 5,6] | **strukturell** | [-15,6; -14,5] | Ecke analytisch |

- **Quelle: strukturell** (Ecke (0,T) analytisch; ohne WP nicht ladbar), nicht als Wechselwirkung im Betrieb zu lesen; stattdessen steht der Speicherwert bei vorhandener WP in der Spalte „S_T bei WP=w“.
- **SB-Hub: ungültig** (Punkte über der Anbindungsgrenze); nur der Wert „wie gerechnet“ steht da, HK0 nicht aufgelöst, HK2 Substitute. Er ist unabhängig vom Preis, aber der Betrieb ist physikalisch unzulässig.
- **MM-Hub:** Substitute, in beiden HK aufgelöst; ΔI_S durch punktweise Anbindung ≤ 0,5 k€/a.

## C — HK2 einordnen (nur lesen)

### C1 Rücklauf und Vorlauf

- **Der konstante Rücklauf gilt nur für die Stufen HK1/HK2**, nicht für HK0: `scenarios.yaml` setzt `T_RL_c` nur dort (HK1: SB 50 / MM 55 °C; HK2: SB 45 / MM 51 °C; Zeilen 45/51/64/70). HK0 hat keinen Stufenwert.
- **SB-HK0: Messreihe 2025**, nicht konstant (`scenario_runner.py:710-721`, `_load_measured_sb_temperatures` → `configs/paper_2/calibration/sb_hkw_temp_vl_rl_2025_hourly.csv`): Vorlauf Mittel 99,877 °C, Rücklauf 61,529 °C (35,4 … 72,5 °C), Spreizung 38,348 K (20,0 … 64,5 K). Das Lauflog meldet *„mean VL=99.9 degC, mean RL=61.5 degC“*; die gelöste Reihe (`dispatch_hourly.csv`) ist identisch mit der Datei.
- **Passt 99,9 °C zur Spreizung 38,3 K?** Ja: 99,877 − 61,529 = 38,348 K, gerundet 38,3. Die Differenz der gerundeten Mittelwerte (99,9 − 61,5 = 38,4) ist nur ein Rundungseffekt.
- **MM-HK0:** Konstante 63,6 °C aus `Memmingen_P2_base.yaml:98` (`return_temp_c`), über `:735` als Reihe gesetzt.
- Der Vorlauf in HK0 ist in SB die Messreihe (Mittel 99,9 °C), in HK2 die Heizkurve (Mittel 70,2 °C). HK2 ändert also in SB beides: den Vorlauf um −29,7 K und den Rücklauf um −16,5 K.

### C2 `feeder_trl_sensitivity.json` — Herkunft geklärt, reproduziert

- Erzeugt am 2026-11-19 14:39:58 UTC von einer früheren Agentensitzung (`b4e31e2c`, gleiches Konto) als **Inline-Snippet** (Bash-Heredoc, nie als Skript gespeichert, im Repo nicht auffindbar).
- Ich habe den Code aus dem Sitzungsprotokoll wiederhergestellt (`scripts/paper_2/v12/hk2_feeder_trl_probe.py`, nur der Ausgabepfad parametrisiert) und laufen lassen: **die JSON-Datei wird exakt reproduziert** (Vergleich `==` wahr).
- **Was die Zahlen sind:** ein statischer Vergleich ohne Neuoptimierung. Der Wärmefluss, den die HK0-Lösung durch die Einspeiseleitung schickt, gegen die Kapazität 0,99·m_dot_max·c_p·(T_ein,HK2 − T_RL). Es sind **nicht** die gesättigten Stunden eines neu gelösten HK2-RL-Laufs. Als Hinweis auf die Richtung brauchbar, nicht als Ergebnis.

| Einspeiseleitung | m_dot_max [kg/s] | T_RL = 45 °C | T_RL = 40 °C | T_RL = 35 °C | T_RL = 30 °C |
|---|---|---|---|---|---|
| ava_to_ost | 421,6 | 3482 h / 24.422 MWh | 1010 h / 4.671 MWh | 158 h / 157 MWh | 0 h / 0 MWh |
| bmhkw_to_ost | 130,1 | 2624 h / 8.545 MWh | 1439 h / 3.176 MWh | 591 h / 463 MWh | 0 h / 0 MWh |
| gtost_to_ost | 255,0 | 322 h / 1.638 MWh | 107 h / 554 MWh | 45 h / 144 MWh | 9 h / 11 MWh |

- Bei 40 °C sinkt die Überschreitung von `ava_to_ost` von 3.482 auf 1.010 h, bei 35 °C auf 158 h; `bmhkw_to_ost` bleibt bei 591 h (35 °C), erst bei 30 °C verschwindet sie. Für den Wert von HK2-RL sind 40 und 35 °C deshalb die informativen Stufen.

### C3 Plan HK2-RL (kein Lauf)

**Variante:** HK2 mit abgesenktem Rücklauf T_RL = 40 °C und 35 °C. Der Boden T_RL + 15 K bleibt unverändert und greift nicht: max(T_VL_min, T_RL + 15) = 60 °C (SB) bzw. 66 °C (MM), weil 55/50 °C unter T_VL_min liegen. Die Vorlaufreihe ist damit identisch mit HK2, nur der Rücklauf ändert sich (Spreizung SB im Mittel 25,2 → 30,2 / 35,2 K).

**Punkte je RL-Stufe** (Gesamt 12):
- SB: WP0-T0, WP8-T0 und der bessere Speicherpunkt **WP8-T146-Quelle** (HK2 [169; 224] k€/a; die Hub-Punkte sind unter der 51,8-MW-Regel ungültig).
- MM: WP0-T0, WP1-T0 und **WP1-T14-Quelle**. In MM ist kein Speicherpunkt positiv; Hub-WP0 [−15,2; −14,8] und Quelle-WP1 [−15,6; −14,5] sind nicht unterscheidbar. Ich schlage Quelle-WP1 vor, weil dort die Referenz WP1-T0 dieselbe Auslegung trägt.

**Rechenzeit** (Stunden je Punkt, aus den Stufe-1c-Zeiten, `weg_ab.json`/`runs_v12.csv`):

| Punkt (je RL-Stufe) | Monatsfolge | Jahr (abgelehnter Start) | Jahr (wieder aufgenommen) | Summe | falls Start akzeptiert |
|---|---|---|---|---|---|
| SB WP0-T0 | 0,5 | 4,4 | 4,4 | **9,3** | 4,9 |
| SB WP8-T0 | 0,45 | 4,5 | 4,4 | **9,3** | 4,9 |
| SB WP8-T146-Quelle | ≈ 13,6 (HK0-Wert) | 4,4 | 4,4 | **≈ 22,4** | ≈ 18 |
| MM WP0-T0 (Weg A) | — | — | — | 0,8 | — |
| MM WP1-T0 (Weg A) | — | — | — | 5,1 | — |
| MM WP1-T14-Quelle (Weg AB) | 1,6 | — | 4,3 | 6,1 | — |

- Je RL-Stufe: SB ≈ 41, MM ≈ 12 → **53 Maschinenstunden**, zwei Stufen ≈ **106 Maschinenstunden**. Mit zwei Slots ≈ 53 h Laufzeit (≈ 2,2 Tage), längster Einzelpunkt ≈ 22 h; nur SB: ≈ 82 Maschinenstunden, ≈ 41 h mit zwei Slots.
- **Hauptrisiko:** die Vollstart-Ablehnung der SB-HK2-Punkte (McCormick-Ecken: Knoten-T_lo im Monatsblock 30,85 °C gegen 40,04 °C im Jahresmodell, belegt durch die Build-only-Sonde vom 19.11.). Sie hängt an der Vorlaufreihe und den Knotenschranken, nicht am Rücklauf; die Vorlaufreihe ist identisch mit HK2, deshalb tritt sie **vermutlich** wieder auf (nicht geprüft): ≈ +4,4 h je SB-Punkt. Ein Fix läge in `calion` (Schlüsseländerung), nicht freigegeben.
- **Voraussetzungen, alle nicht erfüllt:**
  1. Neue Stufen HK2-RL40/HK2-RL35 in `configs/paper_2/scenarios.yaml` (nur `T_RL_c`; k und T_VL_min/max wie HK2) — ändert den Modell-Teil, neuer Tag.
  2. 12 Designdateien mit `tes_power_mw` explizit (SB 51,8, MM 3,5).
  3. Alignment-Test für den neuen Modellcode-Schlüssel (A2.4 hat ihn geändert).
  4. Der Tank-Preispfad: neue Läufe rechnen den Tank weiter nach α·V+β·N, solange er nicht geändert ist; an den Betriebsergebnissen ändert das nichts, die Bepreisung wird danach konstant verschoben (wie hier).
  5. 50-%-Ressourcengrenze und Gurobi-Lizenz (Academic WLS, bei drei aktiven Sitzungen schon einmal verweigert, Wiederholung eingebaut).

## Rückfragen und Entscheidungen

1. **Welche Anbindungsgrenze gilt?** 51,8 MW (15-K-Wert, Dein Auftrag) oder die ΔT-skalierte Code-Grenze (SB-HK0 94,9, SB-HK2 146 MW)? Davon hängt ab, ob die SB-HK2-Hub-Punkte gültig sind (127 MW) und ob der Pfadfix die 51,8 oder die skalierte Grenze erzwingen soll.
2. **Tankpreis-Pfad** (`geometric_storage.py`, degressiver Festpreis für `investable=False`): als eigenen Commit mit Test umsetzen? Ändert Modellcode und Schlüssel, betrifft keinen vorhandenen Lauf.
3. **Neurechnung der vier SB-Hub-Punkte** mit festem `cap_p = 51,8 MW`: freigeben? ≈ 40 Maschinenstunden (HK0-WP0 ≈ 6 h, HK0-WP8 ≈ 10 h, HK2-WP0 ≈ 12 h, HK2-WP8 ≈ 12 h; geschätzt aus den Stufe-1c-Zeiten), braucht Alignment-Test und neuen Tag.
4. **HK2-RL** (Plan C3): freigeben, ganz oder nur SB (≈ 82 Maschinenstunden)?
5. Soll ich den Speicherwert im Paper als Hauptvariante (ii) führen und die Punktschätzung ohne Strafe nur im Anhang?

**Stopp.** Keine Läufe gestartet, Stufe 2 nicht begonnen, fremde Prozesse und der AC-Scheduler nicht berührt.
