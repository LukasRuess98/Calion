"""Findings of 2026-12-04, all without solver: COP coupling, waste heat limit on the hot channel, point times, the loader's
3 h hold. The loader test documents the defect AS IT IS (code freeze): when the loader is fixed it must be turned around."""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v13_cop as vc  # noqa: E402
import v13_input_check as ic  # noqa: E402
from calion.utils.xlsx import excel_number_to_datetime  # noqa: E402
from scripts.paper_2.v12 import point_times as pt  # noqa: E402


def test_serials_as_stored_in_the_input_file_do_not_parse_to_full_hours():
    # the serials exactly as written in stadtbach_acron_combined_cleaned.xlsx for 00:00 .. 06:00 of 2025-01-01
    stored = ["45658", "45658.04166666666", "45658.08333333334", "45658.125", "45658.16666666666", "45658.20833333334", "45658.25"]
    got = [excel_number_to_datetime(float(v)) for v in stored]
    exact = [h for h, t in enumerate(got) if t == datetime(2025, 1, 1, h)]
    assert exact == [0, 3, 6]                        # the defect: only every third hour is found again by the resampler
    assert all(abs((t - datetime(2025, 1, 1, h)).total_seconds()) < 1e-5 for h, t in enumerate(got))


def test_loader_holds_the_model_input_for_three_hours():
    _, table, col = vc.model_inputs()
    for name in ("waermebedarf_MWth", "strompreis_EUR_MWh", "outdoor_temp_C", "WRG1Q_MW"):
        a = col(name)[: 24 * 30].reshape(-1, 3)
        assert np.allclose(a, a[:, :1]), name         # every 3 h block is constant in the table the model is built from


def test_mean_sink_variant_reproduces_the_model_formula_at_the_configured_inlet():
    cfg, table, col = vc.model_inputs()
    t_sink = np.full(len(table), 80.0)
    t_src = col("WRG_1_Celsius")
    assert np.allclose(vc.cop_mean_sink_only(cfg, t_sink, t_src, 60.0), vc.cop_series(cfg, table, t_sink, t_src), atol=2e-3)
    # a colder return raises the COP; the model's own series ignores the return temperature of the stage
    assert (vc.cop_series(cfg, table, t_sink, t_src, 40.0) > vc.cop_series(cfg, table, t_sink, t_src, 45.0)).all()


def test_heat_above_the_source_limit():
    q_bus, q_hot = np.array([2.0, 3.0, 8.0]), np.array([4.0, 0.0, 0.0])
    r = vc.above_source_limit(q_bus, q_hot, np.array([4.0, 0.0, 0.0]), np.array([5.0, 0.0, 0.0]), np.array([2.0, 3.0, 8.0]))
    assert r["over_h"] == 1 and r["over_GWh"] == pytest.approx(0.004) and r["sim_h"] == 1
    assert r["sim_bus_at_limit_share"] == 1.0 and r["sim_over_limit_share"] == 1.0 and r["bus_max_excess_MW"] == 0.0


def test_evaporator_draw_is_output_minus_electricity_of_both_channels():
    d = vc.evaporator_draw(np.array([4.0]), np.array([3.0]), np.array([4.0]), np.array([3.0]))
    assert d[0] == pytest.approx(4.0 * 0.75 + 3.0 * 2 / 3)


def test_day_spread_and_block_share_of_the_input_check():
    price = np.tile(np.arange(24.0), 365)
    assert ic.day_spread(price) == (pytest.approx(23.0), pytest.approx(20.0))
    held = np.repeat(np.arange(8.0), 3)
    assert ic.blocks_constant(held) == 1.0 and ic.blocks_constant(np.arange(24.0)) == 0.0


def _rec(work: Path, name: str, start: str, end: str, timing: dict):
    (work / name).write_text(json.dumps({"started": start, "finished": end, "timing_s": timing}), encoding="utf-8")


def test_point_times_counts_all_attempts_and_the_gap_between_them(tmp_path):
    _rec(tmp_path, "weg_ab_attempt1.json", "2026-12-01 00:00:00", "2026-12-01 03:00:00", {"month_sequence": 7200, "year_total": 3600})
    _rec(tmp_path, "weg_ab.json", "2026-12-01 04:00:00", "2026-12-01 05:00:00", {"month_sequence": 0, "year_total": 3600})
    r = pt.point_times(tmp_path)
    assert (r["wall_clock_s"], r["compute_eff_s"], r["interrupted_s"], r["interrupted_gt10min"]) == (18000, 14400, 3600, "yes")


def test_a_guard_hold_is_logged_and_taken_off_the_compute_time(tmp_path):
    _rec(tmp_path, "weg_ab.json", "2026-12-01 00:00:00", "2026-12-01 01:00:00", {"year_total": 3600})
    pt.log_interruption(tmp_path, "guard_hold", datetime(2026, 12, 1, 0, 10), datetime(2026, 12, 1, 0, 25), 1, 40.0, 200.0)
    r = pt.point_times(tmp_path)
    assert pt.guard_hold_s(tmp_path) == 900 and (r["compute_eff_s"], r["interrupted_s"], r["interrupted_gt10min"]) == (2700, 900, "yes")


def test_weg_a_total_is_not_counted_twice(tmp_path):
    _rec(tmp_path, "wega.json", "2026-12-01 00:00:00", "2026-12-01 02:00:00", {"stage1": 1200, "stage2": 6000, "total": 7200})
    r = pt.point_times(tmp_path)
    assert r["compute_eff_s"] == 7200 and r["interrupted_gt10min"] == "no"
