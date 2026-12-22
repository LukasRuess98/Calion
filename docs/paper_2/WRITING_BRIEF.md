# Writing Brief — Paper 2 (Stand 2026-12-21, Writing-Session)

Eigenständiger Einstieg für alle Schreibrunden. Grundlage: `docs/paper_2/HANDOVER_writing.md` und
`PRUEFBERICHT_vor_Writing_2026-12-21.md` (Branch `p2_v9_consolidation`), gegengeprüft gegen die Ergebnistabellen v14/v15
und `REPORT_v15_teilH.md` (B2). **Jede Zahl im Manuskript stammt aus der genannten Quelldatei, nicht aus diesem Brief.**
Abkürzungen der Quellen: E14 = `agent_reports/v14/tables/endtabelle.md`, HK = `v14/tables/hk2rl.md`,
HM = `v15/tables/hub_mechanismus.md`, A2 = `v15/tables/teil_a2_ergebnis.md`, EMM = `v15/tables/endtabelle_mm.md`,
ML = `v15/tables/mm_minlast_0_10_25.md`, S30 = `v15/tables/mm_sens30.md`, SvM = `v15/tables/sb_gegen_mm.md`,
PB = Prüfbericht 21.12.

Status: **Entwurf zur Freigabe durch Lukas.** Offene Entscheidungen stehen in Abschnitt 12.

---

## 0  Prüfung durch die Writing-Session (neu gegenüber der Übergabe)

| # | Befund | Folge fürs Paper |
|---|---|---|
| P1 | „Break-even-Tankpreis 1,6–4,5 × angesetzt“ gilt nur für die drei Hub-Punkte **mit** WP8. Über alle sechs SB-Hub-Punkte: **1,6–5,6 ×** (HK2 WP0: 1.750–1.925 €/m³ bei 344 €/m³ angesetzt). Quelle E14 E1. | Spanne 1,6–5,6 × verwenden oder je WP-Fall getrennt nennen. Herleitung als LaTeX-Kommentar. |
| P2 | „WP mit niedrigerem Vorlauf etwa fünfmal wertvoller“ gilt für HK2 gegen HK0 (Mitten 815 / 165 k€/a). Bei RL40/RL35 ist der Faktor ≈ 3,3–3,6. Quelle E14 E4, PB §2.3. | Faktor nur für die abgesenkte Vorlaufkurve nennen. |
| P3 | **Neuer Befund aus denselben Zahlen:** Die WP ist bei HK2 mehr wert ([779; 851]) als bei RL35 ([520; 575]), obwohl der SCOP bei RL35 höher ist (4,07 gegen 3,94). Quelle HK, E14 E4. | Deutet darauf hin, dass der WP-Wert bei HK2 vor allem aus der Verdrängung von Kesselwärme im Engpass stammt, nicht aus dem COP. Als Interpretation markieren („indicates“). |
| P4 | „Je MWh Kapazität ähnlicher Betriebswert wie SB“ (MM) gilt bei HK0 (B/E SB 2.388–2.812, MM 2.631–2.738 €/(MWh·a)), **nicht** bei HK2 (SB 3.575–3.866, MM 2.474–2.542). Quelle SvM. | Aussage auf HK0 einschränken. |
| P5 | B2 (Quellgrenzen-Nachprüfung) ist **erledigt**: 9 SB-WP8-Läufe, 0 Stunden über der Grenze, Grenze bindet in 667–961 h. Quelle `REPORT_v15_teilH.md`. Übergabe §8 Punkt 0 ist damit veraltet. | In Validierung (Abschnitt 2) als Prüfung nennen. |
| P6 | Übergabe §5 beschreibt δ = 3 K als „Wärmeübertrager, druckentkoppelt“. Nach Entscheidung B1 (21.12.: direkter Anschluss mit Druckhaltestation) ist δ ein **konservativer Zuschlag für Misch- und Anschlussverluste**. | Im Methodenteil so formulieren, Übertragerkosten nur als Sensitivität im Anhang (Tabelle PB §3). |
| P7 | **Paper 1 nennt Memmingen mit Klarnamen** (Abschnitt „Memmingen“, Dank an den Betreiber im Acknowledgement, `docs/paper_1/Revision_08092026/main.tex`). Eine Anonymisierung von MM als „DHN-B“ wäre über das Zitat sofort auflösbar. | Entscheidung nötig (Abschnitt 12, Frage 2). |
| P8 | Paper 1 beschreibt MM mit **gesamter Erzeugung an einem Standort** (inkl. WP, E-Kessel, Speicher, „measurements predate“ diese Anlagen). Paper 2 hat einen getrennten WP-Knoten (Luft-WP) und rechnet die Referenz ohne Speicher und ohne E-Kessel. | Im Fallstudienabschnitt einen Satz zur Abgrenzung: Paper 2 betrachtet den Bestand vor der Erweiterung und einen hypothetischen zweiten WP-Standort. Lukas bestätigt, was der WP-Knoten real ist (Frage 7). |
| P9 | Journal *Energy* hätte nur 5.000–7.000 Wörter erlaubt. **Entschieden (Lukas, 21.12.): ECM** (Checkliste in Abschnitt 13). | Wortbudget 9.000, ≤ 15 Abb.+Tab. |
| P10 | ECM-Guide (Stand 20.07.26) rät ab von „different images or graphs combined into one“ (Barrierefreiheit). Das kollidiert mit dem Wunsch nach mehrteiligen Panels. | Panels nur, wo sie eine gemeinsame Aussage tragen, höchstens 3 je Abbildung. Umgesetzt im Abbildungsauftrag v16 (Regel R8). |
| P11 | **Netzgröße DHN-A:** Das Review-Paper nennt P_peak ≈ 190 MW und D_a ≈ 0,6 TWh/a (inkl. Verluste), die Übergabe ≈ 200 MW und ≈ 640 GWh/a. Gleiches Netz, gleiches Jahr. | Muss übereinstimmen oder erklärt werden. Agent v16 Teil 0.2 rechnet nach und gleicht ab. |
| P12 | **EB im Review-Paper** ist der E-Kessel von Partner B am Standort S, eine *neue Option* (5,3 % von P_peak), nicht im Referenzsystem. In Paper 2 läuft „P2H“ im Bestand mit (5,2 GWh/a bei measured). | Klären, ob es dieselbe Anlage ist (Frage 7). Sonst widersprechen sich die Paper beim selben Netz. |
| P13 | Das Review-Paper zeigt DHN-A als 25-Knoten-Ersatzmodell („topology exact“), Paper 2 rechnet mit ≈ 32–33 Knoten. | Im Fallstudienabschnitt einen Satz zur anderen Modellauflösung. F2 im Stil von Abb. 1a des Review-Papers, Lukas prüft auf Widersprüche. |
| P14 | Die vorhandenen Abbildungsskripte (`fig_f2_network_maps.py`, `fig_tes_value_story.py` u. a.) gehören zur alten These, haben fest eingetippte Zahlen und Klarnamen. | Neuer Abbildungssatz nach Auftrag v16. |
| P15 | Im Funding-Text des Review-Papers stehen zwei Fehler („(BMWE) supported this work (BMWE)“, „The funder was not involvement“). | Für Paper 2 korrigiert übernehmen. Im Review-Paper bei der Revision mitkorrigieren. |

