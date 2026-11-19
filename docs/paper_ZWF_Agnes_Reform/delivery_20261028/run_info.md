# run_info.md

## Run-IDs

| Run-ID | Status | Inhalt |
|---|---|---|
| `20260922T203807` | Referenz/alt, unveraendert, submission_pack/-Stand (alte Preisdaten) | vollstaendig |
| `20261027T094043` | abgebrochen bei T11b (alte Testlogik), NICHT geloescht/ueberschrieben | S1-S4 (96 Laeufe) + 15-min-Validierung mit realen SMARD-Preisen, aber mit der fehlerhaften alten T11b-Invariante geprueft; durch 20261027T101549 vollstaendig ersetzt |
| `20261027T101549` | neu, vollstaendig, alle 14 Self-Tests (T01-T13 inkl. gefixtem T11b) bestanden, 0 nicht-optimale Loesungen ueber alle Phasen (S1-S4: 96, 15min-Val: 4, S5: 72, S7: 16 Bisektionsketten, S9: 8, S10: Rolling-Horizon) | aktueller Stand, Basis fuer paper_zahlen_neu.md |

## Config-Hashes

- alt (`20260922T203807`): `0ffd2bbbe432ef74`
- neu (`20261027T101549`): `4ad306d425a8fd6c`

## Preis-Datenquelle (Aenderung)

- alt: Datenhalter-Lieferung (2023-Datei real 2019, per 1:1-Remapping korrigiert; 2024-Datei ohne gesicherte Primaerquelle)
- neu: SMARD (Bundesnetzagentur), oeffentliche Chart-API, filter 4169, Region DE-LU, abgerufen 2026-10-27
- Rohdateien: `Strompreise/strompreis_2023_smard.csv`, `Strompreise/strompreis_2024_smard.csv` (alte Dateien `strompreis_2023.csv`/`strompreis_2024.csv` bleiben als Referenz im Repo, werden nicht mehr geladen)

## Zenodo-Version [28]

Offene Entscheidung (nicht einseitig getroffen): Die Preisdatenquelle wurde ausgetauscht (SMARD statt Datenhalter-Reihe), alle LCOH_inc-/DeltaNetz-/Break-even-Werte haben sich geaendert (s. paper_zahlen_neu.md), und mehrere Vorzeichen-/Existenz-Wechsel sind aufgetreten (s. was_kippt.md). Das entspricht inhaltlich einer Minor-Version-Anhebung (v1.0.0 -> v1.1.0) nach ueblicher Semver-Lesart fuer Datensaetze, ist aber vom Nutzer zu bestaetigen.

## Noch offen

- Kostenwirkung bei C=C_Regel (vs. C_opt), §5.2: nicht Teil des automatisierten Kampagnenlaufs (weder in `20260922T203807` noch in `20261027T101549` vorhanden). Erfordert dedizierte Side-Computation.
