"""v17 Teil 0 (order 2026-12-22): checks WITHOUT a solver. Builds only (CALION_BUILD_ONLY=1, the real scenario runner, the real inputs, the real design files).

  0.1  bit identity: the five T0 reference points and the five base hub points (both networks, both stages) are built again; the LP hash (SHA-256 over objective,
       constraints, bounds, integer sections of the built Pyomo model, as in v14/v15) must equal the campaign state (hashes of the proof of v15, tag code and
       the state of 2026-12-18)
  0.2  the smallest and the largest NEW point per network and level: built (no LP written), the storage block of the built model is read: V, tank count,
       CAPEX, connection power, the right-hand side of the power rows, standing loss
  0.6  feeder lines of DHN-A (scenarios SB-S0-HK0-FL / SB-S0-HK2-FL / SB-S1-HK2-FL): LP row diff against the base scenario, row by row

  python scripts/paper_2/v17_teil0.py designs
  python scripts/paper_2/v17_teil0.py build --kind light|block|year|all [--workers 3] [--group 1] [--only REGEX]
  python scripts/paper_2/v17_teil0.py evaluate            (tables under docs/paper_2/agent_reports/v17/tables/)

The builds run on the CPUs of the SECOND processor group (CPU sets), not on the solver lanes (CPUs 0-31).
"""
from __future__ import annotations

import argparse
import json
import pickle
import queue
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
import v15_minload_proof as M  # noqa: E402  (CPU-set pinning)
import v17_designs as D  # noqa: E402

OUT = ROOT / "output" / "v17" / "_proof"
CHILD = HERE / "v17_build_child.py"
OBJ_CHILD = HERE / "v17_obj_child.py"
TABLES = ROOT / "docs" / "paper_2" / "agent_reports" / "v17" / "tables"
V14_DES = ROOT / "output" / "v14" / "_designs"
V17_DES = D.DES

# reference return temperatures of the block windows (as align_test / v14_model_proof): the feeder scenarios use the same value as their base scenario
P.REF_TRL.update({"SB-S0-HK0": "61.53", "SB-S0-HK0-FL": "61.53", "SB-S0-HK2": "45", "SB-S0-HK2-FL": "45", "SB-S1-HK2-FL": "45"})

REF_POINTS = [f"SB-{hk}-WP0-T0-none" for hk in ("HK0", "HK2", "HK2RL35")] + [f"SB-{hk}-WP0-T146-hub" for hk in ("HK0", "HK2", "HK2RL35")] \
    + [f"MM-{hk}-WP0-T0-none" for hk in ("HK0", "HK2")] + [f"MM-{hk}-WP0-T14-hub" for hk in ("HK0", "HK2")]
MAP_REFS = {"SB-HK2-WP0-T0-none"}                                          # row maps kept for the year-level feeder diff
FEEDER_PAIRS = [("SB-HK0-WP0-T0-none", "SB-HK0-WP0-T0-none-FL"), ("SB-HK2-WP0-T0-none", "SB-HK2-WP0-T0-none-FL"),
                ("SB-HK2-WP8-T0-none", "SB-HK2-WP8-T0-none-FL"), ("SB-HK2-WP0-T146-hub", "SB-HK2-WP0-T146-hub-FL")]
YEAR_FEEDER = ("SB-HK2-WP0-T0-none", "SB-HK2-WP0-T0-none-FL")
A2_POINTS = {"SB-HK2-WP0-T585-hub-100MW": "SB-HK2-WP0-T585-hub", "SB-HK2-WP0-T73-hub-25MW": "SB-HK2-WP0-T73-hub"}        # A2 point -> the same size with the uniform 50 MW
MM_SOC = M.MM_SOC
SB_SOC = (36.5, 58.4)


def design_file(rid: str) -> Path:
    f = V17_DES / f"{rid}.yaml"
    return f if f.exists() else V14_DES / f"{rid}.yaml"


def _scen(rid: str) -> str:
    return D.scenario_of(rid)


