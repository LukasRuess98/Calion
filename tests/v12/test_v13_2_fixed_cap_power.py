"""v13.2 A2 (no solver, no licence): the fixed-design connection power is bounded by the dT-SCALED line limit
(P_max = 51.8 MW x dT_TES / 15 K: SB-HK0 94.86 MW, SB-HK2 151.95 MW), not by the bare 51.8 MW of v13.1.
Pure-function tests plus two build-only checks through run_single_scenario's v9-E2 rescale (~1 min per build)."""
from __future__ import annotations

import pytest

from tests.v12._build_helpers import SB_HK0_REF_TRL, design, probe
from scripts.paper_2.scenario_runner import _fixed_tes_power_mw

HK0_ASSET = {"power_to_energy_ratio": 1.0, "power_max_mw": 94.86, "delta_T_scenario_k": 27.47}    # as run_single_scenario leaves it
HK2_ASSET = {"power_to_energy_ratio": 1.0, "power_max_mw": 151.95, "delta_T_scenario_k": 44.0}


def test_bound_is_the_dT_scaled_line_limit_not_51_8():
    assert _fixed_tes_power_mw("tes_sb", HK0_ASSET, design(8, 146), "T") == pytest.approx(94.86)      # HK0: line limit binds
    assert _fixed_tes_power_mw("tes_sb", HK2_ASSET, design(8, 146), "T") == pytest.approx(146.0)      # HK2: P/E x E binds (146 < 151.95)
    assert _fixed_tes_power_mw("tes_sb", HK0_ASSET, design(8, 146, tes_power_mw=94.86), "T") == pytest.approx(94.86)
    assert _fixed_tes_power_mw("tes_sb", HK2_ASSET, design(8, 146, tes_power_mw=127.04), "T") == pytest.approx(127.04)   # SB-HK2-WP8 hub peak


@pytest.mark.parametrize("asset,p", [(HK0_ASSET, 94.87), (HK0_ASSET, 146.0), (HK2_ASSET, 146.1), (HK2_ASSET, 151.0)])
def test_value_above_the_dT_scaled_bound_is_refused(asset, p):
    with pytest.raises(ValueError, match="exceeds the physical bound"):
        _fixed_tes_power_mw("tes_sb", asset, design(8, 146, tes_power_mw=p), "T")


def test_stand_alone_fallback_scales_the_yaml_value_with_dT():
    """Asset without power_max_mw: yaml 51.8 MW (15 K) x dT/15 (never the bare 51.8 when dT is known)."""
    a = {"power_to_energy_ratio": 1.0, "delta_T_scenario_k": 27.47}
    assert _fixed_tes_power_mw("tes_sb", a, design(8, 146), "T") == pytest.approx(51.8 * 27.47 / 15.0, abs=1e-3)
    assert _fixed_tes_power_mw("tes_sb", {"power_to_energy_ratio": 1.0}, design(8, 146), "T") == pytest.approx(51.8)   # no dT known


def test_real_build_enforces_the_dT_scaled_cap_sb_hk0():
    """End to end through run_single_scenario's v9-E2 rescale: SB-HK0 hub, dT 27.47 K. v14 A5: the connection of every storage point is
    the uniform 50 MW (the dT-scaled line limit 94.86 MW stays the physical bound the uniform value is checked against)."""
    env = (f"CALION_REF_TRL_C={SB_HK0_REF_TRL}",)
    dflt = probe("SB-S1-HK0", design(8, 146), env=env)
    assert dflt["tes_sb_cap_power"] == pytest.approx(50.0, abs=0.01)                                 # default = uniform (was the bound 94.86)
    ok = probe("SB-S1-HK0", design(8, 146, tes_power_mw=50.0), env=env)
    assert ok["tes_sb_cap_power"] == pytest.approx(50.0, abs=0.01)
    bad = probe("SB-S1-HK0", design(8, 146, tes_power_mw=94.86), env=env)                             # within the line limit, but not uniform
    assert "uniform" in bad.get("exception", ""), bad
    assert "tes_sb_cap_power" not in bad                                                             # refused before any model exists


def test_real_build_enforces_the_dT_scaled_cap_sb_hk2():
    """SB-HK2: dT 44 K. 50 MW accepted, any other connection power refused (uniform, v14 A5)."""
    ok = probe("SB-S1-HK2", design(8, 146, tes_power_mw=50.0))
    assert ok["tes_sb_cap_power"] == pytest.approx(50.0)
    bad = probe("SB-S1-HK2", design(8, 146, tes_power_mw=150.0))
    assert "uniform" in bad.get("exception", ""), bad
