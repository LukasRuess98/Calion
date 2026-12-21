# Übergabe an die Writing-Session — Paper 2 (Stand 2026-12-18)

Dieses Dokument ist der Einstieg für die Session, die Paper 2 schreibt. Es fasst Rahmen, gültige Ergebnisse, Quellen im Repo,
Annahmen, Grenzen und offene Punkte zusammen. **Zahlen immer aus den genannten Repo-Dateien übernehmen, nicht aus diesem Text.**

Repo: `github.com/LukasRuess98/calion`, Branch **`p2_v9_consolidation`** (Stand ≥ `663e91f`). Kampagnen-Tags: `p2-v14-freeze`,
`p2-v14-freeze-b`, `p2-v15-mm` (+ optionaler Entwurfsschlüssel `gasboiler_min_load`, Commit a7b9eda).

---

## 1  Arbeitsweise mit Lukas
- Konversation **Deutsch**, Manuskript **Englisch**. Kurz, direkt, kritisch; eigene Fehler offen benennen.
- Vor größeren Schritten strukturierte Rückfragen (Multiple Choice), Freigabe abwarten. Keine „Making-of“-Sprache in Methoden/Validierung.
- Abbildungen: Vektor (PDF/SVG), Fraunhofer-IPA-Farben **#179C7D** (grün) und **#005B7F** (dunkelblau), mehrteilige Panels.
- Speicherkapazität immer in **MWh und m³** angeben.
- Skill `anthropic-skills:journal-paper-writing` verwenden (Writing Brief → Gliederung → Kapitel in LaTeX → Review-Runden).

## 2  Journal
- Projektauftrag: **Energy (Elsevier), ≈ 7.000 Wörter** oder vergleichbar. Aktuellen Guide for Authors von *Energy* prüfen
  (Wortgrenze, Abbildungen, Highlights, Graphical Abstract). Im Projekt liegt nur der ECM-Guide (ECM: ~9.000 Wörter, ≤ 15 Abb.+Tab.)
  als Ausweichziel. Entscheidung mit Lukas zu Beginn bestätigen.

## 3  Rahmen des Papers (gültig, ersetzt alle früheren Pläne)
**Arbeitstitel (Vorschlag):** *Where to store heat in brownfield industrial district heating: supply/return temperature,
transport capacity and the siting of thermal storage and heat pumps.*

**Methode:** Verschachteltes Schema — äußere Schleife: Raster **fester Auslegungen** (WP-Leistung × Speichergröße × Standort ×
Temperaturstufe); innere Schleife: **Jahresbetriebs-MILP** (8.760 h, CALION, Pyomo/Gurobi). Keine simultane Investitionsoptimierung
(Investitions-MILP konvergierte nicht). Jeder Punkt liefert ein **zertifiziertes Intervall [LB; UB]**; alle Differenzen als Intervall.

**Forschungsfragen (final):**
- **RQ1 Temperatur:** Wie wirken Vorlauf- und Rücklaufniveau (HK0 gemessen, HK2 abgesenkter Vorlauf, HK2-RL40/RL35 zusätzlich
  abgesenkter Rücklauf) auf Systemkosten und Speicherwert — und über welchen Mechanismus?
- **RQ2 Standort:** Speicher am Erzeugerhub oder an der WP/Quelle?
- **RQ3 Kopplung:** Ergänzen oder ersetzen sich WP und Speicher? Interaktionsterm I_S = S_WT − S_W − S_T (> 0 Komplemente).

**Fallstudien:** Stadtbach (SB, ≈ 33 Knoten, ≈ 200 MW Spitze, ≈ 640 GWh/a; KWK HKW + GT-Ost, Biomasse-HKW, AVA 45 MW, Gaskessel,
P2H, WP 8 MW an Abwärme j_man; Hub = j_hkw, Quelle = j_man) und Memmingen (MM, 15 Knoten, 4,98 MW Spitze, 11,7 GWh/a;
Biomasse ≤ 3,3 MW, Gaskessel 13 MW, KWK 0,2 MW; Hub = j_9, Quelle = j_12;
Luft-WP 1 MW optional). MM ist auch Fallstudie von Paper 1 (anonymisiert, NDA).