def jobs() -> list[dict]:
    J = []
    for rid in REF_POINTS:                                                 # 0.1
        J.append(dict(name=f"ref__{rid}__year", kind="year", verb="child", scen=_scen(rid), design=str(design_file(rid)), win="year", soc=None, heavy=True,
                      env={"V17_MAP_OUT": str(OUT / "maps" / f"ref__{rid}__year.pkl")} if rid in MAP_REFS else {}))
    for d in D.extreme_points():                                           # 0.2
        J.append(dict(name=f"new__{d['run_id']}__light", kind="light", verb="light", scen=_scen(d["run_id"]), design=str(design_file(d["run_id"])), win="year",
                      soc=None, heavy=True, env={}))
    for rid in A2_POINTS:                                                  # 0.2 for A2: another connection power, light build like the extremes
        J.append(dict(name=f"new__{rid}__light", kind="light", verb="light", scen=_scen(rid), design=str(design_file(rid)), win="year", soc=None, heavy=True, env={}))
    for base, fl in FEEDER_PAIRS:                                          # 0.6, block window (cheap, row diff is independent of the horizon)
        for tag, rid in (("base", base), ("fl", fl)):
            hub = "hub" in rid
            J.append(dict(name=f"feeder_{tag}__{rid}__block", kind="block", verb="child", scen=_scen(rid), design=str(design_file(rid)), win="block_dec",
                          soc=(SB_SOC if hub else None), heavy=False, env={"V17_MAP_OUT": str(OUT / "maps" / f"feeder_{tag}__{rid}__block.pkl")}))
    rid = YEAR_FEEDER[1]                                                   # 0.6, year level for B2
    J.append(dict(name=f"feeder_fl__{rid}__year", kind="year", verb="child", scen=_scen(rid), design=str(design_file(rid)), win="year", soc=None, heavy=True,
                  env={"V17_MAP_OUT": str(OUT / "maps" / f"feeder_fl__{rid}__year.pkl")}))
    for rid in ("SB-HK2-WP0-T146-hub", "SB-HK2-WP0-T585-hub", "SB-HK2-WP0-T585-hub-100MW"):               # 0.3 (+ constant of the objective with another connection power), objective terms of the storage (block window, build only)
        J.append(dict(name=f"obj__{rid}__block", kind="obj", verb="obj", scen=_scen(rid), design=str(design_file(rid)), win="block_dec", soc=SB_SOC, heavy=False, env={}))
    return J


def run_job(j: dict, ids: list[int] | None, min_free_gb: float) -> str:
    import psutil
    res = OUT / f"{j['name']}.json"
    if res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "ok":
        return "reused"
    if j["heavy"]:
        while True:
            with P.START_LOCK:
                if time.time() - P.LAST_HEAVY[0] > 90 and psutil.virtual_memory().available / 2**30 >= min_free_gb:
                    P.LAST_HEAVY[0] = time.time()
                    break
            time.sleep(15)
    res.unlink(missing_ok=True)
    env = P.env_of(j, OUT)
    env.update(j.get("env") or {})
    (OUT / "maps").mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{j['name']}.out", "w", encoding="utf-8") as fh:
        p = subprocess.Popen([sys.executable, str(OBJ_CHILD if j["verb"] == "obj" else CHILD), j["verb"], str(res), j["scen"]], cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)
        if ids:
            M.pin_group(p.pid, ids)
        p.wait()
    return "ok" if res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "ok" else "error"


def build(kind: str, workers: int, group: int, min_free_gb: float, only: str | None, cpu_offset: int = 0) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    J = [j for j in jobs() if (kind == "all" or j["kind"] == kind) and (not only or re.search(only, j["name"]))]
    J.sort(key=lambda j: ({"block": 0, "obj": 0, "light": 1, "year": 2}[j["kind"]], j["name"]))     # cheap answers first
    gids = M.cpu_set_ids(group)
    print(f"[{time.strftime('%F %T')}] v17 Teil 0 builds: {len(J)} ({kind}), {workers} workers, CPU group {group} ({len(gids)} CPUs)", flush=True)
    free: "queue.Queue[int]" = queue.Queue()
    for c in gids[cpu_offset:cpu_offset + workers]:
        free.put(c)
    lock, done = threading.Lock(), {}

    def task(j):
        cid = free.get()
        t = time.time()
        try:
            r = run_job(j, [cid], min_free_gb)
        finally:
            free.put(cid)
        with lock:
            done[j["name"]] = r
            print(f"[{time.strftime('%T')}] {len(done)}/{len(J)} {j['name']} {r} {time.time() - t:.0f}s", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(task, J))
    bad = [n for n, r in done.items() if r == "error"]
    print(f"[{time.strftime('%F %T')}] finished, {len(bad)} failed {bad}", flush=True)
    return 1 if bad else 0


