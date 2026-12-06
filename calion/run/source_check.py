"""Waste heat source limit check (v14 A2, 2026-12-06).

The heat pump may take from the waste heat source at most what the source offers (`WRG1Q_MW` is the available SOURCE heat):

    draw(t) = Q_net(t) * (1 - 1/COP_net(t)) + Q_hot(t) * (1 - 1/COP_hot(t))  <=  WRG(t)

Until v13 only the network channel was bound, and by its OUTPUT (Q_wrg <= WRG); the hot (storage charging) channel bypassed the
limit. The model now carries the source-side constraint over both channels (heat_pump.py, wrg_limit_basis="source"). This module
is the independent proof on the SOLVED values: validation.json gets key `source_limit`, and the top-level status becomes
`source_fail` if any hour exceeds the limit (a balance_fail already present is kept; the key records the source result anyway).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

# Solver feasibility tolerance (Gurobi default 1e-6 on a MW-scale row) plus the print precision of the dump
TOL_MW = 1e-4


def evaporator_draw(q_net: np.ndarray, q_hot: np.ndarray | None, cop_net: np.ndarray, cop_hot: np.ndarray | None) -> np.ndarray:
    """Heat taken from the source by both channels [MW]: output minus electricity."""
    q_net, cop_net = np.asarray(q_net, float), np.asarray(cop_net, float)
    draw = q_net * (1.0 - 1.0 / cop_net)
    if q_hot is not None and cop_hot is not None:
        draw = draw + np.asarray(q_hot, float) * (1.0 - 1.0 / np.asarray(cop_hot, float))
    return draw


def classify(draw: np.ndarray, limit: np.ndarray, tol: float = TOL_MW) -> dict[str, Any]:
    draw, limit = np.asarray(draw, float), np.asarray(limit, float)
    over = np.maximum(0.0, draw - limit)
    bad = over > tol
    return {
        "status": "source_fail" if bad.any() else "ok",
        "hours_over_limit": int(bad.sum()),
        "max_excess_MW": float(over.max()) if len(over) else 0.0,
        "over_GWh": float(over.sum()) / 1e3,
        "draw_GWh": float(draw.sum()) / 1e3,
        "limit_GWh": float(limit.sum()) / 1e3,
        "tolerance_MW": tol,
        "rule": "draw = Q_net*(1-1/COP_net) + Q_hot*(1-1/COP_hot) <= WRG(t)  (source heat, v14 A2)",
    }


def from_model(model) -> dict[str, dict[str, Any]]:
    """Check every heat pump that carries a WRG limit in a solved Pyomo model. {component: result}."""
    import pyomo.environ as pyo

    def val(x):
        v = pyo.value(x, exception=False)
        return 0.0 if v is None else float(v)

    out: dict[str, dict[str, Any]] = {}
    for name in dir(model):
        if not name.endswith("_wrg_limit"):
            continue
        comp = name[: -len("_wrg_limit")]
        T = list(model.t)
        q_net = np.array([val(getattr(model, f"{comp}_Q_wrg")[t]) for t in T])
        cop = np.array([val(getattr(model, f"{comp}_COP")[t]) for t in T])
        lim = np.array([val(getattr(model, f"{comp}_WRG_cap")[t]) for t in T])
        q_hot = cop_hot = None
        if hasattr(model, f"{comp}_Q_hot"):
            q_hot = np.array([val(getattr(model, f"{comp}_Q_hot")[t]) for t in T])
            cop_hot = np.array([val(getattr(model, f"{comp}_COP_hot")[t]) for t in T])
        res = classify(evaporator_draw(q_net, q_hot, cop, cop_hot), lim)
        res["hot_channel"] = q_hot is not None
        out[comp] = res
    return out


def merge_into_validation(run_dir: str | Path, results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Write `source_limit` into <run_dir>/validation.json; status -> source_fail if any hour exceeds the limit
    (an existing balance_fail is kept)."""
    run_dir = Path(run_dir)
    vj = run_dir / "validation.json"
    payload = json.loads(vj.read_text(encoding="utf-8")) if vj.exists() else {}
    failed = [c for c, r in results.items() if r["status"] == "source_fail"]
    payload["source_limit"] = {"status": "source_fail" if failed else "ok", "failed": failed, "components": results}
    if failed and payload.get("status") in (None, "linked", "ok"):
        payload["status"] = "source_fail"
    vj.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return payload
