"""v17 Teil 0: child of the no-solve builds. Same build + LP hash as v14_model_proof.child (the whole-file SHA-256 and the section hashes are
byte-for-byte the same stream), plus a digest per constraint label and per bound line, so that two builds can be compared ROW BY ROW
(v17 0.6: only the rows and bounds of the three feeder lines may change), and the text of the TES power rows (v17 0.2: power bound in the LP).

  python scripts/paper_2/v17_build_child.py child <result.json> <scenario_id>      (environment as v14_model_proof.env_of; V17_MAP_OUT = pickle of the row map)

Nothing is solved (CALION_BUILD_ONLY=1 is set by the driver). Not a model-code file.
"""
from __future__ import annotations

import hashlib
import os
import pickle
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v14_model_proof as P  # noqa: E402

_EXAMPLE_RE = re.compile(r"(tes\w*?)_(qc_lim|qd_lim|shared_port|p_coupling|soc_hi_0|soc_hi)\b")


def _h(s: str) -> bytes:
    return hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest()


class MapStream(P.HashStream):
    """HashStream + digest per constraint label (section s.t.) and per bound line (section bounds); objective digest; the integer sections as sets."""

    def __init__(self):
        super().__init__()
        self.rows: dict[str, bytes] = {}
        self.bounds: dict[str, bytes] = {}
        self.ints: set[str] = set()
        self.obj = hashlib.blake2b(digest_size=8)
        self._lab: str | None = None
        self._txt: list[str] = []
        self.examples: dict[str, list[str]] = {}

    def _flush(self):
        if self._lab is not None:
            txt = "\n".join(self._txt)
            self.rows[self._lab] = _h(txt)
            m = _EXAMPLE_RE.search(self._lab)
            if m:
                fam = f"{m.group(1)}_{m.group(2)}"
                ex = self.examples.setdefault(fam, [])
                if len(ex) < 2:
                    ex.append(f"{self._lab}  ::  " + " ".join(self._txt))
        self._lab, self._txt = None, []

    def _line(self, ln: str):
        super()._line(ln)                      # whole-file and section hashes: exactly as the proof of v14/v15
        sec = self.cur
        if ln in P.SECTIONS:
            self._flush()
            return
        if sec in ("min", "max", "minimize", "maximize", "head"):
            if ln:
                self.obj.update(ln.encode("utf-8"))
        elif sec == "s.t.":
            if not ln:
                self._flush()
            elif self._lab is None and ln.endswith(":"):
                self._lab = ln[:-1]
            else:
                self._txt.append(ln)
        elif sec == "bounds":
            if ln.strip():
                parts = ln.strip().split(" <= ")
                key = parts[1] if len(parts) == 3 else ln.strip().split(" ")[0] if len(parts) == 1 else parts[0]
                self.bounds[key] = _h(ln.strip())
        elif sec in ("binary", "general"):
            if ln.strip():
                self.ints.add(f"{sec}:{ln.strip()}")

    def finish(self) -> dict:
        r = super().finish()
        self._flush()
        r["n_rows"], r["n_bounds"] = len(self.rows), len(self.bounds)
        r["examples"] = self.examples
        out = os.environ.get("V17_MAP_OUT")
        if out:
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            with open(out, "wb") as fh:
                pickle.dump({"rows": self.rows, "bounds": self.bounds, "ints": self.ints, "obj": self.obj.hexdigest(), "sha256": r["sha256"]}, fh, protocol=4)
            r["map_file"] = out
        return r


P.HashStream = MapStream


def child_light(out_json: str, scenario: str):
    """Build only (no LP writer), then read the storage block of the built Pyomo model: fixed energy / volume / tank count / un-annualised CAPEX /
    connection power, and the right-hand side of the power rows qc_lim / qd_lim / shared_port for EVERY hour (these are the rows of the LP)."""
    import json
    import runpy
    sys.path.insert(0, str(P.ROOT))
    import pyomo.environ as pyo
    from pyomo.repn import generate_standard_repn
    import calion.run.solver as S
    orig, seen = S.build_model, []

    def _rhs(con):
        rep = generate_standard_repn(con.body, compute_values=True)
        c = float(rep.constant or 0.0)
        lo = None if con.lower is None else float(pyo.value(con.lower)) - c
        up = None if con.upper is None else float(pyo.value(con.upper)) - c
        return lo, up, {v.name: float(k) for v, k in zip(rep.linear_vars, rep.linear_coefs)}, c

    def patched(*a, **k):
        m = orig(*a, **k)
        if m is not None:
            info = {"tes": {}}
            for comp in ("tes_sb", "tes_main"):
                if not hasattr(m, f"{comp}_V_m3"):
                    continue
                g = lambda n: getattr(m, f"{comp}_{n}", None)          # noqa: E731
                t = {"V_m3": g("V_m3").value, "V_fixed": bool(g("V_m3").fixed), "cap_power_MW": g("cap_power").value,
                     "cap_power_fixed": bool(g("cap_power").fixed), "cap_power_ub": g("cap_power").ub,
                     "capex_raw_EUR": float(pyo.value(g("capex_raw"))) if g("capex_raw") is not None else None,
                     "n_tanks": float(pyo.value(g("n_tanks"))) if g("n_tanks") is not None else None,
                     "E_max_MWh": float(pyo.value(g("E_max_expr"))),
                     "has_p_coupling": g("p_coupling") is not None, "has_size_sel": g("size_sel") is not None}
                for nm in ("qc_lim", "qd_lim", "shared_port"):
                    c = g(nm)
                    if c is None:
                        continue
                    ups = []
                    for idx in c:
                        _lo, up, _lin, _c = _rhs(c[idx])
                        ups.append(up)
                    t[nm] = {"n_rows": len(ups), "rhs_min": min(ups), "rhs_max": max(ups)}
                soc = g("soc")
                if soc is not None:                                    # standing loss per hour = -(constant of the SOC row), fixed tank
                    ks = sorted(soc.keys())
                    _lo, _up, _lin, c0 = _rhs(soc[ks[1]])
                    t["soc_row_rhs"], t["soc_row_constant"] = _up, c0           # |rhs| = standing loss [MWh/h] of the surface model (dt = 1 h)
                info["tes"][comp] = t
            seen.append(info)
            Path(out_json).write_text(json.dumps({"status": "ok", "scenario": scenario, "light": seen}, indent=1), encoding="utf-8")
        return m

    S.build_model = patched
    sys.argv = ["scenario_runner", "-s", scenario, "-g", "1"]
    runpy.run_module("scripts.paper_2.scenario_runner", run_name="__main__")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        P.child(sys.argv[2], sys.argv[3])
        sys.exit(0)
    if len(sys.argv) > 1 and sys.argv[1] == "light":
        child_light(sys.argv[2], sys.argv[3])
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