# ------------------------------------------------------------------------------------------------ evaluation
STORED_SB = ROOT / "output" / "v15" / "_proof" / "v15"                    # tag code, stored 2026-12-11
STORED_NOW = ROOT / "output" / "v15" / "_proof_minload" / "new"            # state of 2026-12-18 (key 75ce83dc1bdcee2a)
STORED_TAG_MM = ROOT / "output" / "v15" / "_proof_minload" / "old"         # tag p2-v15-mm code, MM


def _load(f: Path):
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def _sha(r):
    return (r["builds"][-1]["sha256"], r["builds"][-1]["lines"]) if r and r.get("status") == "ok" and r.get("builds") else (None, None)


def eval_bitgleich() -> list[dict]:
    rows = []
    for rid in REF_POINTS:
        n = f"design__{rid}__year"
        new = _load(OUT / f"ref__{rid}__year.json")
        sha, lines = _sha(new)
        ref_now, ref_tag = _load(STORED_NOW / f"{n}.json"), _load(STORED_SB / f"{n}.json") if rid.startswith("SB") else _load(STORED_TAG_MM / f"{n}.json")
        s_now, l_now = _sha(ref_now)
        s_tag, l_tag = _sha(ref_tag)
        rows.append(dict(punkt=rid, netz="DHN-A" if rid.startswith("SB") else "DHN-B", sha256_16=(sha or "")[:16], lp_zeilen=lines,
                         gleich_stand_1218=(sha == s_now and lines == l_now) if sha and s_now else None,
                         gleich_tag=(sha == s_tag and lines == l_tag) if sha and s_tag else None,
                         ref_1218_16=(s_now or "")[:16], ref_tag_16=(s_tag or "")[:16]))
    return rows


EXPECT = {  # order v17 0.2 (V [m3], A_tank [kEUR/a])
    ("SB", "HK0", 73.0): (2765, 71.2), ("SB", "HK0", 292.0): (11059, 187.9), ("SB", "HK0", 585.0): (22156, 305.6),
    ("SB", "HK2", 73.0): (1726, 51.2), ("SB", "HK2", 292.0): (6904, 135.1), ("SB", "HK2", 585.0): (13832, 219.8),
    ("SB", "HK2RL35", 292.0): (5626, 117.1), ("SB", "HK2RL35", 585.0): (11271, 190.4),
    ("MM", "HK0", 2.7): (110.6, 7.5), ("MM", "HK0", 5.4): (221.2, 12.2), ("MM", "HK0", 26.8): (1098, 37.3),
    ("MM", "HK2", 2.7): (73.9, 5.6), ("MM", "HK2", 5.4): (147.8, 9.2), ("MM", "HK2", 26.8): (733.7, 28.1)}
ANN = 0.05 * 1.05 ** 30 / (1.05 ** 30 - 1) + 0.005          # ANF(5 %, 30 a) + O&M 0.5 % of the raw CAPEX = 0.07005 (cross-checked against runs_v14.csv: capex + om rows)
R_HD = 1.5
V_MIN = 50.0                                                  # storage_geometry.yaml:140