Alle übrigen Kernzahlen der Übergabe stimmen mit den Tabellen überein (Stichprobe aller Zahlen in Abschnitt 4).

---

## 1  Arbeitstitel und Storyline

**Titel: (b), entschieden 21.12.** Die anderen Vorschläge bleiben zur Nachvollziehbarkeit stehen:
- (a) *Where to store heat in brownfield district heating: supply and return temperature, feeder capacity and the value of thermal storage* (nah an der Übergabe; „siting of heat pumps“ gestrichen, weil die WP-Standorte fest sind)
- (b) *Lowering supply temperature in brownfield district heating: feeder capacity, heat pumps and the value of thermal storage in two contrasting networks*
- (c) *Thermal storage in transforming district heating networks: value follows the producers that can charge it*

**Storyline (5 Schritte)**
1. Bestandsnetze senken den Vorlauf, um Wärmepumpen einzubinden. Die Einspeiseleitungen sind aber für die alte Spreizung ausgelegt.
2. Vorlauf senken ohne Rücklauf verengt die Spreizung, die Transportkapazität der Einspeiseleitungen bindet, die Systemkosten steigen trotz besserem COP. Rücklauf senken stellt die Kapazität wieder her.
3. Ein Speicher am Erzeugerhub lohnt sich robust, aber über Strompreis-Arbitrage der KWK, nicht über die Entlastung des Engpasses. Er ist deshalb nur eine Teilabsicherung der Vorlaufabsenkung.
4. Der Speicherwert folgt den Erzeugern, die ihn laden können: Hub ≫ WP-gekoppelter Speicher. Bei abgesenktem Vorlauf ersetzen sich WP und Speicher teilweise.
5. Im kleinen Einerzeugernetz ist derselbe Speicher wenig wert und sein Wert ist der Wert der Kesselflexibilität (Mindestlast). Daraus folgt die Übertragbarkeitsbedingung.

**Beitragskandidaten (je mit tragender Zahl)**

