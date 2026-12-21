"""v14 event watcher (no solver, no real git push): parser of the queue log lines, offsets (no loss and no duplicates after a restart),
B2-finished event, commit of the event file ONLY."""
from __future__ import annotations

import json
import re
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
    assert kinds("[2026-12-06 22:00:00] lane A: queue empty -- slot A idle") == [("SPUR_LEER_NICHTS_FREIGEGEBEN", "")]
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


def test_offsets_no_loss_no_duplicates_after_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(vw, "weg_ab_jobs", lambda: {})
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
    assert [g.split(" | ")[1] for g in got] == ["SPUR_LEER_NICHTS_FREIGEGEBEN", "SPUR UEBERGEBEN"]
    with open(logs["stufe1d_queue.log"], "a", encoding="utf-8") as f:
        f.write("ECTED -> moved aside, re-solve with binaries only\n")
    got = vw.collect(st2, logs, tmp_path)
    assert [g.split(" | ")[1] for g in got] == ["ABGELEHNTER VOLLSTART"]
    logs["stufe1d_queue.log"].write_text("[2026-12-07 01:00:00] v14 queue finished -- both slots idle\n", encoding="utf-8")   # log truncated/rewritten
    assert [g.split(" | ")[1] for g in vw.collect(st2, logs, tmp_path)] == ["WARTESCHLANGE FERTIG"]


def test_b2_finished_event_with_both_intervals(tmp_path, monkeypatch):
    monkeypatch.setattr(vw, "WRG_CONFIRMED_FILE", tmp_path / "no_such_file.txt")          # unit unconfirmed: the message carries the reservation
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


def test_b2_message_after_unit_confirmation(tmp_path, monkeypatch):
    conf = tmp_path / "WRG_UNIT_CONFIRMED.txt"
    conf.write_text("confirmed by the author", encoding="utf-8")
    monkeypatch.setattr(vw, "WRG_CONFIRMED_FILE", conf)
    logs = make_logs(tmp_path)
    for pt, (lb, ub) in zip(vw.B2, ((100.0, 110.0), (120.0, 130.0))):
        d = tmp_path / pt
        d.mkdir()
        (d / "weg_ab.json").write_text(json.dumps({"year_final": {"bound_EUR": lb, "incumbent_EUR": ub, "width_pct": 0.05}}), encoding="utf-8")
    st = {"offsets": {}, "done_clean": {}, "b2_reported": False, "queue_missing": {}, "pending_push": False}
    logs["stufe2_queue.log"].write_text(
        "[2026-12-08 20:00:00] SB SB-HK2-WP8-T146-hub done rc=0 width 0.05 % ok start_R optimal second-pass months []\n"
        "[2026-12-08 23:00:00] SB SB-HK2-WP8-T146-source done rc=0 width 0.05 % ok start_R optimal second-pass months []\n", encoding="utf-8")
    b2 = [g for g in vw.collect(st, logs, tmp_path) if "B2 FERTIG" in g]
    assert len(b2) == 1 and "vom Autor bestätigt" in b2[0] and "UNTER VORBEHALT" not in b2[0]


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


def test_push_pulls_with_rebase_when_origin_is_ahead_and_never_forces(tmp_path, monkeypatch):
    calls = []

    class R:
        def __init__(self, out="p2_v9_consolidation\n"):
            self.returncode, self.stdout, self.stderr = 0, out, ""

    def fake(*a, **k):
        calls.append(a)
        return R("1\n") if a[0] == "rev-list" else R()
    monkeypatch.setattr(vw, "git", fake)
    assert vw.push_events("x", push=True) is True
    flat = [" ".join(c) for c in calls]
    i_pull = next(i for i, f in enumerate(flat) if f.startswith("pull"))
    i_push = next(i for i, f in enumerate(flat) if f.startswith("push"))
    assert flat[i_pull] == "pull --rebase --autostash -q origin p2_v9_consolidation" and i_pull < i_push
    assert not any("force" in f or " -f" in f for f in flat)


def test_push_does_not_touch_the_worktree_when_origin_has_nothing_new(tmp_path, monkeypatch):
    calls = []

    class R:
        def __init__(self, out="p2_v9_consolidation\n"):
            self.returncode, self.stdout, self.stderr = 0, out, ""
    monkeypatch.setattr(vw, "git", lambda *a, **k: (calls.append(a), R("0\n") if a[0] == "rev-list" else R())[1])
    assert vw.push_events("x", push=True) is True
    assert not any(c[0] in ("pull", "rebase") for c in calls)


