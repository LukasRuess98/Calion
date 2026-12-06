"""Build-only probe for the v13.2 tests (NO solve, NO Gurobi licence): builds the real Paper-2 model of one scenario with a
fixed design and prints one `RESULT {json}` line with the TES values that matter (cap_power, tank capex, V) and the
objective's constant/linear part (generate_standard_repn on the active objective, fixed variables folded into the constant).

usage: python tests/v12/_build_probe.py <scenario_id> <design.yaml> <new|legacy> <horizon_start|-> <horizon_end|-> [ENV=VAL ...]

`legacy` rebuilds the SAME model with the pre-v13.2 tank price (cost_model forced to "linear" in GeometricStorageBlock, i.e.
alpha*V + beta*N), so the objective difference of the two builds is exactly the change of the tank-price path.
Run in a subprocess by the tests so that monkeypatching and env never leak into the pytest process.
"""
from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

scen, design, mode, h0, h1, *extra = sys.argv[1:]
tmp = tempfile.mkdtemp(prefix="v13_2_probe_")
os.environ.update(CALION_FIXED_DESIGN=design, CALION_BUILD_ONLY="1", CALION_NO_SOLFILES="1",
                  CALION_HP_DEFAULT_CHANNEL="off", CALION_OUT_BASE=tmp, PYTHONIOENCODING="utf-8")
if scen.startswith("MM"):          # v14 A1/A6: build only, no solve -> the loader's missing-hours limit may be lifted (Memmingen consumer gaps are open)
    os.environ["CALION_DIAGNOSTIC_ALLOW_GAPS"] = "1"
for kv in extra:
    k, v = kv.split("=", 1)
    os.environ[k] = v
if h0 != "-":
    os.environ["CALION_HORIZON_START"], os.environ["CALION_HORIZON_END"] = h0, h1
logging.disable(logging.CRITICAL)

import pyomo.environ as pyo  # noqa: E402
from pyomo.repn import generate_standard_repn  # noqa: E402

import calion.models.blocks.geometric_storage as GS  # noqa: E402
import calion.run.solver as S  # noqa: E402

if mode == "legacy":
    _orig_init = GS.GeometricStorageBlock.__init__

    def _init_linear(self, *a, **k):
        k["cost_model"] = "linear"
        _orig_init(self, *a, **k)
    GS.GeometricStorageBlock.__init__ = _init_linear

cap: dict = {}
_orig_build = S.build_model


def _capture(*a, **k):
    m = _orig_build(*a, **k)
    cap["m"] = m
    return m


S.build_model = _capture
out: dict = {}
try:
    from scripts.paper_2.scenario_runner import run_all_scenarios
    run_all_scenarios(scenario_ids=[scen], dry_run=False, force_rerun=False, gurobi_threads=1)
except Exception as exc:                                    # ValueError of a refused design etc.
    out["exception"] = f"{type(exc).__name__}: {exc}"
m = cap.get("m")
if m is not None:
    for name in ("tes_sb", "tes_main"):
        for suf in ("cap_power", "capex_raw", "V_m3"):
            c = getattr(m, f"{name}_{suf}", None)
            if c is not None:
                out[f"{name}_{suf}"] = float(pyo.value(c))
    obj = next(m.component_objects(pyo.Objective, active=True))
    rp = generate_standard_repn(obj.expr, compute_values=True, quadratic=True)
    out.update(obj_constant=float(rp.constant), n_lin=len(rp.linear_vars), lin_coef_sum=float(sum(rp.linear_coefs)))
print("RESULT " + json.dumps(out))
