"""v12 (2026-11-16): quick test before Stufe 1c -- February block of SB-HK2-WP0-T0 with the _coerce_profile_dict fix.
Same block as weg_ab month 2 (window 2025-02-01 .. 2025-03-07 23:00, cap 0.25 MW, demand charge off, full-year refs)."""
import json, sys
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from scripts.paper_2.v12.decompose import run_block
refs = json.loads(sys.argv[1])
design = ROOT / "output/v12/_designs/SB-HK2-WP0-T0-none.yaml"
d = dict(__import__("yaml").safe_load(design.read_text(encoding="utf-8")), run_id="FEBTEST-m02")
dp = ROOT / "output/v12/_febtest/FEBTEST-m02.yaml"
dp.write_text(__import__("yaml").safe_dump(d), encoding="utf-8")
job = dict(cap=0.25, month=2, start="2025-02-01 00:00", end="2025-03-07 23:00", out=str(ROOT / "output/v12/_febtest/m02"),
           run_id="FEBTEST-m02", design=str(dp), soc={"CALION_MIPFOCUS": "1"})
bargs = SimpleNamespace(scenario="SB-S0-HK2", gap=1e-4, timelimit=3600, threads=16, ref_trl=refs["T_RL_ref_C"],
                        ref_tvl=refs["T_VL_mean_C"])
r = run_block(job, bargs, [list(range(16, 32))])
print("FEBTEST", json.dumps({k: r.get(k) for k in ("status", "obj", "gap", "solve_s")}), flush=True)
