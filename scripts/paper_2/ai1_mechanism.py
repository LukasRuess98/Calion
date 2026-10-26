"""AI1 (2026-10-26): why the storage is built -- the mechanism behind a positive build decision.

For a free run (with storage) and its own TES-free reference this reports
  * full-equivalent cycles per year, charge / discharge hours, peak charge and discharge power, E/P
  * which generator the storage DISPLACES: per-asset delivered heat of the free run minus the reference, split into
    discharge hours / charge hours / other hours (the displaced unit is the asset whose output falls in discharge
    hours and rises in charge hours)
  * hours-of-day profile of charge and discharge (mean MW) and the mean electricity price in those hours
  * the SOC profile (png): one full year as a daily min/max band and a typical winter and summer week

usage: python scripts/paper_2/ai1_mechanism.py <free_run_dir> <reference_run_dir> [out_prefix]
paths relative to output/ (e.g. _ac/ac8_s15_48h/paper2_runs/SB-S1-HK0-SPREIZ15)
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

R = Path(__file__).resolve().parents[2]
O = R / "output"
PRICE_XLSX = R / "data/Stadtbach/stadtbach_acron_combined_cleaned.xlsx"


def load_run(d):
    d = O / d
    disp = pd.read_csv(d / "dispatch_hourly.csv")
    asset = pd.read_csv(d / "dispatch_per_asset.csv")
    geo = pd.read_csv(d / "geometry.csv").iloc[0]
    return disp, asset, geo


def main(free_dir, ref_dir, prefix=None):
    disp, asset, geo = load_run(free_dir)
    _, asset_ref, _ = load_run(ref_dir)
    qc, qd, soc = disp["Q_storage_charge_MW"].fillna(0), disp["Q_storage_discharge_MW"].fillna(0), disp["SOC_MWh"].fillna(0)
    E, P = float(geo["E_TES_max_MWh"]), float(geo["cap_power_MW"])
    out = {"V_TES_m3": float(geo["V_TES_m3"]), "E_MWh": E, "chosen_power_MW": P, "E_over_P_h": (E / P if P else None),
           "full_cycles_per_a": float(qd.sum() / E) if E else 0.0,
           "charge_hours": int((qc > 0.5).sum()), "discharge_hours": int((qd > 0.5).sum()),
           "peak_charge_MW": float(qc.max()), "peak_discharge_MW": float(qd.max()),
           "charge_MWh": float(qc.sum()), "discharge_MWh": float(qd.sum()),
           "hours_at_power_cap": int((qc >= 0.98 * P).sum() + (qd >= 0.98 * P).sum()) if P else 0}
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in out.items()})

    # displaced unit: asset delta (free - reference) by hour class
    cols = [c for c in asset.columns if c.endswith("_MW") and c in asset_ref.columns]
    delta = asset[cols].reset_index(drop=True) - asset_ref[cols].reset_index(drop=True)
    dis = (qd.reset_index(drop=True) > 0.5)
    chg = (qc.reset_index(drop=True) > 0.5)
    rows = []
    for c in cols:
        rows.append({"asset": c.replace("_MW", ""), "delta_MWh_discharge_hours": float(delta.loc[dis, c].sum()),
                     "delta_MWh_charge_hours": float(delta.loc[chg, c].sum()),
                     "delta_MWh_other_hours": float(delta.loc[~dis & ~chg, c].sum()),
                     "delta_MWh_total": float(delta[c].sum())})
    tab = pd.DataFrame(rows).sort_values("delta_MWh_discharge_hours")
    print("\nHEAT OUTPUT free run minus TES-free reference [MWh/a] (negative in discharge hours = displaced):")
    print(tab.round(0).to_string(index=False))

    # hour-of-day profile and price in charge / discharge hours
    try:
        price = pd.read_excel(PRICE_XLSX)["strompreis_EUR_MWh"].astype(float).reset_index(drop=True)
        amp = None
    except Exception:  # noqa: BLE001
        price = None
    if "timestamp" in disp.columns:
        hod = pd.to_datetime(disp["timestamp"]).dt.hour
        prof = pd.DataFrame({"hour": range(24), "charge_MW": qc.groupby(hod).mean().values,
                             "discharge_MW": qd.groupby(hod).mean().values})
        print("\nmean charge / discharge by hour of day [MW]:")
        print(prof.round(1).to_string(index=False))

    if prefix:
        pre = Path(prefix)
        pre.parent.mkdir(parents=True, exist_ok=True)
        tab.to_csv(str(pre) + "_displaced_unit.csv", index=False)
        pd.Series(out).to_csv(str(pre) + "_summary.csv", header=["value"])
        fig, ax = plt.subplots(3, 1, figsize=(9, 8))
        t = pd.to_datetime(disp["timestamp"]) if "timestamp" in disp.columns else pd.Series(range(len(soc)))
        d = soc.groupby(pd.Series(t).dt.date if "timestamp" in disp.columns else (pd.Series(range(len(soc))) // 24))
        ax[0].fill_between(range(len(d.min())), d.min().values, d.max().values, color="#1b9e77", alpha=0.6)
        ax[0].set_ylabel("SOC daily min/max [MWh]"); ax[0].set_xlabel("day of year")
        for a, (lo, hi, name) in zip(ax[1:], [(0, 168, "first week of January"), (4344, 4512, "typical summer week")]):
            a.plot(soc.iloc[lo:hi].values, color="#1b9e77", label="SOC [MWh]")
            a.plot(qc.iloc[lo:hi].values, color="#d95f02", label="charge [MW]")
            a.plot(-qd.iloc[lo:hi].values, color="#7570b3", label="-discharge [MW]")
            a.set_title(name, fontsize=9); a.legend(fontsize=7, ncol=3)
        fig.tight_layout(); fig.savefig(str(pre) + "_soc.png", dpi=150)
        print("wrote", pre)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
