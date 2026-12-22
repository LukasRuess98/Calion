# AGENT-AUFTRAG Paper 2 — v17 „Speichergröße und Kausalität des Engpasses“ (2026-12-22, Fassung 3 nach Prüfschleife)

Liegt bereits unter `docs/paper_2/agent_prompts/v17_Speichergroesse.md` (Branch `p2_v9_consolidation`). Unverändert committen.
Anlass: Prüfschleife 1 der Writing-Session. Die Speichergrößen 146 MWh (DHN-A) und 14 MWh (DHN-B) sind nie dimensioniert worden. Sie stammen
aus einer Leiter von Speicherstunden. Lukas hat am 22.12. eine Größenvariation freigegeben. Beweisregel wie bisher.
`SPUR_LEER_NICHTS_FREIGEGEBEN` zuoberst in jedem Report. Jeder abgeschlossene Teil: committen und pushen.
**Kein Modellcode ändern.** Nur Konfiguration und feste Auslegungen. Braucht etwas Code: STOPP und melden.

## Rahmen (gilt für alle Teile)
- **Codezuordnung:** measured = HK0, lowered supply = HK2, 35 °C return = HK2RL35. Hub = `tes_node` S1 (DHN-A `j_hkw`, DHN-B `j_9`,
  `scenarios.yaml:91, :99`).
- **Methode wie v14/v15:** DHN-A Weg AB, DHN-B am Hub Weg A (Spalte `method` in `runs_v14.csv`). Toleranz DHN-A 0,10 %, DHN-B 0,20 %.
  MIPGap, TimeLimit je Phase und alle Umgebungsvariablen **aus den v14-Logs der Basispunkte übernehmen** (nicht die Config-Werte
  `MIPGap 0.005` / `TimeLimit 86400` in `Stadtbach_topo.yaml:932–933`). Entlademodus Standard (preheat, `CALION_TES_DISCHARGE_MODE` nicht setzen).
- **Anschluss:** Obergrenze fest 50 MW (DHN-A) bzw. 4,8 MW (DHN-B). Bepreisung Variante (ii) = genutzte Spitze × 28,2 k€/MW × 0,07005.
  Bindet der Anschluss, ist $S_T$ eine Untergrenze (Hinweis 4 in `endtabelle.md`).
- **Größen in MWh sind maßgeblich**, die Stunden mittlerer Last sind nur Bezeichnungen: DHN-A 73 / 292 / 585 MWh (1 / 4 / 8 h bei
  73,06 MW), DHN-B 2,7 / 5,4 / 26,8 MWh (2 / 4 / 20 h bei 1,34 MW). Der DHN-B-Basispunkt heißt 10,4 h.
- **Referenzläufe wiederverwenden:** T0 `SB-HK0-WP0-T0-none`, `SB-HK2-WP0-T0-none`, `SB-HK2RL35-WP0-T0-none`, `MM-HK0-WP0-T0-none`,
  `MM-HK2-WP0-T0-none`. Basispunkte `SB-HK0/HK2/HK2RL35-WP0-T146-hub`, `MM-HK0/HK2-WP0-T14-hub`.
- **Rahmung:** Die Größenreihe ist eine Kurve der **Energiekapazität bei festem Anschluss**, kein Größenoptimum.
- **Befund** (blockiert die folgenden Teile): LP-Hash weicht ab, Code nötig, Leistungsschranke weicht von 50 / 4,8 MW ab, Volumen oder
  Behälterzahl weicht vom Sollwert ab. Die Antworten auf 0.4 und 0.7 blockieren nichts.

## Teil 0 — Prüfen ohne Solver (sofort, Kurzreport)
1. **Bitgleich-Belege:** T0-Läufe und Basispunkte (oben) neu bauen, LP-Hash gleich dem Kampagnenstand. DHN-B in beiden Stufen.
2. **Neue Punkte nur bauen:** den kleinsten und den größten neuen Punkt je Netz und Stufe. Berichten: Leistungsschranke im LP, V, Behälterzahl,
   Höhe, CAPEX, ob eine Sprosse verworfen wird (`v_min_realistic_m3`). Sollwerte (V = V_Basis · E/E_Basis, A_tank in k€/a):

   | Netz und Stufe | V (A_tank) je Größe |
   |---|---|
   | DHN-A measured | 73 MWh: 2.765 m³ (71,2) · 292 MWh: 11.059 m³ (187,9) · 585 MWh: 22.156 m³ (305,6) |
   | DHN-A lowered supply | 1.726 (51,2) · 6.904 (135,1) · 13.832 m³ (219,8) |
   | DHN-A 35 °C return | 5.626 (117,1) · 11.271 m³ (190,4) |
   | DHN-B measured | 2,7 MWh: 110,6 m³ (7,5) · 5,4 MWh: 221,2 (12,2) · 26,8 MWh: 1.098 m³ (37,3) |
   | DHN-B lowered supply | 73,9 (5,6) · 147,8 (9,2) · 733,7 m³ (28,1) |

   Für A2 (andere Anschlussleistung) prüfen, dass sich nur Leistungsschranke und Annuität ändern. Die E/P-Grenzen in `storage_geometry.yaml:245`
   und `Stadtbach_topo.yaml:828` dürfen nicht greifen.
