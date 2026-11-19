# ergaenzung_20261027.md

Alles mit Run-ID `20261027T101549` (reale SMARD-Preise). Nur Zahlen und Dateien, keine Interpretation.

## 1. Kostenwirkung der Bestellregel: C fest auf C_Regel (Design+Dispatch frei, AgNes/Day-Ahead)

C_Regel = Bestellregel angewandt auf die Grundlast vor Elektrifizierung (`rule_validation.csv:C_regel_kw`). Design (x_hp/x_ek/x_gb/x_tes) und Dispatch frei optimiert, nur C fixiert (RunSpec mode=evaluate, fixed_capacities=None, fixed_C_kw=C_Regel).

| Standort | C_Regel [kW] | C_opt [kW] | TOTEX bei C_opt [EUR] | TOTEX bei C_Regel [EUR] | LCOH_inc bei C_opt [EUR/MWh] | LCOH_inc bei C_Regel [EUR/MWh] | Delta LCOH_inc [EUR/MWh] | Delta LCOH_inc [% von C_opt] |
|---|---|---|---|---|---|---|---|---|
| Lebensmittel | 7.281,1 | 7.304,8 | 12.782.751 | 12.782.790 | 56,94 | 56,94 | +0,001 | +0,00 |
| Chemie | 4.971,5 | 6.255,5 | 9.097.386 | 9.123.698 | 56,34 | 56,83 | +0,492 | +0,87 |
| Metall | 91,5 | 91,5 | 223.936 | 223.936 | 58,45 | 58,45 | -0,000 | -0,00 |
| Papier | 48.884,5 | 49.389,6 | 54.433.301 | 54.437.148 | 57,01 | 57,03 | +0,017 | +0,03 |

Quelle: Side-Computation (RunSpec mode=evaluate), basierend auf kpi_s1_s4.parquet + rule_validation.csv, Run 20261027T101549. Alle 4 Laeufe is_optimal=True.

## 2. design_deltas: Fixed UND Day-Ahead, absolute Kapazitaeten

**design_deltas.csv (wie bisher ausgeliefert) verwendet: fixed (verifiziert aus agnes_p2h.py: cell_row(..., 'stromnev', 'fixed') vs. cell_row(..., 'agnes', 'fixed'), Zeile ~2592-2598)**

### 2.a. Beschaffung: Fixpreis

| Standort | StromNEV x_hp [kW] | StromNEV x_ek [kW] | StromNEV x_gb [kW] | StromNEV x_tes [kWh] | AgNes x_hp [kW] | AgNes x_ek [kW] | AgNes x_gb [kW] | AgNes x_tes [kWh] | d_hp | d_ek | d_gb | d_tes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lebensmittel | 7.830,0 | 0,0 | 7.081,7 | 3.916,6 | -0,0 | 0,0 | 14.911,7 | 3.916,6 | -7.830,0 | +0,0 | +7.830,0 | -0,0 |
| Chemie | 5.504,6 | 0,0 | 5.089,2 | 8.560,9 | -0,0 | 0,0 | 8.843,4 | 9.940,5 | -5.504,6 | +0,0 | +3.754,2 | +1.379,5 |
| Metall | 0,0 | 0,0 | 108,7 | 29,9 | 0,0 | 0,0 | 108,7 | 29,9 | +0,0 | +0,0 | +0,0 | +0,0 |
| Papier | 7.467,6 | 0,0 | 47.863,4 | 6.486,2 | -0,0 | 0,0 | 55.331,1 | 6.486,2 | -7.467,6 | +0,0 | +7.467,6 | +0,0 |

### 2.b. Beschaffung: Day-Ahead

| Standort | StromNEV x_hp [kW] | StromNEV x_ek [kW] | StromNEV x_gb [kW] | StromNEV x_tes [kWh] | AgNes x_hp [kW] | AgNes x_ek [kW] | AgNes x_gb [kW] | AgNes x_tes [kWh] | d_hp | d_ek | d_gb | d_tes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lebensmittel | 8.490,0 | 944,8 | 7.348,8 | 8.177,5 | 113,4 | 753,2 | 14.045,1 | 3.916,6 | -8.376,6 | -191,6 | +6.696,3 | -4.260,9 |
| Chemie | 6.239,8 | 186,4 | 5.915,7 | 5.304,5 | 4.645,2 | 19,6 | 8.185,4 | 1.926,8 | -1.594,5 | -166,7 | +2.269,7 | -3.377,8 |
| Metall | 0,0 | 3,1 | 105,6 | 29,9 | -0,0 | 7,9 | 100,8 | 29,9 | +0,0 | +4,8 | -4,8 | +0,0 |
| Papier | 14.677,2 | 2.110,0 | 41.492,9 | 6.127,8 | 2.400,5 | 2.428,7 | 51.316,3 | 4.857,3 | -12.276,7 | +318,7 | +9.823,4 | -1.270,5 |

