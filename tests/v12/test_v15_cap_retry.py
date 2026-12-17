"""v15 (2026-12-16): a monthly block that is infeasible under the peak cap is repeated ONCE with the retry cap (weg_ab.month_sequence --cap-retry), without a solver.

The facts behind it (MM-HK2-WP1-T14-source, month 1): the cap of the hub point's Weg-A result (0.0127 MW) makes the block of the source design infeasible (probe on the written
model: infeasible in 2 s at P_buy_peak <= 0.0127, feasible at 0.25). Default (no option) stays exactly as before, so the Stadtbach points are unchanged."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import scripts.paper_2.v12.weg_ab as wa  # noqa: E402


def make_args(**kw):
    a = dict(scenario="MM-S3-HK2", block_gap=1e-4, block_timelimit=3600, threads=16, lookahead_days=7, cap=0.0127, second_pass="off", weak_gap=0.01,
             second_pass_timelimit=7200, block_mipfocus=1, last_block_retry="on", last_block_band_mwh=0.5, start_mode="full")
    a.update(kw)
    return SimpleNamespace(**a)


class Fake:
    """run_block replacement: the months in `bad_months` are infeasible under any cap below `needs` [MW]."""

    def __init__(self, bad_months, needs=0.25, month12_modes=None):
        self.bad_months, self.needs, self.calls, self.month12_modes = set(bad_months), needs, [], month12_modes

    def __call__(self, job, bargs, cpu_pool):
        self.calls.append((job["month"], job["cap"], job["soc"].get("CALION_SOC_END_MODE")))
        out = Path(job["out"])
        out.mkdir(parents=True, exist_ok=True)
        ok = job["month"] not in self.bad_months or job["cap"] >= self.needs
        if job["month"] == 12 and self.month12_modes is not None:
            ok = ok and job["soc"].get("CALION_SOC_END_MODE") in self.month12_modes
        (out / "block.out").write_text(f"feasible cap {job['cap']}" if ok else f"infeasible attempt cap {job['cap']}", encoding="utf-8")
        if not ok:
            return dict(job, status="infeasible", obj=None, bound=None, gap=None, solve_s=None)
        (out / job["run_id"]).mkdir(exist_ok=True)
        return dict(job, status="optimal", obj=1.0, bound=1.0, gap=0.0, solve_s=1.0)


def run(tmp_path, monkeypatch, fake, **kw):
    monkeypatch.setattr(wa, "run_block", fake)
    monkeypatch.setattr(wa, "load_dump", lambda d: {"tes_main_E0": {"None": 14.0}, "tes_main_E": {str(n): 10.0 for n in range(1, 800)}})
    return wa.month_sequence(make_args(**kw), tmp_path, {"T_RL_ref_C": 51.0, "T_VL_mean_C": 71.3}, {"run_id": "x"}, (0, 1))


def test_without_the_option_an_infeasible_block_stops_like_before(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="month 1: block without a solution"):
        run(tmp_path, monkeypatch, Fake({1}))


def test_option_off_means_no_repeat_anywhere(tmp_path, monkeypatch):
    fake = Fake(set())
    rows, *_ = run(tmp_path, monkeypatch, fake, cap_retry=None)
    assert len(rows) == 12 and len(fake.calls) == 12 and all(c[1] == 0.0127 for c in fake.calls)
    assert not any(r.get("cap_retry") for r in rows)


def test_infeasible_month_is_repeated_once_with_the_retry_cap(tmp_path, monkeypatch):
    fake = Fake({1})
    rows, *_ = run(tmp_path, monkeypatch, fake, cap_retry=0.25)
    assert [c[:2] for c in fake.calls if c[0] == 1] == [(1, 0.0127), (1, 0.25)]
    assert rows[0]["cap_retry"] == 0.25 and rows[0]["cap"] == 0.25
    assert all(not r.get("cap_retry") and r["cap"] == 0.0127 for r in rows[1:])             # the next months start again under the point's own cap
    assert [c[:2] for c in fake.calls if c[0] == 2] == [(2, 0.0127)]
    assert (tmp_path / "months" / "m01" / "block_cap_infeasible.out").read_text(encoding="utf-8") == "infeasible attempt cap 0.0127"   # evidence stays


def test_a_feasible_block_is_never_repeated(tmp_path, monkeypatch):
    fake = Fake({3}, needs=0.25)
    rows, *_ = run(tmp_path, monkeypatch, fake, cap_retry=0.25)
    assert sum(1 for c in fake.calls if c[0] == 3) == 2 and sum(1 for c in fake.calls if c[0] == 4) == 1 and len(fake.calls) == 13
    assert [r["month"] for r in rows if r.get("cap_retry")] == [3]


def test_retry_cap_not_above_the_point_cap_does_nothing(tmp_path, monkeypatch):
    with pytest.raises(SystemExit, match="month 1: block without a solution"):
        run(tmp_path, monkeypatch, Fake({1}, needs=1.0), cap_retry=0.0127)                   # not larger -> no repeat


def test_still_infeasible_with_the_retry_cap_stops(tmp_path, monkeypatch):
    fake = Fake({1}, needs=5.0)
    with pytest.raises(SystemExit, match="month 1: block without a solution"):
        run(tmp_path, monkeypatch, fake, cap_retry=0.25)
    assert [c[:2] for c in fake.calls] == [(1, 0.0127), (1, 0.25)]                           # exactly one repeat


def test_month_12_terminal_retry_still_works_after_a_cap_retry(tmp_path, monkeypatch):
    fake = Fake({12}, needs=0.25, month12_modes={"ge"})
    rows, *_ = run(tmp_path, monkeypatch, fake, cap_retry=0.25)
    assert [c for c in fake.calls if c[0] == 12] == [(12, 0.0127, None), (12, 0.25, None), (12, 0.25, "ge")]
    assert rows[-1]["end_mode"] == "ge" and rows[-1]["cap"] == 0.25


# ───────────── the command line the queue gives weg_ab (v15 2026-12-17) ─────────────
import scripts.paper_2.v12.v14_queue as vq  # noqa: E402


def _calls(tmp_path, monkeypatch, p):
    cmds = []
    monkeypatch.setattr(vq.subprocess, "run", lambda cmd, **kw: (cmds.append(cmd), SimpleNamespace(returncode=0))[1])
    monkeypatch.setattr(vq, "runs_log", lambda: None)
    monkeypatch.setattr(vq, "_restore_first_pass", lambda work: None)
    monkeypatch.setattr(vq, "_licence_refused", lambda work, t0: False)
    vq.run_sb(dict(p, work=str(tmp_path / "work")), "16-31")
    return cmds


def _point(**kw):
    return dict({"run_id": "X", "part": "C2", "hk": "HK2", "scenario": "MM-S3-HK2", "design": "d.yaml", "env": {}}, **kw)


def test_mm_source_point_with_cap_retry_starts_from_binaries_with_focus_2(tmp_path, monkeypatch):
    cmds = _calls(tmp_path, monkeypatch, _point(mm=True, cap=0.0127, cap_retry=0.25))
    assert len(cmds) == 1
    c = cmds[0]
    assert c[c.index("--start-mode") + 1] == "binaries" and c[c.index("--year-mipfocus") + 1] == "2" and c[c.index("--cap-retry") + 1] == "0.25"
    assert c[c.index("--cap") + 1] == "0.0127"


def test_stadtbach_point_gets_no_new_option(tmp_path, monkeypatch):
    cmds = _calls(tmp_path, monkeypatch, _point(scenario="SB-S1-HK2", hk="HK2"))
    assert "--year-mipfocus" not in cmds[0] and "--cap-retry" not in cmds[0]
    assert cmds[0][cmds[0].index("--start-mode") + 1] == "binaries"                      # HK2 Stadtbach: binaries directly, as before


def test_stadtbach_hk0_still_tries_the_full_start_first(tmp_path, monkeypatch):
    cmds = _calls(tmp_path, monkeypatch, _point(scenario="SB-S3-HK0", hk="HK0"))
    assert cmds[0][cmds[0].index("--start-mode") + 1] == "full"


def test_mm_source_point_with_weg_a_source_runs_mm_wega_and_never_asks_for_the_cap(tmp_path, monkeypatch):
    cmds = []
    monkeypatch.setattr(vq.subprocess, "run", lambda cmd, **kw: (cmds.append(cmd), SimpleNamespace(returncode=0))[1])
    monkeypatch.setattr(vq, "runs_log", lambda: None)
    monkeypatch.setattr(vq, "_licence_refused", lambda work, t0: False)
    monkeypatch.setattr(vq, "mm_cap", lambda p: (_ for _ in ()).throw(AssertionError("the peak cap belongs to Weg AB only")))
    monkeypatch.setattr(vq, "mm_seed", lambda p: None)
    p = dict(_point(mm=True, site="source", weg_a_source=True), work=str(tmp_path / "w"))
    vq.run_mm(p, "16-31")
    assert len(cmds) == 1 and cmds[0][1].endswith("mm_wega.py") and cmds[0][cmds[0].index("--mipfocus") + 1] == "2"


def test_mm_source_point_without_the_switch_still_goes_to_weg_ab(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(vq, "mm_cap", lambda p: (0.0127, "hub"))
    monkeypatch.setattr(vq, "run_sb", lambda p, cpus: seen.append(p))
    vq.run_mm(dict(_point(mm=True, site="source"), work=str(tmp_path / "w")), "16-31")
    assert seen and seen[0]["cap"] == 0.0127