## 4  Gültige Ergebnisse und Quellen (nur v14/v15 verwenden)

| Inhalt | Datei im Repo |
|---|---|
| Endtabelle SB (Speicherwert, Aufteilung Betrieb/Tank/Anschluss, Break-even, I_S) | `docs/paper_2/agent_reports/v14/tables/endtabelle.md` |
| Temperaturstufen SB (TAC, AVA-Wärme, Engpassstunden, SCOP) | `v14/tables/hk2rl.md` |
| Standortvergleich SB | `v14/tables/standort_vergleich.csv` |
| I_S SB | `v14/tables/t2_interaction_IS.csv` |
| Wirkung Daten-/Modellfix (v13 → v14) | `v14/tables/alt_gegen_neu.md` |
| Mechanismus Hub SB (Kostenzeilen, Wärme je Erzeuger, Engpass, Preisquartile) | `v15/tables/hub_mechanismus.md` |
| Entlademodus (Maske vs. Vorwärmung) und Anschluss 100 vs. 50 MW | `v15/tables/teil_a2_ergebnis.md` |
| Endtabelle MM | `v15/tables/endtabelle_mm.md` |
| Mechanismus MM | `v15/tables/mm_mechanismus.md`, Bericht `v15/REPORT_v15_teilE.md` §4 |
| Sensitivität MM-Bedarf ±30 % (V_22/V_15) | `v15/tables/mm_sens30.md` |
| Sensitivität Kesselmindestlast 0 % (MM) | `v15/tables/mm_minlast0.md`, Bericht `v15/REPORT_v15_teilF.md` (fertig 18.12.) |
| Sensitivität Kesselmindestlast 25 % (MM) und Übersicht 0/10/25 % | `v15/tables/mm_minlast25.md`, Bericht `v15/REPORT_v15_teilG.md` (fertig 20.12.) |
| SB gegen MM | `v15/tables/sb_gegen_mm.md` |
| Laufliste mit Status/Breite | `v14/runs_v14.csv` |
| Datenaufbereitung MM (Lückenfüllung, Güte) | `v15/REPORT_v15_teilB.md` |
| Audit der Erzeuger-Grenzen, COP-Eingang | `v14/tables/a4_audit.md`, `v14/tables/cop_eingang.md`, `v15/tables/cop_eingang_mm.md` |
| HK2-Herleitung, Einheit WRG1Q | `v13/HK2_Herleitung.md`, `v14/tables/wrg1q_herkunft.md` |

**Kernbefunde (Stand 21.12., geprüft laut `docs/paper_2/PRUEFBERICHT_vor_Writing_2026-12-21.md`; Werte k€/a, Variante ii, zertifiziert):**
1. **Temperatur (SB):** Vorlauf senken ohne Rücklauf (HK2) kostet **+1,44 … +1,50 M€/a** gegenüber HK0. Mechanismus:
   **Transportkapazität** der Einspeiseleitungen (Spreizung 38 → 25 K, Engpassstunden 314 → 4.554, AVA-Wärme 341,6 → 320,5 GWh/a,
   mehr Kessel). Eine quantitative Zerlegung liegt nur aus v13 vor (3-h-Daten) — für v14 nicht zitieren oder neu rechnen.
   Rücklauf 40 °C holt fast alles zurück (+0,10 … +0,14), 35 °C ist billiger als HK0 (−0,26 … −0,31). Mit WP 8 MW ist schon RL40
   günstiger als HK0 (−0,26 … −0,32). SCOP HK0 2,86 / HK2 3,94 / RL40 3,99 / RL35 4,07.
   **Wert der WP (8 MW):** HK0 [144; 185], HK2 [779; 851], RL40 [541; 606], RL35 [520; 575] — mit niedrigerem Vorlauf etwa fünfmal
   wertvoller (COP-Kopplung plus Verdrängung der Kesselwärme im Engpass).
