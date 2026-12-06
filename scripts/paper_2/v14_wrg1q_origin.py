"""v14 read-only check: origin and unit of the heat-pump source series WRG1Q_MW (author order 2026-12-06).

Reads (nothing is written except the two result files):
  data/Stadtbach/2025_04_14_Import_Data_stadtbach.xlsx          raw import file, 15-min, columns 'WRG1Q MW' and 'WRG_1 C'
  data/Stadtbach/stadtbach_acron_combined_cleaned.xlsx          the model input file (hourly)
  data/Stadtbach/20241028_Daten Abwaerme MAN 2023 ... .xlsx     MAN waste-heat cadastre (2023)
  scripts/preprocess/merge_acron_sb.py                          the aggregation 15 min -> hourly (text only)

Output: docs/paper_2/agent_reports/v14/tables/wrg1q_herkunft.json  (numbers; the .md is written by hand from them)

usage: python scripts/paper_2/v14_wrg1q_origin.py [--cache DIR]     (--cache keeps the 3.5 min read of the 96 MB file as a pickle)
"""
from __future__ import annotations

import argparse
import json
import re
import warnings
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "Stadtbach" / "2025_04_14_Import_Data_stadtbach.xlsx"
MODEL = ROOT / "data" / "Stadtbach" / "stadtbach_acron_combined_cleaned.xlsx"
CAD = next((ROOT / "data" / "Stadtbach").glob("20241028_Daten Abw*MAN 2023*.xlsx"))
OUT = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "tables" / "wrg1q_herkunft.json"


def read_raw(cache: Path | None) -> pd.DataFrame:
    if cache and (cache / "raw_wrg.pkl").exists():
        return pd.read_pickle(cache / "raw_wrg.pkl")
    ws = openpyxl.load_workbook(RAW, read_only=True, data_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True)
    hdr = next(it)
    ix = {"Datum": hdr.index("Datum"), "T": next(i for i, h in enumerate(hdr) if str(h).startswith("WRG_1")), "Q": hdr.index("WRG1Q MW")}
    df = pd.DataFrame([[r[ix["Datum"]], r[ix["T"]], r[ix["Q"]]] for r in it], columns=["Datum", "T", "Q"])
    df["Datum"] = pd.to_datetime(df["Datum"], errors="coerce")
    df = df.dropna(subset=["Datum"]).drop_duplicates("Datum").set_index("Datum").astype(float)
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
        df.to_pickle(cache / "raw_wrg.pkl")
    return df


def model_table() -> pd.DataFrame:
    ws = openpyxl.load_workbook(MODEL, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True))
    return pd.DataFrame(rows[1:], columns=rows[0]).set_index("Datum")


def cadastre() -> list[dict]:
    ws = openpyxl.load_workbook(CAD, read_only=True, data_only=True).worksheets[0]
    out = []
    for r in list(ws.iter_rows(values_only=True))[1:10]:
        out.append({"source": re.sub(r"[^\x20-\x7e]", "?", str(r[2]))[:60], "GWh_a": float(r[3]) / 1e6, "max_MW": float(r[4]) / 1e3,
                    "T_C": float(r[5]), "weekend_absent": bool(r[8]), "h_per_day": r[11]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path)
    a = ap.parse_args()
    raw = read_raw(a.cache)
    q, t = raw["Q"], raw["T"]
    m = model_table()
    mq = m["WRG1Q_MW"].astype(float)
    y = q[(q.index >= "2025-01-01") & (q.index < "2026-01-01")]
    h = q.resample("h").mean().reindex(mq.index).ffill().bfill()
    ht = t.resample("h").mean().reindex(mq.index).ffill().bfill()
    mq.index = pd.to_datetime(mq.index)
    dm = mq.resample("D").mean()
    wd = dm.groupby(dm.index.weekday).median()
    cad = cadastre()
    need = 8 * (1 - 1 / 3.26)                      # source heat of an 8 MW HP at the 2025 mean SB-HK0 COP
    sens = {}
    for name, f in (("as_is_MW", 1.0), ("x4", 4.0), ("div4", 0.25)):
        s = mq * f
        sens[name] = {"mean_MW": float(s.mean()), "GWh_a": float(s.sum() / 1e3), "hours_below_need": int((s < need).sum()),
                      "share_below_need_pct": float(100 * (s < need).mean()),
                      "HP8_source_limited_GWh_th": float((np.minimum(s / (1 - 1 / 3.26), 8)).sum() / 1e3)}
    res = {
        "raw_file": str(RAW.relative_to(ROOT)), "raw_columns": ["WRG_1 °C", "WRG1Q MW"], "raw_step_min": 15,
        "raw_range": [str(q.index.min()), str(q.index.max())], "raw_stamps": int(len(q)),
        "n_quarter_hours_2025": int(y.notna().sum()), "missing_quarter_hours_2025": int(35040 - y.notna().sum()),
        "aggregation": "scripts/preprocess/merge_acron_sb.py::_read_ancillary: df.resample('h').mean() (mean, not sum), then ffill/bfill",
        "identity_model_vs_hourly_mean_of_raw_max_abs_diff_MW": float((h - mq.set_axis(h.index)).abs().max()),
        "identity_T_max_abs_diff_C": float((ht - m["WRG_1_Celsius"].astype(float).set_axis(ht.index)).abs().max()),
        "hourly_model": {"n": int(len(mq)), "mean_MW": float(mq.mean()), "max_MW": float(mq.max()), "min_MW": float(mq.min()),
                         "sum_MWh": float(mq.sum()), "full_load_hours_energy_over_max": float(mq.sum() / mq.max()),
                         "T_mean_C": float(m["WRG_1_Celsius"].astype(float).mean()), "T_min_C": float(m["WRG_1_Celsius"].astype(float).min()),
                         "T_max_C": float(m["WRG_1_Celsius"].astype(float).max())},
        "raw_15min_2025": {"mean_MW": float(y.mean()), "max_MW": float(y.max()), "mean_x8760_MWh": float(y.mean() * 8760),
                           "sum_x0.25_MWh": float(y.sum() * 0.25), "full_load_hours_energy_over_15min_max": float(y.mean() * 8760 / y.max())},
        "share_hours_with_four_equal_quarter_hours": float((y.groupby(y.index.floor("h")).nunique() == 1).mean()),
        "profile": {"weekday_median_MW_mon0": [round(float(x), 2) for x in wd.tolist()], "days_below_2MW": int((dm < 2).sum()),
                    "block_23jul_31aug_mean_MW": float(dm["2025-07-23":"2025-08-31"].mean()),
                    "weekend_equals_weekday": bool(abs(wd[5] - wd[3]) < 1.0 and abs(wd[6] - wd[3]) < 1.0),
                    "monthly_mean_MW": [round(float(x), 2) for x in mq.groupby(mq.index.month).mean().tolist()]},
        "cadastre_2023": cad, "cadastre_total_GWh_a": float(sum(c["GWh_a"] for c in cad)),
        "cadastre_streams_near_40C": [c for c in cad if 30 <= c["T_C"] <= 50],
        "unit_sensitivity_8MW_HP": sens, "source_heat_needed_8MW_HP_MW": need,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("identity_model_vs_hourly_mean_of_raw_max_abs_diff_MW", "hourly_model", "raw_15min_2025", "cadastre_total_GWh_a")}, indent=1))
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
