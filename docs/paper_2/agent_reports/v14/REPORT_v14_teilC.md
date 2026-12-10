# v14 Teil C — Auswertung ohne Solver (Stand 2026-12-10, 13:40)

Auftrag vom 10.12.: Endtabelle (Variante ii führend, Spalte ohne Strafe, Speicherwert in Betrieb / Tank / Anschluss, Break-even-Tankpreis), I_S an Hub und Quelle, HK2-RL-Tabelle mit v14-Zahlen, v13 gegen v14. Alle Zahlen aus den zertifizierten Schranken (UB/LB) von `runs_v14.csv`, 13 von 16 Punkten; Stadtbach, Memmingen gesperrt. Erzeugt von `scripts/paper_2/v14_eval.py`, Tests `tests/v12/test_v14_eval.py` (13 grün).

**Noch nicht gerechnet, Zeilen stehen als „ausstehend“ in den Tabellen:** B3 (`SB-HK0-WP8-T146-source`, läuft, Spur A), B5 (`SB-HK2RL35-WP8-T146-hub`, läuft, Spur B), B7 (`SB-HK2RL35-WP0-T146-hub`, Stufe 4, startet hinter B3 auf Spur A). Nach jedem fertigen Punkt: `python scripts/paper_2/v14_eval.py` neu laufen lassen, dann füllen sich Endtabelle, I_S (HK0-Quelle, RL35-Hub), Standortvergleich und HK2-RL-Speicherzeilen. Alle Punkte mit Wärmepumpe tragen `wrg_unit_unconfirmed = yes` (WP0: `no_hp`); das steht in jeder Tabelle.

Dateien in `tables/`: `endtabelle.md/.csv` (E1 Hauptvariante, E2 Variante i neben ii, E3 Kennzahlen, E4 I_S, E5 Hub gegen Quelle), `t2_interaction_IS.csv`, `standort_vergleich.csv`, `hk2rl.md/.csv`, `alt_gegen_neu.md/.csv`, `abgleich_kostenzeilen.csv` (A_tank + A_conn gegen gemessene Investitionszeilen: 0 Abweichungen ≥ 1 €).

## Befunde

1. **Speicherwert am Hub, Variante (ii), k€/a:** HK0 WP0 [134; 196], WP8 [72; 155]; HK2 WP0 [340; 382], WP8 [246; 290]. Ohne Strafe (Punktschätzung): 261 / 190 / 524 / 409. Break-even-Tankpreis liegt weit über dem angesetzten (WP0 / WP8, €/m³: HK0 [645; 805] / [483; 700] gegen 299; HK2 [1.750; 1.925] / [1.359; 1.543] gegen 344).
2. **Der Anstieg gegen v13 am Hub kommt vom Anschluss, nicht vom Betrieb.** Betriebseinsparung B am Hub ändert sich gegen v13 nicht auflösbar (Δ-Intervalle enthalten die 0, z. B. HK2 WP8 [−37; +52] k€), die Anschlussannuität fällt von 187 / 237–251 auf 99 k€ (50 MW fest, A5). Ein Anschluss von 50 MW kostet am Hub also keinen auflösbaren Betriebswert, obwohl v13 95–127 MW nutzte. Vorbehalt: Datenfix und Modellfix wirken im selben Vergleich mit; getrennt ist das ohne neuen Solver nicht.
3. **Der Anschluss bindet am Hub:** Qc + Qd erreicht die 50 MW in 305–498 h/a (HK0 363 / 305, HK2 498 / 431). Der Hubwert ist deshalb eine Untergrenze für einen größeren Anschluss; die Aussage „50 MW genügt“ ist nicht belegt (an der Quelle bindet er nie, Spitze 33 MW).
4. **Quelle (HK2, WP8):** S_T [−42; 8] k€/a, nicht aufgelöst; v13 war [169; 224]. Der Betriebswert B bricht um 180–284 k€ ein (aufgelöst), Entladung 10.987 → 6.059 MWh, Zyklen 75 → 42. Das passt zu A2 (Warmkanal zählt jetzt gegen die Quellgrenze), ist aber nicht einzeln gerechnet. Break-even-Tankpreis [170; 375] €/m³ gegen angesetzt 344 → Grenzfall.
5. **Hub gegen Quelle bei gleichem Anschluss (HK2, WP8):** Hub höher um [271; 299] k€/a, Intervalle getrennt (TAC Hub − TAC Quelle [−333; −304] k€). In v13 stand „Quelle höher“ ([−102; −75]); diese Richtung ist mit v14 umgekehrt. HK0 folgt mit B3.
6. **I_S:** HK2-Hub [−137; −50] Substitute (v13 [−113; −30]); HK0-Hub [−125; 21] nicht aufgelöst (v13 ebenfalls); HK2-Quelle [67; 196] strukturell (WP0-Ecke analytisch; v13 [300; 427]); HK0-Quelle und RL35-Hub ausstehend.
7. **HK2-RL (ohne Speicher):** HK2-Nachteil gegen HK0 bei WP0 [1,44; 1,50] M€/a; RL40 behält 6–10 %, RL35 liegt unter HK0 (−22…−18 %, [−0,31; −0,26] M€/a). AVA-Wärme 320,5 → 336,7 → 338,5 GWh (HK0 341,6). Stunden mit voller Einspeiseleitung (≥ 99 %): 4.554 (HK2) → 2.043 (RL40) → 815 (RL35), HK0 314. SCOP WP8: HK0 2,86; HK2 3,94; RL40 3,99; RL35 4,07 — steigt jetzt mit sinkendem Rücklauf (v13: 3,65 / 3,59 / 3,57, A3). Es gibt in v14 keinen RL40-Speicherpunkt; RL35-Speicher kommt mit B5 und B7.
8. **Alt gegen neu:** WP0-T0 isoliert den Datenfix: TAC −0,07…−0,15 M€/a (Differenz der besten Werte −106…−121 k€, ≈ −0,5 %), bei allen vier HK-Stufen gleich groß. Der Wärmepumpenwert S_W steigt (HK0 [87; 128] → [144; 185], HK2 [617; 689] → [779; 851], RL35 [334; 382] → [521; 575]), also Datenfix plus A2/A3 zusammen. Die Zahlen v13 sind überholt (3-h-Eingänge); der Vergleich zeigt die Größe des Unterschieds.

## Grenzen

- Imprecise sind u. a. beide HK0-Hubs, HK2-WP0-T0 und -WP8-T0 (und damit alle HK2-Speicherzeilen) sowie alle RL-Punkte; die Intervalle sind dort breit, das steht in den Tabellen je Zeile.
- Die Ursachen in 2 und 4 sind aus den Intervallen und der Konstruktion der Änderungen gelesen, nicht mit einem getrennten Lauf je Änderung belegt.
- Memmingen nicht ausgewertet (gesperrt bis A6 Q1/Q2). Zyklenstrafe 2 €/MWh bleibt ohne Quelle; Hauptintervall mit Strafe.
