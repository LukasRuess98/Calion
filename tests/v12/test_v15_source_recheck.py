"""v15 B2 (2026-12-21): after-the-fact source limit check of the SB heat pump runs, no solver. Only the parts that need no model build."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import v15_source_recheck as rc  # noqa: E402
from calion.run import source_check as sc  # noqa: E402


def test_base_scenario_comes_from_the_runs_own_record(tmp_path, monkeypatch):
    monkeypatch.setattr(rc, "STAGE1", tmp_path)
    (tmp_path / "SB" / "SB-HK2-WP8-T146-hub").mkdir(parents=True)
    (tmp_path / "SB" / "SB-HK2-WP8-T146-hub" / "weg_ab.json").write_text(json.dumps({"scenario": "SB-S1-HK2"}), encoding="utf-8")
    assert rc.base_scenario("SB-HK2-WP8-T146-hub") == "SB-S1-HK2"
    assert rc.run_dir("SB-HK2-WP8-T146-hub") == tmp_path / "SB" / "SB-HK2-WP8-T146-hub" / "year" / "SB-HK2-WP8-T146-hub"


def test_runs_with_a_heat_pump_are_taken_from_the_run_table(tmp_path, monkeypatch):
    csv_dir = tmp_path / "docs" / "paper_2" / "agent_reports" / "v14"
    csv_dir.mkdir(parents=True)
    (csv_dir / "runs_v14.csv").write_text(
        "scenario_id,network,WP_MW\nSB-HK0-WP0-T0-none,stadtbach,0.0\nSB-HK0-WP8-T0-none,stadtbach,8.0\nMM-HK0-WP1-T0-none,memmingen,1.0\n", encoding="utf-8")
    monkeypatch.setattr(rc, "ROOT", tmp_path)
    assert rc.sb_wp8_runs() == ["SB-HK0-WP8-T0-none"]               # Memmingen has an air heat pump without a waste heat source limit


def test_the_check_fails_when_the_solved_heat_is_scaled_up_and_passes_at_the_limit():
    cop = np.full(24, 3.0)
    limit = np.full(24, 2.0)
    q_at_limit = limit / (1 - 1 / cop)                               # draw equals the limit exactly
    assert sc.classify(sc.evaporator_draw(q_at_limit, None, cop, None), limit)["status"] == "ok"
    bad = sc.classify(sc.evaporator_draw(1.02 * q_at_limit, None, cop, None), limit)
    assert bad["status"] == "source_fail" and bad["hours_over_limit"] == 24      # the negative control of the real runs (+2 %) fails the same way
