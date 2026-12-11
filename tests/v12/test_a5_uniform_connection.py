"""v14 A5: ONE storage connection power per network for every storage point (hub and source site alike).

SB 50 MW; MM 4.8 MW (the same C-rate: 50 MW / 146 MWh x 14 MWh = 4.79 MW). The used peak is priced afterwards (variant ii).
Pure-function tests plus build-only checks through run_single_scenario (no solver, no licence)."""
from __future__ import annotations

from pathlib import Path

import pytest

from scripts.paper_2.scenario_runner import _fixed_tes_power_mw, _read_storage_geometry_yaml
from tests.v12._build_helpers import SB_HK0_REF_TRL, design, probe

SB = {"power_to_energy_ratio": 1.0, "power_max_mw": 94.86, "delta_T_scenario_k": 27.47, "uniform_power_mw": 50.0}
MM = {"power_to_energy_ratio": 0.25, "uniform_power_mw": 4.8}


def test_yaml_carries_the_uniform_value_of_both_networks():
    pa = _read_storage_geometry_yaml()["per_asset"]
    assert pa["tes_sb"]["uniform_power_mw"] == 50.0 and pa["tes_main"]["uniform_power_mw"] == 4.8
    assert pa["tes_main"]["uniform_power_mw"] == pytest.approx(50.0 / 146.0 * 14.0, rel=2e-3)        # the same C-rate


@pytest.mark.parametrize("site", ["hub", "source"])
def test_default_and_explicit_value_are_the_uniform_one(site):
    assert _fixed_tes_power_mw("tes_sb", SB, design(8, 146, site), "T") == 50.0
    assert _fixed_tes_power_mw("tes_sb", SB, design(8, 146, site, tes_power_mw=50.0), "T") == 50.0
    assert _fixed_tes_power_mw("tes_main", MM, design(1, 14, site), "T") == 4.8                      # above ratio x E = 3.5: not applied
    assert _fixed_tes_power_mw("tes_main", MM, design(1, 14, site, tes_power_mw=4.8), "T") == 4.8


@pytest.mark.parametrize("asset,cfg,e,p", [("tes_sb", SB, 146, 24.94), ("tes_sb", SB, 146, 94.86), ("tes_sb", SB, 146, 50.5),
                                           ("tes_main", MM, 14, 3.5), ("tes_main", MM, 14, 4.9)])
def test_any_other_value_is_refused(asset, cfg, e, p):
    with pytest.raises(ValueError, match="uniform"):
        _fixed_tes_power_mw(asset, cfg, design(1, e, tes_power_mw=p), "T")


def test_the_named_exception_allows_100_mw_but_only_with_the_flag():
    """v15 C3 (author 2026-12-11): the 100 MW point carries `uniform_power_exception: true`; without the flag 100 MW stays refused."""
    sb2 = dict(SB, power_max_mw=151.95, delta_T_scenario_k=44.0)          # the HK2 line limit (dT-scaled), 100 MW fits under it
    d = design(1, 146, "hub", tes_power_mw=100.0)
    with pytest.raises(ValueError, match="uniform"):
        _fixed_tes_power_mw("tes_sb", sb2, d, "T")
    assert _fixed_tes_power_mw("tes_sb", sb2, dict(d, uniform_power_exception=True), "T") == 100.0
    assert _fixed_tes_power_mw("tes_sb", sb2, dict(d, uniform_power_exception=True, tes_power_mw=50.0), "T") == 50.0   # flag alone changes nothing
    with pytest.raises(ValueError, match="exceeds the physical bound"):                                               # the line limit still applies
        _fixed_tes_power_mw("tes_sb", dict(SB, power_max_mw=90.0), dict(d, uniform_power_exception=True), "T")
    with pytest.raises(ValueError, match="uniform_power_exception"):                                                  # loader: flag needs a value
        import os, tempfile, yaml
        from scripts.paper_2.scenario_runner import _load_fixed_design
        f = Path(tempfile.mkdtemp()) / "d.yaml"
        f.write_text(yaml.safe_dump(dict(run_id="x", hp_mw=0, ek_mw=0, tes_mwh=146, tes_site="hub", uniform_power_exception=True)), encoding="utf-8")
        os.environ["CALION_FIXED_DESIGN"] = str(f)
        try:
            _load_fixed_design()
        finally:
            os.environ.pop("CALION_FIXED_DESIGN", None)


def test_the_100mw_design_file_carries_the_flag_and_the_real_build_gets_100_mw(tmp_path):
    from scripts.paper_2 import v14_designs as vd
    import yaml
    f = vd.write_100mw(tmp_path)
    d = yaml.safe_load(f.read_text(encoding="utf-8"))
    assert d["tes_power_mw"] == 100.0 and d["uniform_power_exception"] is True and d["tes_site"] == "hub" and d["tes_mwh"] == 146.0
    got = probe("SB-S1-HK2", d, env=("CALION_REF_TRL_C=51.0",))
    assert got["tes_sb_cap_power"] == pytest.approx(100.0)


def test_the_line_limit_still_bounds_the_uniform_value():
    with pytest.raises(ValueError, match="exceeds the physical bound"):
        _fixed_tes_power_mw("tes_sb", dict(SB, power_max_mw=40.0), design(8, 146), "T")


def test_real_build_sb_hub_and_source_have_the_same_connection():
    env = (f"CALION_REF_TRL_C={SB_HK0_REF_TRL}",)
    hub = probe("SB-S1-HK0", design(8, 146, "hub"), env=env)
    src = probe("SB-S3-HK0", design(8, 146, "source"), env=env)
    assert hub["tes_sb_cap_power"] == src["tes_sb_cap_power"] == pytest.approx(50.0)


def test_real_build_mm_hub_and_source_have_the_same_connection():
    hub = probe("MM-S1-HK0", design(1, 14, "hub"), env=("CALION_REF_TRL_C=63.6", "CALION_DIAGNOSTIC_ALLOW_GAPS=1"))
    src = probe("MM-S3-HK0", design(1, 14, "source"), env=("CALION_REF_TRL_C=63.6", "CALION_DIAGNOSTIC_ALLOW_GAPS=1"))
    assert "exception" not in hub and "exception" not in src, (hub, src)
    assert hub["tes_main_cap_power"] == src["tes_main_cap_power"] == pytest.approx(4.8)
