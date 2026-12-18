**SPUR-STAND:** **SPUR_LEER: beide Spuren leer, weil nichts Freigegebenes mehr übrig ist.** Spur A ist seit 18.12. 21:02 leer (zuletzt `MM-HK2-WP0-T14-hub-minlast25`, fertig 20:59), Spur B seit 18.12. 21:02 (zuletzt `MM-HK0-WP0-T14-hub-minlast25`, fertig 20:58). Alle vier Punkte der Stufe 9 sind gerechnet, die Warteschlange `stufe9` ist beendet („queue finished“ 21:02:41), keine Warteschlangen- oder Solver-Prozesse mehr (geprüft 21:07). Nichts weiter gestartet; Spuren bleiben leer, bis Sie etwas freigeben.

# v15 Teil G — Gaskessel-Mindestlast 25 % und gemeinsame Tabelle über 0 / 10 / 25 % (Stand 2026-12-18, 21:10)

Geschrieben für: Lukas, als Antwort auf die Freigabe vom 18.12. (vier Läufe mit Mindestlast 25 %, Tabelle `mm_minlast25`, gemeinsame Tabelle über 0 / 10 / 25 %, kein 5-%-Lauf, Übergabedatei, danach Stopp) und die Festlegungen des 18.12. (Basis 10 %, Empfindlichkeit 0 % und 25 %, V_22/V_15 als Profilschätzung ±30 %, `WRG1Q_MW` in MW, keine weiteren Datenfragen).

**Ergebnis in zwei Sätzen:** Der Speicherwert am Hub in Memmingen steigt mit der Mindestlast des Gaskessels in beiden Wärmekurven stetig: HK0 von −17,0 über 7,8 auf 68,6 k€/a, HK2 von −12,1 über 11,1 auf 68,4 k€/a (Mitten von S_T bei 0 / 10 / 25 %); die drei Intervalle überlappen sich in beiden Wärmekurven nicht, das Urteil „lohnt“ gilt bei 10 % und 25 %, „lohnt nicht“ nur bei 0 %. Bei 25 % liegt S_T bei rund 68 k€/a und ist damit rund neunmal (HK0) bzw. sechsmal (HK2) so hoch wie in der Basis, und mit rund 310 bis 330 € je entladene MWh sehr weit über dem Wert der Basis (120 bis 129 €/MWh).

## 1  Die vier Läufe (Stufe 9, Weg A, MIPFocus 2, 9 000 s, Entwurfsschlüssel `gasboiler_min_load: 0.25`)

Start-Prüfung vor dem Start: 4 Punkte ohne Solve gebaut, 4 ok, 0 markiert (16:07:49). Modellcode-Schlüssel beim Start `75ce83dc1bdcee2a`, heute 21:05 erneut berechnet: derselbe (seit Teil F unverändert). Es wurde **kein Modellcode** geändert; die Stufe-9-Änderungen liegen nur in Skripten außerhalb des Schlüsselbereichs (Commits b58b8f3, 24c06ae), deshalb brauchte es keinen neuen Bitgleich-Beleg (der Beleg von Teil F, 66/66, gilt für denselben Schlüssel). In allen vier Logs steht `SENSITIVITY: gasboiler_main min_load 0.100 -> 0.250`.

| Punkt | Lücke (Breite) | Status | Bilanz | Rechenzeit (`compute_eff_s`) | Dump [MWh] |
|---|---|---|---|---|---|
| MM-HK2-WP0-T0-none-minlast25 | 0,144 % | ok | ok | 8 649 s | 12,4 |
| MM-HK0-WP0-T0-none-minlast25 | 0,190 % | ok | ok | 8 634 s | 11,9 |
| MM-HK2-WP0-T14-hub-minlast25 | 0,113 % | ok | ok | 8 647 s | 6,2 |
| MM-HK0-WP0-T14-hub-minlast25 | **0,224 %** | **imprecise (nicht wiederholt)** | ok | 8 623 s | 8,0 |

