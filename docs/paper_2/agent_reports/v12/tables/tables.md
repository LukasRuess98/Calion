# v12 Stufe 1c — Auswertungstabellen (ohne Solver, aus `runs_v12.csv`)

Erzeugt von `scripts/paper_2/v12_eval.py`. Alle Werte in k€/a, sofern nicht anders angegeben. Intervalle aus den zertifizierten Schranken (UB/LB); *aufgelöst* = Intervall enthält die 0 nicht. Positiv = günstiger als ohne die Komponente.

**Hinweise:** (1) Stufe 2 ist nicht gerechnet → Break-even-Speicherkosten nur als Stufe-1-Näherung für eine Größe (Tab. 6). (2) WP=0 mit TES an der Quelle ist ein analytischer Eckpunkt (TES nicht ladbar ohne WP). (3) *imprecise* = Breite über Toleranz (SB 0,10 %, MM 0,20 %); als ungenau akzeptiert, nicht neu gerechnet.

## 1  Einsparung S gegen (0,0) derselben HK-Stufe

| Netz | HK | WP [MW] | TES [MWh] | Standort | Quelle | S [k€/a] | Urteil | imprecise |
|---|---|---|---|---|---|---|---|---|
| SB | HK0 | 8 | 0 | none | solved | [87.3; 127.8] | guenstiger |  |
| SB | HK0 | 0 | 146 | hub | solved | [-422.7; -362.2] | teurer | ja |
| SB | HK0 | 8 | 146 | hub | solved | [-357.1; -288.8] | teurer | ja |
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

## 2  Interaktionsterm I_S = S_WT − S_W − S_T (WP × TES)

| Netz | HK | Standort | S_W | S_T (WP=0) | S_WT | **I_S** | Urteil | Eckpunkt analytisch | imprecise beteiligt |
|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | [87.3; 127.8] | [-422.7; -362.2] | [-357.1; -288.8] | **[-101.1; 25.0]** | nicht aufgeloest |  | ja |
| SB | HK0 | source | [87.3; 127.8] | [-781.9; -738.6] | [-334.9; -299.4] | **[297.6; 373.5]** | Komplemente | ja |  |
| SB | HK2 | hub | [617.4; 689.3] | [-90.8; -52.1] | [487.6; 532.6] | **[-113.4; -30.2]** | Substitute |  | ja |
| SB | HK2 | source | [617.4; 689.3] | [-621.8; -549.4] | [403.7; 458.4] | **[300.0; 426.6]** | Komplemente | ja | ja |
| MM | HK0 | hub | [-102.2; -101.7] | [-51.1; -50.7] | [-161.6; -160.3] | **[-9.0; -7.1]** | Substitute |  |  |
| MM | HK0 | source | [-102.2; -101.7] | [-62.3; -61.9] | [-159.3; -158.1] | **[4.5; 6.3]** | Komplemente | ja |  |
| MM | HK2 | hub | [-104.4; -103.5] | [-37.1; -36.7] | [-148.0; -146.8] | **[-7.6; -5.5]** | Substitute |  |  |
| MM | HK2 | source | [-104.4; -103.5] | [-46.3; -45.9] | [-145.7; -145.0] | **[4.0; 5.6]** | Komplemente | ja |  |

*Hinweis:* An der Quelle ist I_S strukturell positiv: ohne WP ist der Speicher nicht ladbar (S_T = −Annuität), mit WP nutzbar. „Komplemente“ heißt dort „ohne WP wertlos“, nicht „WP und TES verstärken sich im Betrieb“.


## 3  Speicherwert je Standort und HK, aufgeteilt (Basis: WP wie angegeben)

Speicherwert S_T = Betriebseinsparung − Speicher-Annuität − Anbindungs-Annuität. Annuitäten exakt aus den Auslegungsdaten (Tank wie im Festauslegungs-Pfad bepreist), gegen die gemessenen Kostenzeilen abgeglichen (Spalte Abgleich: ok = Modellformel trifft ΔCapex + ΔO&M_fix der Läufe auf 1 € genau).

