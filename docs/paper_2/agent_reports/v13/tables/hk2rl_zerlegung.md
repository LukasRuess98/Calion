# HK2-RL zerlegt: woher kommt die Erholung? (ohne Solver, aus den Ergebnisdateien)

Noch ausstehend (nicht gerechnet): SB-HK2RL35-WP0-T0-none, SB-HK2RL35-WP8-T0-none.

## WP 0 MW, ohne Speicher

| Größe | HK0 | HK2 (RL 45) | HK2-RL40 |
|---|---|---|---|
| TAC [M€/a] | [23,220; 23,242] | [24,669; 24,705] ungenau | [23,338; 23,360] |
| AVA-Wärme [GWh/a] | 341,49 | 320,51 | 336,45 |
| Netzverluste [GWh/a] | 19,67 | 13,24 | 12,52 |
| Überschuss G − D − L [GWh/a] | 0,53 | 2,07 | 1,10 |
| Stunden ≥ 99 % Massenstrom: ava_to_ost | 0 | 3 186 | 840 |
| Stunden ≥ 99 % Massenstrom: bmhkw_to_ost | 286 | 3 024 | 1 524 |
| Stunden ≥ 99 % Massenstrom: gtost_to_ost | 12 | 168 | 60 |
| Stunden mit mindestens einer Einspeiseleitung ≥ 99 % | 298 | 4 608 | 2 028 |
| Höchste Stundenzahl ≥ 99 % einer anderen Leitung | 0 | 0 | 0 |
| Mittlerer COP der WP | keine WP | keine WP | keine WP |
| Stromerlös [M€/a] | 11,320 | 10,517 | 10,814 |
| Brennstoff [M€/a] | 25,547 | 26,048 | 25,235 |
| CO₂ [M€/a] | 6,729 | 6,949 | 6,649 |
| Übrige Zeilen (O&M, Netzentgelte, Dump, Kapital) [M€/a] | 2,285 | 2,225 | 2,291 |
| Zielfunktion (Brennstoff + CO₂ + Übrige − Erlös) [M€/a] | 23,242 | 24,705 | 23,360 |
| Erzeugung AVA_FEED [GWh/a] | 341,49 | 320,51 | 336,45 |
| Erzeugung BMHKW [GWh/a] | 90,83 | 93,99 | 90,09 |
| Erzeugung GTOST [GWh/a] | 37,48 | 32,49 | 34,72 |
| Erzeugung HKW [GWh/a] | 126,28 | 134,35 | 126,51 |
| Erzeugung HWS_BOILER [GWh/a] | 26,82 | 30,86 | 27,63 |
| Erzeugung HWW_BOILER [GWh/a] | 32,08 | 37,09 | 32,82 |
| Erzeugung P2H [GWh/a] | 5,18 | 5,99 | 5,37 |

## WP 8 MW, ohne Speicher

| Größe | HK0 | HK2 (RL 45) | HK2-RL40 |
|---|---|---|---|
| TAC [M€/a] | [23,114; 23,133] | [24,016; 24,051] ungenau | [22,922; 22,951] ungenau |
| AVA-Wärme [GWh/a] | 341,18 | 320,57 | 336,38 |
| Netzverluste [GWh/a] | 19,67 | 13,24 | 12,52 |
| Überschuss G − D − L [GWh/a] | 0,53 | 1,96 | 1,12 |
| Stunden ≥ 99 % Massenstrom: ava_to_ost | 0 | 3 201 | 795 |
| Stunden ≥ 99 % Massenstrom: bmhkw_to_ost | 286 | 2 946 | 1 470 |
| Stunden ≥ 99 % Massenstrom: gtost_to_ost | 12 | 168 | 60 |
| Stunden mit mindestens einer Einspeiseleitung ≥ 99 % | 298 | 4 578 | 1 974 |
| Höchste Stundenzahl ≥ 99 % einer anderen Leitung | 0 | 0 | 0 |
| WP-Wärme [GWh/a] | 28,60 | 36,62 | 31,70 |
| Mittlerer COP der WP (Wärme/Strom) | 2,85 | 3,65 | 3,59 |
| Stromerlös [M€/a] | 9,926 | 9,044 | 9,442 |
| Brennstoff [M€/a] | 23,566 | 23,557 | 23,053 |
| CO₂ [M€/a] | 6,329 | 6,379 | 6,158 |
| Übrige Zeilen (O&M, Netzentgelte, Dump, Kapital) [M€/a] | 3,163 | 3,161 | 3,182 |
| Zielfunktion (Brennstoff + CO₂ + Übrige − Erlös) [M€/a] | 23,133 | 24,053 | 22,951 |
| Erzeugung AVA_FEED [GWh/a] | 341,18 | 320,57 | 336,38 |
| Erzeugung BMHKW [GWh/a] | 90,41 | 91,61 | 88,69 |
| Erzeugung GTOST [GWh/a] | 36,68 | 32,01 | 34,25 |
| Erzeugung HKW [GWh/a] | 107,33 | 111,24 | 105,56 |
| Erzeugung HWS_BOILER [GWh/a] | 24,98 | 28,65 | 25,76 |
| Erzeugung HWW_BOILER [GWh/a] | 28,13 | 31,24 | 28,17 |
| Erzeugung P2H [GWh/a] | 2,86 | 3,24 | 3,10 |
| Erzeugung hp_sb [GWh/a] | 28,60 | 36,62 | 31,70 |

