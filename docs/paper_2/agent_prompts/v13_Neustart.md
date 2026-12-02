# AGENT-AUFTRAG Paper 2 — v13 „Neustart nach manuellem Stopp“ (2026-12-02)

Zuerst: Lege diesen Auftrag unverändert als `docs/paper_2/agent_prompts/v13_Neustart.md` ab.

Lukas hat den laufenden Lauf manuell gestoppt. Dieser Auftrag stellt den Stand fest, sichert ihn und setzt **nur bereits
freigegebene** Arbeit fort. Report: `docs/paper_2/agent_reports/v13/REPORT_v13.md`.
Beweisregel wie bisher: **belegt** (Datei:Zeile, Befehlsausgabe), **berechnet**, **vermutet**.

## Teil 0 — Stand feststellen (nur lesen, nichts starten)

1. **Repo:** `git status`, aktueller Branch, `HEAD`, `git tag --list 'p2-v12*'`, und welche Commits/Tags NICHT auf `origin` sind
   (`git log origin/p2_v9_consolidation..HEAD --oneline`). Erwartung: Arbeitsbranch ist `p2_v9_consolidation`;
   `origin` steht auf `8e8f2c7` (09.11.), alles danach ist nur lokal.
2. **Prozesse:** Läuft noch ein Gurobi-/Python-Prozess von Lukas (inkl. Kindprozesse von Wrappern)? Zombies? Nur melden.
   Prozesse anderer Konten nie anfassen.
3. **Gestoppter Lauf:** Welcher Punkt lief zuletzt (Warteschlange, `runs_v12.csv`, letzte Logs/Ausgabeverzeichnisse)?
   Bei Weg AB: welche Monatsblöcke sind vollständig (Status, Breite), welche nicht? Commit, mit dem er lief.
4. **Letzter Stand der Freigaben:** Letzter Report (`v12/REPORT_v12.md` o. ä.) — was war zuletzt freigegeben und offen?
   Insbesondere: Ist Stufe 1c vollständig (alle Punkte in `runs_v12.csv` mit Status)? Was ist zur Frage
   „Rücklauftemperatur unter HK2 / Spreizung / Massenstromgrenze / KWK-Modell“ bereits erledigt?
5. **Lizenz und Platte:** Gurobi-Lizenz verfügbar (Testmodell), freier Plattenplatz.

## Teil 1 — Sichern (sofort nach Teil 0)

- [x] Alle lokalen Commits und Tags von `p2_v9_consolidation` nach `origin` pushen (`git push origin p2_v9_consolidation`
  und `git push origin --tags`, nur die `p2-v12*`-Tags). Kein Force-Push. Bei Konflikt: STOPP und melden.
- Uncommittete Änderungen: nicht verwerfen. Wenn sie Modellcode betreffen (`calion/models/`, `configs/`), als eigenen Commit
  auf einen Branch `p2_v13_wip` sichern und melden; nicht in den Kampagnenstand übernehmen.
- `output/` ist nicht unter Git: nichts löschen.

## Teil 2 — Konsistenz vor dem Neustart

- Der Kampagnenstand ist der **neueste `p2-v12-stufe1*`-Tag** (erwartet `p2-v12-stufe1c`, mit Indexfix).
  `git diff --stat <tag> HEAD -- calion/models configs/paper_2 scripts/paper_2` muss für Modellteile leer sein.
  Wenn nicht: STOPP und Diff melden.
- Pflichttests grün: Ausrichtungstest aller Zeitreihen (Index-Fix), Systembilanz R(t), Testmodell der Festauslegung.

## Teil 3 — Fortsetzen (nur wenn Teil 0–2 ohne Befund)

1. Den gestoppten Punkt mit **derselben Methode, demselben Tag und denselben Parametern** neu starten:
   - neues Ausgabeverzeichnis (Kollisionsschutz, `CALION_RUN_TAG=v12`), der abgebrochene Lauf bleibt als Archiv liegen;
   - bei Weg AB: vollständige Monatsblöcke wiederverwenden, **nur** wenn sie mit demselben Commit gerechnet wurden
     (belegen), sonst neu rechnen;
   - Warmstart wie bisher (C0-Dumps derselben HK-Stufe), Zeitlimits wie bisher.
2. Danach die restliche **freigegebene** Warteschlange in der bisherigen Reihenfolge. Die stehende Regel gegen Leerlauf gilt:
   ist die freigegebene Warteschlange leer, sofort melden.
3. **Nicht ohne neue Freigabe starten:** Stufe 2, Änderung der HK2-Rücklaufreihe, Neurechnungen ungenauer Punkte,
   neue Methoden für die untere Schranke, Läufe auf `Loc_TES_Study_P2`.
4. Leseaufgaben, die noch offen sind (HK2-Mechanismus: Herleitung Vor-/Rücklauf HK2, Spreizung je Netz, Stunden > 99 %
   Massenstrom je Leitung und welche Erzeuger dann hochfahren, KWK-Strom/Wärme-Verhältnis temperaturabhängig ja/nein,
   Netzverluste HK0 vs. HK2), parallel auf einem freien Kern erledigen.

## Ablieferung

Erst Teil 0 + 1 als Kurzreport (Stand, gepushte Commits/Tags, gestoppter Punkt, was neu startet und wann es endet).
Danach Fortschritt wie bisher. Wenn Stufe 1c fertig ist: vollständige Tabelle (beide Netze, beide HK-Stufen; Speicherwert
aufgeteilt in Betriebseinsparung, Speicher-Annuität, Anbindungs-Annuität; I_S je Standort; alle mit Intervall).
