# Speicher an Hub und Quelle: Entlademenge, Ladequellen, Zyklen (146 MWh, WP 8 MW; ohne Solver)

| Größe | HK2 Hub 42,3 MW | HK2 Quelle | HK0 Hub 25 MW (ungenau) | HK0 Quelle |
|---|---|---|---|---|
| genutzte Spitze max(Qc+Qd) [MW] | 42,3 | 42,3 | 24,9 | 24,9 |
| geladen [GWh/a] | 30,70 | 11,62 | 18,00 | 18,00 |
| entladen [GWh/a] | 29,31 | 10,99 | 17,05 | 17,06 |
| Zyklen (entladen / 146 MWh) | 200,7 | 75,3 | 116,8 | 116,8 |
| Ladestunden | 2 487 | 2 856 | 1 789 | 3 453 |
| davon in derselben Stunde geladen UND entladen [GWh/a] | 0,00 | 2,33 | 0,00 | 2,72 |
| Zyklen ohne diese Durchleitung | 200,7 | 59,3 | 116,8 | 98,2 |
| Anteil am Ladestrom: WP | 3,2 % | 100,0 % | 2,7 % | 100,0 % |
| Anteil am Ladestrom: KWK (HKW, GTOST, BMHKW) | 64,2 % | 0,0 % | 62,9 % | 0,0 % |
| Anteil am Ladestrom: AVA | 32,5 % | 0,0 % | 34,3 % | 0,0 % |
| Anteil am Ladestrom: sonstige: Gaskessel | 0,0 % | 0,0 % | 0,0 % | 0,0 % |
| Anteil am Ladestrom: sonstige: P2H | 0,0 % | 0,0 % | 0,2 % | 0,0 % |
| Anteil am Ladestrom: sonstige: gleichzeitige Entladung | 0,0 % | 0,0 % | 0,0 % | 0,0 % |
| WP-Wärme gesamt [GWh/a] (COP) | 36,17 (3,64) | 45,37 (3,45) | 28,16 (2,85) | 36,67 (2,93) |
| … ohne Speicher (COP) | (3,65) | (3,65) | (2,85) | (2,85) |

## Zweite Sicht: was wird in den Ladestunden zusätzlich erzeugt? (gegen den Lauf ohne Speicher, GWh/a)

| Größe | HK2 Hub 42,3 MW | HK2 Quelle | HK0 Hub 25 MW (ungenau) | HK0 Quelle |
|---|---|---|---|---|
| Netto-Ladung in diesen Stunden | 30,70 | 9,29 | 18,00 | 15,29 |
| Δ WP | +1,39 | +7,11 | +0,79 | +6,91 |
| Δ KWK | +25,25 | +2,99 | +15,06 | +9,06 |
| Δ AVA | +4,14 | -0,00 | +2,01 | -0,11 |
| Δ Kessel | -0,25 | -0,45 | -0,23 | -0,35 |
| Δ P2H | +0,02 | -0,36 | +0,10 | -0,19 |

## Methode und Grenzen

* Quelle: der Speicher lädt laut Modell-Nebenbedingung nur aus dem Heißkanal der WP (Qc = Q_hot; im Dump geprüft) — 100 % WP ist eine Eigenschaft des Standort-Modells, kein Ergebnis.
* Hub: stündliche Rückverfolgung mit proportionaler Mischung an jedem Knoten (Erzeuger + Rohrzuflüsse + Entladung); die Ladung nimmt die Mischung von j_hkw. Es ist eine Zuordnungskonvention, keine messbare Größe.
* Zweite Sicht: Differenz zweier getrennt optimierter Läufe (Lücken bis 0,17 %); sie zeigt, was für das Laden hochfährt, enthält aber auch andere Verschiebungen. Summe der Δ = Netto-Ladung + Änderung von Verlust und Überschuss in diesen Stunden.
* Knotenbilanz-Kontrolle: kleinster Knotenrest (Zufluss − Abfluss − Bedarf − Ladung) je Lauf [MW]: HK2 Hub 42,3 MW -0.000, HK2 Quelle -0.000, HK0 Hub 25 MW -0.000, HK0 Quelle -0.000 (≥ 0 bis auf Rundung).
