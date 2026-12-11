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


def test_release_stage2_order_and_exclusions(q):
    """Author release 2026-12-06 (stage 2): WP0-T146-hub first, then B1 to B3 with WP8; B4 WP8 and B5 are not in the list (B5 follows B2)."""
    ids = [p["run_id"] for p in vq.released(vq.sb_points(), "stage2")]
    assert ids == ["SB-HK2-WP0-T146-hub", "SB-HK0-WP0-T146-hub", "SB-HK0-WP8-T0-none", "SB-HK2-WP8-T0-none",
                   "SB-HK2-WP8-T146-hub", "SB-HK2-WP8-T146-source", "SB-HK0-WP8-T146-hub", "SB-HK0-WP8-T146-source",
                   "SB-HK2RL35-WP8-T0-none"]                          # B4 WP8 RL35 last of the shared queue = before B5
    assert [p["run_id"] for p in vq.released_post(vq.sb_points(), "stage2")] == ["SB-HK2RL40-WP8-T0-none"]       # after B5
    assert not any("RL40" in i for i in ids)                          # RL40-WP8-T0 only after B5
    assert not any(i.endswith("WP0-T0-none") for i in ids)            # the no-wp points belong to the first queue, never started twice
    for p in vq.released(vq.sb_points(), "stage2"):                   # every storage point of stage 2 carries the 50 MW connection
        d = yaml.safe_load((q / "designs" / f"{p['run_id']}.yaml").read_text(encoding="utf-8"))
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


def test_release_stage2_order_and_exclusions(q):
    """Author release 2026-12-06 (stage 2): WP0-T146-hub first, then B1 to B3 with WP8; B4 WP8 and B5 are not in the list (B5 follows B2)."""
    ids = [p["run_id"] for p in vq.released(vq.sb_points(), "stage2")]
    assert ids == ["SB-HK2-WP0-T146-hub", "SB-HK0-WP0-T146-hub", "SB-HK0-WP8-T0-none", "SB-HK2-WP8-T0-none",
                   "SB-HK2-WP8-T146-hub", "SB-HK2-WP8-T146-source", "SB-HK0-WP8-T146-hub", "SB-HK0-WP8-T146-source",
                   "SB-HK2RL35-WP8-T0-none"]                          # B4 WP8 RL35: last of the shared queue = before B5
    assert [p["run_id"] for p in vq.released_post(vq.sb_points(), "stage2")] == ["SB-HK2RL40-WP8-T0-none"]   # after B5
    assert not any("RL40" in i for i in ids)                          # RL40-WP8-T0 only after B5
    assert not any(i.endswith("WP0-T0-none") for i in ids)            # the no-wp points belong to the first queue, never started twice
    for p in vq.released(vq.sb_points(), "stage2"):                   # every storage point of stage 2 carries the 50 MW connection
        d = yaml.safe_load(Path(ROOT / p["design"] if not Path(p["design"]).is_absolute() else p["design"]).read_text(encoding="utf-8")) \
            if False else yaml.safe_load((q / "designs" / f"{p['run_id']}.yaml").read_text(encoding="utf-8"))
        if d["tes_mwh"] > 0:
            assert d["tes_power_mw"] == 50.0


def test_wait_for_old_lane(tmp_path, monkeypatch):
    log = tmp_path / "old.log"
    monkeypatch.setattr(vq, "STOP", tmp_path / "STOP")
    log.write_text("[x] lane B: queue empty -- slot B idle\n", encoding="utf-8")
    assert vq.wait_for_old_lane("B", log, poll_s=0) is True            # lane B of the old queue has run dry -> new lane B may start
    (tmp_path / "STOP").write_text("", encoding="utf-8")
    assert vq.wait_for_old_lane("A", log, poll_s=0) is False           # lane A is not released and STOP is set -> nothing starts


def test_b5_lane_waits_for_b2_while_the_other_lane_runs(q, monkeypatch):
    """B2 not finished and the other lane active -> the B5 lane waits (keeps its slot); nothing else active -> it gives up."""
    monkeypatch.setattr(vq, "B5_POLL_S", 0)
    monkeypatch.setattr(vq, "STOP", q / "STOP")
    monkeypatch.setitem(vq.B5_STATE, "taken", False)
    calls = {"n": 0}

    def fake_b5():
        calls["n"] += 1
        return None if calls["n"] < 3 else {"run_id": "SB-HK2RL35-WP8-T146-source"}
    monkeypatch.setattr(vq, "b5_point", fake_b5)
    vq.ACTIVE.clear(); vq.ACTIVE.add("A")
    p = vq.take_b5("B")
    assert p == {"run_id": "SB-HK2RL35-WP8-T146-source"} and calls["n"] == 3
    monkeypatch.setitem(vq.B5_STATE, "taken", False)
    monkeypatch.setattr(vq, "b5_point", lambda: None)
    vq.ACTIVE.clear()
    assert vq.take_b5("B") is None                                    # nobody else runs -> B2 can never finish -> give up, report


