"""v14 A1: the loader must hand the model what is in the input file, hour for hour.

The old loader (finding of 2026-12-04) held every series for 3 h: the date serials were not rounded to the second and the
resampler looked up exact stamps. The alignment test could not see it because it encodes the table AFTER loading. These tests
compare the model table with the file read by an INDEPENDENT path (openpyxl + pandas, nothing of calion's reader), for every
series the model uses, in both networks. Unit tests on small synthetic files cover rounding, averaging, the missing-hour rule.

Semantics under test (loader docstring): grid point t = mean of the file values with stamp in [t, t+1h); NaN values do not
count; hours without any value are forward filled (leading gap backward) and counted; negative heat demand is clipped to 0 on
the file's own stamps before averaging.
"""
from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from calion.io import loader as L  # noqa: E402
from calion.io.loader import load_input_excel  # noqa: E402
from calion.utils import xlsx as X  # noqa: E402
from calion.utils.xlsx import excel_number_to_datetime, write_simple_xlsx  # noqa: E402

HEAD = ["Datum", "Day_Ahead_Price €/MWh", "Wärmebedarf MW", "CO2_consumption_based kgCO2/MWh", "WRG1Q MW", "WRG1_T °C"]


def _write(path, stamps, price=None, heat=None, extra=None, headers=None):
    headers = list(headers or HEAD)
    rows = []
    for i, t in enumerate(stamps):
        p = 50.0 + i if price is None else price[i]
        h = 10.0 + (i % 5) if heat is None else heat[i]
        row = [t, p, h, 300.0 + i, 2.0, 50.0]
        if extra is not None:
            row.append(extra[i])
        rows.append(row)
    write_simple_xlsx(str(path), headers, rows)


def _hours(start: str, n: int, step_min: int = 60):
    base = datetime.fromisoformat(start)
    return [base + timedelta(minutes=step_min * i) for i in range(n)]


# ------------------------------------------------------------------ unit tests (synthetic files)

def test_serials_with_float_noise_land_on_whole_hours():
    stored = ["45658", "45658.04166666666", "45658.08333333334", "45658.125", "45658.16666666666", "45658.20833333334", "45658.25"]
    got = [excel_number_to_datetime(float(v)) for v in stored]
    assert got == [datetime(2025, 1, 1, h) for h in range(7)]            # was: only 0, 3, 6 exact


def test_loader_whole_second_rounding_of_datetime_objects():
    assert L._parse_datetime(datetime(2025, 1, 1, 0, 59, 59, 999_990)) == datetime(2025, 1, 1, 1)
    assert L._parse_datetime(datetime(2025, 1, 1, 1, 0, 0, 20)) == datetime(2025, 1, 1, 1)


def test_noisy_serials_do_not_hold_values(tmp_path, monkeypatch):
    orig = X.datetime_to_excel_number
    monkeypatch.setattr(X, "datetime_to_excel_number", lambda v: orig(v) + 2.5e-10 * ((v.hour % 3) - 1))
    f = tmp_path / "noisy.xlsx"
    _write(f, _hours("2025-01-01 00:00", 48), price=[float(i) for i in range(48)])
    t = load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0)
    assert t["strompreis_EUR_MWh"] == [float(i) for i in range(48)]       # every hour its own value


def test_a_15_min_file_is_averaged_per_hour_not_sampled(tmp_path):
    f = tmp_path / "q.xlsx"
    stamps = _hours("2025-01-01 00:00", 8, 15)
    price = [0.0, 4.0, 8.0, 12.0, 100.0, 100.0, 100.0, 200.0]
    _write(f, stamps, price=price)
    t = load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0)
    assert len(t) == 2
    assert t["strompreis_EUR_MWh"] == pytest.approx([6.0, 125.0])         # the mean, not 0.0 / 100.0
    assert t.meta["file_step_s"] == 900.0


