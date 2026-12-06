"""Teil 0 (v14), READ ONLY, no solver, nothing written into the Paper 1 tree.

Loads a Paper 1 config with the Paper 1 code (the checkout given as argument; ``_build_workflow_inputs`` exactly as the run would, but no
solve) and compares the model table hour by hour with the input file read by an independent path (openpyxl, 15 min -> hourly means).
Also compares the weather / waste heat series of the Memmingen file with the Stadtbach file and reports the gaps of the consumer columns.

usage: python scripts/paper_2/v14_paper1_load.py <paper1_checkout> <config relative to checkout> <out.json> [<stadtbach xlsx>]
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np

HOURS = 8760


def blocks_constant(a: np.ndarray) -> float:
    b = a[: len(a) // 3 * 3].reshape(-1, 3)
    return float(np.all(np.isclose(b, b[:, :1], rtol=0, atol=1e-9), axis=1).mean())


def day_spread(price: np.ndarray) -> float:
    d = np.sort(price[:HOURS].reshape(365, 24), axis=1)
    return float((d[:, -1] - d[:, 0]).mean())


def file_columns(path: Path, want) -> tuple["object", dict]:
    """Columns of the input file (openpyxl, which rounds the serials) for 2025 as a DataFrame on the file's own stamps, plus the
    share of missing values per column BEFORE any filling and the file's time step in hours."""
    import openpyxl
    import pandas as pd

    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True)
    header = [str(h) if h is not None else f"_{i}" for i, h in enumerate(next(it))]
    names = [h for h in header if want(h)]
    idx = [header.index(n) for n in names]
    di = header.index("Datum")
    stamps, cols = [], {n: [] for n in names}
    for row in it:
        d = row[di] if len(row) > di else None
        if not isinstance(d, datetime):
            continue
        stamps.append(d)
        for n, i in zip(names, idx):
            cols[n].append(row[i] if len(row) > i else None)
    df = pd.DataFrame(cols, index=pd.to_datetime(stamps).round("s")).apply(pd.to_numeric, errors="coerce")
    df = df[df.index.year == 2025]
    df = df[~df.index.duplicated()].sort_index()
    gaps = {c: float(df[c].isna().mean()) for c in df.columns}
    step_h = float(df.index.to_series().diff().dt.total_seconds().median()) / 3600.0
    return df, {"gaps": gaps, "step_h": step_h, "rows_2025": int(len(df))}


def hourly(df):
    return df.ffill().bfill().resample("1h").mean().ffill().iloc[:HOURS]


def main(root: Path, cfg_rel: str, out: Path, sb_file: Path | None) -> int:
    root = root.resolve()
    out = out.resolve()
    sb_file = sb_file.resolve() if sb_file is not None else None   # before the chdir below
    sys.path.insert(0, str(root))                       # the Paper 1 code, nothing else
    os.chdir(tempfile.gettempdir())                     # cwd outside both trees
    sys.dont_write_bytecode = True
    import calion  # noqa: E402
    from calion.run.workflow import _build_workflow_inputs  # noqa: E402
    assert Path(calion.__file__).resolve().is_relative_to(root), calion.__file__

    inp = _build_workflow_inputs([str(root / cfg_rel)])
    table = inp.table
    keys = sorted(table.data)
    cfg_site = inp.cfg.get("site", {})
    src = root / cfg_site["input_xlsx"]
    n_model = len(table)

    res: dict = {"checkout": str(root), "config": cfg_rel, "input_file": str(src), "calion_file": str(Path(calion.__file__)),
                 "model_steps": n_model, "dt_h": inp.dt_h, "table_keys_head": keys[:12], "n_keys": len(keys)}

    def want(h: str) -> bool:
        return h in keys or h in ("Waermebedarf_MWth", "WRG_1 °C", "WRG1Q MW", "outdoor_temp_C")

    df, meta = file_columns(src, want)
    ref = hourly(df)
    res["file"] = meta
    pairs = {}
    for name in ref.columns:
        key = "waermebedarf_MWth" if name == "Waermebedarf_MWth" else name
        if key in table.data:
            pairs[name] = key
        elif name == "WRG1Q MW" and "WRG1_Q_cap" in table.data:
            pairs[name] = "WRG1_Q_cap"
    series = {}
    for name, key in pairs.items():
        m = np.asarray(table.data[key][:HOURS], float)
        f = ref[name].to_numpy(float)[: len(m)]
        series[name] = {"model_key": key, "file_sum": float(np.nansum(f)), "model_sum": float(np.nansum(m)), "file_max": float(np.nanmax(f)),
                        "model_max": float(np.nanmax(m)), "mad": float(np.nanmean(np.abs(f - m))),
                        "differs": float(np.mean(np.abs(f - m) > 1e-6)), "model_blocks": blocks_constant(m), "file_blocks": blocks_constant(f)}
        if name == "strompreis_EUR_MWh":
            series[name]["spread_file"], series[name]["spread_model"] = day_spread(f), day_spread(m)
    res["series"] = series
    # every table column: share of constant 3 h blocks
    res["blocks_all"] = {k: blocks_constant(np.asarray(table.data[k][:HOURS], float)) for k in keys
                         if len(table.data[k]) >= HOURS and not isinstance(table.data[k][0], str)}
    # node consumer columns: gaps in the file
    dem = {c: g for c, g in meta["gaps"].items() if c.endswith("_demand_MWth")}
    res["demand_gaps_ge5pct"] = {k: v for k, v in sorted(dem.items(), key=lambda kv: -kv[1]) if v >= 0.05}

    if sb_file is not None and sb_file.exists():
        sdf, smeta = file_columns(sb_file, lambda h: h in ("outdoor_temp_C",) or h.replace(" ", "").startswith(("WRG1Q", "WRG_1")))
        sref = hourly(sdf)
        eq = {}
        for mm, sbn in (("outdoor_temp_C", "outdoor_temp_C"), ("WRG1Q MW", next((c for c in sref.columns if c.replace(" ", "").startswith("WRG1Q")), None)),
                        ("WRG_1 °C", next((c for c in sref.columns if c.startswith("WRG_1")), None))):
            if mm in ref.columns and sbn in sref.columns:
                a, b = ref[mm].to_numpy(float), sref[sbn].to_numpy(float)
                n = min(len(a), len(b))
                eq[mm] = {"identical_hours_share": float(np.mean(np.abs(a[:n] - b[:n]) < 0.01)), "mean_mm": float(np.nanmean(a)),
                          "mean_sb": float(np.nanmean(b))}
        res["same_as_stadtbach"] = eq
        res["stadtbach_file"] = str(sb_file)
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("series", "blocks_all")}, indent=1, ensure_ascii=False))
    for k, v in series.items():
        print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})
    return 0


if __name__ == "__main__":
    a = sys.argv
    raise SystemExit(main(Path(a[1]), a[2], Path(a[3]), Path(a[4]) if len(a) > 4 else None))
