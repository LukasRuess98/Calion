# Endtabelle v14 (Teil C) — Speicherwert, Aufteilung, Interaktion

Erzeugt von `scripts/paper_2/v14_eval.py` (ohne Solver) aus `runs_v14.csv`. Alle Werte k€/a als Intervall aus den zertifizierten Schranken (UB/LB), sofern nicht anders angegeben; Speicherwert **S_T = TAC_ref − TAC_T**, Referenz = gleiches Design ohne Speicher (gleiche WP, gleiche HK). **B = S_T + A_tank + A_conn** (Betriebseinsparung inkl. Wirkung der Zyklenstrafe, für alle Preisvarianten gleich). Netz: nur Stadtbach (Memmingen gesperrt bis A6 Q1/Q2).

**v14-Besonderheiten:** (1) Anschlussleistung des Speichers ist ein **fester Eingang von 50 MW** für jeden Speicherpunkt (Hub und Quelle, A5; keine `-cap`-Varianten). (2) Der Tank wird in jedem v14-Lauf degressiv bepreist; Variante (i) wie gerechnet = Variante (ii) beim Tank, sie unterscheiden sich nur in der Anbindung (50 MW gegen genutzte Spitze). (3) **Variante (ii) führt**: Anbindung = tatsächlich genutzte Höchstleistung max(Q_lade + Q_entlade). Variante (iii) (ΔT-skalierte Leitungsgrenze) entfällt, weil kein Lauf mehr als 50 MW nutzen kann. (4) **Bindet der Anschluss** (Spalte „h am Limit“ > 0), ist der Speicherwert eine Untergrenze dessen, was ein größerer Anschluss brächte; die Aussage „Anschluss 50 MW reicht“ ist dann nicht belegt. (5) Punkte mit Wärmepumpe tragen `wrg_unit_unconfirmed = confirmed` (Einheit MW von Lukas am 2026-12-18 bestätigt, Entscheidung des Autors, kein Dokumentbeleg; siehe WRG_UNIT_CONFIRMED.txt), WP0 `no_hp`.

**Zyklenstrafe:** 2 €/MWh ohne Quelle. Hauptergebnis ist das Intervall **mit** Strafe; daneben je Punkt die Punktschätzung **ohne** Strafe = (UB_ref − UB_T) + Preisverschiebung + Strafe — eine Punktschätzung auf Basis der besten bekannten Lösungen, keine Schranke.

Noch nicht gerechnet (Zeilen „ausstehend“, werden beim erneuten Lauf dieses Skripts gefüllt): keine.

## E1  Hauptvariante (ii): Speicherwert aufgeteilt in Betrieb, Tank und Anschluss

S_T = B − Tank − Anschluss. Break-even-Tankpreis = Tankpreis, bei dem S_T = 0 wird (Anschluss wie in der Zeile; Strafe in B enthalten); negativ heißt: B deckt schon die Anbindung allein nicht.