| | Beitrag | Tragende Zahl | Quelle |
|---|---|---|---|
| C1 | Vorlaufabsenkung ohne Rücklauf verteuert das Mehrerzeugernetz über die Transportkapazität; Rücklauf 35 °C kehrt das Vorzeichen um | ΔTAC HK2 +1,44…+1,50 M€/a, RL35 −0,26…−0,31 M€/a (WP0); Engpassstunden 314 → 4.554 | HK |
| C2 | Der Wert einer WP hängt stärker am Engpass als am COP | WP 8 MW: HK0 [144; 185], HK2 [779; 851], RL35 [520; 575] k€/a bei SCOP 2,86 / 3,94 / 4,07 | E14 E4, HK |
| C3 | Hub-Speicher im Mehrerzeugernetz: robust positiv, Mechanismus KWK-Arbitrage, kein Engpassabbau, nur Teilabsicherung | S_T [72; 382] k€/a über 6 Punkte; Laden 23,9–29,5 GWh im teuersten Preisviertel; Engpassstunden HK2 4.554 → 4.987; HK2-Nachteil 1,44–1,50 → 1,25–1,30 M€/a | E14 E1, HM M3/M4, PB §2.4 |
| C4 | Standort: Wert folgt den ladefähigen Erzeugern, in beiden Netzen und beiden Vorlaufstufen getrennt | SB Hub − WP-gekoppelt HK0 [75; 151], HK2 [271; 299]; MM [18; 30] / [15; 31] k€/a | E14 E5, EMM E5 |
| C5 | WP und Hub-Speicher sind bei abgesenktem Vorlauf Substitute | I_S HK2 [−137; −50] k€/a; HK0 und RL35 nicht aufgelöst | E14 E4 |
| C6 | Im Einerzeugernetz ist Speicherwert = Wert der Kesselflexibilität; Vorzeichen hängt an der Mindestlast | S_T Hub HK0 bei 0 / 10 / 25 %: [−17,3; −16,8] / [7,0; 8,5] / [67,5; 69,8] k€/a | ML |
| C7 | Methode: Festauslegungs-Raster mit zertifizierten Intervallen, alle Differenzen als Intervall, Urteil „aufgelöst / nicht aufgelöst“ | Toleranz SB 0,10 %, MM 0,20 %; 44 Läufe | PB §1, `runs_v14.csv` |

**Entschieden (Lukas, 21.12.): C1 und C3 sind die Hauptbeiträge.** C4 (Standort) als Mechanismus („Wert folgt den ladefähigen Erzeugern“), passend zur Abgrenzung vom Review-Paper. C2, C5, C6 als Befunde in den Ergebnissen; C7 als methodischer Rahmen (kein eigener Methodenbeitrag behaupten).

---

## 2  Fallstudien (anonymisiert)

**Pseudonymtabelle (Vorschlag, gemäß Entscheidung 21.12. und Review-Paper)**

| Real | Im Paper |
|---|---|
| Stadtbach / Augsburg | **DHN-A** |
| Memmingen | **DHN-B** (entschieden 21.12.); ein Satz verweist darauf, dass es das Netz aus Paper 1 ist |
| HK0 / HK2 / HK2-RL40 / HK2-RL35 | **measured** / **lowered supply** / **lowered supply with 40 °C return** / **lowered supply with 35 °C return** (entschieden 21.12., beschreibende Namen, keine Codes) |
| HKW (Gas-KWK) | GCHP |
| GT-Ost | GT |
| AVA (Müllverbrennung) | WI |
| BMHKW | BCHP |
| Gaskessel | GB |
| P2H | EB (bestätigt 21.12.; eigene Anlage, nicht Partner B des Review-Papers) |
| j_hkw / j_9 | production hub |
| j_man / j_12 | HP node |
| Abwärme MAN (WRG1Q) | measured waste-heat stream (Mittel 41,7 °C, Anteil an D_a) |
| Lechhausen-Speicher (`j_ost`) | „an existing storage at the end of the feeders“ ohne Ort |
| „Quelle“ (Speicherstandort) | **HP-coupled TES (charged only by the HP)** |

Kapazitäten als Anteil von P_peak, Energien als Anteil von D_a; Kosten in k€/a absolut.

**DHN-A:** ≈ 33 Knoten, ≈ 200 MW Spitze, ≈ 640 GWh/a (exakte Werte als Anteile aus dem Repo nachziehen). Erzeuger GCHP + GT, BCHP, WI (bis 45 MW in jeder Stunde verfügbar, Mindestlast 0), GB, EB; WP 8 MW am HP-Knoten an gemessenem Abwärmestrom. Drei Einspeiseleitungen (WI, BCHP, GT) zum Netzende.
**MM:** 15 Knoten, 4,98 MW Spitze, 11,7 GWh/a; Biomasse ≤ 3,3 MW, GB 13 MW (Mindestlast 10 % Basis), KWK 0,2 MW (Mindestlast 30 %); Luft-WP 1 MW optional am HP-Knoten. V_22/V_15 profilgefüllt (19,1 % der Jahreswärme). Außentemperatur DWD-Station.
**Daten:** stündlich, Jahr 2025; Lückenfüllung MM validiert an 18 vollständigen Verbrauchern (`v15/REPORT_v15_teilB.md`).
**Kontrastpaar:** groß, viele Erzeuger, KWK, Transportengpass gegen klein, ein dominanter Kessel, kein Engpass.

