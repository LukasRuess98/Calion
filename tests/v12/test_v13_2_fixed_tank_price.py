"""v13.2 A1 (no solver, no licence): a FIXED tank is priced with the degressive curve (geometric_storage.py), not alpha*V+beta*N.

Model-level: the real Paper-2 model is built (build-only subprocess, one-week horizon) with the new and with the legacy tank
price; the objective's constant part is read back (fixed variables folded in). A week-horizon objective carries every annual
cost x 168/8760, so the tolerance is 1 EUR x 168/8760. Slow (~1 min per build, 10 builds): `pytest tests/v12/test_v13_2_fixed_tank_price.py`.
"""
from __future__ import annotations

import pytest

from tests.v12._build_helpers import WEEK_FACTOR, design, econ, ev, probe

@pytest.mark.parametrize("scen,net,key,hp,e", [("SB-S1-HK2", "SB", "tes_sb", 8, 146), ("MM-S1-HK2", "MM", "tes_main", 1, 14)])
def test_fixed_tank_objective_changes_by_exactly_the_degressive_annuity_difference(scen, net, key, hp, e):
    """Ziel_neu - Ziel_alt = Tank-Annuitaet_degressiv - Tank-Annuitaet_alt (a constant), deviation < 1 EUR, no solve."""
    new = probe(scen, design(hp, e))
    old = probe(scen, design(hp, e), mode="legacy")
    assert "exception" not in new and "exception" not in old, (new, old)
    p = econ(net, key)
    v = new[f"{key}_V_m3"]
    assert old[f"{key}_V_m3"] == pytest.approx(v)
    assert new[f"{key}_cap_power"] == pytest.approx(old[f"{key}_cap_power"])                 # same connection in both builds
    raw_deg = ev.tank_raw_degressive(p["c0"], p["v0"], p["b"], v, 1)
    raw_leg = ev.tank_raw_legacy(p["alpha"], p["beta"], v, 1)
    assert new[f"{key}_capex_raw"] == pytest.approx(raw_deg, abs=1e-6)                       # the model's tank price IS the curve
    d_obj = new["obj_constant"] - old["obj_constant"]
    want = (raw_deg - raw_leg) * p["f"] * WEEK_FACTOR                                          # new - old (negative: cheaper tank)
    assert d_obj == pytest.approx(want, abs=1.0 * WEEK_FACTOR), (d_obj, want)
    # nothing else of the objective moved: same linear part (operation), only the constant differs
    assert new["n_lin"] == old["n_lin"] and new["lin_coef_sum"] == pytest.approx(old["lin_coef_sum"], rel=1e-12)


def test_fixed_tank_price_is_the_investable_curve_at_the_same_volume():
    """Same function as the investable ladder: N * c0 * ((V/N)/v0)^b; no beta, no alpha."""
    p = econ("SB", "tes_sb")
    new = probe("SB-S1-HK2", design(8, 146))
    v = new["tes_sb_V_m3"]
    assert new["tes_sb_capex_raw"] == pytest.approx(p["c0"] * (v / p["v0"]) ** p["b"], rel=1e-12)
    assert new["tes_sb_capex_raw"] < 0.3 * (p["alpha"] * v + p["beta"])                          # 2.2-4.1x cheaper than the legacy form


def test_legacy_cost_model_keeps_alpha_beta_for_a_fixed_tank():
    """cost_model != degressive (legacy configs) keeps the old alpha*V + beta*N for a fixed tank."""
    new_lin = probe("SB-S1-HK2", design(8, 146), mode="legacy")
    p = econ("SB", "tes_sb")
    assert "tes_sb_capex_raw" not in new_lin                                                     # legacy form builds no named degressive Expression
    assert p["alpha"] == 1200.0 and p["beta"] == 100000.0