| HK | Standort | WP | wrg_unit_unconfirmed | Status | **Betrieb B** | Tank A_tank | Anschluss A_conn | **S_T (ii)** | Urteil | **S_T ohne Strafe (Punkt)** | Strafe | Break-even Tankpreis [€/m³] | angesetzt [€/m³] | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | 0 | no_hp | ok | [348.6; 410.6] | 115.7 | 98.8 | **[134.2; 196.2]** | Speicher lohnt | 261.1 | 105.0 | [645; 805] | 299 | ja |
| HK0 | Hub | 8 | confirmed | ok | [286.0; 369.9] | 115.7 | 98.8 | **[71.5; 155.4]** | Speicher lohnt | 190.3 | 99.4 | [483; 700] | 299 | ja |
| HK0 | Quelle | 0 | no_hp | analytische Ecke | [-21.9; 21.9] | 115.7 | 48.0 | **[-185.6; -141.7]** | Speicher lohnt nicht | -163.7 | 0.0 | n/a (Ecke) | 299 |  |
| HK0 | Quelle | 8 | confirmed | ok | [148.4; 179.4] | 115.7 | 48.0 | **[-15.3; 15.8]** | nicht aufgelöst | 56.0 | 51.9 | [259; 339] | 299 |  |
| HK2 | Hub | 0 | no_hp | ok | [521.9; 564.4] | 83.2 | 98.8 | **[340.0; 382.4]** | Speicher lohnt | 523.7 | 144.3 | [1,750; 1,925] | 344 | ja |
| HK2 | Hub | 8 | confirmed | ok | [427.5; 472.0] | 83.2 | 98.8 | **[245.5; 290.0]** | Speicher lohnt | 409.0 | 130.5 | [1,359; 1,543] | 344 | ja |
| HK2 | Quelle | 0 | no_hp | analytische Ecke | [-39.4; 39.4] | 83.2 | 65.4 | **[-187.9; -109.2]** | Speicher lohnt nicht | -148.6 | 0.0 | n/a (Ecke) | 344 | ja |
| HK2 | Quelle | 8 | confirmed | ok | [106.4; 156.1] | 83.2 | 65.4 | **[-42.2; 7.5]** | nicht aufgelöst | 15.9 | 25.1 | [170; 375] | 344 | ja |
| HK2RL35 | Hub | 0 | no_hp | ok | [396.6; 435.5] | 72.1 | 98.8 | **[225.7; 264.6]** | Speicher lohnt | 373.0 | 120.6 | [1,511; 1,709] | 366 | ja |
| HK2RL35 | Hub | 8 | confirmed | ok | [369.7; 407.8] | 72.1 | 98.8 | **[198.9; 237.0]** | Speicher lohnt | 340.6 | 113.8 | [1,375; 1,568] | 366 | ja |

## E2  Variante (i) wie gerechnet neben (ii)

| HK | Standort | WP | Anschluss als gerechnet [MW] | genutzte Spitze [MW] | h am Limit | A_conn (i) | A_conn (ii) | S_T (i) wie gerechnet | **S_T (ii)** |
|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | 0 | 50.0 | 50.0 | 363 | 98.8 | 98.8 | [134.2; 196.2] | **[134.2; 196.2]** |
| HK0 | Hub | 8 | 50.0 | 50.0 | 305 | 98.8 | 98.8 | [71.5; 155.4] | **[71.5; 155.4]** |
| HK0 | Quelle | 0 | 50.0 | 24.3 |  | 98.8 | 48.0 | [-236.4; -192.5] | **[-185.6; -141.7]** |
| HK0 | Quelle | 8 | 50.0 | 24.3 | 0 | 98.8 | 48.0 | [-66.0; -35.0] | **[-15.3; 15.8]** |
| HK2 | Hub | 0 | 50.0 | 50.0 | 498 | 98.8 | 98.8 | [340.0; 382.4] | **[340.0; 382.4]** |
| HK2 | Hub | 8 | 50.0 | 50.0 | 431 | 98.8 | 98.8 | [245.5; 290.0] | **[245.5; 290.0]** |
| HK2 | Quelle | 0 | 50.0 | 33.1 |  | 98.8 | 65.4 | [-221.3; -142.6] | **[-187.9; -109.2]** |
| HK2 | Quelle | 8 | 50.0 | 33.1 | 0 | 98.8 | 65.4 | [-75.6; -25.9] | **[-42.2; 7.5]** |
| HK2RL35 | Hub | 0 | 50.0 | 50.0 | 442 | 98.8 | 98.8 | [225.7; 264.6] | **[225.7; 264.6]** |
| HK2RL35 | Hub | 8 | 50.0 | 50.0 | 401 | 98.8 | 98.8 | [198.9; 237.0] | **[198.9; 237.0]** |

## E3  Kennzahlen je Speicherpunkt (Hauptvariante ii)

| HK | Standort | WP | V [m³] | ΔT_TES [K] | B/MWh Kap. [€/(MWh·a)] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a |
|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | 0 | 5,530 | 27.47 | [2,388; 2,812] | [13.6; 16.0] | 25,596 | 175.3 |
| HK0 | Hub | 8 | 5,530 | 27.47 | [1,959; 2,533] | [11.8; 15.3] | 24,239 | 166.0 |
| HK0 | Quelle | 0 | 5,530 | 27.47 | n/a (Ecke) | n/a | n/a | n/a |
| HK0 | Quelle | 8 | 5,530 | 27.47 | [1,017; 1,229] | [11.8; 14.2] | 12,600 | 86.3 |
| HK2 | Hub | 0 | 3,452 | 44.00 | [3,575; 3,866] | [14.8; 16.0] | 35,267 | 241.6 |
| HK2 | Hub | 8 | 3,452 | 44.00 | [2,928; 3,233] | [13.4; 14.8] | 31,871 | 218.3 |
| HK2 | Quelle | 0 | 3,452 | 44.00 | n/a (Ecke) | n/a | n/a | n/a |
| HK2 | Quelle | 8 | 3,452 | 44.00 | [729; 1,069] | [17.6; 25.8] | 6,059 | 41.5 |
| HK2RL35 | Hub | 0 | 2,813 | 54.00 | [2,716; 2,983] | [13.5; 14.8] | 29,470 | 201.9 |
| HK2RL35 | Hub | 8 | 2,813 | 54.00 | [2,532; 2,793] | [13.3; 14.7] | 27,803 | 190.4 |

