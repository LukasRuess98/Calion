# v12 Stufe 1c — Auswertungstabellen (ohne Solver, aus `runs_v12.csv`)

Erzeugt von `scripts/paper_2/v12_eval.py`. k€/a, sofern nicht anders angegeben. Intervalle aus den zertifizierten Schranken (UB/LB); *aufgelöst* = Intervall enthält die 0 nicht; positiv = günstiger als ohne die Komponente. **Speicherwerte und Preisvarianten: siehe `endtabelle.md`** (v13.1); dieser Bericht enthält Einsparung S, Interaktion I_S, Entlademodus und Mechanismus.

**Hinweise:** (1) Stufe 2 ist nicht gerechnet. (2) WP=0 mit TES an der Quelle ist ein analytischer Eckpunkt (TES nicht ladbar ohne WP). (3) *imprecise* = Breite über Toleranz (SB 0,10 %, MM 0,20 %); als ungenau akzeptiert, nicht neu gerechnet. (4) Tabelle 1 zeigt die Preisvariante (i) „wie gerechnet“ (alter Tankpreis, Anbindung 146 / 3,5 MW).

## 1  Einsparung S gegen (0,0) derselben HK-Stufe (Preisvariante i)

| Netz | HK | WP [MW] | TES [MWh] | Standort | Quelle | S [k€/a] | Urteil | imprecise |
|---|---|---|---|---|---|---|---|---|
| SB | HK0 | 8 | 0 | none | solved | [87.3; 127.8] | guenstiger |  |
| SB | HK0 | 0 | 146 | hub | solved | [35.3; 93.7] | guenstiger | ja |
| SB | HK0 | 8 | 146 | hub | solved | [104.6; 166.3] | guenstiger | ja |
| SB | HK0 | 0 | 146 | source | analytic | [-781.9; -738.6] | teurer |  |
| SB | HK0 | 8 | 146 | source | solved | [-334.9; -299.4] | teurer |  |
| SB | HK2 | 8 | 0 | none | solved | [617.4; 689.3] | guenstiger | ja |
| SB | HK2 | 0 | 146 | hub | solved | [-90.8; -52.1] | teurer |  |
| SB | HK2 | 8 | 146 | hub | solved | [487.6; 532.6] | guenstiger |  |
| SB | HK2 | 0 | 146 | source | analytic | [-621.8; -549.4] | teurer | ja |
| SB | HK2 | 8 | 146 | source | solved | [403.7; 458.4] | guenstiger |  |
| MM | HK0 | 1 | 0 | none | solved | [-102.2; -101.7] | teurer |  |
| MM | HK0 | 0 | 14 | hub | solved | [-51.1; -50.7] | teurer |  |
| MM | HK0 | 1 | 14 | hub | solved | [-161.6; -160.3] | teurer |  |
| MM | HK0 | 0 | 14 | source | analytic | [-62.3; -61.9] | teurer |  |
| MM | HK0 | 1 | 14 | source | solved | [-159.3; -158.1] | teurer |  |
| MM | HK2 | 1 | 0 | none | solved | [-104.4; -103.5] | teurer |  |
| MM | HK2 | 0 | 14 | hub | solved | [-37.1; -36.7] | teurer |  |
| MM | HK2 | 1 | 14 | hub | solved | [-148.0; -146.8] | teurer |  |
| MM | HK2 | 0 | 14 | source | analytic | [-46.3; -45.9] | teurer |  |
| MM | HK2 | 1 | 14 | source | solved | [-145.7; -145.0] | teurer |  |

## 4  Entlademodus und ΔT_TES (RQ1)

| Netz | HK | WP | Standort | TES [MWh] | Zyklen/a | Direktentladung | ΔT_TES [K] |
|---|---|---|---|---|---|---|---|
| SB | HK0 | 0 | hub | 146 | 161.7 | 0.00 | 27.5 |
| SB | HK0 | 8 | hub | 146 | 149.3 | 0.00 | 27.5 |
| SB | HK0 | 8 | source | 146 | 116.8 | 0.10 | 27.5 |
| SB | HK2 | 0 | hub | 146 | 228.9 | 0.00 | 44.0 |
| SB | HK2 | 8 | hub | 146 | 210.7 | 0.00 | 44.0 |
| SB | HK2 | 8 | source | 146 | 75.3 | 0.99 | 44.0 |
| MM | HK0 | 0 | hub | 14 | 5.1 | 0.81 | 25.4 |
| MM | HK0 | 1 | hub | 14 | 5.5 | 0.82 | 25.4 |
| MM | HK0 | 1 | source | 14 | 11.3 | 0.95 | 25.4 |
| MM | HK2 | 0 | hub | 14 | 4.0 | 1.00 | 38.0 |
| MM | HK2 | 1 | hub | 14 | 4.5 | 1.00 | 38.0 |
| MM | HK2 | 1 | source | 14 | 11.1 | 1.00 | 38.0 |

## 5  Mechanismus: größte Betriebskostenzeilen (Top 5, Δ = TES-Auslegung − gleiche WP ohne TES, k€/a)

| Netz | HK | WP | Standort | 1 | 2 | 3 | 4 | 5 | Σ Betrieb |
|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | 0 | hub | Grid_sell_revenue -501.1 | Fuel 49.7 | Demand_charge -8.1 | CO2 3.7 | OM_variable 3.7 | -456.9 |
| SB | HK0 | 8 | hub | Grid_sell_revenue -441.0 | Fuel 32.0 | Demand_charge -2.2 | OM_variable 2.2 | Dump -1.7 | -409.9 |
| SB | HK0 | 8 | source | Fuel -447.3 | Grid_sell_revenue 172.2 | CO2 -98.4 | OM_variable -33.1 | Demand_charge -2.2 | -408.2 |
| SB | HK2 | 0 | hub | Grid_sell_revenue -706.3 | Fuel 55.2 | CO2 -17.0 | OM_variable 2.4 | Dump -2.1 | -667.8 |
| SB | HK2 | 8 | hub | Grid_sell_revenue -597.8 | Fuel 59.0 | Demand_charge -21.1 | CO2 -15.0 | Grid_energy -7.5 | -583.2 |
| SB | HK2 | 8 | source | Fuel -547.8 | Grid_sell_revenue 274.2 | CO2 -128.6 | OM_variable -20.0 | Grid_energy 3.3 | -418.5 |
| MM | HK0 | 0 | hub | Fuel -7.7 | CO2 -4.2 | OM_variable 0.2 | Demand_charge 0.1 | Grid_energy 0.1 | -11.6 |
| MM | HK0 | 1 | hub | Fuel -2.2 | CO2 -2.0 | Demand_charge 1.0 | Grid_energy 0.2 | Grid_sell_revenue -0.1 | -3.2 |
| MM | HK0 | 1 | source | Fuel -15.0 | Demand_charge 8.4 | Grid_energy 4.4 | Pressure_slack -2.8 | CO2 -1.2 | -5.8 |
| MM | HK2 | 0 | hub | Fuel -6.0 | CO2 -3.2 | Grid_sell_revenue -0.5 | OM_variable 0.2 | Dump -0.1 | -9.6 |
| MM | HK2 | 1 | hub | Fuel -1.8 | CO2 -1.6 | Demand_charge 0.8 | Grid_sell_revenue -0.4 | Grid_energy 0.2 | -2.9 |
| MM | HK2 | 1 | source | Fuel -15.2 | Demand_charge 8.0 | Grid_energy 4.5 | Pressure_slack -2.2 | CO2 -1.0 | -5.6 |