## Zerlegung gegen HK2 (RL 45)

Verdrängte Nicht-AVA-Wärme = ΔAVA − ΔVerluste − ΔÜberschuss (Wärmebilanz, exakt; Δ = Stufe − Bezug). Gegen HK2 ist das die Erholung.

| Größe | HK2-RL40, WP 0 | HK2-RL40, WP 8 |
|---|---|---|
| TAC(Bezug) − TAC(Stufe) [M€/a] | [1,308; 1,367] | [1,065; 1,129] |
| ΔAVA-Wärme [GWh/a] | +15,94 | +15,81 |
| ΔNetzverluste [GWh/a] | -0,73 | -0,73 |
| ΔÜberschuss [GWh/a] | -0,97 | -0,84 |
| Verdrängte Nicht-AVA-Wärme [GWh/a] | +17,63 | +17,38 |
| Anteil Transport (mehr AVA-Wärme im Netz) | 90,4 % | 91,0 % |
| Anteil Netzverluste (Wärmemenge) | 4,1 % | 4,2 % |
| Anteil weniger Überschuss | 5,5 % | 4,9 % |
| Verluste in Geld, Obergrenze [k€/a] | 62 | 62 |
| … höchstens dieser Anteil der Erholung | 4,7 % | 5,8 % |
| Stunden mit gesättigter Einspeisung im Bezug (HK2 (RL 45)) | 4 608 | 4 578 |
| ΔAVA in diesen Stunden [GWh/a] | +14,74 | +14,72 |
| ΔAVA in allen übrigen Stunden [GWh/a] | +1,20 | +1,09 |
| ΔStromerlös [M€/a] | +0,297 | +0,398 |
| ΔBrennstoff [M€/a] | -0,813 | -0,504 |
| ΔCO₂ [M€/a] | -0,300 | -0,221 |
| ΔÜbrige [M€/a] | +0,066 | +0,021 |
| COP Stufe / Bezug | – | 3,59 / 3,65 |
| COP-Reihe: gemeinsame WP-Stunden, größte Abweichung | – | 4 842 h, 9e-16 |

## Zerlegung gegen HK0

Verdrängte Nicht-AVA-Wärme = ΔAVA − ΔVerluste − ΔÜberschuss (Wärmebilanz, exakt; Δ = Stufe − Bezug). Gegen HK0 unterscheiden sich Vorlauf UND Rücklauf; die Teile haben verschiedene Vorzeichen, Anteile sind dort nur Rechengrößen.

| Größe | HK2-RL40, WP 0 | HK2-RL40, WP 8 |
|---|---|---|
| TAC(Bezug) − TAC(Stufe) [M€/a] | [-0,140; -0,096] | [0,163; 0,211] |
| ΔAVA-Wärme [GWh/a] | -5,04 | -4,80 |
| ΔNetzverluste [GWh/a] | -7,15 | -7,15 |
| ΔÜberschuss [GWh/a] | +0,57 | +0,59 |
| Verdrängte Nicht-AVA-Wärme [GWh/a] | +1,54 | +1,76 |
| Stunden mit gesättigter Einspeisung im Bezug (HK0) | 298 | 298 |
| ΔAVA in diesen Stunden [GWh/a] | +0,48 | +0,48 |
| ΔAVA in allen übrigen Stunden [GWh/a] | -5,52 | -5,28 |
| ΔStromerlös [M€/a] | -0,506 | -0,484 |
| ΔBrennstoff [M€/a] | -0,313 | -0,513 |
| ΔCO₂ [M€/a] | -0,081 | -0,172 |
| ΔÜbrige [M€/a] | +0,006 | +0,019 |
| COP Stufe / Bezug | – | 3,59 / 2,85 |
| COP-Reihe: gemeinsame WP-Stunden, größte Abweichung | – | 4 353 h, 1 |

## Lesehilfe

* Obergrenze der Verluste: jede eingesparte MWh Verlust zum teuersten Gaskessel (85,06 €/MWh_th aus der Netz-Konfiguration).
* COP: Der Rücklauf geht in diesem Modell nicht in den COP ein (COP aus Vorlauf-Heizkurve und Quellentemperatur). HK2-RL hat den HK2-Vorlauf, also dieselbe COP-Reihe: Anteil des COP an der Erholung = 0 **durch die Modellannahme**, kein Befund über reale Wärmepumpen (real stiege der COP mit niedrigerem Rücklauf eher).
* Mittelwerte des COP unterscheiden sich nur, weil die WP in anderen Stunden läuft.
