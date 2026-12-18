"""Paper 2 scenario runner.

Iterates over all 20 scenarios from configs/paper_2/scenarios.yaml and:
1. Loads the base YAML config for the relevant network
2. Computes T_VL(t) from the heat curve stage parameters
3. Precomputes COP(t) from T_VL(t) + T_source(t) (waste heat priority)
4. Applies per-scenario overrides (TES node, investable flags)
5. Solves the MILP via run_workflow()
6. Extracts artefacts and saves to output/paper2_runs/{scenario_id}/

Follows the same pattern as scripts/paper/run_paper_full.py phase 1.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import yaml

# Project root
_ROOT = Path(__file__).resolve().parents[2]
# Unlike its siblings (run_paper2_full.py, enumerate_endog_siting.py), this
# module used to skip this insert, which only worked when Python's own
# script-mode sys.path[0] (this file's directory) happened to make `calion`
# importable some other way (e.g. an editable install). On a clean clone,
# `python scripts/paper_2/scenario_runner.py` fails with
# `ModuleNotFoundError: No module named 'calion'`; `python -m
# scripts.paper_2.scenario_runner` masked it by adding the repo root via cwd.
# This makes direct script invocation work too, matching the siblings.
sys.path.insert(0, str(_ROOT))

logger = logging.getLogger(__name__)

# CALION_OUT_BASE lets a campaign write to a FRESH dir (e.g. paper2_runs_v3) without
# clobbering the current-but-stale results; honoured at import so ProcessPoolExecutor
# spawn-workers (which re-import this module) inherit the same base. 2026-09-07.
#
# v11 B2 (2026-11-06, docs agent_reports/v11, v10-M1): CALION_OUT_BASE alone was opt-in
# and easy to forget -- every run that didn't set it landed in the SAME output/paper2_runs/
# regardless of which task/campaign produced it, so a throwaway build-test under a real
# scenario_id silently destroyed that scenario_id's real result (lost: output/paper2_runs/
# SB-S1-HK0's v7-vintage dispatch, 2026-10-23). CALION_RUN_TAG gives every campaign its own
# output/<tag>/ namespace without requiring the full CALION_OUT_BASE path each time; the
# collision guard below (not this path choice alone) is what actually prevents the v10-M1
# failure mode, so an operator who forgets to set a tag still can't silently overwrite.
OUT_BASE = (
    Path(os.environ["CALION_OUT_BASE"]) if os.environ.get("CALION_OUT_BASE")
    else _ROOT / "output" / os.environ["CALION_RUN_TAG"] if os.environ.get("CALION_RUN_TAG")
    else _ROOT / "output" / "paper2_runs"
)
# v12 (2026-11-06): Gurobi logs, SolFiles checkpoints and scenario_runner.log used to go to the SHARED
# OUT_BASE.parent/"logs" for every campaign, so a tagged re-run of an existing scenario_id (e.g. v12 C0
# SB-S0-HK0-PIN0) overwrote the earlier campaign's log and checkpoints. A tagged campaign now keeps its own.
LOG_DIR = (OUT_BASE / "_logs") if os.environ.get("CALION_RUN_TAG") else (OUT_BASE.parent / "logs")

# Disk-safe Gurobi defaults (2026-09-04): the host volume is essentially full, so a
# B&B run that spills MIP node data to disk crashes with "No space left on device".
# NodefileStart keeps the node tree in RAM up to this many GB before it would spill;
# for the paper's per-network models (≤ a few hundred k vars) the tree stays well
# under this, so they never touch disk. Large solves that exceed it still need real
# free disk — freeing space remains the proper fix for the full campaign.
# 2026-10-26 (ported from Loc_TES_Study_P2 commit 3ba8aeb, peer coordination for the
# shared 50% RAM cap during C2): CALION_NODEFILE_START (GB) overrides the in-RAM node-tree
# budget, CALION_NODEFILE_DIR picks the spill directory if given (else Gurobi's default).
_DISK_SAFE_SOLVER_OPTS = {"NodefileStart": float(os.environ.get("CALION_NODEFILE_START", 16.0))}
if os.environ.get("CALION_NODEFILE_DIR"):
    _DISK_SAFE_SOLVER_OPTS["NodefileDir"] = os.environ["CALION_NODEFILE_DIR"]

SCENARIOS_YAML = _ROOT / "configs" / "paper_2" / "scenarios.yaml"
STORAGE_GEOMETRY_YAML = _ROOT / "configs" / "paper_2" / "storage_geometry.yaml"

_STORAGE_GEOM_CACHE: dict | None = None


def _read_storage_geometry_yaml() -> dict:
    global _STORAGE_GEOM_CACHE
    if _STORAGE_GEOM_CACHE is None:
        try:
            _STORAGE_GEOM_CACHE = (yaml.safe_load(
                open(STORAGE_GEOMETRY_YAML, encoding="utf-8")) or {}).get("storage_geometry", {})
        except FileNotFoundError:
            _STORAGE_GEOM_CACHE = {}
    return _STORAGE_GEOM_CACHE


def _resolve_tes_technology(scen: dict | None = None) -> str:
    """Tank technology of a scenario (2026-09-21, v3.2): 'atmospheric' is the STANDARD (set in
    storage_geometry.yaml: tes_technology). Precedence: scenario key `tes_technology` >
    legacy env CALION_ATMOSPHERIC_TES (0/false -> pressurized, else atmospheric; A/B only) > yaml default."""
    import os
    t = (scen or {}).get("tes_technology")
    if t:
        return str(t).strip().lower()
    e = os.environ.get("CALION_ATMOSPHERIC_TES")
    if e is not None and e.strip() != "":
        return "pressurized" if e.strip().lower() in ("0", "false", "no", "off") else "atmospheric"
    return str(_read_storage_geometry_yaml().get("tes_technology", "atmospheric")).strip().lower()


def _load_storage_geometry(cfg: dict | None = None, technology: str | None = None) -> dict:
    """Atmospheric TES geometry/cost params from configs/paper_2/storage_geometry.yaml.

    STANDARD since 2026-09-21 (was opt-in via env). Returns {} only for technology='pressurized'
    (legacy base-config tank, Study G / A-B), so frozen legacy runs stay reproducible on purpose.
    """
    tech = technology or _resolve_tes_technology(None)
    if tech == "pressurized":
        return {}
    return _read_storage_geometry_yaml()


def load_scenarios_config() -> dict:
    with open(SCENARIOS_YAML, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _deep_merge(base: dict, override: dict) -> dict:
    """Recursively merge override into base (override wins on conflicts)."""
    result = dict(base)
    for k, v in override.items():
        if k in result and isinstance(result[k], dict) and isinstance(v, dict):
            result[k] = _deep_merge(result[k], v)
        else:
            result[k] = v
    return result


def _load_yaml(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


class _IndentedDumper(yaml.Dumper):
    """Dump sequences indented under their parent key.

    PyYAML's default style puts '-' at the same indent as the key:
        consumers:
        - column: X
    simple_yaml (CALION's parser) requires the '-' to be indented:
        consumers:
          - column: X
    Setting indentless=False in increase_indent() achieves this.
    """
    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow=flow, indentless=False)


def _dump_yaml_tmp(cfg: dict) -> Path:
    """Write config to a temp file in simple_yaml-compatible format."""
    import tempfile
    tmp = tempfile.NamedTemporaryFile(suffix=".yaml", delete=False, mode="w", encoding="utf-8")
    yaml.dump(cfg, tmp, Dumper=_IndentedDumper, allow_unicode=True,
              default_flow_style=False, indent=2)
    tmp.flush()
    return Path(tmp.name)


def _load_outdoor_temps(table, cfg: dict) -> np.ndarray | None:
    """Extract outdoor temperature column from the timeseries table."""
    # Try common column names
    for col_name in ["T_Aussentemperatur_C", "T_außen_C", "t_aus", "T_außen", "outdoor_temp_C"]:
        if hasattr(table, "columns") and col_name in table.columns:
            return np.array([float(table[col_name][i]) for i in range(len(table))])
        if isinstance(table, dict) and col_name in table:
            return np.array([float(v) for v in table[col_name]])
    logger.warning("No outdoor temperature column found; heating curve uses fixed T_VL")
    return None


_SB_MEASURED_TEMP_CACHE: tuple[np.ndarray, np.ndarray] | None = None


def _load_measured_sb_temperatures(table=None) -> tuple[np.ndarray, np.ndarray] | None:
    """v9 E1: real 2025 hourly HKW supply/return measurement (Stadtbach), gap-filled.

    Source: HKW_Temp_VL.xlsx / HKW_Temp_RL.xlsx (data/Stadtbach/11_Messwerte_Acron/HKW/),
    pre-processed into configs/paper_2/calibration/sb_hkw_temp_vl_rl_2025_hourly.csv
    (2 NaN hours in each raw series filled: VL via the v8-A2b-calibrated heating curve,
    RL via the annual mean -- see docs/paper_2/agent_reports/v9/REPORT_v9.md A1/A4).
    Cached at module level since this is read identically for every SB-HK0 scenario.
    """
    global _SB_MEASURED_TEMP_CACHE
    if _SB_MEASURED_TEMP_CACHE is not None:
        return _slice_measured_to_table(_SB_MEASURED_TEMP_CACHE, table)
    csv_path = _ROOT / "configs" / "paper_2" / "calibration" / "sb_hkw_temp_vl_rl_2025_hourly.csv"
    if not csv_path.exists():
        logger.warning("v9 E1: measured-temperature cache not found at %s", csv_path)
        return None
    import csv as _csv_mod
    vl, rl, ts = [], [], []
    with open(csv_path, encoding="utf-8") as f:
        for row in _csv_mod.DictReader(f):
            vl.append(float(row["T_VL_measured_C"]))
            rl.append(float(row["T_RL_measured_C"]))
            ts.append(str(row["timestamp"])[:19])
    _SB_MEASURED_TEMP_CACHE = (np.array(vl), np.array(rl), ts)
    return _slice_measured_to_table(_SB_MEASURED_TEMP_CACHE, table)


def _slice_measured_to_table(cache, table):
    """v12 B9 (2026-11-09): return (VL, RL) aligned to the table's timestamps (full year: unchanged). A sliced
    horizon (CALION_HORIZON_*) used to drop the measurement because of the length mismatch and fall back to the
    heating curve -- a decomposition block then ran different network physics than the full-year model."""
    vl, rl, ts = cache
    if table is None or not hasattr(table, "index") or len(table.index) == len(vl):
        return vl, rl
    pos = {t: i for i, t in enumerate(ts)}
    try:
        idx = [pos[str(t)[:19]] for t in table.index]
    except KeyError as exc:
        logger.warning("v9 E1 / v12 B9: table timestamp %s not in the measured series -- no slice", exc)
        return vl, rl
    return vl[idx], rl[idx]


def _load_hp_source_temps(cfg: dict, table) -> np.ndarray | None:
    """Fallback source-temperature series from the first HP's WRG column."""
    for a in cfg.get("assets", {}).values():
        if a.get("type") == "heat_pump":
            col = a.get("wrg_source_column")
            if col and hasattr(table, "columns") and col in table.columns:
                return np.array([float(table[col][i]) for i in range(len(table))])
    return None


def _load_waste_heat(cfg: dict, table) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Load waste heat time series (Q_AW, T_AW, T_amb) from config or data table.

    Returns (Q_AW_ts, T_AW_ts, T_amb_ts) or None if no waste heat configured.
    """
    wh_cfg = cfg.get("waste_heat", {})
    if not wh_cfg:
        return None

    q_col = wh_cfg.get("Q_AW_max_column")
    t_aw_col = wh_cfg.get("T_AW_column")
    t_amb_col = wh_cfg.get("T_amb_column")

    def _col(name):
        if name and hasattr(table, "columns") and name in table.columns:
            return np.array([float(table[name][i]) for i in range(len(table))])
        if name and isinstance(table, dict) and name in table:
            return np.array([float(v) for v in table[name]])
        return None

    Q_AW = _col(q_col)
    T_AW = _col(t_aw_col)
    T_amb = _col(t_amb_col)

    if Q_AW is None:
        return None

    n = len(Q_AW)
    if T_AW is None:
        T_AW = np.full(n, 30.0)  # Default 30°C waste heat temp
        logger.warning("No T_AW column found; using default 30°C waste heat temperature")
    if T_amb is None:
        T_amb = np.full(n, 10.0)  # Default 10°C ambient
        logger.warning("No T_amb column found; using default 10°C ambient temperature")

    return Q_AW, T_AW, T_amb


_FIXED_DESIGN_KEYS = {"run_id", "hp_mw", "ek_mw", "tes_mwh", "tes_power_mw", "tes_site", "note", "uniform_power_exception", "gasboiler_min_load"}
_TES_SITE_OF_NODE = {None: "none", "S1": "hub", "S3": "source"}


def _load_fixed_design() -> dict | None:
    """v12 B5: CALION_FIXED_DESIGN=<yaml> -> design dict (validated), or None if unset."""
    path = os.environ.get("CALION_FIXED_DESIGN")
    if not path:
        return None
    d = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    unknown = set(d) - _FIXED_DESIGN_KEYS
    if unknown:
        raise ValueError(f"CALION_FIXED_DESIGN {path}: unknown key(s) {sorted(unknown)}")
    for k in ("run_id", "hp_mw", "ek_mw", "tes_mwh", "tes_site"):
        if k not in d:
            raise ValueError(f"CALION_FIXED_DESIGN {path}: missing required key '{k}'")
    if d["tes_site"] not in ("hub", "source", "none"):
        raise ValueError(f"CALION_FIXED_DESIGN {path}: tes_site must be hub|source|none, got {d['tes_site']!r}")
    for k in ("hp_mw", "ek_mw", "tes_mwh"):
        d[k] = float(d[k])
        if d[k] < 0:
            raise ValueError(f"CALION_FIXED_DESIGN {path}: {k} must be >= 0")
    if (d["tes_mwh"] > 0) != (d["tes_site"] != "none"):
        raise ValueError(f"CALION_FIXED_DESIGN {path}: tes_mwh={d['tes_mwh']} inconsistent with tes_site={d['tes_site']}")
    if "uniform_power_exception" in d:
        # v15 C3 (author 2026-12-11): explicit, named exception to the uniform connection power (v14 A5) for ONE point, the 100 MW run
        if d["uniform_power_exception"] is not True or d.get("tes_power_mw") is None:
            raise ValueError(f"CALION_FIXED_DESIGN {path}: uniform_power_exception must be true and needs tes_power_mw")
    if "gasboiler_min_load" in d:
        # v15 (author 2026-12-18): sensitivity, minimum load of the Memmingen gas boiler (fraction of its capacity; the configuration has 0.1). Only a design
        # file that carries the key changes anything; every existing design is built exactly as before (bit-identity proof: docs/paper_2/agent_reports/v15).
        try:
            d["gasboiler_min_load"] = float(d["gasboiler_min_load"])
        except (TypeError, ValueError):
            raise ValueError(f"CALION_FIXED_DESIGN {path}: gasboiler_min_load must be a number in [0, 1]") from None
        if not 0.0 <= d["gasboiler_min_load"] <= 1.0:
            raise ValueError(f"CALION_FIXED_DESIGN {path}: gasboiler_min_load must be in [0, 1], got {d['gasboiler_min_load']}")
    if d["tes_site"] == "source" and d["hp_mw"] <= 0:
        # Author decision 2026-11-09 (v12): TES at the source node charges ONLY via the HP hot channel (S3);
        # without an HP it can never charge -> its value is structurally 0, the point is reported, not solved.
        raise ValueError(f"CALION_FIXED_DESIGN {path}: TES at the source with hp_mw=0 cannot charge (S3 hot "
                         f"charging only) -- structurally zero value, do not solve this point")
    d["_path"] = str(path)
    return d


def _fixed_tes_power_mw(asset_key: str, a: dict, design: dict, scen_id: str) -> float:
    """v13.1 A2.4 / v13.2 A2: TES connection power [MW] of a FIXED design.

    Source of the value: the design file (`tes_power_mw`). Without it the default is the SAME physical bound the
    investable runs use at the design stage -- min(power_to_energy_ratio x E, power_max_mw of the asset) -- NOT
    ratio x E alone (that gave 146 MW for the 146 MWh Stadtbach store under HK0).

    `power_max_mw` is the dT-SCALED mass-flow limit of the connection line (author decision 1 of the v13.2 order):
    the line cross-section limits the mass flow, not the heat, so P_max = 51.8 MW x dT_TES / 15 K (storage_geometry.yaml
    per_asset.tes_sb.power_max_mw is the 15 K value). run_single_scenario applies that rescale to the asset config
    (v9 E2, "hydraulic connection cap rescaled") BEFORE this function is called, so the asset's own `power_max_mw` is
    read here (SB-HK0 94.86 MW at dT 27.47 K, SB-HK2 151.95 MW at 44 K); with it absent (stand-alone use) the yaml value
    is scaled by the asset's `delta_T_scenario_k` here. A requested value above the bound is refused (ValueError), so
    a fixed design can never charge/discharge more than the line allows. Pure function (no solver);
    tests/v12/test_v13_1_fixed_power.py, tests/v12/test_v13_2_fixed_tank_price.py.
    """
    e = float(design["tes_mwh"])
    ratio = float(a.get("power_to_energy_ratio", 0.25))
    limits = {f"power_to_energy_ratio x tes_mwh ({ratio:g} x {e:g})": ratio * e}
    # v14 A5 (2026-12-06): ONE connection power for every storage point of a network (hub and source site alike): SB 50 MW, MM 4.8 MW
    # (the same C-rate, 50/146 x 14 = 4.79 MWh/h; storage_geometry.yaml per_asset.<tes>.uniform_power_mw). The uniform value IS the
    # decision, so the E/P bound (ratio x E, 3.5 MW for the 14 MWh store of MM) is not applied to it; the line limit still is.
    # A design file may repeat the value, never deviate from it (the used peak is priced afterwards, variant ii).
    uni = a.get("uniform_power_mw")
    if uni is not None:
        u = float(uni)
        req = design.get("tes_power_mw")
        if req is not None and abs(float(req) - u) > 1e-9:
            if design.get("uniform_power_exception") is not True:
                raise ValueError(f"[{scen_id}] fixed design tes_power_mw={req!r}: the connection power of every storage point of this "
                                 f"network is the uniform {u:g} MW (v14 A5, uniform_power_mw), no other value")
            # v15 C3 (author 2026-12-11, "100 MW connection, value of the 50 MW limit"): the design NAMES the exception
            # (`uniform_power_exception: true`); the requested value replaces the uniform one, the E/P bound stays out (as for the uniform
            # value), the physical line limit below still applies. Only the 100 MW design file carries the flag.
            u = float(req)
            uni = u
        limits = {}
        design = {k: v for k, v in design.items() if k != "tes_power_mw"}
    pm = a.get("power_max_mw")
    src = "asset power_max_mw (connection line, dT-scaled by run_single_scenario v9 E2)"
    if not pm:
        pm = ((_read_storage_geometry_yaml().get("per_asset") or {}).get(asset_key) or {}).get("power_max_mw")
        src = f"storage_geometry.yaml per_asset.{asset_key}.power_max_mw (connection line, 15 K value)"
        if pm and a.get("delta_T_scenario_k"):
            pm = float(pm) * float(a["delta_T_scenario_k"]) / 15.0
            src = f"{src} x dT {float(a['delta_T_scenario_k']):g}/15"
    if pm:
        limits[src] = float(pm)
    if uni is not None:
        if not limits:
            return round(float(uni), 4)
        what, bound = min(limits.items(), key=lambda kv: kv[1])
        if float(uni) > bound + 1e-9:
            raise ValueError(f"[{scen_id}] uniform connection power {float(uni):g} MW exceeds the physical bound {bound:g} MW [{what}]")
        return round(float(uni), 4)
    what, bound = min(limits.items(), key=lambda kv: kv[1])
    req = design.get("tes_power_mw")
    if req is None:
        return round(bound, 4)
    p = float(req)
    if not p > 0.0:
        raise ValueError(f"[{scen_id}] fixed design tes_power_mw={req!r} must be > 0 for tes_mwh={e:g}")
    if p > bound + 1e-9:
        raise ValueError(f"[{scen_id}] fixed design tes_power_mw={p:g} MW exceeds the physical bound {bound:g} MW "
                         f"[{what}]")
    return round(p, 4)


def _apply_fixed_design(cfg: dict, scen: dict, design: dict, scen_id: str) -> None:
    """v12 B5: fix every design decision (HP MW, EK MW, TES energy/power, TES site) -> operation-only MILP.

    The TES site is taken from the BASE scenario's tes_node (S1 hub, S3 source + hot charging, none = S0)
    and must match design['tes_site']. CAPEX of the fixed sizes is still charged (capex_charged=True), so
    the objective is the full TAC of that design; size 0 removes the asset (no CAPEX, no Vars beyond fixed 0).
    """
    site = _TES_SITE_OF_NODE.get(scen.get("tes_node"), "unsupported")
    if site != design["tes_site"]:
        raise ValueError(f"[{scen_id}] v12 B5: design tes_site={design['tes_site']} but base scenario tes_node="
                         f"{scen.get('tes_node')} (= {site}); use S0 for none, S1 for hub, S3 for source")
    assets = cfg.get("assets", {})
    network = scen.get("network", "memmingen")
    hp_keys = [k for k, a in assets.items() if a.get("type") == "heat_pump"]
    ek_keys = [k for k in (["ek_sb"] if network == "stadtbach" else ["eboiler_main"]) if k in assets]
    tes_keys = [k for k, a in assets.items() if a.get("type") == "geometric_storage"]
    for keys, mw, label in ((hp_keys, design["hp_mw"], "HP"), (ek_keys, design["ek_mw"], "EK")):
        for k in keys:
            inv = assets[k].setdefault("investment", {})
            inv["enabled"] = False
            inv["capacity_max_mw"] = mw
            assets[k]["capacity_mw"] = mw
            inv["capex_charged"] = mw > 0
            logger.info("[%s] B5 FIXED DESIGN: %s %s = %.3f MW (capex_charged=%s)", scen_id, label, k, mw, mw > 0)
    if "gasboiler_min_load" in design:                       # v15 sensitivity (2026-12-18); absent key = nothing is touched
        gb = assets.get("gasboiler_main")
        if gb is None or gb.get("type") != "thermal_generator":
            raise ValueError(f"[{scen_id}] design key gasboiler_min_load: this network has no gas boiler 'gasboiler_main' (Memmingen only)")
        logger.info("[%s] SENSITIVITY: gasboiler_main min_load %.3f -> %.3f (design key gasboiler_min_load)", scen_id, float(gb.get("min_load", 0.0)),
                    design["gasboiler_min_load"])
        gb["min_load"] = design["gasboiler_min_load"]
    for k in tes_keys:
        a = assets[k]
        if design["tes_mwh"] <= 0:
            a["V_min_m3"] = 0.0
            a["V_max_m3"] = 0.0
            logger.info("[%s] B5 FIXED DESIGN: TES %s off", scen_id, k)
            continue
        a["investable"] = False
        a["energy_mwh_fixed"] = design["tes_mwh"]
        a["power_mw_fixed"] = _fixed_tes_power_mw(k, a, design, scen_id)     # v13.1 A2.4 (was ratio x E = 146 MW)
        a["capex_charged"] = True
        logger.info("[%s] B5 FIXED DESIGN: TES %s = %.2f MWh / %.3f MW at %s (%s), capex_charged=True",
                    scen_id, k, design["tes_mwh"], a["power_mw_fixed"], scen.get("tes_node"), design["tes_site"])


def run_single_scenario(
    scen: dict,
    scen_cfg: dict,
    *,
    dry_run: bool = False,
    force_rerun: bool = False,
    extra_solver_options: dict | None = None,
) -> dict:
    """Run a single Paper 2 MILP scenario and extract results.

    Args:
        scen: Scenario dict from scenarios.yaml (id, network, heat_curve_stage, etc.)
        scen_cfg: Full scenarios config (heat_curve_stages, tes_nodes, etc.)
        dry_run: If True, skip solver and return stub result.
        force_rerun: If True, re-run even if output already exists.

    Returns:
        Result dict with keys: id, status, solve_s, obj_eur, outdir.
    """
    # v12 B5: fixed design -> own run id (output dir) derived from the design file, never the base id
    _fixed_design = _load_fixed_design()
    if _fixed_design is not None:
        scen = dict(scen)
        scen["base_id"] = scen["id"]
        scen["id"] = str(_fixed_design["run_id"])
        logger.info("[%s] B5 FIXED DESIGN from %s on base scenario %s", scen["id"], _fixed_design["_path"],
                    scen["base_id"])
    scen_id = scen["id"]
    outdir = OUT_BASE / scen_id

    # Skip if already done (restart safety)
    if (outdir / "meta.json").exists() and not force_rerun:
        logger.info("[SKIP] %s — already complete (meta.json exists)", scen_id)
        return {"id": scen_id, "status": "skipped", "outdir": str(outdir)}

    # v11 B2 (2026-11-06, docs agent_reports/v11, v10-M1): force_rerun on an occupied
    # output dir used to silently overwrite it -- the exact mechanism that destroyed
    # SB-S1-HK0's real v7 result under a 2026-10-23 build-test. A genuine re-run within
    # the same campaign must pick a new CALION_RUN_TAG (or move the old dir aside by
    # hand); this function never does it implicitly.
    if (outdir / "meta.json").exists() and force_rerun:
        raise RuntimeError(
            f"[{scen_id}] v11 B2: force_rerun=True but {outdir} already holds a completed "
            f"run (meta.json exists) -- refusing to overwrite it (v10-M1 failure mode). "
            f"Set CALION_RUN_TAG to a new campaign tag (or CALION_OUT_BASE to a fresh path) "
            f"before re-running this scenario_id, or move/rename the existing {outdir} "
            f"yourself first if you are certain it should be replaced in place."
        )

    # Feature-gated scenarios (hot charging, endogenous siting) are defined in
    # the matrix but skipped until the corresponding model feature lands.
    if scen.get("requires_feature"):
        feats = scen["requires_feature"]
        feats = feats if isinstance(feats, list) else [feats]
        logger.warning("[SKIP] %s — requires unimplemented feature(s): %s",
                       scen_id, ", ".join(feats))
        return {"id": scen_id, "status": "skipped_pending_feature",
                "features": feats, "outdir": str(outdir)}

    logger.info("=" * 60)
    logger.info("Starting scenario: %s", scen_id)
    logger.info("  Network: %s | HK: %s | TES: %s",
                scen["network"], scen["heat_curve_stage"], scen.get("tes_node"))

    # 1. Load base YAML config
    cfg_path = _ROOT / scen["config"]
    if not cfg_path.exists():
        if "SB" in scen_id:
            logger.warning("[SKIP] %s — Stadtbach config not yet available: %s", scen_id, cfg_path)
            return {"id": scen_id, "status": "skipped_no_config", "outdir": str(outdir)}
        raise FileNotFoundError(f"Config not found: {cfg_path}")

    cfg = _load_yaml(cfg_path)

    # 1b. j13_to_j15 uninsulated SENSITIVITY (supplement, opt-in via env).
    # Base config carries the corrected DN200 U (0.28/0.30). Setting
    # CALION_J13_UNINSULATED=1 restores the original 1.31/1.40 literals for a
    # single documented sensitivity run (Memmingen only). See §4b / config comment.
    import os as _os_j13  # module-level os is shadowed by a later in-function import
    if _os_j13.environ.get("CALION_J13_UNINSULATED") and "memmingen" in str(scen.get("network", "")).lower():
        _p = cfg.get("network", {}).get("pipes", {}).get("j13_to_j15")
        if _p is not None:
            _p["u_value_supply_w_per_m_k"] = 1.31
            _p["u_value_return_w_per_m_k"] = 1.40
            logger.info("[SENSITIVITY] j13_to_j15 U restored to 1.31/1.40 (CALION_J13_UNINSULATED=1)")

    # 2. Apply per-scenario overrides from scenarios.yaml
    if scen.get("overrides"):
        cfg = _deep_merge(cfg, scen["overrides"])

    # 3. Apply TES node location (move tes asset to the scenario node)
    if scen.get("tes_node") and not scen.get("baseline"):
        _apply_tes_location(cfg, scen, scen_cfg)

    # v9 E5 (2026-10-23, docs agent_reports/v9): topology fix for SB. Previously
    # hkw_to_man was one-way (j_hkw -> j_man only, no bidirectional flag) AND
    # ek_sb was moved to j_man alongside hp_sb (same hp_assets list) -- v8 A1
    # found j_man is a dead-end node (only consumer: MAN_MW, no other pipes),
    # so BOTH the WP and EK there could structurally only ever serve the local
    # MAN load, never feed back into the wider network. Fix: (a) make
    # hkw_to_man bidirectional so MAN-site waste heat/excess CAN flow back
    # toward j_hkw; (b) stop moving ek_sb to j_man -- it stays at its base-
    # config location (j_hkw) per this task's E5, only hp_sb still moves.
    # CALION_LEGACY_TOPOLOGY=1 restores the old one-way pipe + hp_sb+ek_sb-at-
    # j_man behavior for comparison/reproducibility.
    import os as _os_e5
    if scen.get("network", "memmingen") == "stadtbach" and not _os_e5.environ.get("CALION_LEGACY_TOPOLOGY"):
        _hkw_to_man = cfg.get("network", {}).get("pipes", {}).get("hkw_to_man")
        if _hkw_to_man is not None and not _hkw_to_man.get("bidirectional"):
            _hkw_to_man["bidirectional"] = True
            logger.info("[%s] v9 E5: hkw_to_man set bidirectional (was one-way j_hkw->j_man)",
                        scen_id)
        _sb_hp_assets = scen_cfg.get("hp_assets", {}).get("stadtbach")
        if isinstance(_sb_hp_assets, list) and "ek_sb" in _sb_hp_assets:
            scen_cfg = dict(scen_cfg)
            scen_cfg["hp_assets"] = dict(scen_cfg["hp_assets"])
            scen_cfg["hp_assets"]["stadtbach"] = [a for a in _sb_hp_assets if a != "ek_sb"]
            logger.info("[%s] v9 E5: ek_sb excluded from hp_assets relocation -- stays at its "
                        "base-config node (j_hkw), only hp_sb moves to the scenario hp_node",
                        scen_id)

    # 3b. Apply HP/EK node location (spec §3.3: HP/EK fixed at the waste-heat
    # node — SB "J4", MM j_12). Mapped via scenarios.yaml hp_nodes/hp_assets.
    if scen.get("hp_node"):
        _apply_hp_location(cfg, scen, scen_cfg)

    # v10 B2 (2026-10-29, docs agent_reports/v10): the TES-at-waste-heat-node
    # "S2" scenario family (SB-S2-*/MM-S2-*, TES co-located with the HP at
    # j_man/j_12) charges from the generic node heat balance -- A2 found this
    # mixes network inflow (often < t_store_max_c, see A2) with the HP's own
    # output under E2's new store_max-based delta_T, which ASSUMES the charge
    # reaches close to t_store_max_c. That assumption only actually holds for
    # "S3" (hot_charging: true), which closes a dedicated HP->TES pipe at the
    # HP's own (lower-COP, higher-temperature) hot channel instead. So S2 is
    # physically inconsistent under v9 E2 and is dropped; S3 is the only
    # supported TES-at-waste-heat-node variant going forward.
    # CALION_LEGACY_S2_CHARGING=1 restores the old (E2-inconsistent) S2 run
    # for comparison/reproducibility.
    import os as _os_b2
    if (scen.get("tes_node") == "S2" and not scen.get("baseline")
            and not scen.get("hot_charging")
            and not _os_b2.environ.get("CALION_LEGACY_S2_CHARGING")):
        raise ValueError(
            f"[{scen_id}] v10 B2: TES-at-waste-heat-node scenario 'S2' (tes_node=S2, "
            f"generic node-bus charging) is physically inconsistent under v9 E2 "
            f"(delta_T assumes ~t_store_max_c charging, A2 shows network inflow is "
            f"often colder) and is no longer a supported run. Use the matching 'S3' "
            f"scenario (hot_charging: true, dedicated HP->TES channel) instead, or "
            f"set CALION_LEGACY_S2_CHARGING=1 to force this run anyway for comparison."
        )

    # 4. Apply DSM consumers (if any configured)
    _apply_dsm(cfg, scen, scen_cfg)

    # 4b. Endogenous siting (F3): MILP chooses TES (and HP/EK) node freely.
    # Assets stay attached where the base config lists them; the assembler
    # splits their heat flows across candidate nodes gated by site binaries.
    if scen.get("endogenous"):
        _network = scen["network"]
        _cands = scen_cfg.get("endogenous_candidates", {}).get(_network, [])
        if not _cands:
            logger.warning(
                "[%s] endogenous scenario but no endogenous_candidates for %s "
                "in scenarios.yaml — flows stay at base-config nodes",
                scen_id, _network,
            )
        else:
            cfg["endogenous_siting"] = {
                "candidates": list(_cands),
                "hp_group": list(scen_cfg.get("hp_assets", {}).get(_network, [])),
                "tes_group": ["tes_main" if _network == "memmingen" else "tes_sb"],
                "colocate": bool(scen.get("colocate", False)),
            }
            logger.info(
                "[%s] ENDOGENOUS SITING: candidates=%s, colocate=%s",
                scen_id, _cands, bool(scen.get("colocate", False)),
            )

    # 4c. Node roles, decided ONCE after every asset has been placed (order-independent),
    # plus a hard guard: a node hosting a heat generator must be producer/mixed.
    _finalize_node_roles(cfg, scen_id)

    if dry_run:
        logger.info("[DRY-RUN] Would solve %s", scen_id)
        return {"id": scen_id, "status": "dry_run", "outdir": str(outdir)}

    # Short-horizon override (env) — MUST be BEFORE the table load and all timeseries
    # precompute (COP, T_VL, spatial offsets, discharge_mask), or those stay at full-year
    # length and mismatch the sliced solve. Used for the min_load A/B (a summer AND a
    # winter month, since min_load binds in low-load hours) — 2026-09-05.
    import os as _os_hz
    _hs0, _he0 = _os_hz.environ.get("CALION_HORIZON_START"), _os_hz.environ.get("CALION_HORIZON_END")
    if _hs0 and _he0:
        cfg.setdefault("scenario", {})["horizon"] = {"start": _hs0, "end": _he0}
        logger.info("[%s] HORIZON override -> %s .. %s (before precompute)", scen_id, _hs0, _he0)

    # v12 (2026-11-16): time-alignment probe -- encode every table column with its hour of the year (loader hook)
    from calion.run import align_probe as _align_probe
    if _align_probe.active():
        _align_probe.install_loader_hook()

    # 5. Load data table (needed for outdoor temps and waste heat)
    from calion.run.workflow import _build_workflow_inputs
    # v14 A1/A6: the loader refuses an input file with more than site.max_missing_hours (default 2) grid hours without a value in a
    # used series (the Memmingen file does, until the consumer gaps are answered by the author). A diagnostic that solves NOTHING
    # (CALION_PRECOMPUTE_ONLY=1 or CALION_BUILD_ONLY=1) may lift the limit with CALION_DIAGNOSTIC_ALLOW_GAPS=1 to read the input series
    # or to build the model for a test; a run (solve) cannot, the variable is ignored there.
    _no_solve = bool(_os_hz.environ.get("CALION_PRECOMPUTE_ONLY") or _os_hz.environ.get("CALION_BUILD_ONLY"))
    if _no_solve and _os_hz.environ.get("CALION_DIAGNOSTIC_ALLOW_GAPS") == "1":
        cfg.setdefault("site", {})["max_missing_hours"] = 10 ** 9      # in cfg itself: the model build below loads the file again
        logger.warning("[%s] DIAGNOSTIC (no solve): missing-hours limit of the loader lifted", scen_id)
    try:
        inputs = _build_workflow_inputs([str(_dump_yaml_tmp(cfg))], overrides=None)
        table = inputs.table
    except Exception as exc:
        logger.error("[%s] Failed to load data table: %s", scen_id, exc)
        return {"id": scen_id, "status": "error_data", "error": str(exc)}

    # 6. Compute T_VL(t) from heat curve stage
    # TVL-fix mode (BC + S0-TVLFIX): constant Paper-1 setpoint, no heating curve.
    # Modeled as a degenerate stage with k=0 and T_min=T_max=setpoint, so the
    # entire downstream path (floor check, COP precompute, delta_T injection)
    # is reused unchanged.
    tvl_fix = bool(scen.get("tvl_fix", False))
    network = scen.get("network", "memmingen")
    if tvl_fix:
        _setpoint = float(cfg.get("network", {}).get("supply_temp_c", 99.0))
        hk_stage = {"k": 0.0, "T_VL_min_c": _setpoint, "T_VL_max_c": _setpoint,
                    "description": f"TVL fix: constant {_setpoint:.1f} degC (Paper-1 setpoint)"}
        logger.info("[%s] TVL-fix mode: constant T_VL = %.1f degC", scen_id, _setpoint)
    else:
        # heat_curve_stages may be network-keyed (stadtbach/memmingen) or flat (legacy)
        hk_stages = scen_cfg["heat_curve_stages"]
        _first_val = next(iter(hk_stages.values())) if hk_stages else {}
        if isinstance(_first_val, dict) and network in hk_stages:
            hk_stage = hk_stages[network][scen["heat_curve_stage"]]
        else:
            hk_stage = hk_stages[scen["heat_curve_stage"]]
    # Retrofit heat curves (HK1/HK2) model a substation retrofit that lowers the
    # RETURN temperature along with supply (better heat exchangers extract more →
    # colder return, which is the retrofit's actual benefit). Without this, supply
    # drops but return stays put, collapsing ΔT to the min-ΔT floor at mild hours
    # and overshooting pipe velocity/pressure limits network-wide (~50 h/yr). A
    # per-stage T_RL_c overrides the network return so ΔT stays healthy (~15 K).
    _stage_return = hk_stage.get("T_RL_c")
    if _stage_return is not None:
        cfg.setdefault("network", {})["return_temp_c"] = float(_stage_return)
        logger.info("[%s] Retrofit return temp: T_return=%.1f°C (per heat-curve stage)",
                    scen_id, float(_stage_return))
    T_aus = _load_outdoor_temps(table, cfg)
    if T_aus is None and tvl_fix:
        # Outdoor temps are irrelevant for the k=0 constant curve
        T_aus = np.zeros(len(table))

    if T_aus is not None:
        from calion.utils.heizkurve import compute_heizkurve
        T_VL_ts = compute_heizkurve(
            k=hk_stage["k"],
            T_VL_min_c=hk_stage["T_VL_min_c"],
            T_VL_max_c=hk_stage["T_VL_max_c"],
            T_aus_ts=T_aus,
        )
        # Physical floor: T_VL_min ≥ T_return + 10 K (VDI 6002 minimum ΔT for
        # consumer substation operation). The +2°C bare minimum was too low —
        # below +10K no real DH substation delivers rated heat transfer.
        return_temp_c = float(cfg.get("network", {}).get("return_temp_c", 60.0))
        min_delta_T = float(cfg.get("network", {}).get("min_supply_delta_T_k", 10.0))
        T_VL_min_effective = max(float(hk_stage["T_VL_min_c"]), return_temp_c + min_delta_T)
        T_VL_ts = np.maximum(T_VL_ts, T_VL_min_effective)
        if T_VL_min_effective > float(hk_stage["T_VL_min_c"]) + 0.1:
            logger.warning(
                "[%s] T_VL_min raised: config %.1f°C -> %.1f°C "
                "(T_return=%.1f°C + min_delta_T=%.0fK). "
                "Original value is below consumer substation minimum.",
                scen_id, hk_stage["T_VL_min_c"], T_VL_min_effective,
                return_temp_c, min_delta_T,
            )
        else:
            logger.info(
                "[%s] T_supply_min: %.1f°C (T_return=%.1f°C, delta_T=%.1fK)",
                scen_id, T_VL_min_effective, return_temp_c,
                T_VL_min_effective - return_temp_c,
            )

        # v12 (author 2026-11-16): HK2 hydraulic CHECK (no change of the series): hours in which a load-flow pipe
        # would need more than 97 % of its maximum mass flow at the HK2 supply temperature.
        global _HK2_HYD_STATS
        _HK2_HYD_STATS = None
        if scen.get("heat_curve_stage") == "HK2" and not tvl_fix:
            _HK2_HYD_STATS = _hk2_hydraulic_check(cfg, table, T_VL_ts, return_temp_c, scen_id)

        # Consumer minimum temperature check: warn if T_VL(t) drops below
        # the per-network substation minimum at any timestep.
        _consumer_min_c = float(cfg.get("network", {}).get("consumer_min_temp_c",
                                                             return_temp_c + min_delta_T))
        from calion.utils.heizkurve import check_consumer_min_temps
        _violations = check_consumer_min_temps(
            T_VL_ts,
            consumer_min_temps_c={"network": _consumer_min_c},
        )
        if _violations:
            v = _violations["network"]
            logger.warning(
                "[%s] CONSUMER TEMP VIOLATION: T_supply < %.1f°C in %d hours (%.1f%% of year). "
                "Max deficit: %.2f K. Consumers may receive insufficient heat.",
                scen_id, _consumer_min_c, v["violations"],
                v["hours_below_pct"], v["max_deficit_c"],
            )
        else:
            logger.info(
                "[%s] Consumer temperature check passed: T_supply ≥ %.1f°C in all timesteps.",
                scen_id, _consumer_min_c,
            )
        # Inject effective T_VL_min into config for heating_curve block
        cfg.setdefault("network", {}).setdefault("heating_curve", {})
        cfg["network"]["heating_curve"]["T_supply_min_c"] = T_VL_min_effective
        cfg["network"]["heating_curve"]["T_supply_max_c"] = hk_stage["T_VL_max_c"]
        # Also inject to heat_pumps.cop so the assembler's _compute_heating_curve_sink_temps()
        # uses scenario-specific temperatures (reads from heat_pumps.cop.supply_temp_min/max_c)
        cfg.setdefault("heat_pumps", {}).setdefault("cop", {})
        cfg["heat_pumps"]["cop"]["supply_temp_min_c"] = T_VL_min_effective
        cfg["heat_pumps"]["cop"]["supply_temp_max_c"] = hk_stage["T_VL_max_c"]

        # v9 E1 (2026-10-23, docs agent_reports/v9): UNIFIED temperature basis.
        # Previously model.supply_temp_series (network physics: mass flow, pipe
        # losses, node temperatures) was fed by network.temperature_frame (SB,
        # seasonal constants 84-115 degC) or a second, k-less heating-curve
        # formula (MM) -- a DIFFERENT series than T_VL_ts above, which only ever
        # drove COP/discharge-mask/TES-delta_T. v8 A4/A2 found these two series
        # disagree by up to 88% of discharge-hours (SB) and don't move together
        # under HK1/HK2 (MM). Fix: inject T_VL_ts (and a matching per-timestep
        # return series) as network.parameters.supply_temp_dict/return_temp_dict,
        # which network_manager._setup_temperatures already prefers (priority 1)
        # over temperature_frame (priority 2) -- so every consumer (node temps,
        # pipe losses, mass flow, AND the pre-existing COP/mask/delta_T path)
        # now reads the SAME series. CALION_LEGACY_TEMPERATURE_FRAME=1 restores
        # the old (disconnected) behavior for comparison/reproducibility.
        import os as _os_e1  # local alias: module-level `os` is shadowed later in this function
        # v10 A3 (robustness only, no behavior change): bind T_RL_ts unconditionally so
        # it is always a real name in this function's scope (None under
        # CALION_LEGACY_TEMPERATURE_FRAME=1, where the block below is skipped) -- replaces
        # the "T_RL_ts" in dir()/locals().get("T_RL_ts") lookups at E2/E3b below, which
        # worked but relied on dir() reflecting an unset local, a fragile pattern to move
        # code around.
        T_RL_ts = None
        if not _os_e1.environ.get("CALION_LEGACY_TEMPERATURE_FRAME"):
            T_RL_ts = None
            if network == "stadtbach" and scen.get("heat_curve_stage") == "HK0" and not tvl_fix:
                _measured = _load_measured_sb_temperatures(table)
                if _measured is not None and len(_measured[0]) == len(T_VL_ts):
                    T_VL_ts = _measured[0]
                    T_RL_ts = _measured[1]
                    logger.info(
                        "[%s] v9 E1: SB-HK0 network-physics temperature = REAL 2025 MEASUREMENT "
                        "(HKW_Temp_VL/RL.xlsx, mean VL=%.1f degC, mean RL=%.1f degC), "
                        "NOT temperature_frame -- replaces T_VL_ts for ALL downstream uses "
                        "(COP, mask, TES-delta_T, network physics).",
                        scen_id, float(np.mean(T_VL_ts)), float(np.mean(T_RL_ts)),
                    )
                else:
                    logger.warning(
                        "[%s] v9 E1: measured SB temperature cache unavailable/length-mismatched "
                        "-- falling back to the calibrated heating-curve T_VL_ts for the network-"
                        "physics injection (still unified, just not the raw measurement).",
                        scen_id,
                    )
            if T_RL_ts is None:
                # HK1/HK2, MM, or TVL-fix: no per-timestep return measurement wired
                # yet (B1b, MM-A2 calibration deferred) -- broadcast the existing
                # scalar return_temp_c so the injection is still unified (same
                # series feeds network physics as feeds COP/mask/delta_T), even
                # though it is constant rather than time-varying for now.
                T_RL_ts = np.full(len(T_VL_ts), return_temp_c)
                logger.info(
                    "[%s] v9 E1: network-physics temperature = unified T_VL_ts (heating-curve "
                    "formula, mean=%.1f degC); return broadcast at constant %.1f degC "
                    "(no per-timestep return series wired for this stage yet).",
                    scen_id, float(np.mean(T_VL_ts)), return_temp_c,
                )
            cfg.setdefault("network", {}).setdefault("parameters", {})
            if _align_probe.active():   # v12 probe: plant supply/return encoded by the hour of the year
                _hh = _align_probe.table_hours(table)
                T_VL_ts, T_RL_ts = _align_probe.enc_tvl(_hh), _align_probe.enc_trl(_hh)
            cfg["network"]["parameters"]["supply_temp_dict"] = {
                i: float(v) for i, v in enumerate(T_VL_ts)
            }
            cfg["network"]["parameters"]["return_temp_dict"] = {
                i: float(v) for i, v in enumerate(T_RL_ts)
            }

        # Inject per-scenario delta_T into every geometric_storage TES asset
        # (tes_main/tes_sb, and tes_existing where present).
        # delta_T = T_VL_min_effective - T_return (worst case, not the mean).
        # PHYSICS FIX (2026-07-08): the mean-ΔT formula (T_VL_min+T_VL_max)/2 -
        # T_return credited the tank with an average energy density that isn't
        # actually available at the coldest point of the heating curve, where
        # T_VL sits at T_VL_min and the real usable spread is only T_VL_min -
        # T_return. Since the tank's geometry (V, h) is sized once from this
        # scalar ΔT and the network's real T_supply[t]/T_return[t] are solved
        # independently (thermal_node.py), using the mean systematically
        # understated V_TES for a given energy_mwh — i.e. overstated the
        # tank's deliverable energy at low-ΔT winter conditions. Using the
        # worst-case ΔT instead makes the geometry conservative: the tank
        # can always deliver its rated energy, even at T_VL_min.
        # Previously only one hardcoded asset (tes_main/tes_sb) was updated
        # per HK stage; tes_existing was left at its static config ΔT across
        # all stages. Now every geometric_storage asset is updated so fixed
        # and investable tanks stay consistent within a scenario.
        delta_T_scenario_k = round(T_VL_min_effective - return_temp_c, 2)
        # v9 E2 (2026-10-23, docs agent_reports/v9): delta_T_scenario_k = t_store_max_c -
        # T_RL,ref instead of the legacy T_VL_min_effective - return_temp_c floor. The
        # legacy formula bounded the TES's usable spread by the COLDEST point of the
        # (now largely obsolete, v9 E1) heating curve floor -- a worst-case that doesn't
        # reflect how an atmospheric tank is actually charged/discharged against its own
        # 95 degC ceiling (t_store_max_c) and the REAL return temperature. T_RL,ref is the
        # annual mean of the v9 E1 return series (T_RL_ts, real measurement for SB-HK0,
        # broadcast-constant otherwise) -- CALION_TES_DELTA_T_P90=1 switches the reference
        # to the P90 return temperature (colder reference -> smaller, more conservative
        # delta_T) as the sensitivity the task asked for. Per-asset, since t_store_max_c
        # varies by TES technology (atmospheric 95 degC vs a future pressurized option).
        import os as _os_e2
        _delta_t_mode = _os_e2.environ.get("CALION_TES_DELTA_T_MODE", "store_max")
        _delta_t_p90 = bool(_os_e2.environ.get("CALION_TES_DELTA_T_P90"))
        _t_rl_ref = None
        if _delta_t_mode != "legacy_floor" and T_RL_ts is not None:
            _t_rl_ts_local = T_RL_ts
            if _t_rl_ts_local is not None:
                _t_rl_ref = (float(np.percentile(_t_rl_ts_local, 90)) if _delta_t_p90
                             else float(np.mean(_t_rl_ts_local)))
                # v12 B9: a decomposition block must use the FULL-YEAR reference, not its own month's mean
                if _os_e2.environ.get("CALION_REF_TRL_C"):
                    logger.info("[%s] v12 B9: T_RL,ref override %.2f -> %s degC (CALION_REF_TRL_C)",
                                scen_id, _t_rl_ref, _os_e2.environ["CALION_REF_TRL_C"])
                    _t_rl_ref = float(_os_e2.environ["CALION_REF_TRL_C"])
                logger.info(
                    "[%s] v9 E2: T_RL,ref=%.2f degC (%s of the v9-E1 return series) will drive "
                    "delta_T_scenario_k = t_store_max_c - T_RL,ref per TES asset (mode=%s).",
                    scen_id, _t_rl_ref, "P90" if _delta_t_p90 else "annual mean", _delta_t_mode,
                )
        if _t_rl_ref is None and _delta_t_mode != "legacy_floor":
            logger.warning(
                "[%s] v9 E2: requested mode=%s but no v9-E1 return series available (legacy "
                "temperature path active?) -- falling back to the legacy floor formula.",
                scen_id, _delta_t_mode,
            )
        _tes_tech = _resolve_tes_technology(scen)
        _geom = _load_storage_geometry(cfg, _tes_tech)
        # HYBRID-CONFIG GUARD (2026-09-21): an ENABLED tank without CALION_ATMOSPHERIC_TES=1 is built
        # from the base-config LEGACY pressurized ladder + linear alpha/beta cost (SB up to 84.5 MWh,
        # 1200 EUR/m3 + 100 kEUR/tank) combined with the authoritative atmospheric V_max/p_max/r_hd
        # that component_assembler applies unconditionally -> silent hybrid results (found while
        # preparing step 6: c0 scaling had no effect, LP showed 1.497*V + 124.8/rung). Abort loudly.
        import os as _os_hy
        if _tes_tech == "pressurized" and scen.get("tes_technology") != "pressurized"                 and not _os_hy.environ.get("CALION_ALLOW_LEGACY_TES"):
            _hyb = [k for k, ac in cfg.get("assets", {}).items()
                    if ac.get("type") == "geometric_storage" and float(ac.get("V_max_m3", 1.0) or 0.0) > 0.0]
            if _hyb:
                raise RuntimeError(
                    f"[{scen_id}] enabled tank {_hyb} resolved to tes_technology=pressurized via the legacy env "
                    f"CALION_ATMOSPHERIC_TES=0 -> legacy pressurized ladder/cost. Standard is atmospheric "
                    f"(storage_geometry.yaml). Set scenario key tes_technology: pressurized (Study G) or "
                    f"CALION_ALLOW_LEGACY_TES=1 to run the legacy A/B on purpose.")
        for _asset_key, _asset_cfg in cfg.get("assets", {}).items():
            if _asset_cfg.get("type") == "geometric_storage":
                _asset_cfg["tes_technology"] = _tes_tech
                # v9 E2: delta_T_scenario_k here is a PLACEHOLDER (legacy scalar) --
                # t_store_max_c is not yet on _asset_cfg at this point (it is injected
                # below from storage_geometry.yaml's _geom block, further down in this
                # SAME loop iteration). The real, t_store_max_c-aware value is set
                # further down (search "v9 E2: %s delta_T_scenario_k FINAL"), at the
                # same point the discharge mask already reliably reads t_store_max_c.
                _asset_cfg["delta_T_scenario_k"] = delta_T_scenario_k
                # v3: inject atmospheric geometry/cost params (storage_geometry.yaml)
                # + the scenario return temp, so the loss ΔT and store ceiling work.
                # setdefault -> a per-asset config value overrides the global default.
                if _geom:
                    # Global params: setdefault (asset config value wins).
                    for _gk, _gv in _geom.items():
                        if _gk == "per_asset":
                            continue
                        _asset_cfg.setdefault(_gk, _gv)
                    _asset_cfg.setdefault("t_return_c", round(return_temp_c, 2))
                    # Per-asset atmospheric envelope: OVERRIDE the frozen
                    # pressurized caps/ladder (V_max, p_max, r_hd, ladder).
                    # BUG FIX (2026-09-19): a scenario that explicitly disables the
                    # tank (V_max_m3 <= 0, e.g. the tes_off_* overrides of BC/S0)
                    # must NOT get the atmospheric V_max_m3/ladder written back over
                    # it — that silently re-enabled TES in every "no TES" scenario
                    # (MM/SB-S0-*, BC-MM built 2-146 MWh tanks), invalidating all
                    # S0/BC anchors solved with CALION_ATMOSPHERIC_TES=1.
                    _vmax_sc = _asset_cfg.get("V_max_m3")
                    _tes_disabled = _vmax_sc is not None and float(_vmax_sc) <= 0.0
                    _pa = (_geom.get("per_asset") or {}).get(_asset_key)
                    if _pa and not _tes_disabled:
                        _asset_cfg.update(_pa)
                    elif _tes_disabled:
                        logger.info("[%s] %s: TES disabled by scenario (V_max_m3<=0) -> "
                                    "atmospheric per-asset envelope NOT applied",
                                    scen_id, _asset_key)
                    # Break-even sensitivity (2026-09-21): scale the tank cost anchor c0 (EUR at v0).
                    # Applied AFTER the geometry merge so it is never overwritten; default OFF.
                    import os as _os_c0  # local alias: a later `import os` makes `os` function-local
                    _c0s = _os_c0.environ.get("CALION_TES_C0_SCALE")
                    if _c0s and not _tes_disabled and _asset_cfg.get("c0_eur") is not None:
                        _c0_old = float(_asset_cfg["c0_eur"])
                        _asset_cfg["c0_eur"] = _c0_old * float(_c0s)
                        logger.info("[%s] %s: tank cost anchor c0 scaled x%s (%.0f -> %.0f EUR at v0=%s m3)",
                                    scen_id, _asset_key, _c0s, _c0_old, _asset_cfg["c0_eur"],
                                    _asset_cfg.get("v0_m3"))
                    # AC1/AC2 (2026-10-19) scenario-level overrides (env), written INTO the resolved
                    # asset config so they enter the per-run config hash and scenario_meta.json.
                    #   CALION_TES_POWER_CAPEX  EUR/MW on cap_power (0 -> legacy "power is free")
                    #   CALION_TES_P2E_HOURS    E/P duration [h]; power_to_energy_ratio = 1/h
                    #   CALION_TES_HMAX         max vessel height [m] (0 -> no cap)
                    #   CALION_TES_RHD          H/D aspect ratio variation (-> r_hd_override)
                    #   CALION_TES_POWER_MAX    hydraulic cap on cap_power [MW] (0 -> none)
                    if not _tes_disabled:
                        _pc = _os_c0.environ.get("CALION_TES_POWER_CAPEX")
                        if _pc not in (None, ""):
                            _asset_cfg["power_capex_eur_per_mw"] = float(_pc)
                        _ph = _os_c0.environ.get("CALION_TES_P2E_HOURS")
                        if _ph not in (None, ""):
                            _asset_cfg["power_to_energy_ratio"] = 1.0 / float(_ph)
                        _hm = _os_c0.environ.get("CALION_TES_HMAX")
                        if _hm not in (None, ""):
                            _asset_cfg["h_max_m"] = float(_hm) if float(_hm) > 0 else None
                        _pm = _os_c0.environ.get("CALION_TES_POWER_MAX")
                        if _pm not in (None, ""):
                            _asset_cfg["power_max_mw"] = float(_pm) if float(_pm) > 0 else None
                        _rh = _os_c0.environ.get("CALION_TES_RHD")
                        if _rh not in (None, ""):
                            _asset_cfg["r_hd_override"] = float(_rh)
                        # v9 E2: power_max_mw rescale moved below (search "v9 E2: %s hydraulic
                        # connection cap rescaled") -- it needs the FINAL, t_store_max_c-aware
                        # delta_T_scenario_k, which isn't correct yet at this point (see comment
                        # above the "PLACEHOLDER" line). Keep _pm (the CALION_TES_POWER_MAX
                        # override, if any) in scope for that later block to check.
                        logger.info("[%s] %s: AC1/AC2 params -> power_capex=%s EUR/MW, E/P ratio=%s, "
                                    "h_max=%s m, r_hd_override=%s", scen_id, _asset_key,
                                    _asset_cfg.get("power_capex_eur_per_mw"),
                                    _asset_cfg.get("power_to_energy_ratio"),
                                    _asset_cfg.get("h_max_m"), _asset_cfg.get("r_hd_override"))
                    # Discharge mask is a PROPERTY OF THE TECHNOLOGY, applied by
                    # DEFAULT (2026-09-02): a store with a temperature ceiling
                    # (t_store_max_c, i.e. atmospheric) cannot inject into a hotter
                    # supply, so discharge is forbidden where T_VL(t) > ceiling.
                    # Pressurised (no ceiling -> t_store_max_c unset) is unaffected.
                    # The env CALION_TES_NO_DISCHARGE_MASK=1 DISABLES it for the
                    # "what if without the temperature restriction" sensitivity
                    # (upper bound) — NOT an enabler for the physics.
                    import os as _os
                    _tsm = _asset_cfg.get("t_store_max_c")
                    # v9 E2 FINAL (2026-10-23): t_store_max_c is NOW available (injected from
                    # storage_geometry.yaml above, unlike at the earlier PLACEHOLDER point) --
                    # compute the real delta_T_scenario_k = t_store_max_c - T_RL,ref here, and
                    # rescale the hydraulic connection cap (power_max_mw) to match.
                    # v12 (2026-11-11, author): heat-exchanger approach delta (tes_hx_approach_k, storage_geometry.yaml)
                    # -- the tank sits behind a plate-HX transfer station (c4f50cc): store bottom returns at
                    # T_RL + delta, store top delivers T_top - delta -> usable dT = t_store_max - T_RL,ref - 2*delta,
                    # identical for normal and hot charging (the hot-charge branch below reuses this value).
                    _hx_dk = float(_asset_cfg.get("tes_hx_approach_k") or 0.0)
                    if _delta_t_mode != "legacy_floor" and _t_rl_ref is not None and _tsm is not None:
                        _old_asset_delta_t = _asset_cfg["delta_T_scenario_k"]
                        _asset_cfg["delta_T_scenario_k"] = round(float(_tsm) - _t_rl_ref - 2.0 * _hx_dk, 2)
                        logger.info(
                            "[%s] v9 E2: %s delta_T_scenario_k FINAL = t_store_max_c(%.1f) - "
                            "T_RL,ref(%.2f) - 2*hx_approach(%.1f) = %.2f K (was legacy %.2f K)",
                            scen_id, _asset_key, _tsm, _t_rl_ref, _hx_dk,
                            _asset_cfg["delta_T_scenario_k"], _old_asset_delta_t,
                        )
                        if "_pm" in dir() and locals().get("_pm") in (None, "") and _asset_cfg.get("power_max_mw"):
                            _legacy_cap = float(_asset_cfg["power_max_mw"])
                            _new_cap = round(_legacy_cap * (_asset_cfg["delta_T_scenario_k"] / 15.0), 2)
                            _asset_cfg["power_max_mw"] = _new_cap
                            logger.info(
                                "[%s] v9 E2: %s hydraulic connection cap rescaled %.1f -> %.1f MW "
                                "(legacy assumed 15K, now delta_T=%.2fK)",
                                scen_id, _asset_key, _legacy_cap, _new_cap,
                                _asset_cfg["delta_T_scenario_k"],
                            )
                    if T_VL_ts is not None and _tsm is not None \
                            and not _os.environ.get("CALION_TES_NO_DISCHARGE_MASK"):
                        _t_deliv = float(_tsm) - _hx_dk   # v12: tank delivers T_top - HX approach into the network
                        _asset_cfg["discharge_mask"] = [
                            1 if float(tvl) <= _t_deliv else 0 for tvl in T_VL_ts]
                        _blocked = sum(1 for x in _asset_cfg["discharge_mask"] if x == 0)
                        logger.info("[%s] %s: discharge mask ON (ceiling %.0f°C - HX approach %.1f K = "
                                    "delivery %.1f°C) -> %d/%d h blocked (T_VL>delivery)",
                                    scen_id, _asset_key, float(_tsm), _hx_dk, _t_deliv, _blocked, len(T_VL_ts))
                        # D1 active-assertion (2026-09-22): the mask array's length must match
                        # the horizon it will be indexed against hour-for-hour (thermal_node.py
                        # geometric_storage's qd_mask uses `_mask[(t-1) % _n]`) -- a length
                        # mismatch would silently wrap/misalign instead of failing.
                        assert len(_asset_cfg["discharge_mask"]) == len(T_VL_ts) > 0, (
                            f"[{scen_id}] {_asset_key}: discharge_mask length "
                            f"{len(_asset_cfg['discharge_mask'])} != T_VL_ts length {len(T_VL_ts)}")
                        # v9 E3 (2026-10-23, docs agent_reports/v9): discharge_mode switch.
                        # "preheat" (E3b, new default): don't apply the binary mask above
                        # (component_assembler's qd_mask stays unbuilt in this mode) --
                        # instead compute the per-hour topping fraction alpha(t) = max(0,
                        # (T_VL(t)-T_store)/(T_store-T_RL(t))) and let
                        # _finalize_couplings add a cross-asset constraint requiring
                        # co-located fuel/electric generation >= alpha(t)*Qd(t). At
                        # T_VL(t)<=T_store, alpha=0 -> no topping required -> identical to
                        # the mask being "open" at that hour (same testfall as mask-off).
                        # "mask" (E3a, sensitivity): exact legacy binary behavior, unchanged.
                        _discharge_mode = _os.environ.get("CALION_TES_DISCHARGE_MODE", "preheat")
                        _asset_cfg["discharge_mode"] = _discharge_mode
                        if _discharge_mode == "preheat":
                            _t_rl_for_alpha = T_RL_ts if T_RL_ts is not None else None
                            if _t_rl_for_alpha is not None:
                                _alpha_ts = [
                                    max(0.0, (float(tvl) - _t_deliv) / (_t_deliv - float(trl)))
                                    if _t_deliv > float(trl) else 0.0
                                    for tvl, trl in zip(T_VL_ts, _t_rl_for_alpha)
                                ]
                                _asset_cfg["preheat_alpha_ts"] = _alpha_ts
                                if _align_probe.active():
                                    _asset_cfg["preheat_alpha_ts"] = [
                                        float(a) for a in _align_probe.enc_alpha(_align_probe.table_hours(table))]
                                _n_pos = sum(1 for a in _alpha_ts if a > 1e-9)
                                logger.info(
                                    "[%s] %s: v9 E3b preheat mode -- alpha>0 in %d/%d hours "
                                    "(mean alpha where >0 = %.3f); binary mask NOT applied, "
                                    "topping-up constraint added instead.",
                                    scen_id, _asset_key, _n_pos, len(_alpha_ts),
                                    (sum(a for a in _alpha_ts if a > 1e-9) / _n_pos) if _n_pos else 0.0,
                                )
                            else:
                                logger.warning(
                                    "[%s] %s: v9 E3b preheat mode requested but no v9-E1 return "
                                    "series available -- falling back to discharge_mode=mask.",
                                    scen_id, _asset_key,
                                )
                                _asset_cfg["discharge_mode"] = "mask"
                logger.info(
                    "[%s] geometric_storage %s: delta_T_scenario_k=%.2f K (mode=%s; "
                    "T_VL_min=%.1f°C, T_return=%.1f°C)%s",
                    scen_id, _asset_key, _asset_cfg["delta_T_scenario_k"],
                    _delta_t_mode if _t_rl_ref is not None else "legacy_floor",
                    T_VL_min_effective, return_temp_c,
                    f", loss={_asset_cfg.get('loss_model')}/cost={_asset_cfg.get('cost_model')}" if _geom else "",
                )
    else:
        T_VL_ts = None
        logger.warning("[%s] No outdoor temps -> heating curve not applied", scen_id)

    # 7. Precompute COP(t) with waste heat priority (spec §4.3.1)
    T_source_ts = None
    waste_heat_data = _load_waste_heat(cfg, table)
    # v15 F2 (2026-12-11, author): a heat pump flagged `air_source: true` (Memmingen) draws from the outdoor air: no waste-heat series, no
    # source limit, source temperature = outdoor temperature (COP: heat_pumps.cop.air_source_regression, calion/utils/cop_wrapper.py)
    _air_hp = any(isinstance(a, dict) and a.get("type") == "heat_pump" and a.get("air_source")
                  for a in (cfg.get("assets") or {}).values())
    if _air_hp and T_aus is not None:
        T_source_ts = np.asarray(T_aus, dtype=float)
        logger.info("[%s] v15 F2: air-source heat pump -- source temperature = outdoor temperature (mean %.2f degC)",
                    scen_id, float(np.mean(T_source_ts)))
    elif waste_heat_data is not None:
        from calion.utils.cop_wrapper import build_source_temperature_series
        Q_AW, T_AW, T_amb = waste_heat_data
        T_source_ts = build_source_temperature_series(Q_AW, T_AW, T_amb)
    else:
        # Fallback (e.g. Memmingen: no waste_heat section): use the HP's
        # WRG source-temperature column directly.
        T_source_ts = _load_hp_source_temps(cfg, table)

    if T_source_ts is not None and T_VL_ts is not None:
        from calion.utils.cop_wrapper import precompute_cop
        # v14 A3 (2026-12-06): the network channel's sink inlet is the RETURN series of the stage (T_RL(t): measured for
        # SB-HK0, the stage's return temperature otherwise), no longer the configured constant Tsink_in_K (60 degC SB).
        _sink_in = None if T_RL_ts is None else np.asarray(T_RL_ts, dtype=float)
        cop_ts = precompute_cop(
            T_VL_ts=T_VL_ts,
            T_source_ts=T_source_ts,
            table=table,
            cfg=cfg,
            hp_type="standard",
            T_sink_in_ts=_sink_in,
        )
        logger.info("[%s] Precomputed COP: mean=%.2f, min=%.2f, max=%.2f",
                    scen_id, float(np.mean(cop_ts)), float(np.min(cop_ts)), float(np.max(cop_ts)))
        # Inject COP series into config for the heat pump block
        if _align_probe.active():
            cop_ts = _align_probe.enc_cop(_align_probe.table_hours(table))
        _inject_cop_series(cfg, cop_ts)

        # F2: hot charging — HP charges the TES at T_charge = min(T_VL,max, ceiling)
        # via a second (lower-COP) channel. TES energy density uses the hot ΔT.
        # HOT-vs-ceiling (2026-09-04 storage-tech decision): an atmospheric store
        # cannot be charged above its boiling-limited ceiling t_store_max_c, so BOTH
        # the HP lift (COP) AND the usable ΔT are capped there. Without this clip the
        # HP would spend electricity lifting to T_VL,max (e.g. Stadtbach 122°C) at a
        # low COP for heat the 95°C store must then throw away. For Memmingen this
        # barely moves (95 vs 100°C); for Stadtbach it is large (95 vs 122°C).
        if scen.get("hot_charging"):
            T_charge_c = float(hk_stage["T_VL_max_c"])
            _tes_key_hot = "tes_main" if network == "memmingen" else "tes_sb"
            _ceiling_c = (cfg.get("assets", {}).get(_tes_key_hot, {}) or {}).get("t_store_max_c")
            if _ceiling_c is not None and T_charge_c > float(_ceiling_c):
                logger.info("[%s] HOT charge clipped to store ceiling: %.1f°C -> %.1f°C",
                            scen_id, T_charge_c, float(_ceiling_c))
                T_charge_c = float(_ceiling_c)
            # v14 A3: hot channel sink inlet = the store bottom, T_RL,ref + the heat exchanger approach of the cold side (the same
            # T_RL,ref and approach that define the store's delta T below); outlet = T_charge. Before: constant Tsink_in_K.
            _t_rl_hot_in = locals().get("_t_rl_ref")
            _t_rl_hot_in = float(_t_rl_hot_in) if _t_rl_hot_in is not None else float(cfg.get("network", {}).get("return_temp_c", 60.0))
            _hx_hot_in = float(((cfg.get("assets", {}).get(_tes_key_hot, {}) or {}).get("tes_hx_approach_k")) or 0.0)
            _t_store_bottom_c = _t_rl_hot_in + _hx_hot_in
            cop_hot_ts = np.clip(
                precompute_cop(
                    T_VL_ts=np.full(len(T_VL_ts), T_charge_c),
                    T_source_ts=T_source_ts,
                    table=table,
                    cfg=cfg,
                    hp_type="standard",
                    T_sink_in_ts=np.full(len(T_VL_ts), _t_store_bottom_c),
                ),
                1.01, 8.0,
            )
            logger.info("[%s] v14 A3: hot channel sink in/out = %.2f / %.2f degC (store bottom = T_RL,ref %.2f + HX approach %.2f)",
                        scen_id, _t_store_bottom_c, T_charge_c, _t_rl_hot_in, _hx_hot_in)
            _tes_key = "tes_main" if network == "memmingen" else "tes_sb"
            _hp_key = None
            for _ak, _acfg in cfg.get("assets", {}).items():
                if _acfg.get("type") == "heat_pump":
                    _acfg["cop_charge_series_override"] = [
                        round(float(c), 4) for c in cop_hot_ts
                    ]
                    if _align_probe.active():
                        _acfg["cop_charge_series_override"] = [
                            round(float(c), 4) for c in _align_probe.enc_cop_hot(_align_probe.table_hours(table))]
                    _hp_key = _ak
                    break
            _rt = float(cfg.get("network", {}).get("return_temp_c", 60.0))
            _tes_asset = cfg.get("assets", {}).get(_tes_key, {})
            if _tes_asset.get("type") == "geometric_storage":
                # v12 (2026-11-11, author): same dT rule as normal charging -- T_charge - T_RL,ref - 2*HX approach
                # (was T_charge - network.return_temp_c: SB 35.0 K vs E2 33.47 K). T_RL,ref falls back to the
                # config return temperature only in legacy_floor mode (no E2 reference).
                _t_rl_hot = locals().get("_t_rl_ref")
                _t_rl_hot = float(_t_rl_hot) if _t_rl_hot is not None else _rt
                _hx_hot = float(_tes_asset.get("tes_hx_approach_k") or 0.0)
                _tes_asset["delta_T_scenario_k"] = round(T_charge_c - _t_rl_hot - 2.0 * _hx_hot, 2)
            if _hp_key is not None:
                cfg["hot_charging_coupling"] = {"hp": _hp_key, "tes": _tes_key}
                logger.info(
                    "[%s] HOT CHARGING: T_charge=%.1f degC, TES dT=%.2f K, "
                    "COP_hot mean=%.2f (vs net %.2f)",
                    scen_id, T_charge_c, float(_tes_asset.get("delta_T_scenario_k", T_charge_c - _rt)),
                    float(np.mean(cop_hot_ts)), float(np.mean(cop_ts)),
                )
            else:
                logger.warning("[%s] hot_charging set but no heat_pump asset found", scen_id)

    # v12 (2026-11-11): CALION_PRECOMPUTE_ONLY=1 stops after the TES/HP precompute (no model build/solve) and
    # returns the resolved storage temperatures -- used for the dT_TES test table per network x HK stage.
    import os as _os_pc  # module-level `os` is shadowed by a later in-function import
    if _os_pc.environ.get("CALION_PRECOMPUTE_ONLY"):
        _pc = {}
        for _k, _ac in (cfg.get("assets") or {}).items():
            if _ac.get("type") != "geometric_storage":
                continue
            _dm = _ac.get("discharge_mask")
            _al = _ac.get("preheat_alpha_ts")
            _pc[_k] = {"delta_T_scenario_k": _ac.get("delta_T_scenario_k"),
                       "t_store_max_c": _ac.get("t_store_max_c"),
                       "tes_hx_approach_k": _ac.get("tes_hx_approach_k"),
                       "T_RL_ref_C": locals().get("_t_rl_ref"),
                       "hot_charging": bool(scen.get("hot_charging")),
                       "discharge_mask_blocked_h": None if _dm is None else int(sum(1 for x in _dm if not x)),
                       "preheat_alpha_pos_h": None if _al is None else int(sum(1 for a in _al if a > 1e-9))}
        # v12 (2026-11-12): plant supply-temperature histogram, 1-K bins 88..100 degC, for the HX-approach check
        if T_VL_ts is not None:
            _tv = np.asarray(T_VL_ts, dtype=float)
            _pc["T_VL"] = {"n_h": int(len(_tv)), "mean_C": float(_tv.mean()), "min_C": round(float(_tv.min()), 3), "max_C": round(float(_tv.max()), 3),
                           "h_le_92": int((_tv <= 92.0).sum()), "h_le_95": int((_tv <= 95.0).sum()),
                           "h_lt_88": int((_tv < 88.0).sum()), "h_ge_100": int((_tv >= 100.0).sum()),
                           "hist_88_100": {f"{b}-{b + 1}": int(((_tv >= b) & (_tv < b + 1)).sum())
                                           for b in range(88, 100)}}
        if _HK2_HYD_STATS is not None:
            _pc["hk2_hydraulic_check"] = _HK2_HYD_STATS
        # v14 A3 (2026-12-06): the heat pump COP input series of this point (sink inlet = return of the stage, outlet = supply) and the
        # COP they give, next to the COP with the former constant sink inlet (config Tsink_in_K) -- the table of the report.
        _cop_net = locals().get("cop_ts")
        if _cop_net is not None and T_RL_ts is not None and T_VL_ts is not None:
            from calion.utils.cop_wrapper import precompute_cop as _pcop

            def _st(x):
                x = np.asarray(x, dtype=float)
                return {"mean": float(x.mean()), "min": float(x.min()), "max": float(x.max())}
            _old = _pcop(T_VL_ts=T_VL_ts, T_source_ts=T_source_ts, table=table, cfg=cfg, hp_type="standard")
            _info = {"net_sink_in_C": _st(T_RL_ts), "net_sink_out_C": _st(T_VL_ts), "net_cop": _st(_cop_net), "net_cop_constant_inlet": _st(_old),
                     "constant_inlet_C": float(cfg["heat_pumps"]["cop"]["sink_defaults"]["Tsink_in_K"]) - 273.15,
                     "source_C": _st(T_source_ts)}
            _hot = locals().get("cop_hot_ts")
            if _hot is not None:
                _info.update(hot_sink_in_C=float(_t_store_bottom_c), hot_sink_out_C=float(T_charge_c), hot_cop=_st(_hot))
            _pc["cop_inputs"] = _info
        _pc["_refs"] = {"T_RL_ref_C": locals().get("_t_rl_ref"),
                        "T_VL_mean_C": None if T_VL_ts is None else float(np.mean(T_VL_ts))}
        logger.info("[%s] PRECOMPUTE-ONLY: %s", scen_id, json.dumps(_pc))
        return {"id": scen_id, "status": "precompute_only", "tes": _pc}

    # 7b. Lightweight spatial supply-temperature drop (2026-07-08).
    # Instead of the McCormick L3+ temperature propagation (which makes the
    # 8760-h model ~6M rows and intractable -- see plan greedy-wandering-alpaca /
    # report Part E.1), give each node a per-node supply-temperature OFFSET equal
    # to the cumulative heat-loss temperature drop from the plant to that node.
    # T stays a Param (no bilinear, no McCormick), but supply temperature now
    # DROPS spatially node-to-node. Physically motivated, keeps the model at the
    # solvable L3 size, and applies identically to both networks.
    if T_VL_ts is not None:
        _apply_spatial_temperature_offsets(cfg, T_VL_ts, scen_id)
    if _align_probe.active():
        _align_probe.write_expect(table, cfg)

    # 8. Write final config to temp file and solve
    # Inject per-scenario Gurobi log path and any parallel-runner solver overrides
    if extra_solver_options:
        cfg.setdefault("run", {}).setdefault("solver_options", {}).update(extra_solver_options)
    log_path = (LOG_DIR / f"gurobi_{scen_id}.log").as_posix()
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    cfg.setdefault("run", {}).setdefault("solver_options", {})["LogFile"] = log_path
    cfg["run"]["solver_options"]["LogToConsole"] = 0  # file-only to keep terminal clean
    # Incumbent checkpointing (2026-10-06): Gurobi's native SolFiles parameter writes
    # <prefix>_<n>.sol after every improving incumbent -- zero custom-callback code,
    # survives as soon as the FIRST incumbent is found (minutes in, for these MIPs),
    # not just on a clean solve completion like full_solution_dump.json. Motivated by
    # two consecutive Windows restarts this week that each killed an in-flight SB-S1
    # sweep job with no recovery point. Always-on, env-gated off if ever needed.
    import os as _os_ckpt
    if _os_ckpt.environ.get("CALION_NO_SOLFILES") != "1":
        _solfiles_dir = LOG_DIR / "solfiles"
        _solfiles_dir.mkdir(parents=True, exist_ok=True)
        cfg["run"]["solver_options"]["SolFiles"] = (_solfiles_dir / f"ckpt_{scen_id}").as_posix()
    # Optional MIPFocus override (env) for solver-policy experiments — MM-S1 is
    # unit-commitment-limited (needs incumbents), so MIPFocus=2 (bound-focused) starves
    # the incumbent search; 0 (balanced) / 1 (incumbents) find one fast. Env-gated.
    import os as _os_mf
    _mf = _os_mf.environ.get("CALION_MIPFOCUS")
    if _mf:
        cfg["run"]["solver_options"]["MIPFocus"] = int(_mf)
        logger.info("[%s] MIPFocus override -> %s (solver-policy experiment)", scen_id, _mf)
    _cuts = _os_mf.environ.get("CALION_CUTS")
    if _cuts is not None and _cuts != "":
        cfg["run"]["solver_options"]["Cuts"] = int(_cuts)
        logger.info("[%s] Cuts override -> %s", scen_id, _cuts)
    # v12 (2026-11-11): CALION_START_NODE_LIMIT -> Gurobi StartNodeLimit, the node budget of the sub-MIP that
    # completes a PARTIAL MIP start (design-aware seed leaves HP/TES vars unset; Gurobi's default budget gave up
    # on the full year after 6.5 s although the fixed part is feasible, see REPORT_v12 2026-11-11).
    _snl = _os_mf.environ.get("CALION_START_NODE_LIMIT")
    if _snl:
        cfg["run"]["solver_options"]["StartNodeLimit"] = int(_snl)
        logger.info("[%s] StartNodeLimit override -> %s (partial MIP start completion budget)", scen_id, _snl)
    _heur = _os_mf.environ.get("CALION_HEURISTICS")
    if _heur:
        cfg["run"]["solver_options"]["Heuristics"] = float(_heur)
        logger.info("[%s] Heuristics override -> %s", scen_id, _heur)
    # TimeLimit / MIPGap overrides (env) — used by the binary-fix-LP seed step: we only
    # need the FIRST feasible year-consistent incumbent (to dump as clean_seed), so cap
    # the time and loosen the gap so the run TERMINATES and the dump hook fires.
    _tl = _os_mf.environ.get("CALION_TIMELIMIT")
    if _tl:
        cfg["run"]["solver_options"]["TimeLimit"] = float(_tl)
        logger.info("[%s] TimeLimit override -> %s s", scen_id, _tl)
    _gap = _os_mf.environ.get("CALION_MIPGAP")
    if _gap:
        cfg["run"]["solver_options"]["MIPGap"] = float(_gap)
        logger.info("[%s] MIPGap override -> %s", scen_id, _gap)
    # Presolve override (env) — inheritance-seed probe: Presolve=0 keeps the model in its
    # original variable space so a complete external start stays mappable (presolve can
    # aggregate/substitute vars and drop an otherwise-consistent start -> "did not produce
    # a new incumbent" with no violation). 2026-09-09.
    _pre = _os_mf.environ.get("CALION_PRESOLVE")
    if _pre is not None and _pre != "":
        cfg["run"]["solver_options"]["Presolve"] = int(_pre)
        logger.info("[%s] Presolve override -> %s", scen_id, _pre)
    # FeasibilityTol override (env) — a warm start carrying ~2e-6 numerical noise (e.g. a
    # neighbour rung's near-zero pump values) exceeds Gurobi's default FeasibilityTol (1e-6)
    # and is silently rejected ("did not produce a new incumbent", no violation). 1e-5
    # accepts such starts while staying tight; makes homotopy seeds across rungs robust. 2026-09-10.
    _ft = _os_mf.environ.get("CALION_FEASTOL")
    if _ft:
        cfg["run"]["solver_options"]["FeasibilityTol"] = float(_ft)
        logger.info("[%s] FeasibilityTol override -> %s", scen_id, _ft)

    # Optional DISCRETE-only MIP start from a prior solution dir (hint mode): seeds the
    # investment/siting/commitment binaries so Gurobi starts near a known optimum and
    # the integrality gap collapses. Env-gated so normal runs are unaffected. Uses the
    # per-scenario path unless a single dir is given (then it is used for this scenario).
    import os as _os_ws
    _ws = _os_ws.environ.get("CALION_WARMSTART_FROM")
    if _ws:
        cfg["run"]["warmstart_from"] = _ws
        logger.info("[%s] MIP start: warmstart_from=%s (hint mode, discrete vars only)",
                    scen_id, _ws)

    # DIAGNOSIS hook: fix the investable TES to a set energy (non-investable) so the
    # investment size-search is removed and the run isolates dispatch+HP-sizing cost —
    # used to test whether a stuck incumbent is a config problem or a startpoint problem
    # (2026-09-05). Power fixed at power_to_energy_ratio×E. Env-gated.
    # (horizon override moved earlier — before the table load — so precomputed series
    # match the sliced solve; see the CALION_HORIZON_* block above section 5.)

    # DISPATCH-FIDELITY relaxation: drop the minimum-part-load of existing generators
    # (min_load -> 0). Their on/off binaries then carry nothing (no startup/min-up/down
    # in this model), so the per-hour integrality vanishes and only the investment/siting
    # binaries remain — the small MIP over an LP dispatch we want. Justified by an A/B TAC
    # test; efficiencies are constant so the distortion is minimal (2026-09-05). Env-gated.
    if _os_ws.environ.get("CALION_RELAX_MIN_LOAD"):
        _nrel = 0
        for _ak, _ac in cfg.get("assets", {}).items():
            if _ac.get("type") == "thermal_generator" and float(_ac.get("min_load", 0) or 0) > 0:
                _ac["min_load"] = 0.0
                _nrel += 1
        logger.info("[%s] DISPATCH RELAX: min_load->0 on %d thermal generators", scen_id, _nrel)

    # SoC hand-off for the rolling-horizon UC seed: set this month's initial SoC to the
    # previous month's final SoC (fraction), and FREE the terminal (no cyclic snap-back),
    # so the seed's storage state is physically continuous across months (2026-09-05).
    _soc0 = _os_ws.environ.get("CALION_SOC0_FRAC")
    if _soc0:
        # Terminal: freed by default (intermediate months flow into the next), but the
        # LAST seed month must match the YEAR model's cyclic terminal (else the concat
        # violates E[last]>=terminal*E_max and Gurobi rejects the start). CALION_SOC_TERMINAL
        # sets it for that month.
        _term = _os_ws.environ.get("CALION_SOC_TERMINAL")
        _termv = float(_term) if _term else None
        for _ak, _ac in cfg.get("assets", {}).items():
            if _ac.get("type") == "geometric_storage":
                _ac["soc0_fraction"] = float(_soc0)
                _ac["terminal_soc_fraction"] = _termv
        logger.info("[%s] SoC hand-off: soc0_fraction=%s, terminal=%s", scen_id, _soc0,
                    _termv if _termv is not None else "freed")

    _tesfix = _os_ws.environ.get("CALION_TES_FIX_MWH")
    if _tesfix:
        _e = float(_tesfix)
        for _ak, _ac in cfg.get("assets", {}).items():
            if _ac.get("type") == "geometric_storage" and float(_ac.get("V_max_m3", 0) or 0) > 0:
                _ac["investable"] = False
                _ac["energy_mwh_fixed"] = _e
                _ac["power_mw_fixed"] = round(float(_ac.get("power_to_energy_ratio", 0.25)) * _e, 4)
                # V1 (2026-09-30, docs SS4bq): a fixed-size "regret" run wants the
                # question "what does exactly this tank size cost, all-in" answered --
                # that means CAPEX must be charged even though capacity isn't a free
                # decision variable. Defaulting capex_charged=True here is the fix for
                # the exact bug found in Q3's fix23.9 run (docs SS4bn): CAPEX was
                # silently 0 because investable=False alone used to also mean
                # "pre-existing, no CAPEX" via component_assembler.py's old
                # single-flag gate. Explicit override still possible via
                # CALION_TES_FIX_NO_CAPEX=1 for the rare case a fixed size really is
                # meant to represent pre-existing infrastructure.
                _ac["capex_charged"] = not bool(_os_ws.environ.get("CALION_TES_FIX_NO_CAPEX"))
                logger.info("[%s] DIAGNOSIS: %s fixed non-investable at %.2f MWh (%.3f MW), "
                            "capex_charged=%s",
                            scen_id, _ak, _e, _ac["power_mw_fixed"], _ac["capex_charged"])

    # UC-SEED root-cause fix (2026-09-07): the 7x MIP-start rejection was HP-capacity
    # INconsistency — each monthly seed sized its own HP, so the concat violated
    # hp_main_linfix_lo. Fix HP capacity to a COMMON value across all 12 monthly seeds
    # (like TES is fixed) so the concat is investment-consistent and the complete start is
    # ACCEPTED. Mirrors the heat_pump investable=False path (cap.fix(capacity_init_mw)).
    _hpfix = _os_ws.environ.get("CALION_HP_FIX_MW")
    if _hpfix:
        _hp = float(_hpfix)
        for _ak, _ac in cfg.get("assets", {}).items():
            if _ac.get("type") == "heat_pump":
                _ac.setdefault("investment", {})["enabled"] = False
                _ac["capacity_mw"] = _hp
                logger.info("[%s] SEED: %s HP capacity fixed non-investable at %.4f MW", scen_id, _ak, _hp)

    if _fixed_design is not None:
        _apply_fixed_design(cfg, scen, _fixed_design, scen_id)

    _export_dir = _make_run_export_dir(cfg, scen_id)
    logger.info("[%s] per-run export dir: %s", scen_id, _export_dir)
    tmp_cfg_path = _dump_yaml_tmp(cfg)
    t0 = time.perf_counter()
    try:
        from calion.run.workflow import run_workflow
        wf = run_workflow([str(tmp_cfg_path)])
        import os
        if os.environ.get("CALION_DEBUG_COSTS"):
            print("DEBUG_COSTS", scen_id, dict(wf.pf_result.costs) if wf.pf_result else None)
        elapsed = time.perf_counter() - t0
        logger.info("[%s] Solved in %.1f s", scen_id, elapsed)
    except Exception as exc:
        elapsed = time.perf_counter() - t0
        logger.error("[%s] Solve failed after %.1f s: %s", scen_id, elapsed, exc)
        return {"id": scen_id, "status": "error_solve", "error": str(exc), "solve_s": elapsed}
    finally:
        try:
            tmp_cfg_path.unlink()
        except OSError:
            pass

    # 9. Extract artefacts
    try:
        from scripts.paper_2.extract_artefacts_p2 import extract_all_p2
        outdir.mkdir(parents=True, exist_ok=True)
        extract_all_p2(scen_id, cfg, wf, elapsed, outdir, scen)
    except Exception as exc:
        logger.error("[%s] Artefact extraction failed: %s", scen_id, exc)

    # 9b. MANDATORY integrity check of the result dir (defect 5). A failed check marks the run
    # FAILED (marker file + status), it is never silently accepted.
    _integrity: list = []
    try:
        _tm = _tank_meta(cfg)
        (outdir / "run_export.json").write_text(
            json.dumps({"export_dir": str(_export_dir), "scenario": scen_id,
                        "tes_technology": _resolve_tes_technology(scen),
                        "tank_config": _tm}, indent=2, default=str), encoding="utf-8")
        try:  # also into scenario_meta.json so the run identity travels with the result
            _sm_p = outdir / "scenario_meta.json"
            _sm = json.loads(_sm_p.read_text(encoding="utf-8")) if _sm_p.exists() else {}
            _sm["tank_config"] = _tm
            _sm_p.write_text(json.dumps(_sm, indent=2, default=str), encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
        from scripts.paper_2.check_run_integrity import check as _check_integrity
        _integrity = _check_integrity(str(outdir))
    except Exception as exc:  # noqa: BLE001
        _integrity = [f"integrity check itself failed: {exc}"]
    if _integrity:
        logger.error("[%s] INTEGRITY CHECK FAILED: %s", scen_id, "; ".join(_integrity))
        try:
            (outdir / "FAILED_INTEGRITY.txt").write_text(chr(10).join(_integrity), encoding="utf-8")
        except OSError:
            pass
    else:
        try:
            (outdir / "FAILED_INTEGRITY.txt").unlink()
        except OSError:
            pass

    # ── Incumbent / status check (2026-07-08, fixes O-7) ─────────────────────
    # run_workflow() only RAISES on infeasible/unbounded; a maxTimeLimit or
    # aborted run that found ZERO incumbents returns normally with empty/zero
    # values, and this function used to blindly report status="ok" with obj=0.
    # That silently poisons the results table with zero-cost artefacts (exactly
    # the reviewer's O-7 concern). Gate "ok" on a real incumbent existing
    # (solver_meta.solution_count > 0). A maxTimeLimit run that DID find an
    # incumbent is still "ok" (valid solution, gap possibly > MIPGap target),
    # but is tagged with its termination_condition so downstream can filter.
    solver_meta: dict = {}
    obj_val = None
    try:
        pf = wf.pf_result
        if pf is not None:
            solver_meta = getattr(pf, "solver", {}) or {}
            # Objective: prefer the model objective recorded in the summary,
            # fall back to summed cost terms; never fabricate a 0.
            summ = getattr(pf, "summary", {}) or {}
            obj_section = summ.get("objective", {}) if hasattr(summ, "get") else {}
            for _k in ("OBJ_value_EUR", "Model_OBJ_value_EUR"):
                if isinstance(obj_section, dict) and obj_section.get(_k) is not None:
                    obj_val = float(obj_section[_k])
                    break
    except Exception:
        pass

    term_cond = str(solver_meta.get("termination_condition", "")).lower()
    sol_count = solver_meta.get("solution_count", None)

    if sol_count is not None and sol_count <= 0:
        # No incumbent -> NOT a usable result. Do not let it pass as "ok".
        logger.error(
            "[%s] No incumbent solution found (termination=%s, solve_s=%.1f). "
            "Reporting status=no_incumbent so it is NOT counted as a valid run.",
            scen_id, term_cond or "?", elapsed,
        )
        return {
            "id": scen_id,
            "status": "no_incumbent",
            "solve_s": round(elapsed, 1),
            "obj_eur": None,
            "termination": term_cond or None,
            "outdir": str(outdir),
        }

    if term_cond and ("maxtimelimit" in term_cond or "aborted" in term_cond):
        logger.warning(
            "[%s] Solved to an incumbent but hit the time limit (termination=%s, "
            "obj=%s EUR) -- valid but MIP gap may exceed the 0.5%% target.",
            scen_id, term_cond, f"{obj_val:.0f}" if obj_val is not None else "?",
        )

    return {
        "id": scen_id,
        "status": "failed_integrity" if _integrity else "ok",
        "integrity_problems": _integrity or None,
        "solve_s": round(elapsed, 1),
        "obj_eur": obj_val,
        "termination": term_cond or None,
        "outdir": str(outdir),
        "export_dir": str(_export_dir),
    }


def _tank_meta(cfg: dict) -> dict:
    """Tank configuration that defines a run (2026-09-21): technology, cost anchor (incl. break-even
    scale), 95 degC ceiling, discharge-mask hours, loss model, ladder. Written to run_export.json /
    scenario_meta.json and folded into run_hash, so two runs that differ in tank physics can never
    share an identity (hybrid-config hazard, defect 6)."""
    keys = ("tes_technology", "cost_model", "c0_eur", "v0_m3", "exponent_b", "alpha_tes_eur_per_m3",
            "beta_tes_eur", "t_store_max_c", "loss_model", "eta_strat", "u_value_w_m2k", "unit_tank_m3",
            "V_min_m3", "V_max_m3", "r_hd", "p_max_bar", "investable", "energy_mwh_fixed",
            "power_mw_fixed", "delta_T_scenario_k", "tes_hx_approach_k")
    out = {}
    for k, ac in (cfg.get("assets") or {}).items():
        if ac.get("type") != "geometric_storage":
            continue
        d = {kk: ac.get(kk) for kk in keys if kk in ac}
        dm = ac.get("discharge_mask")
        d["discharge_mask_hours_blocked"] = None if dm is None else int(sum(1 for x in dm if not x))
        d["discharge_mask_len"] = None if dm is None else len(dm)
        lad = ac.get("discrete_energies_mwh")
        d["ladder_mwh"] = list(lad) if lad else None
        d["c0_scale_env"] = os.environ.get("CALION_TES_C0_SCALE")
        out[k] = d
    return out


def _make_run_export_dir(cfg: dict, scen_id: str) -> Path:
    """Give THIS run its own export directory (2026-09-21, defect 5: shared-export race).

    All runs used to export into the same `output/paper2_runs/{thermal_network,solver,...}`; when
    two runs finished extraction at the same moment, one result dir received files of the other
    (cross-network AND same-network mixing). Now: output/exports/<scenario_id>/<run_hash>/, run_hash
    from config + git commit + timestamp + pid. The directory must be new/empty (assertion).
    Solver dumps (LP/MPS/SOL, GBs per SB year run) are OFF unless CALION_KEEP_SOLVER_DUMP=1.
    """
    import datetime
    import hashlib
    import json
    import subprocess
    base = Path(os.environ["CALION_EXPORT_BASE"]) if os.environ.get("CALION_EXPORT_BASE")         else _ROOT / "output" / "exports"
    try:
        head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=_ROOT,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001
        head = "nogit"
    ts = datetime.datetime.now().strftime("%Y%m%dT%H%M%S")
    blob = (json.dumps(cfg, sort_keys=True, default=str) + json.dumps(_tank_meta(cfg), sort_keys=True, default=str)
            + head + ts + str(os.getpid()))
    run_hash = hashlib.sha1(blob.encode("utf-8")).hexdigest()[:8]
    d = base / scen_id / run_hash
    if d.exists() and any(d.iterdir()):
        raise RuntimeError(f"[{scen_id}] export dir {d} is not empty -- refusing to write into "
                           f"another run's export (shared-export race guard)")
    d.mkdir(parents=True, exist_ok=True)
    out = cfg.setdefault("output", {})
    out["export_dir"] = str(d)
    if not os.environ.get("CALION_KEEP_SOLVER_DUMP"):
        out["export_solver_solution"] = False
    return d


def _apply_tes_location(cfg: dict, scen: dict, scen_cfg: dict) -> None:
    """Move the TES asset to the scenario-specific node in the network config."""
    network = scen["network"]
    tes_node_key = scen["tes_node"]
    tes_nodes_map = scen_cfg.get("tes_nodes", {}).get(network, {})
    node_id = tes_nodes_map.get(tes_node_key)

    if node_id is None or node_id.startswith("TODO"):
        logger.warning(
            "[%s] TES node ID for %s-%s not configured yet (placeholder). "
            "Update configs/paper_2/scenarios.yaml -> tes_nodes.%s.%s",
            scen["id"], network, tes_node_key, network, tes_node_key,
        )
        return

    # Find which node currently has the TES asset
    tes_asset_key = "tes_main" if network == "memmingen" else "tes_sb"
    nodes = cfg.get("network", {}).get("nodes", {})

    # Remove TES from current node
    for nid, ncfg in nodes.items():
        assets = ncfg.get("assets", [])
        if tes_asset_key in assets:
            assets.remove(tes_asset_key)
            logger.info("[%s] Removed %s from node %s", scen["id"], tes_asset_key, nid)

    # Add TES to target node
    if node_id in nodes:
        # History: until 2026-09-21 this helper forced type='consumer' on a consumer node that had
        # no OTHER asset yet (to avoid the fixed-P_supply pressure loop of a 'mixed' node; 2026-07-04
        # fix for MM j_1). That decision depended on placement order and silently turned SB j_man
        # (S2/S3) into a pipe-pinned consumer.
        # 2026-09-21: NO node-type decision here any more. It used to depend on which assets
        # happened to be on the node at THIS moment, i.e. on the order of TES vs HP placement
        # (SB-S2/S3: j_man had no assets yet -> forced 'consumer', HP/EK arrived afterwards ->
        # Q_pipe pinned to demand, HP heat worthless). Roles are now derived once, after ALL
        # placements, in _finalize_node_roles().
        target = nodes[node_id]
        target.setdefault("assets", []).append(tes_asset_key)
        logger.info("[%s] Placed %s at node %s (%s)", scen["id"], tes_asset_key, node_id, tes_node_key)
    else:
        logger.warning("[%s] Target TES node %s not found in network config", scen["id"], node_id)


_STORAGE_ASSET_TYPES = {"geometric_storage"}


def _finalize_node_roles(cfg: dict, scen_id: str) -> None:
    """Derive/verify every node's role AFTER all assets are placed (2026-09-21, defect 4).

    Why: network_manager._link_consumer_demands() pins Q_pipe == Q_demand for every terminal node
    whose STATIC type is 'consumer'. A generator (HP/EK/CHP/boiler) or a storage on such a node can
    then neither reduce the pipe flow nor be paid for it -- its heat can only be stored or dumped.
    The node type used to be set inside the TES placement helper from "assets present right now",
    i.e. it depended on placement order (SB-S2/S3: j_man forced 'consumer' before HP/EK arrived).

    Rules (mirror UnifiedConfig NodeConfig.from_dict inference, but checked, never order-dependent):
      * enabled generator assets (thermal_generator / p2h / heat_pump) on the node -> effective
        type must be 'producer' or 'mixed'; an explicit 'consumer'/'junction' aborts loudly.
      * a node whose only enabled asset is a storage has nothing to discharge into the pipe flow if
        it were 'consumer' -> abort loudly (inert storage would silently give 'storage value 0').
      * disabled storage (V_max_m3 <= 0, tes_off overrides) counts as absent.
    Endogenous-siting candidate nodes cannot be checked statically (flows are injected at runtime):
    consumer-type candidates are reported as a WARNING (open item, see MODEL_AND_DOE_CONTROL §4ad).
    """
    nodes = cfg.get("network", {}).get("nodes", {}) or {}
    assets_cfg = cfg.get("assets", {}) or {}
    problems = []
    for nid, ncfg in nodes.items():
        akeys = list(ncfg.get("assets") or [])
        enabled = []
        for a in akeys:
            ac = assets_cfg.get(a, {}) or {}
            if ac.get("type") in _STORAGE_ASSET_TYPES and float(ac.get("V_max_m3", 1.0) or 0.0) <= 0.0:
                continue  # disabled tank == absent
            enabled.append((a, ac.get("type")))
        if not enabled:
            continue
        gens = [a for a, t in enabled if t not in _STORAGE_ASSET_TYPES]
        stor = [a for a, t in enabled if t in _STORAGE_ASSET_TYPES]
        has_cons = bool(ncfg.get("consumers") or ncfg.get("demand"))
        explicit = ncfg.get("type")
        eff = explicit if explicit else ("mixed" if has_cons else "producer")
        if gens and eff not in ("producer", "mixed"):
            problems.append(f"node {nid}: generator(s) {gens} on a node of type '{eff}'")
        if stor and not gens and eff not in ("producer", "mixed"):
            problems.append(f"node {nid}: storage {stor} as only asset on a node of type '{eff}' "
                            f"(pipe would be pinned to demand -> inert storage)")
    if problems:
        raise RuntimeError(
            f"[{scen_id}] node-role check failed (order-independent, after all placements): "
            + "; ".join(problems)
            + ". A node with a heat generator/storage must be producer/mixed, otherwise "
              "network_manager pins Q_pipe==Q_demand and the asset cannot serve the network."
        )
    es = cfg.get("endogenous_siting") or {}
    for c in es.get("candidates", []) or []:
        n = nodes.get(c, {}) or {}
        if (n.get("type") or ("mixed" if (n.get("consumers") or n.get("demand")) and n.get("assets") else
                              "consumer" if (n.get("consumers") or n.get("demand")) else "junction")) == "consumer":
            logger.warning("[%s] ENDOGENOUS candidate %s is a CONSUMER-type node: runtime flows injected "
                           "there may be pinned by link_heat_demand (open item, §4ad)", scen_id, c)
    logger.info("[%s] node-role check OK (%d nodes with assets)", scen_id,
                sum(1 for n in nodes.values() if n.get("assets")))


def _apply_hp_location(cfg: dict, scen: dict, scen_cfg: dict) -> None:
    """Move the HP/EK assets to the scenario-specified node.

    scen["hp_node"] is a spec-level key (e.g. "J4") resolved via
    scen_cfg["hp_nodes"][network]. The asset keys moved are listed in
    scen_cfg["hp_assets"][network] (e.g. [hp_sb, ek_sb]).

    The target node is NOT forced to type 'consumer' (unlike the TES helper):
    a generator at a consumer node must be classified 'mixed' so the primary
    heat balance subtracts its local generation (constraint_builder fix
    2026-06-30). Pressure conflicts are handled by network.primary_producer.
    """
    network = scen["network"]
    key = scen["hp_node"]
    node_id = scen_cfg.get("hp_nodes", {}).get(network, {}).get(key)
    if node_id is None:
        logger.warning(
            "[%s] hp_node %s not mapped for %s — HP stays at base-config node. "
            "Update configs/paper_2/scenarios.yaml -> hp_nodes.%s.%s",
            scen["id"], key, network, network, key,
        )
        return

    asset_keys = scen_cfg.get("hp_assets", {}).get(network, [])
    nodes = cfg.get("network", {}).get("nodes", {})
    if node_id not in nodes:
        logger.warning("[%s] Target HP node %s not found in network config", scen["id"], node_id)
        return

    for akey in asset_keys:
        for nid, ncfg in nodes.items():
            assets = ncfg.get("assets", [])
            if akey in assets:
                assets.remove(akey)
                logger.info("[%s] Removed %s from node %s", scen["id"], akey, nid)
        nodes[node_id].setdefault("assets", []).append(akey)
    logger.info("[%s] Placed %s at node %s (%s)", scen["id"], asset_keys, node_id, key)


_HK2_HYD_STATS: dict | None = None


def _hk2_hydraulic_check(cfg: dict, table, T_VL_ts, T_RL_c: float, scen_id: str, reserve: float = 0.97) -> dict:
    """v12 (author 2026-11-16): HK2 hydraulic feasibility CHECK -- reports, never changes the supply series.

    T_hyd(t) = the lowest plant supply temperature at which every pipe with load flow (reachable from
    network.primary_producer along from->to) carries <= reserve * m_dot_max. A pipe's flow = sum over its downstream
    consumer nodes j of Q_j / (cp * (T_VL - drop_f(j) - T_RL)), f(j) = from-node of the pipe that feeds j (the model
    gives a pipe the supply offset of its FROM node, network_manager.py T_OFFSET). m_dot_max as in pipe_pair
    (rho 1000 * v_max * pi/4 * (0.94 d)^2, capped by max_flow_kg_s); node drops as _apply_spatial_temperature_offsets
    (T_avg = mean of the series, or CALION_REF_TVL_AVG_C in a decomposition block). Generation downstream is not
    credited. Reported: hours with T_hyd > T_VL (a pipe above 97 %), the excess in K, the binding pipes.
    """
    from collections import deque
    net = cfg.get("network", {})
    T0 = np.asarray(T_VL_ts, dtype=float)
    pipes, nodes = net.get("pipes") or {}, net.get("nodes") or {}
    prim = net.get("primary_producer")
    if net.get("temperature_propagation") or not pipes or prim not in nodes:
        return {"applied": False}
    n_t = len(T0)
    q_node = {}
    for nid, ncfg in nodes.items():
        cols = [c.get("column") for c in ((ncfg or {}).get("consumers") or []) if c.get("column")]
        cols = [c for c in cols if hasattr(table, "columns") and c in table.columns]
        if cols:
            q_node[nid] = np.sum([np.array([float(table[c][i]) for i in range(n_t)]) for c in cols], axis=0)
    adj, parent = {}, {}
    for pid, pc in pipes.items():
        fr, to = pc.get("from") or pc.get("from_node"), pc.get("to") or pc.get("to_node")
        adj.setdefault(fr, []).append((to, pid))
        parent.setdefault(to, fr)

    def _sub(n0):
        out, dq = [n0], deque([n0])
        while dq:
            for v, _ in adj.get(dq.popleft(), []):
                out.append(v)
                dq.append(v)
        return out

    reach = set(_sub(prim))
    load_pipes = [pid for pid, pc in pipes.items() if (pc.get("from") or pc.get("from_node")) in reach]
    v_max = float((net.get("parameters") or {}).get("max_velocity_m_s", net.get("max_velocity_m_s", 2.5)))
    T_ground = float(net.get("ground_temp_c", 10.0))
    ref = os.environ.get("CALION_REF_TVL_AVG_C")
    T_avg = float(ref) if ref else float(T0.mean())
    cum, dq, seen = {prim: 0.0}, deque([prim]), {prim}
    while dq:
        u = dq.popleft()
        for v, pid in adj.get(u, []):
            pc = pipes[pid]
            L, d_mm = float(pc.get("length_m", 0.0) or 0.0), float(pc.get("diameter_mm", 0.0) or 0.0)
            dk = 0.0
            if L > 0 and d_mm > 0:
                m_d = max(971.8 * np.pi / 4.0 * (d_mm / 1000.0) ** 2 * 1.0, 0.5)
                dk = float(pc.get("u_value_supply_w_per_m_k", 0.32) or 0.32) * L * max(T_avg - T_ground, 0.0) \
                    / (m_d * 4186.0)
            if v not in cum or cum[u] + dk < cum[v]:
                cum[v] = cum[u] + dk
            if v not in seen:
                seen.add(v)
                dq.append(v)
    drop = {}
    for nid, ncfg in nodes.items():
        if isinstance(ncfg, dict) and "T_supply_offset_c" in ncfg:
            drop[nid] = -float(ncfg["T_supply_offset_c"])
        else:
            c0 = cum.get(nid, 0.0)
            drop[nid] = round(c0, 3) if c0 > 0.01 else 0.0
    th, who = np.full(n_t, -np.inf), np.array([""] * n_t, dtype=object)
    for pid in load_pipes:
        pc = pipes[pid]
        d_mm = float(pc.get("diameter_mm", 0.0) or 0.0)
        if d_mm <= 0:
            continue
        m_max = 1000.0 * float(pc.get("max_velocity_m_s", v_max)) * np.pi / 4.0 * (0.94 * d_mm / 1000.0) ** 2
        if pc.get("max_flow_kg_s"):
            m_max = min(m_max, float(pc["max_flow_kg_s"]))
        loads = [(q_node[j], drop.get(parent.get(j), 0.0)) for j in _sub(pc.get("to") or pc.get("to_node"))
                 if j in q_node and np.any(q_node[j] > 0)]
        if not loads:
            continue
        lo = np.full(n_t, T_RL_c + max(d for _, d in loads) + 1e-3)
        hi = np.full(n_t, 250.0)
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            m = sum(q * 1000.0 / (4.186 * np.maximum(mid - d - T_RL_c, 1e-9)) for q, d in loads)
            ok = m <= reserve * m_max
            hi, lo = np.where(ok, mid, hi), np.where(ok, lo, mid)
        upd = hi > th
        th, who = np.where(upd, hi, th), np.where(upd, pid, who)
    over = th > T0 + 1e-9
    ex = (th - T0)[over]
    names, counts = np.unique(who[over], return_counts=True) if over.any() else ([], [])
    stats = {"applied": True, "changes_series": False, "reserve": reserve, "T_avg_for_drops": T_avg,
             "hours_over_reserve": int(over.sum()), "max_excess_K": float(ex.max()) if ex.size else 0.0,
             "mean_excess_K": float(ex.mean()) if ex.size else 0.0,
             "binding_pipes": {str(k): int(v) for k, v in zip(names, counts)},
             "hours_1based": [int(i) + 1 for i in np.where(over)[0][:50]],
             "T_hyd_max_C": float(np.max(th)), "min_margin_K": float(np.min(T0 - th)),
             "n_load_pipes": len(load_pipes), "n_consumer_nodes": len(q_node)}
    logger.info("[%s] v12 HK2 hydraulic check (series unchanged): %d h above %.0f %% of m_dot_max (max excess "
                "%.3f K), pipes %s, min margin %.2f K", scen_id, stats["hours_over_reserve"], 100 * reserve,
                stats["max_excess_K"], stats["binding_pipes"], stats["min_margin_K"])
    return stats


def _apply_spatial_temperature_offsets(cfg: dict, T_VL_ts, scen_id: str) -> None:
    """Compute each node's cumulative supply-temperature drop from the plant
    (heat loss along the trunk) and inject it as `T_supply_offset_c` per node.

    This is the lightweight alternative to McCormick L3+ temperature
    propagation: it keeps supply temperature a Param (no bilinear terms, no
    ~6M-row explosion), while making the supply temperature DROP spatially,
    node by node, by the physically-correct heat-loss amount.

    Per pipe (i->j):
        dT_pipe = U * L * (T_avg - T_ground) / (m_dot_design * cp)   [K]
    with T_avg the mean supply temperature over the horizon, m_dot_design a
    representative design flow from the pipe diameter at ~1 m/s, cp in J/(kg K).
    The offset at node j is the sum of dT_pipe over the plant->j path (negative,
    i.e. cooler downstream). Skips if temperature_propagation (McCormick L3+) is
    still active, since that models the drop endogenously.
    """
    import numpy as _np
    net = cfg.get("network", {})
    if net.get("temperature_propagation"):
        return  # McCormick L3+ handles the drop endogenously; don't double-count
    pipes = net.get("nodes") is not None and net.get("pipes") or {}
    nodes = net.get("nodes", {})
    if not pipes or not nodes:
        return

    _CP = 4186.0        # J/(kg K)
    _RHO = 971.8        # kg/m3 (~75 C)
    _V_DESIGN = 1.0     # m/s representative design velocity for the flow estimate
    T_ground = float(net.get("ground_temp_c", 10.0))
    try:
        T_avg = float(_np.mean(T_VL_ts))
    except Exception:
        T_avg = float(net.get("supply_temp_c", 90.0))
    # v12 B9: decomposition blocks use the FULL-YEAR mean supply temperature for the node offsets
    if os.environ.get("CALION_REF_TVL_AVG_C"):
        logger.info("[%s] v12 B9: spatial-offset T_avg override %.3f -> %s degC (CALION_REF_TVL_AVG_C)",
                    scen_id, T_avg, os.environ["CALION_REF_TVL_AVG_C"])
        T_avg = float(os.environ["CALION_REF_TVL_AVG_C"])
    logger.info("[%s] v12 B9 reference: spatial-offset T_avg = %.4f degC", scen_id, T_avg)

    # adjacency from -> [(to, pipe_cfg)]; identify the root (plant)
    adj: dict[str, list] = {}
    indeg: dict[str, int] = {n: 0 for n in nodes}
    for pid, p in pipes.items():
        fr = p.get("from") or p.get("from_node")
        to = p.get("to") or p.get("to_node")
        if fr is None or to is None:
            continue
        adj.setdefault(fr, []).append((to, p))
        indeg[to] = indeg.get(to, 0) + 1
    primary = net.get("primary_producer")
    roots = [primary] if primary and primary in nodes else [n for n in nodes if indeg.get(n, 0) == 0]
    if not roots:
        return

    def _pipe_drop(p: dict) -> float:
        L = float(p.get("length_m", 0.0) or 0.0)
        d_mm = float(p.get("diameter_mm", 0.0) or 0.0)
        U = float(p.get("u_value_supply_w_per_m_k", 0.32) or 0.32)
        if L <= 0 or d_mm <= 0:
            return 0.0
        A = _np.pi / 4.0 * (d_mm / 1000.0) ** 2         # m2
        m_dot = max(_RHO * A * _V_DESIGN, 0.5)           # kg/s (floor)
        q_loss_w = U * L * max(T_avg - T_ground, 0.0)    # W
        return q_loss_w / (m_dot * _CP)                  # K

    # BFS from each root accumulating drop; guard against cycles (meshed nets)
    cum: dict[str, float] = {r: 0.0 for r in roots}
    from collections import deque
    dq = deque(roots)
    visited = set(roots)
    while dq:
        u = dq.popleft()
        for (v, p) in adj.get(u, []):
            cand = cum[u] + _pipe_drop(p)
            # for meshed nodes keep the SMALLEST drop (shortest/least-loss path)
            if v not in cum or cand < cum[v]:
                cum[v] = cand
            if v not in visited:
                visited.add(v)
                dq.append(v)

    applied = 0
    max_drop = 0.0
    for nid, ncfg in nodes.items():
        drop = cum.get(nid, 0.0)
        if drop > 0.01 and isinstance(ncfg, dict):
            # existing manually-set offset takes precedence (e.g. secondary
            # producers with a measured trunk-loss offset)
            if "T_supply_offset_c" not in ncfg:
                ncfg["T_supply_offset_c"] = -round(drop, 3)
                applied += 1
                max_drop = max(max_drop, drop)
    if applied:
        logger.info(
            "[%s] Spatial temperature drop applied to %d node(s); max cumulative "
            "drop from plant = %.2f K (T_supply Param, no McCormick)",
            scen_id, applied, max_drop,
        )


def _apply_dsm(cfg: dict, scen: dict, scen_cfg: dict) -> None:
    """Add DSM consumers if configured for this network."""
    network = scen["network"]
    dsm_list = scen_cfg.get("dsm_consumers", {}).get(network, [])
    if not dsm_list:
        return
    cfg.setdefault("dsm", {})["consumers"] = dsm_list
    logger.info("[%s] Applied %d DSM consumers", scen["id"], len(dsm_list))


def _inject_cop_series(cfg: dict, cop_ts: np.ndarray) -> None:
    """Inject precomputed COP series into config for the heat pump asset."""
    cop_list = [round(float(c), 4) for c in cop_ts]
    # Inject into first heat pump asset found
    for asset_key, asset_cfg in cfg.get("assets", {}).items():
        if asset_cfg.get("type") == "heat_pump":
            asset_cfg["cop_series_override"] = cop_list
            logger.debug("Injected COP series (%d values) into asset %s", len(cop_list), asset_key)
            break


def run_all_scenarios(
    scenario_ids: list[str] | None = None,
    *,
    dry_run: bool = False,
    force_rerun: bool = False,
    gurobi_threads: int | None = None,
) -> list[dict]:
    """Run all (or a subset of) Paper 2 scenarios sequentially.

    Args:
        scenario_ids: If given, run only these scenario IDs. Else run all.
        dry_run: Preview without solving.
        force_rerun: Re-run even if output exists.
        gurobi_threads: If set, caps each solve's Gurobi Threads parameter
            (2026-07-20: this path previously left Threads unset, so Gurobi
            defaulted to using every logical processor per solve -- fine
            alone, but oversubscribes the host when multiple scenario_runner/
            enumerate_endog_siting invocations run concurrently, as they do
            during the Paper 2 campaign).

    Returns:
        List of result dicts from run_single_scenario().
    """
    scen_cfg = load_scenarios_config()
    all_scenarios = scen_cfg["scenarios"]

    if scenario_ids:
        scenarios = [s for s in all_scenarios if s["id"] in scenario_ids]
        not_found = set(scenario_ids) - {s["id"] for s in scenarios}
        if not_found:
            logger.warning("Unknown scenario IDs: %s", not_found)
    else:
        scenarios = all_scenarios

    extra_solver_options = dict(_DISK_SAFE_SOLVER_OPTS)
    if gurobi_threads:
        extra_solver_options["Threads"] = gurobi_threads

    OUT_BASE.mkdir(parents=True, exist_ok=True)
    results = []
    for scen in scenarios:
        result = run_single_scenario(scen, scen_cfg, dry_run=dry_run, force_rerun=force_rerun,
                                      extra_solver_options=extra_solver_options)
        results.append(result)
        status = result.get("status", "?")
        logger.info("[%s] -> %s", scen["id"], status)

    return results


def run_all_scenarios_parallel(
    scenario_ids: list[str] | None = None,
    *,
    max_workers: int | None = None,
    gurobi_threads: int | None = None,
    dry_run: bool = False,
    force_rerun: bool = False,
) -> list[dict]:
    """Run Paper 2 scenarios in parallel using separate processes.

    Each scenario runs in its own process so Gurobi instances are fully
    isolated (no shared memory, no GIL contention). Gurobi thread counts
    are divided evenly across workers to avoid CPU oversubscription.

    Args:
        scenario_ids: Subset of scenario IDs to run (default: all).
        max_workers: Number of parallel solver processes.
            Default: cpu_count // gurobi_threads (auto-balanced).
        gurobi_threads: Threads per Gurobi process.
            Default: 4 (leaves room for OS + Python overhead).
        dry_run: Preview without solving.
        force_rerun: Re-run even if output exists.

    Returns:
        List of result dicts (order matches scenario definition order).
    """
    import os
    from concurrent.futures import ProcessPoolExecutor, as_completed

    scen_cfg = load_scenarios_config()
    all_scenarios = scen_cfg["scenarios"]

    if scenario_ids:
        scenarios = [s for s in all_scenarios if s["id"] in scenario_ids]
        not_found = set(scenario_ids) - {s["id"] for s in scenarios}
        if not_found:
            logger.warning("Unknown scenario IDs: %s", not_found)
    else:
        scenarios = all_scenarios

    OUT_BASE.mkdir(parents=True, exist_ok=True)

    cpu_count = os.cpu_count() or 8
    if gurobi_threads is None:
        gurobi_threads = 4
    if max_workers is None:
        max_workers = max(1, cpu_count // gurobi_threads)

    logger.info(
        "Parallel run: %d scenarios | %d workers | %d Gurobi threads each | %d CPUs total",
        len(scenarios), max_workers, gurobi_threads, cpu_count,
    )

    extra_solver_opts = dict(_DISK_SAFE_SOLVER_OPTS)
    extra_solver_opts["Threads"] = gurobi_threads

    id_order = {s["id"]: i for i, s in enumerate(scenarios)}
    results: list[dict] = []

    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(
                run_single_scenario,
                scen,
                scen_cfg,
                dry_run=dry_run,
                force_rerun=force_rerun,
                extra_solver_options=extra_solver_opts,
            ): scen["id"]
            for scen in scenarios
        }
        for fut in as_completed(futures):
            scen_id = futures[fut]
            try:
                result = fut.result()
            except Exception as exc:
                logger.error("[%s] Worker raised: %s", scen_id, exc, exc_info=True)
                result = {"id": scen_id, "status": "error_worker", "error": str(exc)}
            results.append(result)
            logger.info("[%s] -> %s", scen_id, result.get("status", "?"))

    results.sort(key=lambda r: id_order.get(r["id"], 9999))
    return results


if __name__ == "__main__":
    import argparse
    import sys

    # Required for multiprocessing on Windows (spawn start method)
    from multiprocessing import freeze_support
    freeze_support()

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(
                str(LOG_DIR / "scenario_runner.log"),
                encoding="utf-8",
            ),
        ],
    )

    parser = argparse.ArgumentParser(
        description="Paper 2 scenario runner — runs all 17 MILP scenarios",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--scenarios", "-s", nargs="*", metavar="ID",
        help="Scenario IDs to run (default: all). E.g. BC-MM MM-S1-HK0",
    )
    parser.add_argument(
        "--parallel", "-p", action="store_true",
        help="Run scenarios in parallel (ProcessPoolExecutor)",
    )
    parser.add_argument(
        "--workers", "-w", type=int, default=None,
        help="Number of parallel worker processes (default: cpu_count // gurobi-threads)",
    )
    parser.add_argument(
        "--gurobi-threads", "-g", type=int, default=4,
        help="Gurobi Threads per solver process (avoids CPU oversubscription)",
    )
    parser.add_argument(
        "--dry-run", "-n", action="store_true",
        help="Preview scenario list without solving",
    )
    parser.add_argument(
        "--force-rerun", "-f", action="store_true",
        help="Re-run even if output/meta.json already exists",
    )
    args = parser.parse_args()

    if args.parallel:
        results = run_all_scenarios_parallel(
            scenario_ids=args.scenarios,
            max_workers=args.workers,
            gurobi_threads=args.gurobi_threads,
            dry_run=args.dry_run,
            force_rerun=args.force_rerun,
        )
    else:
        results = run_all_scenarios(
            scenario_ids=args.scenarios,
            dry_run=args.dry_run,
            force_rerun=args.force_rerun,
            gurobi_threads=args.gurobi_threads,
        )

    # Summary table
    _skip_statuses = ("skipped", "dry_run", "skipped_no_config", "skipped_pending_feature")
    ok      = [r for r in results if r.get("status") == "ok"]
    skipped = [r for r in results if r.get("status") in _skip_statuses]
    errors  = [r for r in results if r.get("status") not in ("ok",) + _skip_statuses]

    print(f"\n{'='*60}")
    print(f"SUMMARY: {len(ok)} OK | {len(skipped)} skipped | {len(errors)} errors")
    print(f"{'='*60}")
    for r in ok:
        obj_str = f"  obj={r['obj_eur']:,.0f}€" if r.get("obj_eur") else ""
        print(f"  OK      [{r['id']:20s}] {r.get('solve_s', '?'):>7.1f}s{obj_str}")
    for r in skipped:
        print(f"  SKIPPED [{r['id']:20s}]")
    for r in errors:
        print(f"  ERROR   [{r['id']:20s}] {r.get('error', '?')}")
    print(f"{'='*60}")