Quelle: kpi_s1_s4.parquet (x_hp_kw/x_ek_kw/x_gb_kw/x_tes_kwh je Konfiguration ELEC), Run 20261027T101549.

## 3. Tarifvergleich je Netzebene: StromNEV (LP, AP) vs. AgNes (KP, AP1, AP2)

| Netzebene | Standorte | StromNEV LP(>=2500h) [EUR/kW·a] | StromNEV AP(>=2500h) [EUR/MWh] | StromNEV LP(<2500h) [EUR/kW·a] | StromNEV AP(<2500h) [EUR/MWh] | AgNes KP [EUR/kW·a] | AgNes AP1 [EUR/MWh] | AgNes AP2 [EUR/MWh] | AgNes k [EUR/kW·a] | h* [h] | theta |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ms | Lebensmittel, Chemie | 210,72 | 3,70 | 24,00 | 18,00 | 120,98 | 39,59 | 108,89 | 219,97 | 1.746,0 | 0,698 |
| ns | Metall | 164,66 | 20,50 | 18,80 | 99,70 | 118,75 | 38,86 | 106,88 | 215,91 | 1.746,0 | 0,698 |
| hs_ms | Papier | 123,12 | 10,20 | 14,00 | 49,60 | 81,74 | 26,75 | 73,57 | 148,62 | 1.746,0 | 0,698 |

Gemeinsame AgNes-Parameter (alle Ebenen): alpha=0,45, f=2,75, t_B=2.500 h.
Quelle: config.yaml (stromnev.by_level, tariffs.k_by_level) + TARIFFS (resolve_tariffs()), Run 20261027T101549 (unveraendert ggue. altem Run, Preis-Switch betraf nur Spotpreise, nicht Tarifparameter).

## 4. Break-even-Kostendifferenz TOTEX(GAS)-TOTEX(ELEC) bei Referenzgaspreis 38 EUR/MWh (Day-Ahead)

| Standort | Netzentgeltmodell | TOTEX(GAS,38) [EUR] | TOTEX(ELEC,38) [EUR] | Differenz [EUR] | Differenz [EUR/MWh_th] | Richtung |
|---|---|---|---|---|---|---|
| Lebensmittel | stromnev | 12.190.251 | 11.548.109 | +642.142 | +8,557 | ELEC guenstiger |
| Lebensmittel | agnes | 12.787.144 | 12.782.751 | +4.392 | +0,059 | ELEC guenstiger |
| Chemie | stromnev | 8.406.859 | 7.754.885 | +651.974 | +12,192 | ELEC guenstiger |
| Chemie | agnes | 9.143.761 | 9.097.386 | +46.375 | +0,867 | ELEC guenstiger |
| Metall | stromnev | 244.749 | 244.725 | +24 | +0,094 | ELEC guenstiger |
| Metall | agnes | 223.973 | 223.936 | +37 | +0,146 | ELEC guenstiger |
| Papier | stromnev | 52.606.467 | 52.102.678 | +503.789 | +2,164 | ELEC guenstiger |
| Papier | agnes | 54.468.682 | 54.433.301 | +35.382 | +0,152 | ELEC guenstiger |

Differenz = TOTEX(GAS) - TOTEX(ELEC); positiv = ELEC guenstiger als GAS bei 38 EUR/MWh Referenzgaspreis.
Quelle: Side-Computation (RunSpec, config=GAS mode=optimize / config=ELEC mode=redispatch, Kapazitaeten je Regime fix auf den jeweiligen Day-Ahead-Kernlauf), gas_price_override=38.0, Run 20261027T101549. Alle 8 Laufpaare is_optimal=True.

## 5. Niveau-/Struktureffekt-Zerlegung (neue SMARD-Preise, Methode wie Run 20261026T150941)

**KORREKTUR gegenueber der zuerst gelieferten Fassung:** LCOH_inc(AgNes, k_niveauneutral) wurde dort falsch gebildet - als Subtrahend wurde faelschlich totex_elec_eur von StromNEV/DA verwendet statt einer eigenen K_base-Rechnung UNTER DEMSELBEN k_niveauneutral. Fix: K_base (Config=BASE, netz_regime=agnes, k=k_niveauneutral, C frei optimiert, Q_base=0 da BASE keinen Waermeerzeuger hat) separat geloest; LCOH_inc(AgNes,k_neutral) = (K_site - K_base) / Q. Nachfolgend die korrigierte Zerlegung mit explizit ausgegebenem K_site, K_base, Q je Standort.

