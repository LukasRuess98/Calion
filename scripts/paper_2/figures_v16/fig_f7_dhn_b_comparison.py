"""F7 DHN-B and comparison with DHN-A (190 mm, 3 panels). No solver, nothing typed in (R1).

(a) DHN-B, hub TES 14 MWh, without HP: storage value S_T for a minimum load of the gas boiler of 0 / 10 (base) / 25 % of its capacity, measured and lowered supply, 45 °C return.
(b) DHN-B, same store: demand of the consumers filled from a profile (only these hours) 30 % lower / base / 30 % higher.
(c) per MWh of storage capacity: S_T / E at the hub for DHN-A (146 MWh) and DHN-B (14 MWh), without and with HP.
Sources: v15/tables/mm_minlast_0_10_25.csv, v15/tables/mm_sens30.csv, v15/tables/sb_gegen_mm.csv (columns S_T already per MWh of capacity). Filled = interval excludes zero,
hollow = not resolved (R3). Numbers rounded outward (v16.1 rule 3). usage: python scripts/paper_2/figures_v16/fig_f7_dhn_b_comparison.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _data_v16 as dv  # noqa: E402
import _style_v16 as st  # noqa: E402
from matplotlib.gridspec import GridSpec  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

NL = chr(10)
NAME1 = {"HK0": "measured", "HK2": "lowered supply, 45 °C return"}
NAME2 = {"HK0": "measured", "HK2": "lowered supply, 45 °C return"}
DHN_A_COL, DHN_B_COL = st.STORAGE, "#0A5C4A"
T_ML, T_SENS, T_CMP = "v15/tables/mm_minlast_0_10_25.csv", "v15/tables/mm_sens30.csv", "v15/tables/sb_gegen_mm.csv"


def rd(name: str) -> pd.DataFrame:
    return pd.read_csv(dv.V15_TABLES / name, encoding="utf-8", encoding_errors="replace")


def lab(ax, x, lo, hi, nd=0):
    a, b = st.fmt_iv(lo, hi, nd, sign=True).split(" to ")
    up = (hi + lo) > 0
    ax.annotate(a + NL + "to " + b, (x, hi if up else lo), xytext=(0, 2.5 if up else -2.5), textcoords="offset points", ha="center", va="bottom" if up else "top",
                fontsize=st.FS_NOTE, color=st.INK, linespacing=1.05, annotation_clip=False, zorder=6, bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none"))


def build():
    family = st.apply("serif")
    dv.load_runs()                                                                         # R2: aborts if any run has another status
    fd = dv.FigData("F7")
    ml, se, cp = rd("mm_minlast_0_10_25.csv"), rd("mm_sens30.csv"), rd("sb_gegen_mm.csv")
    assert ml["missing"].isna().all() and (se["status"] == "ok").all() and (cp["SB_status"] == "ok")[cp.site == "hub"].all() and (cp["MM_status"] == "ok")[cp.site == "hub"].all()
    fig = st.new_figure(190, 140)
    gs = GridSpec(2, 2, figure=fig, left=0.085, right=0.992, top=0.945, bottom=0.10, hspace=0.62, wspace=0.26, height_ratios=[1.0, 0.95])
    axa, axb, axc = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])

    def group_panel(ax, panel, df, key, variants, vlabel, src, title, xlabel):
        st.style_axes(ax)
        st.zero_line(ax)
        ticks, tl = [], []
        for g, lvl in enumerate(("HK0", "HK2")):
            g0 = g * 3.7
            for j, v in enumerate(variants):
                r = df[(df.HK == lvl) & (df[key] == v)].iloc[0]
                lo, hi = r.S_T_lo / 1e3, r.S_T_hi / 1e3
                x = g0 + j
                st.interval_bar(ax, x, lo, hi, st.STORAGE, width=0.78, resolved=dv.verdict(lo, hi) == "resolved", min_h=0.5)
                lab(ax, x, lo, hi)
                fd.add(panel, "storage value S_T, hub TES 14 MWh", f"{NAME1[lvl]}, {vlabel[v]}", lo, hi, nd=0, unit="kEUR/a", verdict_=dv.verdict(lo, hi), source_file=src,
                       source_sel=f"HK={lvl}, {key}={v}", source_col="S_T_lo / S_T_hi (EUR, /1e3)")
                ticks.append(x)
                tl.append(vlabel[v])
            ax.text(g0 + (len(variants) - 1) / 2, -0.17, NAME2[lvl], transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=st.FS_LABEL, color=st.INK)
        ax.set_xticks(ticks, tl)
        ax.tick_params(axis="x", length=0, pad=3, labelsize=st.FS_NOTE)
        ax.set_xlim(-0.7, 3.7 + len(variants) - 1 + 0.7)
        ax.set_ylabel("Storage value S$_T$ [k€/a]")
        st.panel_label(ax, panel, title, y=1.05)

    group_panel(axa, "a", ml, "min_load_pct", (0, 10, 25), {0: "0 %", 10: "10 %" + NL + "(base)", 25: "25 %"}, T_ML,
                "DHN-B: minimum load of the gas boiler, % of its capacity", "")
    group_panel(axb, "b", se, "variant", ("minus30", "base", "plus30"), {"minus30": "−30 %", "base": "base", "plus30": "+30 %"}, T_SENS,
                "DHN-B: demand of the consumers filled from a profile", "")
    axa.set_ylim(-35, 95)
    axb.set_ylim(-12, 32)

    # ── (c) per MWh of capacity ──────────────────────────────────────────────────
    st.style_axes(axc)
    st.zero_line(axc)
    hub = cp[cp.site == "hub"]
    ENDS = {"SB": pd.read_csv(dv.V14_TABLES / "endtabelle.csv", encoding="utf-8", encoding_errors="replace").set_index(["HK", "site", "WP_MW"]),
            "MM": rd("endtabelle_mm.csv").set_index(["HK", "site", "WP_MW"])}
    WPS = {"SB": (0, 8), "MM": (0, 1)}
    ticks, tl = [], []
    gi = 0
    for lvl in ("HK0", "HK2"):
        for wp_i in range(2):
            r = hub[(hub.HK == lvl)].iloc[wp_i]
            wp_name = "without HP" if wp_i == 0 else "with HP"
            assert ("ohne" in str(r.WP)) == (wp_i == 0)
            g0 = gi * 2.1
            for j, (net, col, pre, ename) in enumerate((("DHN-A", DHN_A_COL, "SB", "146 MWh"), ("DHN-B", DHN_B_COL, "MM", "14 MWh"))):
                lo, hi = float(r[f"{pre}_S_T_lo"]), float(r[f"{pre}_S_T_hi"])                      # per MWh of capacity, EUR/(MWh a)
                e_row = ENDS[pre].loc[(lvl, "hub", WPS[pre][wp_i])]                                # cross-check: per-MWh column x capacity = S_T of the end table
                assert abs(lo * float(r[f"{pre}_E"]) - e_row.S_T_lo / 1e3 * 1e3) < 1.0 and abs(float(r[f"{pre}_E"]) - e_row.E_MWh) < 1e-9
                x = g0 + j * 0.9
                st.interval_bar(axc, x, lo, hi, col, width=0.8, resolved=dv.verdict(lo, hi) == "resolved", min_h=15)
                lab(axc, x, lo, hi)
                fd.add("c", f"storage value per MWh of capacity, {net} ({ename})", f"{NAME1[lvl]}, hub, {wp_name}", lo, hi, nd=0, unit="EUR/(MWh a)", verdict_=dv.verdict(lo, hi),
                       source_file=T_CMP, source_sel=f"HK={lvl}, site=hub, {wp_name}", source_col=f"{pre}_S_T_lo / {pre}_S_T_hi (per MWh of capacity)")
            ticks.append(g0 + 0.45)
            tl.append(wp_name)
            gi += 1
        axc.text((gi - 1) * 2.1 - 1.05 + 0.45 + 0.0, -0.115, NAME2[lvl], transform=axc.get_xaxis_transform(), ha="center", va="top", fontsize=st.FS_LABEL, color=st.INK)
        gi += 0.4
    axc.set_xticks(ticks, tl)
    axc.tick_params(axis="x", length=0, pad=3, labelsize=st.FS_NOTE)
    axc.set_xlim(-0.8, gi * 2.1 - 1.0)
    axc.set_ylim(-250, 2950)
    axc.set_ylabel("Storage value per MWh" + NL + "of capacity [€/(MWh·a)]")
    axc.legend(handles=[Patch(facecolor=DHN_A_COL, edgecolor=DHN_A_COL, label="DHN-A, hub TES 146 MWh"), Patch(facecolor=DHN_B_COL, edgecolor=DHN_B_COL, label="DHN-B, hub TES 14 MWh")],
               loc="upper left", ncol=1, handlelength=1.2, borderaxespad=0.2, frameon=False)
    st.panel_label(axc, "c", "Storage value per MWh of capacity at the hub, DHN-A and DHN-B", y=1.05)
    paths = st.save_figure(fig, 7, "dhn_b_comparison")
    return family, paths, fd.write()


if __name__ == "__main__":
    fam, paths, csv = build()
    print(f"font {fam}: {len(paths)} files, data {csv.name}")
