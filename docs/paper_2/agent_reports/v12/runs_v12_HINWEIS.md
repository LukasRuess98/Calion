# Hinweis zu den Spalten der Lauftabelle `runs_v12.csv`

**TES_direct_share: veraltet, Kennzahl am Hub fehlerhaft, nicht verwenden.** Die Spalte bleibt als Rohwert in der Lauftabelle (Entscheidung des Autors, 18.12.2026); sie steht in keiner Papiertabelle. Verwendbar sind die entladene Energie und die Zyklen (`TES_cycles`).

Die Lauftabelle selbst bleibt eine reine CSV-Datei ohne Kommentarzeile (sie wird von mehreren Skripten mit `csv.DictReader` gelesen); der Vermerk steht deshalb in dieser Begleitdatei.
