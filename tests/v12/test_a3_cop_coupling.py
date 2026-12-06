"""v14 A3: the heat pump COP is coupled to the RETURN.

  network channel: sink inlet = return series of the stage T_RL(t), sink outlet = supply series T_VL(t)
  hot channel:     sink inlet = store bottom T_RL,ref + heat exchanger approach, sink outlet = 95 degC (store ceiling)
Formula (LMTD based, eta = 0.75, FQ = 0.10, deltaT 20 K, deltaTpp 5 K) is unchanged; only the sink inlet moved from the configured
constant (Tsink_in_K) to the series. No solver: the precompute-only path of scenario_runner builds no model.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v13_cop as vc  # noqa: E402
from calion.utils.cop_wrapper import precompute_cop  # noqa: E402

HKW = ROOT / "data" / "Stadtbach" / "11_Messwerte_Acron" / "HKW"


def _lmtd(a: float, b: float) -> float:
    return (a - b) / math.log(a / b) if abs(a - b) > 1e-9 else a


def _reference_cop(ts_out, ts_in, t_src, eta=0.75, fq=0.10, d_t=20.0, d_tpp=5.0) -> float:
    """The documented formula written out independently of calion/models/cop_calculator.py (all temperatures in K)."""
    t_out = max(t_src - d_t, 1.0)
    ls, lsrc = _lmtd(ts_out, ts_in), _lmtd(t_src, t_out)
    mdts = 0.2 * (ts_out - t_out + 2 * d_tpp) + 0.2 * (ts_out - ts_in) + 0.016
    qww = 0.0014 * (ts_out - t_out + 2 * d_tpp) - 0.0015 * (ts_out - ts_in) + 0.039
    a = ls / (ls - lsrc)
    b = (1 + (mdts + d_tpp) / ls) / (1 + (mdts + 0.5 * (t_src - t_out) + 2 * d_tpp) / (ls - lsrc))
    return a * b * eta * (1 - qww) + 1 - eta - fq


@pytest.fixture(scope="module")
def sb():
    cfg, table, col = vc.model_inputs()
    return cfg, table, col


def test_constant_inlet_series_reproduces_the_configured_constant(sb):
    cfg, table, col = sb
    t_vl, t_src = np.full(len(table), 90.0), col("WRG_1_Celsius")
    const_c = float(cfg["heat_pumps"]["cop"]["sink_defaults"]["Tsink_in_K"]) - 273.15
    old = precompute_cop(T_VL_ts=t_vl, T_source_ts=t_src, table=table, cfg=cfg, hp_type="standard")
    new = precompute_cop(T_VL_ts=t_vl, T_source_ts=t_src, table=table, cfg=cfg, hp_type="standard",
                         T_sink_in_ts=np.full(len(table), const_c))
    assert np.allclose(old, new, atol=1e-12)


def test_series_inlet_matches_the_formula_hour_by_hour(sb):
    cfg, table, col = sb
    t_src = col("WRG_1_Celsius")
    rng = np.random.default_rng(14)
    t_in = rng.uniform(35.0, 70.0, len(table))
    t_vl = rng.uniform(75.0, 120.0, len(table))
    got = precompute_cop(T_VL_ts=t_vl, T_source_ts=t_src, table=table, cfg=cfg, hp_type="standard", T_sink_in_ts=t_in)
    for i in rng.choice(len(table), 40, replace=False):
        want = _reference_cop(t_vl[i] + 273.15, t_in[i] + 273.15, t_src[i] + 273.15)
        assert got[i] == pytest.approx(want, abs=2e-3), i


def test_a_colder_return_raises_the_cop(sb):
    cfg, table, col = sb
    t_vl, t_src = np.full(len(table), 80.0), col("WRG_1_Celsius")
    cop = {r: precompute_cop(T_VL_ts=t_vl, T_source_ts=t_src, table=table, cfg=cfg, hp_type="standard",
                             T_sink_in_ts=np.full(len(table), float(r))) for r in (35, 40, 45)}
    assert (cop[35] > cop[40]).all() and (cop[40] > cop[45]).all()


def test_inlet_not_below_the_outlet_is_refused(sb):
    cfg, table, col = sb
    with pytest.raises(ValueError, match="below the sink outlet"):
        precompute_cop(T_VL_ts=np.full(len(table), 60.0), T_source_ts=col("WRG_1_Celsius"), table=table, cfg=cfg,
                       hp_type="standard", T_sink_in_ts=np.full(len(table), 60.0))
    with pytest.raises(ValueError, match="same length"):
        precompute_cop(T_VL_ts=np.full(len(table), 60.0), T_source_ts=col("WRG_1_Celsius"), table=table, cfg=cfg,
                       hp_type="standard", T_sink_in_ts=np.full(5, 40.0))


def _hkw_rows(name: str) -> list[tuple[dt.datetime, float | None]]:
    """HKW_Temp_*.xlsx read with openpyxl, in file order: (label of the hour, value). Columns Datum (date) and Zeit (' hh:00-hh+1:00 ');
    the file runs in local wall-clock time (one row less on 2025-03-30, one more on 2025-10-26). A value flagged '<' or '>' (text,
    out of the sensor range) is None."""
    import openpyxl
    ws = openpyxl.load_workbook(HKW / name, read_only=True, data_only=True).worksheets[0]
    out = []
    for d, z, v, *_ in list(ws.iter_rows(values_only=True))[3:]:
        out.append((dt.datetime(d.year, d.month, d.day, int(str(z).strip()[:2])), float(v) if isinstance(v, (int, float)) else None))
    return out


@pytest.mark.skipif(not (HKW / "HKW_Temp_RL.xlsx").exists(), reason="HKW measurement files not in the checkout")
def test_hk0_return_series_is_the_measured_file_hour_by_hour():
    import scripts.paper_2.scenario_runner as sr
    sr._SB_MEASURED_TEMP_CACHE = None
    sr._load_measured_sb_temperatures()
    vl, rl, ts = sr._SB_MEASURED_TEMP_CACHE
    assert len(ts) == len(vl) == len(rl) == 8760
    for name, series in (("HKW_Temp_VL.xlsx", vl), ("HKW_Temp_RL.xlsx", rl)):
        rows = _hkw_rows(name)
        assert len(rows) == 8760
        # row i of the file is hour i of the model year (continuous standard time); the label of the file is local summer time
        # for exactly the rows 2114 .. 7153 (2025-03-30 03:00 .. 2025-10-26 02:00 local), +1 h against the model time stamp
        shift = [(lab - dt.datetime.fromisoformat(t)) // dt.timedelta(hours=1) for (lab, _), t in zip(rows, ts)]
        assert set(shift) == {0, 1} and [i for i, x in enumerate(shift) if x == 1] == list(range(2114, 7154)), name
        missing = [i for i, (_, v) in enumerate(rows) if v is None]
        assert len(missing) == 2, (name, missing)                      # the two flagged hours are the filled ones (v9 A1/A4)
        wrong = [i for i, (_, v) in enumerate(rows) if v is not None and abs(v - series[i]) > 1e-9]
        assert not wrong, (name, wrong[:5])


def _precompute(scenario: str, tmp: Path) -> dict:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_PRECOMPUTE_ONLY="1", CALION_HP_DEFAULT_CHANNEL="off",
               CALION_NO_SOLFILES="1", CALION_OUT_BASE=str(tmp))
    for k in ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_REF_TRL_C", "CALION_REF_TVL_AVG_C", "CALION_FIXED_DESIGN"):
        env.pop(k, None)
    out = subprocess.run([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", scenario, "-g", "1"], cwd=ROOT, env=env,
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    line = next((x for x in (out.stdout + out.stderr).splitlines() if "PRECOMPUTE-ONLY:" in x), None)
    assert line, (out.stdout + out.stderr)[-1500:]
    return json.loads(line.split("PRECOMPUTE-ONLY: ", 1)[1])


def test_scenario_runner_couples_both_channels_to_the_return_rl35(tmp_path):
    pc = _precompute("SB-S3-HK2RL35", tmp_path)
    c = pc["cop_inputs"]
    assert c["net_sink_in_C"] == {"mean": 35.0, "min": 35.0, "max": 35.0}          # stage return RL35
    assert c["hot_sink_in_C"] == pytest.approx(35.0 + 3.0)                       # store bottom = T_RL,ref + HX approach (3 K)
    assert c["hot_sink_out_C"] == 95.0
    assert c["net_sink_out_C"]["min"] >= 60.0
    assert c["net_cop"]["mean"] > c["net_cop_constant_inlet"]["mean"] + 0.4        # 35 instead of 60 degC at the inlet
    assert pc["_refs"]["T_RL_ref_C"] == pytest.approx(35.0)


def test_scenario_runner_hk0_uses_the_measured_return_series(tmp_path):
    out = _precompute("SB-S3-HK0", tmp_path)
    c = out["cop_inputs"]
    vals = np.array([v for _, v in _hkw_rows("HKW_Temp_RL.xlsx") if v is not None])
    assert c["net_sink_in_C"]["mean"] == pytest.approx(float(vals.mean()), abs=0.01)
    assert c["net_sink_in_C"]["max"] == pytest.approx(float(vals.max()), abs=1e-9)
    assert c["net_sink_in_C"]["min"] == pytest.approx(float(vals.min()), abs=1e-9)
    assert c["hot_sink_in_C"] == pytest.approx(out["_refs"]["T_RL_ref_C"] + 3.0)