- Alle vier laufen bis zur Zeitgrenze (`maxTimeLimit`, kein Fehler, keine Unterbrechung, kein Zweitdurchgang). Anders als beim 0-%-Fall, wo die Referenzpunkte nach 3 900 bis 4 800 s fertig waren, nutzen bei 25 % auch die Referenzpunkte die ganze Zeit. Eine Ursache dafür habe ich nicht untersucht.
- Jahreswärme der Last 11,742 GWh (Erwartungswert), `annual_heat_check` und `balance_ok` in allen sechs Zeilen der Auswertung wahr. Die Auswertung meldet 6/6 gelöst, nichts ausstehend, keine fehlgeschlagene Wärme- oder Bilanzprüfung.
- **Imprecise:** Nur der HK0-Hubpunkt überschreitet die Grenze 0,20 % (0,224 %). Das ist genau so, wie die Anordnung es vorsah („ungenaue Punkte werden nicht wiederholt“); er ist in der Tabelle mit „ja“ markiert. Der HK0-Basispunkt (10 %) ist ebenfalls imprecise, wie schon in Teil F. Das Urteil hängt daran nicht: die untere Schranke von S_T bei 25 % liegt bei 67,5 k€/a, weit über null.
- In `runs_v14.csv` gebucht (44 Zeilen).

## 2  Ergebnis: Hubwert mit Kessel-Mindestlast 25 % (`tables/mm_minlast25.md` / `.csv`)

| HK | Fall | TAC ohne Speicher [k€/a] | **S_T (ii) [k€/a]** | Urteil | Betrieb B [k€/a] | B je entladene MWh [€/MWh] | entladen [MWh] | Zyklen/a |
|---|---|---|---|---|---|---|---|---|
| HK0 | Basis (10 %) | [511,9; 512,2] | **[7,0; 8,5]** | lohnt (Basispunkt imprecise) | [36,8; 38,3] | [119,9; 124,8] | 307 | 21,9 |
| HK0 | Mindestlast 25 % | [574,2; 575,3] | **[67,5; 69,8]** | **lohnt** (Hubpunkt imprecise) | [99,1; 101,3] | [309,1; 316,1] | 321 | 22,9 |
| HK2 | Basis (10 %) | [494,1; 494,4] | **[10,6; 11,6]** | lohnt | [34,6; 35,6] | [125,7; 129,1] | 276 | 19,7 |
| HK2 | Mindestlast 25 % | [551,2; 552,0] | **[67,7; 69,1]** | **lohnt** | [91,7; 93,1] | [324,2; 329,0] | 283 | 20,2 |

- **Verschiebung gegen die Basis:** ΔS_T = [59,0; 62,7] (HK0) und [56,2; 58,4] (HK2) k€/a, in beiden Fällen **aufgelöst** (0 liegt nicht im Intervall), das Urteil bleibt wie in der Basis.
- **Wohin die Verschiebung geht:** fast ganz in den Betriebswert B (HK0 +62,6, HK2 +57,3 k€/a in den Mitten). Der Tank ist gleich. **Der Anschluss ist es bei HK0 nicht:** A_tank + A_conn steigt dort von 29,8 auf 31,6 k€/a, weil der Speicher bei 25 % mit einer höheren Spitze genutzt wird (3,99 statt 3,10 MW; A_conn 7,88 statt 6,13 k€/a). Bei HK2 bleibt sie bei 24,0 (genutzte Spitze 3,10 MW). S_T wächst bei HK0 deshalb um 1,7 k€/a weniger als B.
- **Betrieb:** Kesselwärme ohne Speicher 1 720 / 1 573 MWh (HK0 / HK2; Basis 693 / 633, bei 0 % 264 / 236), mit Speicher nur noch 26 / 20 MWh. Kesselstunden ohne Speicher unverändert 529 / 484, mit Speicher 7 / 6 (Basis 18 / 14); Kesselanläufe 121 / 115 ohne und 4 / 3 mit Speicher (Basis 6 / 6). Der Speicher ersetzt also bei hoher Mindestlast fast den gesamten Kesselbetrieb, der Kessel bleibt nur für wenige Stunden an.
- **Wohin geht der Überhang des Kessels im Lauf ohne Speicher? (kein Dump im Modell)** Wie bei 10 %: Der Haupterzeuger (Biomasse) fährt herunter. HK0: von 1 380 MWh Überhang in 529 Kesselstunden nimmt die Biomasse 1 377 MWh (99,7 %) auf; Erzeugung minus Bedarf bleibt bei 3,8 MWh (0,18 % des Bedarfs). HK2: von 1 271 MWh in 484 Stunden nimmt die Biomasse 1 267 MWh (99,7 %) auf, Erzeugung minus Bedarf 3,9 MWh (0,20 %). Die Netzverluste ändern sich gegenüber dem Lauf mit Mindestlast 0 % nicht (Δ 0,0 MWh in beiden Wärmekurven). In 83 / 92 Stunden fährt die Biomasse dabei bis auf ihre eigene Mindestlast.

## 3  Gemeinsame Tabelle über 0 / 10 / 25 % (`tables/mm_minlast_0_10_25.md` / `.csv`)