Methode: k_niveauneutral = LP(>=2500h) + AP(>=2500h)*BNS_realisiert/1000 (statt generischem k bei t_B=2.500h); gleiche alpha/f/t_B-Struktur; Kapazitaeten (ELEC/K_site) fix auf den AgNes/Day-Ahead-Kernlauf, Dispatch+C frei redispatcht; K_base (BASE, kein Waermeerzeuger) mit freiem C unter demselben k_niveauneutral optimiert. delta_struktureffekt = LCOH_inc(AgNes, k_niveauneutral) - LCOH_inc(StromNEV, Day-Ahead); delta_niveaueffekt = delta_netz_total - delta_struktureffekt.

| Standort | BNS realisiert [h/a] | k original [EUR/kW·a] | k niveauneutral [EUR/kW·a] | K_site [EUR] | K_base [EUR] | Q [MWh] | Q_base (Check, muss 0 sein) | LCOH_inc(AgNes,k_orig) | LCOH_inc(AgNes,k_neutral) | k-Richtung plausibel? |
|---|---|---|---|---|---|---|---|---|---|---|
| Lebensmittel | 4.955 | 219,97 | 229,05 | 12.905.379 | 8.631.608 | 75.046,4 | 0,0000 | 56,94 | 56,95 | True |
| Chemie | 6.513 | 219,97 | 234,82 | 9.284.449 | 6.236.255 | 53.474,3 | 0,0000 | 56,34 | 57,00 | True |
| Metall | 1.460 | 215,91 | 194,58 | 215.302 | 200.435 | 254,5 | 0,0000 | 58,45 | 58,42 | True |
| Papier | 4.956 | 148,62 | 173,67 | 56.363.498 | 43.069.316 | 232.766,8 | 0,0000 | 57,01 | 57,11 | True |

Erwartungscheck: bei k_niveauneutral > k_original steigt LCOH_inc(AgNes) leicht (Lebensmittel, Chemie, Papier); bei k_niveauneutral < k_original sinkt sie (Metall). Alle 4 Standorte bestehen diesen Check.

| Standort | DeltaNetz gesamt [EUR/MWh_th] | davon Struktureffekt | davon Niveaueffekt | Residuum (Identitaetscheck) |
|---|---|---|---|---|
| Lebensmittel | +8,50 | +8,505 | -0,006 | 0.00e+00 |
| Chemie | +11,33 | +11,989 | -0,664 | 0.00e+00 |
| Metall | -0,05 | -0,090 | +0,037 | 0.00e+00 |
| Papier | +2,01 | +2,113 | -0,101 | 0.00e+00 |

Vergleich zur alten Zerlegung (Run 20261026T150941, alte Datenhalter-Preise):

| Standort | alt DeltaNetz | alt Struktureffekt | alt Niveaueffekt | neu DeltaNetz | neu Struktureffekt | neu Niveaueffekt |
|---|---|---|---|---|---|---|
| Lebensmittel | +15,08 | +19,48 | -4,40 | +8,50 | +8,505 | -0,006 |
| Chemie | +8,53 | +12,62 | -4,09 | +11,33 | +11,989 | -0,664 |
| Metall | -8,46 | +85,91 | -94,37 | -0,05 | -0,090 | +0,037 |
| Papier | +4,87 | +17,32 | -12,45 | +2,01 | +2,113 | -0,101 |

Quelle neu: Side-Computation (RunSpec mode=redispatch fuer K_site, mode=optimize fuer K_base, TARIFFS[level].k_eur_kw_a temporaer ueberschrieben), basierend auf kpi_s1_s4.parquet + lcoh_inc.csv, Run 20261027T101549. Alle 8 Laeufe (4x K_site + 4x K_base) is_optimal=True, Identitaet Struktur+Niveau=DeltaNetz exakt erfuellt (Residuum 0,00e+00 an allen 4 Standorten). Quelle alt: ZWF_offene_Punkte.md A2, Run 20261026T150941 (Datenhalter-Preise, vor SMARD-Umstellung).

## 6. fig03_core_results: Leerraum zwischen Panels und Legenden reduziert

Geaendert in agnes_p2h.py UND regenerate_figures.py (Dual-Pflege):
- `fig_size(7.0)` -> `fig_size(6.2)` (Abbildungshoehe 7,0cm -> 6,2cm)
- `subplots_adjust(bottom=0.42, top=0.86)` -> `subplots_adjust(bottom=0.37, top=0.85)`
- Legenden-`bbox_to_anchor`-y: `-0.12` -> `-0.09` (beide Legenden)
- Neu erzeugt (nur fig03, aus bereits vorhandenen Daten, kein Neu-Solve) fuer Run 20261027T101549.
- Verifiziert durch visuelle Pruefung: kein Ueberlapp zwischen Legendentitel "Technologien (b, c)" und Tick-Label "Papier" (erste Fassung mit bottom=0.33/y=-0.06 hatte diesen Ueberlapp, korrigiert).
