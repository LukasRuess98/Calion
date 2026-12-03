# Endtabelle Stufe 1c (v13.1) — Speicherwert, Preisvarianten, Interaktion

Erzeugt von `scripts/paper_2/v12_eval.py` (ohne Solver). Alle Werte k€/a als Intervall aus den zertifizierten Schranken, sofern nicht anders angegeben. Speicherwert **S_T = TAC_ref − TAC_T**, Referenz = gleiches Design ohne Speicher (gleiche WP, gleiche HK). **B = S_T + A_tank + A_conn** (Betriebseinsparung inkl. Wirkung der Zyklenstrafe; für alle Preisvarianten gleich, weil der Betrieb unverändert bleibt). *imprecise* = Punkt über Toleranz, als ungenau akzeptiert.

**Preisvarianten:** (i) wie gerechnet (Tank 1.200 €/m³ + 100 k€, Anbindung 146 MW SB / 3,5 MW MM) · (ii) **Hauptvariante fürs Paper**: Tank degressiv, Anbindung = tatsächlich genutzte Höchstleistung max(Q_lade + Q_entlade) · (iii) Tank degressiv, Anbindung an der **ΔT-skalierten Leitungsgrenze** (51,8 MW · ΔT_TES/15 K: SB-HK0 94,86 MW, SB-HK2 151,95 MW; MM ohne Leitungsgrenze → P/E-Kopplung 3,5 MW). Neubepreisung = konstante Verschiebung beider Schranken (Betrieb unverändert). **Gültigkeit:** genutzte Spitze ≤ min(P/E · E, ΔT-skalierte Leitungsgrenze) — die Leitung begrenzt den Massenstrom, nicht die Wärmeleistung (v13.2 Entscheidung 1; die pauschalen 51,8 MW aus v13.1 waren falsch). Liegt die Spitze darüber, ist der Punkt unzulässig und wird nicht neu bepreist.

**Zyklenstrafe:** 2 €/MWh ohne Quelle (Herkunft: REPORT_v13_1 A3). Hauptergebnis ist das Intervall **mit** Strafe; daneben je Punkt die Punktschätzung **ohne** Strafe = (UB_ref − UB_T) + Strafe — eine Punktschätzung auf Basis der besten bekannten Lösungen, keine Schranke.

## E1  Hauptvariante (ii): Speicherwert und Aufteilung

| Netz | HK | Standort | WP | Status | A_tank | A_conn | Strafe | B (Betriebseinsparung) | **S_T** | Urteil | S_T ohne Strafe (Punkt) | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 0 | ungültig (>Grenze) |  |  | 97.0 | [337.5; 398.1] | **n/a** | ungültig |  | ja |
| SB | HK0 | hub | 8 | ungültig (>Grenze) |  |  | 89.3 | [297.0; 362.5] | **n/a** | ungültig |  | ja |
| SB | HK0 | source | 0 | Ecke (analytisch) | 115.7 | 49.3 | 0.0 | [-21.7; 21.7] | **[-186.6; -143.3]** | Speicher lohnt nicht | -164.9 |  |
| SB | HK0 | source | 8 | ok | 115.7 | 49.3 | 70.1 | [319.2; 351.9] | **[154.3; 186.9]** | Speicher lohnt | 243.2 |  |
| SB | HK2 | hub | 0 | ok | 83.2 | 237.4 | 136.8 | [494.9; 533.5] | **[174.3; 212.9]** | Speicher lohnt | 347.2 | ja |
| SB | HK2 | hub | 8 | ok | 83.2 | 251.0 | 125.9 | [420.1; 464.7] | **[86.0; 130.5]** | Speicher lohnt | 247.6 | ja |
| SB | HK2 | source | 0 | Ecke (analytisch) | 83.2 | 83.6 | 0.0 | [-36.2; 36.2] | **[-203.0; -130.6]** | Speicher lohnt nicht | -166.8 | ja |
| SB | HK2 | source | 8 | ok | 83.2 | 83.6 | 45.2 | [336.2; 390.4] | **[169.4; 223.6]** | Speicher lohnt | 250.3 | ja |
| MM | HK0 | hub | 0 | ok | 23.7 | 6.2 | 0.4 | [11.0; 11.4] | **[-18.9; -18.5]** | Speicher lohnt nicht | -18.3 |  |
| MM | HK0 | hub | 1 | ok | 23.7 | 6.2 | 0.4 | [2.5; 3.9] | **[-27.4; -26.0]** | Speicher lohnt nicht | -26.7 |  |
| MM | HK0 | source | 0 | Ecke (analytisch) | 23.7 | 2.1 | 0.0 | [-0.2; 0.2] | **[-26.0; -25.6]** | Speicher lohnt nicht | -25.8 |  |
| MM | HK0 | source | 1 | ok | 23.7 | 2.1 | 0.8 | [4.7; 6.1] | **[-21.1; -19.7]** | Speicher lohnt nicht | -20.0 |  |
| MM | HK2 | hub | 0 | ok | 17.9 | 6.4 | 0.3 | [9.1; 9.5] | **[-15.2; -14.8]** | Speicher lohnt nicht | -14.7 |  |
| MM | HK2 | hub | 1 | ok | 17.9 | 5.9 | 0.3 | [1.9; 3.6] | **[-21.8; -20.2]** | Speicher lohnt nicht | -20.8 |  |
| MM | HK2 | source | 0 | Ecke (analytisch) | 17.9 | 2.0 | 0.0 | [-0.2; 0.2] | **[-20.0; -19.6]** | Speicher lohnt nicht | -19.8 |  |
| MM | HK2 | source | 1 | ok | 17.9 | 2.0 | 0.7 | [4.2; 5.4] | **[-15.6; -14.5]** | Speicher lohnt nicht | -14.2 |  |