def test_failed_pull_aborts_the_rebase_and_skips_the_push(tmp_path, monkeypatch):
    monkeypatch.setattr(vw, "ERRLOG", tmp_path / "err.log")
    monkeypatch.setattr(vw, "LAUNCH", tmp_path)
    calls = []

    class R:
        def __init__(self, rc=0, out="br\n"):
            self.returncode, self.stdout, self.stderr = rc, out, "conflict"

    def fake(*a, **k):
        calls.append(a)
        if a[0] == "rev-list":
            return R(0, "2\n")
        return R(1) if a[0] == "pull" else R()
    monkeypatch.setattr(vw, "git", fake)
    assert vw.push_events("x", push=True) is False
    assert ("rebase", "--abort") in calls and not any(c[0] == "push" for c in calls)
    assert "pull --rebase failed" in (tmp_path / "err.log").read_text(encoding="utf-8")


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
    # the default `out` of point_done is bound at import time (the real result directory): once the real points are finished the start
    # check would find nothing open -> the test uses its own (empty) result directory (2026-12-11, after v14 had finished all points)
    _real_done = vw.point_done
    monkeypatch.setattr(vw, "point_done", lambda pt, _o=None, _out=out: _real_done(pt, _out))   # ignores the import-time default passed by open_points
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


# ---- LEBENSZEICHEN (author order 2026-12-07): every 6 hours one line with the state of both lanes ----
def make_point(out, pt, blocks=(), second_pass=None, block_log=None, year_log=None, driver=True):
    d = out / pt
    (d / "months" / "logs").mkdir(parents=True, exist_ok=True)
    if driver:
        drv = ["alignment test ok (model-code key x)"] + [f"month {m:2d} [2025-{m:02d}-01 00:00 .. 2025-{m:02d}-07 23:00] status=optimal obj=1.0 gap=1e-05 wall=10.0 s"
                                                         for m in blocks]
        if second_pass:
            drv.append(f"month {second_pass}: gap 5.02 % > 1.00 % -> second pass with 7200 s")
        (d / "driver.out").write_text("\n".join(drv) + "\n", encoding="utf-8")
    if block_log:
        (d / "months" / "logs" / "gurobi_AB-0.2500-m07.log").write_text(block_log, encoding="utf-8")
    if year_log:
        (d / "year.out").write_text(year_log, encoding="utf-8")


REAL_LINE = vw.lebenszeichen_line                                                  # captured before any monkeypatch
GAP_LOG = "  5304  6010 3518981.01   56   562 3520914.85 3518070.89  0.08%  10.9  614s\n"
YEAR_LOG = "[2026-12-07 12:43:35] gurobipy - INFO - H 2147  2148                    2.421923e+07 2.4216e+07  0.01%  16.1 2877s\n"


def test_point_progress_month_block_second_pass_year_step_and_start(tmp_path):
    out = tmp_path
    make_point(out, "P1", blocks=range(1, 7), block_log=GAP_LOG)
    assert vw.point_progress("P1", out) == "Monatsblock 7/12 (6 fertig), Lücke 0.08 % nach 614 s"
    make_point(out, "P2", blocks=range(1, 7), second_pass=7, block_log=GAP_LOG)
    assert vw.point_progress("P2", out) == "Monatsblock 7/12 (6 fertig, Zweitdurchgang), Lücke 0.08 % nach 614 s"
    make_point(out, "P2b", blocks=range(1, 8), second_pass=7)                      # the second pass of block 7 is over: block 8 is next, no flag
    assert vw.point_progress("P2b", out) == "Monatsblock 8/12 (7 fertig)"
    make_point(out, "P3", blocks=range(1, 13), year_log=YEAR_LOG)
    assert vw.point_progress("P3", out) == "Jahresschritt, Lücke 0.01 % nach 2877 s"
    make_point(out, "P4", blocks=range(1, 13))
    assert vw.point_progress("P4", out).startswith("Jahresschritt (Zusammensetzen")
    make_point(out, "P5", driver=False)
    assert vw.point_progress("P5", out).startswith("Start")
    make_point(out, "P6", blocks=range(1, 13))
    finish(out, "P6")
    assert vw.point_progress("P6", out).startswith("Ergebnis liegt vor")
    make_point(out, "P7")                                                          # driver started, no block yet
    assert vw.point_progress("P7", out) == "Monatsblock 1/12 (0 fertig)"