2. **Speicher am Hub (SB) lohnt sich robust:** ohne WP HK0 [134; 196], HK2 [340; 382], RL35 [226; 265]; mit WP8 HK0 [72; 155],
   HK2 [246; 290], RL35 [199; 237]. Break-even-Tankpreis 1,6–4,5 × angesetzt.
3. **Mechanismus Hub SB:** Strompreis-Arbitrage der KWK — Laden fast nur im teuersten Preisviertel, Gas-KWK +6–8 GWh, KWK-Stromerlös
   +0,58 … +0,79 M€/a, Kessel −8 … −9 GWh. **Der Speicher löst den Transportengpass nicht** (Engpassstunden steigen). Höchster Wert bei
   HK2, weil dort mehr Kesselwärme zu verdrängen ist und der Tank je MWh billiger ist (ΔT 44 K). → Speicher = **Teilabsicherung**:
   bei gleichem Design sinkt der HK2-Nachteil mit Hub-Speicher von 1,44–1,50 auf **1,25–1,30 M€/a** (WP0) bzw. von 0,79–0,85 auf
   0,63–0,70 M€/a (WP8); Rücklaufabsenkung = vollständige Lösung.
4. **Standort (RQ2):** Hub vor Quelle in **beiden Netzen und beiden HK-Stufen**, Intervalle getrennt (SB HK2: +271 … +299; HK0: +75 … +151).
   Speicher an der Quelle SB ≈ 0 (HK0 [−15; 16], HK2 [−42; 8]); MM Quelle sicher negativ.
5. **Entlademodus egal:** Maske „nur direkt“ = Vorwärmung (ΔTAC [−2,8; 2,5]). **Anschluss:** 100 MW statt 50 MW spart 34–47, kostet
   +92 → 50 MW wirtschaftlicher (C-Rate ≈ 0,34).
6. **RQ3:** Substitute bei SB-HK2-Hub (I_S **[−137; −50]**); HK0-Hub [−125; 21] und RL35-Hub [−66; 11] nicht auflösbar; Quelle
   strukturell (zulässiges Ergebnis, vorab so festgelegt).
7. **Memmingen (Kontrast):** Hub knapp positiv (HK0 [7,0; 8,5], HK2 [10,6; 11,6]), aber **datenabhängig** (±30 % auf V_22/V_15 →
   HK0 [−2,1; −1,4] … [15,9; 17,6]). Mechanismus anders als SB: **Spitzenrasur/Mindestlast des Gaskessels** (Kessel läuft sonst oft
   genau auf 10 % Mindestlast; Anläufe 121 → 6/a), kein Preisgeschäft. Luft-WP lohnt nicht (≈ −110) und läuft am Hub nie.
   **Mindestlast entscheidet:** S_T am Hub (Mitte, k€/a) bei Kesselmindestlast 0 / 10 / 25 %: HK0 −17,0 / 7,8 / 68,6;
   HK2 −12,1 / 11,1 / 68,4; Intervalle getrennt, Nulldurchgang geschätzt bei ≈ 5–7 %. Bei 25 % steigt die genutzte Spitze
   (HK0 3,10 → 3,99 MW) und damit A_conn leicht. Bei 0 % ist der Hub-Speicher negativ (HK0 [−17,3; −16,8], HK2 [−12,3; −11,8]);
   65–67 % von B hängen an der Mindestlast (B je entladener MWh 120–129 → 42–45 €/MWh). Der Überhang verdrängt Biomassewärme
   (99,7 %), keine Netzverluständerung. Aussage fürs Paper: Speicherwert im Einerzeugernetz = Wert der Kesselflexibilität.
   Je MWh Kapazität ähnlicher Betriebswert wie SB, kleiner Tank je MWh ≈ 2 × teurer.

**Botschaft:** Im großen Mehrerzeugernetz entsteht Speicherwert aus KWK-Strompreisarbitrage (hoch, robust), im kleinen
Einerzeugernetz aus Kesselflexibilität (klein, annahmenabhängig). Der Standort entscheidet, welche Erzeuger den Speicher laden können.

