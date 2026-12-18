"""v15 (order 2026-12-18): proof that the additive design key `gasboiler_min_load` changes no existing model, and what it changes in the four new ones.

The model-code change is ONE gated statement in scripts/paper_2/scenario_runner.py (a design file that carries `gasboiler_min_load` sets the minimum load
of `gasboiler_main`; without the key nothing is touched). Reference = the state of the tag p2-v15-mm (model-code key e070833f6bff1f68).

Same method as v14_model_proof.py / v15_model_proof.py: every case is BUILT without a solve (the real scenario runner, real inputs, the real design file) and the
built Pyomo model is streamed through the LP writer into a SHA-256 per section (never stored). Cases (all existing designs):
  * the 46 Stadtbach builds of v15_model_proof.sb_jobs() -- reference = the hashes stored on 2026-12-11 with the tag code (output/v15/_proof/v15);
  * the Memmingen cases: the two MM alignment cases x 3 windows + handoff block, the ten finished MM base designs as year model (+ handoff block for those with
    a store) -- reference = built with the code of a git worktree of the tag (`baseline`);
  * the eight +-30 % designs are the same code path as their base design (other input file, selected by ENERGIS_INPUT_ROOT) and are not built again.
New: the four designs `MM-<HK>-WP0-T{0,14}-<site>-minlast0` as year model (current code only) against their base design (current code): which LP sections differ.

  python scripts/paper_2/v15_minload_proof.py run --workers 3 --group 1            # current code -> output/v15/_proof_minload/new
  python scripts/paper_2/v15_minload_proof.py baseline --worktree C:/tmp/fb15b --workers 3 --group 1
  python scripts/paper_2/v15_minload_proof.py compare --report docs/paper_2/agent_reports/v15/tables/modellbeleg_minlast.md

`--group 1` pins every build to CPUs of the second processor group (CPU sets), so the solver lanes on CPUs 0-31 of the first group are not disturbed.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import queue
import re
import struct
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes as wt
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import v14_model_proof as P  # noqa: E402
import v15_model_proof as P15  # noqa: E402

OUTD = ROOT / "output" / "v15" / "_proof_minload"
NEW_DIR, OLD_DIR = OUTD / "new", OUTD / "old"
SB_STORED = P15.NEW_DIR                                   # output/v15/_proof/v15: SB builds of the tag code, 2026-12-11
VARIANT_SUFFIX = ("-plus30", "-minus30", "-minlast0")
MM_SOC = (0.25 * 14.0, 0.4 * 14.0)                        # handoff block of a 14 MWh store (the SB proof uses 36.5 / 58.4 MWh of the 146 MWh store)


# ---------------------------------------------------------------- jobs
def _finished() -> list[str]:
    rows = P.RUNS.read_text(encoding="utf-8").splitlines()[1:]
    return [r.split(",", 1)[0] for r in rows if r.strip()]


def mm_scenario(rid: str) -> str:
    m = re.fullmatch(r"MM-(HK\w+?)-WP(\d+)-T(\d+)-(none|hub|source)", rid)
    assert m, rid
    return f"MM-{P.SITE_SCEN[m.group(4)]}-{m.group(1)}"


def mm_designs() -> list[str]:
    return sorted(r for r in _finished() if r.startswith("MM-") and not r.endswith(VARIANT_SUFFIX))


def mm_jobs() -> list[dict]:
    J = []
    for scen, d in P.ALIGN_CASES:
        if not scen.startswith("MM"):
            continue
        for w in P.WINDOWS:
            J.append(dict(name=f"align__{scen}__{w}", scen=scen, design=str(P.DES_ALIGN / f"{d}.yaml"), win=w, soc=None, new_only=False, heavy=(w == "year"), env={}))
        J.append(dict(name=f"align__{scen}__block_dec_handoff", scen=scen, design=str(P.DES_ALIGN / f"{d}.yaml"), win="block_dec", soc=MM_SOC,
                      new_only=False, heavy=False, env={}))
    for rid in mm_designs():
        J.append(dict(name=f"design__{rid}__year", scen=mm_scenario(rid), design=str(P.DES / f"{rid}.yaml"), win="year", soc=None, new_only=False, heavy=True, env={}))
        if int(re.search(r"-T(\d+)-", rid).group(1)) > 0:
            J.append(dict(name=f"design__{rid}__block_dec_handoff", scen=mm_scenario(rid), design=str(P.DES / f"{rid}.yaml"), win="block_dec", soc=MM_SOC,
                          new_only=False, heavy=False, env={}))
    return J


def minload_jobs() -> list[dict]:
    return [dict(name=f"design__{rid}-minlast0__year", scen=mm_scenario(rid), design=str(P.DES / f"{rid}-minlast0.yaml"), win="year", soc=None, new_only=True,
                 heavy=True, env={}) for rid in ("MM-HK2-WP0-T0-none", "MM-HK0-WP0-T0-none", "MM-HK2-WP0-T14-hub", "MM-HK0-WP0-T14-hub")]


def sb_stored(j: dict) -> Path | None:
    f = SB_STORED / f"{j['name']}.json"
    return f if f.exists() and json.loads(f.read_text(encoding="utf-8")).get("status") == "ok" else None


def all_jobs() -> list[dict]:
    P15._finished = lambda: [r for r in _finished() if r.startswith("SB-")]      # runs_v14.csv now holds MM rows too; the SB job list of v15_model_proof knows SB only
    return [dict(j, env=j.get("env") or {}) for j in P15.sb_jobs()] + mm_jobs() + minload_jobs()


# ---------------------------------------------------------------- pinning to the second processor group (CPU sets)
def cpu_set_ids(group: int) -> list[int]:
    k = ctypes.windll.kernel32
    n = wt.ULONG(0)
    k.GetSystemCpuSetInformation(None, 0, ctypes.byref(n), wt.HANDLE(-1), 0)
    buf = ctypes.create_string_buffer(n.value)
    if not k.GetSystemCpuSetInformation(buf, n.value, ctypes.byref(n), wt.HANDLE(-1), 0):
        raise OSError("GetSystemCpuSetInformation failed")
    out, off = [], 0
    while off < n.value:
        size, typ = struct.unpack_from("<II", buf, off)
        if typ == 0:
            cid, grp, _lp = struct.unpack_from("<IHB", buf, off + 8)
            if grp == group:
                out.append(cid)
        off += size
    return out


def pin_group(pid: int, ids: list[int]) -> bool:
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = wt.HANDLE
    h = k.OpenProcess(0x2000, False, pid)                       # PROCESS_SET_LIMITED_INFORMATION
    if not h:
        return False
    arr = (ctypes.c_ulong * len(ids))(*ids)
    ok = bool(k.SetProcessDefaultCpuSets(h, arr, len(ids)))
    k.CloseHandle(h)
    return ok


def _env(j: dict, outdir: Path) -> dict:
    env = P.env_of(j, outdir)
    env.update(j.get("env") or {})
    return env


def _build(j: dict, outdir: Path, cwd: Path, child: Path, ids: list[int] | None, cpu: int, min_free_gb: float, extra_env: dict) -> str:
    import psutil
    res = outdir / f"{j['name']}.json"
    if res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "ok":
        return "reused"
    if j["heavy"]:
        while True:
            with P.START_LOCK:
                if time.time() - P.LAST_HEAVY[0] > 120 and psutil.virtual_memory().available / 2**30 >= min_free_gb:
                    P.LAST_HEAVY[0] = time.time()
                    break
            time.sleep(20)
    res.unlink(missing_ok=True)
    env = _env(j, outdir)
    env.update(extra_env)
    with open(outdir / f"{j['name']}.out", "w", encoding="utf-8") as fh:
        p = subprocess.Popen([sys.executable, str(child), "child", str(res), j["scen"]], cwd=cwd, env=env, stdout=fh, stderr=subprocess.STDOUT)
        pinned = pin_group(p.pid, ids) if ids else False
        if not pinned:
            try:
                psutil.Process(p.pid).cpu_affinity([cpu])
            except Exception:
                pass
        p.wait()
    return "ok" if res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "ok" else "error"


def _drive(J: list[dict], outdir: Path, cwd: Path, child: Path, workers: int, group: int | None, cpus: list[int], min_free_gb: float, extra_env: dict, label: str,
           slot0: int = 0) -> int:
    outdir.mkdir(parents=True, exist_ok=True)
    gids = cpu_set_ids(group) if group is not None else []
    J = sorted(J, key=lambda j: not j["heavy"])
    print(f"[{time.strftime('%F %T')}] {label}: {len(J)} builds, {workers} workers" + (f", CPU group {group} ({len(gids)} CPUs)" if gids else ""), flush=True)
    lock, done = threading.Lock(), {}
    free: "queue.Queue[int]" = queue.Queue()                  # one CPU of the group per running build, handed back when it ends
    for c in gids[slot0:slot0 + workers]:
        free.put(c)

    def task(i_j):
        i, j = i_j
        cid = free.get() if gids else None
        t = time.time()
        try:
            r = _build(j, outdir, cwd, child, [cid] if cid is not None else None, cpus[i % len(cpus)], min_free_gb, extra_env)
        finally:
            if cid is not None:
                free.put(cid)
        with lock:
            done[j["name"]] = r
            print(f"[{time.strftime('%T')}] {len(done)}/{len(J)} {j['name']} {r} {time.time() - t:.0f}s", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(task, enumerate(J)))
    bad = [n for n, r in done.items() if r == "error"]
    print(f"[{time.strftime('%F %T')}] {label}: finished, {len(bad)} failed {bad}", flush=True)
    return 1 if bad else 0


def run(workers: int, group: int | None, cpus: list[int], min_free_gb: float, only: str | None, slot0: int = 0) -> int:
    J = [j for j in all_jobs() if not only or re.search(only, j["name"])]
    return _drive(J, NEW_DIR, ROOT, Path(P.__file__).resolve(), workers, group, cpus, min_free_gb, {}, "new code", slot0)


def baseline(worktree: Path, workers: int, group: int | None, cpus: list[int], min_free_gb: float, only: str | None, slot0: int = 0) -> int:
    """Everything that has no stored tag hash (the MM cases) built with the code of the tag worktree; its data files are read from the campaign worktree."""
    child = worktree / "scripts" / "paper_2" / "v14_model_proof.py"
    assert child.exists(), child
    J = [j for j in all_jobs() if not j["new_only"] and not (j["scen"].startswith("SB") and sb_stored(j)) and (not only or re.search(only, j["name"]))]
    return _drive(J, OLD_DIR, worktree, child, workers, group, cpus, min_free_gb,
                  {"CALION_EXPORT_BASE": str(OLD_DIR / "exports"), "ENERGIS_INPUT_ROOT": str(ROOT)}, f"tag code in {worktree}", slot0)


# ---------------------------------------------------------------- compare
def _load(f: Path):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def compare(report: Path | None) -> int:
    rows, bad = [], 0
    for j in all_jobs():
        if j["new_only"]:
            continue
        n = j["name"]
        fo = sb_stored(j) if j["scen"].startswith("SB") else None
        src = "stored 2026-12-11 (tag code)" if fo else "built with the tag code"
        fo = fo or OLD_DIR / f"{n}.json"
        ro, rn = _load(fo), _load(NEW_DIR / f"{n}.json")
        if not ro or not rn or ro.get("status") != "ok" or rn.get("status") != "ok":
            rows.append((n, "MISSING", src, "baseline" if not ro else "new", ""))
            bad += 1
            continue
        bo, bn = ro["builds"], rn["builds"]
        same = len(bo) == len(bn) and all(a["sha256"] == b["sha256"] and a["lines"] == b["lines"] for a, b in zip(bo, bn))
        bad += 0 if same else 1
        rows.append((n, "IDENTICAL" if same else "DIFFERENT", src, bo[-1]["sha256"][:16], str(bo[-1]["lines"])))
    n_id = sum(1 for r in rows if r[1] == "IDENTICAL")
    L = ["# Modellbeleg: Entwurfsschlüssel `gasboiler_min_load` (v15, Anordnung 2026-12-18)", "",
         "Referenz = Stand des Tags p2-v15-mm (Modellcode-Schlüssel `e070833f6bff1f68`). Jeder Fall wird ohne Solver gebaut (echter Szenario-Runner, echte Eingaben, echte Entwurfsdatei); "
         "das gebaute Pyomo-Modell wird durch den LP-Schreiber in einen SHA-256 je Abschnitt (Zielfunktion, Nebenbedingungen, Schranken, Ganzzahl-Abschnitte) geleitet.", "",
         f"## A  Alle bestehenden Designs: neuer Code gegen Tag-Stand", "",
         f"**{n_id} von {len(rows)} Builds sind bitgleich; {bad} unerwartet verschieden oder fehlend.**", "",
         "| Fall | Ergebnis | Referenz | sha256 (16) | LP-Zeilen |", "|---|---|---|---|---|"]
    L += ["| " + " | ".join(r) + " |" for r in rows]
    # B: what the key does in the new designs (current code, base design vs minlast0)
    L += ["", "## B  Was der Schlüssel im Modell ändert (neuer Code, Basis-Design gegen Design mit `gasboiler_min_load: 0.0`)", "",
          "| Design | LP-Zeilen Basis → Mindestlast 0 | Ganzzahl-Zeilen Basis → 0 | Nebenbedingungen Basis → 0 | Abschnitte, die sich unterscheiden |", "|---|---|---|---|---|"]
    eff_bad = 0
    for j in minload_jobs():
        base = j["name"].replace("-minlast0", "")
        rb, rm = _load(NEW_DIR / f"{base}.json"), _load(NEW_DIR / f"{j['name']}.json")
        if not rb or not rm:
            L.append(f"| {j['name']} | fehlt | | | |")
            eff_bad += 1
            continue
        sb, sm = rb["builds"][-1], rm["builds"][-1]
        diff = sorted(k for k in set(sb["sections"]) | set(sm["sections"]) if sb["sections"].get(k, {}).get("sha256") != sm["sections"].get(k, {}).get("sha256"))
        li = lambda s, k: s["sections"].get(k, {}).get("lines", 0)  # noqa: E731
        ints = lambda s: li(s, "binary") + li(s, "general")  # noqa: E731
        L.append(f"| {j['name']} | {sb['lines']:,} → {sm['lines']:,} | {ints(sb):,} → {ints(sm):,} | {li(sb, 's.t.'):,} → {li(sm, 's.t.'):,} | {', '.join(diff) or 'keiner'} |")
        eff_bad += 0 if diff else 1
    txt = "\n".join(L) + "\n"
    print(txt[:3000])
    if report:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(txt, encoding="utf-8")
    return 1 if (bad or eff_bad) else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "baseline"):
        s = sub.add_parser(name)
        s.add_argument("--workers", type=int, default=3)
        s.add_argument("--group", type=int, default=None, help="pin to CPUs of this processor group (CPU sets), e.g. 1")
        s.add_argument("--cpus", default="32-32", help="fallback psutil affinity (group 0 only)")
        s.add_argument("--min-free-gb", type=float, default=40.0)
        s.add_argument("--only")
        s.add_argument("--slot0", type=int, default=0, help="first CPU of the group to use (so that two proof processes do not share CPUs)")
        if name == "baseline":
            s.add_argument("--worktree", required=True)
    c = sub.add_parser("compare")
    c.add_argument("--report")
    a = ap.parse_args()
    if a.cmd == "compare":
        sys.exit(compare(Path(a.report) if a.report else None))
    lo, hi = a.cpus.split("-")
    cp = list(range(int(lo), int(hi) + 1))
    sys.exit(run(a.workers, a.group, cp, a.min_free_gb, a.only, a.slot0) if a.cmd == "run"
             else baseline(Path(a.worktree), a.workers, a.group, cp, a.min_free_gb, a.only, a.slot0))
