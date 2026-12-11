"""v15 Teil B (no solver): the Memmingen input preparation. Synthetic source with a known structure: the regression must recover it,
the profile must recover a shared shape exactly, every filled hour must carry a flag, measured hours must stay bit-identical, the
clock-change hour must not be written, and the written file must go through the STRICT loader (default limit) hour by hour."""
from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
sys.path.insert(0, str(ROOT))
import mm_prepare_inputs as mp  # noqa: E402
from calion.io.loader import load_input_excel  # noqa: E402

SPAN = (datetime(2025, 1, 6, 0, 0), datetime(2025, 4, 13, 23, 45))      # 14 weeks, contains the 2025-03-30 clock change
HORIZON = (datetime(2025, 1, 13, 0, 0), datetime(2025, 4, 6, 23, 0))
SHAPE_HOURS = 168


def _weekly(f_hour):
    return np.array([1.0 + 0.6 * np.sin(2 * np.pi * (k % 24) / 24 - 1.0) + (0.3 if (k // 24) < 5 else -0.2) for k in range(f_hour)])


F_WEEK = np.maximum(_weekly(SHAPE_HOURS), 0.1)
F_WEEK = F_WEEK / F_WEEK.mean()


def _temp(local: pd.DatetimeIndex) -> np.ndarray:
    day = (local - local[0]).total_seconds().to_numpy() / 86400.0
    return 6.0 + 7.0 * np.sin(2 * np.pi * day / 31.0) + 3.0 * np.sin(2 * np.pi * (local.hour.to_numpy() - 14) / 24.0)


def _dwd_utc() -> pd.Series:
    utc = pd.date_range("2025-01-05 00:00", "2025-04-14 23:00", freq="1h")
    loc = utc.tz_localize("UTC").tz_convert("Europe/Berlin").tz_localize(None)
    return pd.Series(_temp(loc), index=utc)


def _source(gaps: dict[str, list[tuple[str, str]]] | None = None, hole: str | None = None) -> pd.DataFrame:
    """15 min naive local stamps (the 02:00 hour of the clock change does not exist); demands follow the known structure."""
    stamps = pd.date_range(SPAN[0], SPAN[1], freq="15min")
    stamps = stamps[~((stamps >= pd.Timestamp("2025-03-30 02:00")) & (stamps < pd.Timestamp("2025-03-30 03:00")))]
    hourly = stamps.floor("1h")
    uh = pd.DatetimeIndex(sorted(set(hourly)))
    th, _ = mp.dwd_hourly_local(_dwd_utc(), [x.to_pydatetime() for x in uh])        # the series the script itself will use
    t = pd.Series(th, index=uh).reindex(hourly).to_numpy()
    hg = np.maximum(0.0, mp.T_HG - t)
    how = (stamps.dayofweek.to_numpy() * 24 + stamps.hour.to_numpy())
    f = F_WEEK[how]
    df = pd.DataFrame({"Datum": stamps})
    df["strompreis_EUR_MWh"] = 50.0 + 10.0 * np.sin(np.arange(len(stamps)) / 50.0)
    df["grid_co2_kg_MWh"] = 300.0 + np.arange(len(stamps)) * 0.001
    df["outdoor_temp_C"] = t + 1.0                                         # "old" column, must be replaced
    df["V_1_demand_MWth"] = (0.2 + 0.04 * hg) * f                          # multiplicative structure, regression target
    df["V_2_demand_MWth"] = 0.5 * (0.2 + 0.04 * hg) * f                    # complete, same shape
    df["V_3_demand_MWth"] = 1.5 * (0.2 + 0.04 * hg) * f
    df["V_4_demand_MWth"] = 0.3 * (0.2 + 0.04 * hg) * f
    df["V_5_demand_MWth"] = 0.8 * (0.2 + 0.04 * hg) * f                    # profile target (> 30 % missing)
    for c, spans in (gaps or {}).items():
        for a, b in spans:
            df.loc[(df["Datum"] >= pd.Timestamp(a)) & (df["Datum"] < pd.Timestamp(b)), c] = np.nan
    df["Waermebedarf_MWth"] = df[[f"V_{i}_demand_MWth" for i in range(1, 6)]].sum(axis=1, min_count=1)
    if hole:                                                               # an hour that is missing in the whole file (fall-back hour)
        h0 = pd.Timestamp(hole)
        df = df[~((df["Datum"] >= h0) & (df["Datum"] < h0 + pd.Timedelta("1h")))]
    return df.reset_index(drop=True)


GAPS = {"V_1_demand_MWth": [("2025-02-03 00:00", "2025-02-06 00:00"), ("2025-03-10 12:00", "2025-03-10 15:00")],
        "V_5_demand_MWth": [("2025-01-06 00:00", "2025-03-05 00:00")]}


@pytest.fixture(scope="module")
def prep():
    return mp.prepare(_source(GAPS, hole="2025-02-20 02:00"), _dwd_utc(), HORIZON)


def test_hourly_follows_the_loader_mean_rule():
    df = pd.DataFrame({"Datum": pd.date_range("2025-01-01 00:00", periods=8, freq="15min"),
                       "V_1_demand_MWth": [1.0, np.nan, 3.0, -2.0, np.nan, np.nan, np.nan, np.nan]})
    hr = mp.to_hourly(df, ["V_1_demand_MWth"])
    assert hr.values["V_1_demand_MWth"][0] == pytest.approx((1.0 + 3.0 + 0.0) / 3.0)      # NaN not counted, negative clipped to 0
    assert np.isnan(hr.values["V_1_demand_MWth"][1]) and hr.counts["V_1_demand_MWth"][1] == 0


def test_clock_change_hour_is_not_written_and_every_other_hour_is(prep):
    stamps = set(prep.stamps)
    assert datetime(2025, 3, 30, 2, 0) not in stamps
    want = [HORIZON[0] + timedelta(hours=i) for i in range(int((HORIZON[1] - HORIZON[0]).total_seconds() // 3600) + 1)]
    want = [w for w in want if w != datetime(2025, 3, 30, 2, 0)]
    assert prep.stamps == want


def test_regression_recovers_the_known_structure(prep):
    info = prep.report["consumers"]["V_1_demand_MWth"]
    assert info["method"] == "regression" and info["cv"]["r2"] > 0.95
    truth = _source()
    hr = mp.to_hourly(truth, ["V_1_demand_MWth"])
    got = dict(zip(prep.stamps, prep.values["V_1_demand_MWth"]))
    fl = dict(zip(prep.stamps, prep.flags["V_1_demand_MWth"]))
    filled = [s for s in prep.stamps if fl[s] == "regression"]
    assert len(filled) == 72 + 3 + 1                                         # two gaps + the hour that is missing in the whole file
    for s in filled:
        t = hr.values["V_1_demand_MWth"][hr.idx(s)]
        if np.isfinite(t) and s != datetime(2025, 2, 20, 2, 0):
            assert got[s] == pytest.approx(t, rel=0.02, abs=0.01)


def test_measured_hours_stay_bit_identical_and_are_flagged(prep):
    hr = mp.to_hourly(_source(GAPS, hole="2025-02-20 02:00"), ["V_1_demand_MWth", "V_2_demand_MWth", "strompreis_EUR_MWh"])
    for c in ("V_1_demand_MWth", "V_2_demand_MWth"):
        for s, v, f in zip(prep.stamps, prep.values[c], prep.flags[c]):
            if f == "measured":
                assert v == hr.values[c][hr.idx(s)]
    for s, v in zip(prep.stamps, prep.values["strompreis_EUR_MWh"]):
        if s != datetime(2025, 2, 20, 2, 0):
            assert v == hr.values["strompreis_EUR_MWh"][hr.idx(s)]
    j = prep.stamps.index(datetime(2025, 2, 20, 2, 0))
    assert np.isnan(prep.values["strompreis_EUR_MWh"][j]) and prep.flags["strompreis_EUR_MWh"][j] == "missing_loader_ffill"
    assert prep.flags["V_2_demand_MWth"][j] == "regression"                  # complete consumer, but the hour is empty in the file


def test_profile_recovers_a_shared_shape_exactly(prep):
    info = prep.report["consumers"]["V_5_demand_MWth"]
    assert info["method"] == "profile" and info["missing_pct"] > 30.0
    truth = mp.to_hourly(_source(), ["V_5_demand_MWth"])
    got = dict(zip(prep.stamps, prep.values["V_5_demand_MWth"]))
    fl = dict(zip(prep.stamps, prep.flags["V_5_demand_MWth"]))
    n = 0
    for s in prep.stamps:
        if fl[s] == "profile":
            n += 1
            t = truth.values["V_5_demand_MWth"][truth.idx(s)]
            if np.isfinite(t) and s != datetime(2025, 2, 20, 2, 0):          # the empty hour is interpolated, not exact
                assert got[s] == pytest.approx(t, rel=1e-6)
    assert n > 500


def test_profile_validation_reports_the_extrapolation_error(prep):
    pv = prep.report["profile_validation"]
    assert pv and pv[0]["n_standins"] == len(prep.report["complete_consumers"]) - 0
    assert abs(pv[0]["mean_err_pct"]) < 1.0 and pv[0]["max_pct"] < 2.0      # shared shape: the method is exact up to the weather mix


def test_share_warning_and_sensitivity(prep):
    assert prep.report["share_warning"] is True                              # V_5 is ~38 % of the synthetic heat
    plus = mp.sensitivity(prep, 1.3)
    c = "V_5_demand_MWth"
    fl = np.array(prep.flags[c])
    assert np.allclose(plus[c][fl == "profile"], 1.3 * prep.values[c][fl == "profile"])
    assert np.array_equal(plus[c][fl == "measured"], prep.values[c][fl == "measured"])
    assert np.array_equal(plus["V_1_demand_MWth"], prep.values["V_1_demand_MWth"])
    assert np.allclose(plus["Waermebedarf_MWth"], sum(plus[k] for k in prep.report["consumers"]))


def test_temperature_is_dwd_not_the_old_column(prep):
    j = prep.stamps.index(datetime(2025, 2, 10, 12, 0))
    utc = _dwd_utc()
    want = np.mean([utc[pd.Timestamp("2025-02-10 11:00")], utc[pd.Timestamp("2025-02-10 12:00")]])      # 12:00 local = 11:00 UTC (CET)
    assert prep.values["outdoor_temp_C"][j] == pytest.approx(want)
    assert prep.flags["outdoor_temp_C"][j] == "dwd"


def test_dwd_clock_change_maps_to_local_wall_time():
    utc = _dwd_utc()
    grid = [datetime(2025, 3, 30, 1, 0) + timedelta(hours=i) for i in range(4)]        # 01:00, 02:00 (does not exist), 03:00, 04:00
    t, n = mp.dwd_hourly_local(utc, grid)
    assert n.tolist() == [1, 1, 2, 2]                                                   # 01:00 has no 02:00 neighbour; 02:00 has none of its own
    assert t[0] == pytest.approx(utc[pd.Timestamp("2025-03-30 00:00")])               # 01:00 local = 00:00 UTC
    assert t[2] == pytest.approx(np.mean([utc[pd.Timestamp("2025-03-30 01:00")], utc[pd.Timestamp("2025-03-30 02:00")]]))   # 03:00 local = 01:00 UTC


def test_written_file_goes_through_the_strict_loader_hour_by_hour(prep, tmp_path):
    out = tmp_path / "mm_v15.csv"
    mp.write_csv(out, prep.stamps, prep.values)
    mp.write_flags(out.with_name("mm_v15_flags.csv"), prep.stamps, prep.flags)
    cols = [c for c in prep.values if mp.DEMAND_RE.match(c)] + ["outdoor_temp_C"]
    table = load_input_excel(str(out), {}, strict_columns=cols, check_window=HORIZON)        # default limit, no diagnostic flag
    assert all(table.meta["missing_hours"].get(c, 0) == 0 for c in cols)
    pos = {table.index[i]: i for i in range(len(table))}
    for c in cols:
        got = np.array(table.data[c])
        for s, v in zip(prep.stamps, prep.values[c]):
            assert got[pos[s]] == v
    flags = (tmp_path / "mm_v15_flags.csv").read_text(encoding="utf-8").splitlines()
    assert flags[0].startswith("Datum,strompreis_EUR_MWh_flag") and len(flags) == len(prep.stamps) + 1
    # the old behaviour on the same data: without the preparation the loader refuses the file
    raw = _source(GAPS, hole="2025-02-20 02:00")
    raw_csv = tmp_path / "raw.csv"
    raw.to_csv(raw_csv, index=False, date_format="%Y-%m-%d %H:%M:%S")
    with pytest.raises(RuntimeError, match="no value in the file"):
        load_input_excel(str(raw_csv), {}, strict_columns=["V_5_demand_MWth"], check_window=HORIZON)


def test_every_filled_hour_has_a_flag_and_flags_are_complete(prep):
    for c, fl in prep.flags.items():
        assert len(fl) == len(prep.stamps)
        assert all(x in ("measured", "regression", "profile", "dwd", "dwd_one_reading", "interpolated", "missing_loader_ffill")
                   for x in fl), c
    assert prep.report["flag_counts"]["V_5_demand_MWth"]["profile"] > 500
