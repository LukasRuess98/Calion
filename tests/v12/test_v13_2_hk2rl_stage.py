"""v13.2 C2 (no solver, no licence): the HK2-RL stages are ADDITIVE and consistent.

(1) every stage / scenario that existed at the Stufe-1c tag is unchanged in scenarios.yaml, (2) HK2RL40/35 = the HK2 stage except the
return temperature, floor T_VL >= T_RL + 15 K holds, (3) one build-only check through the runner: return 40 degC drives the store dT
(49 K), hence the tank volume of the 146 MWh store (V ~ 1/dT) and the connection bound.
"""
from __future__ import annotations

import subprocess

import pytest
import yaml

from tests.v12._build_helpers import ROOT, design, probe

TAG = "p2-v12-stufe1c"
NEW_STAGES = ("HK2RL40", "HK2RL35")
# SB-S1-HK2RL35 (hub site of the RL35 stage, B5) was added additively on 2026-12-10 (tag p2-v14-freeze-b); every scenario of the Stufe-1c tag is still identical
NEW_SCEN = ("SB-S0-HK2RL40", "SB-S0-HK2RL35", "SB-S3-HK2RL40", "SB-S3-HK2RL35", "SB-S1-HK2RL35")


def _cfg(text: str) -> dict:
    return yaml.safe_load(text)


@pytest.fixture(scope="module")
def now_and_tag():
    now = _cfg((ROOT / "configs" / "paper_2" / "scenarios.yaml").read_text(encoding="utf-8"))
    r = subprocess.run(["git", "show", f"{TAG}:configs/paper_2/scenarios.yaml"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        pytest.skip(f"tag {TAG} not available")
    return now, _cfg(r.stdout)


def test_existing_stages_and_scenarios_are_unchanged(now_and_tag):
    now, old = now_and_tag
    for net, stages in old["heat_curve_stages"].items():
        for name, st in stages.items():
            assert now["heat_curve_stages"][net][name] == st, (net, name)
    new_by_id = {s["id"]: s for s in now["scenarios"]}
    for s in old["scenarios"]:
        assert new_by_id[s["id"]] == s, s["id"]
    assert set(new_by_id) - {s["id"] for s in old["scenarios"]} == set(NEW_SCEN)
    for k in old:                                                    # every other top-level section untouched
        if k not in ("heat_curve_stages", "scenarios"):
            assert now[k] == old[k], k


def test_new_stages_are_hk2_with_a_lowered_return(now_and_tag):
    now, _ = now_and_tag
    sb = now["heat_curve_stages"]["stadtbach"]
    assert {n for n in sb} >= {"HK0", "HK1", "HK2", *NEW_STAGES}
    assert "HK2RL40" not in now["heat_curve_stages"]["memmingen"]        # Stadtbach only (order decision 4)
    for name, rl in (("HK2RL40", 40.0), ("HK2RL35", 35.0)):
        st = sb[name]
        same = {k: v for k, v in sb["HK2"].items() if k not in ("T_RL_c", "description")}
        assert {k: v for k, v in st.items() if k not in ("T_RL_c", "description")} == same         # supply = HK2 heat curve
        assert st["T_RL_c"] == rl and st["T_VL_min_c"] >= st["T_RL_c"] + 15.0                       # floor T_VL >= T_RL + 15 K
    assert sb["HK2"]["T_RL_c"] == 45.0


def test_new_scenarios_mirror_their_hk2_counterparts(now_and_tag):
    now, _ = now_and_tag
    by = {s["id"]: s for s in now["scenarios"]}
    for rl in ("RL40", "RL35"):
        for base in ("S0", "S3"):
            new, ref = by[f"SB-{base}-HK2{rl}"], by[f"SB-{base}-HK2"]
            assert new["heat_curve_stage"] == f"HK2{rl}"
            for k in set(ref) - {"id", "heat_curve_stage", "description"}:
                assert new[k] == ref[k], (new["id"], k)
            assert set(new) == set(ref)


def test_real_build_rl40_drives_store_dT_volume_and_bound():
    """SB-S3-HK2RL40, source, 8 MW, 146 MWh: dT_TES 49 K -> V = V_HK2 x 44/49; connection = the uniform 50 MW of v14 A5 (was min(146, 169.21) = 146)."""
    hk2 = probe("SB-S3-HK2", design(8, 146, "source"))
    rl40 = probe("SB-S3-HK2RL40", design(8, 146, "source"))
    assert "exception" not in rl40, rl40
    assert rl40["tes_sb_V_m3"] == pytest.approx(hk2["tes_sb_V_m3"] * 44.0 / 49.0, rel=2e-3)
    assert rl40["tes_sb_cap_power"] == pytest.approx(50.0)
    big = probe("SB-S3-HK2RL40", design(8, 146, "source", tes_power_mw=150.0))                       # not the uniform connection power -> refused
    assert "uniform" in big.get("exception", ""), big