## 5  Methodische Fakten für Abschnitt 2 (mit Quelle im Repo prüfen)
- Zeitauflösung stündlich, ein Jahr (2025er Daten). Lader rundet Zeitstempel, mittelt 15-min-Daten; Dateitest Stunde für Stunde.
- Temperaturen: HK0 SB = Messreihe 2025 (Vorlauf Ø 99,9 °C); HK2 = Heizkurve k = 0,6, Boden T_RL + 15 K; Rücklauf HK2 konstant 45 °C (SB)
  / 51 °C (MM), RL40/RL35 entsprechend. Eine Temperaturreihe für Netzphysik, COP, Speicher-ΔT und Entladung.
- Speicher: druckloser Stahltank, Volumen V = E/(η_strat·ρ·c_p·ΔT), η_strat = 0,85 (DEA-Anker ≈ 0,90, Kap. 141 S. 57 → konservativ),
  ΔT_TES = 95 °C − T_RL,ref − 2δ, δ = 3 K (Wärmeübertrager, druckentkoppelt), Füllstand 5–100 %, zyklisch, Standverluste.
  Tank degressive Kostenkurve (≈ 299–665 €/m³), Sensitivität DEA 213 €/m³; Anschluss 28,2 k€/MW (Spanne 22,2–34,2), fest 50 MW (SB) /
  4,8 MW (MM), bepreist an genutzter Spitze; Zyklenstrafe 2 €/MWh (ohne Quelle, konservativ; Werte ohne Strafe als Sensitivität).
- WP SB: Abwärme j_man, Lorenz-COP η = 0,75, Senke T_RL(t)→T_VL(t), Heißkanal 95 °C; **Quellgrenze auf Entnahme**
  Q·(1−1/COP) beider Kanäle ≤ WRG(t). WP MM: Luft-Wasser, COP nach Ruhnau et al. 2019 (when2heat): 0,85·(6,08 − 0,0941·ΔT + 0,000464·ΔT²), ΔT ≥ 15 K,
  Quelle = Außentemperatur DWD Memmingen.
- **Anschluss (Befund B1 im Prüfbericht):** Kosten 28,2 k€/MW = direkter Anschluss mit Pumpen, Armaturen, Druckhaltung, Regelung,
  **ohne Wärmeübertrager**. Empfohlene Lesart: direkter Anschluss mit Druckhaltestation (deckt die Druckentkopplung); δ = 3 K als
  konservativer Zuschlag. Übertragerkosten 10–30 k€/MW als Sensitivität (Tabelle im Prüfbericht). **Entschieden (Lukas, 21.12.): Lesart direkter Anschluss.**
- Lösung: Weg A (Ganzjahr) bzw. Weg AB (Monatsfolge als Startlösung, Ganzjahr zertifiziert). Toleranz SB 0,10 %, MM 0,20 %; darüber
  `imprecise`, berichtet als Intervall. Ecke „Speicher an Quelle ohne WP“ analytisch (nicht ladbar): TAC(0,0) + Annuitäten.
- Validierung: stündliche Systembilanz R(t), Dateitest, Quellgrenzen-Prüfung, Ausrichtungstest, Bitgleich-Belege bei Codeänderungen.

## 6  Grenzen (offen benennen)
KWK-Wirkungsgrad konstant (benachteiligt niedrige Vorläufe); Bestandsleistungen bei 99/60 °C; AVA bis 45 MW in jeder Stunde
verfügbar; Rücklauf je Stufe konstant gesetzt; Zyklenstrafe ohne Quelle; Kesselmindestlast 10 % ohne Quelle (MM-Wert hängt daran,
0/25 % gerechnet); Hydraulikprüfung „HK2 fahrbar“ gilt nur für Lastleitungen; MM-Verbraucher V_22/V_15 profilgefüllt (19 % der Wärme);
Anschlussgröße nur 50/100 MW gerechnet; Übertragerkosten nicht im Anschluss (B1); Referenz ohne Bestandsspeicher (B3: SB-`tes_existing`
500 MWh am 08.07. entfernt, weil nicht belegt); viele Punkte `imprecise`; I_S meist nicht auflösbar.

