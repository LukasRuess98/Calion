"""v15 (2026-12-17): evaluation of the +-30 % Memmingen variants, no solver: the formulas are those of the end table, run on the points of one variant."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v15_sens_eval as se  # noqa: E402

REAL = (ROOT / "output" / "v14" / "stufe1" / "MM" / "MM-HK0-WP0-T14-hub" / "year").exists()


def test_variant_points_are_mapped_to_the_base_ids_and_missing_ones_are_listed():
    allruns = {"MM-HK0-WP0-T0-none": {"x": 1}, "MM-HK0-WP0-T0-none-plus30": {"x": 2}, "MM-HK0-WP0-T14-hub-plus30": {"x": 3}}
    runs, missing = se.variant_runs(allruns, "HK0", "plus30")
    assert missing == [] and runs["MM-HK0-WP0-T0-none"]["x"] == 2 and runs["MM-HK0-WP0-T14-hub"]["variant_run_id"] == "MM-HK0-WP0-T14-hub-plus30"
    runs, missing = se.variant_runs(allruns, "HK0", "minus30")
    assert runs == {} and missing == ["MM-HK0-WP0-T0-none-minus30", "MM-HK0-WP0-T14-hub-minus30"]
    runs, missing = se.variant_runs(allruns, "HK0", "base")                          # the base needs its hub point too
    assert list(runs) == ["MM-HK0-WP0-T0-none"] and missing == ["MM-HK0-WP0-T14-hub"]


@pytest.mark.skipif(not REAL, reason="Memmingen result files not on this machine")
def test_the_base_rows_reproduce_the_end_table():
    rows = {(r["HK"], r["variant"]): r for r in se.evaluate()}
    end = {(r["HK"], r["site"], r["WP_MW"]): r for r in csv.DictReader(open(se.OUT / "endtabelle_mm.csv", encoding="utf-8"))}
    for hk in ("HK0", "HK2"):
        a, e = rows[(hk, "base")], end[(hk, "hub", "0")]
        assert a["S_T_lo"] == pytest.approx(float(e["S_T_lo"])) and a["S_T_hi"] == pytest.approx(float(e["S_T_hi"]))
        assert a["B_lo"] == pytest.approx(float(e["B_lo"]))
        assert a["annual_heat_check"] and a["balance_ok"]


def test_variant_rows_are_looked_up_under_their_real_run_id(monkeypatch):
    """Regression 2026-12-17: the variant rows carry the base id as key; the run directory must be read under variant_run_id."""
    seen = []
    monkeypatch.setattr(se, "_TES_INFO", lambda run: seen.append(run["scenario_id"]) or {})
    base = {"scenario_id": "MM-HK0-WP0-T14-hub", "source_dir": "x"}
    se._tes_info_variant(dict(base, variant_run_id="MM-HK0-WP0-T14-hub-plus30"))
    se._tes_info_variant(base)
    assert seen == ["MM-HK0-WP0-T14-hub-plus30", "MM-HK0-WP0-T14-hub"]
