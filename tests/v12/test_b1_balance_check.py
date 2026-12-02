"""v12 B1: system balance check R(t) -> validation.json status.

Dump-based (existing runs, skipped if the output dirs are absent on this machine):
  SB-PIN0 (v9)          -> ok            (R in [+0.04, +0.25] MW: junction dT step, v12-M2)
  SB-C1 = SB-REF (v10)  -> balance_fail  (v11-M1 phantom heat, R down to -23.7 MW)
  MM-PIN0 (v9)          -> balance_fail  (v12-M1: primary j_9 own demand unserved; solved BEFORE B2b.
                                          The v12 C0 re-run of MM-PIN0 must be ok -- checked in C0.)
Model-based: the 2-node cut solved with the fixed code -> ok, and identical to the independent residual.
"""
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from calion.run import balance_check as bc
from tests.v12 import twonode_helper as h

OUT = Path(__file__).resolve().parents[2] / "output"


def _need(run):
    """Skip when the archived run is not there OR was written before the balance spec was exported.
    v13.2: the archived v9/v10 dirs on this machine hold full_solution_dump.json but NO balance_terms.json (the spec is exported by
    every run since B1), so balance_from_dump raised FileNotFoundError instead of skipping. Runs of the current code (v12 Stufe 1c,
    v13) carry balance_terms.json -- covered by test_new_format_runs_balance_ok below."""
    d = OUT / run
    if not (d / "full_solution_dump.json").exists():
        pytest.skip(f"{d} not available")
    if not (d / "balance_terms.json").exists():
        pytest.skip(f"{d}: no balance_terms.json (archived run solved before the balance spec was exported)")
    return d


def test_classify_thresholds():
    assert bc.classify(np.full(10, 0.1), 1000.0)["status"] == "ok"
    assert bc.classify(np.r_[np.full(9, 0.0), -0.06], 1000.0)["status"] == "balance_fail"   # phantom hour
    assert bc.classify(np.r_[np.full(9, 0.0), 0.6], 1000.0)["status"] == "balance_fail"     # |R| > 0.5 MW
    assert bc.classify(np.full(10, 0.3), 1000.0)["status"] == "balance_fail"                # 3 MWh > 0.2 %


def test_dump_sb_pin0_ok():
    r = bc.balance_from_dump(_need("v9/SB-S0-HK0-PIN0"))
    assert r["status"] == "ok", r["reasons"]
    assert r["R_min_MW"] > 0 and abs(r["R_sum_MWh"] - 1030.7) < 1.0


def test_dump_sb_c1_balance_fail():
    r = bc.balance_from_dump(_need("v10/SB-REF-HK0"))
    assert r["status"] == "balance_fail"
    assert r["R_min_MW"] < -20 and r["hours_R_below_min"] == 4900


def test_dump_mm_pin0_pre_b2b_balance_fail():
    r = bc.balance_from_dump(_need("v9/MM-S0-HK0-PIN0"))
    assert r["status"] == "balance_fail" and r["hours_R_below_min"] > 1000


STUFE1C_RUNS = [("SB", "SB-HK2-WP8-T146-source"), ("SB", "SB-HK0-WP8-T146-hub"), ("MM", "MM-HK2-WP1-T14-hub")]


@pytest.mark.parametrize("net,run", STUFE1C_RUNS)
def test_new_format_runs_balance_ok(net, run):
    """The check on runs of the CURRENT code (own balance_terms.json): the dump-based residual of a finished Stufe-1c run is ok and
    equals what the run wrote into validation.json -- the format every new v13 run produces."""
    d = _need(f"v12/stufe1/{net}/{run}/year/{run}")
    r = bc.balance_from_dump(d)
    assert r["status"] == "ok", r["reasons"]
    assert r["R_abs_max_MW"] < 1e-6
    v = json.loads((d / "validation.json").read_text(encoding="utf-8"))["system_balance"]
    assert v["status"] == "ok" and abs(v["R_abs_max_MW"] - r["R_abs_max_MW"]) < 1e-9


def test_merge_into_validation_sets_status(tmp_path):
    (tmp_path / "validation.json").write_text(json.dumps({"status": "ok"}), encoding="utf-8")
    bc.merge_into_validation(tmp_path, bc.classify(np.r_[np.zeros(5), -1.0], 100.0))
    assert json.loads((tmp_path / "validation.json").read_text())["status"] == "balance_fail"


def test_model_based_twonode_ok_and_consistent():
    model, _ = h.build(h.make_cfg(primary_demand=True, bidirectional=True))
    assert h.solve(model) == "optimal"
    r = bc.balance_from_model(model)
    assert r is not None and r["status"] == "ok", r["reasons"]
    ref = h.residual(model)["R"]
    assert np.allclose(np.array(r["R_MW"]), ref, atol=1e-6)