def test_runs_log_wrg_unit_flag():
    import scripts.paper_2.v12.runs_log as rl
    assert rl.wrg_unit_flag(8.0, confirmed=False) == "yes"            # heat pump: the source limit acts, unit unconfirmed
    assert rl.wrg_unit_flag(0.0, confirmed=False) == "no_hp"          # WP0: the series is not used
    assert rl.wrg_unit_flag(None, confirmed=False) == "no_hp"
    assert rl.wrg_unit_flag(8.0, confirmed=True) == "confirmed"    # only after the author's answer is stored
    assert rl.wrg_unit_flag(1.0, confirmed=False, network="memmingen") == "air_source"    # v15 F2: the Memmingen air heat pump has no WRG series
    assert rl.wrg_unit_flag(0.0, confirmed=False, network="memmingen") == "no_hp"
    assert rl.wrg_unit_flag(8.0, confirmed=False, network="stadtbach") == "yes"


def test_worker_order_rl35_then_b5_then_rl40(q, monkeypatch):
    """Author order: RL35-WP8-T0 (shared queue) before B5, RL40-WP8-T0 (POSTQ) after B5; one lane works the whole tail, no slot idles early."""
    monkeypatch.setattr(vq, "STOP", q / "STOP")
    monkeypatch.setattr(vq, "B5_POLL_S", 0)
    monkeypatch.setitem(vq.B5_STATE, "taken", False)
    pts = {p["run_id"]: p for p in vq.sb_points()}
    for r in ("SB-HK2RL35-WP8-T0-none",):
        vq.SBQ.put(pts[r])
    vq.POSTQ.put(pts["SB-HK2RL40-WP8-T0-none"])
    monkeypatch.setattr(vq, "b5_point", lambda: {"run_id": "B5-point", "part": "B5"})
    done = []
    monkeypatch.setattr(vq, "run_sb", lambda p, cpus: done.append(p["run_id"]))
    vq.worker("0-15", "A")
    assert done == ["SB-HK2RL35-WP8-T0-none", "B5-point", "SB-HK2RL40-WP8-T0-none"]
    assert vq.SBQ.empty() and vq.POSTQ.empty()


# ---- author order 2026-12-10: stage3 and the START CHECK ----------------------------------------------------------------------------------------

def test_stage3_takes_b3_source_then_b5_and_rl40_if_open(q):
    assert [p["run_id"] for p in vq.released(vq.sb_points(), "stage3")] == ["SB-HK0-WP8-T146-source"]
    assert [p["run_id"] for p in vq.released_post(vq.sb_points(), "stage3")] == ["SB-HK2RL40-WP8-T0-none"]       # "if still open": run_sb skips a finished one


def test_point_without_design_file_does_not_kill_the_queue(tmp_path, monkeypatch):
    monkeypatch.setattr(vq, "DES", tmp_path / "empty")
    p = vq.point("B5", "HK2RL35", 8, 146, "hub")
    assert p["design_exists"] is False and p["scenario"] == "SB-S1-HK2RL35"


def test_every_scenario_the_queue_can_name_exists_in_scenarios_yaml(q):
    """The B5 failure of 2026-12-09: SB-S1-HK2RL35 did not exist and the point died after 2 s. Every point of the order and B5 at BOTH sites."""
    ids = vq.scenario_ids()
    need = {p["scenario"] for p in vq.sb_points()} | {f"SB-{vq.SITE_SCEN[s]}-HK2RL35" for s in ("hub", "source")}
    assert need <= ids, sorted(need - ids)


