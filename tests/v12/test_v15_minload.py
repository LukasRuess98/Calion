"""v15 (2026-12-18): sensitivities 'gas boiler minimum load 0 % / 25 %' of Memmingen. The design key gasboiler_min_load is additive: without it nothing changes."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
import scripts.paper_2.scenario_runner as sr  # noqa: E402
import scripts.paper_2.v14_designs as vd  # noqa: E402
import scripts.paper_2.v12.v14_queue as q  # noqa: E402

MM_CFG = yaml.safe_load((ROOT / "configs" / "paper_2" / "Memmingen_P2_base.yaml").read_text(encoding="utf-8"))
DESIGN = {"run_id": "T", "hp_mw": 0.0, "ek_mw": 0.0, "tes_mwh": 14.0, "tes_site": "hub", "tes_power_mw": 4.8}


def _load(tmp_path, monkeypatch, **kw):
    f = tmp_path / "d.yaml"
    f.write_text(yaml.safe_dump(dict(DESIGN, **kw)), encoding="utf-8")
    monkeypatch.setenv("CALION_FIXED_DESIGN", str(f))
    return sr._load_fixed_design()


def test_key_is_known_validated_and_optional(tmp_path, monkeypatch):
    assert "gasboiler_min_load" not in _load(tmp_path, monkeypatch)                      # existing designs: key absent, nothing added
    assert _load(tmp_path, monkeypatch, gasboiler_min_load=0)["gasboiler_min_load"] == 0.0
    assert _load(tmp_path, monkeypatch, gasboiler_min_load="0.25")["gasboiler_min_load"] == 0.25
    for bad in (-0.1, 1.5, "abc"):
        with pytest.raises(ValueError, match="gasboiler_min_load"):
            _load(tmp_path, monkeypatch, gasboiler_min_load=bad)


NONE = {"run_id": "T", "hp_mw": 0.0, "ek_mw": 0.0, "tes_mwh": 0.0, "tes_site": "none"}      # no store: the connection-power bound (scaled at run time) is not involved


def _apply(cfg, design, network="memmingen"):
    sr._apply_fixed_design(cfg, {"network": network, "tes_node": None}, design, "T")
    return cfg


def test_without_the_key_the_configuration_is_changed_exactly_as_before_and_with_it_only_the_boiler_min_load():
    base = _apply(copy.deepcopy(MM_CFG), dict(NONE))
    sens = _apply(copy.deepcopy(MM_CFG), dict(NONE, gasboiler_min_load=0.0))
    assert base["assets"]["gasboiler_main"]["min_load"] == 0.1 and sens["assets"]["gasboiler_main"]["min_load"] == 0.0
    sens["assets"]["gasboiler_main"]["min_load"] = 0.1
    assert sens == base                                                                     # nothing else differs
    for k in ("biomass_main", "chp_main"):
        assert base["assets"][k]["min_load"] == MM_CFG["assets"][k]["min_load"]


def test_the_key_is_refused_where_there_is_no_gas_boiler():
    cfg = copy.deepcopy(MM_CFG)
    del cfg["assets"]["gasboiler_main"]
    with pytest.raises(ValueError, match="no gas boiler"):
        _apply(cfg, dict(NONE, gasboiler_min_load=0.0))


def test_the_four_designs_equal_the_base_designs_plus_the_key():
    pts = {d["run_id"]: d for d in vd.mm_minload_points()}
    assert sorted(pts) == sorted(f"MM-{hk}-WP0-T{t}-{s}-minlast0" for hk in ("HK0", "HK2") for t, s in ((0, "none"), (14, "hub")))
    base = {d["run_id"]: d for d in vd.points(None, True)}
    for rid, d in pts.items():
        b = base[rid[: -len("-minlast0")]]
        assert d["gasboiler_min_load"] == 0.0
        assert {k: v for k, v in d.items() if k not in ("run_id", "note", "gasboiler_min_load")} == {k: v for k, v in b.items() if k not in ("run_id", "note")}
        assert set(d) - {"gasboiler_min_load"} <= sr._FIXED_DESIGN_KEYS and "gasboiler_min_load" in sr._FIXED_DESIGN_KEYS


def test_stage8_points_seed_order_and_no_input_variant_env():
    pts, p100 = q.released_stage8()
    assert p100 is None
    assert [p["run_id"] for p in pts] == ["MM-HK2-WP0-T0-none-minlast0", "MM-HK0-WP0-T0-none-minlast0",
                                         "MM-HK2-WP0-T14-hub-minlast0", "MM-HK0-WP0-T14-hub-minlast0"]
    assert all("env" not in p and p["variant"] == "minlast0" and p["part"] == "C5" for p in pts)
    assert q.mm_prereq(pts[2]) == "MM-HK2-WP0-T0-none-minlast0" and q.mm_prereq(pts[0]) is None
    assert q.mm_seed(pts[2]) is None or q.mm_seed(pts[2]).parts[-2] == "MM-HK2-WP0-T0-none-minlast0"      # .../<rid>/year/<rid>/full_solution_dump.json


def test_watcher_knows_the_stage8_log():
    import scripts.paper_2.v12.v14_watch as w
    assert w.QUEUES["stufe8_queue.log"] == "--release stage8"


def test_the_25_percent_designs_equal_the_base_designs_plus_the_key():
    pts = {d["run_id"]: d for d in vd.mm_minload_points("minlast25")}
    assert sorted(pts) == sorted(f"MM-{hk}-WP0-T{t}-{s}-minlast25" for hk in ("HK0", "HK2") for t, s in ((0, "none"), (14, "hub")))
    base = {d["run_id"]: d for d in vd.points(None, True)}
    for rid, d in pts.items():
        b = base[rid[: -len("-minlast25")]]
        assert d["gasboiler_min_load"] == 0.25 and "25 %" in d["note"]
        assert {k: v for k, v in d.items() if k not in ("run_id", "note", "gasboiler_min_load")} == {k: v for k, v in b.items() if k not in ("run_id", "note")}
    assert {d["gasboiler_min_load"] for d in vd.mm_minload_points()} == {0.0}              # the default variant is still the 0 % one


def test_stage9_points_seed_order_part_and_no_env():
    pts, p100 = q.released_stage9()
    assert p100 is None
    assert [p["run_id"] for p in pts] == ["MM-HK2-WP0-T0-none-minlast25", "MM-HK0-WP0-T0-none-minlast25",
                                         "MM-HK2-WP0-T14-hub-minlast25", "MM-HK0-WP0-T14-hub-minlast25"]
    assert all("env" not in p and p["variant"] == "minlast25" and p["part"] == "C6" for p in pts)
    assert q.mm_prereq(pts[2]) == "MM-HK2-WP0-T0-none-minlast25" and q.mm_prereq(pts[0]) is None
    assert q.mm_seed(pts[2]) is None or q.mm_seed(pts[2]).parts[-2] == "MM-HK2-WP0-T0-none-minlast25"
    for p in pts:                                                  # the written design files carry the key and exist for the start check
        d = yaml.safe_load((ROOT / p["design"]).read_text(encoding="utf-8"))
        assert d["gasboiler_min_load"] == 0.25 and d["run_id"] == p["run_id"]


def test_watcher_knows_the_stage9_log():
    import scripts.paper_2.v12.v14_watch as w
    assert w.QUEUES["stufe9_queue.log"] == "--release stage9"
