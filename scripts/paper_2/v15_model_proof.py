"""v15 Teil B: proof that every Stadtbach (SB) model is bit-identical to the tag p2-v14-freeze-b (order 2026-12-11).

The v15 model-code change is additive and gated: `calion/utils/cop_wrapper.py` (air-source COP, reached only when the configuration has
heat_pumps.cop.air_source_regression -- only Memmingen) and `scripts/paper_2/scenario_runner.py` (source temperature = outdoor temperature only for
a heat pump with `air_source: true` -- only Memmingen). Memmingen (MM) changes on purpose (new input file, air heat pump); SB must not.

How (same as v14_model_proof.py): every SB case (the SB alignment cases x 3 windows + the handoff block, every finished SB design as year model and
handoff block) is BUILT without a solve with the real scenario runner / data / design file, the built Pyomo model is streamed through the LP writer into
a SHA-256 per section (never stored). Reference = the hashes of the tag state:
  * the 38 builds that v14_model_proof.py stored on 2026-12-10 under output/v14/_proof/new (model code unchanged since: last model commit 31843cf,
    2026-12-10 11:05, proof run started 11:06);
  * for the SB designs that were finished later (no stored hash): built again here with the code of the TAG itself (git worktree of p2-v14-freeze-b,
    its own v14_model_proof.py as child), `baseline` command.

  python scripts/paper_2/v15_model_proof.py run --workers 3                         # new code (current worktree) -> output/v15/_proof/v15
  python scripts/paper_2/v15_model_proof.py baseline --worktree <path-of-tag-worktree>   # tag code for the designs without stored hash
  python scripts/paper_2/v15_model_proof.py compare --report docs/paper_2/agent_reports/v15/tables/modellbeleg_sb.md
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import v14_model_proof as P  # noqa: E402

BASE_STORED = ROOT / "output" / "v14" / "_proof" / "new"
P15 = ROOT / "output" / "v15" / "_proof"
NEW_DIR, BASE_DIR = P15 / "v15", P15 / "freeze_b"


EXTRA = (("SB-HK2-WP0-T146-hub-mask", {"CALION_TES_DISCHARGE_MODE": "mask"}),      # v15 C1: the mask point (direct discharge only, env setting)
         ("SB-HK2-WP0-T146-hub-100MW", {}))                                          # v15 C3: 100 MW connection (new design file, same model code path)
_env_of = P.env_of


def _env_with_job_env(j, outdir):
    env = _env_of(j, outdir)
    env.update(j.get("env") or {})
    return env


P.env_of = _env_with_job_env


def sb_jobs() -> list[dict]:
    P.finished_designs = lambda: sorted(r for r in _finished() if not r.endswith(("-mask", "-100MW")))
    J = [j for j in P.jobs(include_new_only=True) if j["scen"].startswith("SB")]
    for rid, env in EXTRA:                                  # designs of the v15 SB points (scenario of the hub design), year model each
        J.append(dict(name=f"design__{rid}__year", scen="SB-S1-HK2", design=str(P.DES / f"{rid}.yaml"), win="year", soc=None,
                      new_only=False, heavy=True, env=env))
    return J


def _finished() -> list[str]:
    rows = P.RUNS.read_text(encoding="utf-8").splitlines()[1:]
    return [r.split(",", 1)[0] for r in rows if r.strip()]


def stored(j: dict) -> Path | None:
    f = BASE_STORED / f"{j['name']}.json"
    return f if f.exists() and json.loads(f.read_text(encoding="utf-8")).get("status") == "ok" else None


def run(workers: int, cpus: list[int], min_free_gb: float, only: str | None) -> int:
    P.PROOF = P15
    outdir = NEW_DIR
    outdir.mkdir(parents=True, exist_ok=True)
    J = [j for j in sb_jobs() if not only or re.search(only, j["name"])]
    J.sort(key=lambda j: not j["heavy"])
    print(f"[{time.strftime('%F %T')}] v15 (SB only): {len(J)} builds, {workers} workers", flush=True)
    lock, done = threading.Lock(), {}

    def task(i_j):
        i, j = i_j
        n, r = P.one(j, outdir, cpus[i % len(cpus)], min_free_gb)
        with lock:
            done[n] = r
            print(f"[{time.strftime('%T')}] {len(done)}/{len(J)} {n} {r}", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(task, enumerate(J)))
    bad = [n for n, r in done.items() if r["status"] != "ok"]
    print(f"[{time.strftime('%F %T')}] finished, {len(bad)} failed {bad}", flush=True)
    return 1 if bad else 0


def baseline(worktree: Path, workers: int, cpus: list[int], min_free_gb: float, only: str | None = None) -> int:
    """Build the SB cases that have no stored hash with the code of the given worktree (child of that worktree's own v14_model_proof.py).

    Tag worktree for everything except the mask point; the mask point (env CALION_TES_DISCHARGE_MODE, introduced in Teil A, commit d1236e3) needs
    a worktree of that commit: the tag code does not know the setting (--only mask)."""
    import psutil
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    J = [j for j in sb_jobs() if stored(j) is None and (not only or re.search(only, j["name"]))]
    J.sort(key=lambda j: not j["heavy"])
    child = worktree / "scripts" / "paper_2" / "v14_model_proof.py"
    assert child.exists(), child
    exp = BASE_DIR / "exports"
    print(f"[{time.strftime('%F %T')}] baseline with the code in {worktree}: {len(J)} builds", flush=True)

    def one(i_j):
        i, j = i_j
        res = BASE_DIR / f"{j['name']}.json"
        if res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "ok":
            return j["name"], "reused"
        if j["heavy"]:
            while psutil.virtual_memory().available / 2**30 < min_free_gb:
                time.sleep(20)
        res.unlink(missing_ok=True)
        env = P.env_of(j, BASE_DIR)
        env["CALION_EXPORT_BASE"] = str(exp)
        t = time.time()
        with open(BASE_DIR / f"{j['name']}.out", "w", encoding="utf-8") as fh:
            p = subprocess.Popen([sys.executable, str(child), "child", str(res), j["scen"]], cwd=worktree, env=env,
                                 stdout=fh, stderr=subprocess.STDOUT)
            try:
                psutil.Process(p.pid).cpu_affinity([cpus[i % len(cpus)]])
            except Exception:
                pass
            p.wait()
        ok = res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "ok"
        print(f"[{time.strftime('%T')}] {j['name']} {'ok' if ok else 'ERROR'} {time.time() - t:.0f}s", flush=True)
        return j["name"], "ok" if ok else "error"

    with ThreadPoolExecutor(max_workers=workers) as ex:
        r = list(ex.map(one, enumerate(J)))
    return 1 if any(s == "error" for _, s in r) else 0


def compare(report: Path | None, header: str) -> int:
    rows, bad = [], 0
    for j in sb_jobs():
        n = j["name"]
        fo = stored(j)
        src = "stored 2026-12-10 (tag code)"
        if fo is None:
            fo = BASE_DIR / f"{n}.json"
            src = ("built with the code of commit d1236e3 (Teil A: mask mode; the tag does not know it)" if n.endswith("mask__year")
                   else "built with the tag code")
        fn = NEW_DIR / f"{n}.json"
        if j["new_only"] and not fo.exists():
            src = "-"
        expected_diff = n.endswith("100MW__year")
        if expected_diff:        # the tag code refuses this design (uniform 50 MW rule): reference = the finished hub point built by the NEW code
            fo = NEW_DIR / "design__SB-HK2-WP0-T146-hub__year.json"
            src = "new code, hub point with 50 MW -- the two must differ ONLY through the connection power"
        ro = json.loads(fo.read_text(encoding="utf-8")) if fo.exists() else None
        rn = json.loads(fn.read_text(encoding="utf-8")) if fn.exists() else None
        if not ro or not rn or ro.get("status") != "ok" or rn.get("status") != "ok":
            rows.append((n, "MISSING", src, "baseline" if not ro else "", "new" if not rn else "", ""))
            bad += 1
            continue
        bo, bn = ro["builds"], rn["builds"]
        same = len(bo) == len(bn) and all(a["sha256"] == b["sha256"] and a["lines"] == b["lines"] for a, b in zip(bo, bn))
        note = ""
        if not same:
            bad += 0 if expected_diff else 1
            diff = [k for k in set(bo[-1]["sections"]) | set(bn[-1]["sections"])
                    if bo[-1]["sections"].get(k, {}).get("sha256") != bn[-1]["sections"].get(k, {}).get("sha256")]
            note = ("expected: " if expected_diff else "") + "differs in: " + ", ".join(sorted(diff))                 + (f"; LP lines {bo[-1]['lines']} vs {bn[-1]['lines']}" if expected_diff else "")
        rows.append((n, ("IDENTICAL" if same else "DIFFERENT (expected)" if expected_diff else "DIFFERENT"), src, bo[-1]["sha256"][:16],
                     str(bo[-1]["lines"]), note))
    lines = [header, "", "| case | result | reference | sha256 (16) | LP lines | note |", "|---|---|---|---|---|---|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    n_id = sum(1 for r in rows if r[1] == "IDENTICAL")
    n_exp = sum(1 for r in rows if r[1].startswith("DIFFERENT (expected)"))
    lines += ["", f"**{n_id} of {len(rows)} SB builds bit-identical to the reference (LP hash over objective, constraints, bounds, integer sections); "
                  f"{n_exp} differ as intended (100 MW connection); {bad} unexpectedly different or missing.**"]
    txt = "\n".join(lines)
    print(txt)
    if report:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(txt + "\n", encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "baseline"):
        s = sub.add_parser(name)
        s.add_argument("--workers", type=int, default=3)
        s.add_argument("--cpus", default="36-43")
        s.add_argument("--min-free-gb", type=float, default=35.0)
        if name == "run":
            s.add_argument("--only")
        else:
            s.add_argument("--worktree", required=True)
            s.add_argument("--only")
    c = sub.add_parser("compare")
    c.add_argument("--report")
    c.add_argument("--header", default="SB models: new code vs p2-v14-freeze-b")
    a = ap.parse_args()
    if a.cmd in ("run", "baseline"):
        lo, hi = a.cpus.split("-")
        cp = list(range(int(lo), int(hi) + 1))
        sys.exit(run(a.workers, cp, a.min_free_gb, a.only) if a.cmd == "run"
                 else baseline(Path(a.worktree), a.workers, cp, a.min_free_gb, a.only))
    sys.exit(compare(Path(a.report) if a.report else None, a.header))
