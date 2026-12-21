"""Tests for the v16 figure data helpers (no solver): interval arithmetic, verdict, anonymisation scan, R2 abort."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "paper_2" / "figures_v16"))
import _data_v16 as dv  # noqa: E402


def test_iv_diff_is_difference_of_intervals():
    assert dv.iv_diff(10, 12, 3, 4) == (6, 9)
    lo, hi = dv.iv_diff(5, 6, 5, 6)             # an interval against itself contains zero
    assert lo < 0 < hi


def test_verdict_zero_inside_is_not_resolved():
    assert dv.verdict(1.0, 2.0) == "resolved"
    assert dv.verdict(-2.0, -1.0) == "resolved"
    assert dv.verdict(-1.0, 2.0) == "not resolved"


@pytest.mark.parametrize("text,hit", [("Stadtbach map", "stadtbach"), ("node j_12", "j_"), ("MAN waste heat", "man"), ("GT-Ost", "gt-ost"),
                                      ("C:/Users/x/file.py", "users")])
def test_forbidden_terms_found(text, hit):
    assert hit in dv.forbidden_hits(text)


@pytest.mark.parametrize("text", ["manual", "available", "hub TES", "HP-coupled TES", "object_id", "DHN-A", "GCHP, WI, GT, BCHP, GB, EB"])
def test_forbidden_terms_not_flagged_inside_words(text):
    assert dv.forbidden_hits(text) == []


def test_run_table_has_only_ok_or_imprecise():
    runs = dv.load_runs()                        # aborts (SystemExit) on any other status
    assert set(runs["point_status"]) <= set(dv.OK_STATUS)
    assert len(runs) == 44


def test_r2_aborts_on_other_status(monkeypatch, tmp_path):
    d = pd.read_csv(dv.RUNS_CSV)
    d.loc[0, "point_status"] = "failed"
    p = tmp_path / "r.csv"
    d.to_csv(p, index=False)
    monkeypatch.setattr(dv, "RUNS_CSV", p)
    with pytest.raises(SystemExit):
        dv.load_runs()
