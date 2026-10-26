"""AI3 (2026-10-26): spread indicators of the SB electricity price series under the amplitude factor.

The loader transform (calion/io/loader.py, site.price_amplitude_factor) is mean-preserving:
    p' = mean + f * (p - mean)
Indicators (all in EUR/MWh): standard deviation of the hourly price, mean daily spread (max - min per day),
and the p90-p10 range. They scale linearly with f, so any exit threshold in 'percent more spread' maps to an absolute
spread of the TIME SERIES and can be transferred to other price years.

usage: python scripts/paper_2/price_spread_metrics.py [factor ...]
"""
import sys
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[2]
SRC = R / "data/Stadtbach/stadtbach_acron_combined_cleaned.xlsx"
COL = "strompreis_EUR_MWh"


def metrics(price: pd.Series, f: float) -> dict:
    m = price.mean()
    p = m + f * (price - m)
    daily = p.groupby(p.index.date).agg(lambda s: s.max() - s.min())
    return {"factor": f, "mean_eur_mwh": round(float(p.mean()), 2), "std_eur_mwh": round(float(p.std()), 2),
            "mean_daily_spread_eur_mwh": round(float(daily.mean()), 2),
            "p90_minus_p10_eur_mwh": round(float(p.quantile(0.9) - p.quantile(0.1)), 2),
            "min_eur_mwh": round(float(p.min()), 1), "max_eur_mwh": round(float(p.max()), 1)}


def main(factors):
    d = pd.read_excel(SRC)
    tcol = next(c for c in d.columns if "time" in str(c).lower() or "datum" in str(c).lower() or "date" in str(c).lower())
    d[tcol] = pd.to_datetime(d[tcol])
    price = d.set_index(tcol)[COL].astype(float)
    rows = [metrics(price, f) for f in factors]
    print(pd.DataFrame(rows).to_string(index=False))
    return rows


if __name__ == "__main__":
    main([float(a) for a in sys.argv[1:]] or [1.0, 1.1, 1.25, 1.35, 1.5, 2.0])
