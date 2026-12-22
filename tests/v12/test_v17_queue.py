"""v17 queue (scripts/paper_2/v12/v17_queue.py): plan, lane preference and the adaptive 8 h rule. No solver, no file of the campaign is touched."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import scripts.paper_2.v12.v17_queue as Q  # noqa: E402
import scripts.paper_2.v17_designs as D  # noqa: E402


class _Gate:
    """Stand-in for the release file of Teil A."""
    is_open = True

    def exists(self):
        return self.is_open


GATE = _Gate()


@pytest.fixture(autouse=True)
def _fresh_state(monkeypatch):
    for k in ("taken", "finished", "skipped", "dropped", "active"):
        monkeypatch.setitem(Q.S, k, set())
    monkeypatch.setitem(Q.S, "decided", {})
    monkeypatch.setattr(Q, "ITEMS", Q.plan())
    monkeypatch.setattr(Q.vq, "STOP", ROOT / "output" / "_no_such_stop_file")
    monkeypatch.setattr(Q.vq, "log", lambda m: None)
    GATE.is_open = True
    monkeypatch.setattr(Q, "GATE_A", GATE)


def test_every_point_has_scenario_and_design():
    ids = {s["id"] for s in yaml.safe_load((ROOT / "configs/paper_2/scenarios.yaml").read_text(encoding="utf-8"))["scenarios"]}
    designs = {d["run_id"] for d in D.all_points()}
    for it in Q.plan():
        p = it["point"]
        assert p["scenario"] in ids, p
        assert p["run_id"] in designs, p
    assert len({it["point"]["run_id"] for it in Q.plan()}) == len(Q.plan())


def test_plan_counts_and_b3_not_released():
    pl = Q.plan()
    assert len(pl) == 17                                            # v17.2: 21 - (measured 1 h / 8 h, 35 degC return 8 h, A3)
    assert not any(it["point"]["run_id"].endswith("-FL") and it["point"]["hk"] == "HK0" and it["point"]["tes"] > 0 for it in pl)
    assert [it["point"]["run_id"] for it in pl if it["rank"] == 0] == ["SB-HK0-WP0-T0-none-FL", "SB-HK2-WP0-T0-none-FL", "SB-HK2-WP8-T0-none-FL"]
    mm = [it["point"] for it in pl if it["point"].get("mm")]
    assert len(mm) == 6 and all(p["site"] == "hub" and p["scenario"].startswith("MM-S1") for p in mm)


def test_lane_preference():
    a = Q.take("A")
    assert a["run_id"] == "SB-HK0-WP0-T0-none-FL"
    b = Q.take("B")
    assert b["run_id"] == "MM-HK0-WP0-T2.7-hub"                    # lane B leaves Teil B to lane A and starts with DHN-B
    Q.S["active"].clear()


def test_lane_b_takes_teil_b_when_nothing_else_is_left(monkeypatch):
    monkeypatch.setattr(Q, "ITEMS", [it for it in Q.plan() if it["rank"] == 0])
    assert Q.take("B")["run_id"] == "SB-HK0-WP0-T0-none-FL"


def _run_to(rid):
    """Take points until rid is taken (as a lane would), return the list taken."""
    got = []
    while True:
        p = Q.take("A")
        got.append(p["run_id"])
        Q.S["finished"].add(p["run_id"])
        if p["run_id"] == rid:
            return got


def test_adaptive_drops_8h_when_4h_resolved_smaller_s_t(monkeypatch):
    monkeypatch.setattr(Q.vq, "_done", lambda w: True)
    tac = {"SB-HK2-WP0-T292-hub": (1_000_150.0, 1_000_400.0), "SB-HK2-WP0-T146-hub": (999_000.0, 1_000_100.0)}   # LB(292) > UB(146)
    monkeypatch.setattr(Q, "tac_bounds", lambda rid: tac.get(rid))
    it = next(i for i in Q.ITEMS if i["point"]["run_id"] == "SB-HK2-WP0-T585-hub")
    assert Q._decide(it) == "gone" and "SB-HK2-WP0-T585-hub" in Q.S["dropped"]


def test_adaptive_keeps_8h_when_intervals_overlap(monkeypatch):
    monkeypatch.setattr(Q.vq, "_done", lambda w: True)
    tac = {"SB-HK2-WP0-T292-hub": (999_900.0, 1_000_400.0), "SB-HK2-WP0-T146-hub": (999_000.0, 1_000_100.0)}       # overlap
    monkeypatch.setattr(Q, "tac_bounds", lambda rid: tac.get(rid))
    it = next(i for i in Q.ITEMS if i["point"]["run_id"] == "SB-HK2-WP0-T585-hub")
    assert Q._decide(it) == "ready" and not Q.S["dropped"]


def test_adaptive_8h_waits_while_4h_is_running(monkeypatch):
    monkeypatch.setattr(Q.vq, "_done", lambda w: False)
    it = next(i for i in Q.ITEMS if i["point"]["run_id"] == "SB-HK2-WP0-T585-hub")
    assert Q._decide(it) == "blocked"
    Q.S["finished"].add("SB-HK2-WP0-T292-hub")                    # the 4 h point failed: no decision possible, the point stays
    assert Q._decide(it) == "ready"


def test_a2_power_points_are_not_subject_to_the_rule():
    for it in Q.plan():
        if it["point"]["part"] in ("A2", "A3", "B5"):
            assert it["drop"] is None


def test_teil_a_is_gated_until_released(monkeypatch):
    GATE.is_open = False
    got = [Q.take(lane)["run_id"] for lane in ("A", "B", "A", "A")]       # lane B finds no ungated Teil-A point and takes Teil B instead of idling
    assert got == ["SB-HK0-WP0-T0-none-FL", "SB-HK2-WP0-T0-none-FL", "SB-HK2-WP8-T0-none-FL", "SB-HK2-WP0-T146-hub-FL"]
    # only gated Teil-A points are left: the lane waits (it does not exit); the release (here: the stubbed sleep) lets it go on
    monkeypatch.setattr(Q.time, "sleep", lambda s: setattr(GATE, "is_open", True))
    assert Q.take("B")["run_id"] == "MM-HK0-WP0-T2.7-hub"


def test_v17_2_cuts_are_out_of_the_plan():
    ids = {it["point"]["run_id"] for it in Q.plan()}
    for gone in ("SB-HK0-WP0-T73-hub", "SB-HK0-WP0-T585-hub", "SB-HK2RL35-WP0-T585-hub", "SB-HK2-WP8-T292-hub"):
        assert gone not in ids
    for kept in ("SB-HK0-WP0-T292-hub", "SB-HK2RL35-WP0-T292-hub", "SB-HK2-WP0-T73-hub", "SB-HK2-WP0-T292-hub", "SB-HK2-WP0-T585-hub",
                 "SB-HK2-WP0-T585-hub-100MW", "SB-HK2-WP0-T73-hub-25MW", "SB-HK2-WP0-T146-hub-FL"):
        assert kept in ids
    assert not any(it["point"]["part"] == "A3" for it in Q.plan())
    # the remaining adaptive rule is only the one of lowered supply
    assert [it["point"]["run_id"] for it in Q.plan() if it["drop"]] == ["SB-HK2-WP0-T585-hub"]


def test_adopt_waits_for_the_running_solve_and_then_logs_done(monkeypatch, tmp_path):
    p = next(it["point"] for it in Q.plan() if it["point"]["run_id"] == "SB-HK0-WP0-T0-none-FL")
    lines = []
    monkeypatch.setattr(Q.vq, "log", lines.append)
    calls = {"runs": 0, "runs_log": 0, "run_sb": 0}
    class _P:
        pid = 4711
    procs = [[_P()], [_P()], []]                                  # alive twice, then gone

    def fake_runs(pt):
        calls["runs"] += 1
        return procs.pop(0) if procs else []
    monkeypatch.setattr(Q, "_runs", fake_runs)
    monkeypatch.setattr(Q.time, "sleep", lambda s: None)
    monkeypatch.setattr(Q.vq, "_done", lambda w: True)
    monkeypatch.setattr(Q.vq, "runs_log", lambda: calls.__setitem__("runs_log", calls["runs_log"] + 1))
    monkeypatch.setattr(Q.vq, "run_sb", lambda *a, **k: calls.__setitem__("run_sb", calls["run_sb"] + 1))
    Q.adopt(p, "0-15", poll_s=0)
    assert calls["runs_log"] == 1 and calls["run_sb"] == 0         # the solve was not restarted
    assert any("ADOPTED" in l for l in lines) and any("done (adopted)" in l for l in lines)


def test_adopt_continues_a_point_that_ended_without_result(monkeypatch):
    p = next(it["point"] for it in Q.plan() if it["point"]["run_id"] == "SB-HK0-WP0-T0-none-FL")
    got = {}
    monkeypatch.setattr(Q.vq, "log", lambda m: None)
    monkeypatch.setattr(Q, "_runs", lambda pt: [])
    monkeypatch.setattr(Q.vq, "_done", lambda w: False)
    monkeypatch.setattr(Q.vq, "run_sb", lambda q, cpus: got.update(q=q, cpus=cpus))
    Q.adopt(p, "0-15", poll_s=0)
    assert got["cpus"] == "0-15" and not got["q"].get("force_binaries")


def test_adopt_in_worker_keeps_the_lane_busy_and_takes_the_next_point_afterwards(monkeypatch):
    p = next(it["point"] for it in Q.plan() if it["point"]["run_id"] == "SB-HK0-WP0-T0-none-FL")
    seen = {}
    Q.S["taken"].add(p["run_id"])
    monkeypatch.setattr(Q, "adopt", lambda pt, cpus, poll_s=60: seen.update(active=set(Q.S["active"])))
    ran = []
    monkeypatch.setattr(Q.vq, "run_sb", lambda q, cpus: ran.append(q["run_id"]))
    monkeypatch.setattr(Q.vq, "run_mm", lambda q, cpus: ran.append(q["run_id"]))
    monkeypatch.setattr(Q, "ITEMS", [it for it in Q.plan() if it["rank"] in (0, 1)][:4])
    Q.worker("0-15", "A", p)
    assert seen["active"] == {"A"}
    assert p["run_id"] in Q.S["finished"]
    assert ran and p["run_id"] not in ran                           # the adopted point is not started again
