"""v15 (2026-12-17): the +-30 % input variants of Memmingen (stage 7), without a solver.

The variant is selected by ENERGIS_INPUT_ROOT (the loader looks there before the repository), so the Memmingen configuration, the model code and the
model key stay as they are; each variant point has its own run id and work directory and seeds from the WP0-T0 point of the SAME variant."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import scripts.paper_2.v12.v14_queue as q  # noqa: E402
import scripts.paper_2.v14_designs as vd  # noqa: E402


def test_eight_designs_with_variant_run_ids_and_base_content(tmp_path):
    files = vd.write_mm_sens(tmp_path)
    assert len(files) == 8
    ids = sorted(f.stem for f in files)
    assert ids == sorted(f"MM-{hk}-WP0-T{t}-{s}-{v}" for v in ("plus30", "minus30") for hk in ("HK0", "HK2") for t, s in ((0, "none"), (14, "hub")))
    base = {d["run_id"]: d for d in vd.points(None, True)}
    for f in files:
        d = yaml.safe_load(f.read_text(encoding="utf-8"))
        var = d["run_id"].rsplit("-", 1)[1]               # the design file allows no extra key (scenario_runner checks it): the variant is in the run id
        assert var in vd.SENS_VARIANTS and "input_variant" not in d
        b = dict(base[d["run_id"][: -len(var) - 1]])
        for k in ("run_id", "note"):
            d.pop(k), b.pop(k)
        assert d == b                                   # same capacities, store, site, connection power as the base point


def test_staging_copies_the_variant_files_byte_for_byte_and_replaces_a_wrong_file(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    for v in vd.SENS_VARIANTS:
        (src / f"Import_Data_Memmingen_v15_{v}.csv").write_bytes(f"Datum,x\n{v}\n".encode())
    root = tmp_path / "root"
    h = vd.stage_sens_inputs(root, src)
    for v in vd.SENS_VARIANTS:
        dst = root / v / vd.MM_INPUT_REL
        assert hashlib.sha256(dst.read_bytes()).hexdigest() == h[v]
    (root / "plus30" / vd.MM_INPUT_REL).write_bytes(b"stale")
    assert vd.stage_sens_inputs(root, src) == h
    assert (root / "plus30" / vd.MM_INPUT_REL).read_bytes() == b"Datum,x\nplus30\n"


def test_variant_point_has_own_id_work_dir_env_and_seed_of_its_variant(tmp_path, monkeypatch):
    monkeypatch.setattr(q, "OUT", tmp_path)
    p0 = q.mm_point("HK2", 0, 0, "none", "plus30")
    p1 = q.mm_point("HK2", 0, 14, "hub", "plus30")
    assert p0["run_id"] == "MM-HK2-WP0-T0-none-plus30" and p1["run_id"] == "MM-HK2-WP0-T14-hub-plus30"
    assert p1["env"] == {"ENERGIS_INPUT_ROOT": str(vd.SENS_ROOT / "plus30")} and p1["variant"] == "plus30"
    assert p1["work"].replace("\\", "/").endswith("MM/MM-HK2-WP0-T14-hub-plus30")
    assert q.mm_prereq(p0) is None and q.mm_prereq(p1) == "MM-HK2-WP0-T0-none-plus30"
    base = q.mm_point("HK2", 0, 14, "hub")
    assert "env" not in base and q.mm_prereq(base) == "MM-HK2-WP0-T0-none"
    # the seed is the full solution of the WP0-T0 point of the same variant, never of the base point or the other variant
    for rid in ("MM-HK2-WP0-T0-none", "MM-HK2-WP0-T0-none-minus30"):
        d = tmp_path / "MM" / rid / "year" / rid
        d.mkdir(parents=True)
        (d / "full_solution_dump.json").write_text("{}")
    assert q.mm_seed(p1) is None                        # the plus30 seed does not exist yet
    d = tmp_path / "MM" / "MM-HK2-WP0-T0-none-plus30" / "year" / "MM-HK2-WP0-T0-none-plus30"
    d.mkdir(parents=True)
    (d / "full_solution_dump.json").write_text("{}")
    assert "MM-HK2-WP0-T0-none-plus30" in str(q.mm_seed(p1)) and q.mm_seed(p0) is None
    assert "plus30" not in str(q.mm_seed(q.mm_point("HK2", 0, 14, "hub", "minus30")))


def test_run_mm_passes_the_input_root_to_the_driver_and_the_start_check(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(q, "ROOT", tmp_path)
    monkeypatch.setattr(q, "OUT", tmp_path / "out")
    monkeypatch.setattr(q, "runs_log", lambda: None)

    class R:
        returncode = 0

    def fake_run(cmd, **kw):
        seen["cmd"], seen["env"] = cmd, kw.get("env")
        return R()

    monkeypatch.setattr(q.subprocess, "run", fake_run)
    p = dict(q.mm_point("HK0", 0, 0, "none", "minus30"), work="out/MM/MM-HK0-WP0-T0-none-minus30")
    q.run_mm(p, "0-15")
    assert seen["env"]["ENERGIS_INPUT_ROOT"] == str(vd.SENS_ROOT / "minus30")
    assert "mm_wega.py" in " ".join(map(str, seen["cmd"])) and "--seed" not in seen["cmd"]       # the WP0-T0 point has no seed
    # the start check builds the point with the same input root
    seen.clear()

    class B:
        stdout, stderr, returncode = "[BUILD-ONLY] stop after model build", "", 0

    def fake_build(cmd, **kw):
        seen["env"] = kw["env"]
        return B()

    monkeypatch.setattr(q.subprocess, "run", fake_build)
    monkeypatch.setattr(q, "PRECHECK_DIR", tmp_path / "pre")
    p["design_exists"] = True
    assert q.build_check(p, {p["scenario"]}) is None
    assert seen["env"]["ENERGIS_INPUT_ROOT"] == str(vd.SENS_ROOT / "minus30")


def test_stage7_queue_lists_eight_points_seeds_before_hubs(tmp_path, monkeypatch):
    monkeypatch.setattr(vd, "SENS_ROOT", tmp_path / "sens")
    monkeypatch.setattr(q, "DES", tmp_path / "des")
    monkeypatch.setattr(vd, "DES", tmp_path / "des")
    monkeypatch.setattr(vd, "stage_sens_inputs", lambda *a, **k: {"plus30": "0" * 64, "minus30": "1" * 64})
    pts, p100 = q.released_stage7()
    assert p100 is None and len(pts) == 8
    ids = [x["run_id"] for x in pts]
    assert ids[:4] == ["MM-HK2-WP0-T0-none-plus30", "MM-HK0-WP0-T0-none-plus30", "MM-HK2-WP0-T14-hub-plus30", "MM-HK0-WP0-T14-hub-plus30"]
    assert all(x["design_exists"] for x in pts) and len(set(ids)) == 8
    for x in pts:                                       # a hub point is never listed before its seed
        pre = q.mm_prereq(x)
        assert pre is None or ids.index(pre) < ids.index(x["run_id"])


def test_watcher_knows_the_stage7_log():
    import scripts.paper_2.v12.v14_watch as w
    assert w.QUEUES["stufe7_queue.log"] == "--release stage7"
