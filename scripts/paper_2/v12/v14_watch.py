"""v14 event watcher: a permanent background process, independent of the agent session (author order 2026-12-06).

It reads the two queue logs (output/v14/_launch/stufe1d_queue.log, stufe2_queue.log), writes every event with a time stamp to
docs/paper_2/agent_reports/v14/ereignisse.log and commits + pushes THAT FILE ONLY after each event (or batch of events found in one poll).

Events (one line each):  PUNKTENDE, FEHLER (rc != 0, no year result, licence refused, queue process gone, Traceback), ABGELEHNTER VOLLSTART,
LEERE SPUR (STOP: a lane stops because of the STOP file), SPUR_LEER_NICHTS_FREIGEGEBEN (author order 2026-12-10: a lane ran dry because nothing released is
left; the line names what is not finished yet and what runs now; the agent puts this on top of every report), STARTPRUEFUNG (author order 2026-12-10: the
start check of a queue could not build a point without a solve -- scenario or design missing, build failed -- the point is marked and skipped),
SPUR UEBERGEBEN (stage 2 took over a lane), B2 FERTIG (both B2 points done: RQ2 readable, with the two
intervals), B5-STANDORT, WARTESCHLANGE FERTIG, WAECHTER (own start, with the parent process: the evidence that it does not hang on the session),
WARTESCHLANGE_FEHLT (author order 2026-12-07, for a server restart: at its OWN START the watcher finds no v14_queue.py process although points of the
planned queues are still open -> one event, pushed; the watcher never starts a queue itself),
LEBENSZEICHEN (author order 2026-12-07: every 6 hours one line with the state of both lanes: point and month block, or year step; pushed like an event).

Keep-alive: a Windows scheduled task (task name v14_watch, see tables/waechter.md) starts this script every 2 minutes; a running watcher keeps a
heartbeat file fresh (own thread, every 15 s), a second instance sees it and exits at once; a dead watcher is replaced within 5 minutes and continues at the saved log
offsets (output/v14/_launch/watch_state.json), so no event is lost and none is written twice.

Only the standard library and psutil. No force push. Only ereignisse.log is committed (git commit --only), other staged files stay untouched.
usage: python scripts/paper_2/v12/v14_watch.py [--once] [--no-push]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LAUNCH = ROOT / "output" / "v14" / "_launch"
EVENTS = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "ereignisse.log"
WRG_CONFIRMED_FILE = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "WRG_UNIT_CONFIRMED.txt"     # author's answer on the WRG1Q_MW unit
STATE = LAUNCH / "watch_state.json"
HEART = LAUNCH / "watch_heartbeat.txt"
ERRLOG = LAUNCH / "watch_errors.log"
OUT = ROOT / "output" / "v14" / "stufe1" / "SB"
QUEUES = {"stufe1d_queue.log": "--release no-wp", "stufe2_queue.log": "--release stage2", "stufe3_queue.log": "--release stage3",
          "stufe4_queue.log": "--release stage4", "stufe5_queue.log": "--release stage5",
          "stufe6_queue.log": "--release stage6",
          "stufe6b_queue.log": "--cap-retry", "stufe7_queue.log": "--release stage7", "stufe8_queue.log": "--release stage8", "stufe9_queue.log": "--release stage9",
          "stufe10_queue.log": "--release stage10"}         # log -> command line marker of its process (6b: re-run of the two MM source points, v15 2026-12-16)
POLL_S = 20
HEART_FRESH_S = 60                 # the heartbeat thread writes every 15 s, independent of a slow git push
PROC_CHECK_S = 300
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
GIT = shutil.which("git") or r"C:\Users\LKR\AppData\Local\Programs\Git\cmd\git.exe"
HEADER = ("# ereignisse.log: Ereignisse der v14-Warteschlangen, geschrieben vom Hintergrund-Wächter scripts/paper_2/v12/v14_watch.py\n"
          "# Zeit | Art | Punkt | Text.  Art: PUNKTENDE, FEHLER, ABGELEHNTER VOLLSTART, LEERE SPUR, SPUR_LEER_NICHTS_FREIGEGEBEN, STARTPRUEFUNG, SPUR UEBERGEBEN, B2 FERTIG, B5-STANDORT, "
          "WARTESCHLANGE FERTIG, WAECHTER, WARTESCHLANGE_FEHLT, LEBENSZEICHEN\n"
          "# Die Zeit ist die Zeit der Logzeile der Warteschlange (bei WAECHTER und FEHLER 'Prozess weg' die Zeit des Wächters).\n")

LINE = re.compile(r"^\[(?P<ts>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] (?P<msg>.*)$")
DONE = re.compile(r"^(?:SB|MM) (?P<pt>\S+) done rc=(?P<rc>\S+) width (?P<w>\S+) % (?P<q>.*?) start_R (?P<sr>\S+) second-pass months (?P<sp>.*)$")
B2 = ("SB-HK2-WP8-T146-hub", "SB-HK2-WP8-T146-source")
QUEUE_SCRIPT = "v14_queue.py"
POINT_ID = re.compile(r"(?:SB|MM)-[A-Za-z0-9]+-WP\d+-T\d+-[A-Za-z]+(?:-[A-Za-z0-9]+)*")      # incl. suffixes (-mask, -100MW)
B5_PREFIX = "SB-HK2RL35-WP8-T146-"                                     # B5 = RL35 WP8 T146 at the better B2 site (hub or source)
LIFE_S = 6 * 3600                                                      # LEBENSZEICHEN every 6 hours
N_BLOCKS = 12                                                          # monthly blocks of the year (weg_ab.windows: m01 .. m12)
LANE_OF_CPUS = {"0-15": "A", "16-31": "B"}                             # --cpus of weg_ab.py -> lane (v14_queue.worker)
BLOCK_LINE = re.compile(r"^month\s+(\d+) \[", re.M)                      # driver.out: a finished monthly block
SECOND_PASS_LINE = re.compile(r"^month\s+(\d+): gap", re.M)              # driver.out: block goes to the second pass
GAP_TIME = re.compile(r"(\d+(?:\.\d+)?)%\s.*?(\d+)s\s*$")                # Gurobi progress line: ... gap% ... elapsed s


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ev(ts: str, kind: str, pt: str, text: str) -> str:
    return f"{ts} | {kind} | {pt or '-'} | {text}"


def point_dir(pt: str, out: Path = OUT) -> Path:
    """Result directory of a point: Stadtbach points under `out` (output/v14/stufe1/SB), Memmingen points next to it (.../stufe1/MM)."""
    return out.parent / "MM" / pt if pt.startswith("MM-") else out / pt


def interval(pt: str, out: Path = OUT):
    try:
        j = json.loads((point_dir(pt, out) / "weg_ab.json").read_text(encoding="utf-8"))["year_final"]
        return float(j["bound_EUR"]), float(j["incumbent_EUR"]), float(j["width_pct"])
    except Exception:
        return None


def _f(w: str) -> str:
    try:
        return f"{float(w):.3f}"
    except ValueError:
        return w


def parse_line(src: str, raw: str) -> list[tuple[str, str, str, str]]:
    """One log line -> list of (ts, kind, point, text). Pure function (tested)."""
    m = LINE.match(raw.rstrip("\r\n"))
    if not m:
        return [("", "FEHLER", "", f"{src}: {raw.strip()[:200]}")] if "Traceback" in raw else []
    ts, msg = m["ts"], m["msg"]
    d = DONE.match(msg)
    if d:
        pt, rc, w = d["pt"], d["rc"], d["w"]
        if rc != "0" or w == "None":
            return [(ts, "FEHLER", pt, f"Punkt ohne Ergebnis: rc={rc}, Breite {w} (Jahresschritt fehlt oder Treiber abgebrochen), Start-Bilanz {d['sr']} ({src})")]
        return [(ts, "PUNKTENDE", pt, f"Breite {_f(w)} %, {d['q']}, Start-Bilanz {d['sr']}, Zweitdurchgang Monate {d['sp']} ({src})")]
    if re.search(r"full start (was )?REJECTED", msg):
        mm = re.search(r"(?:SB|MM) (\S+?):", msg)
        return [(ts, "ABGELEHNTER VOLLSTART", mm.group(1) if mm else "", f"{msg} ({src})")]
    if "licence refused" in msg:
        mm = re.search(r"(?:SB|MM) (\S+?):", msg)
        return [(ts, "FEHLER", mm.group(1) if mm else "", f"Gurobi-Lizenz verweigert: {msg} ({src})")]
    sp = re.match(r"STARTPRUEFUNG (\S+): FEHLER \((.*)\) -- Punkt markiert", msg)
    if sp:                                                 # before the generic "Error" rule below: the reason may contain that word
        return [(ts, "STARTPRUEFUNG", sp.group(1), f"Punkt markiert und übersprungen: {sp.group(2)[:300]} ({src})")]
    if re.search(r"lane \w: queue empty", msg):
        return [(ts, "SPUR_LEER_NICHTS_FREIGEGEBEN", "", f"{msg} -- nichts Freigegebenes übrig ({src})")]
    if "STOP file present" in msg:
        return [(ts, "LEERE SPUR", "", f"{msg} ({src})")]
    if "released lane" in msg:
        return [(ts, "SPUR UEBERGEBEN", "", f"{msg} ({src})")]
    if msg.startswith("B5 site ="):
        return [(ts, "B5-STANDORT", "SB-HK2RL35-WP8-T146", msg[len("B5 site = "):] + f" ({src})")]
    if "queue finished" in msg:
        return [(ts, "WARTESCHLANGE FERTIG", "", f"{msg} ({src})")]
    if "Traceback" in msg or "Error" in msg:
        return [(ts, "FEHLER", "", f"{msg[:200]} ({src})")]
    return []


def b2_event(done_clean: dict, out: Path = OUT) -> str | None:
    if not all(done_clean.get(p) for p in B2):
        return None
    iv = {p: interval(p, out) for p in B2}
    txt = []
    for p, label in zip(B2, ("hub", "source")):
        v = iv[p]
        txt.append(f"{label} [Schranke {v[0]:,.0f}, Zielwert {v[1]:,.0f}] EUR, Breite {v[2]:.3f} %" if v else f"{label} (weg_ab.json nicht lesbar)")
    verdict = ""
    if all(iv.values()):
        (lh, uh, _), (ls, us, _) = iv[B2[0]], iv[B2[1]]
        verdict = (" Intervalle getrennt: Quelle niedrigere Kosten." if us < lh else " Intervalle getrennt: Hub niedrigere Kosten." if uh < ls
                   else " Intervalle überlappen.")
    return ("beide B2-Punkte fertig, Standortfrage (RQ2) mit den korrigierten Daten ablesbar: " + "; ".join(txt) + "." + verdict
            + " " + ("Einheit von WRG1Q_MW vom Autor bestätigt (2026-12-18)." if (WRG_CONFIRMED_FILE.exists()) else "UNTER VORBEHALT: Einheit von WRG1Q_MW unbestätigt (wrg_unit_unconfirmed)."))


def load_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {"offsets": {}, "done_clean": {}, "b2_reported": False, "queue_missing": {}, "pending_push": False}


def save_state(st: dict):
    LAUNCH.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1), encoding="utf-8")
    os.replace(tmp, STATE)


def read_new(path: Path, offset: int) -> tuple[list[str], int]:
    """Complete new lines of a log since `offset` (bytes); a truncated log restarts at 0; a partial last line waits."""
    if not path.exists():
        return [], offset
    size = path.stat().st_size
    if size < offset:
        offset = 0
    with open(path, "rb") as f:
        f.seek(offset)
        data = f.read()
    cut = data.rfind(b"\n") + 1
    if cut <= 0:
        return [], offset
    return data[:cut].decode("utf-8", errors="replace").splitlines(), offset + cut


def empty_lane_detail(logs: dict[str, Path], out: Path = OUT) -> str:
    """What is not finished although a lane is empty (planned points of the queue logs without a result) and what runs right now. Best effort."""
    try:
        todo = open_points(logs, out)
    except Exception as e:
        todo = [f"nicht lesbar: {type(e).__name__}"]
    try:
        jobs = weg_ab_jobs()
    except Exception:
        jobs = {}
    run = ", ".join(f"Spur {l}: {p}" for l, p in sorted(jobs.items())) or "keine Rechnung läuft"
    return f"; noch nicht fertig: {', '.join(todo) if todo else 'nichts'}; läuft jetzt: {run}"


def collect(st: dict, logs: dict[str, Path], out: Path = OUT) -> list[str]:
    """New events from all logs (updates st offsets / done_clean). Pure apart from reading files."""
    lines = []
    for name, path in logs.items():
        new, st["offsets"][name] = read_new(path, st["offsets"].get(name, 0))
        for raw in new:
            for ts, kind, pt, text in parse_line(name, raw):
                if kind == "SPUR_LEER_NICHTS_FREIGEGEBEN":
                    text += empty_lane_detail(logs, out)
                lines.append(ev(ts or now(), kind, pt, text))
                if kind == "PUNKTENDE":
                    st["done_clean"][pt] = True
                elif kind == "FEHLER" and pt:
                    st["done_clean"][pt] = False
    if not st.get("b2_reported"):
        e = b2_event(st["done_clean"], out)
        if e:
            lines.append(ev(now(), "B2 FERTIG", "SB-HK2-WP8-T146", e))
            st["b2_reported"] = True
    return lines


def queue_processes() -> dict[str, bool]:
    """Which queue logs have a live v14_queue.py process (psutil, command line marker)."""
    import psutil
    found = {k: False for k in QUEUES}
    for p in psutil.process_iter(["cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
        except Exception:
            continue
        if "v14_queue.py" in cl:
            for k, marker in QUEUES.items():
                if marker in cl:
                    found[k] = True
    return found


def missing_queue_events(st: dict, logs: dict[str, Path]) -> list[str]:
    out = []
    try:
        alive = queue_processes()
    except Exception as e:                                   # psutil missing: say so once, do not guess
        if not st["queue_missing"].get("_psutil"):
            st["queue_missing"]["_psutil"] = True
            out.append(ev(now(), "FEHLER", "", f"Prozessprüfung nicht möglich: {e}"))
        return out
    for name, path in logs.items():
        txt = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
        ended = "queue finished" in txt or "STOP file present" in txt
        if path.exists() and not ended and not alive[name] and not st["queue_missing"].get(name):
            st["queue_missing"][name] = True
            out.append(ev(now(), "FEHLER", "", f"Prozess der Warteschlange ({QUEUES[name]}) ist nicht mehr vorhanden, das Log endet ohne "
                                               f"'queue finished' ({name}). Läuft ein Punkt weiter, ist nur die Verwaltung weg."))
        if alive[name]:
            st["queue_missing"][name] = False
    return out


def any_queue_process() -> bool:
    """True when ANY process runs the script v14_queue.py (any --release). Exact test on the argument list: python executable + an
    argument whose file name is v14_queue.py, so a shell line that merely mentions the name (grep, tail) does not count."""
    import psutil
    for p in psutil.process_iter(["cmdline"]):
        try:
            cl = p.info["cmdline"] or []
        except Exception:
            continue
        if len(cl) >= 2 and "python" in os.path.basename(cl[0].replace("\\", "/")).lower() \
                and any(os.path.basename(a.replace("\\", "/")) == QUEUE_SCRIPT for a in cl[1:]):
            return True
    return False


def point_done(pt: str, out: Path = OUT) -> bool:
    """Same criterion as v14_queue._done: weg_ab.json (or, Memmingen Weg A, wega.json) with a year result and the 'finished' marker."""
    for name in ("weg_ab.json", "wega.json"):
        try:
            txt = (point_dir(pt, out) / name).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if "year_final" in txt and "finished" in txt:
            return True
    return False


def open_points(logs: dict[str, Path], out: Path = OUT) -> list[str]:
    """Points that a (re)started queue would still compute: every point named in the LAST 'v14 queue start' line of each queue log
    (incl. the 'after B5' list) without a finished result, plus B5 when a log announces it ('+ B5 after B2') and neither site is finished."""
    planned, b5 = [], False
    for path in logs.values():
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        start = [l for l in lines if "v14 queue start" in l]
        if not start:
            continue
        for pt in POINT_ID.findall(start[-1]):
            if pt not in planned:
                planned.append(pt)
        b5 = b5 or "B5 after B2" in start[-1]
    todo = [pt for pt in planned if not point_done(pt, out)]
    if b5 and not any(point_done(B5_PREFIX + s, out) for s in ("hub", "source")):
        todo.append("B5 (SB-HK2RL35-WP8-T146, Standort nach B2)")
    return todo


def queue_missing_at_start(logs: dict[str, Path], out: Path = OUT) -> str | None:
    """Event WARTESCHLANGE_FEHLT for the watcher's own start: points are open but no queue process runs (typical after a server restart).
    None when nothing is open, when a queue process runs, or when the process list cannot be read (then no guess: the reason goes to watch_errors.log)."""
    todo = open_points(logs, out)
    if not todo:
        return None
    try:
        if any_queue_process():
            return None
    except Exception as e:
        err(f"start check: process list not readable: {type(e).__name__}: {e}")
        return None
    shown = ", ".join(todo[:12]) + (f" und {len(todo) - 12} weitere" if len(todo) > 12 else "")
    stop = " STOP-Datei vorhanden (Anhalten war ausdrücklich gewollt)." if (LAUNCH / "STOP").exists() else ""
    return ev(now(), "WARTESCHLANGE_FEHLT", "", f"beim Start des Wächters läuft kein v14_queue.py-Prozess, obwohl {len(todo)} Punkt(e) offen sind: "
                                              f"{shown}. Die Warteschlangen müssen neu gestartet werden (Serverneustart?); der Wächter startet sie nicht selbst.{stop}")


def weg_ab_jobs() -> dict[str, str]:
    """Lane ('A'/'B') -> point id of the running weg_ab.py driver (from its --cpus and --work arguments)."""
    import psutil
    jobs = {}
    for p in psutil.process_iter(["cmdline"]):
        try:
            cl = p.info["cmdline"] or []
        except Exception:
            continue
        if len(cl) >= 2 and "python" in os.path.basename(cl[0].replace("\\", "/")).lower() \
                and any(os.path.basename(a.replace("\\", "/")) in ("weg_ab.py", "mm_wega.py") for a in cl[1:]):
            args = {cl[i]: cl[i + 1] for i in range(len(cl) - 1) if cl[i].startswith("--")}
            lane, work = LANE_OF_CPUS.get(args.get("--cpus", "")), args.get("--work", "")
            if lane and work:
                jobs[lane] = os.path.basename(work.replace("\\", "/").rstrip("/"))
    return jobs


def last_gap_time(path: Path) -> str:
    """', Lücke 0.95 % nach 3104 s' from the last parsable Gurobi progress line of a log ('' when there is none)."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, path.stat().st_size - 8192))
            tail = f.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    for line in reversed(tail):
        m = GAP_TIME.search(line)
        if m:
            return f", Lücke {m.group(1)} % nach {m.group(2)} s"
    return ""