## E2  Drei Preisvarianten nebeneinander (Speicherwert S_T)

| Netz | HK | Standort | WP | genutzte Spitze [MW] | S_T (i) wie gerechnet | S_T (ii) **Haupt** | S_T (iii) Grenze | P (ii) / (iii) [MW] | imprecise |
|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 0 | 130.7 (ungültig) | [-422.7; -362.2] | **n/a** | n/a | n/a | ja |
| SB | HK0 | hub | 8 | 131.3 (ungültig) | [-463.3; -397.7] | **n/a** | n/a | n/a | ja |
| SB | HK0 | source | 0 |  | [-781.9; -738.6] | **[-186.6; -143.3]** | [-324.7; -281.4] | 24.9 / 94.86 |  |
| SB | HK0 | source | 8 | 24.9 | [-441.0; -408.4] | **[154.3; 186.9]** | [16.1; 48.8] | 24.9 / 94.86 |  |
| SB | HK2 | hub | 0 | 120.2 | [-90.8; -52.1] | **[174.3; 212.9]** | [111.5; 150.2] | 120.2 / 151.95 | ja |
| SB | HK2 | hub | 8 | 127.0 | [-165.5; -121.0] | **[86.0; 130.5]** | [36.8; 81.3] | 127.0 / 151.95 | ja |
| SB | HK2 | source | 0 |  | [-621.8; -549.4] | **[-203.0; -130.6]** | [-419.5; -347.2] | 42.3 / 151.95 | ja |
| SB | HK2 | source | 8 | 42.3 | [-249.4; -195.2] | **[169.4; 223.6]** | [-47.2; 7.1] | 42.3 / 151.95 | ja |
| MM | HK0 | hub | 0 | 3.1 | [-51.1; -50.7] | **[-18.9; -18.5]** | [-19.6; -19.2] | 3.1 / 3.50 |  |
| MM | HK0 | hub | 1 | 3.2 | [-59.7; -58.2] | **[-27.4; -26.0]** | [-28.1; -26.7] | 3.2 / 3.50 |  |
| MM | HK0 | source | 0 |  | [-62.3; -61.9] | **[-26.0; -25.6]** | [-30.8; -30.4] | 1.1 / 3.50 |  |
| MM | HK0 | source | 1 | 1.1 | [-57.4; -56.0] | **[-21.1; -19.7]** | [-25.9; -24.5] | 1.1 / 3.50 |  |
| MM | HK2 | hub | 0 | 3.2 | [-37.1; -36.7] | **[-15.2; -14.8]** | [-15.7; -15.3] | 3.2 / 3.50 |  |
| MM | HK2 | hub | 1 | 3.0 | [-44.2; -42.6] | **[-21.8; -20.2]** | [-22.9; -21.2] | 3.0 / 3.50 |  |
| MM | HK2 | source | 0 |  | [-46.3; -45.9] | **[-20.0; -19.6]** | [-25.0; -24.6] | 1.0 / 3.50 |  |
| MM | HK2 | source | 1 | 1.0 | [-41.9; -40.8] | **[-15.6; -14.5]** | [-20.6; -19.4] | 1.0 / 3.50 |  |

