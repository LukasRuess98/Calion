"""v13.2 follow-up 2026-12-04: flow tracing for the charge sources and the heat-balance split of the HK2-RL recovery (no solver)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v13_decomp as dc  # noqa: E402


def test_trace_mix_mixes_at_a_node_and_follows_reverse_flows():
    # A (class 0, 10 MW) -> C <- B (class 1, 30 MW); C -> D carries 20 MW. The link B-C is written C->B with a negative flow.
    h = 2
    inj = {"A": np.tile([10.0, 0.0], (h, 1)), "B": np.tile([0.0, 30.0], (h, 1))}
    links = [("A", "C", np.full(h, 10.0)), ("C", "B", np.full(h, -30.0)), ("C", "D", np.full(h, 20.0))]
    mix = dc.trace_mix(["A", "B", "C", "D", "E"], links, inj, 2)
    assert np.allclose(mix[:, 2], [0.25, 0.75]) and np.allclose(mix[:, 3], [0.25, 0.75])
    assert np.allclose(mix[:, 0], [1.0, 0.0]) and np.allclose(mix[:, 4], [0.0, 0.0])          # E has no inflow at all


def test_trace_mix_direction_can_change_between_hours():
    # hour 0: N receives from A; hour 1: the same pipe runs the other way, N feeds A and A is then fed by N only
    inj = {"A": np.array([[5.0, 0.0], [0.0, 0.0]]), "N": np.array([[0.0, 5.0], [0.0, 8.0]])}
    mix = dc.trace_mix(["A", "N"], [("A", "N", np.array([5.0, -3.0]))], inj, 2)
    assert np.allclose(mix[0, 1], [0.5, 0.5]) and np.allclose(mix[1, 0], [0.0, 1.0])


def test_split_of_displaced_heat_is_an_exact_balance():
    ref = {"G": 655.28, "A": 320.51, "D": 639.97, "L": 13.24, "X": 2.07}
    lvl = {"G": 653.59, "A": 336.45, "D": 639.97, "L": 12.52, "X": 1.10}
    s = dc.split_displaced(lvl, ref)
    assert s["displaced"] == pytest.approx(15.94 + 0.72 + 0.97)
    assert s["share_transport"] + s["share_losses"] + s["share_surplus"] == pytest.approx(1.0)
    assert s["identity_residual"] == pytest.approx(0.0, abs=1e-9)
    assert dc.split_displaced(ref, lvl)["share_transport"] is None                            # nothing displaced -> no shares


def test_gas_heat_cost_comes_from_the_network_config():
    assert dc.gas_heat_cost_max() == pytest.approx((58.6 + 0.2 * 100.0) / 0.924)


def test_hub_run_balances_close_and_the_charge_is_fully_assigned():
    runs = dc.ev.load_runs(True)
    rid = "SB-HK2-WP8-T146-hub-cap42"
    if dc.run_dir(runs, rid) is None:
        pytest.skip("result files of the run are not on this machine")
    run = dc.Run(runs, rid)
    res = dc.node_residuals(run, "hub")
    assert float(res.min().min()) > -1e-3                                                     # node/generator map is right
    hb = run.heat_balance()
    assert float(res.sum().sum()) / 1e3 == pytest.approx(hb["L"] + hb["X"], abs=0.05)         # what stays at nodes = loss + surplus
    by = dc.hub_charge_by_class(run)
    assert sum(by.values()) == pytest.approx(float(run.h["Q_storage_charge_MW"].sum()) / 1e3, rel=1e-6)
