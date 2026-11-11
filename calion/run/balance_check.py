"""System heat balance check R(t) (v12 B1, 2026-11-06).

    R(t) = sum generation - sum demand - sum pipe losses (supply + return) - sum dump - sum storage charge
           (storage discharge is part of generation: it sits on the same heat-out bus as the generators)

R < 0 means demand or losses were covered without any generation (phantom heat, v11-M1 / v12-M1).
A small positive R is expected: junctions without a heat balance lose energy where incoming and outgoing
pipes carry different dT Params (v12-M2, Stadtbach ~ +0.1 MW, conservative).

Two entry points, one formula and one classification:
  * balance_from_model(model)   -- solved Pyomo model; the terms are registered by
                                   constraint_builder.add_per_node_heat_balance as model._v12_balance_terms
  * balance_from_dump(run_dir)  -- a run directory (full_solution_dump.json + dispatch_hourly.csv).
  Both go through balance_spec -> compute_R (same terms, same formula); the spec is exported as balance_terms.json.
  Model time index is 1-based, dispatch_hourly.csv rows are 0-based (row i <-> t = i + 1).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

# Thresholds from the v12 task (Teil B1). Only ever tighten them, never loosen.
R_MIN_MW = -0.05            # any hour below -> phantom heat
ABS_R_MAX_MW = 0.5          # any hour with |R| above
ABS_SUM_FRAC = 0.002        # |sum R| above 0.2 % of the demand over the horizon


def classify(R: np.ndarray, demand_sum_mwh: float, dt_h: float = 1.0) -> dict[str, Any]:
    R = np.asarray(R, dtype=float)
    r_sum = float(R.sum() * dt_h)
    reasons = []
    if R.min() < R_MIN_MW:
        reasons.append(f"min R = {R.min():.4f} MW < {R_MIN_MW} MW")
    if np.abs(R).max() > ABS_R_MAX_MW:
        reasons.append(f"max |R| = {np.abs(R).max():.4f} MW > {ABS_R_MAX_MW} MW")
    if demand_sum_mwh > 0 and abs(r_sum) > ABS_SUM_FRAC * demand_sum_mwh:
        reasons.append(f"|sum R| = {abs(r_sum):.1f} MWh > {ABS_SUM_FRAC:.1%} of demand ({demand_sum_mwh:.1f} MWh)")
    return {
        "status": "balance_fail" if reasons else "ok",
        "reasons": reasons,
        "R_min_MW": float(R.min()),
        "R_max_MW": float(R.max()),
        "R_abs_max_MW": float(np.abs(R).max()),
        "R_sum_MWh": r_sum,
        "R_sum_pct_of_demand": (100.0 * r_sum / demand_sum_mwh) if demand_sum_mwh > 0 else None,
        "hours_R_below_min": int((R < R_MIN_MW).sum()),
        "hours_R_negative": int((R < 0.0).sum()),
        "demand_MWh": float(demand_sum_mwh),
        "thresholds": {"R_min_MW": R_MIN_MW, "abs_R_max_MW": ABS_R_MAX_MW, "abs_sum_frac_of_demand": ABS_SUM_FRAC},
        "formula": "R = gen - demand - pipe losses (supply+return) - dump - storage charge; R<0 = phantom heat",
    }


# ── One balance function, two value sources (v12, 2026-11-11, author) ──────────────────────────────────────────
# The terms are NOT listed by hand. constraint_builder registers every node heat-out (generators, storage
# discharge), heat-in (storage charge), node dump, pipe loss and node demand component as model._v12_balance_terms.
# balance_spec(model) decomposes each registered component into Var names x coefficients (an Expression term,
# e.g. a CHP's Q_th_useful = Q_th - Q_dump_chp, becomes two Vars) and is exported as balance_terms.json next to
# the run. compute_R(spec, series, T) evaluates the SAME spec from either a solved model or a dump.

_KINDS = ("gen", "store_in", "dump", "loss")


def _linear_parts(comp, t0):
    """[(var_name, coef, index_offset)] of comp[t0] (Var or linear Expression), from the expression tree."""
    import pyomo.environ as pyo
    from pyomo.core.expr.calculus.derivatives import Modes, differentiate
    from pyomo.core.expr.visitor import identify_variables

    if getattr(comp, "ctype", None) is pyo.Var:
        return [(comp.name, 1.0, 0)]
    e = comp[t0]
    e = e.expr if hasattr(e, "expr") else e
    vs = list(identify_variables(e, include_fixed=True))
    if not vs:
        return []
    coefs = differentiate(e, wrt_list=vs, mode=Modes.reverse_numeric)
    out = []
    for v, c in zip(vs, coefs):
        idx = v.index()
        off = (idx - t0) if isinstance(idx, (int, float)) and isinstance(t0, (int, float)) else 0
        out.append((v.parent_component().name, float(c), int(off)))
    return out


def balance_spec(model) -> dict[str, Any] | None:
    """Var-level balance spec from the registered node terms. None for a model without registered terms."""
    import pyomo.environ as pyo

    terms = getattr(model, "_v12_balance_terms", None)
    if not terms:
        return None
    T = list(model.t)
    t0 = T[len(T) // 2]
    spec: dict[str, Any] = {"version": 1, "T0": t0}
    for kind in _KINDS:
        parts = []
        for comp in terms[kind]:
            for name, coef, off in _linear_parts(comp, t0):
                parts.append({"var": name, "coef": coef, "offset": off, "term": comp.name})
        spec[kind] = parts
    # demand: per node the demand component (Param or Var) and its slack Var; the model-evaluated total demand
    # series is stored too, so a dump (which holds Vars only) uses exactly the model's demand
    dem = []
    for nid in terms.get("demand_nodes", []):
        pfx = nid.upper().replace("-", "_")
        q = getattr(model, f"{pfx}_Q_demand", None)
        if q is None:
            q = getattr(model, f"heatd_{nid}", None)
        sl = getattr(model, f"{pfx}_Q_demand_slack", None)
        dem.append({"node": nid, "q": q.name if q is not None else None, "slack": sl.name if sl is not None else None})
    spec["demand"] = dem

    def _v(x):
        v = pyo.value(x, exception=False)
        return 0.0 if v is None else float(v)
    spec["demand_series_MW"] = [_v(sum(f(model, t) for f in terms["demand"])) if terms["demand"] else 0.0
                                for t in T]
    return spec


def compute_R(spec: dict[str, Any], series, T: int, demand: np.ndarray | None = None,
              dt_h: float = 1.0) -> dict[str, Any]:
    """R(t) from a balance spec. `series(var_name) -> np.ndarray(T) or None` supplies the values (model or dump).
    demand: total node demand net of slack; default = the spec's model-evaluated demand_series_MW."""
    sums, missing = {}, set()
    for kind in _KINDS:
        acc = np.zeros(T)
        for p in spec.get(kind, []):
            a = series(p["var"])
            if a is None:
                missing.add(p["var"])
                continue
            if p.get("offset"):
                a = np.roll(a, -int(p["offset"]))
            acc += float(p["coef"]) * a
        sums[kind] = acc
    if demand is None:
        demand = np.asarray(spec["demand_series_MW"], dtype=float)
    R = sums["gen"] - demand - sums["loss"] - sums["dump"] - sums["store_in"]
    out = classify(R, float(demand.sum() * dt_h), dt_h)
    out.update(generation_MWh=float(sums["gen"].sum() * dt_h), loss_MWh=float(sums["loss"].sum() * dt_h),
               dump_MWh=float(sums["dump"].sum() * dt_h), storage_charge_MWh=float(sums["store_in"].sum() * dt_h),
               gen_terms=sorted({p["term"] for p in spec.get("gen", [])}),
               missing_vars=sorted(missing), R_MW=[float(x) for x in R])
    if missing:
        out["reasons"] = list(out["reasons"]) + [f"{len(missing)} spec var(s) missing in the value source"]
        out["status"] = "balance_fail"
    return out