---

## 3  Methode (kurz; Details im Repo prüfen)

- Äußere Schleife: Raster fester Auslegungen (WP-Leistung × Speicher × Standort × Temperaturstufe). Innere Schleife: Jahresbetriebs-MILP, 8.760 h, CALION (Pyomo/Gurobi). Keine simultane Investitionsoptimierung.
- Jeder Punkt: zertifiziertes Intervall [LB; UB]. Toleranz SB 0,10 %, MM 0,20 %, darüber `imprecise` und als Intervall berichtet. Differenzen als Intervall, Urteil nur bei getrennten Intervallen.
- Kennzahlen: S_T = TAC_ref − TAC_T (gleiches Design ohne Speicher); B = S_T + A_tank + A_conn; I_S = S_WT − S_W − S_T; Variante (ii): Anschluss bepreist an genutzter Spitze.
- Temperaturpfade: Referenz = Messreihe 2025 (Vorlauf Ø 99,9 °C); abgesenkte Vorlaufkurve k = 0,6, Boden T_RL + 15 K; Rücklauf konstant 45 °C (SB) / 51 °C (MM), Stufen 40 / 35 °C (SB). Eine Temperaturreihe für Netzphysik, COP, Speicher-ΔT und Entladung.
- Speicher: druckloser Stahltank, V = E/(η_strat·ρ·c_p·ΔT), η_strat 0,85; ΔT_TES = 95 °C − T_RL,ref − 2δ, δ = 3 K (konservativer Zuschlag, siehe P6); Füllstand 5–100 %, zyklisch, Standverluste. Kosten 2,5 M€·(V/10.000 m³)^0,70; Anschluss 28,2 k€/MW (direkt mit Druckhaltestation, ohne Übertrager); Annuität 0,0701 (5 %, 30 a, O&M 0,5 %); Zyklenstrafe 2 €/MWh.
- Größen: SB 146 MWh, 50 MW (5.530 / 3.452 / 2.813 m³ bei Referenz / HK2 / RL35); MM 14 MWh, 4,8 MW (573 / 383 m³). C-Rate 0,34 in beiden Netzen.
- WP: SB Lorenz-COP η 0,75, Quellgrenze auf Entnahme Q·(1−1/COP) ≤ WRG(t); MM Luft-WP nach Ruhnau et al. 2019 (Korrektur 0,85).
- Lösung: Weg A (Ganzjahr), Weg AB (Monatsfolge als Start, Ganzjahr zertifiziert). Ecke „WP-gekoppelter Speicher ohne WP“ analytisch.
- Validierung: stündliche Bilanz (max |R| ≤ 6·10⁻⁷ MW), Dateitest, Quellgrenze (B2), Kostenzeilen = UB, Bitgleich-Belege.

---

## 4  Ergebnisse — Kernzahlen mit Quelle (k€/a, Variante ii, zertifiziert)

**4.1 Temperaturstufen DHN-A (HK)**
- ΔTAC gegen Referenz, WP0: HK2 [1,439; 1,500] M€/a, RL40 [0,096; 0,143], RL35 [−0,311; −0,263]. WP8: [0,793; 0,845] / [−0,319; −0,260] / [−0,694; −0,646].
- Engpassstunden (≥ 99 %, irgendeine Leitung) WP0: 314 / 4.554 / 2.043 / 815. WI-Wärme 341,6 / 320,5 / 336,7 / 338,5 GWh/a. GB 58,6 / 67,7 / 60,0 / 58,1 GWh/a.
- SCOP 2,86 / 3,94 / 3,99 / 4,07. WP-Wert S_W: [144; 185] / [779; 851] / [541; 606] / [520; 575] (E14 E4, PB §2.3).
- Keine quantitative Zerlegung für v14 (v13-Wert 86–91 % gestrichen).

**4.2 Hub-Speicher DHN-A (E14 E1, E3)**

| Stufe | WP | B | A_tank | A_conn | S_T | V [m³] / E [MWh] | Break-even / angesetzt [€/m³] |
|---|---|---|---|---|---|---|---|
| Ref. | 0 | [348,6; 410,6] | 115,7 | 98,8 | [134,2; 196,2] | 5.530 / 146 | [645; 805] / 299 |
| Ref. | 8 | [286,0; 369,9] | 115,7 | 98,8 | [71,5; 155,4] | 5.530 / 146 | [483; 700] / 299 |
| HK2 | 0 | [521,9; 564,4] | 83,2 | 98,8 | [340,0; 382,4] | 3.452 / 146 | [1.750; 1.925] / 344 |
| HK2 | 8 | [427,5; 472,0] | 83,2 | 98,8 | [245,5; 290,0] | 3.452 / 146 | [1.359; 1.543] / 344 |
| RL35 | 0 | [396,6; 435,5] | 72,1 | 98,8 | [225,7; 264,6] | 2.813 / 146 | [1.511; 1.709] / 366 |
| RL35 | 8 | [369,7; 407,8] | 72,1 | 98,8 | [198,9; 237,0] | 2.813 / 146 | [1.375; 1.568] / 366 |