## E3  Kennzahlen je Speicherpunkt (Hauptvariante ii)

| Netz | HK | Standort | WP | B/MWh Kap. [€/(MWh·a)] | B/MWh entladen [€/MWh] | entladen [MWh] | davon direkt / Vorwärmung [MWh] | Zyklen/a | Spitze [MW] | Break-even Tank [€/m³] | angesetzt degr. [€/m³] | (i) alt [€/m³] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 0 | [2,312; 2,726] | [14.3; 16.8] | 23,647 | 0 / 23,647 | 162.0 | 130.7 | n/a (ungültig) | 299 | 1218 |
| SB | HK0 | hub | 8 | [2,034; 2,483] | [13.6; 16.7] | 21,765 | 0 / 21,765 | 149.1 | 131.3 | n/a (ungültig) | 299 | 1218 |
| SB | HK0 | source | 0 | n/a (Ecke) | n/a |  |  |  |  | n/a | 299 | 1218 |
| SB | HK0 | source | 8 | [2,186; 2,410] | [18.7; 20.6] | 17,056 | 1,681 / 15,375 | 116.8 | 24.9 | [697; 781] | 299 | 1218 |
| SB | HK2 | hub | 0 | [3,389; 3,654] | [14.8; 16.0] | 33,414 | 0 / 33,414 | 228.9 | 120.2 | [1,065; 1,225] | 344 | 1229 |
| SB | HK2 | hub | 8 | [2,878; 3,183] | [13.7; 15.1] | 30,759 | 0 / 30,759 | 210.7 | 127.0 | [699; 884] | 344 | 1229 |
| SB | HK2 | source | 0 | n/a (Ecke) | n/a |  |  |  |  | n/a | 344 | 1229 |
| SB | HK2 | source | 8 | [2,303; 2,674] | [30.6; 35.5] | 10,988 | 10,888 / 100 | 75.3 | 42.3 | [1,044; 1,269] | 344 | 1229 |
| MM | HK0 | hub | 0 | [785; 815] | [153.1; 159.0] | 72 | 58 / 14 | 5.1 | 3.1 | [119; 130] | 589 | 1374 |
| MM | HK0 | hub | 1 | [176; 279] | [32.1; 51.0] | 77 | 63 / 14 | 5.5 | 3.2 | [-94; -58] | 589 | 1374 |
| MM | HK0 | source | 0 | n/a (Ecke) | n/a |  |  |  |  | n/a | 589 | 1374 |
| MM | HK0 | source | 1 | [335; 434] | [29.5; 38.3] | 159 | 150 / 9 | 11.3 | 1.1 | [65; 99] | 589 | 1374 |
| MM | HK2 | hub | 0 | [648; 677] | [160.9; 168.2] | 56 | 56 / 0 | 4.0 | 3.2 | [99; 114] | 665 | 1461 |
| MM | HK2 | hub | 1 | [136; 255] | [30.0; 56.2] | 63 | 63 / 0 | 4.5 | 3.0 | [-148; -86] | 665 | 1461 |
| MM | HK2 | source | 0 | n/a (Ecke) | n/a |  |  |  |  | n/a | 665 | 1461 |
| MM | HK2 | source | 1 | [299; 383] | [26.9; 34.4] | 156 | 156 / 0 | 11.1 | 1.0 | [82; 126] | 665 | 1461 |

