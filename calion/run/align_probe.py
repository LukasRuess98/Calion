"""v12 time-alignment probe (author 2026-11-16, mandatory before every run since tag p2-v12-stufe1c).

Background: since v9-E1 the network supply/return temperature reached the model one hour late
(network_manager._coerce_profile_dict mapped 0-based runner dicts by the 1-based model time). This probe makes such an
offset impossible to miss: with CALION_ALIGN_PROBE=<json> set,

  1. every numeric column of the input table is replaced by an encoding of its HOUR OF THE YEAR h
     (strompreis_EUR_MWh: 1000 + h, every other column: (h + 1) * 1e-3), before the horizon is sliced;
  2. every series the runner derives and injects (plant supply / return temperature, COP, hot-charging COP,
     preheat fraction alpha) is replaced by its own encoding of h (enc_* below);
  3. after the model build (CALION_BUILD_ONLY) every time-indexed model parameter is read back and compared with the
     encoding of the hour it MUST carry: model time t of a block starting at hour h0 carries h = h0 + t - 1.

Multiplicative series (demand, WRG capacity, grid CO2, outdoor temperature) are checked by ratios
value(t) / value(t_ref) == (h(t) + 1) / (h(t_ref) + 1), which an offset changes; injected series are checked absolutely.
Every time-indexed Param that matches no rule is listed as "unchecked" (with whether it is constant), so the result is
also the inventory of the series that enter the model.
"""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)
ENV = "CALION_ALIGN_PROBE"
PRICE_COL = "strompreis_EUR_MWh"


def active() -> bool:
    return bool(os.environ.get(ENV))


