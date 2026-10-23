"""AH4 (2026-10-23): exit threshold in EUR/m3 and the statement for the paper.

Inputs: the finished SB-S1 runs at the German tank price (c0 x2.0) over the connection-cost sweep, and the
tank-price brackets at 25 kEUR/MW (c0 x1.0 / x1.5 / x2.0).  Every storage-only interval uses the SHARED TES-free
reference (valid only for tank-price / connection-cost variants, see AH1) and the shared PIN0.

Reports
 1. per run: built V_TES, chosen power, E/P, cycles, EUR/m3 of the BUILT size, storage-only value interval
 2. price statement WITHOUT connection costs at the German price level (c0 x2.0, 0 kEUR/MW): is the storage value
    distinguishable from zero?
 3. exit threshold in EUR/m3 at 25 kEUR/MW (between the last price with a built storage and the first without),
    placed against the anchors: KWW 2026 Germany 530, Hamburg 453, Munich 337, Friedrichshafen 240, Haltikon 244.
    (Anchors in 2026 EUR from data_for_draft/assumptions.json V2e_tes_cost_source_table; the build years / country
    context of the Luechinger projects are documented in section 4ct.)

usage: python scripts/paper_2/ah4_threshold.py
"""
import csv
import json
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[2]
O = R / "output"
OUT = R / "docs/paper_2/submission_pack/02_tables/tab_AH4_exit_threshold.csv"
C0_BASE, V0, B = 2_500_000.0, 10_000.0, 0.70   # EUR at v0 = 10,000 m3, exponent
ANCHORS = {"KWW 2026 Germany (10,000 m3)": 530, "Hamburg": 453, "Munich": 337,
           "Friedrichshafen 1996": 240, "Haltikon CH": 244}
REF_CANDIDATES = ["_ac/ac3_s0free_notes/paper2_runs/SB-S0-HK0"]   # shared: tank-price / connection-cost variants only
RUNS = [  # (c0 scale, connection kEUR/MW, run dir)
    (2.0, 0, "_ac/ac7_c20_k000/paper2_runs/SB-S1-HK0"),
    (2.0, 10, "_ac/ac7_c20_k010/paper2_runs/SB-S1-HK0"),
    (2.0, 25, "_ac/ac6_c20_k025/paper2_runs/SB-S1-HK0"),
    (2.0, 50, "_ac/ac6_c20_k050/paper2_runs/SB-S1-HK0"),
    (2.0, 100, "_ac/ac7_c20_k100/paper2_runs/SB-S1-HK0"),
    (1.0, 25, "_ac/ac7_c10_k025/paper2_runs/SB-S1-HK0"),
    (1.5, 25, "_ac/ac7_c15_k025/paper2_runs/SB-S1-HK0"),
]


def load(d):
    d = O / d
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    ub, gap = float(m["obj_eur"]), float(m.get("mip_gap") or 0.0)
    g = list(csv.DictReader(open(d / "geometry.csv")))[0]
    disp = pd.read_csv(d / "dispatch_hourly.csv")
    qd = float(disp["Q_storage_discharge_MW"].fillna(0).sum()) if "Q_storage_discharge_MW" in disp else 0.0
    V, E, P = float(g["V_TES_m3"]), float(g["E_TES_max_MWh"]), float(g["cap_power_MW"])
    n = int(float(g.get("n_tanks") or 0))
    return dict(ub=ub, lb=ub * (1 - gap), gap=100 * gap, V=V, E=E, P=P, n=n, status=m.get("status"),
                cycles=(qd / E if E > 0 else 0.0))


def eur_per_m3(V, n, scale):
    if V <= 0 or n <= 0:
        return None
    return n * C0_BASE * scale * ((V / n) / V0) ** B / V