Gleiche Rechenweise in allen drei Fällen (S_T = TAC_ref − TAC_T, Variante ii, zertifizierte Schranken; je Fall Referenz und Speicherpunkt neu gerechnet, Hub, WP0, 14 MWh, Anschluss 4,8 MW, Weg A).

| HK | Mindestlast Kessel | **S_T (ii) [k€/a]** | Mitte | Urteil | Betrieb B [k€/a] | A_tank + A_conn [k€/a] | B je entladene MWh [€/MWh] | imprecise |
|---|---|---|---|---|---|---|---|---|
| HK0 | 0 % (0,00 MW) | **[−17,3; −16,8]** | −17,0 | lohnt nicht | [12,5; 13,0] | 29,8 | [41,9; 43,7] | |
| HK0 | 10 % (1,30 MW), Basis | **[7,0; 8,5]** | 7,8 | lohnt | [36,8; 38,3] | 29,8 | [119,9; 124,8] | ja |
| HK0 | 25 % (3,25 MW) | **[67,5; 69,8]** | 68,6 | lohnt | [99,1; 101,3] | 31,6 | [309,1; 316,1] | ja |
| HK2 | 0 % (0,00 MW) | **[−12,3; −11,8]** | −12,1 | lohnt nicht | [11,7; 12,2] | 24,0 | [43,5; 45,4] | |
| HK2 | 10 % (1,30 MW), Basis | **[10,6; 11,6]** | 11,1 | lohnt | [34,6; 35,6] | 24,0 | [125,7; 129,1] | |
| HK2 | 25 % (3,25 MW) | **[67,7; 69,1]** | 68,4 | lohnt | [91,7; 93,1] | 24,0 | [324,2; 329,0] | |

**Lesart:**
- **Monoton steigend, nicht überlappend:** In beiden Wärmekurven steigt S_T mit der Mindestlast, die drei Intervalle liegen getrennt. Steigung der Mitten: HK0 2,48 k€/a je Prozentpunkt zwischen 0 und 10 %, 4,06 zwischen 10 und 25 %; HK2 2,32 und 3,82. Die Kurve ist also nach oben gekrümmt (steiler im oberen Bereich), keine Gerade.
- **Wo das Urteil kippt:** zwischen 0 und 10 %. Eine lineare Interpolation der Mitten zwischen 0 und 10 % (**Schätzung, kein Lauf**; die Beziehung hat Binärvariablen und ist nicht linear, und die Kurve ist nach oben gekrümmt) setzt den Nulldurchgang bei etwa 6,9 % (HK0) und 5,2 % (HK2) an. Für die Aussage im Papier trägt nur: bei 0 % lohnt es nicht, bei 10 % und 25 % lohnt es.
- **Was das für das Papier heißt (Lesehinweis, keine Entscheidung):** Der Hubwert in Memmingen ist keine robuste Größe der Anlage, sondern eine Folge der angenommenen Kessel-Mindestlast. Das passt zur Festlegung des Autors vom 18.12.: Basis 10 %, Empfindlichkeit 0 % und 25 %. Die Spannweite 0 bis 25 % deckt Werte von rund −17 bis +69 k€/a ab; bei einer Basis von 10 % bleibt die Aussage „lohnt“, aber nur mit der Sensitivität 0 % als ausdrücklich genannter Gegenfall.
- 25 % ist nicht belegt, sondern eine Annahme des Autors; ob 25 % für einen 13-MW-Kessel realistisch ist, wurde nicht geprüft.

## 4  Was ich bei der Auswertung korrigiert habe

- **Fehlerhafte Textbehauptung in der 25-%-Tabelle (von mir, gefunden bei der Prüfung der Zahlen, vor dem Commit korrigiert):** Der Abschnitt „L2 Verschiebung gegen die Basis“ sagte, Tank und Anschluss (A_tank + A_conn) seien in allen Fällen gleich. Das stimmt für den Tank und für HK2, nicht für den Anschluss bei HK0 (+1,75 k€/a, siehe Abschnitt 2). Der Text sagt jetzt: Der Tank ist gleich, der Anschluss hängt an der genutzten Spitze, S_T verschiebt sich um die Verschiebung von B minus die von A_conn; die L2-Tabelle hat eine zusätzliche Spalte „A_tank + A_conn Basis → 25 %“. Die Zahlen in den Tabellen waren nicht betroffen (S_T = B − A_tank − A_conn war von Anfang an mit den tatsächlichen Werten gerechnet), nur die Beschreibung. Die 0-%-Tabelle (`mm_minlast0.md`) ist unverändert (kein Unterschied zum bisherigen Stand); ihr Satz „gleich in beiden Fällen“ gilt dort (Unterschied unter 0,02 k€/a).
- **Tests:** `tests/v12/test_v15_minlast_eval.py` und `tests/v12/test_v15_minload.py`: 17 bestanden. (Die Meldung „Required test coverage of 60 % not reached“ stammt von der Abdeckungsvorgabe des Repos, die bei zwei einzeln gestarteten Testdateien nicht erreicht werden kann; kein Testfehler.)