Kein RL40-Speicherpunkt gerechnet. Zyklen 166–242/a. Anschluss am 50-MW-Limit in 305–498 h (E14 E2).

**4.3 Mechanismus Hub DHN-A (HM, WP0; Kostenzeilen = beste bekannte Lösung, nicht Schranke)**
- KWK-Stromerlös +579 / +789 / +640 k€/a (Ref. / HK2 / RL35); Gas-KWK-Wärme +6,9 / +8,4 / +6,0 GWh; GB −8,0 / −9,1 / −6,4 GWh.
- Laden im teuersten Preisviertel 23,9 / 29,5 / 26,5 GWh von 26,9 / 36,9 / 30,8 GWh; mittlerer Preis beim Laden 163 / 154 / 158 €/MWh, beim Entladen 87 / 79 / 87 €/MWh.
- Engpassstunden steigen mit Speicher: 314 → 335, 4.554 → 4.987, 815 → 913.
- Teilabsicherung (PB §2.4): HK2-Nachteil mit Hub-Speicher 1,25–1,30 M€/a (WP0, ohne 1,44–1,50), WP8 0,63–0,70 (ohne 0,79–0,85).
- Entlademodus: Maske gegen Vorwärmung [−2,8; 2,5] (A2). Anschluss 100 MW: Betrieb spart [33,7; 47,2], Investition +91,7, netto TAC +[44,5; 58,0] → 50 MW wirtschaftlicher.

**4.4 Standort (E14 E5, EMM E5)**
- DHN-A, WP8: Hub − WP-gekoppelt HK0 [75,1; 151,4], HK2 [271,0; 299,2]. WP-gekoppelt S_T HK0 [−15,3; 15,8], HK2 [−42,2; 7,5].
- MM, WP 1 MW: Hub − WP-gekoppelt HK0 [18,1; 29,6], HK2 [14,5; 31,2]. WP-gekoppelt S_T HK0 [−23,8; −10,7], HK2 [−24,4; −3,6].

**4.5 Interaktion (E14 E4, EMM E4)**
- DHN-A Hub: I_S Ref. [−124,6; 21,3] n. a., HK2 [−136,9; −50,0] Substitute, RL35 [−65,7; 11,2] n. a.
- MM Hub: HK0 [−4,9; 1,6], HK2 [−5,7; 1,0] n. a. WP-gekoppelt: strukturell (Ecke), kein Dispatch-Befund.

**4.6 MM (EMM, ML, S30, `mm_mechanismus.md`)**
- Hub WP0: HK0 [7,0; 8,5], HK2 [10,6; 11,6]; Break-even 1,3–1,6 × angesetzt ([764; 802] / 589, [1.061; 1.097] / 665).
- Luft-WP S_W ≈ −108 … −112 k€/a (lohnt nicht).
- Mindestlast 0 / 10 / 25 %: HK0 [−17,3; −16,8] / [7,0; 8,5] / [67,5; 69,8]; HK2 [−12,3; −11,8] / [10,6; 11,6] / [67,7; 69,1]. Nulldurchgang interpoliert ≈ 5–7 % (Schätzung, kein Lauf). GB-Anläufe 121 → 6/a (HK0, 10 %).
- Bedarf ±30 % auf gefüllte Stunden (±5 % Jahreswärme): HK0 [−2,1; −1,4] … [15,9; 17,6]; HK2 [1,5; 2,2] … [19,7; 20,9].
- B je entladener MWh 120–129 €/MWh (10 %) → 42–45 €/MWh (0 %).

**4.7 Vergleich je MWh (SvM)**
- S_T/E Hub WP0: DHN-A HK0 [919; 1.344], MM [502; 609] €/(MWh·a). Tank je MWh MM ≈ 2,1 × DHN-A (1.691 gegen 792 bei HK0).

**Querprüfung Review-Paper:** B Hub HK0 WP0 [349; 411] k€/a gegen 406 k€/a Betriebseinsparung im Review-Paper (anderer Speicher). Nur als Konsistenzhinweis.

---

## 5  Thesen mit Urteil