def test_nan_values_do_not_count_in_the_hourly_mean(tmp_path):
    f = tmp_path / "n.xlsx"
    _write(f, _hours("2025-01-01 00:00", 8, 15), price=[2.0, None, 4.0, None, None, None, None, None])
    t = load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0, strict_columns=[])
    assert t["strompreis_EUR_MWh"] == pytest.approx([3.0, 3.0])           # 2nd hour has no value: carried forward, counted
    assert t.meta["missing_hours"]["strompreis_EUR_MWh"] == 1


def test_negative_demand_is_clipped_before_averaging(tmp_path):
    f = tmp_path / "c.xlsx"
    _write(f, _hours("2025-01-01 00:00", 4, 15), heat=[-4.0, 4.0, 4.0, 4.0])
    t = load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0)
    assert t["waermebedarf_MWth"] == pytest.approx([3.0])                 # (0+4+4+4)/4, not 2.0


def _gappy(tmp_path, n_missing, *, column="price"):
    stamps = _hours("2025-01-01 00:00", 48)
    drop = set(range(10, 10 + n_missing))
    keep = [t for i, t in enumerate(stamps) if i not in drop]
    f = tmp_path / f"gap{n_missing}.xlsx"
    _write(f, keep)
    return f


def test_up_to_two_missing_hours_are_counted_and_filled(tmp_path):
    f = _gappy(tmp_path, 2)
    t = load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0)
    assert len(t) == 48
    assert t.meta["missing_hours"]["strompreis_EUR_MWh"] == 2
    assert t["strompreis_EUR_MWh"][10] == t["strompreis_EUR_MWh"][9] == 59.0   # carried forward, and now it is reported


def test_more_than_two_missing_hours_in_a_used_series_is_an_error(tmp_path):
    f = _gappy(tmp_path, 3)
    with pytest.raises(RuntimeError, match=r"more than 2 grid hours.*strompreis_EUR_MWh: 3"):
        load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0)


def test_the_limit_can_be_lifted_for_a_diagnostic_load(tmp_path):
    f = _gappy(tmp_path, 5)
    t = load_input_excel(str(f), {"input_xlsx": str(f), "max_missing_hours": 10}, dt_hours=1.0)
    assert t.meta["missing_hours"]["waermebedarf_MWth"] == 5


def test_the_clock_change_hour_is_not_counted(tmp_path):
    base = datetime(2025, 3, 29, 12)
    stamps = [base + timedelta(hours=i) for i in range(48)]
    stamps = [t for t in stamps if t != datetime(2025, 3, 30, 2)]          # 02:00 does not exist on the wall clock
    f = tmp_path / "dst.xlsx"
    _write(f, stamps)
    t = load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0)
    assert len(t) == 48 and t.meta["missing_hours"]["strompreis_EUR_MWh"] == 0
    stamps2 = [t for t in stamps if t != datetime(2025, 3, 30, 5)]         # a different hour IS counted
    f2 = tmp_path / "dst2.xlsx"
    _write(f2, stamps2)
    assert load_input_excel(str(f2), {"input_xlsx": str(f2)}, dt_hours=1.0).meta["missing_hours"]["strompreis_EUR_MWh"] == 1


def test_a_passthrough_column_with_many_gaps_loads_but_a_referenced_one_does_not(tmp_path):
    f = tmp_path / "p.xlsx"
    extra = [1.0 if i % 4 == 0 else None for i in range(48)]               # 75 % of the hours without a value
    _write(f, _hours("2025-01-01 00:00", 48), extra=extra, headers=HEAD + ["Station_X_MW"])
    t = load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0)    # not referenced: loads
    assert t.meta["missing_hours"]["Station_X_MW"] == 36
    with pytest.raises(RuntimeError, match="Station_X_MW"):
        load_input_excel(str(f), {"input_xlsx": str(f)}, dt_hours=1.0, strict_columns=["Station_X_MW"])