def point_progress(pt: str, out: Path = OUT) -> str:
    """Where a running point is: monthly block k of 12 (finished, second pass, gap) or the year step (gap). Read from driver.out and the Gurobi logs."""
    d = point_dir(pt, out)
    if point_done(pt, out):
        return "Ergebnis liegt vor (Nachbearbeitung)"
    if pt.startswith("MM-") and not (d / "months").exists() and ((d / "year.out").exists() or (d / "stage1.out").exists()):
        yo = d / "year.out"                                                     # MM Weg A (mm_wega.py): stage 1 (fixed binaries), then the year solve
        return ("Jahreslösung (Weg A)" + last_gap_time(yo)) if yo.exists() else "Weg A, Stufe 1 (feste Binärvariablen)" + last_gap_time(d / "stage1.out")
    try:
        drv = (d / "driver.out").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "Start (noch kein Treiber-Log)"
    done = {int(m) for m in BLOCK_LINE.findall(drv)}
    if len(done) >= N_BLOCKS:
        return "Jahresschritt" + (last_gap_time(d / "year.out") or " (Zusammensetzen, Start-Bilanz, Speicher-Gate)")
    cur = max(done) + 1 if done else 1
    second = any(int(m) == cur for m in SECOND_PASS_LINE.findall(drv))
    logs = sorted((d / "months" / "logs").glob("gurobi_*.log"), key=lambda p: p.stat().st_mtime) if (d / "months" / "logs").exists() else []
    return f"Monatsblock {cur}/{N_BLOCKS} ({len(done)} fertig{', Zweitdurchgang' if second else ''}){last_gap_time(logs[-1]) if logs else ''}"


