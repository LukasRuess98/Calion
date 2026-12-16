# Endtabelle Memmingen (v15, Teil D) — Speicherwert, Aufteilung, Interaktion

Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver) aus `runs_v14.csv`, mit denselben Formeln wie die Stadtbach-Endtabelle (`v14_eval.py`). Alle Werte k€/a als Intervall aus den zertifizierten Schranken, sofern nicht anders angegeben; **S_T = TAC_ref − TAC_T**, Referenz = gleiches Design ohne Speicher (gleiche Wärmepumpe, gleiche HK). **B = S_T + A_tank + A_conn**. Variante (ii) führt: Anschluss bepreist mit der tatsächlich genutzten Höchstleistung max(Q_lade + Q_entlade).

**Memmingen-Besonderheiten (v15):** Speicher 14 MWh, **Anschluss fest 4,8 MW** für jeden Speicherpunkt (Hub und Quelle); Wärmepumpe 1 MW **Luft-Wasser** (COP nach Ruhnau et al. 2019, extrapoliert, keine Abwärmequelle, kein `wrg_unit_unconfirmed`-Thema: Kennzeichen `air_source`); neue Eingangsdatei mit gefüllten Lücken (Bericht Teil B), V_22/V_15 zu 19,1 % der Jahreswärme hochgerechnet. Methode: Weg A (Quellpunkte Weg AB), Toleranz 0,20 %. **Nicht vergleichbar mit Memmingen-Ergebnissen aus v12–v14** (anderes Modell).

Noch nicht gerechnet (Zeilen „ausstehend“, werden beim erneuten Lauf dieses Skripts gefüllt): MM-HK0-WP0-T0-none, MM-HK0-WP0-T14-hub, MM-HK0-WP1-T0-none, MM-HK0-WP1-T14-hub, MM-HK0-WP1-T14-source, MM-HK2-WP0-T0-none, MM-HK2-WP0-T14-hub, MM-HK2-WP1-T0-none, MM-HK2-WP1-T14-hub, MM-HK2-WP1-T14-source.

## E1  Hauptvariante (ii): Speicherwert aufgeteilt in Betrieb, Tank und Anschluss

| HK | Standort | WP | Kennzeichen | Status | **Betrieb B** | Tank A_tank | Anschluss A_conn | **S_T (ii)** | Urteil | **S_T ohne Strafe (Punkt)** | Strafe | Break-even Tankpreis [€/m³] | angesetzt [€/m³] | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | 0 | no_hp | **ausstehend** (MM-HK0-WP0-T14-hub) | – | – | – | – | – | – | – | – | – | – |
| HK0 | Hub | 1 | air_source | **ausstehend** (MM-HK0-WP1-T14-hub) | – | – | – | – | – | – | – | – | – | – |
| HK0 | Quelle | 0 | no_hp | **ausstehend** (MM-HK0-WP0-T0-none, MM-HK0-WP1-T14-source) | – | – | – | – | – | – | – | – | – | – |
| HK0 | Quelle | 1 | air_source | **ausstehend** (MM-HK0-WP1-T14-source) | – | – | – | – | – | – | – | – | – | – |
| HK2 | Hub | 0 | no_hp | **ausstehend** (MM-HK2-WP0-T14-hub) | – | – | – | – | – | – | – | – | – | – |
| HK2 | Hub | 1 | air_source | **ausstehend** (MM-HK2-WP1-T14-hub) | – | – | – | – | – | – | – | – | – | – |
| HK2 | Quelle | 0 | no_hp | **ausstehend** (MM-HK2-WP0-T0-none, MM-HK2-WP1-T14-source) | – | – | – | – | – | – | – | – | – | – |
| HK2 | Quelle | 1 | air_source | **ausstehend** (MM-HK2-WP1-T14-source) | – | – | – | – | – | – | – | – | – | – |

## E2  Variante (i) wie gerechnet neben (ii)

