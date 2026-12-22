"""F6 Siting and interaction (190 mm, 3 panels). No solver, nothing typed in (R1).

(a) DHN-A with HP: storage value S_T of the 146 MWh store at the hub and coupled to the heat pump (HP site), per temperature level, difference hub minus HP site below.
(b) DHN-B with HP: the same for the 14 MWh store.
(c) interaction I_S = S_WT - S_W - S_T at the hub, per level, both networks (negative = HP and store substitute each other). Filled = interval does not contain zero,
    hollow = not resolved (R3).
Sources: v14/tables/endtabelle.csv (DHN-A), v15/tables/endtabelle_mm.csv (DHN-B), v14/tables/standort_vergleich.csv, v15/tables/standort_vergleich_mm.csv,
v14/tables/t2_interaction_IS.csv, v15/tables/t2_interaction_IS_mm.csv. Numbers rounded outward (v16.1 rule 3).
usage: python scripts/paper_2/figures_v16/fig_f6_siting_interaction.py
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
NAME2 = {"HK0": "measured", "HK2": "lowered supply," + NL + "45 °C return", "HK2RL35": "lowered supply," + NL + "35 °C return"}
NAME1 = {"HK0": "measured", "HK2": "lowered supply, 45 °C return", "HK2RL35": "lowered supply, 35 °C return"}
SRC = {"A": ("v14/tables/endtabelle.csv", "v14/tables/standort_vergleich.csv", "v14/tables/t2_interaction_IS.csv"),
       "B": ("v15/tables/endtabelle_mm.csv", "v15/tables/standort_vergleich_mm.csv", "v15/tables/t2_interaction_IS_mm.csv")}
NETNAME = {"A": "DHN-A", "B": "DHN-B"}


def rd(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8", encoding_errors="replace")


def lab(ax, x, lo, hi, nd=0, dy=0.0):
    """Interval text in two lines at the bar: above a positive bar, below a negative one."""
    a, b = st.fmt_iv(lo, hi, nd, sign=True).split(" to ")
    ypos = hi if lo > 0 or (hi + lo) > 0 else lo
    up = (hi + lo) > 0
    ax.annotate(a + NL + "to " + b, (x, ypos), xytext=(0, 2.5 if up else -2.5), textcoords="offset points", ha="center", va="bottom" if up else "top", fontsize=st.FS_NOTE, color=st.INK,
                linespacing=1.05, annotation_clip=False, zorder=6, bbox=dict(boxstyle="square,pad=0.05", fc="white", ec="none"))


def build():
    family = st.apply("serif")
    runs = dv.load_runs()                                                                  # R2
    fd = dv.FigData("F6")
    fig = st.new_figure(190, 140)
    gs = GridSpec(2, 2, figure=fig, left=0.085, right=0.992, top=0.945, bottom=0.175, hspace=0.62, wspace=0.26, height_ratios=[1.0, 0.95])
    axa, axb, axc = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])
    ends, sits, ints = {}, {}, {}
    for k, (e, s_, i_) in SRC.items():
        ends[k] = rd(dv.REPORTS / e.split("/")[0] / "tables" / e.split("/")[-1]).set_index(["HK", "site", "WP_MW"])
        sits[k] = rd(dv.REPORTS / s_.split("/")[0] / "tables" / s_.split("/")[-1]).set_index("HK")
        ints[k] = rd(dv.REPORTS / i_.split("/")[0] / "tables" / i_.split("/")[-1])

    # ── (a), (b) siting ─────────────────────────────────────────────────────────
    for ax, k, lv, panel in ((axa, "A", ("HK0", "HK2", "HK2RL35"), "a"), (axb, "B", ("HK0", "HK2"), "b")):
        st.style_axes(ax)
        st.zero_line(ax)
        end, sit = ends[k], sits[k]
        wp = int(sit.WP_MW.iloc[0])
        ticks, tl = [], []
        for g, lvl in enumerate(lv):
            g0 = g * 2.7
            sec = []
            for j, (site, colr, nm) in enumerate((("hub", st.STORAGE, "hub"), ("source", st.HP, "HP site"))):
                if (lvl, site, wp) not in end.index:
                    ax.text(g0 + 0.95, 0.0, "no HP-site" + NL + "point", ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK_SOFT, linespacing=1.05)
                    continue
                r = end.loc[(lvl, site, wp)]
                assert r["status"] == "ok" and runs.loc[r["id"], "point_status"] in dv.OK_STATUS                       # R2
                lo, hi = r.S_T_lo / 1e3, r.S_T_hi / 1e3
                x = g0 + j * 1.0
                st.interval_bar(ax, x, lo, hi, colr, width=0.8, resolved=dv.verdict(lo, hi) == "resolved", min_h=2 if k == "A" else 0.4)
                lab(ax, x, lo, hi)
                fd.add(panel, f"storage value S_T, store at the {nm}", f"{NAME1[lvl]}, with HP", lo, hi, nd=0, unit="kEUR/a", verdict_=dv.verdict(lo, hi),
                       source_file=SRC[k][0], source_sel=f"HK={lvl}, site={site}, WP_MW={wp}", source_col="S_T_lo / S_T_hi (EUR, /1e3)")
            txt = NAME2[lvl]
            if lvl in sit.index and sit.loc[lvl, "status"] == "ok":
                d_lo, d_hi = sit.loc[lvl, "diff_lo"] / 1e3, sit.loc[lvl, "diff_hi"] / 1e3
                txt += NL + "hub minus HP site" + NL + st.fmt_iv(d_lo, d_hi, 0, sign=True)
                fd.add(panel, "S_T hub minus S_T HP site", f"{NAME1[lvl]}, with HP", d_lo, d_hi, nd=0, unit="kEUR/a", verdict_=dv.verdict(d_lo, d_hi),
                       source_file=SRC[k][1], source_sel=f"HK={lvl}", source_col="diff_lo / diff_hi (EUR, /1e3)")
            ticks.append(g0 + 0.5)
            tl.append(txt)
        ax.set_xticks(ticks, tl)
        ax.tick_params(axis="x", length=0, pad=3, labelsize=st.FS_NOTE)
        ax.set_xlim(-0.8, (len(lv) - 1) * 2.7 + 1.8)
        ax.set_ylabel("Storage value S$_T$ [k€/a]")
        st.panel_label(ax, panel, f"{NETNAME[k]}, with HP: store at the hub or at the HP site", y=1.05)
    axa.set_ylim(-135, 440)
    axb.set_ylim(-37, 22)
    axa.legend(handles=[Patch(facecolor=st.STORAGE, edgecolor=st.STORAGE, label="store at the hub"), Patch(facecolor=st.HP, edgecolor=st.HP, label="store at the HP site")],
               loc="upper center", ncol=2, handlelength=1.2, borderaxespad=0.2, frameon=False, columnspacing=1.6)

    # ── (c) interaction at the hub ───────────────────────────────────────────────
    st.style_axes(axc)
    st.zero_line(axc)
    xs, tick_lab = [], []
    gx = 0.0
    for k, lv in (("A", ("HK0", "HK2", "HK2RL35")), ("B", ("HK0", "HK2"))):
        t = ints[k]
        first = gx
        for lvl in lv:
            r = t[(t.HK == lvl) & (t.site == "hub")].iloc[0]
            assert r["status"] == "ok"
            lo, hi = r.I_S_lo / 1e3, r.I_S_hi / 1e3
            res = dv.verdict(lo, hi) == "resolved"
            assert bool(r.I_S_resolved) == res
            st.interval_bar(axc, gx, lo, hi, st.STORAGE, width=0.7, resolved=res, min_h=0.5)
            lab(axc, gx, lo, hi)
            fd.add("c", f"interaction I_S at the hub, {NETNAME[k]}", NAME1[lvl], lo, hi, nd=0, unit="kEUR/a", verdict_=dv.verdict(lo, hi),
                   source_file=SRC[k][2], source_sel=f"HK={lvl}, site=hub", source_col="I_S_lo / I_S_hi (EUR, /1e3)",
                   note="I_S = S_WT - S_W - S_T; negative: heat pump and store substitute each other; verdict word in the figure: " + (("substitutes" if hi < 0 else "complements") if res else "not resolved"))
            xs.append(gx)
            word = ("substitutes" if hi < 0 else "complements") if res else "not resolved"
            tick_lab.append(NAME2[lvl] + NL + word)
            gx += 1.25
        axc.text((first + gx - 1.25) / 2, -0.29, NETNAME[k], transform=axc.get_xaxis_transform(), ha="center", va="top", fontsize=st.FS_LABEL, color=st.INK, fontweight="bold")
        gx += 0.9
    axc.set_xticks(xs, tick_lab)
    axc.tick_params(axis="x", length=0, pad=3, labelsize=st.FS_NOTE)
    axc.set_xlim(-0.8, gx - 1.2)
    axc.set_ylim(-195, 70)
    axc.set_ylabel("Interaction I$_S$ [k€/a]")
    st.panel_label(axc, "c", "Interaction of heat pump and hub TES, I$_S$ = S$_{WT}$ − S$_W$ − S$_T$ (negative: substitutes)", y=1.05)
    fig.legend(handles=[Patch(facecolor=st.INK_SOFT, edgecolor=st.INK_SOFT, label="filled: interval excludes zero"),
                        Patch(facecolor="white", edgecolor=st.INK_MUTED, label="hollow: interval contains zero (not resolved)")],
               loc="lower center", ncol=2, handlelength=1.4, frameon=False, bbox_to_anchor=(0.5, 0.0), columnspacing=2.5)
    paths = st.save_figure(fig, 6, "siting_interaction")
    return family, paths, fd.write()


if __name__ == "__main__":
    fam, paths, csv = build()
    print(f"font {fam}: {len(paths)} files, data {csv.name}")