def test_the_check_window_limits_what_is_counted(tmp_path):
    f = _gappy(tmp_path, 4)                                                # missing hours 10..13 of 2025-01-01
    site = {"input_xlsx": str(f)}
    late = (datetime(2025, 1, 1, 20), datetime(2025, 1, 2, 23))
    assert load_input_excel(str(f), site, dt_hours=1.0, check_window=late).meta["missing_hours"]["strompreis_EUR_MWh"] == 0
    with pytest.raises(RuntimeError):
        load_input_excel(str(f), site, dt_hours=1.0, check_window=(datetime(2025, 1, 1), datetime(2025, 1, 2, 23)))


def test_workflow_passes_the_columns_and_the_window_of_the_configuration():
    from calion.run.workflow import _check_window, _config_input_columns
    cfg = {"network": {"nodes": {"a": {"consumers": [{"column": "V_1_demand_MWth"}]}}},
           "hp": {"wrg_source_column": "WRG_1 °C", "wrg_capacity_column": "WRG1Q MW"}}
    assert _config_input_columns(cfg) == {"V_1_demand_MWth", "WRG_1 °C", "WRG1Q MW"}
    assert _check_window({"horizon": {"start": "2025-01-01 00:00", "end": "2025-12-31 23:00"}}) == (
        datetime(2025, 1, 1), datetime(2025, 12, 31, 23))
    assert _check_window({"horizon": {"type": "full_year", "year": 2025}}) == (datetime(2025, 1, 1), datetime(2025, 12, 31, 23))
    assert _check_window({}) is None


# ------------------------------------------------------------------ the mandatory file test (real inputs, both networks)

CASES = {
    "SB": (ROOT / "configs/paper_2/Stadtbach_topo.yaml", ROOT / "data/Stadtbach/stadtbach_acron_combined_cleaned.xlsx",
           "Wärmebedarf MW"),
    # v15 (2026-12-11): the MM model table is read from the PREPARED file (scripts/paper_2/mm_prepare_inputs.py); its relation to the old
    # workbook (measured hours bit-identical, every filled hour flagged) is the job of scripts/paper_2/mm_input_filetest.py.
    "MM": (ROOT / "configs/paper_2/Memmingen_P2_base.yaml", ROOT / "inputs_v15/mm/Import_Data_Memmingen_v15.csv",
           "Waermebedarf_MWth"),
}
DEMAND_RE = re.compile(r"^[vV]_?\d+_demand_MWth$|^zone_\d+_demand_MWth$", re.IGNORECASE)


def _columns_of_config(cfg_path: Path) -> list[str]:
    """Series the model uses, read from the YAML text itself (independent of calion's own scan)."""
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    found: set[str] = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("column", "wrg_source_column", "wrg_capacity_column") and isinstance(v, str):
                    found.add(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(cfg)
    return sorted(found)


def _reference(path: Path, wanted: list[str], demand_like) -> pd.DataFrame:
    """Hourly reference from the file with openpyxl + pandas only."""
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path, usecols=lambda c: c == "Datum" or c in wanted)
        df.index = pd.to_datetime(df.pop("Datum")).round("s")
        df = df.apply(pd.to_numeric, errors="coerce").sort_index()
        df = df[~df.index.duplicated(keep="first")]
        for c in df.columns:
            if demand_like(c):
                df[c] = df[c].clip(lower=0.0)
        return df.resample("1h").mean().ffill().bfill()
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True)
    header = [str(h) if h is not None else f"_{i}" for i, h in enumerate(next(it))]
    idx = {n: header.index(n) for n in wanted if n in header}
    di = header.index("Datum")
    stamps, cols = [], {n: [] for n in idx}
    for row in it:
        d = row[di] if len(row) > di else None
        if not isinstance(d, datetime):
            continue
        stamps.append(d)
        for n, i in idx.items():
            cols[n].append(row[i] if len(row) > i else None)
    df = pd.DataFrame(cols, index=pd.to_datetime(stamps).round("s")).apply(pd.to_numeric, errors="coerce")
    df = df.sort_index()
    df = df[~df.index.duplicated(keep="first")]
    for c in df.columns:
        if demand_like(c):
            df[c] = df[c].clip(lower=0.0)
    return df.resample("1h").mean().ffill().bfill()