3. **Kosten im Dispatch:** Bestätigen, dass Tank- und Anschlussannuitäten nicht in den Dispatch eingehen (nur die Zyklenstrafe).
4. **Standverluste und Ladeweg:** Wie skalieren die Standverluste mit dem Volumen? Welche Anlagen laden den Hub-Speicher, mit welcher Temperatur
   (Hubknoten konstant 130 °C), lädt er auch aus Netzwasser? Datei:Zeile.
5. **Laufzeit und Spurplan:** Laufzeit je Punkt schätzen (Verfahren `laufzeitschaetzung.md`). Liegt die Gesamtschätzung über 4 Tagen: melden,
   Lukas kürzt. Prüfen, ob ein MIP-Start aus der Lösung der Nachbargröße ohne Code möglich ist (Datei:Zeile, nur melden).
6. **Einspeiseleitungen DHN-A (Vorbedingung für Teil B):** Die Geschwindigkeitsgrenze ist global (`Stadtbach_topo.yaml:132, :134, :137`) und
   wird **nicht** geändert. Der Weg ist `diameter_mm` nur der drei Leitungen `gtost_to_ost` (:315, DN350), `bmhkw_to_ost` (:322, DN250),
   `ava_to_ost` (:329, DN450). Liest der Code doch eine Geschwindigkeit je Leitung, diesen Weg mit Datei:Zeile belegen und vorziehen.
   Faktor auf den Massenstrom **2,5** (Durchmesser × 1,58), gleich für alle Läufe von Teil B. Ziel: Kapazität bei der kleinsten Stundenspreizung
   der Stufe (mindestens 15 K) ≥ 1,25 × Nennleistung jedes Erzeugers. Nur bauen und LP-Diff gegen den Basislauf: Nur Zeilen und Schranken der
   drei Leitungen dürfen sich ändern. U-Werte unverändert. Verzugsstufen (`transport_delay`) der drei Leitungen vorher und nachher berichten.
7. **Speicher am Knoten stromab der Einspeiseleitungen** (nur lesen): Wird das Laden aus Netzwasser auf die örtliche Vorlauftemperatur begrenzt?
   Datei:Zeile. Kein Lauf.
8. **Bezugsbasis:** mittlerer Vorlauf, Rücklauf und Spreizung je Netz und Stufe sowie die kleinste Stundenspreizung. Ist der Rücklauf bei *measured*
   eine Messreihe? Mittlere Last je Netz mit und ohne Netzverluste, Bilanzgrenze für beide Netze gleich. Bestätigen, dass die Leiter in DHN-B
   (1,084 MW) vom Bedarf ohne die zwei profilgefüllten Verbraucher stammt (11,74 × (1 − 0,191) = 9,50 GWh/a).

**Teil B startet direkt nach 0.6**, wenn dort kein Befund ist. Teil A startet nach dem Kurzreport zu Teil 0, wenn kein Befund ist.

## Teil A — Größenvariation am Hub (freigegeben, Lukas 22.12.)
**A1 Energiekapazität bei festem Anschluss.** Hub, ohne WP, sonst wie die Basispunkte. DHN-B mit GB-Mindestlast 10 %.
**Adaptiv:** je Stufe zuerst 4 h rechnen. Ist $S_T$(4 h) aufgelöst kleiner als $S_T$(2 h) (Grenzwert aus D.2), entfällt 8 h.

| Priorität | Netz | Stufe | neue Größen (Reihenfolge) |
|---|---|---|---|
| 1 | DHN-B | measured, lowered supply | 2 h, 4 h, 20 h |
| 2 | DHN-A | lowered supply | 4 h, 1 h, 8 h |
| 3 | DHN-A | measured | 4 h, 1 h, 8 h |
| 4 | DHN-A | 35 °C return | 4 h, 8 h |

**A2 Leistungskontrolle (2 Läufe, nach Priorität 2):** DHN-A, lowered supply, WP0, Hub: 8 h mit 100 MW, 1 h mit 25 MW. 100 MW gegen die Grenze
der Anschlussleitung (51,8 MW × ΔT/15, `storage_geometry.yaml:268`) prüfen.
**A3 Ein Fall mit WP (1 Lauf, Priorität 4):** DHN-A, lowered supply, WP 8 MW, Hub, 4 h.

**Spurplan:** Spur A beginnt mit Teil B, Spur B mit DHN-B. Danach nimmt jede freie Spur den nächsten offenen Punkt nach Priorität, lange Läufe
zuerst. Keine Wiederholung mit längerem Zeitlimit ohne Wort von Lukas.