## 7  NICHT verwenden
- Alles vor v14: `agent_reports/v6–v13` (Phantomwärme, 3-h-Daten, Heißkanal ohne Quellgrenze, falsche Preise), `_archive/`,
  alte Abbildungen in `docs/paper_2/submission_pack/01_figures/` und `_archive/paper2_package/02_figures_tables/`.
- Alte These (simultane Optimierung k ⇔ COP ⇔ V_TES, 46 Szenarien, endogenes Siting) — verworfen.
- `docs/paper_2/_archive/v1_manuscript/Draft/Paper2_V1.tex`: erzählt die alte These. Nur Literaturteile und `Paper2_V1.bib`
  (≈ 88 Quellen) nach Prüfung wiederverwenden; fehlende Einträge: VDI2067.2012, DEA.2024a/b, DINEN12831.2017, PED.2014,
  ENTSOE.2025, ElectricityMaps.2025; neu: Ruhnau et al. 2019, DEA Energy Storage (Kap. 141).
- Rohspalte `TES_direct_share` (fehlerhaft am Hub).

## 7b  Festgelegte Datenannahmen (Lukas, 18.12.: „nimm Annahmen dafür“)
| Größe | Basis | Spanne/Sensitivität | Begründung fürs Paper |
|---|---|---|---|
| Kesselmindestlast MM | 10 % | 0 % / 25 % | Typische Modulation von Gaskesseln 1:4 bis 1:10; 10 % = flexibles Ende, für den Speicherwert konservativ (Quelle in der Writing-Session suchen, z. B. Hersteller-/Brennerdaten) |
| V_22, V_15 (MM) | Profilschätzung (19 % der Wärme) | ±30 % auf gefüllte Stunden (≈ ±5 % Jahreswärme) | Validierung des Verfahrens an 18 vollständigen Verbrauchern (v15 Teil B) |
| `WRG1Q_MW` (SB) | MW wie beschriftet | — | Stundenmittel der 15-min-Reihe, Abgleich Kataster; als Datenannahme benennen |
Damit gibt es keine offenen Datenfragen mehr, die Rechnungen blockieren. MM-Ergebnis am Hub als Spanne über Mindestlast und Bedarf berichten.

## 7c  Entscheidungen 21.12. (Lukas)
- **B1 Anschluss:** direkter Anschluss mit Druckhaltestation (Kosten wie gerechnet, 28,2 k€/MW); δ = 3 K konservativer Zuschlag;
  Übertragerkosten nur als Sensitivität im Anhang.
- **B3 Bestandsspeicher:** Stadtbach hat real einen Heißwasserspeicher in **Lechhausen** (Modellknoten `j_ost`, Ende der Einspeiseleitungen
  von AVA, Biomasse-HKW und GT-Ost; erwähnt im Kommunalen Wärmeplan Augsburg 2026, Kap. 3.2, ohne Größenangabe). **Er bleibt im Modell
  außen vor.** Im Paper ausdrücklich so benennen: Stadtbach wird ohne Bestandsspeicher betrachtet; die Ergebnisse sind der Wert eines
  ersten Speichers. Mit Bestandsspeicher ist ein geringerer Zusatzwert zu erwarten (abnehmender Grenznutzen); das Zusammenspiel eines
  Speichers am Hub mit dem Bestand an `j_ost` (ausgerechnet am Engpass) ist nicht untersucht. Als Grenze und Ausblick formulieren.

## 7d  Abgrenzung zum Paper im Review (Energy, eingereicht 12.11.2026)
**Ruess & Sauer: „Thermal energy storage at an industrial prosumer site: Operational value, hydraulic network effects, and limited
foresight“** (CALION central-TES study, Zenodo 10.5281/zenodo.24166518). Gleiches Netz wie Stadtbach, dort **anonymisiert als „DHN-A“**
(Kapazitäten als Anteil von P_peak, Energien als Anteil von D_a).

