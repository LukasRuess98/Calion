"""v14 event watcher (no solver, no real git push): parser of the queue log lines, offsets (no loss and no duplicates after a restart),
B2-finished event, commit of the event file ONLY."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import scripts.paper_2.v12.v14_watch as vw  # noqa: E402

DONE_OK = "[2026-12-06 21:00:00] SB SB-HK0-WP0-T0-none done rc=0 width 0.0931 % ok start_R optimal second-pass months [3, 7]"
DONE_BAD = "[2026-12-06 21:00:00] SB SB-HK2-WP0-T0-none done rc=0 width None % imprecise (not repeated) start_R None second-pass months []"
DONE_RC = "[2026-12-06 21:00:00] SB SB-HK2-WP0-T0-none done rc=1 width 0.05 % ok start_R optimal second-pass months []"


def kinds(line):
    return [(k, pt) for _, k, pt, _ in vw.parse_line("q.log", line)]


def test_point_end_and_failed_point():
    assert kinds(DONE_OK) == [("PUNKTENDE", "SB-HK0-WP0-T0-none")]
    assert kinds(DONE_BAD) == [("FEHLER", "SB-HK2-WP0-T0-none")]            # width None = year step missing (silent failure of 2026-12-03)
    assert kinds(DONE_RC) == [("FEHLER", "SB-HK2-WP0-T0-none")]
    t = vw.parse_line("q.log", DONE_OK)[0][3]
    assert "0.093 %" in t and "[3, 7]" in t


def test_rejected_full_start_licence_idle_lane_and_handover():
    rej = "[2026-12-06 22:00:00] SB SB-HK0-WP0-T146-hub: full start REJECTED -> moved aside, re-solve with binaries only"
    assert kinds(rej) == [("ABGELEHNTER VOLLSTART", "SB-HK0-WP0-T146-hub")]
    rej2 = "[2026-12-06 22:00:00] SB SB-HK0-WP0-T146-hub: full start was REJECTED in the interrupted year solve -> binaries only"
    assert kinds(rej2) == [("ABGELEHNTER VOLLSTART", "SB-HK0-WP0-T146-hub")]
    lic = "[2026-12-06 22:00:00] SB SB-HK2-WP8-T146-hub: Gurobi licence refused (try 1/8) -- retry in 900 s"
    assert kinds(lic) == [("FEHLER", "SB-HK2-WP8-T146-hub")]
    assert kinds("[2026-12-06 22:00:00] lane A: queue empty -- slot A idle") == [("LEERE SPUR", "")]
    assert kinds("[2026-12-06 22:00:00] lane B: STOP file present -- nothing new is started, slot B idle after the running point") == [("LEERE SPUR", "")]
    assert kinds("[2026-12-06 22:00:00] lane A: the earlier queue released lane A") == [("SPUR UEBERGEBEN", "")]
    assert kinds("[2026-12-06 22:00:00] v14 queue finished -- both slots idle") == [("WARTESCHLANGE FERTIG", "")]
    assert kinds("[2026-12-06 22:00:00] B5 site = hub: INTERVALS OVERLAP (...)") == [("B5-STANDORT", "SB-HK2RL35-WP8-T146")]
    # noise is not an event
    assert kinds("[2026-12-06 22:00:00] SB SB-HK0-WP0-T0-none (B1) start Weg AB (cap 0.25 MW, second pass on, start full)") == []
    assert kinds("[2026-12-06 22:00:00] lane A: waits for lane A of the earlier queue (x)") == []
    assert kinds("Traceback (most recent call last):") == [("FEHLER", "")]


def make_logs(tmp_path):
    logs = {"stufe1d_queue.log": tmp_path / "a.log", "stufe2_queue.log": tmp_path / "b.log"}
    return logs


def test_offsets_no_loss_no_duplicates_after_restart(tmp_path):
    logs = make_logs(tmp_path)
    st = {"offsets": {}, "done_clean": {}, "b2_reported": False, "queue_missing": {}, "pending_push": False}
    logs["stufe1d_queue.log"].write_text(DONE_OK + "\n", encoding="utf-8")
    first = vw.collect(st, logs, tmp_path)
    assert len(first) == 1 and "PUNKTENDE" in first[0]
    assert vw.collect(st, logs, tmp_path) == []                                   # same state: nothing twice
    # the watcher is dead for a while; events happen; a NEW instance continues from the saved state
    st2 = json.loads(json.dumps(st))
    with open(logs["stufe1d_queue.log"], "a", encoding="utf-8") as f:
        f.write("[2026-12-06 23:00:00] lane A: queue empty -- slot A idle\n")
        f.write("[2026-12-06 23:00:01] SB SB-HK0-WP0-T146-hub: full start REJ")      # partial line at the end waits for its newline
    logs["stufe2_queue.log"].write_text("[2026-12-06 23:00:02] lane A: the earlier queue released lane A\n", encoding="utf-8")
    got = vw.collect(st2, logs, tmp_path)
    assert [g.split(" | ")[1] for g in got] == ["LEERE SPUR", "SPUR UEBERGEBEN"]
    with open(logs["stufe1d_queue.log"], "a", encoding="utf-8") as f:
        f.write("ECTED -> moved aside, re-solve with binaries only\n")
    got = vw.collect(st2, logs, tmp_path)
    assert [g.split(" | ")[1] for g in got] == ["ABGELEHNTER VOLLSTART"]
    logs["stufe1d_queue.log"].write_text("[2026-12-07 01:00:00] v14 queue finished -- both slots idle\n", encoding="utf-8")   # log truncated/rewritten
    assert [g.split(" | ")[1] for g in vw.collect(st2, logs, tmp_path)] == ["WARTESCHLANGE FERTIG"]


def test_b2_finished_event_with_both_intervals(tmp_path):
    logs = make_logs(tmp_path)
    for pt, (lb, ub) in zip(vw.B2, ((100.0, 110.0), (120.0, 130.0))):
        d = tmp_path / pt
        d.mkdir()
        (d / "weg_ab.json").write_text(json.dumps({"year_final": {"bound_EUR": lb, "incumbent_EUR": ub, "width_pct": 0.05}}), encoding="utf-8")
    st = {"offsets": {}, "done_clean": {}, "b2_reported": False, "queue_missing": {}, "pending_push": False}
    logs["stufe2_queue.log"].write_text(
        "[2026-12-08 20:00:00] SB SB-HK2-WP8-T146-hub done rc=0 width 0.05 % ok start_R optimal second-pass months []\n", encoding="utf-8")
    assert not any("B2 FERTIG" in l for l in vw.collect(st, logs, tmp_path))      # one B2 point is not B2
    with open(logs["stufe2_queue.log"], "a", encoding="utf-8") as f:
        f.write("[2026-12-08 23:00:00] SB SB-HK2-WP8-T146-source done rc=0 width 0.05 % ok start_R optimal second-pass months []\n")
    got = vw.collect(st, logs, tmp_path)
    b2 = [g for g in got if "B2 FERTIG" in g]
    assert len(b2) == 1 and "RQ2" in b2[0] and "Intervalle getrennt: Hub niedrigere Kosten" in b2[0] and "UNTER VORBEHALT" in b2[0]
    assert not any("B2 FERTIG" in l for l in vw.collect(st, logs, tmp_path))      # once


def test_failed_b2_point_does_not_count_as_done(tmp_path):
    logs = make_logs(tmp_path)
    st = {"offsets": {}, "done_clean": {}, "b2_reported": False, "queue_missing": {}, "pending_push": False}
    logs["stufe2_queue.log"].write_text(
        "[2026-12-08 20:00:00] SB SB-HK2-WP8-T146-hub done rc=0 width 0.05 % ok start_R optimal second-pass months []\n"
        "[2026-12-08 23:00:00] SB SB-HK2-WP8-T146-source done rc=0 width None % imprecise (not repeated) start_R None second-pass months []\n",
        encoding="utf-8")
    got = vw.collect(st, logs, tmp_path)
    assert any("FEHLER" in g for g in got) and not any("B2 FERTIG" in g for g in got)


def test_publish_commits_only_the_event_file_and_never_forces(tmp_path, monkeypatch):
    calls = []

    class R:
        returncode, stdout, stderr = 0, "p2_v9_consolidation\n", ""
    monkeypatch.setattr(vw, "git", lambda *a, **k: (calls.append(a), R())[1])
    assert vw.push_events("x", push=True) is True
    flat = [" ".join(c) for c in calls]
    assert any(f.startswith("add -- docs/paper_2/agent_reports/v14/ereignisse.log") for f in flat)
    commit = next(f for f in flat if f.startswith("commit"))
    assert "--only -- docs/paper_2/agent_reports/v14/ereignisse.log" in commit and "Co-Authored-By: Claude Sonnet 5.5" in commit
    push = next(f for f in flat if f.startswith("push"))
    assert push == "push -q origin p2_v9_consolidation" and "force" not in " ".join(flat) and "-f" not in push.split()


def test_push_failure_is_reported_not_raised(tmp_path, monkeypatch):
    monkeypatch.setattr(vw, "ERRLOG", tmp_path / "err.log")
    monkeypatch.setattr(vw, "LAUNCH", tmp_path)

    class Ok:
        returncode, stdout, stderr = 0, "br\n", ""

    class Bad:
        returncode, stdout, stderr = 1, "", "rejected"
    monkeypatch.setattr(vw, "git", lambda *a, **k: Bad() if a[0] == "push" else Ok())
    assert vw.push_events("x", push=True) is False and "push failed" in (tmp_path / "err.log").read_text(encoding="utf-8")


def test_second_instance_exits_while_heartbeat_is_fresh(tmp_path, monkeypatch):
    monkeypatch.setattr(vw, "LAUNCH", tmp_path)
    monkeypatch.setattr(vw, "HEART", tmp_path / "hb.txt")
    (tmp_path / "hb.txt").write_text("now", encoding="utf-8")
    assert vw.heartbeat_fresh() is True
    import os
    os.utime(tmp_path / "hb.txt", (0, 0))
    assert vw.heartbeat_fresh() is False
    monkeypatch.setattr(vw, "HEART", tmp_path / "hb.txt")
    (tmp_path / "hb.txt").write_text("now", encoding="utf-8")
    assert vw.run(once=False, push=False) is None                                # fresh heartbeat -> returns at once, writes nothing
    assert not (tmp_path / "ev.log").exists()


# ---- WARTESCHLANGE_FEHLT (author order 2026-12-07): at its own start the watcher finds no queue process although points are open ----
START_NOWP = "[2026-12-06 19:54:53] v14 queue start (release no-wp), alignment key 70d52708eea3c501, 2 points: ['SB-HK0-WP0-T0-none', 'SB-HK2-WP0-T0-none']"
START_S2 = ("[2026-12-06 20:22:45] v14 queue start (release stage2), alignment key 70d52708eea3c501, 3 points (+ B5 after B2): "
            "['SB-HK2-WP0-T146-hub', 'SB-HK0-WP8-T0-none', 'SB-HK2-WP8-T146-hub'] + after B5: ['SB-HK2RL40-WP8-T0-none']")


def finish(out, pt):
    d = out / pt
    d.mkdir(parents=True, exist_ok=True)
    (d / "weg_ab.json").write_text(json.dumps({"year_final": {"width_pct": 0.05}, "finished": "2026-12-07"}), encoding="utf-8")


def start_logs(tmp_path):
    logs = make_logs(tmp_path)
    logs["stufe1d_queue.log"].write_text(START_NOWP + "\n[2026-12-06 19:54:53] SB SB-HK0-WP0-T0-none (B1) start Weg AB\n", encoding="utf-8")
    logs["stufe2_queue.log"].write_text("[2026-12-06 20:15:54] v14 queue start (release stage2), 1 points: ['SB-OLD-WP0-T0-none']\n" + START_S2 + "\n",
                                        encoding="utf-8")
    return logs


def test_open_points_uses_last_start_line_after_b5_list_and_b5(tmp_path):
    logs, out = start_logs(tmp_path), tmp_path / "out"
    todo = vw.open_points(logs, out)
    assert todo[:2] == ["SB-HK0-WP0-T0-none", "SB-HK2-WP0-T0-none"]
    assert "SB-OLD-WP0-T0-none" not in todo                                        # a superseded start line does not count
    assert "SB-HK2RL40-WP8-T0-none" in todo and todo[-1].startswith("B5 (SB-HK2RL35-WP8-T146")
    for pt in ("SB-HK0-WP0-T0-none", "SB-HK2-WP0-T0-none", "SB-HK2-WP0-T146-hub", "SB-HK0-WP8-T0-none", "SB-HK2-WP8-T146-hub"):
        finish(out, pt)
    assert vw.open_points(logs, out) == ["SB-HK2RL40-WP8-T0-none", todo[-1]]
    finish(out, "SB-HK2RL40-WP8-T0-none")
    finish(out, "SB-HK2RL35-WP8-T146-source")                                      # B5 at either site counts
    assert vw.open_points(logs, out) == []
    (out / "SB-HK2-WP8-T146-hub" / "weg_ab.json").write_text(json.dumps({"year_final": {}}), encoding="utf-8")   # no 'finished' marker
    assert vw.open_points(logs, out) == ["SB-HK2-WP8-T146-hub"]


def test_queue_missing_event_only_when_points_open_and_no_queue_process(tmp_path, monkeypatch):
    logs, out = start_logs(tmp_path), tmp_path / "out"
    monkeypatch.setattr(vw, "LAUNCH", tmp_path)
    monkeypatch.setattr(vw, "any_queue_process", lambda: False)
    e = vw.queue_missing_at_start(logs, out)
    assert e and e.split(" | ")[1] == "WARTESCHLANGE_FEHLT" and "kein v14_queue.py-Prozess" in e and "SB-HK0-WP0-T0-none" in e
    assert "STOP-Datei" not in e
    (tmp_path / "STOP").write_text("", encoding="utf-8")
    assert "STOP-Datei vorhanden" in vw.queue_missing_at_start(logs, out)
    monkeypatch.setattr(vw, "any_queue_process", lambda: True)                      # a queue runs -> nothing
    assert vw.queue_missing_at_start(logs, out) is None
    monkeypatch.setattr(vw, "any_queue_process", lambda: False)
    for pt in vw.open_points(logs, out):                                            # nothing open -> nothing
        if not pt.startswith("B5"):
            finish(out, pt)
    finish(out, "SB-HK2RL35-WP8-T146-hub")
    assert vw.queue_missing_at_start(logs, out) is None
    assert vw.queue_missing_at_start({}, out) is None                               # no queue log at all: no plan, no event


def test_unreadable_process_list_makes_no_false_alarm(tmp_path, monkeypatch):
    monkeypatch.setattr(vw, "LAUNCH", tmp_path)
    monkeypatch.setattr(vw, "ERRLOG", tmp_path / "err.log")

    def boom():
        raise RuntimeError("no psutil")
    monkeypatch.setattr(vw, "any_queue_process", boom)
    assert vw.queue_missing_at_start(start_logs(tmp_path), tmp_path / "out") is None
    assert "process list not readable" in (tmp_path / "err.log").read_text(encoding="utf-8")


def test_queue_process_test_is_exact(monkeypatch):
    class P:
        def __init__(self, cl):
            self.info = {"cmdline": cl}
    procs = [P(["bash", "-c", "grep x scripts/paper_2/v12/v14_queue.py"]), P(["C:\\Windows\\notepad.exe", "v14_queue.py"]), P(None), P(["tail", "v14_queue.py.bak"])]
    import psutil
    monkeypatch.setattr(psutil, "process_iter", lambda attrs=None: iter(procs))
    assert vw.any_queue_process() is False
    procs.append(P(["C:\\Program Files\\Python311\\python.exe", "scripts/paper_2/v12/v14_queue.py", "--release", "stage2"]))
    monkeypatch.setattr(psutil, "process_iter", lambda attrs=None: iter(procs))
    assert vw.any_queue_process() is True


def test_own_start_writes_and_pushes_the_event_and_otherwise_nothing_changes(tmp_path, monkeypatch):
    logs, out = start_logs(tmp_path), tmp_path / "out"
    monkeypatch.setattr(vw, "ROOT", tmp_path)                                       # push_events takes the repo-relative path of the event file
    for name in ("LAUNCH", "STATE", "HEART", "EVENTS", "OUT"):
        monkeypatch.setattr(vw, name, {"LAUNCH": tmp_path, "STATE": tmp_path / "st.json", "HEART": tmp_path / "hb.txt",
                                       "EVENTS": tmp_path / "ev.log", "OUT": out}[name])
    calls = []

    class R:
        returncode, stdout, stderr = 0, "p2_v9_consolidation\n", ""
    monkeypatch.setattr(vw, "git", lambda *a, **k: (calls.append(a), R())[1])
    monkeypatch.setattr(vw, "any_queue_process", lambda: False)
    vw.run(once=True, push=True, logs=logs)
    kinds = [l.split(" | ")[1] for l in (tmp_path / "ev.log").read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
    assert kinds == ["WAECHTER", "WARTESCHLANGE_FEHLT"]
    commit = next(" ".join(c) for c in calls if c[0] == "commit")
    assert "WARTESCHLANGE_FEHLT" in commit and "--only" in commit
    assert any(c[0] == "push" for c in calls)                                       # pushed
    # a queue process is running: the start looks exactly as before (only the WAECHTER line)
    (tmp_path / "ev.log").unlink()
    calls.clear()
    monkeypatch.setattr(vw, "any_queue_process", lambda: True)
    vw.run(once=True, push=True, logs=logs)
    kinds = [l.split(" | ")[1] for l in (tmp_path / "ev.log").read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
    assert kinds == ["WAECHTER"]
    assert "WARTESCHLANGE_FEHLT" not in next(" ".join(c) for c in calls if c[0] == "commit")