def life_due(st: dict, t: float | None = None) -> bool:
    """True when the last LEBENSZEICHEN is 6 h or more ago or there was none yet. The time sits in the state file, so a restart keeps the rhythm."""
    return (time.time() if t is None else t) - st.get("lebenszeichen", 0.0) >= LIFE_S


def lebenszeichen_line(out: Path = OUT) -> str:
    """The LEBENSZEICHEN event: time stamp and state of both lanes. Always yields a line (a failed read is written into it, not skipped)."""
    note = ""
    try:
        jobs = weg_ab_jobs()
    except Exception as e:
        jobs, note = {}, f" (Prozessliste nicht lesbar: {type(e).__name__}: {e})"
    parts = []
    for lane in ("A", "B"):
        pt = jobs.get(lane)
        try:
            parts.append(f"Spur {lane}: {pt}, {point_progress(pt, out)}" if pt else f"Spur {lane}: keine Rechnung")
        except Exception as e:
            parts.append(f"Spur {lane}: {pt}, Stand nicht lesbar ({type(e).__name__}: {e})")
    return ev(now(), "LEBENSZEICHEN", "", "; ".join(parts) + note)


def git(*args, timeout=180):
    return subprocess.run([GIT, *args], cwd=ROOT, capture_output=True, text=True, timeout=timeout, creationflags=CREATE_NO_WINDOW)


