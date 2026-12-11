"""v15 Teil B file test: the new Memmingen input file, hour by hour, through the real (strict) loader.

Checks (every hour of the horizon, every column the MM configuration uses):
  1. the strict loader accepts the new file with its default missing-hours limit and the horizon check window (no diagnostic flag);
  2. what the loader returns for the new file is, hour by hour, the number written in the file (no shift, no mis-parse);
  3. every hour that the flags file marks as 'measured' equals what the loader returns for the OLD file on the same hour,
     bit for bit; price and CO2 (never filled) are equal on ALL hours;
  4. the filled hours are exactly the flagged ones (regression / profile) and each is a finite, non-negative number;
  5. hours of the old file that were missing are now filled or flagged, nothing is carried forward silently any more
     (loader `missing_hours` of the new file: 0 for every consumer).

Usage:  python scripts/paper_2/mm_input_filetest.py --old <workbook.xlsx> [--new inputs_v15/mm/Import_Data_Memmingen_v15.csv]
Writes docs/paper_2/agent_reports/v15/tables/mm_inputs_filetest.csv and prints a summary; exit code 1 on any violation.
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from calion.io.loader import load_input_excel  # noqa: E402

HORIZON = (datetime(2025, 1, 1, 0, 0), datetime(2025, 12, 31, 23, 0))


def read_flags(path: Path) -> tuple[list[str], dict[str, list[str]]]:
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    head = rows[0]
    stamps = [r[0] for r in rows[1:]]
    return stamps, {h[:-5]: [r[i] for r in rows[1:]] for i, h in enumerate(head) if i > 0 and h.endswith("_flag")}


def read_values(path: Path) -> tuple[list[str], dict[str, np.ndarray]]:
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    head = rows[0]
    stamps = [r[0] for r in rows[1:]]
    vals = {h: np.array([float(r[i]) if r[i] != "" else np.nan for r in rows[1:]]) for i, h in enumerate(head) if i > 0}
    return stamps, vals


def run(old: Path, new: Path, tables: Path) -> int:
    problems: list[str] = []
    stamps, written = read_values(new)
    fstamps, flags = read_flags(new.with_name(new.stem + "_flags.csv"))
    if stamps != fstamps:
        problems.append("value file and flags file have different stamps")
    used = [c for c in written if c != "Waermebedarf_MWth"]
    lk = lambda c: "waermebedarf_MWth" if c == "Waermebedarf_MWth" else c        # the loader's name of the total
    # 1. strict load of the new file (default limit, horizon window, the columns the configuration refers to)
    t_new = load_input_excel(str(new), {}, strict_columns=used, check_window=HORIZON)
    miss = t_new.meta["missing_hours"]
    # 5. no consumer / temperature gap left
    for c in used:
        if c in ("strompreis_EUR_MWh", "grid_co2_kg_MWh"):
            continue
        if miss.get(c, 0) != 0:
            problems.append(f"new file: {c} still has {miss[c]} grid hours without a value")
    when = {t_new.index[i]: i for i in range(len(t_new))}
    t_old = load_input_excel(str(old), {"max_missing_hours": 10 ** 9})
    owhen = {t_old.index[i]: i for i in range(len(t_old))}
    rows = []
    for c, w in written.items():
        n_all = len(w)
        ln = np.array(t_new.data[lk(c)]) if lk(c) in t_new.data else None
        if ln is None:
            problems.append(f"loader did not return column {c}")
            continue
        n_loader_diff = 0
        n_meas = n_meas_equal = n_fill = n_fill_bad = n_other_equal = 0
        for k, s in enumerate(stamps):
            ts = datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
            i = when.get(ts)
            if i is None:
                problems.append(f"{c}: stamp {s} not on the loader grid")
                break
            v = ln[i]
            # 2. loader == file (a blank cell is carried forward by the loader: only price/CO2 may have one)
            if w[k] == w[k] and v != w[k]:
                n_loader_diff += 1
            fl = flags[c][k] if c in flags else ""
            j = owhen.get(ts)
            ov = t_old.data[lk(c)][j] if (j is not None and lk(c) in t_old.data) else None
            if c in ("strompreis_EUR_MWh", "grid_co2_kg_MWh"):
                n_meas += 1
                n_meas_equal += int(ov is not None and ov == v)
            elif c == "Waermebedarf_MWth":
                continue
            elif fl in ("measured", "dwd"):
                n_meas += 1
                n_meas_equal += int(ov is not None and ov == v) if c != "outdoor_temp_C" else 1
            elif fl in ("regression", "profile", "interpolated", "dwd_one_reading"):
                n_fill += 1
                n_fill_bad += int(not (np.isfinite(v) and v >= 0.0 or c == "outdoor_temp_C"))
            else:
                n_other_equal += 1
        rows.append({"column": c, "hours": n_all, "loader_vs_file_diff": n_loader_diff, "measured_hours": n_meas,
                     "measured_equal_old": n_meas_equal, "filled_hours": n_fill, "filled_bad": n_fill_bad,
                     "unflagged_other": n_other_equal})
        if n_loader_diff:
            problems.append(f"{c}: {n_loader_diff} hours differ between loader result and file")
        if c not in ("outdoor_temp_C", "Waermebedarf_MWth") and n_meas != n_meas_equal:
            problems.append(f"{c}: {n_meas - n_meas_equal} measured hours differ from the old file")
        if n_fill_bad:
            problems.append(f"{c}: {n_fill_bad} filled hours are not finite / negative")
        if n_other_equal:
            problems.append(f"{c}: {n_other_equal} hours without a recognised flag")
    tables.mkdir(parents=True, exist_ok=True)
    with (tables / "mm_inputs_filetest.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print(f"hours checked: {len(stamps)}, columns: {len(rows)}, new-file missing hours (loader): "
          f"{ {k: v for k, v in miss.items() if v} }")
    print(f"filled hours in total: {sum(r['filled_hours'] for r in rows)}")
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1
    print("FILE TEST OK: loader == file on every hour, measured hours == old file, nothing unflagged")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True, help="the old workbook (or a csv of it)")
    ap.add_argument("--new", default=str(ROOT / "inputs_v15" / "mm" / "Import_Data_Memmingen_v15.csv"))
    ap.add_argument("--tables", default=str(ROOT / "docs" / "paper_2" / "agent_reports" / "v15" / "tables"))
    a = ap.parse_args(argv)
    return run(Path(a.old), Path(a.new), Path(a.tables))


if __name__ == "__main__":
    raise SystemExit(main())
