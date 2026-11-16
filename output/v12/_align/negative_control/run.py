"""Negative control (2026-11-16): the alignment probe with the OLD _coerce_profile_dict (pre-fix, monkeypatched in this
process only) must FAIL on the network temperatures. SB-S3-HK0, Weg-AB February block."""
import os, sys, psutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
psutil.Process().cpu_affinity([32])
out = ROOT / "output/v12/_align/negative_control"
os.environ.update(PYTHONIOENCODING="utf-8", CALION_ALIGN_PROBE=str(out / "SB-S3-HK0_block_feb_OLD.json"), CALION_BUILD_ONLY="1",
                  CALION_NO_SOLFILES="1", CALION_HP_DEFAULT_CHANNEL="off", CALION_OUT_BASE=str(out / "out"),
                  CALION_FIXED_DESIGN="output/v12/_designs/SB-HK0-WP8-T146-source.yaml",
                  CALION_HORIZON_START="2025-02-01 00:00", CALION_HORIZON_END="2025-03-07 23:00", CALION_DEMAND_CHARGE_OFF="1",
                  CALION_PEAK_CAP_MW="1000", CALION_REF_TRL_C="50", CALION_REF_TVL_AVG_C="80")
import calion.models.network_manager as nm

def _old(self, profile, time_set, default_value):          # verbatim pre-fix logic
    if not isinstance(profile, dict):
        return {t: float(default_value) for t in time_set}
    out = {}
    for idx, t in enumerate(time_set):
        value = None
        for cand in (t, str(t), idx, str(idx), idx + 1, str(idx + 1)):
            if cand in profile:
                value = profile[cand]
                break
        if value is None:
            value = default_value
        out[t] = float(value)
    return out

for name in dir(nm):
    cls = getattr(nm, name)
    if isinstance(cls, type) and hasattr(cls, "_coerce_profile_dict"):
        cls._coerce_profile_dict = _old
import scripts.paper_2.scenario_runner as sr
sr.run_all_scenarios(scenario_ids=["SB-S3-HK0"], gurobi_threads=1)