def push_events(msg: str, push: bool = True, sleep=time.sleep) -> bool:
    """Commit ereignisse.log only and push it. Returns True when the push went through (or push is off)."""
    rel = str(EVENTS.relative_to(ROOT)).replace("\\", "/")
    ok = False
    for k in range(4):                                        # another git process (index.lock) is retried, never forced
        a = git("add", "--", rel)
        c = git("commit", "-q", "-m", msg + "\n\nCo-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>", "--only", "--", rel)
        if a.returncode == 0 and (c.returncode == 0 or "nothing to commit" in (c.stdout + c.stderr) or "no changes added" in (c.stdout + c.stderr)):
            ok = True
            break
        sleep(5)
    if not ok:
        err(f"commit failed: {(a.stderr + c.stderr)[:300]}")
        return False
    if not push:
        return True
    branch = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if not sync_with_origin(branch):                          # author order 2026-12-21: pull --rebase before every push, never force
        return False
    p = git("push", "-q", "origin", branch)
    if p.returncode != 0:                                     # someone pushed between the pull and the push: one more round
        if sync_with_origin(branch):
            p = git("push", "-q", "origin", branch)
        if p.returncode != 0:
            err(f"push failed ({branch}): {p.stderr[:300]}")
            return False
    return True


def sync_with_origin(branch: str) -> bool:
    """Fetch origin/<branch>; if it has commits we lack, `git pull --rebase --autostash origin <branch>` (our own commits touch only
    ereignisse.log, so a conflict is not expected; if one happens the rebase is aborted and the push is retried at the next poll).
    Nothing is touched when origin has nothing new, so other modified files of the worktree are left alone."""
    f = git("fetch", "-q", "origin", branch)
    if f.returncode != 0:
        err(f"fetch failed ({branch}): {f.stderr[:300]}")
        return False
    n = git("rev-list", "--count", f"HEAD..origin/{branch}")
    if n.returncode == 0 and n.stdout.strip() in ("", "0"):
        return True
    r = git("pull", "--rebase", "--autostash", "-q", "origin", branch)
    if r.returncode != 0:
        git("rebase", "--abort")
        err(f"pull --rebase failed ({branch}): {(r.stdout + r.stderr)[:300]}")
        return False
    return True