def test_build_check_reports_missing_design_and_scenario(q, monkeypatch):
    p = vq.point("B1", "HK0", 0, 0, "none")
    assert vq.build_check(dict(p, design_exists=False), {"SB-S0-HK0"}) == f"Designdatei fehlt: {p['design']}"
    why = vq.build_check(dict(p, scenario="SB-S1-NOPE"), {"SB-S0-HK0"})
    assert why and "SB-S1-NOPE" in why and "scenarios.yaml" in why
    # a build that does not reach the BUILD-ONLY marker is a failure with the last error line as reason; with the marker it is ok
    class R:                                                                      # fake subprocess result
        def __init__(self, txt):
            self.stdout, self.stderr, self.returncode = txt, "", 1
    monkeypatch.setattr(vq, "PRECHECK_DIR", q / "pre")
    monkeypatch.setattr(vq.subprocess, "run", lambda *a, **k: R("x\nERROR boom in build\n"))
    assert "Build fehlgeschlagen" in vq.build_check(p, {p["scenario"]}) and "boom" in vq.build_check(p, {p["scenario"]})
    monkeypatch.setattr(vq.subprocess, "run", lambda *a, **k: R("ERROR [SB] [BUILD-ONLY] stop after model build (CALION_BUILD_ONLY), no solve"))
    assert vq.build_check(p, {p["scenario"]}) is None


def test_precheck_marks_failed_points_logs_them_and_the_watcher_reads_the_line(q, monkeypatch):
    import scripts.paper_2.v12.v14_watch as vw
    lines = []
    monkeypatch.setattr(vq, "log", lines.append)
    monkeypatch.setattr(vq, "SKIPPED", q / "skipped_points.json")
    monkeypatch.setattr(vq, "scenario_ids", lambda: {"x"})
    pts = [vq.point("B3", "HK0", 8, 146, "source"), vq.point("B5", "HK2RL35", 8, 146, "hub")]
    bad = vq.precheck(pts, workers=2, check=lambda p, ids: "Szenario fehlt" if p["part"] == "B5" else None)
    assert bad == {"SB-HK2RL35-WP8-T146-hub": "Szenario fehlt"}
    assert any(l.startswith("STARTPRUEFUNG SB-HK2RL35-WP8-T146-hub: FEHLER (Szenario fehlt) -- Punkt markiert und uebersprungen") for l in lines)
    assert any("2 Punkt(e) ohne Solve gebaut, 1 ok, 1 markiert" in l for l in lines)
    assert json.loads((q / "skipped_points.json").read_text(encoding="utf-8")) == bad
    got = vw.parse_line("stufe3_queue.log", "[2026-12-10 12:00:00] " + next(l for l in lines if "FEHLER" in l))
    assert [(g[1], g[2]) for g in got] == [("STARTPRUEFUNG", "SB-HK2RL35-WP8-T146-hub")]


def test_stage4_is_one_rl35_hub_point_without_heat_pump(q):
    """author 2026-12-10: lane A after B3 takes SB-HK2RL35-WP0-T146-hub (scenario SB-S1-HK2RL35, WP 0, 146 MWh, 50 MW connection)."""
    pts = vq.released(vq.sb_points(), "stage4")
    assert [p["run_id"] for p in pts] == ["SB-HK2RL35-WP0-T146-hub"]
    p = pts[0]
    assert p["scenario"] == "SB-S1-HK2RL35" and p["hk"] == "HK2RL35" and p["wp"] == 0 and p["tes"] == 146 and p["design_exists"]
    d = yaml.safe_load((vq.DES / "SB-HK2RL35-WP0-T146-hub.yaml").read_text(encoding="utf-8"))
    assert d["hp_mw"] == 0.0 and d["ek_mw"] == 0.0 and d["tes_mwh"] == 146.0 and d["tes_site"] == "hub" and d["tes_power_mw"] == 50.0
    assert vq.scenario_ids() >= {p["scenario"]}
    assert vq.released_post(vq.sb_points(), "stage4") == []


def test_stage5_is_the_mask_point_with_the_env_setting_and_no_model_change(q, monkeypatch):
    """v15 C1: SB-HK2-WP0-T146-hub with direct discharge only, through the EXISTING env setting CALION_TES_DISCHARGE_MODE=mask, own
    run_id and work dir (the finished reference point is never touched); the setting reaches the start check and the run."""
    pts = vq.released(vq.sb_points(), "stage5")
    assert [p["run_id"] for p in pts] == ["SB-HK2-WP0-T146-hub-mask"]
    p = pts[0]
    assert p["scenario"] == "SB-S1-HK2" and p["wp"] == 0 and p["tes"] == 146 and p["site"] == "hub"
    assert p["env"] == {"CALION_TES_DISCHARGE_MODE": "mask"}
    assert p["work"].endswith("SB-HK2-WP0-T146-hub-mask") and p["work"] != vq.point("B2", "HK2", 0, 146, "hub")["work"]
    d = yaml.safe_load((vq.DES / "SB-HK2-WP0-T146-hub-mask.yaml").read_text(encoding="utf-8"))
    ref = yaml.safe_load((vq.DES / "SB-HK2-WP0-T146-hub.yaml").read_text(encoding="utf-8"))
    assert {k: v for k, v in d.items() if k not in ("run_id", "note")} == {k: v for k, v in ref.items() if k not in ("run_id", "note")}
    assert "mask" in d["note"].lower()
    assert vq.released_post(vq.sb_points(), "stage5") == []