**Zu lesen:** (i) Der Tank wird in den Festauslegungs-Läufen mit dem Altmodell α·V + β·N bepreist (1.200 €/m³ + 100 k€ je Tank), nicht mit der degressiven Kurve (`geometric_storage.py:317/407/421`, Auslegung `investable=False`); Tab. 6 zeigt, was die degressive Kurve ändert. (ii) Die Anbindung ist auf `power_to_energy_ratio × E` fest gesetzt (SB 146 MW, MM 3,5 MW; `scenario_runner.py:338-339`), nicht auf die 51,8 MW Einzelleitung der investierbaren Läufe. (iii) „darin Zyklenstrafe“: der Hilfsterm `Storage_cycling` (2 €/MWh, Entscheidung v12-M3: beibehalten) steckt in der Zielfunktion und senkt den Speicherwert um diesen Betrag (Hauptlauf, Punktwert; ohne Strafe läge der Wert mindestens so viel höher, die Obergrenze ist nicht bestimmt). (iv) Analytische Ecken (WP = 0, TES an der Quelle): Betriebsnutzen exakt 0; das Intervall ± Breite von TAC(0,0) ist konservativ.

| Netz | HK | Standort | WP-Basis | TES [MWh / m³] | Betriebseinsparung | − Speicher-Annuität | − Anbindungs-Annuität | = **Speicherwert** | Urteil | €/(MWh·a) | darin Zyklenstrafe | Abgleich |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 0 | 146 / 5530 | [337.5; 398.1] | 471.8 | 288.4 | **[-422.7; -362.2]** | Speicher lohnt nicht | [-2,895.3; -2,480.8] | 97.0 | ok |
| SB | HK0 | hub | 8 | 146 / 5530 | [297.0; 362.5] | 471.8 | 288.4 | **[-463.3; -397.7]** | Speicher lohnt nicht | [-3,173.1; -2,724.2] | 89.3 | ok |
| SB | HK0 | source | 0 | 146 / 5530 | [-21.7; 21.7] | 471.8 | 288.4 | **[-781.9; -738.6]** | Speicher lohnt nicht | [-5,355.5; -5,058.9] | 0.0 | ANALYTISCH |
| SB | HK0 | source | 8 | 146 / 5530 | [319.2; 351.9] | 471.8 | 288.4 | **[-441.0; -408.4]** | Speicher lohnt nicht | [-3,020.8; -2,797.1] | 70.1 | ok |
| SB | HK2 | hub | 0 | 146 / 3452 | [494.9; 533.5] | 297.2 | 288.4 | **[-90.8; -52.1]** | Speicher lohnt nicht | [-621.7; -356.7] | 136.8 | ok |
| SB | HK2 | hub | 8 | 146 / 3452 | [420.1; 464.7] | 297.2 | 288.4 | **[-165.5; -121.0]** | Speicher lohnt nicht | [-1,133.6; -828.5] | 125.9 | ok |
| SB | HK2 | source | 0 | 146 / 3452 | [-36.2; 36.2] | 297.2 | 288.4 | **[-621.8; -549.4]** | Speicher lohnt nicht | [-4,258.9; -3,763.3] | 0.0 | ANALYTISCH |
| SB | HK2 | source | 8 | 146 / 3452 | [336.2; 390.4] | 297.2 | 288.4 | **[-249.4; -195.2]** | Speicher lohnt nicht | [-1,708.4; -1,336.9] | 45.2 | ok |
| MM | HK0 | hub | 0 | 14 / 573 | [11.0; 11.4] | 55.2 | 6.9 | **[-51.1; -50.7]** | Speicher lohnt nicht | [-3,652.7; -3,622.3] | 0.4 | ok |
| MM | HK0 | hub | 1 | 14 / 573 | [2.5; 3.9] | 55.2 | 6.9 | **[-59.7; -58.2]** | Speicher lohnt nicht | [-4,261.6; -4,158.3] | 0.4 | ok |
| MM | HK0 | source | 0 | 14 / 573 | [-0.2; 0.2] | 55.2 | 6.9 | **[-62.3; -61.9]** | Speicher lohnt nicht | [-4,450.9; -4,423.9] | 0.0 | ANALYTISCH |
| MM | HK0 | source | 1 | 14 / 573 | [4.7; 6.1] | 55.2 | 6.9 | **[-57.4; -56.0]** | Speicher lohnt nicht | [-4,102.4; -4,003.4] | 0.8 | ok |
| MM | HK2 | hub | 0 | 14 / 383 | [9.1; 9.5] | 39.2 | 6.9 | **[-37.1; -36.7]** | Speicher lohnt nicht | [-2,648.1; -2,618.7] | 0.3 | ok |
| MM | HK2 | hub | 1 | 14 / 383 | [1.9; 3.6] | 39.2 | 6.9 | **[-44.2; -42.6]** | Speicher lohnt nicht | [-3,159.7; -3,041.1] | 0.3 | ok |
| MM | HK2 | source | 0 | 14 / 383 | [-0.2; 0.2] | 39.2 | 6.9 | **[-46.3; -45.9]** | Speicher lohnt nicht | [-3,310.0; -3,281.5] | 0.0 | ANALYTISCH |
| MM | HK2 | source | 1 | 14 / 383 | [4.2; 5.4] | 39.2 | 6.9 | **[-41.9; -40.8]** | Speicher lohnt nicht | [-2,996.4; -2,912.4] | 0.7 | ok |