def err(msg: str):
    LAUNCH.mkdir(parents=True, exist_ok=True)
    with open(ERRLOG, "a", encoding="utf-8") as f:
        f.write(f"[{now()}] {msg}\n")


def append_events(lines: list[str]):
    EVENTS.parent.mkdir(parents=True, exist_ok=True)
    new = not EVENTS.exists()
    with open(EVENTS, "a", encoding="utf-8", newline="\n") as f:
        if new:
            f.write(HEADER)
        f.write("\n".join(lines) + "\n")


def heartbeat_fresh() -> bool:
    try:
        return time.time() - HEART.stat().st_mtime < HEART_FRESH_S
    except OSError:
        return False


def start_heartbeat_thread():
    """Heartbeat from a daemon thread: 'fresh' then means 'process alive', also while the main loop waits for a slow git push."""
    import threading

    def beat():
        while True:
            try:
                HEART.write_text(now(), encoding="utf-8")
            except OSError:
                pass
            time.sleep(15)
    threading.Thread(target=beat, daemon=True).start()


def own_start_event() -> str:
    try:
        import psutil
        me = psutil.Process()
        par = me.parent()
        chain = []
        p = par
        while p is not None and len(chain) < 6:
            chain.append(f"{p.name()}({p.pid})")
            p = p.parent()
        parent_txt = " <- ".join(chain) or "(kein Elternprozess)"
    except Exception as e:
        parent_txt = f"(nicht lesbar: {e})"
    return ev(now(), "WAECHTER", "", f"gestartet pid={os.getpid()}, Aufrufkette: {parent_txt}; Session-Id {os.environ.get('SESSIONNAME', '?')}, "
                                     f"Aufgabe v14_watch")


