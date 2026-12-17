# Teil A2 (v15): Hub-Mechanismus — Ergebnis in einer Tabelle

Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver). Hub, WP0, 146 MWh, HK2 (Stadtbach). Weitere Tabellen des Mechanismus (Wärme je Erzeugerklasse, Engpassstunden, Preisquartile): `hub_mechanismus.md`.

| Punkt | Entlademodus | Anschluss [MW] | UB [k€/a] | LB [k€/a] | Breite [%] | S_T gegen ohne Speicher (UB-Basis) [k€/a] | Zyklen/a |
|---|---|---|---|---|---|---|---|
| SB-HK2-WP0-T146-hub | Vorwärmung (Standard) | 50 | 24,219.2 | 24,216.2 | 0.013 | 379.4 | 241.6 |
| SB-HK2-WP0-T146-hub-mask | nur direkt (Maske, ≤ 92 °C) | 50 | 24,218.7 | 24,216.4 | 0.009 | 379.9 | 241.2 |
| SB-HK2-WP0-T146-hub-100MW | Vorwärmung (Standard) | 100 | 24,274.2 | 24,263.8 | 0.043 | 324.5 | 256.3 |

**Maske gegen Vorwärmung:** TAC(Maske) − TAC(Vorwärmung) liegt in [-2.8; 2.5] k€/a (die 0 liegt im Intervall: kein messbarer Unterschied).
**100 MW gegen 50 MW (Wert der 50-MW-Grenze):** TAC(100 MW) − TAC(50 MW) liegt in [44.5; 58.0] k€/a (aufgelöst); beide Punkte sind im Lauf mit demselben Tank und denselben Preisen bezahlt, der Anschluss des 100-MW-Punkts ist teurer.

**Zerlegung:** Investition (Zeilen Capex und Aktivierung: Tank, Anschluss, Annuität) 50 MW 169.0, 100 MW 260.7, Unterschied +91.7 k€/a; **Betriebsersparnis durch die zusätzlichen 50 MW** (Kosten ohne Investitionszeilen, 50 MW − 100 MW): [33.7; 47.2] k€/a. Die zusätzlichen 50 MW Anschluss kosten mehr, als sie im Betrieb sparen: bei dem angesetzten Anschlusspreis wären mehr als 50 MW unwirtschaftlich (die Betriebszeile enthält die Betriebskosten fix, die mit der Investition steigen).

