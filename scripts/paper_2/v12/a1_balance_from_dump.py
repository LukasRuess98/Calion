"""v12 A1: hourly system balance R(t) of a run directory -- thin wrapper around calion.run.balance_check.

Since 2026-11-11 (author) this script and validation.json use the SAME function (balance_check.compute_R) and the
SAME terms: the node heat-out / heat-in / dump / loss / demand components the model registers at build time,
exported per run as balance_terms.json. No hand-listed generator names any more (the old list missed the HP
hot-charging channel and showed R = -Qc in every charge hour).

Runs solved before balance_terms.json existed: pass --spec <balance_terms.json> from a run of the same topology
(e.g. a 48 h build of the same scenario; the Var names do not depend on the horizon). Demand then comes from
dispatch_hourly.csv minus the spec's slack Vars.
usage: python a1_balance_from_dump.py <run_dir> [--spec balance_terms.json] [--json out.json]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from calion.run.balance_check import balance_from_dump  # noqa: E402

SHOW = ("status", "reasons", "R_sum_MWh", "R_min_MW", "R_max_MW", "R_abs_max_MW", "hours_R_below_min",
        "hours_R_negative", "demand_MWh", "generation_MWh", "loss_MWh", "dump_MWh", "storage_charge_MWh",
        "demand_source", "missing_vars", "gen_terms")


def balance(run_dir, spec_path=None):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8")) if spec_path else None
    return balance_from_dump(run_dir, spec=spec)


if __name__ == "__main__":
    a = sys.argv[1:]
    sp = a[a.index("--spec") + 1] if "--spec" in a else None
    o = balance(a[0], sp)
    for k in SHOW:
        x = o.get(k)
        print(f"{k:22s} {x if isinstance(x, (list, str)) or x is None else round(float(x), 4)}")
    if "--json" in a:
        json.dump({k: v for k, v in o.items()}, open(a[a.index("--json") + 1], "w"), indent=1)
