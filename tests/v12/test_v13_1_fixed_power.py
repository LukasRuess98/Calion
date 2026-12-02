"""v13.1 A2.4: the fixed-design path takes the TES connection power from the design file and enforces the physical bound.

Before: power_mw_fixed = power_to_energy_ratio x E  -> 146 MW for the 146 MWh Stadtbach store (the connection line is
limited to 51.8 MW, storage_geometry.yaml per_asset.tes_sb.power_max_mw). No solver; pure functions of the runner.

v13.2 (author decision 1): the line limit is the dT-SCALED one (51.8 MW x dT/15). The 51.8 asserted here is the stand-alone
fallback (asset config without power_max_mw / delta_T_scenario_k); an asset that went through run_single_scenario carries the
scaled value, see tests/v12/test_v13_2_fixed_cap_power.py.
"""
import pytest

from scripts.paper_2.scenario_runner import _apply_fixed_design, _fixed_tes_power_mw, _read_storage_geometry_yaml

SB_TES = {"type": "geometric_storage", "power_to_energy_ratio": 1.0}      # as injected from per_asset.tes_sb
MM_TES = {"type": "geometric_storage", "power_to_energy_ratio": 0.25}     # tes_main


def _design(e, site="hub", **kw):
    d = {"run_id": "T", "hp_mw": 8.0, "ek_mw": 0.0, "tes_mwh": float(e), "tes_site": site}
    d.update(kw)
    return d


def test_geometry_yaml_bound_is_518_for_sb_and_absent_for_mm():
    pa = _read_storage_geometry_yaml()["per_asset"]
    assert pa["tes_sb"]["power_max_mw"] == pytest.approx(51.8)
    assert "power_max_mw" not in pa["tes_main"]


def test_default_is_the_bound_not_ratio_times_energy():
    assert _fixed_tes_power_mw("tes_sb", SB_TES, _design(146), "T") == pytest.approx(51.8)     # was 146.0
    assert _fixed_tes_power_mw("tes_main", MM_TES, _design(14), "T") == pytest.approx(3.5)     # unchanged (0.25 x 14)


def test_design_file_value_is_taken_when_within_bound():
    assert _fixed_tes_power_mw("tes_sb", SB_TES, _design(146, tes_power_mw=30.0), "T") == pytest.approx(30.0)
    assert _fixed_tes_power_mw("tes_sb", SB_TES, _design(146, tes_power_mw=51.8), "T") == pytest.approx(51.8)
    assert _fixed_tes_power_mw("tes_main", MM_TES, _design(14, tes_power_mw=2.0), "T") == pytest.approx(2.0)


@pytest.mark.parametrize("asset,cfg,e,p", [("tes_sb", SB_TES, 146, 51.9), ("tes_sb", SB_TES, 146, 146.0),
                                           ("tes_main", MM_TES, 14, 3.6), ("tes_sb", SB_TES, 20, 20.5)])
def test_value_above_the_bound_is_refused(asset, cfg, e, p):
    with pytest.raises(ValueError, match="exceeds the physical bound"):
        _fixed_tes_power_mw(asset, cfg, _design(e, tes_power_mw=p), "T")


@pytest.mark.parametrize("p", [0.0, -1.0])
def test_non_positive_value_is_refused(p):
    with pytest.raises(ValueError, match="must be > 0"):
        _fixed_tes_power_mw("tes_sb", SB_TES, _design(146, tes_power_mw=p), "T")


def test_apply_fixed_design_sets_power_mw_fixed():
    cfg = {"assets": {"hp_sb": {"type": "heat_pump"}, "ek_sb": {"type": "electric_boiler"}, "tes_sb": dict(SB_TES)}}
    _apply_fixed_design(cfg, {"network": "stadtbach", "tes_node": "S1"}, _design(146), "T")
    a = cfg["assets"]["tes_sb"]
    assert a["power_mw_fixed"] == pytest.approx(51.8) and a["energy_mwh_fixed"] == 146.0 and a["investable"] is False
    cfg = {"assets": {"hp_sb": {"type": "heat_pump"}, "ek_sb": {"type": "electric_boiler"}, "tes_sb": dict(SB_TES)}}
    _apply_fixed_design(cfg, {"network": "stadtbach", "tes_node": "S1"}, _design(146, tes_power_mw=42.0), "T")
    assert cfg["assets"]["tes_sb"]["power_mw_fixed"] == pytest.approx(42.0)
    cfg = {"assets": {"hp_sb": {"type": "heat_pump"}, "ek_sb": {"type": "electric_boiler"}, "tes_sb": dict(SB_TES)}}
    with pytest.raises(ValueError, match="exceeds the physical bound"):
        _apply_fixed_design(cfg, {"network": "stadtbach", "tes_node": "S1"}, _design(146, tes_power_mw=146.0), "T")