## 4  Entlademodus und ΔT_TES (RQ1)

| Netz | HK | WP | Standort | TES [MWh] | Zyklen/a | Direktentladung | ΔT_TES [K] |
|---|---|---|---|---|---|---|---|
| SB | HK0 | 0 | hub | 146 | 162.0 | 0.00 | 27.5 |
| SB | HK0 | 8 | hub | 146 | 149.1 | 0.00 | 27.5 |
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
| SB | HK0 | 0 | hub | Grid_sell_revenue -503.3 | Fuel 51.8 | Demand_charge -8.1 | CO2 4.6 | OM_variable 3.9 | -454.4 |
| SB | HK0 | 8 | hub | Grid_sell_revenue -436.6 | Fuel 17.3 | Demand_charge 10.9 | Grid_energy 4.3 | OM_variable 1.2 | -403.6 |
| SB | HK0 | 8 | source | Fuel -447.3 | Grid_sell_revenue 172.2 | CO2 -98.4 | OM_variable -33.1 | Demand_charge -2.2 | -408.3 |
| SB | HK2 | 0 | hub | Grid_sell_revenue -706.3 | Fuel 55.2 | CO2 -17.0 | OM_variable 2.4 | Grid_energy 0.0 | -665.7 |
| SB | HK2 | 8 | hub | Grid_sell_revenue -597.8 | Fuel 59.0 | Demand_charge -21.1 | CO2 -15.0 | Grid_energy -7.5 | -581.9 |
| SB | HK2 | 8 | source | Fuel -547.8 | Grid_sell_revenue 274.2 | CO2 -128.6 | OM_variable -20.0 | Grid_energy 3.3 | -418.2 |
| MM | HK0 | 0 | hub | Fuel -7.7 | CO2 -4.2 | OM_variable 0.2 | Demand_charge 0.1 | Grid_energy 0.1 | -11.6 |
| MM | HK0 | 1 | hub | Fuel -2.2 | CO2 -2.0 | Demand_charge 1.0 | Grid_energy 0.2 | Grid_sell_revenue -0.1 | -3.1 |
| MM | HK0 | 1 | source | Fuel -15.0 | Demand_charge 8.4 | Grid_energy 4.4 | CO2 -1.2 | Grid_sell_revenue 0.5 | -3.0 |
| MM | HK2 | 0 | hub | Fuel -6.0 | CO2 -3.2 | Grid_sell_revenue -0.5 | OM_variable 0.2 | Demand_charge -0.0 | -9.5 |
| MM | HK2 | 1 | hub | Fuel -1.8 | CO2 -1.6 | Demand_charge 0.8 | Grid_sell_revenue -0.4 | Grid_energy 0.2 | -2.8 |
| MM | HK2 | 1 | source | Fuel -15.2 | Demand_charge 8.0 | Grid_energy 4.5 | CO2 -1.0 | Grid_sell_revenue 0.2 | -3.4 |