def test_weg_ab_jobs_maps_lanes_by_cpus_and_ignores_mentions(monkeypatch):
    class P:
        def __init__(self, cl):
            self.info = {"cmdline": cl}
    py = "C:\\Program Files\\Python311\\python.exe"

    def job(pt, cpus):
        return P([py, "scripts/paper_2/v12/weg_ab.py", "--scenario", "SB-S0-HK0", "--design", f"output\\v14\\_designs\\{pt}.yaml",
                  "--work", f"output\\v14\\stufe1\\SB\\{pt}", "--cap", "0.25", "--cpus", cpus, "--threads", "16", "--start-mode", "full"])
    procs = [job("SB-HK0-WP0-T146-hub", "0-15"), job("SB-HK0-WP8-T0-none", "16-31"), P(["bash", "-c", "grep x scripts/paper_2/v12/weg_ab.py"]),
             P([py, "-m", "scripts.paper_2.scenario_runner", "-s", "SB-S0-HK0"]), P(None)]
    import psutil
    monkeypatch.setattr(psutil, "process_iter", lambda attrs=None: iter(procs))
    assert vw.weg_ab_jobs() == {"A": "SB-HK0-WP0-T146-hub", "B": "SB-HK0-WP8-T0-none"}


def test_lebenszeichen_line_has_time_stamp_and_both_lanes(tmp_path, monkeypatch):
    make_point(tmp_path, "PA", blocks=range(1, 7), block_log=GAP_LOG)
    monkeypatch.setattr(vw, "weg_ab_jobs", lambda: {"A": "PA"})
    t, kind, pt, text = vw.lebenszeichen_line(tmp_path).split(" | ")
    assert kind == "LEBENSZEICHEN" and re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d$", t)
    assert text == "Spur A: PA, Monatsblock 7/12 (6 fertig), Lücke 0.08 % nach 614 s; Spur B: keine Rechnung"

    def boom():
        raise RuntimeError("no psutil")
    monkeypatch.setattr(vw, "weg_ab_jobs", boom)
    text = vw.lebenszeichen_line(tmp_path).split(" | ")[3]                         # a failed read is written into the line, the line is never skipped
    assert "Spur A: keine Rechnung; Spur B: keine Rechnung" in text and "Prozessliste nicht lesbar" in text


def test_life_due_every_six_hours():
    assert vw.life_due({}) is True                                                 # none yet: first one right after the start
    st = {"lebenszeichen": 1000.0}
    assert vw.life_due(st, 1000.0 + 6 * 3600 - 1) is False
    assert vw.life_due(st, 1000.0 + 6 * 3600) is True


def run_loop(tmp_path, monkeypatch, last_life, polls=2):
    """The real loop of run() for `polls` polls: the third sleep ends it. Returns (kinds written, commit messages)."""
    logs, out = start_logs(tmp_path), tmp_path / "out"
    monkeypatch.setattr(vw, "ROOT", tmp_path)
    for name, val in {"LAUNCH": tmp_path, "STATE": tmp_path / "st.json", "HEART": tmp_path / "hb.txt", "EVENTS": tmp_path / "ev.log", "OUT": out,
                      "ERRLOG": tmp_path / "err.log"}.items():                      # the real watch_errors.log stays untouched by tests
        monkeypatch.setattr(vw, name, val)
    if last_life is not None:
        (tmp_path / "st.json").write_text(json.dumps({"offsets": {}, "done_clean": {}, "b2_reported": False, "queue_missing": {},
                                                      "pending_push": False, "lebenszeichen": last_life}), encoding="utf-8")
    calls = []

    class R:
        returncode, stdout, stderr = 0, "p2_v9_consolidation\n", ""

    class Stop(Exception):
        pass
    n = {"sleeps": 0}

    def fake_sleep(s):
        n["sleeps"] += 1
        if n["sleeps"] > polls:
            raise Stop()
    monkeypatch.setattr(vw, "git", lambda *a, **k: (calls.append(a), R())[1])
    monkeypatch.setattr(vw, "any_queue_process", lambda: True)
    monkeypatch.setattr(vw, "missing_queue_events", lambda st, logs: [])
    monkeypatch.setattr(vw, "start_heartbeat_thread", lambda: None)
    monkeypatch.setattr(vw, "weg_ab_jobs", lambda: {"A": "PA", "B": "PB"})
    monkeypatch.setattr(vw, "lebenszeichen_line", lambda: REAL_LINE(out))           # its default `out` was bound at import time: point it to the test dir
    monkeypatch.setattr(vw.time, "sleep", fake_sleep)
    make_point(out, "PA", blocks=range(1, 7), block_log=GAP_LOG)
    make_point(out, "PB", blocks=range(1, 13), year_log=YEAR_LOG)
    with pytest.raises(Stop):
        vw.run(once=False, push=True, logs=logs)
    kinds = [l.split(" | ")[1] for l in (tmp_path / "ev.log").read_text(encoding="utf-8").splitlines() if not l.startswith("#")]
    return kinds, [" ".join(c) for c in calls if c[0] == "commit"], tmp_path / "ev.log", json.loads((tmp_path / "st.json").read_text(encoding="utf-8"))