@pytest.mark.parametrize("net", ["SB", "MM"])
def test_model_table_equals_the_file_hour_by_hour(net):
    from calion.run.workflow import _build_workflow_inputs
    cfg_path, data_path, heat_header = CASES[net]
    # v15: the prepared MM file has no consumer gap left, so the STRICT default limit applies to both networks (before v15 the MM
    # workbook was loaded with the limit lifted: consumer columns with thousands of empty hours, A6).
    inp = _build_workflow_inputs([str(cfg_path)], overrides=None)
    table = inp.table
    used = _columns_of_config(cfg_path)
    base = ["outdoor_temp_C", "strompreis_EUR_MWh", "grid_co2_kg_MWh", heat_header]
    wrg = [c for c in used if c.replace(" ", "").upper().startswith(("WRG1Q", "WRG_1"))]
    wanted = sorted(set(base + used + wrg))
    ref = _reference(data_path, wanted, lambda c: c == heat_header or bool(DEMAND_RE.match(c)))
    ref = ref.reindex(pd.DatetimeIndex(table.index))
    assert not ref.isna().all(axis=None) and len(ref) == len(table) == 8760

    compared = 0
    for name in wanted:
        key = "waermebedarf_MWth" if name == heat_header else name
        if key not in table.data:
            assert name not in ref.columns or ref[name].isna().all(), f"{net}: series {name} missing in the model table"
            continue
        m = np.asarray(table.data[key], dtype=float)
        f = ref[name].to_numpy(float)
        assert np.allclose(m, f, rtol=1e-9, atol=1e-9, equal_nan=False), (
            f"{net} {name}: {int((~np.isclose(m, f, rtol=1e-9, atol=1e-9)).sum())} of {len(m)} hours differ from the file, "
            f"max |diff| {np.nanmax(np.abs(m - f)):.6g}")
        compared += 1
    # the derived WRG columns of the table (capacity, temperature in K) against the same file columns
    wq = next((c for c in wrg if c.replace(" ", "").upper().startswith("WRG1Q")), None)
    wt = next((c for c in wrg if c.replace(" ", "").upper().startswith("WRG_1")), None)
    if wq and "WRG1_Q_cap" in table.data:
        assert np.allclose(table.data["WRG1_Q_cap"], ref[wq].to_numpy(float), rtol=1e-9, atol=1e-9)
        compared += 1
    if wt and "WRG1_T_K" in table.data:
        assert np.allclose(table.data["WRG1_T_K"], ref[wt].to_numpy(float) + 273.15, rtol=1e-9, atol=1e-9)
        compared += 1
    assert compared >= 8, f"{net}: only {compared} series compared"
    # and the 3 h hold is really gone: the price is not constant per 3 h block
    p = np.asarray(table.data["strompreis_EUR_MWh"], float)[:8760].reshape(-1, 3)
    assert float(np.mean(np.all(np.isclose(p, p[:, :1]), axis=1))) < 0.5


def test_memmingen_old_workbook_is_still_refused_and_the_prepared_file_is_accepted_by_default():
    """A6 / v15: V_22 94 %, V_15 50 % ... were empty in the old workbook -- the strict loader still refuses it (it is not loosened);
    the prepared file (mm_prepare_inputs.py: regression / profile, every filled hour flagged) loads with the default limit."""
    from calion.run.workflow import _build_workflow_inputs
    old = ROOT / "data/Import_Data_Memmingen_epronet_cleaned.xlsx"
    if old.exists():
        with pytest.raises(RuntimeError, match=r"V_22_demand_MWth"):
            _build_workflow_inputs([str(CASES["MM"][0])], overrides={"site": {"input_xlsx": str(old)}})
    inp = _build_workflow_inputs([str(CASES["MM"][0])])
    assert len(inp.table) == 8760