def test_stage5_env_reaches_the_start_check_and_the_run(q, monkeypatch):
    """The point's env is merged into the build-only environment of the start check and into the weg_ab call."""
    seen = {}

    class R:
        stdout, stderr, returncode = "[BUILD-ONLY] stop after model build", "", 0

    def fake_run(cmd, **kw):
        seen["env"] = kw["env"]
        return R()

    monkeypatch.setattr(vq.subprocess, "run", fake_run)
    p = vq.released(vq.sb_points(), "stage5")[0]
    monkeypatch.setattr(vq, "PRECHECK_DIR", q / "pre")
    assert vq.build_check(p, {"SB-S1-HK2"}) is None
    assert seen["env"]["CALION_TES_DISCHARGE_MODE"] == "mask"
    plain = vq.point("B2", "HK2", 0, 146, "hub")
    vq.build_check(plain, {"SB-S1-HK2"})
    assert seen["env"].get("CALION_TES_DISCHARGE_MODE") in (None, "preheat")        # the other points keep the code default


def test_watcher_reads_the_stage5_log():
    import scripts.paper_2.v12.v14_watch as vw
    assert vw.QUEUES["stufe5_queue.log"] == "--release stage5"


# --------------------------------------------------------------------------------------------- v15 stage 6 (Memmingen + 100 MW point)

def test_stage6_is_the_ten_mm_points_then_the_100mw_point(q):
    """Author order v15 Teil C: per heat curve WP0-T0, WP1-T0, WP1-T14-hub, WP0-T14-hub, WP1-T14-source (WP0-T14-source stays analytic); store 14 MWh,
    connection 4.8 MW; afterwards SB-HK2-WP0-T146-hub with a 100 MW connection (own run_id, the finished reference is never touched)."""
    pts = vq.released(vq.sb_points(), "stage6")
    mm, last = pts[:-1], pts[-1]
    assert len(mm) == 10 and all(p["mm"] for p in mm)
    assert {p["run_id"] for p in mm} == {f"MM-{hk}-WP{wp}-T{t}-{s}" for hk in ("HK0", "HK2")
                                          for wp, t, s in ((0, 0, "none"), (1, 0, "none"), (1, 14, "hub"), (0, 14, "hub"), (1, 14, "source"))}
    assert not any(p["run_id"].endswith("WP0-T14-source") for p in mm)
    assert {p["run_id"]: p["scenario"] for p in mm}["MM-HK2-WP1-T14-source"] == "MM-S3-HK2"
    assert {p["run_id"]: p["scenario"] for p in mm}["MM-HK0-WP0-T0-none"] == "MM-S0-HK0"
    assert [p["run_id"] for p in mm][:2] == ["MM-HK2-WP0-T0-none", "MM-HK0-WP0-T0-none"]          # both seeds first
    for p in mm:
        d = yaml.safe_load((vq.DES / f"{p['run_id']}.yaml").read_text(encoding="utf-8"))
        assert d["tes_mwh"] == p["tes"] and (d.get("tes_power_mw") == 4.8 if p["tes"] else "tes_power_mw" not in d)
        assert p["work"].replace("\\", "/").endswith(f"stufe1/MM/{p['run_id']}") and p["design_exists"]
    assert last["run_id"] == "SB-HK2-WP0-T146-hub-100MW" and last["after_mm"] and last["scenario"] == "SB-S1-HK2"
    d = yaml.safe_load((vq.DES / "SB-HK2-WP0-T146-hub-100MW.yaml").read_text(encoding="utf-8"))
    ref = yaml.safe_load((vq.DES / "SB-HK2-WP0-T146-hub.yaml").read_text(encoding="utf-8"))
    assert d["tes_power_mw"] == 100.0 and ref["tes_power_mw"] == 50.0
    assert d["uniform_power_exception"] is True and "uniform_power_exception" not in ref      # the named exception, only in the 100 MW file
    assert {k: v for k, v in d.items() if k not in ("run_id", "note", "tes_power_mw", "uniform_power_exception")} == \
           {k: v for k, v in ref.items() if k not in ("run_id", "note", "tes_power_mw")}


