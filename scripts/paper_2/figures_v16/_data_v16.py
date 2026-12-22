"""v16 figure set: shared data access (NO SOLVER, reads result files only).

Rules implemented here (order v16_Abbildungen.md):
  R1  numbers are read from files, never typed in. Allowed sources: agent_reports/v14/runs_v14.csv, v14/tables/*.csv, v15/tables/*.csv and the
      hourly files of the v14/v15 runs.  Column ``TES_direct_share`` is never read.
  R2  only runs whose point_status is ``ok`` or ``imprecise`` (and balance_status ``ok``); anything else aborts the script.
  R4  anonymisation helpers (pseudonyms, forbidden-term scan).
  R9  ``FigData`` collects every plotted value with its source and writes ``figure_data_F<n>.csv``.
"""
from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
REPORTS = ROOT / "docs" / "paper_2" / "agent_reports"
V14_TABLES = REPORTS / "v14" / "tables"
V15_TABLES = REPORTS / "v15" / "tables"
V16_TABLES = REPORTS / "v16" / "tables"
RUNS_CSV = REPORTS / "v14" / "runs_v14.csv"
FIG_OUT = ROOT / "results" / "paper2_figures" / "v16"

OK_STATUS = ("ok", "imprecise")
FEED_PIPES = ("ava_to_ost", "bmhkw_to_ost", "gtost_to_ost")       # repo pipe ids of the three feeder lines
FEED_NAME = {"ava_to_ost": "WI", "bmhkw_to_ost": "BCHP", "gtost_to_ost": "GT"}   # pseudonyms (R4)
SAT = 0.99                                                        # >= 99 % of the mass-flow limit (same rule as v13/v14 evaluation)

# --- anonymisation (R4): terms that must never appear in a figure file, its metadata or its path -------------------------------------
FORBIDDEN = ("stadtbach", "memmingen", "augsburg", "lechhausen", "man", "ava", "hkw", "bmhkw", "gt-ost", "gtost", "e-con", "j_",
             "lukas", "lkr", "users")
# whole-word scan; "man" and "ava" must not be flagged inside ordinary words ("manual", "available" ...)
_WORD = {"man", "ava", "hkw"}


def forbidden_hits(text: str) -> list[str]:
    low = text.lower()
    hits = []
    for t in FORBIDDEN:
        if t in _WORD:
            if re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", low):
                hits.append(t)
        elif t == "users":
            if re.search(r"[\\/]users[\\/]", low):
                hits.append(t)
        elif t == "j_":
            if re.search(r"(?<![a-z0-9])j_[a-z0-9]", low):
                hits.append(t)
        elif t in low:
            hits.append(t)
    return hits


# repo column names that carry plant names are written to figure_data under the pseudonym (the checker maps them back)
ALIAS = {"ava": "WI", "bmhkw": "BCHP", "gtost": "GT"}


def alias(text: str) -> str:
    for k, v in ALIAS.items():
        text = re.sub(k, v, text, flags=re.I)
    return text


# --- run table (R2) ----------------------------------------------------------------------------------------------------------------
def load_runs() -> pd.DataFrame:
    d = pd.read_csv(RUNS_CSV)
    bad = d[~d["point_status"].isin(OK_STATUS) | (d["balance_status"] != "ok")]
    if len(bad):
        raise SystemExit(f"R2 violated, runs with other status: {bad['scenario_id'].tolist()}")
    return d.set_index("scenario_id")


def round_out(lo: float, hi: float, nd: int = 2) -> tuple[float, float]:
    """v16.1 rule 3: every stated value is rounded OUTWARD (lower bound down, upper bound up), so the printed interval always contains the certified one."""
    f = 10 ** nd
    return math.floor(lo * f + 1e-9) / f, math.ceil(hi * f - 1e-9) / f


def iv_diff(a_lo, a_hi, b_lo, b_hi):
    """Interval of A - B for two independent certified intervals: [a_lo - b_hi, a_hi - b_lo]."""
    return a_lo - b_hi, a_hi - b_lo


def verdict(lo: float, hi: float) -> str:
    """'resolved' if 0 is outside [lo, hi] (R3), else 'not resolved'."""
    return "resolved" if (lo > 0 or hi < 0) else "not resolved"


# --- hourly files ------------------------------------------------------------------------------------------------------------------
def run_dir(rid: str, runs: pd.DataFrame) -> Path:
    return ROOT / runs.loc[rid, "source_dir"] / "year" / rid


def hourly(rid: str, runs: pd.DataFrame) -> pd.DataFrame:
    return pd.read_csv(run_dir(rid, runs) / "dispatch_hourly.csv", parse_dates=["timestamp"])


def feeder_saturation(rid: str, runs: pd.DataFrame) -> pd.DataFrame:
    """hours x feeder (WI, BCHP, GT) booleans: |mass flow| >= 99 % of the line's limit; plus column 'any'."""
    d = run_dir(rid, runs)
    pipes = pd.read_csv(d / "pipes.csv").set_index("pipe_id")
    st = pd.read_parquet(d / "pipe_state_hourly.parquet")
    st["row"] = st.groupby("pipe_id").cumcount()
    m = st.pivot(index="row", columns="pipe_id", values="m_dot_kg_s")
    out = pd.DataFrame({FEED_NAME[p]: (m[p].abs() >= SAT * pipes.loc[p, "m_dot_max_kg_s"]) for p in FEED_PIPES})
    out["any"] = out.any(axis=1)
    return out


# --- figure data (R9) --------------------------------------------------------------------------------------------------------------
@dataclass
class FigData:
    fig: str
    rows: list[dict] = field(default_factory=list)

    def add(self, panel: str, series: str, x: str, lo: float | None = None, hi: float | None = None, value: float | None = None,
            unit: str = "", verdict_: str = "", source_file: str = "", source_sel: str = "", source_col: str = "", note: str = "", nd: int | None = None) -> None:
        """nd: decimals of the printed value; lo / hi are then rounded outward (v16.1 rule 3) and the exact certified values go to lo_exact / hi_exact."""
        lo_x, hi_x = lo, hi
        if nd is not None and lo is not None and hi is not None:
            lo, hi = round_out(lo, hi, nd)
        self.rows.append(dict(panel=panel, series=series, x=x, lo=lo, hi=hi, lo_exact=lo_x, hi_exact=hi_x, value=value, unit=unit, verdict=verdict_,
                              source_file=source_file, source_selector=alias(source_sel), source_column=alias(source_col), note=note))

    def write(self, out_dir: Path = FIG_OUT) -> Path:
        out_dir.mkdir(parents=True, exist_ok=True)
        p = out_dir / f"figure_data_{self.fig}.csv"
        cols = ["panel", "series", "x", "lo", "hi", "lo_exact", "hi_exact", "value", "unit", "verdict", "source_file", "source_selector", "source_column", "note"]
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for r in self.rows:
                w.writerow(r)
        return p


def write_md_table(path: Path, header: list[str], rows: list[list], title: str = "", note: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    L = []
    if title:
        L += [f"# {title}", ""]
    if note:
        L += [note, ""]
    L.append("| " + " | ".join(header) + " |")
    L.append("|" + "|".join("---" for _ in header) + "|")
    for r in rows:
        L.append("| " + " | ".join("" if v is None else str(v) for v in r) + " |")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