| These | Urteil | Beleg |
|---|---|---|
| T1 Vorlauf senken ohne Rücklauf verteuert DHN-A über die Transportkapazität | **gestützt (Richtung)**, Anteil nicht quantifiziert | 4.1 |
| T2 Rücklauf senken holt den Nachteil zurück | **gestützt** | RL40 +0,10…+0,14, RL35 −0,26…−0,31 M€/a |
| T3 Der Hub-Speicher löst den Transportengpass | **verworfen** | Engpassstunden steigen; Wert aus KWK-Arbitrage |
| T4 Hub vor WP-gekoppeltem Speicher | **gestützt** in beiden Netzen und Stufen | 4.4 |
| T5 WP und Speicher sind Komplemente | **verworfen** bei HK2 (Substitute), sonst nicht aufgelöst | 4.5 |
| T6 Der Speicherwert überträgt sich auf das Einerzeugernetz | **teilweise**: klein, vorzeichenabhängig von Mindestlast und Bedarf | 4.6 |

Hinweis: Die Thesen sind aus den RQs abgeleitet, nicht vorab registriert. Vorab festgelegt war nur, dass der WP-gekoppelte Speicher ohne WP eine analytische Ecke ist.

---

## 6  Abbildungen (erster Vorschlag; maßgeblich ist jetzt der Auftrag v16 mit F1–F7)

Farben: Speicher/Hub = #179C7D, WP/Referenz = #005B7F, nicht aufgelöste Intervalle grau. Intervalle als Balken [LB; UB]. Nur Status `ok`/`imprecise`. Keine Szenariocodes in Beschriftungen, keine Orts- oder Anlagennamen, keine `j_…`.

| Nr. | Inhalt | Botschaft | Quelle |
|---|---|---|---|
| F1 | Methodenschema: Raster fester Auslegungen × Jahres-MILP, Intervall-Logik | Jede Aussage ist ein zertifiziertes Intervall | neu |
| F2 | Beide Netze abstrahiert (Hub, HP-Knoten, Einspeiseleitungen, Anteile von P_peak) | Kontrastpaar | neu, anonymisiert |
| F3 | Temperaturstufen: ΔTAC (WP0/WP8), Engpassstunden, SCOP, WP-Wert | Vorlauf allein kostet, Rücklauf löst; WP-Wert folgt dem Engpass | HK, E14 E4 |
| F4 | Hub-Speicher: B / A_tank / A_conn je Stufe und WP; Mechanismus-Panel (Laden je Preisviertel, Δ Wärme je Erzeuger) | Robust positiv, Wert aus KWK-Arbitrage | E14 E1, HM |
| F5 | Standort und Interaktion: S_T Hub gegen WP-gekoppelt (beide Netze), I_S | Wert folgt den ladefähigen Erzeugern | E14 E4/E5, EMM E5 |
| F6 | MM: S_T über Mindestlast und Bedarf; S_T/E gegen DHN-A | Kesselflexibilität entscheidet | ML, S30, SvM |

## 7  Tabellen (Vorschlag)

| Nr. | Inhalt | Quelle |
|---|---|---|
| T1 | Parameter (Speichergeometrie, Kosten, WP, Annuität, Toleranzen) | Configs, PB §1 |
| T2 | Netze und Erzeuger (Anteile P_peak / D_a) | Repo, anonymisiert |
| T3 | Alle Speicherpunkte beider Netze: E [MWh], V [m³], B, A_tank, A_conn, S_T, Urteil | E14 E1/E3, EMM E1/E3 |
| Anhang | Übertragerkosten-Sensitivität (B1), Entlademodus, Anschluss 100 MW, Werte ohne Zyklenstrafe, volle Kostenzeilen, Laufliste mit Breiten | PB §3, A2, E14, HM, `runs_v14.csv` |

---

## 8  Grenzen (offen benennen)

Perfect Foresight (alle Speicherwerte sind Obergrenzen; Review-Paper: ~52 % unter Rolling Horizon); ein Wetter- und Preisjahr (2025); KWK-Wirkungsgrad konstant (benachteiligt niedrige Vorläufe); Bestandsleistungen bei 99/60 °C; WI bis 45 MW in jeder Stunde verfügbar; Rücklauf je Stufe konstant; Druck und Pumpen ausgeklammert, nur Massenstromgrenzen der Einspeiseleitungen („HK2 fahrbar“ gilt nur für Lastleitungen); Zyklenstrafe und GB-Mindestlast ohne Quelle (Sensitivitäten gerechnet); `WRG1Q` in MW als Datenannahme; V_22/V_15 profilgefüllt; Anschluss nur 50/100 MW gerechnet; Übertragerkosten nicht im Anschluss (B1); DHN-A ohne Bestandsspeicher (Wert eines ersten Speichers, Zusammenspiel mit Bestand nicht untersucht); viele Punkte `imprecise`, I_S meist nicht aufgelöst; Speichergröße fest (146 / 14 MWh), keine Größenvariation.

## 9  Literatur

