"""v14-b (order 2026-12-10): the repeat of the LAST monthly block with a relaxed terminal SOC (weg_ab.month_sequence), without a solver.

The facts behind it (SB-HK0-WP8-T146-source, month 12): E_ref (January's E0) = 146.0 MWh = a FULL tank, the standing loss is 0.0273 MWh per hour, no charging is
possible in the last hour (heat pump minimum load vs waste heat limit) -> only E[end] <= E_ref is feasible: `ge` (as ordered) is tried first, `band` is the
fallback that can work. The default of everything else stays `eq`."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import scripts.paper_2.v12.weg_ab as wa  # noqa: E402


def make_args(**kw):
    a = dict(scenario="SB-S3-HK0", block_gap=1e-4, block_timelimit=3600, threads=16, lookahead_days=7, cap=0.25, second_pass="off", weak_gap=0.01,
             second_pass_timelimit=7200, block_mipfocus=1, last_block_retry="on", last_block_band_mwh=0.5, start_mode="full")
    a.update(kw)
    return SimpleNamespace(**a)


class Fake:
    """run_block replacement: month 12 is feasible only for the modes in `ok_modes` (None = the plain equality)."""

    def __init__(self, ok_modes, bad_month=12):
        self.ok_modes, self.bad_month, self.calls = ok_modes, bad_month, []

    def __call__(self, job, bargs, cpu_pool):
        mode = job["soc"].get("CALION_SOC_END_MODE")
        self.calls.append((job["month"], mode, job["soc"].get("CALION_SOC_END_TOL_MWH")))
        out = Path(job["out"])
        out.mkdir(parents=True, exist_ok=True)
        feasible = job["month"] != self.bad_month or mode in self.ok_modes
        (out / "block.out").write_text("feasible" if feasible else "infeasible attempt " + str(mode), encoding="utf-8")
        if not feasible:
            return dict(job, status="infeasible", obj=None, bound=None, gap=None, solve_s=None)
        d = out / job["run_id"]
        d.mkdir(exist_ok=True)
        return dict(job, status="optimal", obj=1.0, bound=1.0, gap=0.0, solve_s=1.0)


def run(tmp_path, monkeypatch, fake, **kw):
    monkeypatch.setattr(wa, "run_block", fake)
    monkeypatch.setattr(wa, "load_dump", lambda d: {"tes_sb_E0": {"None": 146.0}, "tes_sb_E": {str(n): 100.0 for n in range(1, 800)}})
    return wa.month_sequence(make_args(**kw), tmp_path, {"T_RL_ref_C": 61.5, "T_VL_mean_C": 99.9}, {"run_id": "x"}, (0, 1))


def test_default_every_block_uses_the_terminal_equality(tmp_path, monkeypatch):
    fake = Fake(ok_modes={None})
    rows, e_ref, tes, _ = run(tmp_path, monkeypatch, fake)
    assert len(rows) == 12 and not any(r.get("end_mode_retry") for r in rows)
    assert all(mode is None for _, mode, _ in fake.calls) and len(fake.calls) == 12          # no end mode anywhere, no repeat


def test_month_12_infeasible_with_eq_ge_is_tried_first_and_taken_if_feasible(tmp_path, monkeypatch):
    fake = Fake(ok_modes={"ge"})
    rows, *_ = run(tmp_path, monkeypatch, fake)
    assert [c for c in fake.calls if c[0] == 12] == [(12, None, None), (12, "ge", None)]
    assert rows[-1]["end_mode"] == "ge" and rows[-1]["end_mode_retry"] is True
    assert (tmp_path / "months" / "m12" / "block_eq_infeasible.out").read_text(encoding="utf-8").startswith("infeasible attempt None")
    assert all(not r.get("end_mode_retry") for r in rows[:-1])                              # only the last block


def test_ge_infeasible_too_then_band_with_the_tolerance(tmp_path, monkeypatch):
    fake = Fake(ok_modes={"band"})                                                          # the real case: only E[end] <= E_ref is feasible
    rows, *_ = run(tmp_path, monkeypatch, fake, last_block_band_mwh=0.5)
    assert [c for c in fake.calls if c[0] == 12] == [(12, None, None), (12, "ge", None), (12, "band", "0.5")]
    assert rows[-1]["end_mode"] == "band"
    assert (tmp_path / "months" / "m12" / "block_ge_infeasible.out").exists()               # the evidence of every failed attempt stays


def test_nothing_feasible_stops_like_before(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="month 12: block without a solution"):
        run(tmp_path, monkeypatch, Fake(ok_modes=set()))


def test_other_months_and_the_off_switch_are_never_repeated(tmp_path, monkeypatch):
    fake = Fake(ok_modes={"ge", "band"}, bad_month=5)
    with pytest.raises(SystemExit, match="month 5: block without a solution"):
        run(tmp_path, monkeypatch, fake)
    assert all(mode is None for _, mode, _ in fake.calls)                                   # month 5 got no relaxed repeat
    fake = Fake(ok_modes={"ge", "band"})
    with pytest.raises(SystemExit, match="month 12: block without a solution"):
        run(tmp_path / "off", monkeypatch, fake, last_block_retry="off")
    assert [c for c in fake.calls if c[0] == 12] == [(12, None, None)]


def test_year_model_environment_never_carries_the_end_mode():
    src = (ROOT / "scripts" / "paper_2" / "v12" / "weg_ab.py").read_text(encoding="utf-8")
    year = src[src.index("def year_solve"):]
    assert '"CALION_SOC_END_MODE"' in year[:year.index("subprocess.Popen")]                 # popped from the year environment
