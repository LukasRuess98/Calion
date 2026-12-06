"""Teil 0 (v14), READ ONLY: constant 3 h blocks in the stored hourly results of the Paper 1 runs (no solver, nothing written to the Paper 1 tree).

usage: python scripts/paper_2/v14_paper1_stored.py <paper1_worktree> [glob ...]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

COLS = ("Q_demand_total_MW", "lambda_buy_eur_MWh", "ef_grid_kg_MWh", "T_outdoor_C", "outdoor_temp_C")


def blocks_constant(a: np.ndarray) -> float:
    b = a[: len(a) // 3 * 3].reshape(-1, 3)
    return float(np.all(np.isclose(b, b[:, :1], rtol=0, atol=1e-9), axis=1).mean())


def one(path: Path) -> dict:
    head = pd.read_csv(path, nrows=0).columns
    use = [c for c in COLS if c in head]
    d = pd.read_csv(path, usecols=use)
    out = {"n": len(d)}
    for c in use:
        a = d[c].to_numpy(float)
        out[c] = (blocks_constant(a), float(np.nanmax(a)), float(np.nansum(a)))
    return out


def main(root: Path, patterns: list[str]) -> int:
    files: list[Path] = []
    for pat in patterns:
        files += sorted(root.glob(pat))
    for f in files:
        try:
            r = one(f)
        except Exception as e:  # noqa: BLE001
            print(f"{f.relative_to(root)}\tERR {e}")
            continue
        print(f"{f.relative_to(root)}\tn={r.pop('n')}\t" + "\t".join(f"{k}: blocks {100*v[0]:.1f}% max {v[1]:.2f} sum {v[2]:.1f}" for k, v in r.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]), sys.argv[2:] or ["output/paper_runs/L*/dispatch_hourly.csv"]))