- Aus `Paper2_V1.bib` (≈ 88 Quellen) nur nach Prüfung übernehmen. Fehlend: VDI2067.2012, DEA.2024a/b, DINEN12831.2017, PED.2014, ENTSOE.2025, ElectricityMaps.2025. Neu: Ruhnau et al. 2019 (when2heat), DEA Energy Storage Kap. 141, Paper 1 (Applied Energy), Review-Paper Ruess & Sauer (Energy, eingereicht) mit Zenodo 10.5281/zenodo.24166518.
- Für die Mindestlast-Begründung eine Quelle zur Modulation von Gaskesseln suchen (Hersteller-/Brennerdaten).
- Literaturrecherche (Phase 5) gezielt zu: Rücklauftemperatur und Transportkapazität in Bestandsnetzen; Speicher mit KWK am Strommarkt; Speicher und WP als Komplemente/Substitute; Speicherstandort in Fernwärmenetzen.

## 10  Regeln für die Writing-Session

- Keine neuen Ergebnisse. Fehlende Analysen als schriftlicher Auftrag an den Coding-Agent, Lukas entscheidet.
- Nur v14/v15 verwenden; nichts aus v6–v13, `_archive/`, alten Abbildungen, `TES_direct_share`, alter These.
- Speicher immer in MWh und m³. Bedingungen jeder Aussage mitnennen (Variante ii, Zyklenstrafe 2 €/MWh, GB-Mindestlast 10 %, Perfect Foresight).
- Abgrenzung Review-Paper: Paper 2 über Temperaturniveau und Transportkapazität; Standort nur als Mechanismus; Druck, Hydraulik, Foresight ausklammern und verweisen. Parameter nicht mit dem Review-Paper vergleichen. WP-Abwärme neutral beschreiben.
- Paper 1 konsistent zitieren; korrigierte Datenaufbereitung in einem Satz erwähnen (Corrigendum-Entscheidung offen, B5).
- Manuskript britisches Englisch, Konversation Deutsch. Keine Gedankenstriche, keine Semikolons, keine „Making-of“-Sprache.
- Entscheidungen von Lukas mit Datum: Direkter Anschluss (21.12.), Bestandsspeicher ausgeklammert (21.12.), Anonymisierung DHN-A (21.12.), Annahmen statt Betreiberdaten (18.12.), WRG1Q in MW (18.12.).

## 11  Kontraste zur Literatur (für die Diskussion, Phase 5 füllen)

| Thema | Unsere Zahl | Vergleich | Status |
|---|---|---|---|
| Kosten der Rücklaufabsenkung | HK2 (RL 45) → RL35: −1,72 … −1,79 M€/a (HK) | Literaturwerte in €/(MWh·K) mit gleicher Systemgrenze suchen; eigene Umrechnung erst mit exaktem D_a | offen |
| Speicherwert mit KWK am Strommarkt | B/E Hub 2.388–3.866 €/(MWh·a) (E14 E3) | Studien zu KWK + Speicher am Spotmarkt | offen |
| Speicherwert unter begrenzter Voraussicht | Obergrenze (PF) | Review-Paper ~52 % | Verweis |

## 12  Entscheidungen

**Getroffen (Lukas, 21.12.):** Journal ECM · DHN-B mit Verweis auf Paper 1 · beschreibende Namen der Temperaturstufen · Hauptbeiträge C1 und C3.

**Getroffen (Lukas, 21.12., zweite Runde):**
- **Titel (b):** *Lowering supply temperature in brownfield district heating: feeder capacity, heat pumps and the value of thermal storage in two contrasting networks*
- **Autoren, Affiliationen, Förderung wie im Review-Paper:** Lukas Ruess (a, b, Corresponding Author, lukas.ruess@eep.uni-stuttgart.de), Alexander Sauer (a, b). a = Institute for Energy Efficiency in Production EEP, University of Stuttgart, Allmandring 35, 70569 Stuttgart, Germany. b = Fraunhofer Institute for Manufacturing Engineering and Automation IPA, Nobelstraße 12, 70569 Stuttgart, Germany. Funding: BMWE, grant number 03EN6057A, joint project eProNet, Projektträger Jülich (PT-J.ESN6), Open Access über Projekt DEAL (Wortlaut korrigiert, P15). CRediT, Competing interests, KI-Erklärung und Acknowledgements nach demselben Muster.
- **Englisch britisch** (wie Review-Paper: „optimisation“, „programme“).
- **Daten:** Zenodo-Paket mit Code, Configs, Auswertungsskripten, aggregierten Ergebnissen und synthetischer Beispieleingabe, CC BY 4.0. Gemessene Zeitreihen (Verbrauch) unter NDA, nicht veröffentlicht. Data statement wie im Review-Paper.
- **HP node DHN-B:** hypothetisch. Der Knoten existiert, eine WP gibt es dort nicht.
- **P2H heißt EB.**
- **Abbildungen:** Plan als Agent-Auftrag `AGENT_PROMPT_Paper2_v16_Abbildungen.md` (7 Abbildungen + 3 Tabellen, Stilfreigabe nach Pilotabbildung).

