# was_kippt.md

Nur Vorzeichen-/Richtungswechsel alt (Run 20260922T203807) -> neu (Run 20261027T101549). Keine Interpretation.

- delta_inter (Papier): -0.050 -> +1.771 EUR/MWh (Vorzeichenwechsel)
- DeltaNetz_fix (Metall): -4.078 -> +0.000 EUR/MWh (Vorzeichenwechsel)
- DeltaNetz_da (Metall): -8.461 -> -0.052 EUR/MWh (Kollaps auf ~0)
- d_tes (Lebensmittel): -490.5 -> -0.0 kW/kWh (Kollaps auf 0)
- d_hp (Metall): +38.0 -> +0.0 kW/kWh (Kollaps auf 0)
- d_gb (Metall): -40.9 -> +0.0 kW/kWh (Kollaps auf 0)
- d_tes (Metall): +8.8 -> +0.0 kW/kWh (Kollaps auf 0)
- d_tes (Papier): -14671.2 -> +0.0 kW/kWh (Kollaps auf 0)
- pct_design (Metall): +4.76% -> -0.00% (Kollaps auf ~0)
- Regelabweichung-Richtung (Metall): höher (9.94%) -> niedriger (0.00%)
- EK-Wahl AgNes-DA-ELEC (Lebensmittel): x_ek_kw 0.0 -> 753.2 kW (EK neu gewaehlt)
- EK-Wahl AgNes-DA-ELEC (Metall): x_ek_kw -0.0 -> 7.9 kW (EK neu gewaehlt)
- Breakeven-Existenz (Lebensmittel, agnes, co2): gefunden=False -> gefunden=True
- Breakeven-Existenz (Lebensmittel, stromnev, co2): gefunden=False -> gefunden=True
- Breakeven-Existenz (Metall, agnes, co2): gefunden=True -> gefunden=False
- Breakeven-Existenz (Metall, agnes, gas): gefunden=True -> gefunden=False
- Breakeven-Existenz (Papier, agnes, co2): gefunden=False -> gefunden=True
- Breakeven-Existenz (Papier, stromnev, co2): gefunden=False -> gefunden=True
- DeltaNetz-Vorzeichen-Stabilitaet ueber 9 alpha x f-Kombinationen (Papier): alt durchgaengig=True (18+/0-) -> neu durchgaengig=False (17+/1-)
- Erzeuger-Rangfolge unter +-10% Last (Lebensmittel) geaendert (beide stabil): alt [['hp', 'gb', 'ek']] -> neu [['gb', 'ek', 'hp']]
- Erzeuger-Rangfolge unter +-10% Last (Metall) geaendert (beide stabil): alt [['gb', 'hp', 'ek']] -> neu [['gb', 'ek', 'hp']]
- Erzeuger-Ranking-Stabilitaet unter +-10% Last (Papier): alt stabil=True -> neu stabil=False (Rankings alt: [['hp', 'gb', 'ek']]; neu: [['gb', 'hp', 'ek'], ['gb', 'ek', 'hp']])

Anzahl Befunde: 22