Break-even Tank = (B − A_conn) / ((ANF + O&M) · V): der Tankpreis, bei dem S_T = 0 wird (Anbindung wie in der Zeile; Strafe in B enthalten). Ein negativer Wert heißt: B deckt schon die Anbindung allein nicht. Die degressive Kurve ist für MM (V = 383–573 m³) 17–26× unterhalb des Ankervolumens (10.000 m³) ausgewertet (Exponent 0,7 extrapoliert).

## E4  Interaktionsterm I_S = S_WT − S_W − S_T (WP × TES)

I_S > 0: Komplemente, < 0: Substitute. Formel aus v12 Teil E2. **Unabhängig von A_tank und A_conn, solange T-Punkt und WT-Punkt dieselbe Stufe und Anbindung tragen** (die Annuitäten heben sich auf, Test `test_interaction_independent_of_annuities`). Wird die Anbindung je Punkt nach genutzter Spitze bepreist, verschiebt sich I_S um ΔI_S = A_conn(T) − A_conn(WT) (Spalte ΔI_S). **An der Quelle ist I_S strukturell** (Ecke (0,T) analytisch: ohne WP nicht ladbar); dort steht stattdessen der Speicherwert S_T bei vorhandener WP (Hauptvariante ii).

**Regel (v13.2):** I_S wird nur aus Punkten mit **gleicher Anschlussleistung** gebildet (identisches cap_p von T- und WT-Punkt; dann heben sich Tank- und Anschlussannuität exakt auf, also gilt I_S (i) = I_S bei jedem Preis). Ein ungültiger Punkt oder ungleiches cap_p liefert kein I_S; die Spalte „je Punkt bepreist (ii)“ ist nur Information.

| Netz | HK | Standort | cap_p T / WT [MW] | gleiche Anschlussleistung | **I_S (gleiche Anschlussleistung)** | Urteil | I_S je Punkt bepreist (ii) [Info] | ΔI_S (ii)−(i) | S_T bei WP=w (ii) | Hinweis |
|---|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 146.0 / 146.0 | ja | n/a | **ungültig (Spitze über Grenze)** | n/a | n/a | n/a | ungültig: Spitze über Grenze; (i) nur zur Ansicht; imprecise beteiligt |
| SB | HK0 | source | 146.0 / 146.0 | ja | [297.6; 373.5] | **strukturell** | [297.6; 373.5] | 0.0 | [154.3; 186.9] | Ecke analytisch |
| SB | HK2 | hub | 146.0 / 146.0 | ja | [-113.4; -30.2] | **Substitute** | [-127.0; -43.7] | -13.5 | [86.0; 130.5] | imprecise beteiligt |
| SB | HK2 | source | 146.0 / 146.0 | ja | [300.0; 426.6] | **strukturell** | [300.0; 426.6] | 0.0 | [169.4; 223.6] | imprecise beteiligt; Ecke analytisch |
| MM | HK0 | hub | 3.5 / 3.5 | ja | [-9.0; -7.1] | **Substitute** | [-9.0; -7.1] | -0.0 | [-27.4; -26.0] |  |
| MM | HK0 | source | 3.5 / 3.5 | ja | [4.5; 6.3] | **strukturell** | [4.5; 6.3] | -0.0 | [-21.1; -19.7] | Ecke analytisch |
| MM | HK2 | hub | 3.5 / 3.5 | ja | [-7.6; -5.5] | **Substitute** | [-7.0; -5.0] | 0.5 | [-21.8; -20.2] |  |
| MM | HK2 | source | 3.5 / 3.5 | ja | [4.0; 5.6] | **strukturell** | [4.0; 5.6] | -0.0 | [-15.6; -14.5] | Ecke analytisch |

## E6  Genutzte Spitze gegenüber der ΔT-skalierten Grenze (v13.2 B)

Spitze = max_t (Q_lade + Q_entlade) (ein gemeinsamer Anschluss, `Qc + Qd ≤ cap_p`). Leitungsgrenze = 51,8 MW · ΔT_TES / 15 K (nur SB); wirksame Grenze = min(P/E · E, Leitungsgrenze) — dort liegt die Auslegungsgrenze der investierbaren Läufe. Reserve = Grenze − Spitze.