def run(once: bool = False, push: bool = True, logs: dict[str, Path] | None = None):
    logs = logs or {k: LAUNCH / k for k in QUEUES}
    LAUNCH.mkdir(parents=True, exist_ok=True)
    if not once and heartbeat_fresh():
        return                                                # another watcher is alive: this instance has nothing to do
    st = load_state()
    HEART.write_text(now(), encoding="utf-8")
    if not once:
        start_heartbeat_thread()
    first = [own_start_event()]
    missing = queue_missing_at_start(logs)
    if missing:
        first.append(missing)
    lines = first + collect(st, logs)
    append_events(lines)
    pushed = push_events(f"v14 ereignisse: Wächter gestartet, {len(lines) - 1} Ereignis(se){': WARTESCHLANGE_FEHLT' if missing else ''}", push)
    st["pending_push"] = not pushed
    save_state(st)
    last_proc = 0.0
    while not once:
        time.sleep(POLL_S)
        try:                                                  # one bad poll must not kill the watcher
            lines = collect(st, logs)
            if time.time() - last_proc > PROC_CHECK_S:
                last_proc = time.time()
                lines += missing_queue_events(st, logs)
            if life_due(st):                                      # first one right after the start, then every 6 h (also across restarts)
                st["lebenszeichen"] = time.time()
                try:                                              # the sign of life must never swallow the events of this poll
                    lines.append(lebenszeichen_line())
                except Exception as e:
                    lines.append(ev(now(), "LEBENSZEICHEN", "", f"Zustand der Spuren nicht lesbar: {type(e).__name__}: {e}"))
            if lines:
                append_events(lines)
                kinds = ", ".join(sorted({l.split(" | ")[1] for l in lines}))
                pushed = push_events(f"v14 ereignisse: {len(lines)} Ereignis(se): {kinds}", push)
                st["pending_push"] = not pushed
            elif st.get("pending_push"):
                st["pending_push"] = not push_events("v14 ereignisse: Nachlieferung", push)
            save_state(st)
        except Exception as e:
            err(f"poll failed: {type(e).__name__}: {e}")
    return lines


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="process what is there and exit (test)")
    ap.add_argument("--no-push", action="store_true")
    a = ap.parse_args()
    try:
        run(a.once, not a.no_push)
    except Exception as e:                                    # never die silently: leave the reason, the task starts a new instance
        err(f"watcher crashed: {type(e).__name__}: {e}")
        raise
