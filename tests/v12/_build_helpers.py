"""Shared helpers of the v13.2 build-level tests: build-only subprocess probe (tests/v12/_build_probe.py), design dicts, cost
parameters. No solver, no licence."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "paper_2"))
sys.path.insert(0, str(ROOT))
import v12_eval as ev  # noqa: E402
from scripts.paper_2.scenario_runner import _read_storage_geometry_yaml  # noqa: E402

PROBE = ROOT / "tests" / "v12" / "_build_probe.py"
WEEK = ("2025-02-01 00:00", "2025-02-07 23:00")           # 168 h
WEEK_FACTOR = 168.0 / 8760.0
SB_HK0_REF_TRL = "61.53"                                   # year-mean measured return -> dT_TES 27.47 K (a week slice would shift it)


def probe(scen: str, design: dict, mode: str = "new", env: tuple[str, ...] = ()) -> dict:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "design.yaml"
        d.write_text(yaml.safe_dump(design), encoding="utf-8")
        r = subprocess.run([sys.executable, str(PROBE), scen, str(d), mode, *WEEK, *env], cwd=ROOT,
                           capture_output=True, text=True, timeout=900)
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith("RESULT ")]
    assert lines, (r.stdout[-1500:], r.stderr[-1500:])
    return json.loads(lines[-1][len("RESULT "):])


def design(hp, e, site="hub", **kw):
    d = {"run_id": "T", "hp_mw": float(hp), "ek_mw": 0.0, "tes_mwh": float(e), "tes_site": site}
    d.update(kw)
    return d


def econ(net: str, tes_key: str) -> dict:
    ep = ev.econ_params(net, tes_key)
    base = yaml.safe_load(open(ev.CFG[net], encoding="utf-8"))["assets"][tes_key]
    geo = _read_storage_geometry_yaml()
    return {"f": ev.anf(ep["i"], ep["n"]) + ep["om"], "alpha": float(base["alpha_tes_eur_per_m3"]), "beta": float(base["beta_tes_eur"]),
            "c0": float(geo["c0_eur"]), "v0": float(geo["v0_m3"]), "b": float(geo["exponent_b"])}


