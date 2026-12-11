"""v14 A4 (audit, read only): every generator and channel of both networks carries the limits the audit table
(docs/paper_2/agent_reports/v14/tables/a4_audit.md) lists, so that no channel can bypass one.
Config level, no solver. The constraint behaviour itself is tested in test_a2_source_limit.py / test_b6_hp_default_channel.py."""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
CFG = {"SB": ROOT / "configs" / "paper_2" / "Stadtbach_topo.yaml", "MM": ROOT / "configs" / "paper_2" / "Memmingen_P2_base.yaml"}


def _assets(net: str) -> dict:
    return yaml.safe_load(CFG[net].read_text(encoding="utf-8"))["assets"]


@pytest.mark.parametrize("net", ["SB", "MM"])
def test_every_heat_pump_carries_a_source_limit_column(net):
    hps = {k: a for k, a in _assets(net).items() if a.get("type") == "heat_pump"}
    assert hps
    for k, a in hps.items():
        if a.get("air_source"):
            # v15 F2 (order 2026-12-11): the Memmingen heat pump is an air-to-water heat pump -- no waste-heat series, no source limit by decision
            # (only the installed capacity limits it); its COP source is the outdoor temperature (heat_pumps.cop.air_source_regression)
            assert net == "MM" and not a.get("wrg_capacity_column") and not a.get("wrg_source_column"), f"{net} {k}"
            continue
        assert a.get("wrg_capacity_column"), f"{net} {k}: without wrg_capacity_column the heat pump has NO source limit"
        assert a.get("wrg_source_column"), f"{net} {k}: without wrg_source_column the COP has no source temperature"


@pytest.mark.parametrize("net", ["SB", "MM"])
def test_every_generator_has_a_power_limit(net):
    for k, a in _assets(net).items():
        if a.get("type") in ("thermal_generator", "p2h", "heat_pump"):
            inv = a.get("investment") or {}
            cap = max(float(a.get("capacity_mw") or 0.0), float(inv.get("capacity_max_mw") or 0.0))
            assert cap > 0.0, f"{net} {k}: no power limit"
            if inv.get("enabled"):
                assert inv.get("capacity_max_mw") is not None, f"{net} {k}: investable without capacity_max_mw"


@pytest.mark.parametrize("net,key", [("SB", "tes_sb"), ("MM", "tes_main")])
def test_every_storage_has_a_connection_power_decision(net, key):
    import scripts.paper_2.scenario_runner as sr
    pa = sr._read_storage_geometry_yaml()["per_asset"][key]
    assert pa.get("uniform_power_mw"), f"{net} {key}: no uniform connection power (v14 A5)"


def test_default_channel_is_off_without_environment():
    import inspect
    from calion.models.blocks import heat_pump
    src = inspect.getsource(heat_pump)
    assert 'environ.get("CALION_HP_DEFAULT_CHANNEL", "off")' in src
