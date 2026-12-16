# Teil A2 (v15): Hub-Mechanismus — Ergebnis in einer Tabelle

Erzeugt von `scripts/paper_2/v15_eval.py` (ohne Solver). Hub, WP0, 146 MWh, HK2 (Stadtbach). Weitere Tabellen des Mechanismus (Wärme je Erzeugerklasse, Engpassstunden, Preisquartile): `hub_mechanismus.md`.

| Punkt | Entlademodus | Anschluss [MW] | UB [k€/a] | LB [k€/a] | Breite [%] | S_T gegen ohne Speicher (UB-Basis) [k€/a] | Zyklen/a |
|---|---|---|---|---|---|---|---|
| SB-HK2-WP0-T146-hub | Vorwärmung (Standard) | 50 | 24,219.2 | 24,216.2 | 0.013 | 379.4 | 241.6 |
| SB-HK2-WP0-T146-hub-mask | nur direkt (Maske, ≤ 92 °C) | 50 | 24,218.7 | 24,216.4 | 0.009 | 379.9 | 241.2 |
| SB-HK2-WP0-T146-hub-100MW | Vorwärmung (Standard) | 100 | ausstehend | – | – | – | – |

**Maske gegen Vorwärmung:** TAC(Maske) − TAC(Vorwärmung) liegt in [-2.8; 2.5] k€/a (die 0 liegt im Intervall: kein messbarer Unterschied).

