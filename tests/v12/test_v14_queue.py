"""v14 Teil B queue and designs (no solver): order of the points, uniform connection power in every storage design, the B5 site rule
(better site of B2: separated intervals decide, overlapping intervals -> lower mid point and the log says so), STOP file."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import scripts.paper_2.v14_designs as vd  # noqa: E402
import scripts.paper_2.v12.v14_queue as vq  # noqa: E402


@pytest.fixture()
def q(tmp_path, monkeypatch):
    monkeypatch.setattr(vq, "DES", tmp_path / "designs")
    monkeypatch.setattr(vq, "OUT", tmp_path / "stufe1")
    vd.write(out=tmp_path / "designs")
    return tmp_path


def test_points_follow_the_order_b1_to_b4(q):
    ids = [p["run_id"] for p in vq.sb_points()]
    assert ids == ["SB-HK0-WP0-T0-none", "SB-HK0-WP8-T0-none", "SB-HK2-WP0-T0-none", "SB-HK2-WP8-T0-none",
                   "SB-HK2-WP8-T146-hub", "SB-HK2-WP8-T146-source", "SB-HK2-WP0-T146-hub",
                   "SB-HK0-WP8-T146-hub", "SB-HK0-WP8-T146-source", "SB-HK0-WP0-T146-hub",
                   "SB-HK2RL40-WP0-T0-none", "SB-HK2RL40-WP8-T0-none", "SB-HK2RL35-WP0-T0-none", "SB-HK2RL35-WP8-T0-none"]
    assert [p["part"] for p in vq.sb_points()] == ["B1"] * 4 + ["B2"] * 3 + ["B3"] * 3 + ["B4"] * 4
    # scenario ids: none -> S0, hub -> S1, source -> S3
    assert {p["run_id"]: p["scenario"] for p in vq.sb_points()}["SB-HK2-WP8-T146-source"] == "SB-S3-HK2"
    assert {p["run_id"]: p["scenario"] for p in vq.sb_points()}["SB-HK0-WP0-T146-hub"] == "SB-S1-HK0"


def test_not_computed_any_more(q):
    ids = {p["run_id"] for p in vq.sb_points()}
    assert not any("RL40-WP8-T146" in i for i in ids)                  # RL40 storage point
    assert not any(i.endswith(("hub-cap25", "hub-cap42")) for i in ids)
    assert "SB-HK0-WP0-T146-source" not in ids and "SB-HK2-WP0-T146-source" not in ids      # WP0 with the store at the source: analytical


def test_every_storage_design_carries_the_uniform_connection_power(tmp_path):
    vd.write(rl35_site="source", mm=True, out=tmp_path)
    for f in tmp_path.glob("*.yaml"):
        d = yaml.safe_load(f.read_text(encoding="utf-8"))
        if d["tes_mwh"] > 0:
            assert d["tes_power_mw"] == (50.0 if f.name.startswith("SB") else 4.8), f.name
        else:
            assert "tes_power_mw" not in d
    assert len(list(tmp_path.glob("MM-*.yaml"))) == 10 and len(list(tmp_path.glob("SB-*.yaml"))) == 15


def _result(q, rid, lb, ub):
    d = vq.OUT / "SB" / rid
    d.mkdir(parents=True, exist_ok=True)
    (d / "weg_ab.json").write_text(json.dumps({"finished": "x", "year_final": {"bound_EUR": lb, "incumbent_EUR": ub, "width_pct": 0.05}}),
                                   encoding="utf-8")


def test_b5_waits_for_b2(q):
    assert vq.b5_point() is None


@pytest.mark.parametrize("hub,src,site,sep", [((100.0, 110.0), (80.0, 90.0), "source", True), ((80.0, 90.0), (100.0, 110.0), "hub", True),
                                              ((100.0, 110.0), (105.0, 120.0), "hub", False), ((105.0, 120.0), (100.0, 110.0), "source", False)])
def test_b5_site_rule(q, hub, src, site, sep):
    _result(q, "SB-HK2-WP8-T146-hub", *hub)
    _result(q, "SB-HK2-WP8-T146-source", *src)
    s, how = vq.better_site_b2()
    assert s == site and (("separated" in how) is sep) and (("OVERLAP" in how) is (not sep))
    p = vq.b5_point()
    assert p["run_id"] == f"SB-HK2RL35-WP8-T146-{site}" and p["part"] == "B5" and p["scenario"] == f"SB-{'S1' if site == 'hub' else 'S3'}-HK2RL35"


def test_release_no_wp_takes_only_wp0_t0(q):
    """Author release 2026-12-06: only the points without heat pump and without store (they do not depend on WRG1Q_MW)."""
    ids = [p["run_id"] for p in vq.released(vq.sb_points(), "no-wp")]
    assert ids == ["SB-HK0-WP0-T0-none", "SB-HK2-WP0-T0-none", "SB-HK2RL40-WP0-T0-none", "SB-HK2RL35-WP0-T0-none"]
    assert not any("WP8" in i or "T146" in i for i in ids)
    assert len(vq.released(vq.sb_points(), "all")) == len(vq.sb_points())
    with pytest.raises(ValueError):
        vq.released(vq.sb_points(), "everything")
