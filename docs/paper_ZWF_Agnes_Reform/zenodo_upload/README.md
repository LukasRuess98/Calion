# ZWF AgNes-Reform — Code- und Ergebnis-Archiv

Begleitmaterial zum Beitrag zur AgNes-Netzentgeltreform (Bestellkapazitäts-Modell,
StromNEV vs. AgNes, vier anonymisierte Industriestandorte). Dieses Archiv enthält
Code, Konfiguration, öffentliche Preisdaten und die vollständigen (abgeleiteten)
Modellergebnisse des aktuellen Kampagnenlaufs. Es enthält **keine** personenbezogenen
Daten und **keine** proprietären Standort-Rohdaten (s. "Was fehlt" unten).

## Inhalt

```
code/
  agnes_p2h.py            Modell + Kampagnen-Runner + Selbsttests + Export (Hauptskript)
  regenerate_figures.py   Schneller Stil-Rebuild der Abbildungen aus bereits
                           berechneten Ergebnissen (ohne erneute Solver-Läufe)
  config.yaml              Alle Modellparameter (Tarife, Technologie, Standort-
                           Metadaten OHNE Rohdaten, Preisquellen, Selbsttest-
                           Schwellwerte)
data/
  Strompreise/
    strompreis_2023_smard.csv   Reale DE-LU-Day-Ahead-Stundenpreise 2023
    strompreis_2024_smard.csv   Reale DE-LU-Day-Ahead-Stundenpreise 2024
    (Quelle: SMARD, Bundesnetzagentur, oeffentliche Chart-API, filter 4169
    "Grosshandelspreise" Day-Ahead, Region DE-LU; abgerufen 2026-10-27 ueber
    https://www.smard.de/app/chart_data/4169/DE-LU/index_hour.json)
results/
  20261027T101549/        Output des aktuellen, validierten Kampagnenlaufs:
                           KPI-Tabellen (CSV + parquet), Abbildungen (PDF+PNG,
                           600dpi), Selbsttest-Report, Methodik-/Datenqualitaets-
                           Protokoll. Alle Dateien sind ABGELEITETE Ergebnisse
                           (Kennzahlen, Jahresdauerlinien aus dem optimierten
                           Modell, aggregierte Kennzahlen je Standort) - keine
                           Rohmessdaten. Manuskript-interne Marker-/Patch-Dateien
                           (Platzhalter-Ersetzungssystem fuer den Word-Draft)
                           sind herausgefiltert, s. "Was fehlt".
metadata/
  citation.bib             Zitationsvorlage (BibTeX) - Platzhalter fuer Autor/DOI
  dataset_description.json Strukturierte Metadaten fuer den Zenodo-Upload
```

## Was fehlt (bewusst, s. Begruendung)

- **Standort-Rohdaten** (Viertelstunden-Lastgaenge Waerme/Strom der vier realen
  Industriestandorte, als Excel-Dateien). Diese sind vertrauliche Betriebsdaten
  der datengebenden Unternehmen und werden hier nicht veroeffentlicht. Die
  Standorte sind im Code/Paper bereits generisch bezeichnet (z. B.
  "Chemieunternehmen (Essen)"), nicht mit Klarnamen.
- **Alte Preisreihen** (`strompreis_2023.csv`/`strompreis_2024.csv`,
  Datenhalter-Lieferung): deren Primaerquelle ist nicht gesichert
  (s. `config.yaml: prices.provenance_note`) und sie sind durch die SMARD-Reihen
  ersetzt/superseded - nicht Teil dieses Archivs.
- **Manuskripttext** (Word-Draft, interne Review-Protokolle): gehoert nicht
  in ein Code-/Daten-Archiv und wird separat (Verlag/Overleaf) verwaltet.
- **Manuskript-interne Marker-/Patch-Dateien** (`draft_filled.md`, `paper_patch.md`,
  `paper_patch.md.csv`, `marker_map.csv`, `open_markers.csv`): Platzhalter-
  Ersetzungssystem zum Befuellen des Word-Drafts mit Ergebniswerten, ohne
  eigenstaendigen Wert ausserhalb dieses Drafts; teils freie Redaktionsnotizen
  (z. B. Rueckfragen an den Verfasser). Nicht Teil dieses Archivs; dieselben
  Zahlen stehen strukturiert in den verbleibenden CSV/parquet-Dateien.
- Der Referenz-/Vorlauf `outputs/20260922T203807` (alte, inzwischen korrigierte
  Preisdaten) ist nicht enthalten; nur der aktuelle, gueltige Lauf wird
  archiviert, um Verwechslungen mit ueberholten Zahlen zu vermeiden.

## Reproduktion

Mit eigenen Standort-Rohdaten (vier Excel-Dateien gemaess
`config.yaml: sites.*.data_file`, relativ zum Skriptverzeichnis abgelegt) laeuft
`python code/agnes_p2h.py` die vollstaendige Kampagne (S1-S10, 13 Selbsttests)
neu durch und erzeugt denselben `results/`-Ordner erneut (Determinismus laut
T12-Selbsttest verifiziert: zwei Simplex-Laeufe + Methodenvergleich
Simplex-vs-IPM, Delta TOTEX < 0,01 %). Ohne Rohdaten lassen sich Code und
Methodik anhand der mitgelieferten `results/`-Tabellen und `agnes_p2h.py`
trotzdem vollstaendig nachvollziehen.

Python 3.11, Abhaengigkeiten: pandas, numpy, linopy, matplotlib, pyyaml,
HiGHS-Solver (highspy).

## Lizenz / Version

[PLATZHALTER - bitte vor Upload ausfuellen: Lizenz (z. B. CC-BY-4.0 fuer Daten,
MIT fuer Code), Versionsnummer, Autor(en)/ORCID.]
