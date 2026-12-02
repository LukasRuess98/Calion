# AGENT-AUFTRAG Paper 2 — v13.2 „Anbindung, Tankpreis im Code, zwei Neurechnungen, HK2-RL“ (2026-12-02)

Zuerst: unverändert als `docs/paper_2/agent_prompts/v13_2_Anbindung_HK2RL.md` ablegen. Antwort auf `REPORT_v13_1.md` (ca56009).
Jeder abgeschlossene Teil: sofort committen und pushen. Beweisregel wie bisher.

## Entscheidungen

| Nr | Entscheidung |
|---|---|
| 1 | **Anbindungsgrenze = die ΔT-skalierte Grenze im Code** (Massenstromgrenze der Anbindungsleitung, thermisch P_max = 51,8 MW · ΔT_TES/15 K: SB-HK0 94,9 MW, SB-HK2 151,9 MW). Physikalisch begrenzt der Leitungsquerschnitt den Massenstrom, nicht die Wärmeleistung. Die pauschalen 51,8 MW in v13.1 waren mein Fehler. Folge: **SB-HK2-Hub (beide) gültig**, **SB-HK0-Hub (beide) ungültig**. |
| 2 | **Tankpreis-Pfad in `geometric_storage.py` korrigieren** (degressive Kurve auch bei `investable=False`), eigener Commit mit Test. |
| 3 | **Neu lösen: nur die zwei SB-HK0-Hub-Punkte** (WP0-T146, WP8-T146) mit fixem `cap_p = 94,9 MW`. Nicht mit 51,8. |
| 4 | **HK2-RL nur für SB**, beide Rücklaufstufen (40 und 35 °C). MM nicht (keine Engpässe, HK2 dort nicht teurer). |
| 5 | **Variante (ii) führt.** Zyklenstrafe bleibt in der Hauptrechnung und wird im Paper als konservative Annahme offengelegt; Punktwert ohne Strafe als Sensitivität (Tabelle im Anhang). |

## Teil A — Code (vor jedem Lauf)
1. Tankpreis-Fix (Entscheidung 2). Test: Für ein vorhandenes Design gilt nach dem Build
   Ziel_neu − Ziel_alt = Tank-Annuität_degressiv − Tank-Annuität_alt (Konstante, Abweichung < 1 €), ohne Solve.
2. Prüfen, dass der cap_p-Pfad (2375bca) die **ΔT-skalierte** Grenze erzwingt (nicht 51,8). Test.
3. Ausrichtungstest aller Zeitreihen neu laufen lassen, neuen Schlüssel dokumentieren. Bilanztest R(t) und Festauslegungstest grün.
4. `git diff --stat p2-v12-stufe1c HEAD -- calion/models configs/paper_2`: darf nur Tankpreis-Pfad und cap_p-Pfad betreffen. Sonst STOPP.
5. Neuer Tag **`p2-v13-stufe1d`**.

## Teil B — Sofort, ohne Solver
Endtabelle Variante (ii) und (iii) für **SB-HK2-Hub** (beide WP-Stufen) jetzt nachtragen: Anbindung an der genutzten Spitze
(120,2 bzw. 127,0 MW ≤ 151,9). Variante (iii) wird ersetzt durch „Anbindung an der ΔT-skalierten Grenze“. Für alle übrigen
Speicherpunkte belegen, dass die genutzte Spitze unter ihrer ΔT-skalierten Grenze liegt (Tabelle).
Danach je SB-HK-Stufe: welcher Standort (Hub oder Quelle) hat bei WP8 den höheren Speicherwert in Variante (ii)?
Überlappen die Intervalle, „nicht getrennt“.

## Teil C — Läufe (`p2-v13-stufe1d`, `CALION_RUN_TAG=v13`)
**Reihenfolge:** zuerst C1, dann C2.

**C1 — SB-HK0-Hub neu (2 Punkte):** WP0-T146-hub, WP8-T146-hub, `cap_p = 94,9`, Methode wie Stufe 1c (Weg AB mit zweitem
Durchgang, Fallback Binärstart). Alte Läufe bleiben im Archiv als „ungültig (Anbindung > Grenze)“.

**C2 — HK2-RL, nur SB:** Rücklauf konstant 40 °C und 35 °C (Boden T_VL ≥ T_RL + 15 K unverändert; Vorlauf nach HK2-Heizkurve).
Konsistenzregel: dieselbe Reihe für Netzphysik, COP, Speicher-ΔT, Sperrlogik und Anbindungsgrenze (ΔT_TES ändert sich!).
Punkte je RL-Stufe: WP0-T0, WP8-T0, WP8-T146 am **besseren Standort aus Teil B bei HK2** (bei „nicht getrennt“: Hub).
Also 6 Punkte. Vorab je RL-Stufe nur lesen/rechnen: Spreizung (Mittel/Min/Max), Stunden Einspeiseleitungen ≥ 99 %,
Stunden direkte Entladung, ΔT_TES, neue Anbindungsgrenze.
Toleranz SB 0,10 %; darüber `imprecise`, nicht wiederholen.

## Teil D — Auswertung (nach den Läufen, ohne Solver)
1. Endtabelle aktualisieren (Variante ii führend, Sensitivität ohne Strafe als eigene Spalte).
2. HK2-RL-Tabelle: TAC (WP0-T0) je RL-Stufe gegenüber HK0 und HK2 — wie viel des HK2-Nachteils (+1,43 bis +1,48 M€/a)
   bleibt bei 40 / 35 °C? AVA-Wärme [GWh/a] je Stufe. Speicherwert S_T und Break-even-Tankpreis je Stufe.
3. I_S am Hub für SB-HK0 (neu) und SB-HK2.

## Ablieferung
Kurzreport nach Teil A/B (vor den Läufen) mit Laufzeitschätzung, dann Fortschritt. Nach Teil D STOPP.
Nicht starten: Stufe 2, MM-Neurechnungen, Neurechnung ungenauer Punkte, Läufe ohne Strafe.
