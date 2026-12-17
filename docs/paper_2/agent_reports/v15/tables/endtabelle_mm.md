# Endtabelle Memmingen (v15, Teil D) — Speicherwert, Aufteilung, Interaktion

Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver) aus `runs_v14.csv`, mit denselben Formeln wie die Stadtbach-Endtabelle (`v14_eval.py`). Alle Werte k€/a als Intervall aus den zertifizierten Schranken, sofern nicht anders angegeben; **S_T = TAC_ref − TAC_T**, Referenz = gleiches Design ohne Speicher (gleiche Wärmepumpe, gleiche HK). **B = S_T + A_tank + A_conn**. Variante (ii) führt: Anschluss bepreist mit der tatsächlich genutzten Höchstleistung max(Q_lade + Q_entlade).

**Memmingen-Besonderheiten (v15):** Speicher 14 MWh, **Anschluss fest 4,8 MW** für jeden Speicherpunkt (Hub und Quelle); Wärmepumpe 1 MW **Luft-Wasser** (COP nach Ruhnau et al. 2019, extrapoliert, keine Abwärmequelle, kein `wrg_unit_unconfirmed`-Thema: Kennzeichen `air_source`); neue Eingangsdatei mit gefüllten Lücken (Bericht Teil B), V_22/V_15 zu 19,1 % der Jahreswärme hochgerechnet. Methode: Weg A (Quellpunkte Weg AB), Toleranz 0,20 %. **Nicht vergleichbar mit Memmingen-Ergebnissen aus v12–v14** (anderes Modell).

Noch nicht gerechnet (Zeilen „ausstehend“, werden beim erneuten Lauf dieses Skripts gefüllt): keine.

## E1  Hauptvariante (ii): Speicherwert aufgeteilt in Betrieb, Tank und Anschluss

| HK | Standort | WP | Kennzeichen | Status | **Betrieb B** | Tank A_tank | Anschluss A_conn | **S_T (ii)** | Urteil | **S_T ohne Strafe (Punkt)** | Strafe | Break-even Tankpreis [€/m³] | angesetzt [€/m³] | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | 0 | no_hp | ok | [36.8; 38.3] | 23.7 | 6.1 | **[7.0; 8.5]** | Speicher lohnt | 8.7 | 1.4 | [764; 802] | 589 | ja |
| HK0 | Hub | 1 | air_source | ok | [33.5; 38.4] | 23.7 | 5.6 | **[4.2; 9.1]** | Speicher lohnt | 8.8 | 1.3 | [694; 816] | 589 | ja |
| HK0 | Quelle | 0 | no_hp | analytische Ecke | [-0.3; 0.3] | 23.7 | 2.0 | **[-26.0; -25.3]** | Speicher lohnt nicht | -25.6 | 0.0 | n/a (Ecke) | 589 |  |
| HK0 | Quelle | 1 | air_source | ok | [1.8; 15.0] | 23.7 | 2.0 | **[-23.8; -10.7]** | Speicher lohnt nicht | -19.6 | 0.9 | [-3; 324] | 589 | ja |
| HK2 | Hub | 0 | no_hp | ok | [34.6; 35.6] | 17.9 | 6.1 | **[10.6; 11.6]** | Speicher lohnt | 12.1 | 1.2 | [1,061; 1,097] | 665 |  |
| HK2 | Hub | 1 | air_source | ok | [29.9; 35.7] | 17.9 | 6.1 | **[5.9; 11.7]** | Speicher lohnt | 12.0 | 1.2 | [885; 1,101] | 665 | ja |
| HK2 | Quelle | 0 | no_hp | analytische Ecke | [-0.2; 0.2] | 17.9 | 1.8 | **[-19.9; -19.4]** | Speicher lohnt nicht | -19.6 | 0.0 | n/a (Ecke) | 665 |  |
| HK2 | Quelle | 1 | air_source | ok | [-4.8; 16.0] | 17.9 | 1.8 | **[-24.4; -3.6]** | Speicher lohnt nicht | -18.6 | 0.9 | [-243; 529] | 665 | ja |

## E2  Variante (i) wie gerechnet neben (ii)

| HK | Standort | WP | Anschluss als gerechnet [MW] | genutzte Spitze [MW] | h am Limit | A_conn (i) | A_conn (ii) | S_T (i) wie gerechnet | **S_T (ii)** |
|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | 0 | 4.8 | 3.10 | 0 | 9.5 | 6.1 | [3.7; 5.2] | **[7.0; 8.5]** |
| HK0 | Hub | 1 | 4.8 | 2.84 | 0 | 9.5 | 5.6 | [0.3; 5.2] | **[4.2; 9.1]** |
| HK0 | Quelle | 0 | 4.8 | 1.00 |  | 9.5 | 2.0 | [-33.5; -32.8] | **[-26.0; -25.3]** |
| HK0 | Quelle | 1 | 4.8 | 1.00 | 0 | 9.5 | 2.0 | [-31.3; -18.2] | **[-23.8; -10.7]** |
| HK2 | Hub | 0 | 4.8 | 3.11 | 0 | 9.5 | 6.1 | [7.3; 8.2] | **[10.6; 11.6]** |
| HK2 | Hub | 1 | 4.8 | 3.08 | 0 | 9.5 | 6.1 | [2.5; 8.3] | **[5.9; 11.7]** |
| HK2 | Quelle | 0 | 4.8 | 0.89 |  | 9.5 | 1.8 | [-27.6; -27.1] | **[-19.9; -19.4]** |
| HK2 | Quelle | 1 | 4.8 | 0.89 | 0 | 9.5 | 1.8 | [-32.1; -11.4] | **[-24.4; -3.6]** |