def test_loop_writes_and_pushes_lebenszeichen_once_per_six_hours(tmp_path, monkeypatch):
    import time as _t
    # no state yet (fresh start or first deployment): one LEBENSZEICHEN at the first poll, none at the second, pushed with a commit
    kinds, commits, evlog, st = run_loop(tmp_path, monkeypatch, None, polls=2)
    assert kinds == ["WAECHTER", "LEBENSZEICHEN"]
    assert any("LEBENSZEICHEN" in c and "--only" in c for c in commits)
    text = [l for l in evlog.read_text(encoding="utf-8").splitlines() if "| LEBENSZEICHEN |" in l][0]
    assert "Spur A: PA, Monatsblock 7/12 (6 fertig)" in text and "Spur B: PB, Jahresschritt, Lücke 0.01 % nach 2877 s" in text
    assert _t.time() - st["lebenszeichen"] < 60                                    # the time is kept in the state file (restart keeps the rhythm)


def test_loop_keeps_the_rhythm_across_a_restart(tmp_path, monkeypatch):
    import time as _t
    (tmp_path / "a").mkdir()
    kinds, _, _, _ = run_loop(tmp_path / "a", monkeypatch, _t.time() - 3600, polls=2)
    assert kinds == ["WAECHTER"]                                                   # the last one is 1 h old: none yet
    (tmp_path / "b").mkdir()
    kinds, _, _, _ = run_loop(tmp_path / "b", monkeypatch, _t.time() - 7 * 3600, polls=2)
    assert kinds == ["WAECHTER", "LEBENSZEICHEN"]                                  # 7 h old: due again, exactly once



# ---- author order 2026-12-10: STARTPRUEFUNG and SPUR_LEER_NICHTS_FREIGEGEBEN, the third queue log ------------------------------------------------

def test_startpruefung_event_and_idle_lane_event_parse():
    bad = ("[2026-12-10 12:00:00] STARTPRUEFUNG SB-HK2RL35-WP8-T146-hub: FEHLER (Szenario SB-S1-HK2RL35 steht nicht in configs/paper_2/scenarios.yaml) "
           "-- Punkt markiert und uebersprungen")
    assert kinds(bad) == [("STARTPRUEFUNG", "SB-HK2RL35-WP8-T146-hub")]
    ev = vw.parse_line("stufe3_queue.log", bad)[0][3]
    assert "Szenario SB-S1-HK2RL35 steht nicht" in ev and "markiert und übersprungen" in ev
    # the reason may contain the word Error: still the start-check event, not the generic FEHLER
    err = "[2026-12-10 12:00:00] STARTPRUEFUNG SB-X-WP8-T146-hub: FEHLER (Build fehlgeschlagen: ERROR [x] Error in y) -- Punkt markiert und uebersprungen"
    assert kinds(err) == [("STARTPRUEFUNG", "SB-X-WP8-T146-hub")]
    assert kinds("[2026-12-10 12:00:00] STARTPRUEFUNG: 2 Punkt(e) ohne Solve gebaut, 2 ok, 0 markiert") == []          # all ok: no event
    idle = vw.parse_line("stufe3_queue.log", "[2026-12-10 12:00:00] lane B: queue empty -- slot B idle")
    assert idle[0][1] == "SPUR_LEER_NICHTS_FREIGEGEBEN" and "nichts Freigegebenes" in idle[0][3]
    # STOP is a decision, not 'nothing released': it keeps its own kind
    assert kinds("[2026-12-10 12:00:00] lane B: STOP file present -- nothing new is started, slot B idle") == [("LEERE SPUR", "")]
    assert "stufe3_queue.log" in vw.QUEUES and vw.QUEUES["stufe3_queue.log"] == "--release stage3"
    assert vw.QUEUES["stufe4_queue.log"] == "--release stage4"
    assert "SPUR_LEER_NICHTS_FREIGEGEBEN" in vw.HEADER and "STARTPRUEFUNG" in vw.HEADER


