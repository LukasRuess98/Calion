# HK2-RL zerlegt: woher kommt die Erholung? (ohne Solver, aus den Ergebnisdateien)

Noch ausstehend (nicht gerechnet): SB-HK2RL35-WP0-T0-none, SB-HK2RL40-WP8-T0-none, SB-HK2RL35-WP8-T0-none.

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

| Größe | HK0 | HK2 (RL 45) |
|---|---|---|
| TAC [M€/a] | [23,114; 23,133] | [24,016; 24,051] ungenau |
| AVA-Wärme [GWh/a] | 341,18 | 320,57 |
| Netzverluste [GWh/a] | 19,67 | 13,24 |
| Überschuss G − D − L [GWh/a] | 0,53 | 1,96 |
| Stunden ≥ 99 % Massenstrom: ava_to_ost | 0 | 3 201 |
| Stunden ≥ 99 % Massenstrom: bmhkw_to_ost | 286 | 2 946 |
| Stunden ≥ 99 % Massenstrom: gtost_to_ost | 12 | 168 |
| Stunden mit mindestens einer Einspeiseleitung ≥ 99 % | 298 | 4 578 |
| Höchste Stundenzahl ≥ 99 % einer anderen Leitung | 0 | 0 |
| WP-Wärme [GWh/a] | 28,60 | 36,62 |
| Mittlerer COP der WP (Wärme/Strom) | 2,85 | 3,65 |
| Stromerlös [M€/a] | 9,926 | 9,044 |
| Brennstoff [M€/a] | 23,566 | 23,557 |
| CO₂ [M€/a] | 6,329 | 6,379 |
| Übrige Zeilen (O&M, Netzentgelte, Dump, Kapital) [M€/a] | 3,163 | 3,161 |
| Zielfunktion (Brennstoff + CO₂ + Übrige − Erlös) [M€/a] | 23,133 | 24,053 |
| Erzeugung AVA_FEED [GWh/a] | 341,18 | 320,57 |
| Erzeugung BMHKW [GWh/a] | 90,41 | 91,61 |
| Erzeugung GTOST [GWh/a] | 36,68 | 32,01 |
| Erzeugung HKW [GWh/a] | 107,33 | 111,24 |
| Erzeugung HWS_BOILER [GWh/a] | 24,98 | 28,65 |
| Erzeugung HWW_BOILER [GWh/a] | 28,13 | 31,24 |
| Erzeugung P2H [GWh/a] | 2,86 | 3,24 |
| Erzeugung hp_sb [GWh/a] | 28,60 | 36,62 |

## Zerlegung gegen HK2 (RL 45)

Verdrängte Nicht-AVA-Wärme = ΔAVA − ΔVerluste − ΔÜberschuss (Wärmebilanz, exakt; Δ = Stufe − Bezug). Gegen HK2 ist das die Erholung.

| Größe | HK2-RL40, WP 0 |
|---|---|
| TAC(Bezug) − TAC(Stufe) [M€/a] | [1,308; 1,367] |
| ΔAVA-Wärme [GWh/a] | +15,94 |
| ΔNetzverluste [GWh/a] | -0,73 |
| ΔÜberschuss [GWh/a] | -0,97 |
| Verdrängte Nicht-AVA-Wärme [GWh/a] | +17,63 |
| Anteil Transport (mehr AVA-Wärme im Netz) | 90,4 % |
| Anteil Netzverluste (Wärmemenge) | 4,1 % |
| Anteil weniger Überschuss | 5,5 % |
| Verluste in Geld, Obergrenze [k€/a] | 62 |
| … höchstens dieser Anteil der Erholung | 4,7 % |
| Stunden mit gesättigter Einspeisung im Bezug (HK2 (RL 45)) | 4 608 |
| ΔAVA in diesen Stunden [GWh/a] | +14,74 |
| ΔAVA in allen übrigen Stunden [GWh/a] | +1,20 |
| ΔStromerlös [M€/a] | +0,297 |
| ΔBrennstoff [M€/a] | -0,813 |
| ΔCO₂ [M€/a] | -0,300 |
| ΔÜbrige [M€/a] | +0,066 |

## Zerlegung gegen HK0

Verdrängte Nicht-AVA-Wärme = ΔAVA − ΔVerluste − ΔÜberschuss (Wärmebilanz, exakt; Δ = Stufe − Bezug). Gegen HK0 unterscheiden sich Vorlauf UND Rücklauf; die Teile haben verschiedene Vorzeichen, Anteile sind dort nur Rechengrößen.

| Größe | HK2-RL40, WP 0 |
|---|---|
| TAC(Bezug) − TAC(Stufe) [M€/a] | [-0,140; -0,096] |
| ΔAVA-Wärme [GWh/a] | -5,04 |
| ΔNetzverluste [GWh/a] | -7,15 |
| ΔÜberschuss [GWh/a] | +0,57 |
| Verdrängte Nicht-AVA-Wärme [GWh/a] | +1,54 |
| Stunden mit gesättigter Einspeisung im Bezug (HK0) | 298 |
| ΔAVA in diesen Stunden [GWh/a] | +0,48 |
| ΔAVA in allen übrigen Stunden [GWh/a] | -5,52 |
| ΔStromerlös [M€/a] | -0,506 |
| ΔBrennstoff [M€/a] | -0,313 |
| ΔCO₂ [M€/a] | -0,081 |
| ΔÜbrige [M€/a] | +0,006 |

## Lesehilfe

* Obergrenze der Verluste: jede eingesparte MWh Verlust zum teuersten Gaskessel (85,06 €/MWh_th aus der Netz-Konfiguration).
* COP: Der Rücklauf geht in diesem Modell nicht in den COP ein (COP aus Vorlauf-Heizkurve und Quellentemperatur). HK2-RL hat den HK2-Vorlauf, also dieselbe COP-Reihe: Anteil des COP an der Erholung = 0 **durch die Modellannahme**, kein Befund über reale Wärmepumpen (real stiege der COP mit niedrigerem Rücklauf eher).
* Mittelwerte des COP unterscheiden sich nur, weil die WP in anderen Stunden läuft.