| Netz | HK | WP | Standort | Spitze [MW] | ΔT_TES [K] | Leitungsgrenze ΔT-skaliert [MW] | P/E · E [MW] | wirksame Grenze [MW] | Reserve [MW] | Auslastung | h > Grenze | gültig | als gerechnet (cap_p) [MW] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | 0 | hub | 130.7 | 27.47 | 94.86 | 146.0 | 94.86 | -35.8 | 138 % | 71 | **NEIN** | 146.0 |
| SB | HK0 | 8 | hub | 131.3 | 27.47 | 94.86 | 146.0 | 94.86 | -36.5 | 138 % | 66 | **NEIN** | 146.0 |
| SB | HK0 | 8 | source | 24.9 | 27.47 | 94.86 | 146.0 | 94.86 | 69.9 | 26 % | 0 | ja | 146.0 |
| SB | HK2 | 0 | hub | 120.2 | 44.00 | 151.95 | 146.0 | 146.00 | 25.8 | 82 % | 0 | ja | 146.0 |
| SB | HK2 | 8 | hub | 127.0 | 44.00 | 151.95 | 146.0 | 146.00 | 19.0 | 87 % | 0 | ja | 146.0 |
| SB | HK2 | 8 | source | 42.3 | 44.00 | 151.95 | 146.0 | 146.00 | 103.7 | 29 % | 0 | ja | 146.0 |
| MM | HK0 | 0 | hub | 3.1 | 25.40 | – | 3.5 | 3.50 | 0.4 | 89 % | 0 | ja | 3.5 |
| MM | HK0 | 1 | hub | 3.2 | 25.40 | – | 3.5 | 3.50 | 0.3 | 90 % | 0 | ja | 3.5 |
| MM | HK0 | 1 | source | 1.1 | 25.40 | – | 3.5 | 3.50 | 2.4 | 30 % | 0 | ja | 3.5 |
| MM | HK2 | 0 | hub | 3.2 | 38.00 | – | 3.5 | 3.50 | 0.3 | 93 % | 0 | ja | 3.5 |
| MM | HK2 | 1 | hub | 3.0 | 38.00 | – | 3.5 | 3.50 | 0.5 | 85 % | 0 | ja | 3.5 |
| MM | HK2 | 1 | source | 1.0 | 38.00 | – | 3.5 | 3.50 | 2.5 | 29 % | 0 | ja | 3.5 |

## E7  Standortvergleich Hub gegen Quelle bei WP = w (Hauptvariante ii)

Urteil nach Auftrag v13.2 Teil B: überlappen die Intervalle von S_T(Hub) und S_T(Quelle), gilt „nicht getrennt“. Zusätzlich die schärfere Differenz S_T(Hub) − S_T(Quelle) = (TAC_Quelle − TAC_Hub) + Preisverschiebung — die gemeinsame Referenz (WP, T0) hebt sich dort auf; sie ersetzt das Urteil nicht, zeigt aber, ob die Überlappung nur von der Referenzbreite kommt.

| Netz | HK | WP | S_T Hub (ii) | S_T Quelle (ii) | Intervalle überlappen | Urteil | S_T(Hub) − S_T(Quelle) | Differenz-Urteil | imprecise |
|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | 8 | ungültig | [154.3; 186.9] |  | **nicht entscheidbar: Hub-Punkt ungültig (Neurechnung C1)** | n/a |  | ja |
| SB | HK2 | 8 | [86.0; 130.5] | [169.4; 223.6] | nein | **Quelle höher** | [-101.9; -74.6] | Quelle höher | ja |

## E8  Rangfolge Hub gegen Quelle bei WP = w als Funktion des Anschlusspreises (v13.2)

Anschlusspreis [k€/MW] aus der dokumentierten Spanne (8,8 / 22,1 Skalenregel; **28,2 angesetzt**; 76,3 obere Verankerung). S_T je Standort mit Tank degressiv und Anschluss an der genutzten Spitze des Standorts (Spitze unverändert, nur der Preis variiert). Urteil: überlappen die Intervalle, „nicht getrennt“. Die letzte Spalte ist die schärfere Differenz über die gemeinsame Referenz.