def test_idle_lane_event_names_open_points_and_running_jobs(tmp_path, monkeypatch):
    out = tmp_path / "SB"
    (out / "SB-HK0-WP8-T146-source").mkdir(parents=True)                       # open: no finished result
    log = tmp_path / "stufe3_queue.log"
    log.write_text("[2026-12-10 12:00:00] v14 queue start (release stage3), alignment key abc, 1 points (+ B5 after B2): ['SB-HK0-WP8-T146-source']\n"
                   "[2026-12-10 20:00:00] lane A: queue empty -- slot A idle\n", encoding="utf-8")
    monkeypatch.setattr(vw, "weg_ab_jobs", lambda: {"B": "SB-HK2RL35-WP8-T146-hub"})
    st = {"offsets": {}, "done_clean": {}, "b2_reported": True, "queue_missing": {}, "pending_push": False}
    got = vw.collect(st, {"stufe3_queue.log": log}, out)
    assert len(got) == 1 and "SPUR_LEER_NICHTS_FREIGEGEBEN" in got[0]
    assert "SB-HK0-WP8-T146-source" in got[0] and "Spur B: SB-HK2RL35-WP8-T146-hub" in got[0] and "noch nicht fertig" in got[0]
    monkeypatch.setattr(vw, "weg_ab_jobs", lambda: {})
    assert "keine Rechnung läuft" in vw.empty_lane_detail({"stufe3_queue.log": log}, out)


# --------------------------------------------------------------------------------------------- v15 stage 6: Memmingen points

def test_mm_point_lines_parse_like_sb_lines():
    ok = "[2026-12-12 21:00:00] MM MM-HK2-WP1-T14-hub done rc=0 width 0.1500 % ok start_R n/a second-pass months []"
    bad = "[2026-12-12 21:00:00] MM MM-HK2-WP1-T14-hub done rc=0 width None % imprecise (not repeated) start_R n/a second-pass months []"
    assert kinds(ok) == [("PUNKTENDE", "MM-HK2-WP1-T14-hub")]
    assert kinds(bad) == [("FEHLER", "MM-HK2-WP1-T14-hub")]
    assert kinds("[2026-12-12 21:00:00] MM MM-HK0-WP1-T14-source: licence refused") == [("FEHLER", "MM-HK0-WP1-T14-source")]
    assert vw.QUEUES["stufe6_queue.log"] == "--release stage6"


def test_point_ids_with_suffix_and_mm_prefix_are_found_in_the_start_line():
    line = ("[2026-12-12 12:00:00] v14 queue start (release stage6), alignment key abc, 3 points: "
            "['MM-HK2-WP0-T0-none', 'MM-HK0-WP1-T14-source', 'SB-HK2-WP0-T146-hub-100MW']")
    assert vw.POINT_ID.findall(line) == ["MM-HK2-WP0-T0-none", "MM-HK0-WP1-T14-source", "SB-HK2-WP0-T146-hub-100MW"]
    assert vw.POINT_ID.findall("['SB-HK2-WP0-T146-hub-mask']") == ["SB-HK2-WP0-T146-hub-mask"]      # the mask point is not the finished hub point


def test_mm_results_live_next_to_the_sb_directory_and_wega_json_counts(tmp_path):
    out = tmp_path / "stufe1" / "SB"
    out.mkdir(parents=True)
    pt = "MM-HK2-WP1-T0-none"
    assert vw.point_dir(pt, out) == tmp_path / "stufe1" / "MM" / pt and vw.point_dir("SB-HK2-WP0-T0-none", out) == out / "SB-HK2-WP0-T0-none"
    d = tmp_path / "stufe1" / "MM" / pt
    d.mkdir(parents=True)
    assert not vw.point_done(pt, out)
    (d / "wega.json").write_text('{"year_final": {"width_pct": 0.1}, "finished": "x"}', encoding="utf-8")
    assert vw.point_done(pt, out)


def test_weg_a_progress_text_for_a_running_mm_point(tmp_path):
    out = tmp_path / "stufe1" / "SB"
    out.mkdir(parents=True)
    pt = "MM-HK2-WP1-T0-none"
    d = tmp_path / "stufe1" / "MM" / pt
    d.mkdir(parents=True)
    (d / "driver.out").write_text("x\n", encoding="utf-8")
    (d / "stage1.out").write_text("", encoding="utf-8")
    assert "Stufe 1" in vw.point_progress(pt, out)
    (d / "year.out").write_text("  1234  900  3.21%   12.3   0.5  4.0e+06  1000s\n", encoding="utf-8")
    assert vw.point_progress(pt, out).startswith("Jahreslösung (Weg A)")
