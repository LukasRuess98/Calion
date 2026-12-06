"""v14 A2: the waste heat limit is a limit on the heat TAKEN FROM THE SOURCE and covers BOTH heat pump channels.

    Q_net*(1 - 1/COP_net) + Q_hot*(1 - 1/COP_hot) <= WRG(t)

Until v13 only the network channel was bound, by its output (Q_wrg <= WRG); the hot channel (storage charging) bypassed the limit, so
every source-site run got heat above the limit. Here: the constraint itself (small LP on the real HeatPumpBlock), the independent
check on solved values (calion.run.source_check, validation.json status `source_fail`), and the legacy basis that still shows the bypass.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pyomo.environ as pyo
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from calion.models.blocks.heat_pump import HeatPumpBlock  # noqa: E402
from calion.run import source_check as sc  # noqa: E402

COP, COP_HOT, WRG, CAP = 4.0, 2.5, 3.0, 10.0


def _solve(basis: str, with_hot: bool = True):
    hp = HeatPumpBlock("hp", min_load=0.0, cop_series=[COP], capacity_min_mw=0.0, capacity_max_mw=CAP, capacity_init_mw=CAP,
                       investable=False, wrg_cap_series={1: WRG, 2: WRG}, cop_charge_series=[COP_HOT] if with_hot else None,
                       wrg_limit_basis=basis)
    m = pyo.ConcreteModel()
    m.t = pyo.RangeSet(1, 2)
    hp.attach(m, m.t, cfg={}, buses={})
    hot = (lambda t: m.hp_Q_hot[t]) if with_hot else (lambda t: 0.0)
    m.obj = pyo.Objective(expr=sum(m.hp_Q[t] + hot(t) for t in m.t), sense=pyo.maximize)
    opt = pyo.SolverFactory("gurobi_direct")
    opt.options["OutputFlag"] = 0
    res = opt.solve(m, tee=False)
    assert str(res.solver.termination_condition) == "optimal"
    return m


def test_source_basis_binds_both_channels():
    m = _solve("source")
    q = np.array([pyo.value(m.hp_Q[t]) for t in m.t])
    qh = np.array([pyo.value(m.hp_Q_hot[t]) for t in m.t])
    draw = q * (1 - 1 / COP) + qh * (1 - 1 / COP_HOT)
    assert np.all(draw <= WRG + 1e-6)
    # the hot channel yields more heat per unit of source heat (1/(1-1/2.5) = 1.667 vs 1.333): the LP optimum is all hot
    assert np.allclose(q + qh, WRG / (1 - 1 / COP_HOT), atol=1e-6)
    assert all(r["status"] == "ok" for r in sc.from_model(m).values())


def test_network_channel_alone_is_bound_by_source_heat_not_by_output():
    m = _solve("source", with_hot=False)
    q = np.array([pyo.value(m.hp_Q[t]) for t in m.t])
    assert np.allclose(q, WRG / (1 - 1 / COP), atol=1e-6)        # 4.0 MW of heat from 3.0 MW of source heat (was capped at 3.0)


def test_legacy_output_basis_still_shows_the_bypass_and_the_check_catches_it():
    m = _solve("output")
    q = np.array([pyo.value(m.hp_Q[t]) for t in m.t])
    qh = np.array([pyo.value(m.hp_Q_hot[t]) for t in m.t])
    assert np.all(q <= WRG + 1e-6)                                  # the network channel respects its output limit ...
    assert np.allclose(q + qh, CAP, atol=1e-6)                      # ... but the hot channel fills the plant up to capacity (v13 bypass)
    draw = q * (1 - 1 / COP) + qh * (1 - 1 / COP_HOT)
    assert np.all(draw > WRG + 1.0)                                 # far more than the source offers
    res = sc.from_model(m)["hp"]
    assert res["status"] == "source_fail" and res["hours_over_limit"] == 2 and res["hot_channel"] is True
    assert res["max_excess_MW"] == pytest.approx(float((draw - WRG).max()), abs=1e-6)


def test_invalid_basis_is_refused():
    with pytest.raises(ValueError, match="wrg_limit_basis"):
        HeatPumpBlock("hp", min_load=0.0, cop_series=[3.0], capacity_min_mw=0, capacity_max_mw=1, capacity_init_mw=1,
                      investable=False, wrg_limit_basis="evaporator")


def test_draw_and_classification():
    d = sc.evaporator_draw(np.array([4.0, 0.0]), np.array([0.0, 5.0]), np.array([4.0, 4.0]), np.array([2.5, 2.5]))
    assert d == pytest.approx([3.0, 3.0])
    r = sc.classify(d, np.array([3.0, 2.9]))
    assert r["status"] == "source_fail" and r["hours_over_limit"] == 1 and r["max_excess_MW"] == pytest.approx(0.1)
    assert sc.classify(d, np.array([3.0, 3.0]))["status"] == "ok"


def test_validation_json_gets_source_fail_but_keeps_balance_fail(tmp_path):
    (tmp_path / "validation.json").write_text(json.dumps({"status": "ok"}), encoding="utf-8")
    bad = {"hp": sc.classify(np.array([5.0]), np.array([3.0]))}
    p = sc.merge_into_validation(tmp_path, bad)
    assert p["status"] == "source_fail" and p["source_limit"]["failed"] == ["hp"]
    (tmp_path / "validation.json").write_text(json.dumps({"status": "balance_fail"}), encoding="utf-8")
    assert sc.merge_into_validation(tmp_path, bad)["status"] == "balance_fail"             # not overwritten
    good = {"hp": sc.classify(np.array([2.0]), np.array([3.0]))}
    (tmp_path / "validation.json").write_text(json.dumps({"status": "ok"}), encoding="utf-8")
    p = sc.merge_into_validation(tmp_path, good)
    assert p["status"] == "ok" and p["source_limit"]["status"] == "ok"
