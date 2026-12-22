# ANTWORT v16.1 auf `REPORT_v16_teilA.md`, `REPORT_v16_teil0.md` und `REPORT_v16_nachtrag.md` (2026-12-22, Freigabe durch Lukas)

Liegt unter `docs/paper_2/agent_prompts/v16_1_Stilfreigabe.md`. Unverändert committen. Danach Teil B und C von v16, **außer F8**, die erst nach
v17 Teil D kommt. Die Spuren gehören v17, v16 braucht keinen Solver.

## Stil
1. **Schrift: (i) Serif, Latin Modern** (LM Roman TT, lokal umgewandelt, nicht weitergeben). Stil freigegeben.
2. **Layout-Entscheidungen 1, 2, 7 aus Teil A angenommen:** (a) über die volle Breite, (b) und (c) darunter. Stapel je Leitung mit Raute „at least one
   feeder“. Wertangaben an den Balken.
3. **Rundung nach außen** in allen Wertangaben, auch in `figure_data`. Die untere Grenze wird abgerundet, die obere aufgerundet. In F3 also:
   - +1,43 to +1,50 / +0,09 to +0,15 / −0,32 to −0,26 M€/a (without HP)
   - mit WP bei 40 °C Rücklauf −0,32 to −0,25
   - S_W 144 to 186 / 778 to 851 k€/a
   - übrige Werte entsprechend
4. **Stufenname:** „lowered supply, 45 °C return“ statt „lowered supply“ in allen Abbildungen, Achsen und Legenden.
5. **DHN-B-Balken in F3a:**
   - Beschriftung „DHN-B (no bottleneck)“ statt „control“. Darunter „spread 19 → 20 K“, weil die Spreizung dort nicht kleiner wird.
   - Die Aussage der Abbildung lautet wie in Ihrem Vorschlag: *Lowering the supply temperature costs through transport capacity where a
     bottleneck exists and not where none exists. Lowering the return temperature restores the capacity. The value of the heat pump follows the
     bottleneck more than the COP.*

## Offene Punkte aus Teil 0
6. **Teilabsicherung F4b:** Definition „gleiches Design“ (Prüfbericht §2.4, Hub-Speicher auf beiden Seiten). Die zweite Spalte nur in der Tabelle,
   nicht in der Abbildung.
7. **Woche F5a:** Median-Woche der Heizperiode, 17.–23. Februar 2025. Die Märzwoche des Review-Papers liegt über dem 75. Perzentil.
8. **P_peak und D_a:**
   - Definitionen wie vorgeschlagen: P_peak = Stundenspitze der eingespeisten Wärme mit Verlusten bei *measured*, D_a = Verbraucherwärme.
   - Werte (203,2 MW, 660 GWh/a in DHN-A) bis auf Weiteres nur in T2. Die Abweichung zum Review-Paper (≈ 190 MW, 0,6 TWh/a) klärt Lukas.
   - Keine Prozentanteile in F2 beschriften, bis das geklärt ist.
9. **Netzform:** „Baum“ wie modelliert. F2 zeigt die Modelltopologie, die Bildunterschrift sagt „topology as modelled“. Das Wort „meshed“ nirgends.
10. **Neue Abbildungszahl:** 8 Abbildungen (mit F8) und 4 Tabellen.
    - Table 1 (Studienvergleich) baut die Writing-Session.
    - T1–T3 des Auftrags erscheinen im Manuskript als Table 2–4.
