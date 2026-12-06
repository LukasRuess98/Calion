"""Teil 0 (v14), READ ONLY, no solver, nothing written into the Paper 1 tree.

With the Paper 1 reader (``calion.utils.xlsx.read_xlsx`` of the given checkout): how many 2025 time stamps of an input file are NOT on a whole
second, how many of the 8760 hourly grid points the resampler can find again, and the correlation of the first differences of the stored
Paper 1 demand series (held 3 h) with the true hourly means of the file (the mechanical ceiling of any hourly difference comparison).

usage: python scripts/paper_2/v14_paper1_stamps.py <paper1_checkout> <out.json> <input xlsx relative to checkout> [<stored dispatch_hourly.csv relative>]
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd


def main(root: Path, out: Path, rel: str, stored_rel: str | None) -> int:
    root, out = root.resolve(), out.resolve()
    sys.path.insert(0, str(root))
    os.chdir(tempfile.gettempdir())
    sys.dont_write_bytecode = True
    from calion.utils.xlsx import read_xlsx  # noqa: E402
    import calion  # noqa: E402
    assert Path(calion.__file__).resolve().is_relative_to(root)

    header, rows = read_xlsx(str(root / rel))
    ti = header.index("Datum")
    stamps = [r[ti] for r in rows if len(r) > ti and isinstance(r[ti], datetime) and r[ti].year == 2025]
    n_off = sum(1 for t in stamps if t.microsecond != 0)
    have = set(stamps)
    grid = [datetime(2025, 1, 1) + timedelta(hours=h) for h in range(8760)]
    hits = sum(1 for g in grid if g in have)
    res = {"file": rel, "stamps_2025": len(stamps), "not_on_whole_second": n_off, "hourly_grid_points_found_exactly": hits,
           "hourly_grid_points": len(grid), "calion_file": str(Path(calion.__file__))}
    # hourly means of the demand column of the file, rounded stamps, 15 min -> mean per hour
    if "Waermebedarf_MWth" in header and stored_rel:
        di = header.index("Waermebedarf_MWth")
        rec = [(r[ti], r[di]) for r in rows if len(r) > di and isinstance(r[ti], datetime) and r[ti].year == 2025]
        s = pd.Series([pd.to_numeric(v, errors="coerce") for _, v in rec], index=pd.to_datetime([t for t, _ in rec]).round("s"))
        s = s[~s.index.duplicated()].sort_index().ffill().bfill()
        true_h = s.resample("1h").mean().ffill().iloc[:8760].to_numpy(float)
        held = pd.read_csv(root / stored_rel, usecols=["Q_demand_total_MW"])["Q_demand_total_MW"].to_numpy(float)[:8760]
        d1, d2 = np.diff(held), np.diff(true_h)
        res["demand"] = {"corr_level_stored_vs_true_hourly": float(np.corrcoef(held, true_h)[0, 1]),
                         "corr_first_diff_stored_vs_true_hourly": float(np.corrcoef(d1, d2)[0, 1]),
                         "share_zero_first_diff_stored": float(np.mean(np.abs(d1) < 1e-12)),
                         "sum_stored": float(held.sum()), "sum_true_hourly": float(true_h.sum()),
                         "max_stored": float(held.max()), "max_true_hourly": float(true_h.max()),
                         "max_raw_file_value": float(s.max())}
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    a = sys.argv
    raise SystemExit(main(Path(a[1]), Path(a[2]), a[3], a[4] if len(a) > 4 else None))
