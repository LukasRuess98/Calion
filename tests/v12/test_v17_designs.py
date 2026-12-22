"""Tests of the v17 design files (no solver): run-id parsing, scenario mapping, sizes, uniform connection power and its named exception,
and the three feeder-widened scenarios of configs/paper_2/scenarios.yaml."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v17_designs as D  # noqa: E402

SCEN = yaml.safe_load((ROOT / "configs/paper_2/scenarios.yaml").read_text(encoding="utf-8"))
SCEN_IDS = {s["id"]: s for s in SCEN["scenarios"]}
TOPO = yaml.safe_load((ROOT / "configs/paper_2/Stadtbach_topo.yaml").read_text(encoding="utf-8"))


def test_sizes_in_mwh_are_the_binding_ones():
    assert D.SIZES[("SB", "HK2")] == (292.0, 73.0, 585.0)             # 4 h, 1 h, 8 h at 73.06 MW (priority order)
    assert D.SIZES[("SB", "HK2RL35")] == (292.0, 585.0)
    assert D.SIZES[("MM", "HK0")] == (2.7, 5.4, 26.8)                  # 2 h, 4 h, 20 h at 1.34 MW


@pytest.mark.parametrize("rid,scen", [("SB-HK2-WP0-T292-hub", "SB-S1-HK2"), ("MM-HK0-WP0-T2.7-hub", "MM-S1-HK0"), ("SB-HK2-WP0-T0-none-FL", "SB-S0-HK2-FL"),
                                      ("SB-HK2-WP0-T585-hub-100MW", "SB-S1-HK2"), ("SB-HK2RL35-WP0-T585-hub", "SB-S1-HK2RL35"),
                                      ("SB-HK2-WP0-T146-hub-FL", "SB-S1-HK2-FL")])
def test_scenario_mapping(rid, scen):
    assert D.scenario_of(rid) == scen
    assert D.scenario_of(rid) in SCEN_IDS


def test_every_design_maps_to_an_existing_scenario_and_round_trips():
    for d in D.all_points() + D.extreme_points():
        p = D.parse_rid(d["run_id"])
        assert D.rid_of(p["net"], p["hk"], p["wp"], p["tes"], p["site"], p["fl"], p["mw"]) == d["run_id"]
        assert D.scenario_of(d["run_id"]) in SCEN_IDS


def test_connection_power_is_uniform_except_the_two_named_exceptions():
    for d in D.all_points():
        if d["tes_mwh"] <= 0:
            assert "tes_power_mw" not in d
            continue
        net = "SB" if d["run_id"].startswith("SB") else "MM"
        if d["run_id"].endswith(("-100MW", "-25MW")):
            assert d["uniform_power_exception"] is True and d["tes_power_mw"] in (100.0, 25.0)
        else:
            assert d["tes_power_mw"] == D.POWER[net] and "uniform_power_exception" not in d


def test_designs_pass_the_runner_validation(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT))
    import scripts.paper_2.scenario_runner as R
    for d in D.all_points():
        f = tmp_path / f"{d['run_id']}.yaml"
        f.write_text(yaml.safe_dump(d), encoding="utf-8")
        monkeypatch.setenv("CALION_FIXED_DESIGN", str(f))
        out = R._load_fixed_design()
        assert out["tes_mwh"] == d["tes_mwh"]


def test_feeder_scenarios_change_only_the_three_diameters():
    base = {p: v["diameter_mm"] for p, v in TOPO["network"]["pipes"].items()}
    for sid, ref in (("SB-S0-HK0-FL", "SB-S0-HK0"), ("SB-S0-HK2-FL", "SB-S0-HK2"), ("SB-S1-HK2-FL", "SB-S1-HK2")):
        s, r = SCEN_IDS[sid], SCEN_IDS[ref]
        for k in ("network", "config", "heat_curve_stage", "tes_node", "hp_node", "baseline"):
            assert s[k] == r[k], (sid, k)
        ov = s["overrides"]
        assert set(ov["network"]["pipes"]) == {"gtost_to_ost", "bmhkw_to_ost", "ava_to_ost"}
        for pid, v in ov["network"]["pipes"].items():
            assert set(v) == {"diameter_mm"}
            assert abs(v["diameter_mm"] - base[pid] * 1.58) <= 0.5                       # diameter x 1.58 (mass flow x 2.5), rounded to 1 mm
        assert {k: v for k, v in ov.items() if k != "network"} == (r.get("overrides") or {})   # everything else as the base scenario


def test_widened_mass_flow_factor_is_2_5():
    assert abs(1.58 ** 2 - 2.5) < 0.01