| | Review-Paper | Paper 2 (dieses) |
|---|---|---|
| Speicher | druckbeaufschlagt, 5.000 m³, Schichten 90–120 °C, an Prosumer-Standort S, zu 92 % aus dem Netz geladen | drucklos ≤ 95 °C, am Erzeugerhub bzw. nur von der WP geladen |
| Temperaturen | gemessen 2025, exogen, **nicht variiert** | **Kernthema**: HK0/HK2/Rücklauf 40/35 °C, Transportkapazität |
| Hydraulik | Druck, Pumpen, Hosting-Capacity, Cutting-Planes | Druck ausgeklammert; nur Massenstromgrenzen der Einspeiseleitungen |
| Wertzuordnung / Voraussicht | Shapley, Rolling Horizon (Speicher behält ~52 % des PF-Werts) | Perfect Foresight, zertifizierte Intervalle |
| zweites Netz | — | Memmingen (Kontrast) |

**Regeln für das Schreiben:**
- Paper 2 grenzt sich über **Temperaturniveau und Transportkapazität** ab; Speicherstandort nur als Mechanismus („Wert folgt den
  Erzeugern, die laden können“), kein eigener Standortbeitrag. Druck/Hydraulik/Foresight ausdrücklich ausklammern und auf das
  Review-Paper verweisen.
- Bezeichnung „Quelle“ ersetzen durch **„WP-gekoppelter Speicher (nur von der WP geladen)“**, sonst scheinbarer Widerspruch zum
  Review-Paper (dort ist der Speicher am Prosumer-Standort wertvoll, weil er aus dem Netz lädt). Beide Befunde sind konsistent.
- **Perfect Foresight:** Alle Speicherwerte in Paper 2 sind Obergrenzen; laut Review-Paper behält der Speicher unter Rolling Horizon
  ~52 %. In Grenzen/Diskussion nennen.
- **Querprüfung, die passt:** Betriebswert B des Hub-Speichers HK0 ohne WP [349; 411] k€/a ≈ Betriebseinsparung des Speichers im
  Review-Paper 406 k€/a (ähnliches Volumen, andere Technik). Als Konsistenzhinweis nutzbar.
- **Anonymisierung:** entschieden, siehe unten.

**Entscheidungen Lukas (21.12.):**
1. **Anonymisierung:** Paper 2 anonymisiert wie das Review-Paper. Stadtbach = **DHN-A** (gleiche Bezeichnung, damit beide Paper
   konsistent sind). Memmingen mit der Bezeichnung aus Paper 1 (in `docs/paper_1/Revision_08092026/main.tex` nachsehen; falls dort
   keine Kennung: „DHN-B“). Keine Orts-, Stadtteil-, Firmen- oder Anlagennamen (Stadtbach, Augsburg, Lechhausen, MAN, AVA, HKW …).
   Anlagen wie im Review-Paper benennen: GCHP (Gas-KWK), WI (Müllverbrennung), GT (Gasturbine), BCHP (Biomasse-KWK), GB (Gaskessel).
   Kapazitäten als Anteil von P_peak, Energien als Anteil von D_a angeben; Kosten/Werte in k€/a dürfen absolut bleiben (wie im
   Review-Paper). Knotennamen im Text: „Erzeugerhub“, „WP-Knoten“, keine `j_…`-Namen.
2. **WP-Abwärme:** anderer Strom als Partner A im Review-Paper. **Auf den Unterschied nicht eingehen.** In Paper 2 die Quelle neutral
   beschreiben (gemessener Abwärmestrom, Mittel 41,7 °C, Anteil an D_a), ohne Bezug auf Partner A.
3. **Codebasis Review-Paper:** eigenständig, nicht vom CALION-Laderfehler betroffen. Kein Handlungsbedarf.
4. **Parameter-Unterschiede** (WP-Effizienz, Kosten druckloser Tank, WP-Größe): Paper 2 nennt seine eigenen Annahmen mit Quelle und
   vergleicht sie nicht mit dem Review-Paper.

