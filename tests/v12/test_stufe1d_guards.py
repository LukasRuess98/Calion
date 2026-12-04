"""The two protection rules for SB computations on the shared machine (author 2026-12-04): (a) never a third computation,
(b) below the free-memory limit a year step waits."""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12 import run_guards as g  # noqa: E402
from scripts.paper_2.v12 import year_step_guard as yg  # noqa: E402

PY = r'"C:\Program Files\Python311\python.exe"'


def test_limits_ram_and_commit():
    assert g.MIN_FREE_RAM_GB == 50.0 and g.MAX_COMPUTATIONS == 2
    assert not g.enough(49.9, 200.0)                      # the author's rule: below 50 GB RAM wait
    assert not g.enough(54.7, 12.3)                       # 2026-12-03 14:52: RAM fine, commit exhausted -> the year step died
    assert g.enough(50.0, 50.0)


def test_wait_needs_three_good_readings_in_a_row():
    readings = iter([(40, 200), (60, 40), (60, 60), (60, 60), (45, 60), (60, 60), (60, 60), (60, 60)])
    slept = []
    r = g.wait_for_memory(log=lambda s: None, read=lambda: next(readings), sleep=slept.append)
    assert r["readings"] == 8 and len(slept) == 7 and r["reading_at_start_GB"] == [60, 60]
    assert r["short_readings"] == 3 and r["wait_start"] <= r["wait_end"]


def test_a_driver_and_its_runner_are_one_computation():
    procs = [(1, 0, PY + " scripts/paper_2/v12/stufe1d_queue.py"),
             (2, 1, PY + " scripts/paper_2/v12/weg_ab.py --scenario A"), (3, 2, PY + " -m scripts.paper_2.scenario_runner -s A"),
             (4, 1, PY + " scripts/paper_2/v12/weg_ab.py --scenario B"),
             (5, 99, PY + " -m scripts.paper_2.scenario_runner -s C")]          # a runner nobody of the drivers owns
    assert g.count_computations(procs) == 3
    assert g.count_computations(procs[:4]) == 2
    assert g.count_computations(procs[:1]) == 0


def test_rule_a_no_third_computation():
    idle_a = "... lane A: queue empty -- slot A idle"
    assert g.free_slot(2, idle_a, True) is None                            # two running: never, whatever the log says
    assert g.free_slot(1, "SB x done rc=0", True) is None                  # lane between two points is NOT free
    assert g.free_slot(1, idle_a, True) == "0-15"
    assert g.free_slot(0, "slot B idle", True) == "16-31"
    assert g.free_slot(1, "", False) == "16-31" and g.free_slot(2, "", False) is None


def test_every_year_step_of_a_new_driver_waits_first():
    src = (ROOT / "scripts" / "paper_2" / "v12" / "weg_ab.py").read_text(encoding="utf-8")
    gate = src.index('res["year_memory_gate"] = wait_for_memory(')
    call = src.index("log, rc, t_year = year_solve(args, work, stitched, cpu_group)")
    assert gate < call and src.count("year_solve(args,") == 2               # the definition and this one call


class FakeProc:
    pid = 4711

    def __init__(self, age):
        self.born, self.calls = time.time() - age, []

    def create_time(self):
        return self.born

    def suspend(self):
        self.calls.append("suspend")

    def resume(self):
        self.calls.append("resume")


def test_guard_holds_only_a_young_year_step_and_always_releases(monkeypatch, tmp_path):
    monkeypatch.setattr(yg, "LOG", tmp_path / "guard.log")
    ok, short = (lambda: (80.0, 200.0)), (lambda: (54.7, 12.3))
    p = FakeProc(3)
    assert yg.hold_if_short(p, read=ok) == "passed" and p.calls == []
    p = FakeProc(600)
    assert yg.hold_if_short(p, read=short) == "too-old" and p.calls == []
    p = FakeProc(3)
    assert yg.hold_if_short(p, read=short, wait=lambda: p.calls.append("waited"), work=tmp_path) == "held"
    assert p.calls == ["suspend", "waited", "resume"]
    row = (tmp_path / "interruptions.csv").read_text(encoding="utf-8").splitlines()
    assert row[0].startswith("type,start,end,duration_s") and row[1].startswith("guard_hold,")          # start, end, duration logged
    assert "INTERRUPTION start" in (tmp_path / "guard.log").read_text(encoding="utf-8")
    p = FakeProc(3)

    def boom():
        raise RuntimeError("interrupted")
    with pytest.raises(RuntimeError):
        yg.hold_if_short(p, read=short, wait=boom)
    assert p.calls == ["suspend", "resume"]


@pytest.mark.skipif(sys.platform != "win32", reason="the campaign machine is Windows")
def test_suspend_and_resume_really_stop_a_process(tmp_path):
    psutil = pytest.importorskip("psutil")
    f = tmp_path / "ticks.txt"
    code = f"import time\nwhile True:\n    open(r'{f}', 'a').write('x')\n    time.sleep(0.05)\n"
    child = subprocess.Popen([sys.executable, "-c", code])
    try:
        for _ in range(200):
            if f.exists() and f.stat().st_size > 3:
                break
            time.sleep(0.05)
        proc = psutil.Process(child.pid)
        kids = [proc] + proc.children(recursive=True)
        for k in kids:
            k.suspend()
        time.sleep(0.3)
        a = f.stat().st_size
        time.sleep(0.6)
        assert f.stat().st_size == a                                         # held: no progress
        for k in kids:
            k.resume()
        time.sleep(0.8)
        assert f.stat().st_size > a                                          # released: it goes on
    finally:
        for k in psutil.Process(child.pid).children(recursive=True):
            k.kill()
        child.kill()
        child.wait()