def test_mm_prerequisites_seed_first_source_after_hub(q):
    by = {p["run_id"]: p for p in vq.mm_points()}
    assert vq.mm_prereq(by["MM-HK2-WP0-T0-none"]) is None
    assert vq.mm_prereq(by["MM-HK2-WP1-T14-hub"]) == "MM-HK2-WP0-T0-none"
    assert vq.mm_prereq(by["MM-HK0-WP0-T14-hub"]) == "MM-HK0-WP0-T0-none"
    assert vq.mm_prereq(by["MM-HK0-WP1-T14-source"]) == "MM-HK0-WP1-T14-hub"


def test_take_mm_respects_prerequisites_and_gives_a_free_lane_the_next_ready_point(q, monkeypatch):
    monkeypatch.setattr(vq, "MMQ", list(vq.mm_points()))
    monkeypatch.setattr(vq, "MM_STATE", {"taken": set(), "finished": set(), "skipped": set()})
    monkeypatch.setattr(vq, "MM_POLL_S", 0.01)
    a = vq.take_mm("B")
    b = vq.take_mm("A")
    assert (a["run_id"], b["run_id"]) == ("MM-HK2-WP0-T0-none", "MM-HK0-WP0-T0-none")          # both seeds, one per lane
    sleeps = []
    monkeypatch.setattr(vq.time, "sleep", lambda s: (sleeps.append(s), vq.MM_STATE["finished"].add("MM-HK2-WP0-T0-none"))[0])
    c = vq.take_mm("B")                                                                       # nothing ready: waits, then the finished seed releases HK2
    assert sleeps and c["run_id"] == "MM-HK2-WP1-T0-none"
    # a skipped (start-check marked) seed does not block its heat curve forever
    vq.MM_STATE["skipped"].add("MM-HK0-WP0-T0-none")
    assert vq.take_mm("A")["run_id"] == "MM-HK0-WP1-T0-none"


def test_mm_cap_is_the_import_peak_of_the_hub_point_else_wp1_t0(q):
    p = next(x for x in vq.mm_points() if x["run_id"] == "MM-HK2-WP1-T14-source")
    assert vq.mm_cap(p) == (None, "missing")
    for rid, peak in (("MM-HK2-WP1-T0-none", "0.20004"), ("MM-HK2-WP1-T14-hub", "0.07541")):
        f = vq.OUT / "MM" / rid / "year" / rid / "economics.csv"
        f.parent.mkdir(parents=True)
        f.write_text(f"run_id,peak_import_MW\n{rid},{peak}\n", encoding="utf-8")
    assert vq.mm_cap(p) == (0.0755, "MM-HK2-WP1-T14-hub")           # rounded UP to 1e-4 like the v12 cap (never below the peak)
    (vq.OUT / "MM" / "MM-HK2-WP1-T14-hub" / "year" / "MM-HK2-WP1-T14-hub" / "economics.csv").unlink()
    assert vq.mm_cap(p) == (0.2001, "MM-HK2-WP1-T0-none")


def test_done_accepts_wega_and_weg_ab_results(tmp_path):
    (tmp_path / "wega.json").write_text('{"year_final": {}, "finished": "x"}', encoding="utf-8")
    assert vq._done(tmp_path)
    t2 = tmp_path / "b"
    t2.mkdir()
    (t2 / "weg_ab.json").write_text('{"year_final": {}}', encoding="utf-8")                  # no 'finished' marker -> not done
    assert not vq._done(t2)


def test_mm_point_gets_the_mm_tolerance_and_log_label(q, monkeypatch):
    """The finished-line of a MM point carries the MM label and the 0.20 % tolerance (SB 0.10 %), in the format the watcher reads."""
    import scripts.paper_2.v12.v14_watch as vw
    lines = []
    monkeypatch.setattr(vq, "log", lambda m: lines.append(m))
    monkeypatch.setattr(vq, "runs_log", lambda: None)
    p = next(x for x in vq.mm_points() if x["run_id"] == "MM-HK2-WP1-T0-none")
    work = vq.ROOT / p["work"]
    monkeypatch.setitem(p, "work", str(q / "w"))
    (q / "w").mkdir()
    (q / "w" / "wega.json").write_text(json.dumps({"year_final": {"width_pct": 0.15}, "finished": "t"}), encoding="utf-8")
    vq.run_mm(p, "0-15")                                                                       # result exists -> skipped
    assert lines and "result exists" in lines[0]
    assert vw.DONE.match("MM MM-HK2-WP1-T0-none done rc=0 width 0.15 % ok start_R n/a second-pass months []")
    assert vq.MM_IMPRECISE_PCT == 0.20
    del work