## Teil B — Kausalität von Engpass und Spreizung (empfohlen, startet nach 0.6)
DHN-A, Faktor 2,5 auf den Massenstrom nur der drei Einspeiseleitungen (aus 0.6, als Konfigurations-Diff mit Datei:Zeile im Report).
- **B1/B2:** WP0, ohne Speicher, *measured* und *lowered supply*, Leitungen angehoben (2 Läufe).
- **B3:** gemessener Vorlauf mit konstant 45 °C Rücklauf, WP0, ohne Speicher, Leitungen wie im Basisfall (1 Lauf). Ziel ist die gemessene
  Vorlaufreihe. Geht das nur über eine neue Heizkurve (z. B. `heat_curve_stage` mit k = 1,0, `scenarios.yaml:53ff`): Abweichung der Vorlaufreihe
  gegen die Messreihe berichten und STOPP vor dem Lauf, wenn sie nicht bitgleich ist.
- **B4:** WP 8 MW, ohne Speicher, *lowered supply*, Leitungen angehoben (1 Lauf).
- **B5 (nach A1 Priorität 2):** Hub-Speicher 146 MWh, WP0, *lowered supply*, Leitungen angehoben (1 Lauf).
Zu **jedem** Lauf, auch zu den Basisläufen: Stunden ≥ 99 % je Leitung für **alle** Leitungen, besonders die Haupttrasse `hkw_to_ost` (DN600).
Bindet eine andere Leitung in ≥ 50 h, hat sich der Engpass verschoben: melden, die Differenz der Differenzen gilt dann nur für die drei Leitungen.
Netzverlustwärme [GWh/a] mit Kosten berichten.

## Teil C — entfällt
Speicher am Knoten stromab der Einspeiseleitungen wird nicht gerechnet (Modellrisiko beim Laden aus Netzwasser, 0.7 nur berichten).

## Teil D — Auswertung (ohne Solver)
1. **Größenreihe** je Netz und Stufe: E [MWh], V [m³], ΔT_TES (= 95 − T_RL,ref − 6 K), Stunden mittlerer Last, B, A_tank, A_conn, $S_T$
   (Intervalle, Variante ii), Break-even-Tankpreis, Zyklen/a, genutzte Spitze, E/P, Stunden am Anschlusslimit, Stunden mit Füllstand 100 % und 5 %.
   Kennzeichen „leistungsbegrenzt“, wenn die Stunden am Limit über denen des Basispunkts liegen.
2. **Grenzwerte** zwischen Nachbargrößen: ΔS_T(E₁→E₂) = [LB_TAC(E₁) − UB_TAC(E₂); UB_TAC(E₁) − LB_TAC(E₂)], direkt aus den TAC-Schranken der
   beiden Speicherläufe, **ohne T0 und nicht aus $S_T$-Intervallen**. Getrennt als Grenzbetriebswert ΔB/ΔE und Grenz-Tankkosten ΔA_tank/ΔE, je MWh
   und je m³. Auflösungsgrenze w₁ + w₂ je Paar angeben. **Beste Größe** = Menge aller Größen, deren TAC-Intervall das der besten überlappt,
   berichtet als „flaches Optimum zwischen x und y MWh“. Wirtschaftliches Größenfenster ($S_T$ > 0).
3. **Teilabsicherung über der Größe:** TAC(lowered supply, E) − TAC(measured, E) je Größe, gegen den Nachteil ohne Speicher.
4. **DHN-A gegen DHN-B bei gleichen Stunden mittlerer Last** (2 h, 4 h): Grenzwerte und Mittelwerte je MWh und je m³, dazu P/P_mittel, E/P und
   Stunden am Limit. Einschränkung im Report: DHN-A ist leistungsbegrenzt, DHN-B nicht.
5. **Kostensensitivität ex post** (falls 0.3 bestätigt): bestes Rasterglied und Break-even bei Tankkosten ±30 % und Exponent 0,65 / 0,776
   (`storage_geometry.yaml:29–31`). Die Kostenkurve wird an beiden Enden extrapoliert (≈ 197 €/m³ bei 22.156 m³, ≈ 1.090 €/m³ bei 74 m³): nennen.
6. **DHN-B ohne Lauf:** aus dem Lauf ohne Speicher den Überhang aus der GB-Mindestlast je Tag (Energie, Dauer). Welche Größe deckt ihn ab?
7. **Teil B:** TAC je Lauf, Nachteil *lowered supply* − *measured* mit und ohne Engpass, Anteil am Engpass als Intervall, Gegenposten Netzverluste
   (Anteil über 100 % ist möglich). WP-Wert und Speicherwert bei lowered supply mit und ohne Engpass (B4, B5). B3 in die Reihe nach Spreizung einordnen.
8. Tabellen als CSV und Markdown unter `agent_reports/v17/tables/`, nur Status `ok`/`imprecise`. Keine Abbildungen in diesem Auftrag.

## Ablieferung
Kurzreport nach Teil 0 (mit Solver-Einstellungen, Sollwert-Abgleich und Laufzeitplan). Fortschritt je Spur. Zwischenauswertung, sobald DHN-B,
B1–B3 und DHN-A lowered supply fertig sind. **STOPP nach Teil D.**