def balance_from_model(model, dt_h: float = 1.0) -> dict[str, Any] | None:
    """R(t) from a solved model via balance_spec + compute_R. None for a non-network model."""
    import pyomo.environ as pyo

    spec = balance_spec(model)
    if spec is None:
        return None
    T = list(model.t)

    def series(name):
        c = model.find_component(name)
        if c is None:
            return None
        return np.array([float(pyo.value(c[t], exception=False) or 0.0) for t in T])

    out = compute_R(spec, series, len(T), dt_h=dt_h)
    out.update(source="model", spec=spec)
    return out


def load_spec(run_dir: str | Path) -> dict[str, Any] | None:
    p = Path(run_dir) / "balance_terms.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def balance_from_dump(run_dir: str | Path, spec: dict[str, Any] | None = None) -> dict[str, Any]:
    """R(t) from a run directory: values from full_solution_dump.json, terms from the run's own balance_terms.json
    (or an explicit spec, e.g. from a same-topology build for runs solved before the spec was exported). Demand =
    the spec's model-evaluated series when it has the run's length, else dispatch_hourly.csv Q_demand_total_MW
    minus the spec's slack Vars."""
    import pandas as pd

    run_dir = Path(run_dir)
    if spec is None:
        spec = load_spec(run_dir)
    if spec is None:
        raise FileNotFoundError(f"{run_dir}: no balance_terms.json and no spec given")
    v = json.loads((run_dir / "full_solution_dump.json").read_text(encoding="utf-8"))["vars"]
    disp = pd.read_csv(run_dir / "dispatch_hourly.csv")
    T = len(disp)

    def series(name):
        d = v.get(name)
        if not isinstance(d, dict):
            return None
        a = np.zeros(T)
        for k, x in d.items():
            i = int(k) - 1
            if 0 <= i < T:
                a[i] = float(x or 0.0)
        return a

    dem_spec = spec.get("demand_series_MW")
    if dem_spec is not None and len(dem_spec) == T:
        demand, dem_src = np.asarray(dem_spec, dtype=float), "spec (model-evaluated)"
    else:
        slack = np.zeros(T)
        for d in spec.get("demand", []):
            if d.get("slack"):
                a = series(d["slack"])
                if a is not None:
                    slack += a
        demand, dem_src = disp["Q_demand_total_MW"].to_numpy(dtype=float) - slack, "dispatch_hourly - slack"
    out = compute_R(spec, series, T, demand=demand)
    out.update(source="dump", demand_source=dem_src)
    return out


def merge_into_validation(run_dir: str | Path, result: dict[str, Any]) -> dict[str, Any]:
    """Write the check into <run_dir>/validation.json (key `system_balance`) and set the top-level status:
    'balance_fail' if the check fails; otherwise 'ok' unless an earlier gate already reported a warning."""
    run_dir = Path(run_dir)
    vj = run_dir / "validation.json"
    payload = json.loads(vj.read_text(encoding="utf-8")) if vj.exists() else {}
    stored = {k: val for k, val in result.items() if k not in ("R_MW", "spec")}
    payload["system_balance"] = stored
    if result["status"] == "balance_fail":
        payload["status"] = "balance_fail"
    elif payload.get("status") in (None, "linked", "ok"):
        payload["status"] = "ok"
    vj.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    if "R_MW" in result:
        (run_dir / "system_balance_hourly.json").write_text(json.dumps({"R_MW": result["R_MW"]}), encoding="utf-8")
    if result.get("spec"):
        (run_dir / "balance_terms.json").write_text(json.dumps(result["spec"]), encoding="utf-8")
    return payload