## E3  Kennzahlen je Speicherpunkt (Hauptvariante ii)

Hinweis: „Direktanteil“ ist die Kennzahl der Läufe (`TES_direct_share`); sie ist am Hub nicht der Anteil der Entladung ohne Nachheizung (Fehler der Kennzahl, siehe Bericht Teil A, A2). Nicht als Mechanismusaussage lesen.

| HK | Standort | WP | V [m³] | ΔT_TES [K] | B/MWh Kap. [€/(MWh·a)] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | Direktanteil (Kennzahl) |
|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | 0 | 573 | 25.40 | [2,631; 2,738] | [119.9; 124.8] | 307 | 21.9 | 0.95 |
| HK0 | Hub | 1 | 573 | 25.40 | [2,392; 2,743] | [112.9; 129.5] | 297 | 21.2 | 0.94 |
| HK0 | Quelle | 0 | 573 | 25.40 | n/a (Ecke) | n/a | n/a | n/a | n/a |
| HK0 | Quelle | 1 | 573 | 25.40 | [132; 1,071] | [9.5; 77.2] | 194 | 13.9 | 0.99 |
| HK2 | Hub | 0 | 383 | 38.00 | [2,474; 2,542] | [125.7; 129.1] | 276 | 19.7 | 1.00 |
| HK2 | Hub | 1 | 383 | 38.00 | [2,132; 2,547] | [109.0; 130.2] | 274 | 19.6 | 1.00 |
| HK2 | Quelle | 0 | 383 | 38.00 | n/a (Ecke) | n/a | n/a | n/a | n/a |
| HK2 | Quelle | 1 | 383 | 38.00 | [-340; 1,140] | [-25.0; 83.7] | 191 | 13.6 | 1.00 |

## E4  Interaktionsterm I_S = S_WT − S_W − S_T (WP × Speicher), Hub und Quelle

I_S > 0: Komplemente, < 0: Substitute. Alle Speicherpunkte tragen denselben Anschluss (4,8 MW); dann heben sich Tank- und Anschlussannuität auf, I_S ist von der Preisvariante unabhängig. An der Quelle ist der WP0-Punkt die **analytische Ecke** (Tank ohne Wärmepumpe nicht ladbar): I_S ist dort **strukturell**.

| HK | Standort | Kennzeichen | Anschluss T / WT [MW] | **I_S (gleicher Anschluss)** | Urteil | je Punkt bepreist (ii) [Info] | ΔI_S | S_W | S_T (WP0) | S_WT | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | air_source | 4.8 / 4.8 | **[-4.9; 1.6]** | **nicht aufgelöst** | [-4.3; 2.1] | 0.5 | [-111.7; -108.0] | [3.7; 5.2] | [-108.1; -106.1] | ja |
| HK0 | Quelle | air_source | 4.8 / 4.8 | **[1.5; 15.3]** | **strukturell** | [1.5; 15.3] | 0.0 | [-111.7; -108.0] | [-33.5; -32.8] | [-139.7; -129.5] | ja |
| HK2 | Hub | air_source | 4.8 / 4.8 | **[-5.7; 1.0]** | **nicht aufgelöst** | [-5.7; 1.1] | 0.1 | [-111.6; -106.4] | [7.3; 8.2] | [-104.1; -103.0] | ja |
| HK2 | Quelle | air_source | 4.8 / 4.8 | **[-5.0; 16.2]** | **strukturell** | [-5.0; 16.2] | 0.0 | [-111.6; -106.4] | [-27.6; -27.1] | [-138.8; -122.7] | ja |

## E5  Hub gegen Quelle bei WP = 1 MW und gleichem Anschluss (4,8 MW)

Überlappen die Intervalle von S_T(Hub) und S_T(Quelle), gilt „nicht getrennt“; die letzte Spalte ist die schärfere Differenz S_T(Hub) − S_T(Quelle).

| HK | Kennzeichen | S_T Hub (ii) | S_T Quelle (ii) | Spitze Hub / Quelle [MW] | Intervalle überlappen | S_T(Hub) − S_T(Quelle) | Urteil | TAC Hub − TAC Quelle | imprecise |
|---|---|---|---|---|---|---|---|---|---|
| HK0 | air_source | [4.2; 9.1] | [-23.8; -10.7] | 2.84 / 1.00 | nein | [18.1; 29.6] | **Hub höher** | [-33.3; -21.8] | ja |
| HK2 | air_source | [5.9; 11.7] | [-24.4; -3.6] | 3.08 / 0.89 | nein | [14.5; 31.2] | **Hub höher** | [-35.5; -18.8] | ja |