**Getroffen (Lukas, 21.12., dritte Runde):**
- **EB (P12):** Der EB in Paper 2 ist eine eigene Anlage, losgelöst vom E-Kessel von Partner B im Review-Paper. Paper 2 nennt ihn als Teil seines Erzeugerportfolios ohne Vergleich mit dem Review-Paper (gleiche Regel wie bei Parameterunterschieden).
- **Autoren:** Ruess & Sauer.

Keine offenen Entscheidungen mehr für den Brief. Nächster Schritt: Gliederung (`GLIEDERUNG_Paper2.md`).

**Getroffen (Lukas, 22.12., nach Prüfschleife 1):**
- **Speichergröße:** Größenvariation rechnen (Auftrag `v17_Speichergroesse.md`): Hub ohne WP, Anschluss fest, DHN-A 1/2/4/8 h mittlere Last (measured, lowered supply, 35 °C Rücklauf mit 1/4 h), DHN-B 2/4/10/20 h (beide Stufen). Damit wird die heizkurvenbasierte Auslegung zum Teil von C3.
- **C3 neu gerahmt:** Auf *measured* bestätigt der Hub-Speicher Wert und Mechanismus des Review-Papers (gleiches Netz, Speicher nahe GCHP). Neu sind die Abhängigkeit von Speicherwert und Speichergröße vom Temperaturniveau und die Teilabsicherung.
- **DHN-B hat real einen Bestandsspeicher**, laut Lukas etwa 100 m³ (unsicher, 22.12.), also ≈ 2,4 MWh bei measured und damit in der Größenklasse des 2-h-Punkts der Größenvariation. Wie in DHN-A ausgeklammert, Ergebnisse = Wert eines ersten Speichers, als Grenze nennen. In DHN-B wiegt das schwerer, weil der Speicherwert dort aus der Kesselflexibilität kommt, die ein Bestandsspeicher schon liefern kann.
- **Zusatzläufe, kritisch geprüft (Writing-Session):** Kontrolllauf mit gelockerten Einspeiseleitungen empfohlen (2 Läufe, belegt C1 kausal). Rücklauf ohne Vorlaufsenkung optional (1 Lauf, nur auf eigenes Wort). Speicher hinter dem Engpass erst nach Prüfung, ob das Modell das Laden aus dem Netz temperaturgerecht begrenzt, sonst überschätzt (Fehler aus dem Review-Paper).

## 13  ECM-Checkliste (Guide for Authors, Stand 20.07.2026, im Projekt)

- Full Length Article **≤ 9.000 Wörter**, **≤ 15 Abbildungen und Tabellen zusammen**. Was genau zählt, nennt der Guide nicht: konservativ Fließtext inkl. Captions und Tabellen zählen, Abstract und Literatur nicht. Zählweise im Cover Letter angeben.
- Abstract ≤ 250 Wörter, ohne Literaturverweise, keine unüblichen Abkürzungen. Keywords 1–7, möglichst Einzelwörter.
- Highlights Pflicht: 3–5 Punkte, je ≤ 85 Zeichen inkl. Leerzeichen, eigene Datei („highlights“ im Namen).
- Graphical Abstract freiwillig: 531 × 1328 px (h × b), lesbar bei 5 × 13 cm.
- Single-anonymized Review (Autoren sichtbar). Anonymisierung der Netze dient nur der Vertraulichkeit.
- Abbildungen als eigene Dateien (Figure_1 …), Vektor PDF/EPS mit eingebetteten Fonts, farbsehschwach-tauglich, Captions mit Kurztitel; keine zusammengesetzten Einzelgrafiken (P10). Tabellen als Text, keine vertikalen Linien, keine Doppelung mit dem Text.
- Gleichungen als Text, nummeriert; Anhänge A, B mit Eq. (A.1), Table A.1.
- Literatur nummeriert in eckigen Klammern, Reihenfolge des Erscheinens, DOIs; Webquellen mit Zugriffsdatum; Datensätze mit [dataset].
- Erklärungen: CRediT, Competing interests (Tool, .docx), Funding im Standardformat, Data statement (Option C), Erklärung zu generativer KI als eigener Abschnitt vor der Literatur, Acknowledgements direkt vor der Literatur.
- Cover Letter < 1 Seite, ohne Funding, Erklärungen oder Gutachtervorschläge.
- Elsevier-LaTeX-Vorlage (`els-cas-templates` liegt in `docs/paper_2/Draft/`), Quelldateien editierbar. Britisch oder amerikanisch, nicht gemischt.

**Wortbudget (entschieden 21.12., Details in `GLIEDERUNG.md`):** Ziel 7.500 Wörter Fließtext, Puffer 1.500 für Captions und Tabellen. Introduction 1.000 · Methodology 1.600 · Case studies 650 · Results and discussion 2.900 · Implications and limitations 1.050 · Conclusions 300. 7 Abbildungen + 4 Tabellen = 11 von 15.
