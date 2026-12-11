"""v14 A3: input series of the heat pump COP per stage (HK0, HK2, RL40, RL35) and network (SB, MM). No solver, no model build.

Runs scenario_runner with CALION_PRECOMPUTE_ONLY=1 (one process at a time) and reads the `cop_inputs` block of its report:
  network channel:  sink inlet = return series T_RL(t) of the stage, sink outlet = supply series T_VL(t)
  hot channel:      sink inlet = store bottom T_RL,ref + heat exchanger approach, sink outlet = 95 degC (store ceiling)
next to the COP the former constant sink inlet (60 degC SB / 50 degC MM, config Tsink_in_K) gave.
v15: MM is read from the prepared file with the strict loader limit; its heat pump is the air-source heat pump (source = outdoor temperature,
COP of Ruhnau et al. 2019); the series here are plant temperatures and the source series, no result of a run.

usage: python scripts/paper_2/v14_cop_inputs.py [out_dir]     -> <out_dir>/cop_eingang.md and cop_eingang.json
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "paper_2" / "agent_reports" / "v14" / "tables"
POINTS = (("SB", "HK0", "SB-S3-HK0"), ("SB", "HK2", "SB-S3-HK2"), ("SB", "HK2-RL40", "SB-S3-HK2RL40"), ("SB", "HK2-RL35", "SB-S3-HK2RL35"),
          ("MM", "HK0", "MM-S3-HK0"), ("MM", "HK2", "MM-S3-HK2"))


def precompute(scenario: str, work: Path) -> dict:
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CALION_PRECOMPUTE_ONLY="1", CALION_HP_DEFAULT_CHANNEL="off", CALION_NO_SOLFILES="1",
               CALION_OUT_BASE=str(work / scenario))
    # v15: the prepared MM input file (mm_prepare_inputs.py) has no gap left -> the strict loader limit applies to MM as well (no diagnostic lift).
    env.pop("CALION_DIAGNOSTIC_ALLOW_GAPS", None)
    for k in ("CALION_HORIZON_START", "CALION_HORIZON_END", "CALION_REF_TRL_C", "CALION_REF_TVL_AVG_C", "CALION_FIXED_DESIGN"):
        env.pop(k, None)
    out = subprocess.run([sys.executable, "-m", "scripts.paper_2.scenario_runner", "-s", scenario, "-g", "1"], cwd=ROOT, env=env,
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    line = next((l for l in (out.stdout + out.stderr).splitlines() if "PRECOMPUTE-ONLY:" in l), None)
    if line is None:
        raise RuntimeError(f"{scenario}: no precompute report\n{(out.stdout + out.stderr)[-1500:]}")
    return json.loads(line.split("PRECOMPUTE-ONLY: ", 1)[1])


def collect(work: Path) -> dict:
    res = {}
    for net, stage, scen in POINTS:
        pc = precompute(scen, work)
        res[f"{net} {stage}"] = {"scenario": scen, **pc["cop_inputs"], "T_RL_ref_C": pc["_refs"]["T_RL_ref_C"]}
    return res


def table(res: dict) -> str:
    f1 = lambda d: f"{d['mean']:.1f} ({d['min']:.1f} … {d['max']:.1f})"  # noqa: E731
    f2 = lambda d: f"{d['mean']:.2f} ({d['min']:.2f} … {d['max']:.2f})"  # noqa: E731
    L = ["| Netz, Stufe | Netzkanal: Senke ein (Rücklauf) °C | Senke aus (Vorlauf) °C | Quelle °C | COP vorher (Senke ein konstant) | COP neu | Heißkanal: Senke ein → aus °C | COP Heißkanal |",
         "|---|---|---|---|---|---|---|---|"]
    for k, r in res.items():
        hot = f"{r['hot_sink_in_C']:.1f} → {r['hot_sink_out_C']:.1f}" if "hot_cop" in r else "–"
        L.append(f"| {k} | {f1(r['net_sink_in_C'])} | {f1(r['net_sink_out_C'])} | {f1(r['source_C'])} | {f2(r['net_cop_constant_inlet'])}"
                 f" (Senke ein {r['constant_inlet_C']:.0f}) | {f2(r['net_cop'])} | {hot} | {f2(r['hot_cop']) if 'hot_cop' in r else '–'} |")
    return "\n".join(L)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="v14_cop_") as w:
        res = collect(Path(w))
    (out / "cop_eingang.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (out / "cop_eingang.md").write_text(table(res) + "\n", encoding="utf-8")
    print(table(res))