## E4  Interaktionsterm I_S = S_WT − S_W − S_T (WP × Speicher), Hub und Quelle

I_S > 0: Komplemente, < 0: Substitute; Intervall aus den zertifizierten Schranken. Alle v14-Speicherpunkte tragen denselben Anschluss (50 MW); dann heben sich Tank- und Anschlussannuität exakt auf, I_S ist von der Preisvariante unabhängig (Spalte „je Punkt bepreist (ii)“ nur zur Information: Verschiebung ΔI_S = Preisverschiebung(WT) − Preisverschiebung(T)). An der Quelle ist der WP0-Punkt die **analytische Ecke** (Tank ohne Wärmepumpe nicht ladbar): I_S ist dort **strukturell**, kein Befund über Dispatch.

| HK | Standort | wrg_unit_unconfirmed | Anschluss T / WT [MW] | **I_S (gleicher Anschluss)** | Urteil | je Punkt bepreist (ii) [Info] | ΔI_S | S_W | S_T (WP0) | S_WT | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | confirmed | 50.0 / 50.0 | **[-124.6; 21.3]** | **nicht aufgelöst** | [-124.6; 21.3] | 0.0 | [144.1; 185.4] | [134.2; 196.2] | [235.0; 321.5] | ja |
| HK0 | Quelle | confirmed | 50.0 / 50.0 | **[126.5; 201.3]** | **strukturell** | [126.5; 201.3] | 0.0 | [144.1; 185.4] | [-236.4; -192.5] | [97.4; 131.0] |  |
| HK2 | Hub | confirmed | 50.0 / 50.0 | **[-136.9; -50.0]** | **Substitute** | [-136.9; -50.0] | 0.0 | [778.6; 851.0] | [340.0; 382.4] | [1,057.1; 1,108.0] | ja |
| HK2 | Quelle | confirmed | 50.0 / 50.0 | **[67.0; 195.5]** | **strukturell** | [67.0; 195.5] | 0.0 | [778.6; 851.0] | [-221.3; -142.6] | [736.0; 792.2] | ja |
| HK2RL35 | Hub | confirmed | 50.0 / 50.0 | **[-65.7; 11.2]** | **nicht aufgelöst** | [-65.7; 11.2] | -0.0 | [520.5; 575.0] | [225.7; 264.6] | [747.2; 784.1] | ja |

## E5  Hub gegen Quelle bei WP = 8 und gleichem Anschluss (50 MW)

Überlappen die Intervalle von S_T(Hub) und S_T(Quelle), gilt „nicht getrennt“; die letzte Spalte ist die schärfere Differenz S_T(Hub) − S_T(Quelle) = (TAC_Quelle − TAC_Hub) + Preisverschiebung (die gemeinsame Referenz hebt sich auf).

| HK | wrg_unit_unconfirmed | S_T Hub (ii) | S_T Quelle (ii) | Spitze Hub / Quelle [MW] | Intervalle überlappen | S_T(Hub) − S_T(Quelle) | Urteil | TAC Hub − TAC Quelle | imprecise |
|---|---|---|---|---|---|---|---|---|---|
| HK0 | confirmed | [71.5; 155.4] | [-15.3; 15.8] | 50.0 / 24.3 | nein | [75.1; 151.4] | **Hub höher** | [-202.2; -125.9] | ja |
| HK2 | confirmed | [245.5; 290.0] | [-42.2; 7.5] | 50.0 / 33.1 | nein | [271.0; 299.2] | **Hub höher** | [-332.6; -304.4] | ja |