| Netz | HK | WP | Preis [k€/MW] | Spitze Hub / Quelle [MW] | S_T Hub | S_T Quelle | Urteil | S_T(Hub) − S_T(Quelle) |
|---|---|---|---|---|---|---|---|---|
| SB | HK0 | 8 | 8.8 | 131.3 / 24.9 | ungültig | [188.2; 220.8] | **nicht entscheidbar: Hub-Punkt ungültig** | n/a |
| SB | HK0 | 8 | 22.1 | 131.3 / 24.9 | ungültig | [164.9; 197.6] | **nicht entscheidbar: Hub-Punkt ungültig** | n/a |
| SB | HK0 | 8 | 28.2 | 131.3 / 24.9 | ungültig | [154.3; 186.9] | **nicht entscheidbar: Hub-Punkt ungültig** | n/a |
| SB | HK0 | 8 | 76.3 | 131.3 / 24.9 | ungültig | [70.2; 102.9] | **nicht entscheidbar: Hub-Punkt ungültig** | n/a |
| SB | HK2 | 8 | 8.8 | 127.0 / 42.3 | [258.6; 303.2] | [226.9; 281.2] | **nicht getrennt** | [13.2; 40.5] |
| SB | HK2 | 8 | 22.1 | 127.0 / 42.3 | [140.3; 184.8] | [187.5; 241.7] | **Quelle höher** | [-65.7; -38.4] |
| SB | HK2 | 8 | 28.2 | 127.0 / 42.3 | [86.0; 130.5] | [169.4; 223.6] | **Quelle höher** | [-101.9; -74.6] |
| SB | HK2 | 8 | 76.3 | 127.0 / 42.3 | [-342.1; -297.5] | [26.8; 81.0] | **Quelle höher** | [-387.4; -360.0] |

## E5  Zuordnung der Kostenzeilen (`cost_breakdown.json` → Kategorie)

| Zeile | Kategorie |
|---|---|
| `Capex_cost_EUR` | Investition (Speicher / Anbindung / sonst, geteilt nach Formel) |
| `Activation_cost_EUR` | Investition (Speicher / Anbindung / sonst, geteilt nach Formel) |
| `OM_fixed_cost_EUR` | Investition (Speicher / Anbindung / sonst, geteilt nach Formel) |
| `Fuel_cost_EUR` | Betrieb |
| `Grid_energy_cost_EUR` | Betrieb |
| `Grid_sell_revenue_EUR` | Betrieb |
| `CO2_cost_EUR` | Betrieb |
| `Demand_charge_cost_EUR` | Betrieb |
| `OM_variable_cost_EUR` | Betrieb |
| `Startup_cost_EUR` | Betrieb |
| `Storage_cycling_cost_EUR` | Strafe |
| `Dump_cost_EUR` | Betrieb |
| `Tie_breaker_cost_EUR` | Betrieb |
| `Storage_installation_cost_EUR` | Betrieb |
| `Terminal_value_EUR` | Betrieb |
| `Demand_slack_cost_EUR` | Betrieb |
| `Return_anchor_cost_EUR` | Betrieb |
| `Pressure_reg_cost_EUR` | Betrieb |
| `Lateral_tiebreak_cost_EUR` | Betrieb |
| `Pressure_slack_cost_EUR` | Betrieb |
| `CHP_dump_cost_EUR` | Betrieb |
| `SOC_boundary_value_EUR` | Betrieb |
| `Data_closure_epsilon_cost_EUR` | Betrieb |

Investition Speicher = Tank (alt: α·V+β·N) × (ANF + O&M); Investition Anbindung = power_capex × P × (ANF + O&M); Investition sonst = Capex + Activation + O&M_fix − beide. Die Aufteilung ist exakt: ΔInvestition zwischen Speicherlauf und Referenz = A_tank + A_conn auf < 1 € (Test `test_annuity_reconciles_with_measured_cost_rows`).

