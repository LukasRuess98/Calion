"""F4 Hub TES value, DHN-A (190 mm, 2 panels). Sources: v14/tables/endtabelle.csv (hub rows, WP 0 and 8), v16/tables/teilabsicherung.csv. No solver, nothing typed in (R1).

(a) per level (measured, lowered supply with 45 degC return, lowered supply with 35 degC return) and HP case: operating value B (interval bar), annuities A_tank and A_conn (stacked
    negative bar), S_T = B - A_tank - A_conn (interval with the verdict). Tick text: S_T interval and the break-even tank price as a multiple of the assumed price.
(b) partial hedging with the SAME design (v16.1 point 6): change of total annualised cost of the lowered-supply levels against measured, without storage and with the hub TES on
    BOTH sides, without HP and with HP. (The second definition, hub TES against measured without storage, is only in the table.)

Numbers shown are rounded outward (v16.1 rule 3). usage: python scripts/paper_2/figures_v16/fig_f4_hub_tes_value.py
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
from matplotlib.patches import Patch, Rectangle  # noqa: E402

NL = chr(10)
LEVELS = ("HK0", "HK2", "HK2RL35")
NAME = {"HK0": "measured", "HK2": "lowered supply," + NL + "45 °C return", "HK2RL35": "lowered supply," + NL + "35 °C return"}
NAME1 = {"HK0": "measured", "HK2": "lowered supply, 45 °C return", "HK2RL35": "lowered supply, 35 °C return"}
SRC_END, SRC_TA = "v14/tables/endtabelle.csv", "v16/tables/teilabsicherung.csv"
B_LIGHT = "#A2D7CB"       # tint of the storage green for the operating value (solid colour, no transparency in the PDF)
TA_LEVEL = {"lowered supply": "HK2", "lowered supply, 40 C return": "HK2RL40", "lowered supply, 35 C return": "HK2RL35"}


def build():
    family = st.apply("serif")
    runs = dv.load_runs()                                                         # R2
    end = pd.read_csv(dv.V14_TABLES / "endtabelle.csv")
    end = end[(end.site == "hub")].set_index(["HK", "WP_MW"])
    ta = pd.read_csv(dv.V16_TABLES / "teilabsicherung.csv")
    fd = dv.FigData("F4")
    fig = st.new_figure(190, 122)
    gs = GridSpec(2, 1, figure=fig, left=0.085, right=0.992, top=0.945, bottom=0.095, hspace=0.62, height_ratios=[1.28, 1.0])
    axa, axb = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    # ── (a) ─────────────────────────────────────────────────────────────────────
    st.style_axes(axa)
    st.zero_line(axa)
    ticks, tick_lab = [], []
    centres = []
    for g, lvl in enumerate(LEVELS):
        g0 = g * 3.7
        for s_i, wp in enumerate((0, 8)):
            r = end.loc[(lvl, wp)]
            assert r["status"] == "ok" and runs.loc[r["id"], "point_status"] in dv.OK_STATUS      # R2
            b0 = g0 + s_i * 1.75
            xB, xA, xS = b0, b0 + 0.40, b0 + 0.80
            blo, bhi = r.B_lo / 1e3, r.B_hi / 1e3
            at, ac = r.A_tank_EUR / 1e3, r.A_conn_EUR / 1e3
            slo, shi = r.S_T_lo / 1e3, r.S_T_hi / 1e3
            res = dv.verdict(slo, shi) == "resolved"
            st.interval_bar(axa, xB, blo, bhi, B_LIGHT, width=0.34, resolved=True, min_h=6)
            axa.add_patch(Rectangle((xA - 0.17, -at), 0.34, at, facecolor=st.REF, edgecolor=st.REF, linewidth=0.6, zorder=4))
            axa.add_patch(Rectangle((xA - 0.17, -at - ac), 0.34, ac, facecolor=st.WORSE_LIGHT, edgecolor=st.WORSE, linewidth=0.6, zorder=4))
            st.interval_bar(axa, xS, slo, shi, st.STORAGE, width=0.34, resolved=res, min_h=6)
            be_lo, be_hi = r.breakeven_lo / r.tank_EUR_per_m3, r.breakeven_hi / r.tank_EUR_per_m3
            be_txt = f"{np.floor(be_lo * 10) / 10:.1f} to {np.ceil(be_hi * 10) / 10:.1f}"
            lab = "with HP" if wp else "without HP"
            ticks.append(b0 + 0.40)
            tick_lab.append(f"{lab}{NL}S$_T$ {st.fmt_iv(slo, shi, 0, sign=True)}{NL}break-even ×{be_txt}")
            src = dict(source_file=SRC_END, source_sel=f"HK={lvl}, site=hub, WP_MW={wp}")
            x = f"{NAME1[lvl]}, {lab}"
            fd.add("a", "operating value B", x, blo, hi=bhi, nd=0, unit="kEUR/a", verdict_="", source_col="B_lo / B_hi (EUR, /1e3)", **src)
            fd.add("a", "annuity of the tank A_tank", x, value=-at, unit="kEUR/a", source_col="A_tank_EUR (/1e3, drawn negative)", **src)
            fd.add("a", "annuity of the connection A_conn", x, value=-ac, unit="kEUR/a", source_col="A_conn_EUR (/1e3, drawn negative)", **src)
            fd.add("a", "storage value S_T", x, slo, shi, nd=0, unit="kEUR/a", verdict_=dv.verdict(slo, shi), source_col="S_T_lo / S_T_hi (EUR, /1e3)", **src)
            fd.add("a", "break-even tank price / assumed", x, be_lo, be_hi, nd=1, unit="-", source_col="breakeven_lo/hi divided by tank_EUR_per_m3", **src)
        centres.append((g0 + 0.40 + g0 + 1.75 + 0.40) / 2)
        e, v = float(end.loc[(lvl, 0)].E_MWh), float(end.loc[(lvl, 0)].V_m3)
        axa.text(centres[-1], -0.225, f"{NAME1[lvl]}{NL}hub TES {st.storage_label(e, v)}", transform=axa.get_xaxis_transform(), ha="center", va="top", fontsize=st.FS_LABEL, color=st.INK)
    axa.set_xticks(ticks, tick_lab)
    axa.tick_params(axis="x", length=0, pad=3, labelsize=st.FS_NOTE)
    axa.set_xlim(-0.55, 2 * 3.7 + 1.75 + 1.4)
    axa.set_ylim(-250, 720)
    axa.set_ylabel("Storage value [k€/a]")
    axa.legend(handles=[Patch(facecolor=B_LIGHT, edgecolor=B_LIGHT, label="operating value B"), Patch(facecolor=st.REF, edgecolor=st.REF, label="annuity of the tank"),
                        Patch(facecolor=st.WORSE_LIGHT, edgecolor=st.WORSE, label="annuity of the connection"),
                        Patch(facecolor=st.STORAGE, edgecolor=st.STORAGE, label="storage value S$_T$ = B − annuities")],
               loc="upper right", ncol=2, handlelength=1.2, handleheight=0.9, borderaxespad=0.2, frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, columnspacing=1.0)
    st.panel_label(axa, "a", "Hub TES, 146 MWh: value, annuities and break-even tank price")

    # ── (b) partial hedging, same design ───────────────────────────────────────
    st.style_axes(axb)
    st.zero_line(axb)
    ta["key"] = ta["level"].map(lambda s: TA_LEVEL.get(s, "HK0" if s == "measured" else s))
    xs, xt, xl = [], [], []
    DX, GSTEP, PGAP, BW = 1.05, 4.5, 2.3, 0.62          # slot distance, group step, distance between HP cases, bar width
    def lab(x, lo, hi, colour_soft=False):
        a, b = st.fmt_iv(lo, hi, 2, sign=True).split(" to ")
        axb.text(x, (hi + 0.04) if lo > 0 else (lo - 0.04), a + NL + "to " + b, ha="center", va="bottom" if lo > 0 else "top", fontsize=st.FS_NOTE, color=st.INK, linespacing=1.05,
                 bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none"), zorder=5)
    for g, lvl in enumerate(("HK2", "HK2RL40", "HK2RL35")):
        g0 = g * GSTEP
        for s_i, hp in enumerate(("without HP", "with HP")):
            row = ta[(ta.key == lvl) & (ta.HP == hp)].iloc[0]
            b0 = g0 + s_i * PGAP
            lo_n, hi_n = row.dTAC_none_vs_meas_none_lo / 1e6, row.dTAC_none_vs_meas_none_hi / 1e6
            st.interval_bar(axb, b0, lo_n, hi_n, st.REF, width=BW, resolved=dv.verdict(lo_n, hi_n) == "resolved", min_h=0.012)
            lab(b0, lo_n, hi_n)
            src = dict(source_file=SRC_TA, source_sel=f"level={row['level']}, HP={hp}")
            fd.add("b", "without storage", f"{NAME1.get(lvl, 'lowered supply, 40 °C return')}, {hp}", lo_n, hi_n, nd=2, unit="M EUR/a", verdict_=dv.verdict(lo_n, hi_n),
                   source_col="dTAC_none_vs_meas_none_lo / _hi (EUR, /1e6)", **src)
            if not np.isnan(row.dTAC_hub_vs_meas_hub_lo):
                lo_h, hi_h = row.dTAC_hub_vs_meas_hub_lo / 1e6, row.dTAC_hub_vs_meas_hub_hi / 1e6
                st.interval_bar(axb, b0 + DX, lo_h, hi_h, st.STORAGE, width=BW, resolved=dv.verdict(lo_h, hi_h) == "resolved", min_h=0.012)
                lab(b0 + DX, lo_h, hi_h)
                fd.add("b", "hub TES on both sides", f"{NAME1.get(lvl, 'lowered supply, 40 °C return')}, {hp}", lo_h, hi_h, nd=2, unit="M EUR/a", verdict_=dv.verdict(lo_h, hi_h),
                       source_col="dTAC_hub_vs_meas_hub_lo / _hi (EUR, /1e6)", **src)
            else:
                axb.text(b0 + DX, 0.07, "no store" + NL + "point", ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK_SOFT, linespacing=1.05)
            xt.append(b0 + DX / 2)
            xl.append(hp)
        xs.append(g0 + (PGAP + DX) / 2)
    axb.set_xticks(xt, xl)
    axb.tick_params(axis="x", length=0, pad=3)
    for g, lvl in enumerate(("HK2", "HK2RL40", "HK2RL35")):
        nm = {"HK2": "lowered supply, 45 °C return", "HK2RL40": "lowered supply, 40 °C return", "HK2RL35": "lowered supply, 35 °C return"}[lvl]
        axb.text(xs[g], -0.20, nm, transform=axb.get_xaxis_transform(), ha="center", va="top", fontsize=st.FS_LABEL, color=st.INK)
    axb.set_xlim(-0.7, 2 * GSTEP + PGAP + DX + 0.7)
    axb.set_ylim(-1.45, 2.0)
    axb.set_ylabel("Change in total annualised cost" + NL + "against measured [M€/a]")
    axb.legend(handles=[Patch(facecolor=st.REF, edgecolor=st.REF, label="without storage"), Patch(facecolor=st.STORAGE, edgecolor=st.STORAGE, label="hub TES (146 MWh) on both sides")],
               loc="upper right", ncol=1, handlelength=1.2, handleheight=0.9, borderaxespad=0.2)
    st.panel_label(axb, "b", "Partial hedging at the same design")
    paths = st.save_figure(fig, 4, "hub_tes_value")
    return family, paths, fd.write()


if __name__ == "__main__":
    fam, paths, csv = build()
    print(f"font {fam}: {len(paths)} files, data {csv.name}")