def main():
    ref = next((load(d) for d in REF_CANDIDATES if (O / d / "meta.json").exists()), None)
    if ref is None:
        raise SystemExit("shared TES-free reference missing")
    rows = []
    for scale, k, d in RUNS:
        if not (O / d / "meta.json").exists():
            continue
        F = load(d)
        lo = max(0.0, ref["lb"] - F["ub"]); hi = ref["ub"] - F["lb"]
        rows.append({"c0_scale": scale, "tank_price_anchor_eur_m3_at_10000": 250 * scale, "connection_kEUR_per_MW": k,
                     "V_TES_m3": F["V"], "vessels": F["n"], "chosen_power_MW": F["P"],
                     "E_over_P_h": None if F["P"] <= 0 else round(F["E"] / F["P"], 2),
                     "full_cycles_per_a": round(F["cycles"], 1),
                     "eur_per_m3_built": None if eur_per_m3(F["V"], F["n"], scale) is None else round(eur_per_m3(F["V"], F["n"], scale), 1),
                     "storage_only_lo_eur_a": round(lo), "storage_only_hi_eur_a": round(hi),
                     "gap_pct": round(F["gap"], 4), "status": F["status"], "run": d.split("/")[1],
                     "reference": "shared TES-free reference (tank-price / connection-cost variants only)"})
    if not rows:
        print("no finished run yet"); return
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(f"c0 x{r['c0_scale']} ({r['tank_price_anchor_eur_m3_at_10000']:.0f} EUR/m3 @10,000), conn {r['connection_kEUR_per_MW']:>3} kEUR/MW: "
              f"V={r['V_TES_m3']:>8,.0f} m3  P={r['chosen_power_MW']:5.1f} MW  E/P={r['E_over_P_h']}  cycles={r['full_cycles_per_a']}  "
              f"built {r['eur_per_m3_built']} EUR/m3  storage-only [{r['storage_only_lo_eur_a']:,}; {r['storage_only_hi_eur_a']:,}]")
    # 2. German price, no connection cost
    z = [r for r in rows if r["c0_scale"] == 2.0 and r["connection_kEUR_per_MW"] == 0]
    if z:
        r = z[0]
        verdict = ("INDISTINGUISHABLE from zero" if r["storage_only_lo_eur_a"] == 0 else
                   f"clearly positive (lower bound {r['storage_only_lo_eur_a']:,} EUR/a)")
        print(f"\nGERMAN PRICE WITHOUT CONNECTION COST: storage-only value [{r['storage_only_lo_eur_a']:,}; "
              f"{r['storage_only_hi_eur_a']:,}] EUR/a -> {verdict}.")
    # 3. exit threshold at 25 kEUR/MW in EUR/m3
    t = sorted([r for r in rows if r["connection_kEUR_per_MW"] == 25], key=lambda r: r["c0_scale"])
    if len(t) >= 2:
        built = [r for r in t if r["V_TES_m3"] > 0]
        none = [r for r in t if r["V_TES_m3"] == 0]
        if built and none:
            a = max(r["tank_price_anchor_eur_m3_at_10000"] for r in built)
            b = min(r["tank_price_anchor_eur_m3_at_10000"] for r in none if r["tank_price_anchor_eur_m3_at_10000"] > a)
            print(f"\nEXIT THRESHOLD at 25 kEUR/MW connection: storage built up to {a:.0f} EUR/m3, not at {b:.0f} EUR/m3 "
                  f"(anchor price at 10,000 m3).")
            for name, v in ANCHORS.items():
                side = "BELOW the threshold (storage would be built)" if v <= a else (
                    "ABOVE the threshold (no storage)" if v >= b else "inside the bracket")
                print(f"  {name:32s} {v:>4} EUR/m3: {side}")
        elif built:
            print("\nstorage built at all tested tank prices at 25 kEUR/MW: exit threshold above",
                  max(r["tank_price_anchor_eur_m3_at_10000"] for r in built), "EUR/m3")
        else:
            print("\nno storage built at any tested tank price at 25 kEUR/MW: exit threshold below",
                  min(r["tank_price_anchor_eur_m3_at_10000"] for r in t), "EUR/m3")


if __name__ == "__main__":
    main()