def eval_extremes() -> list[dict]:
    import math
    rows = []
    for d in D.extreme_points():
        rid = d["run_id"]
        pr = D.parse_rid(rid)
        j = _load(OUT / f"new__{rid}__light.json")
        out = dict(punkt=rid, netz="DHN-A" if pr["net"] == "SB" else "DHN-B", stufe=pr["hk"], E_MWh=d["tes_mwh"], status="fehlt")
        if j and j.get("status") == "ok" and j.get("light"):
            t = next(iter(j["light"][-1]["tes"].values()))
            log = (OUT / f"new__{rid}__light.out").read_text(encoding="utf-8", errors="replace")
            m_dt = re.search(r"delta_T_scenario_k FINAL = .*?= ([\d.]+) K", log)
            m_v = re.search(r"FIXED tank priced degressive: V=(\d+) m3 in N=(\d+) tank\(s\) -> (\d+) EUR \((\d+) EUR/m3", log)
            m_cap = re.search(r"hydraulic connection cap rescaled ([\d.]+) -> ([\d.]+) MW", log)
            m_unit = re.search(r"per-vessel volume cap (\d+) m3", log)
            n = int(m_v.group(2)) if m_v else None
            v_unit = t["V_m3"] / n if n else None
            h = (4 * R_HD ** 2 * v_unit / math.pi) ** (1 / 3) if v_unit else None
            ev, ea = EXPECT[(pr["net"], pr["hk"], d["tes_mwh"])]
            a_tank = t["capex_raw_EUR"] * ANN / 1000
            out.update(status="ok", dT_K=float(m_dt.group(1)) if m_dt else None, V_m3=t["V_m3"], V_soll=ev, V_abw_pct=100 * (t["V_m3"] / ev - 1), N=n, hoehe_m=h,
                       capex_EUR=t["capex_raw_EUR"], eur_je_m3=t["capex_raw_EUR"] / t["V_m3"], A_tank_kEUR=a_tank, A_tank_soll=ea, A_tank_abw_pct=100 * (a_tank / ea - 1),
                       leistungsschranke_MW=t["cap_power_MW"], cap_power_fest=t["cap_power_fixed"], qc_zeile_rhs=(t.get("qc_lim") or {}).get("rhs_max"),
                       qd_zeile_rhs=(t.get("qd_lim") or {}).get("rhs_max"), shared_zeile_rhs=(t.get("shared_port") or {}).get("rhs_max"),
                       zeilen_je_typ=(t.get("qc_lim") or {}).get("n_rows"), p_coupling_vorhanden=t["has_p_coupling"], groessenleiter_vorhanden=t["has_size_sel"],
                       leitungsgrenze_MW=float(m_cap.group(2)) if m_cap else None, einheit_max_m3=int(m_unit.group(1)) if m_unit else None, v_min_m3=V_MIN,
                       sprosse_verworfen=("nein (feste Auslegung, keine Leiter; V >= v_min)" if t["V_m3"] >= V_MIN else "V < v_min"),
                       standverlust_kW=1000 * abs(t.get("soc_row_rhs") or 0.0))
        rows.append(out)
    return rows


def eval_power() -> list[dict]:
    """0.2 for A2: only the power bound (and the annuity of the connection in the constant) may differ from the same size with the uniform connection power."""
    rows = []
    for rid, base in A2_POINTS.items():
        a, b = _load(OUT / f"new__{rid}__light.json"), _load(OUT / f"new__{base}__light.json")
        if not (a and b and a.get("status") == "ok" and b.get("status") == "ok"):
            rows.append(dict(punkt=rid, status="fehlt"))
            continue
        ta, tb = next(iter(a["light"][-1]["tes"].values())), next(iter(b["light"][-1]["tes"].values()))
        log = (OUT / f"new__{rid}__light.out").read_text(encoding="utf-8", errors="replace")
        m_cap = re.search(r"hydraulic connection cap rescaled ([\d.]+) -> ([\d.]+) MW", log)
        same = {k: ta.get(k) == tb.get(k) for k in ("V_m3", "capex_raw_EUR", "soc_row_rhs", "has_p_coupling", "has_size_sel")}
        rows.append(dict(punkt=rid, vergleich=base, status="ok", cap_power_MW=ta["cap_power_MW"], cap_power_vergleich_MW=tb["cap_power_MW"], cap_power_fest=ta["cap_power_fixed"],
                         qc_rhs=(ta.get("qc_lim") or {}).get("rhs_max"), qd_rhs=(ta.get("qd_lim") or {}).get("rhs_max"), shared_rhs=(ta.get("shared_port") or {}).get("rhs_max"),
                         leitungsgrenze_MW=float(m_cap.group(2)) if m_cap else None, gleich=same, nur_leistung_aendert=all(same.values())))
    return rows


