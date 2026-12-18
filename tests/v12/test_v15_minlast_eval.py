"""v15 (2026-12-18): evaluation of the gas boiler minimum load 0 % sensitivity, no solver."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v15_minlast_eval as ml  # noqa: E402


def test_share_of_the_base_value_that_hangs_on_the_minimum_load():
    s = ml.share_interval({"S_T_lo": 8.0, "S_T_hi": 10.0}, {"S_T_lo": 1.0, "S_T_hi": 2.0})
    assert s == pytest.approx((0.75, 0.9))                          # corners: (8-2)/8, (8-1)/8, (10-2)/10, (10-1)/10 -> min 0.75, max 0.9
    assert ml.share_interval({"S_T_lo": -1.0, "S_T_hi": 3.0}, {"S_T_lo": 0.0, "S_T_hi": 1.0}) is None   # base value not certainly positive


def test_pending_variant_rows_are_listed_not_invented():
    md = ml.markdown([{"HK": "HK0", "variant": "minlast0", "missing": ["MM-HK0-WP0-T0-none-minlast0"]}])
    assert "ausstehend" in md and "MM-HK0-WP0-T0-none-minlast0" in md


def test_the_variant_is_registered_in_the_sens_evaluation():
    import v15_sens_eval as se
    assert se.VARIANTS == ("base", "plus30", "minus30") and se.EXPECTED_GWH["minlast0"] == se.EXPECTED_GWH["base"]
    runs, missing = se.variant_runs({"MM-HK0-WP0-T0-none-minlast0": {"x": 1}}, "HK0", "minlast0")
    assert runs["MM-HK0-WP0-T0-none"]["variant_run_id"] == "MM-HK0-WP0-T0-none-minlast0" and missing == ["MM-HK0-WP0-T14-hub-minlast0"]


def test_overhang_goes_to_the_biomass_plant_not_into_a_dump():
    import pandas as pd
    import yaml
    import v15_mm_mechanismus as mm
    P = mm.plant_params(yaml.safe_load(mm.CFG.read_text(encoding="utf-8")))
    cols = ["Q_demand_total_MW", "Q_loss_total_MW", "Q_gasboiler_MW", "Q_biomass_MW", "Q_chp_MW", "Q_hp_total_MW", "Q_ek_MW", "Q_storage_charge_MW", "Q_storage_discharge_MW"]
    # need 3.9 MW (3.6 + 0.3), CHP 0.2: biomass could deliver 3.3 and the boiler 0.4 (shortfall) -> forced to 1.3: overhang 0.9, biomass lowered to 2.4
    h = pd.DataFrame([dict(Q_demand_total_MW=3.6, Q_loss_total_MW=0.3, Q_gasboiler_MW=1.3, Q_biomass_MW=2.4, Q_chp_MW=0.2)] + [dict(Q_demand_total_MW=2.0, Q_loss_total_MW=0.3, Q_biomass_MW=2.1, Q_chp_MW=0.2)]).fillna(0.0)
    for c in cols:
        if c not in h:
            h[c] = 0.0
    d = ml.overhang_destination(h, P)
    assert d["hours"] == 1 and d["overhang_MWh"] == pytest.approx(0.9) and d["biomass_cut_MWh"] == pytest.approx(0.9) and d["imbalance_MWh"] == pytest.approx(0.0, abs=1e-9)
    h2 = h.copy()
    h2["Q_loss_total_MW"] = [0.35, 0.3]
    d2 = ml.overhang_destination(h, P, h2)
    assert d2["dloss_boiler_hours_MWh"] == pytest.approx(-0.05) and d2["dloss_all_MWh"] == pytest.approx(-0.05)
