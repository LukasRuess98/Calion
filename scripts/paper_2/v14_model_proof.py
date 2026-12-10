"""v14 proof of unchanged model code (order 2026-12-10, before tag p2-v14-freeze-b).

The model code is changed ADDITIVELY (new scenario SB-S1-HK2RL35, new optional terminal-SOC mode CALION_SOC_END_MODE=ge that is only
set by weg_ab.py for a retry of the last month block). With default settings every model that was built before must be identical.

How: every case is built WITHOUT a solve (CALION_BUILD_ONLY=1, the real scenario runner, real input data, the real design file) and the
built Pyomo model is streamed through the LP writer into a SHA-256 (never stored). The hash is taken per section of the LP file
(objective / constraints = matrix + right hand sides / bounds / integer sections) and over everything. Run once with the OLD code, once
with the NEW code (same command, other --label), then `compare`.

  python scripts/paper_2/v14_model_proof.py run --label old --workers 3
  python scripts/paper_2/v14_model_proof.py run --label new --workers 3
  python scripts/paper_2/v14_model_proof.py compare --report docs/paper_2/agent_reports/v14/tables/modellbeleg.md

Cases: (A) the 6 cases of the alignment test x 3 windows (year, block_feb, block_dec) as align_test builds them, plus the block_dec window in
SOC mode handoff with a fixed end state (exactly the branch that the change touches); (B) the 13 finished designs as year model, plus the
handoff block for the designs with a TES. The 7th alignment case (SB-S1-HK2RL35, new scenario) exists only in the new code and is listed as
'new only'.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import runpy
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROOF = ROOT / "output" / "v14" / "_proof"
DES = ROOT / "output" / "v14" / "_designs"
DES_ALIGN = ROOT / "output" / "v14" / "_designs_align"
RUNS = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "runs_v14.csv"

# the alignment cases (same list and reference return temperatures as scripts/paper_2/v12/align_test.py)
ALIGN_CASES = [("SB-S3-HK0", "SB-HK0-WP8-T146-source"), ("SB-S1-HK2", "SB-HK2-WP8-T146-hub"),
               ("MM-S3-HK0", "MM-HK0-WP1-T14-source"), ("MM-S1-HK2", "MM-HK2-WP1-T14-hub"),
               ("SB-S3-HK2RL35", "SB-HK2RL35-WP8-T146-source"), ("SB-S1-HK0", "SB-HK0-WP8-T146-hub")]
NEW_ONLY_CASES = [("SB-S1-HK2RL35", "SB-HK2RL35-WP8-T146-hub")]          # exists only in the new code
REF_TRL = {"SB-S3-HK0": "61.53", "SB-S1-HK0": "61.53", "SB-S1-HK2": "45", "SB-S3-HK2RL35": "35", "SB-S1-HK2RL35": "35",
           "MM-S3-HK0": "63.6", "MM-S1-HK2": "51"}
WINDOWS = {"year": (None, None), "block_feb": ("2025-02-01 00:00", "2025-03-07 23:00"),
           "block_dec": ("2025-12-01 00:00", "2025-12-31 23:00")}
SITE_SCEN = {"none": "S0", "hub": "S1", "source": "S3"}
SECTIONS = {"min", "max", "minimize", "maximize", "s.t.", "bounds", "binary", "general", "end"}


# ------------------------------------------------------------------ child: build + hash
class HashStream:
    """file-like for LPWriter: hashes the whole text and every section of the LP file, stores nothing."""

    def __init__(self):
        self.all = hashlib.sha256()
        self.sec: dict[str, "hashlib._Hash"] = {}
        self.lines: dict[str, int] = {}
        self.cur, self.buf = "head", ""

    def _line(self, ln: str):
        if ln in SECTIONS:
            self.cur = ln
        b = (ln + "\n").encode()
        self.all.update(b)
        self.sec.setdefault(self.cur, hashlib.sha256()).update(b)
        self.lines[self.cur] = self.lines.get(self.cur, 0) + 1

    def write(self, s):
        self.buf += s
        *done, self.buf = self.buf.split("\n")
        for ln in done:
            self._line(ln)
        return len(s)

    def finish(self) -> dict:
        if self.buf:
            self._line(self.buf)
            self.buf = ""
        return {"sha256": self.all.hexdigest(), "lines": sum(self.lines.values()),
                "sections": {k: {"sha256": h.hexdigest(), "lines": self.lines[k]} for k, h in self.sec.items()}}


def child(out_json: str, scenario: str):
    sys.path.insert(0, str(ROOT))           # started as a script: only scripts/paper_2 is on the path, `-m scripts.paper_2...` needs the root
    import calion.run.solver as S
    from pyomo.repn.plugins.lp_writer import LPWriter
    orig, seen = S.build_model, []

    def patched(*a, **k):
        m = orig(*a, **k)
        if m is not None:
            hs, t = HashStream(), time.time()
            LPWriter().write(m, hs, symbolic_solver_labels=True)
            r = hs.finish()
            r["write_s"] = round(time.time() - t, 1)
            if os.environ.get("CALION_PROOF_INSPECT"):        # bounds of the last storage state E[T] (terminal SOC mode check, see test of v14-b)
                import pyomo.environ as pyo
                ins = {}
                for v in m.component_objects(pyo.Var, active=True):
                    if v.local_name.startswith("tes") and v.local_name.endswith("_E") and v.is_indexed():
                        k = max(v.keys())
                        ins[v.local_name] = {"t": k, "lb": v[k].lb, "ub": v[k].ub, "fixed": v[k].fixed, "value": v[k].value}
                r["inspect"] = ins
            seen.append(r)
            Path(out_json).write_text(json.dumps({"status": "ok", "scenario": scenario, "builds": seen}, indent=1), encoding="utf-8")
        return m

    S.build_model = patched
    sys.argv = ["scenario_runner", "-s", scenario, "-g", "1"]
    runpy.run_module("scripts.paper_2.scenario_runner", run_name="__main__")


# ------------------------------------------------------------------ driver
def finished_designs() -> list[str]:
    rows = RUNS.read_text(encoding="utf-8").splitlines()[1:]
    return sorted(r.split(",", 1)[0] for r in rows if r.strip())


def scenario_of(rid: str) -> str:
    m = re.fullmatch(r"SB-(HK\w+?)-WP(\d+)-T(\d+)-(none|hub|source)", rid)
    assert m, rid
    return f"SB-{SITE_SCEN[m.group(4)]}-{m.group(1)}"


def jobs(include_new_only: bool) -> list[dict]:
    J = []
    cases = ALIGN_CASES + (NEW_ONLY_CASES if include_new_only else [])
    for scen, d in cases:
        for w in WINDOWS:
            J.append(dict(name=f"align__{scen}__{w}", scen=scen, design=str(DES_ALIGN / f"{d}.yaml"), win=w, soc=None,
                          new_only=(scen, d) in NEW_ONLY_CASES, heavy=(w == "year")))
        tes = 14.0 if scen.startswith("MM") else 146.0
        J.append(dict(name=f"align__{scen}__block_dec_handoff", scen=scen, design=str(DES_ALIGN / f"{d}.yaml"), win="block_dec",
                      soc=(0.25 * tes, 0.4 * tes), new_only=(scen, d) in NEW_ONLY_CASES, heavy=False))
    for rid in finished_designs():
        scen = scenario_of(rid)
        J.append(dict(name=f"design__{rid}__year", scen=scen, design=str(DES / f"{rid}.yaml"), win="year", soc=None,
                      new_only=False, heavy=True))
        if re.search(r"-T(\d+)-", rid) and int(re.search(r"-T(\d+)-", rid).group(1)) > 0:
            J.append(dict(name=f"design__{rid}__block_dec_handoff", scen=scen, design=str(DES / f"{rid}.yaml"), win="block_dec",
                          soc=(36.5, 58.4), new_only=False, heavy=False))
    return J


def env_of(j: dict, outdir: Path) -> dict:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_BUILD_ONLY="1", CALION_NO_SOLFILES="1", CALION_HP_DEFAULT_CHANNEL="off",
               CALION_OUT_BASE=str(outdir / "out" / j["name"]), CALION_FIXED_DESIGN=str(j["design"]))
    for k in ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_WARMSTART_DUMP", "CALION_REF_TRL_C", "CALION_REF_TVL_AVG_C",
              "CALION_PEAK_CAP_MW", "CALION_DEMAND_CHARGE_OFF", "CALION_SOC_MODE", "CALION_SOC_END_MODE", "CALION_SOC_START_MWH",
              "CALION_SOC_END_MWH", "CALION_SOC_START_VALUE", "CALION_SOC_END_VALUE", "CALION_ALIGN_PROBE"):
        env.pop(k, None)
    if j["scen"].startswith("MM"):
        env["CALION_DIAGNOSTIC_ALLOW_GAPS"] = "1"
    a, b = WINDOWS[j["win"]]
    if a:                                   # as decompose.run_block / align_test build a Weg-AB month block
        env.update(CALION_HORIZON_START=a, CALION_HORIZON_END=b, CALION_DEMAND_CHARGE_OFF="1", CALION_PEAK_CAP_MW="1000",
                   CALION_REF_TRL_C=REF_TRL.get(j["scen"], "50"), CALION_REF_TVL_AVG_C="80")
    if j["soc"]:                            # the branch of component_assembler that the change touches: handoff with a fixed end state
        env.update(CALION_SOC_MODE="handoff", CALION_SOC_START_MWH=repr(j["soc"][0]), CALION_SOC_END_MWH=repr(j["soc"][1]),
                   CALION_SOC_START_VALUE="0", CALION_SOC_END_VALUE="0")
    return env


START_LOCK, LAST_HEAVY = threading.Lock(), [0.0]


def one(j: dict, outdir: Path, cpu: int, min_free_gb: float) -> tuple[str, dict]:
    res = outdir / f"{j['name']}.json"
    if res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "ok":
        return j["name"], {"status": "ok", "reused": True}
    import psutil
    if j["heavy"]:                           # RAM gate (other accounts share the server) + stagger so that the memory of a start is visible
        while True:
            with START_LOCK:
                if time.time() - LAST_HEAVY[0] > 120 and psutil.virtual_memory().available / 2**30 >= min_free_gb:
                    LAST_HEAVY[0] = time.time()
                    break
            time.sleep(20)
    res.unlink(missing_ok=True)
    t = time.time()
    with open(outdir / f"{j['name']}.out", "w", encoding="utf-8") as fh:
        p = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "child", str(res), j["scen"]], cwd=ROOT,
                             env=env_of(j, outdir), stdout=fh, stderr=subprocess.STDOUT)
        try:
            psutil.Process(p.pid).cpu_affinity([cpu])
        except Exception:
            pass
        p.wait()
    ok = res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "ok"
    return j["name"], {"status": "ok" if ok else "error", "wall_s": round(time.time() - t, 1)}


def run(label: str, workers: int, cpus: list[int], min_free_gb: float, only: str | None):
    outdir = PROOF / label
    outdir.mkdir(parents=True, exist_ok=True)
    J = [j for j in jobs(include_new_only=(label == "new")) if not only or re.search(only, j["name"])]
    J.sort(key=lambda j: not j["heavy"])                      # heavy year builds first
    print(f"[{time.strftime('%F %T')}] {label}: {len(J)} builds, {workers} workers", flush=True)
    lock, done = threading.Lock(), {}

    def task(i_j):
        i, j = i_j
        n, r = one(j, outdir, cpus[i % len(cpus)], min_free_gb)
        with lock:
            done[n] = r
            print(f"[{time.strftime('%T')}] {len(done)}/{len(J)} {n} {r}", flush=True)
        return n, r

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(task, enumerate(J)))
    bad = [n for n, r in done.items() if r["status"] != "ok"]
    print(f"[{time.strftime('%F %T')}] {label}: finished, {len(bad)} failed {bad}", flush=True)
    return 1 if bad else 0


def compare(report: Path | None) -> int:
    old, new = PROOF / "old", PROOF / "new"
    rows, bad = [], 0
    for j in jobs(include_new_only=True):
        n = j["name"]
        fo, fn = old / f"{n}.json", new / f"{n}.json"
        ro = json.loads(fo.read_text(encoding="utf-8")) if fo.exists() else None
        rn = json.loads(fn.read_text(encoding="utf-8")) if fn.exists() else None
        if j["new_only"]:
            rows.append((n, "new only", rn["builds"][0]["sha256"][:16] if rn else "missing", rn["builds"][0]["lines"] if rn else "", ""))
            if not rn:
                bad += 1
            continue
        if not ro or not rn:
            rows.append((n, "MISSING", "old" if not ro else "", "new" if not rn else "", ""))
            bad += 1
            continue
        bo, bn = ro["builds"], rn["builds"]
        same = len(bo) == len(bn) and all(a["sha256"] == b["sha256"] and a["lines"] == b["lines"] for a, b in zip(bo, bn))
        secs = ""
        if not same:
            bad += 1
            diff = [k for k in set(bo[-1]["sections"]) | set(bn[-1]["sections"])
                    if bo[-1]["sections"].get(k, {}).get("sha256") != bn[-1]["sections"].get(k, {}).get("sha256")]
            secs = "differs in: " + ", ".join(sorted(diff))
        rows.append((n, "IDENTICAL" if same else "DIFFERENT", bo[-1]["sha256"][:16], bo[-1]["lines"], secs))
    lines = ["| case | result | sha256 (16) | LP lines | note |", "|---|---|---|---|---|"]
    lines += [f"| {n} | {s} | {h} | {c} | {x} |" for n, s, h, c, x in rows]
    txt = "\n".join(lines)
    print(txt)
    print(f"\n{len(rows)} cases, {bad} not identical/missing")
    if report:
        report.write_text(txt + "\n", encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        child(sys.argv[2], sys.argv[3])
        sys.exit(0)
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--label", required=True, choices=["old", "new"])
    r.add_argument("--workers", type=int, default=3)
    r.add_argument("--cpus", default="32-39")
    r.add_argument("--min-free-gb", type=float, default=35.0)
    r.add_argument("--only")
    c = sub.add_parser("compare")
    c.add_argument("--report")
    a = ap.parse_args()
    if a.cmd == "run":
        lo, hi = a.cpus.split("-")
        sys.exit(run(a.label, a.workers, list(range(int(lo), int(hi) + 1)), a.min_free_gb, a.only))
    sys.exit(compare(Path(a.report) if a.report else None))