## 6  Break-even-Tankpreis (Stufe 1, eine Größe) und Preisproben

Break-even α*: Tankpreis in €/m³ (α·V + β·N), bei dem S_T = 0 wird, Anbindung wie gerechnet. **Preisproben sind keine Modellergebnisse:** (a) Tank nach degressiver Kurve statt α·V+β·N (Betrieb unverändert → exakt); (b) zusätzlich Anbindung auf die Spitzenleistung des Laufs statt 146 MW bzw. 3,5 MW (Einschluss, nicht neu gelöst).

| Netz | HK | Standort | WP-Basis | S_T Modell | α Modell [€/m³] | α degr. äquiv. [€/m³] | **α\* Break-even [€/m³]** | S_T Probe (a) | S_T Probe (a+b) | P bepreist / Spitze [MW] |
|---|---|---|---|---|---|---|---|---|---|---|
| SB | HK0 | hub | 0 | [-422.7; -362.2] | 1200 | 299 | [109; 265] | [-66.6; -6.0] | [-37.5; 23.0] | 146.0 / 131.3 |
| SB | HK0 | hub | 8 | [-463.3; -397.7] | 1200 | 299 | [4; 173] | [-107.1; -41.6] | [-78.1; -12.6] | 146.0 / 131.3 |
| SB | HK0 | source | 0 | [-781.9; -738.6] | 1200 | 299 | [-819; -707] | [-425.7; -382.4] | [-185.5; -142.2] | 146.0 / 24.4 |
| SB | HK0 | source | 8 | [-441.0; -408.4] | 1200 | 299 | [61; 146] | [-84.9; -52.2] | [155.4; 188.0] | 146.0 / 24.4 |
| SB | HK2 | hub | 0 | [-90.8; -52.1] | 1200 | 344 | [825; 985] | [123.3; 161.9] | [160.7; 199.4] | 146.0 / 127.0 |
| SB | HK2 | hub | 8 | [-165.5; -121.0] | 1200 | 344 | [516; 700] | [48.5; 93.1] | [86.0; 130.5] | 146.0 / 127.0 |
| SB | HK2 | source | 0 | [-621.8; -549.4] | 1200 | 344 | [-1371; -1072] | [-407.8; -335.4] | [-188.8; -116.4] | 146.0 / 35.1 |
| SB | HK2 | source | 8 | [-249.4; -195.2] | 1200 | 344 | [169; 393] | [-35.4; 18.8] | [183.6; 237.8] | 146.0 / 35.1 |
| MM | HK0 | hub | 0 | [-51.1; -50.7] | 1200 | 589 | [-73; -62] | [-19.6; -19.2] | [-18.9; -18.5] | 3.5 / 3.2 |
| MM | HK0 | hub | 1 | [-59.7; -58.2] | 1200 | 589 | [-285; -249] | [-28.1; -26.7] | [-27.4; -26.0] | 3.5 / 3.2 |
| MM | HK0 | source | 0 | [-62.3; -61.9] | 1200 | 589 | [-351; -342] | [-30.8; -30.4] | [-26.0; -25.6] | 3.5 / 1.1 |
| MM | HK0 | source | 1 | [-57.4; -56.0] | 1200 | 589 | [-230; -195] | [-25.9; -24.5] | [-21.1; -19.7] | 3.5 / 1.1 |
| MM | HK2 | hub | 0 | [-37.1; -36.7] | 1200 | 665 | [-181; -165] | [-15.7; -15.3] | [-14.7; -14.3] | 3.5 / 3.0 |
| MM | HK2 | hub | 1 | [-44.2; -42.6] | 1200 | 665 | [-447; -386] | [-22.9; -21.2] | [-21.8; -20.2] | 3.5 / 3.0 |
| MM | HK2 | source | 0 | [-46.3; -45.9] | 1200 | 665 | [-526; -511] | [-25.0; -24.6] | [-20.0; -19.6] | 3.5 / 1.0 |
| MM | HK2 | source | 1 | [-41.9; -40.8] | 1200 | 665 | [-362; -319] | [-20.6; -19.4] | [-15.6; -14.5] | 3.5 / 1.0 |
