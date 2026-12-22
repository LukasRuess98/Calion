"""v17 Teil 0.3 (no solver): which terms of the OBJECTIVE touch the storage? Build only, then read the objective of the built Pyomo model:
the linear coefficient of every variable of the storage block (Qc, Qd, E, V, cap_power, build, size selection) and the constant.

  python scripts/paper_2/v17_obj_child.py obj <result.json> <scenario_id>      (environment as v14_model_proof.env_of)

Not a model-code file; reads the model, changes nothing.
"""
from __future__ import annotations

import json
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def child_obj(out_json: str, scenario: str):
    sys.path.insert(0, str(ROOT))
    import pyomo.environ as pyo
    from pyomo.repn import generate_standard_repn
    import calion.run.solver as S
    orig = S.build_model

    def patched(*a, **k):
        m = orig(*a, **k)
        if m is not None:
            res = {"objectives": []}
            for o in m.component_objects(pyo.Objective, active=True):
                rep = generate_standard_repn(o.expr, compute_values=True, quadratic=False)
                fam: dict[str, dict] = {}
                for v, c in zip(rep.linear_vars, rep.linear_coefs):
                    nm = v.name
                    if re.search(r"tes_(sb|main)", nm):
                        key = re.sub(r"\[.*\]", "", nm)
                        f = fam.setdefault(key, {"n": 0, "coef_min": float(c), "coef_max": float(c)})
                        f["n"] += 1
                        f["coef_min"], f["coef_max"] = min(f["coef_min"], float(c)), max(f["coef_max"], float(c))
                res["objectives"].append({"name": o.name, "constant": float(rep.constant or 0.0), "n_linear": len(rep.linear_vars),
                                          "n_quadratic": len(rep.quadratic_vars or []), "tes_terms": fam})
            Path(out_json).write_text(json.dumps({"status": "ok", "scenario": scenario, "obj": res}, indent=1), encoding="utf-8")
        return m

    S.build_model = patched
    sys.argv = ["scenario_runner", "-s", scenario, "-g", "1"]
    runpy.run_module("scripts.paper_2.scenario_runner", run_name="__main__")


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "obj":
        child_obj(sys.argv[2], sys.argv[3])
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