## 5  Weitere Punkte der Freigabe

- **`TES_direct_share`:** Die Rohspalte bleibt in `runs_v12.csv`, `runs_v13.csv`, `runs_v14.csv`. Der Kopfvermerk steht in je einer Begleitdatei neben der Tabelle (`runs_v12_HINWEIS.md`, `runs_v13_HINWEIS.md`, `runs_v14_HINWEIS.md`): „TES_direct_share: veraltet, Kennzahl am Hub fehlerhaft, nicht verwenden. Die Spalte bleibt als Rohwert in der Lauftabelle (Entscheidung des Autors, 18.12.2026) …“. Die CSV selbst bleibt maschinenlesbar (kein Kommentar in der ersten Zeile); das Schreibskript `runs_log.py` legt den Vermerk bei jedem Lauf neu an (Commit 24c06ae, Test dazu). In den neuen Tabellen steht die Kennzahl nicht.
- **Entschieden, nicht mehr offen (Ihre Anordnung):** Quellpunkte bleiben mit Weg A; imprecise Punkte werden nicht wiederholt; Mindestlast Basis 10 % mit Empfindlichkeit 0 % und 25 %; V_22/V_15 als Profilschätzung mit ±30 % Empfindlichkeit; `WRG1Q_MW` in MW wie beschriftet. Ich habe dazu nichts gerechnet; die ±30-%-Empfindlichkeit für V_22/V_15 ist **nicht** Teil dieser Freigabe und wurde nicht gestartet.
- **Kein 5-%-Lauf**, wie angeordnet.
- **Übergabedatei: NICHT erledigt.** `claude/HANDOVER_Paper2_Writing.md` habe ich weder in diesem Worktree noch im Hauptordner, noch unter Dokumente, Downloads oder Desktop gefunden (Dateinamensuche nach „*HANDOVER*“), auch nicht in der Git-Historie oder bei den veröffentlichten Artefakten. Ich committe sie nicht und erfinde keinen Inhalt. **Sobald Sie die Datei lokal ablegen oder den Pfad nennen, kopiere ich sie unverändert nach `docs/paper_2/HANDOVER_writing.md`, committe und pushe.** Das ist der einzige noch offene Punkt der Freigabe.

## 6  Prozesshinweise (damit nichts verschwiegen bleibt)

- **Falschalarm des Wächters (16:08:29, `FEHLER`):** „Prozess der Warteschlange (`--release stage9`) ist nicht mehr vorhanden“. Die Warteschlange (PID 3340) lebte durchgehend; der psutil-Suchlauf des Wächters braucht unter Last rund 195 s für etwa 1 200 Prozesse und hat sie in dem Moment nicht gefunden. Der Wächter hat den Zustand beim nächsten Durchlauf selbst zurückgesetzt. Kein Lauffehler, kein Datenfehler, `STOP` nicht gesetzt. Der Eintrag bleibt im Ereignisprotokoll.
- **Syntaxfehler in `runs_log.py` (von mir, noch vor dem Commit 24c06ae behoben):** Beim Einfügen des Kopfvermerks ist ein Zeilenumbruch in ein Zeichenkettenliteral geraten; ich habe ihn innerhalb weniger Minuten durch `NL = chr(10)` ersetzt, übersetzt und getestet. In dem Fenster endete kein Punkt, `runs_v14.csv` wurde nicht beschädigt.
- **Nichts gelöscht**, `output/` unberührt, keine Fremdprozesse angefasst, Paper 1 unberührt, Hauptordner `Planing-Framework-for-Heat` nicht beschrieben.

## Offen (Entscheidung bei Lukas)

- Übergabedatei bereitstellen (Abschnitt 5).
- Sonst nichts Rechnerisches: Die Rechenseite für Paper 2 ist damit, wie von Ihnen angeordnet, abgeschlossen.

**Stopp**, wie angeordnet: nichts Weiteres gestartet, beide Spuren leer, Wächter läuft (Herzschlag 21:04).