| HK | Standort | WP | Anschluss als gerechnet [MW] | genutzte Spitze [MW] | h am Limit | A_conn (i) | A_conn (ii) | S_T (i) wie gerechnet | **S_T (ii)** |
|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | 0 | – | – | – | – | – | – | **ausstehend** (MM-HK0-WP0-T14-hub) |
| HK0 | Hub | 1 | – | – | – | – | – | – | **ausstehend** (MM-HK0-WP1-T14-hub) |
| HK0 | Quelle | 0 | – | – | – | – | – | – | **ausstehend** (MM-HK0-WP0-T0-none, MM-HK0-WP1-T14-source) |
| HK0 | Quelle | 1 | – | – | – | – | – | – | **ausstehend** (MM-HK0-WP1-T14-source) |
| HK2 | Hub | 0 | – | – | – | – | – | – | **ausstehend** (MM-HK2-WP0-T14-hub) |
| HK2 | Hub | 1 | – | – | – | – | – | – | **ausstehend** (MM-HK2-WP1-T14-hub) |
| HK2 | Quelle | 0 | – | – | – | – | – | – | **ausstehend** (MM-HK2-WP0-T0-none, MM-HK2-WP1-T14-source) |
| HK2 | Quelle | 1 | – | – | – | – | – | – | **ausstehend** (MM-HK2-WP1-T14-source) |

## E3  Kennzahlen je Speicherpunkt (Hauptvariante ii)

Hinweis: „Direktanteil“ ist die Kennzahl der Läufe (`TES_direct_share`); sie ist am Hub nicht der Anteil der Entladung ohne Nachheizung (Fehler der Kennzahl, siehe Bericht Teil A, A2). Nicht als Mechanismusaussage lesen.

| HK | Standort | WP | V [m³] | ΔT_TES [K] | B/MWh Kap. [€/(MWh·a)] | B/MWh entladen [€/MWh] | entladen [MWh] | Zyklen/a | Direktanteil (Kennzahl) |
|---|---|---|---|---|---|---|---|---|---|

## E4  Interaktionsterm I_S = S_WT − S_W − S_T (WP × Speicher), Hub und Quelle

I_S > 0: Komplemente, < 0: Substitute. Alle Speicherpunkte tragen denselben Anschluss (4,8 MW); dann heben sich Tank- und Anschlussannuität auf, I_S ist von der Preisvariante unabhängig. An der Quelle ist der WP0-Punkt die **analytische Ecke** (Tank ohne Wärmepumpe nicht ladbar): I_S ist dort **strukturell**.

| HK | Standort | Kennzeichen | Anschluss T / WT [MW] | **I_S (gleicher Anschluss)** | Urteil | je Punkt bepreist (ii) [Info] | ΔI_S | S_W | S_T (WP0) | S_WT | imprecise |
|---|---|---|---|---|---|---|---|---|---|---|---|
| HK0 | Hub | air_source | – | **ausstehend** (MM-HK0-WP0-T0-none, MM-HK0-WP1-T0-none, MM-HK0-WP0-T14-hub, MM-HK0-WP1-T14-hub) | – | – | – | – | – | – | – |
| HK0 | Quelle | air_source | – | **ausstehend** (MM-HK0-WP0-T0-none, MM-HK0-WP1-T0-none, MM-HK0-WP1-T14-source) | – | – | – | – | – | – | – |
| HK2 | Hub | air_source | – | **ausstehend** (MM-HK2-WP0-T0-none, MM-HK2-WP1-T0-none, MM-HK2-WP0-T14-hub, MM-HK2-WP1-T14-hub) | – | – | – | – | – | – | – |
| HK2 | Quelle | air_source | – | **ausstehend** (MM-HK2-WP0-T0-none, MM-HK2-WP1-T0-none, MM-HK2-WP1-T14-source) | – | – | – | – | – | – | – |

## E5  Hub gegen Quelle bei WP = 1 MW und gleichem Anschluss (4,8 MW)

Überlappen die Intervalle von S_T(Hub) und S_T(Quelle), gilt „nicht getrennt“; die letzte Spalte ist die schärfere Differenz S_T(Hub) − S_T(Quelle).

| HK | Kennzeichen | S_T Hub (ii) | S_T Quelle (ii) | Spitze Hub / Quelle [MW] | Intervalle überlappen | S_T(Hub) − S_T(Quelle) | Urteil | TAC Hub − TAC Quelle | imprecise |
|---|---|---|---|---|---|---|---|---|---|
| HK0 | air_source | **ausstehend** (MM-HK0-WP1-T14-hub, MM-HK0-WP1-T14-source) | – | – | – | – | – | – | – |
| HK2 | air_source | **ausstehend** (MM-HK2-WP1-T14-hub, MM-HK2-WP1-T14-source) | – | – | – | – | – | – | – |