def hour_of_year(ts) -> int:
    ts = ts if isinstance(ts, datetime) else datetime.fromisoformat(str(ts)[:19])
    return int((ts - datetime(ts.year, 1, 1)).total_seconds() // 3600)


def enc_col(col: str, h):
    h = np.asarray(h, dtype=float)
    return 1000.0 + h if col == PRICE_COL else (h + 1.0) * 1e-3


def enc_tvl(h):
    return 70.0 + np.asarray(h, dtype=float) * 1e-3


def enc_trl(h):
    return 40.0 + np.asarray(h, dtype=float) * 1e-4


def enc_cop(h):
    return 2.0 + np.asarray(h, dtype=float) * 1e-4


def enc_cop_hot(h):
    return 2.5 + np.asarray(h, dtype=float) * 1e-4


def enc_alpha(h):
    return np.asarray(h, dtype=float) * 1e-5


def encode_table(table) -> None:
    """In place: every numeric column -> encoding of the hour of the year (loader output, before any slicing)."""
    hs = [hour_of_year(t) for t in table.index]
    n = 0
    for col in list(table.columns):
        vals = table.data.get(col) if hasattr(table, "data") else None
        if not vals or not all(isinstance(v, (int, float)) for v in vals[:5]):
            continue
        table.data[col] = [float(x) for x in enc_col(col, hs)]
        n += 1
    logger.info("[ALIGN-PROBE] table encoded: %d numeric columns, hours %d..%d", n, hs[0], hs[-1])


def install_loader_hook() -> None:
    """Wrap the loader where the workflow binds it, so the runner's table and the model's table are both encoded."""
    import calion.run.workflow as wf
    if getattr(wf.load_input_excel, "_align_probe", False):
        return
    orig = wf.load_input_excel

    def wrapped(*a, **kw):
        t = orig(*a, **kw)
        encode_table(t)
        return t
    wrapped._align_probe = True
    wf.load_input_excel = wrapped


def table_hours(table) -> np.ndarray:
    return np.array([hour_of_year(t) for t in table.index], dtype=float)


def write_expect(table, cfg: dict) -> None:
    """Runner side, after all injections: hours of the table + the node offsets the network uses."""
    path = Path(os.environ[ENV]).with_suffix(".expect.json")
    nodes = (cfg.get("network") or {}).get("nodes") or {}
    pipes = (cfg.get("network") or {}).get("pipes") or {}
    exp = {"h0": int(table_hours(table)[0]), "n": len(table.index),
           "node_offset": {k: float(v.get("T_supply_offset_c", 0.0)) for k, v in nodes.items() if isinstance(v, dict)},
           "pipe_from": {pid.upper(): (p.get("from") or p.get("from_node")) for pid, p in pipes.items()}}
    path.write_text(json.dumps(exp, indent=1), encoding="utf-8")


def _vals(param, ts):
    import pyomo.environ as pyo
    out = []
    for t in ts:
        v = pyo.value(param[t], exception=False)
        out.append(np.nan if v is None else float(v))
    return np.array(out, dtype=float)


def _ratio_ok(v, h, tol=1e-9):
    nz = np.where(np.abs(v) > 1e-15)[0]
    if nz.size < 2:
        return None, "degenerate (fewer than 2 nonzero values)"
    r = nz[len(nz) // 2]
    got = v[nz] / v[r]
    want = (h[nz] + 1.0) / (h[r] + 1.0)
    bad = np.where(np.abs(got - want) > tol * np.maximum(1.0, np.abs(want)))[0]
    if bad.size == 0:
        return True, ""
    shifts = {s: bool(np.allclose(v[nz] / v[r], (h[nz] + 1.0 + s) / (h[r] + 1.0 + s), rtol=1e-9)) for s in (-1, 1)}
    return False, f"{bad.size} hours off; matches shift {[s for s, ok in shifts.items() if ok]}"


def _abs_ok(v, want, tol=1e-7):
    bad = np.where(np.abs(v - want) > tol)[0]
    return (bad.size == 0), ("" if bad.size == 0 else f"{bad.size} hours off, first t={int(bad[0]) + 1}: "
                                                       f"{v[bad[0]]:.6f} vs {want[bad[0]]:.6f}")


def check(m, out_path: str | None = None) -> dict:
    import pyomo.environ as pyo
    from pyomo.repn import generate_standard_repn
    exp = json.loads(Path(os.environ[ENV]).with_suffix(".expect.json").read_text(encoding="utf-8"))
    ts = list(m.t)
    h = exp["h0"] + np.arange(len(ts), dtype=float)
    res, seen = {}, set()

    def rec(name, family, ok, note=""):
        res[name] = {"family": family, "ok": ok, "note": note}

    for p in m.component_objects(pyo.Param, active=True):
        if not p.is_indexed():
            continue
        try:
            if p.index_set() is not m.t and set(p.index_set()) != set(ts):
                continue
        except TypeError:
            continue
        nm = p.name
        seen.add(nm)
        v = _vals(p, ts)
        if nm.startswith("heatd_") or nm == "heatd" or re.search(r"_Q_demand(_\d+)?$", nm):
            rec(nm, "demand (node / consumer / total)", *_ratio_ok(v, h))
        elif nm == "price":
            rec(nm, "electricity price (Param)", *_abs_ok(v, 1000.0 + h))
        elif nm == "grid_co2":
            rec(nm, "grid CO2 factor (Param)", *_ratio_ok(v, h))
        elif nm.endswith("_T_supply_in"):
            off = exp["node_offset"].get(exp["pipe_from"].get(nm[: -len("_T_supply_in")], ""), 0.0)
            rec(nm, "network supply temperature (pipe inlet)", *_abs_ok(v, enc_tvl(h) + off))
        elif nm.endswith("_T_return_out"):
            rec(nm, "network return temperature (pipe outlet)", *_abs_ok(v, enc_trl(h)))
        elif nm.endswith("_T_supply_out"):
            off = exp["node_offset"].get(exp["pipe_from"].get(nm[: -len("_T_supply_out")], ""), 0.0)
            rec(nm, "network supply temperature (pipe)", *_abs_ok(v, enc_tvl(h) + off))
        elif nm.endswith("_T_return_in"):
            rec(nm, "network return temperature (pipe)", *_abs_ok(v, enc_trl(h)))
        elif nm.endswith("_T_return"):
            rec(nm, "network return temperature (node)", *_abs_ok(v, enc_trl(h)))
        elif nm.endswith("_T_supply"):
            node = nm[: -len("_T_supply")].lower()
            rec(nm, "network supply temperature (node)", *_abs_ok(v, enc_tvl(h) + exp["node_offset"].get(node, 0.0)))
        elif nm.endswith("_COP"):
            rec(nm, "HP COP", *_abs_ok(v, enc_cop(h)))
        elif nm.endswith("_COP_hot"):
            rec(nm, "HP COP hot charging", *_abs_ok(v, enc_cop_hot(h)))
        elif re.search(r"wrg", nm, re.I):
            rec(nm, "WRG source capacity", *_ratio_ok(v, h))
        else:
            rec(nm, "UNCHECKED time-indexed Param", None,
                "constant" if np.nanmax(v) - np.nanmin(v) < 1e-12 else "time-varying")
    # outdoor temperature dict (network legacy path / system_builder)
    od = getattr(m, "outdoor_temp", None)
    if isinstance(od, dict) and od:
        rec("outdoor_temp", "outdoor temperature", *_ratio_ok(np.array([float(od[t]) for t in ts]), h))
    # preheat alpha: coefficient of Qd[t] in <tes>_preheat_topping[t] is -alpha(h)
    for c in m.component_objects(pyo.Constraint, active=True):
        if not c.name.endswith("_preheat_topping"):
            continue
        tes = c.name[: -len("_preheat_topping")]
        qd = getattr(m, f"{tes}_Qd", None)
        got = []
        for t in ts:
            rp = generate_standard_repn(c[t].body, compute_values=True)
            co = {id(var): coef for var, coef in zip(rp.linear_vars, rp.linear_coefs)}
            got.append(abs(co.get(id(qd[t]), 0.0)) if qd is not None else np.nan)   # sign = Pyomo's normal form
        rec(c.name, "preheat alpha", *_abs_ok(np.array(got), enc_alpha(h)))
    # grid CO2: coefficient of P_buy[t] in m._co2_grid_expr = co2(h) * dt
    if hasattr(m, "_co2_grid_expr") and hasattr(m, "P_buy"):
        rp = generate_standard_repn(m._co2_grid_expr, compute_values=True)
        co = {id(var): coef for var, coef in zip(rp.linear_vars, rp.linear_coefs)}
        rec("_co2_grid_expr", "grid CO2 factor", *_ratio_ok(np.array([co.get(id(m.P_buy[t]), 0.0) for t in ts]), h))
    # electricity price: coefficient of P_sell[t] in the objective = -dt * sell(1000 + h)
    obj = next(m.component_data_objects(pyo.Objective, active=True), None)
    if obj is not None and hasattr(m, "P_sell"):
        rp = generate_standard_repn(obj.expr, compute_values=True)
        co = {id(var): coef for var, coef in zip(rp.linear_vars, rp.linear_coefs)}
        dt = float(getattr(m, "dt_h", 1.0) if not hasattr(getattr(m, "dt_h", 1.0), "value") else m.dt_h.value)

        def pv(n):
            return float(getattr(m, n).value) if hasattr(m, n) else 0.0
        bp = 1000.0 + h
        sell = np.maximum(np.maximum(bp - pv("sell_spread"), pv("sell_floor")) * max(0.0, 1.0 - pv("sell_haircut"))
                          - pv("sell_fee") + pv("sell_premium"), 0.0)
        got = np.array([-co.get(id(m.P_sell[t]), 0.0) for t in ts])
        if np.any(got != 0):
            rec("objective P_sell", "electricity price (sell side)", *_abs_ok(got / dt, sell, tol=1e-6))
        got_b = np.array([co.get(id(m.P_buy[t]), 0.0) for t in ts])
        rec("objective P_buy", "electricity price (buy side, incl. grid CO2 term)", None,
            "affine in h: slope %.6g" % (np.polyfit(h, got_b, 1)[0] if len(ts) > 1 else 0.0))
    checked = [k for k, r in res.items() if r["ok"] is not None]
    failed = [k for k in checked if r_ok(res[k]) is False]
    out = {"status": "ok" if checked and not failed else "fail", "h0": exp["h0"], "n": len(ts),
           "n_checked": len(checked), "failed": failed, "series": res}
    if out_path:
        Path(out_path).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    logger.info("[ALIGN-PROBE] %s: %d checked, %d failed %s", out["status"], len(checked), len(failed), failed[:10])
    return out


def r_ok(r):
    return r["ok"]
