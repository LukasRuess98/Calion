"""v15 F2 (no solver): the Memmingen heat pump is an air-to-water heat pump -- COP after Ruhnau et al. (2019), source = outdoor temperature,
no waste-heat series / source limit. Stadtbach must be untouched: no configuration but the Memmingen one carries the switch."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import calion.utils.cop_wrapper as cw  # noqa: E402

REG = {"c0": 6.08, "c1": -0.0941, "c2": 0.000464, "delta_t_min_k": 15.0, "correction": 0.85}
CFG = ROOT / "configs" / "paper_2"


def _text(name: str) -> str:
    return (CFG / name).read_text(encoding="utf-8")


def test_formula_values_of_ruhnau_et_al():
    # 0.85 * (6.08 - 0.0941 dT + 0.000464 dT^2)
    assert cw.air_source_cop(np.array([55.0]), np.array([20.0]), REG)[0] == pytest.approx(0.85 * (6.08 - 0.0941 * 35 + 0.000464 * 35 ** 2))
    assert cw.air_source_cop(np.array([45.0]), np.array([2.0]), REG)[0] == pytest.approx(0.85 * (6.08 - 0.0941 * 43 + 0.000464 * 43 ** 2))


def test_small_lift_is_clipped_like_the_original_code():
    a = cw.air_source_cop(np.array([30.0, 25.0, 20.0]), np.array([20.0, 20.0, 20.0]), REG)         # dT 10, 5, 0 -> 15 K
    assert np.allclose(a, 0.85 * (6.08 - 0.0941 * 15 + 0.000464 * 15 ** 2))


def test_cop_never_rises_again_beyond_the_vertex():
    d = np.arange(15.0, 160.0, 5.0)
    cop = cw.air_source_cop(d + (-10.0), np.full_like(d, -10.0), REG)
    assert np.all(np.diff(cop[d <= 100]) < 0)                                                       # falls with the lift
    vertex = -REG["c1"] / (2 * REG["c2"])
    assert np.allclose(cop[d > vertex + 1], cop[d > vertex + 1][0])                                 # then flat, no turn-up
    assert cop.min() > 0


def test_precompute_cop_takes_the_regression_only_when_configured(monkeypatch):
    t_vl = np.array([70.0, 80.0, 90.0])
    t_src = np.array([0.0, 5.0, 10.0])
    cfg = {"heat_pumps": {"cop": {"air_source_regression": REG}}}
    got = cw.precompute_cop(t_vl, t_src, None, cfg, hp_type="standard", T_sink_in_ts=np.array([40.0, 40.0, 40.0]))
    assert np.allclose(got, np.clip(cw.air_source_cop(t_vl, t_src, REG), 1.0, 8.0))
    # without the block the regression must not be touched (Stadtbach path)
    monkeypatch.setattr(cw, "air_source_cop", lambda *a, **k: (_ for _ in ()).throw(AssertionError("air path used without config")))
    try:
        cw.precompute_cop(t_vl, t_src, None, {"heat_pumps": {"cop": {"deltaT_K": 20.0}}}, hp_type="standard")
    except AssertionError:
        raise
    except Exception:
        pass                                                                                        # the Lorenz path may need more config; it just must not take the air branch


def test_only_the_memmingen_configuration_carries_the_air_source_switch():
    for name in ("Stadtbach_topo.yaml", "scenarios.yaml", "storage_geometry.yaml"):
        t = _text(name)
        assert "air_source" not in t, name
    mm = _text("Memmingen_P2_base.yaml")
    assert "air_source: true" in mm and "air_source_regression:" in mm
    assert "wrg_source_column" not in mm and "wrg_capacity_column" not in mm                         # hp_main has no WRG column any more
    assert 'input_xlsx: "inputs_v15/mm/Import_Data_Memmingen_v15.csv"' in mm
    # coefficients of the configuration are the ones checked against the when2heat source file
    for key, val in (("c0", "6.08"), ("c1", "-0.0941"), ("c2", "0.000464"), ("correction", "0.85")):
        assert f"{key}: {val}" in mm