## 8  Offene Punkte (vor Einreichung klären)
00. Abgrenzung Review-Paper: entschieden (7d).
0. **Aus dem Prüfbericht 21.12.:** B1 und B3 entschieden (7c). **B2 erledigt** (Commit 5434951, `v15/REPORT_v15_teilH.md`): in allen
   9 SB-WP8-Läufen keine Stunde über der Quellgrenze (667–961 h genau auf der Grenze, max. 5e-11 MW), Negativkontrolle schlägt an;
   `source_status = ok` in `runs_v14.csv`. In der Validierung als Nachprüfung nennen.
1. **Einheit `WRG1Q_MW`** beim Datenlieferanten bestätigen (alle SB-Ergebnisse mit WP hängen daran; Annahme: MW wie beschriftet).
2. **V_22/V_15** Jahresverbräuche (Abrechnung) — engt die MM-Spanne ein.
3. **Kesselmindestlast** belegen (Datenblatt des realen MM-Kessels; übliche Modulation 1:3 bis 1:10, also 10–33 %).
   Ergebnisse 0 / 10 / 25 % liegen vor (`mm_minlast25.md`); MM-Aussage als Spanne über die Mindestlast formulieren
   (Basis 10 % konservativ; mit realistischer Modulation 1:4 ≈ 25 % ist der Speicher am Hub klar wirtschaftlich).
   `WRG1Q_MW`: Lukas hat „MW wie beschriftet“ als Annahme freigegeben (Commit e3ec867), Lieferantenbeleg fehlt weiterhin.
4. **Paper 1 ist veröffentlicht** und nutzte denselben fehlerhaften Lader (3-h-Werte, MM-15-min-Spitzen; `docs/paper_1/CHECK_3h_2026-12.md`).
   Auswirkungsmessung ausstehend; Entscheidung zu Corrigendum mit Co-Autoren. Paper 2 muss Paper 1 konsistent zitieren und die
   korrigierte Datenaufbereitung in einem Satz erwähnen.
5. Journal final (Energy vs. ECM).

## 9  Vorschlag Gliederung (Energy, ≈ 7.000 Wörter, ≈ 8 Abb./Tab.)
| Abschnitt | Wörter | Kernaussage | Abb./Tab. |
|---|---|---|---|
| 1 Introduction | 900 | Brownfield-Transformation: Temperaturabsenkung, WP, Speicher — Standort und Rücklauf sind die offenen Fragen | — |
| 2 Method | 1.800 | Festauslegungs-Raster + Jahres-MILP, zertifizierte Intervalle, Temperaturpfade, Speichergeometrie, Validierung | F1 Schema, T1 Parameter |
| 3 Case studies | 700 | Kontrastpaar groß/KWK vs. klein/Einerzeuger | F2 Netze, T2 Erzeuger |
| 4 Results SB | 1.600 | RQ1 Transportkapazität; Speicher am Hub, Mechanismus KWK-Arbitrage; RQ2 Hub ≫ Quelle; RQ3 Substitute | F3 Temperaturstufen, F4 Speicherwert/Kostenzeilen, F5 Standort |
| 5 Results MM + Vergleich | 900 | Anderer Mechanismus (Kesselflexibilität), marginal, datenabhängig | F6 SB vs. MM je MWh, T3 Sensitivitäten |
| 6 Discussion & limitations | 800 | Teilabsicherung vs. Rücklaufabsenkung, Anschlussauslegung, Grenzen | — |
| 7 Conclusions | 300 | Handlungsempfehlung für Netzbetreiber | — |

## 10  Kontext zur Historie (für den Validierungsabschnitt, nicht als Making-of)
Seit Juli wurden mehrere Fehler gefunden und behoben (Statusberichte, Temperaturquellen, Phantomwärme an bidirektionalen
Knoten, Druckkopplung MM, Zeitindex-Verschiebung, 3-h-Lader, Heißkanal ohne Quellgrenze). Daraus stammen die Pflichtprüfungen
(Bilanz, Datei-Test, Quellgrenze, Bitgleich-Belege). Agent-Aufträge v3–v15 und Statusdateien liegen im Projekt bzw. unter
`docs/paper_2/agent_prompts/`.