def _diff_maps(a: Path, b: Path) -> dict | None:
    if not a.exists() or not b.exists():
        return None
    A, B = pickle.load(open(a, "rb")), pickle.load(open(b, "rb"))
    res = {"rows_base": len(A["rows"]), "rows_fl": len(B["rows"]), "bounds_base": len(A["bounds"]), "bounds_fl": len(B["bounds"]),
           "obj_equal": A["obj"] == B["obj"], "ints_equal": A["ints"] == B["ints"]}
    for sec in ("rows", "bounds"):
        ka, kb = A[sec], B[sec]
        only_a, only_b = sorted(set(ka) - set(kb)), sorted(set(kb) - set(ka))
        chg = sorted(k for k in ka.keys() & kb.keys() if ka[k] != kb[k])
        res[sec] = dict(only_base=len(only_a), only_fl=len(only_b), changed=len(chg), examples_changed=chg[:6], examples_only=(only_a + only_b)[:6],
                        all_changed=chg, all_only=only_a + only_b)
    return res


PIPES = ("gtost_to_ost", "bmhkw_to_ost", "ava_to_ost")


def eval_feeders() -> list[dict]:
    out = []
    pairs = [(f"feeder_base__{b}__block", f"feeder_fl__{f}__block", b, f, "block (744 h)") for b, f in FEEDER_PAIRS]
    pairs.append((f"ref__{YEAR_FEEDER[0]}__year", f"feeder_fl__{YEAR_FEEDER[1]}__year", YEAR_FEEDER[0], YEAR_FEEDER[1], "Jahr (8760 h)"))
    for na, nb, b, f, win in pairs:
        r = _diff_maps(OUT / "maps" / f"{na}.pkl", OUT / "maps" / f"{nb}.pkl")
        if r is None:
            out.append(dict(paar=f"{b} -> {f}", fenster=win, status="fehlt"))
            continue
        labs = r["rows"]["all_changed"] + r["rows"]["all_only"] + r["bounds"]["all_changed"] + r["bounds"]["all_only"]
        other = [k for k in labs if not any(p in k.lower() for p in PIPES)]
        fam = {}
        for k in labs:
            fk = re.sub(r"\(.*", "", re.sub(r"^[a-z]_[a-z]_", "", k))
            fam[fk] = fam.get(fk, 0) + 1
        out.append(dict(paar=f"{b} -> {f}", fenster=win, status="ok", rows_base=r["rows_base"], rows_fl=r["rows_fl"], obj_equal=r["obj_equal"], ints_equal=r["ints_equal"],
                        rows_changed=r["rows"]["changed"], rows_only=r["rows"]["only_base"] + r["rows"]["only_fl"], bounds_changed=r["bounds"]["changed"],
                        bounds_only=r["bounds"]["only_base"] + r["bounds"]["only_fl"], n_other=len(other), other_examples=other[:8],
                        families=dict(sorted(fam.items(), key=lambda kv: -kv[1])[:25])))
    return out


def evaluate() -> None:
    TABLES.mkdir(parents=True, exist_ok=True)
    res = {"bitgleich": eval_bitgleich(), "extreme": eval_extremes(), "leistung": eval_power(), "feeder": eval_feeders()}
    (TABLES / "teil0_rohdaten.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(res, indent=1, ensure_ascii=False, default=str)[:6000])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("designs")
    b = sub.add_parser("build")
    b.add_argument("--kind", choices=["light", "block", "year", "obj", "all"], default="all")
    b.add_argument("--workers", type=int, default=3)
    b.add_argument("--group", type=int, default=1)
    b.add_argument("--min-free-gb", type=float, default=40.0)
    b.add_argument("--only")
    b.add_argument("--cpu-offset", type=int, default=0, help="first CPU of the group used (a second batch uses other CPUs than the first)")
    sub.add_parser("evaluate")
    a = ap.parse_args()
    if a.cmd == "designs":
        for f in D.write():
            print(f.name)
    elif a.cmd == "build":
        sys.exit(build(a.kind, a.workers, a.group, a.min_free_gb, a.only, a.cpu_offset))
    else:
        evaluate()