**Residuum je Lauf** (Σ Kategorien − Zielfunktion des Hauptlaufs, €):

| Lauf | Inv. Speicher | Inv. Anbindung | Inv. sonst | Betrieb | Strafe | Σ | Zielfunktion | Residuum |
|---|---|---|---|---|---|---|---|---|
| SB-HK0-WP0-T0-none | 0 | 0 | 1,547,000 | 21,694,848 | 0 | 23,241,847.56 | 23,241,847.56 | -3.49e-06 |
| SB-HK0-WP0-T146-hub | 471,829 | 288,416 | 1,547,000 | 21,238,776 | 97,024 | 23,643,045.74 | 23,643,045.74 | -1.79e-07 |
| SB-HK0-WP8-T0-none | 0 | 0 | 2,409,535 | 20,723,360 | 0 | 23,132,895.43 | 23,132,895.43 | -4.12e-06 |
| SB-HK0-WP8-T146-hub | 471,829 | 288,416 | 2,409,535 | 20,318,211 | 89,344 | 23,577,335.21 | 23,577,335.21 | 2.89e-06 |
| SB-HK0-WP8-T146-source | 471,829 | 288,416 | 2,409,535 | 20,315,192 | 70,119 | 23,555,091.44 | 23,555,091.44 | -3.04e-06 |
| SB-HK2-WP0-T0-none | 0 | 0 | 1,547,000 | 23,157,999 | 0 | 24,704,999.37 | 24,704,999.37 | 5.31e-06 |
| SB-HK2-WP0-T146-hub | 297,203 | 288,416 | 1,547,000 | 22,490,190 | 136,776 | 24,759,584.80 | 24,759,584.80 | -1.99e-06 |
| SB-HK2-WP8-T0-none | 0 | 0 | 2,409,535 | 21,643,279 | 0 | 24,052,814.11 | 24,052,814.11 | 7.75e-07 |
| SB-HK2-WP8-T146-hub | 297,203 | 288,416 | 2,409,535 | 21,060,106 | 125,937 | 24,181,197.96 | 24,181,197.96 | -6.97e-07 |
| SB-HK2-WP8-T146-source | 297,203 | 288,416 | 2,409,535 | 21,224,744 | 45,222 | 24,265,119.39 | 24,265,119.39 | -9.98e-07 |
| MM-HK0-WP0-T0-none | 0 | 0 | 76,000 | 351,560 | 0 | 427,560.33 | 427,560.33 | -2.03e-07 |
| MM-HK0-WP0-T14-hub | 55,209 | 6,914 | 76,000 | 339,983 | 403 | 478,509.29 | 478,509.29 | -2.10e-07 |
| MM-HK0-WP1-T0-none | 0 | 0 | 187,327 | 342,269 | 0 | 529,596.09 | 529,596.09 | -2.34e-07 |
| MM-HK0-WP1-T14-hub | 55,209 | 6,914 | 187,328 | 339,050 | 422 | 588,924.21 | 588,924.21 | 1.12e-07 |
| MM-HK0-WP1-T14-source | 55,209 | 6,914 | 187,328 | 336,486 | 758 | 586,695.69 | 586,695.69 | 1.61e-07 |
| MM-HK2-WP0-T0-none | 0 | 0 | 76,000 | 332,455 | 0 | 408,455.40 | 408,455.40 | -2.15e-07 |
| MM-HK2-WP0-T14-hub | 39,226 | 6,914 | 76,000 | 322,876 | 314 | 445,330.00 | 445,330.00 | -2.07e-07 |
| MM-HK2-WP1-T0-none | 0 | 0 | 187,327 | 325,364 | 0 | 512,691.19 | 512,691.19 | -2.47e-07 |
| MM-HK2-WP1-T14-hub | 39,226 | 6,914 | 187,328 | 322,426 | 343 | 556,237.06 | 556,237.06 | 1.49e-07 |
| MM-HK2-WP1-T14-source | 39,226 | 6,914 | 187,328 | 319,763 | 720 | 553,951.02 | 553,951.02 | 7.80e-08 |
