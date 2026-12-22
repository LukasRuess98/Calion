"""F1 Method (190 mm, schematic, 2 parts). No solver, nothing typed in for the grid (R1).

(a) Computation grid: temperature level x heat pump (without / with) x storage (none / hub / HP-coupled) for DHN-A and DHN-B. Computed points filled (derived from
    agent_reports/v14/runs_v14.csv, status ok or imprecise, base designs only), the analytic corner (HP-coupled TES without HP) hatched, not computed empty.
(b) The chain from a fixed design to the verdict (text boxes).
usage: python scripts/paper_2/figures_v16/fig_f1_method.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _data_v16 as dv  # noqa: E402
import _style_v16 as st  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

NL = chr(10)
LEVELS_A = (("HK0", "measured"), ("HK2", "lowered supply," + NL + "45 °C return"), ("HK2RL40", "lowered supply," + NL + "40 °C return"), ("HK2RL35", "lowered supply," + NL + "35 °C return"))
LEVELS_B = (("HK0", "measured"), ("HK2", "lowered supply," + NL + "45 °C return"))
COLS = (("none", "no store"), ("hub", "hub TES"), ("source", "HP-coupled" + NL + "TES"))
COL_COLOUR = {"none": st.REF, "hub": st.STORAGE, "source": st.HP}
ID_RE = re.compile(r"^(SB|MM)-(HK\w+?)-WP(\d+)-T(\d+)-(none|hub|source)$")                    # base designs only (no suffix such as a sensitivity tag)
SRC = "v14/runs_v14.csv"


def build():
    family = st.apply("serif")
    runs = dv.load_runs()                                                                  # R2: every run of the table has status ok / imprecise
    fd = dv.FigData("F1")
    have = {}
    for sid in runs.index:
        m = ID_RE.match(sid)
        if m:
            net, hk, wp, t, site = m.groups()
            have[(net, hk, int(wp) > 0, site)] = sid
    fig = st.new_figure(190, 118)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0, 190)
    ax.set_ylim(118, 0)                                                                    # drawing in mm, y downwards
    ax.axis("off")
    ax.text(4, 5, "(a)", fontsize=st.FS_PANEL, fontweight="bold", va="center", color=st.INK)
    ax.text(14, 5, "Computation grid: every filled cell is one annual optimisation with a certified interval", fontsize=st.FS_LABEL, va="center", color=st.INK)
    cw, ch = 16.0, 5.0
    blocks = (("DHN-A", "SB", LEVELS_A, 13), ("DHN-B", "MM", LEVELS_B, 104))
    for title, pre, levels, x0 in blocks:
        ax.text(x0 + 30 + 1.5 * cw, 13, title, fontsize=st.FS_LABEL, fontweight="bold", ha="center", va="center", color=st.INK)
        for j, (site, lab) in enumerate(COLS):
            ax.text(x0 + 30 + (j + 0.5) * cw, 19, lab, fontsize=st.FS_NOTE, ha="center", va="center", color=st.INK, linespacing=1.25)
        y = 24.5
        for hk, hl in levels:
            ax.text(x0 + 12.5, y + ch, hl, fontsize=st.FS_NOTE, ha="right", va="center", color=st.INK, linespacing=1.0)
            for hp_i, hp_lab in enumerate(("without HP", "with HP")):
                yy = y + hp_i * ch
                ax.text(x0 + 29, yy + ch / 2, hp_lab, fontsize=st.FS_NOTE, ha="right", va="center", color=st.INK_SOFT)
                for j, (site, _lab) in enumerate(COLS):
                    xx = x0 + 30 + j * cw
                    sid = have.get((pre, hk, bool(hp_i), site))
                    corner = (site == "source" and not hp_i)
                    if sid:
                        status = "computed"
                        ax.add_patch(Rectangle((xx + 0.4, yy + 0.4), cw - 0.8, ch - 0.8, facecolor=COL_COLOUR[site], edgecolor="white", linewidth=0.5))
                    elif corner:
                        status = "analytic corner"
                        ax.add_patch(Rectangle((xx + 0.4, yy + 0.4), cw - 0.8, ch - 0.8, facecolor="white", edgecolor=st.HP, linewidth=0.6, hatch="////"))
                    else:
                        status = "not computed"
                        ax.add_patch(Rectangle((xx + 0.4, yy + 0.4), cw - 0.8, ch - 0.8, facecolor="white", edgecolor=st.INK_MUTED, linewidth=0.5))
                    fd.add("a", f"{title}, {_lab.replace(NL, ' ')}", f"{hl.replace(NL, ' ')}, {hp_lab}", value=1.0 if status == "computed" else 0.0, unit="1 = computed", verdict_=status,
                           source_file=SRC, source_sel=f"network={title}, level={hk}, HP={hp_lab}, store={site}", source_col="scenario_id (base designs)")
            y += 2 * ch + 1.6
    # legend of the cells
    lx, ly = 12, 74
    ax.add_patch(Rectangle((lx, ly), 6, 3.4, facecolor=st.INK_SOFT, edgecolor="white", linewidth=0.5))
    ax.text(lx + 8, ly + 1.7, "computed (colour = store position)", fontsize=st.FS_NOTE, va="center", color=st.INK)
    ax.add_patch(Rectangle((lx + 70, ly), 6, 3.4, facecolor="white", edgecolor=st.HP, linewidth=0.6, hatch="////"))
    ax.text(lx + 78, ly + 1.7, "analytic corner (HP-coupled TES without HP)", fontsize=st.FS_NOTE, va="center", color=st.INK)
    ax.add_patch(Rectangle((lx + 148, ly), 6, 3.4, facecolor="white", edgecolor=st.INK_MUTED, linewidth=0.5))
    ax.text(lx + 156, ly + 1.7, "not computed", fontsize=st.FS_NOTE, va="center", color=st.INK)

    # ── (b) chain ──────────────────────────────────────────────────────────────
    ax.text(4, 87, "(b)", fontsize=st.FS_PANEL, fontweight="bold", va="center", color=st.INK)
    ax.text(14, 87, "From a fixed design to the verdict: every number in the paper is a certified interval", fontsize=st.FS_LABEL, va="center", color=st.INK)
    boxes = (("Fixed design", "heat pump, store size," + NL + "connection, site"), ("Annual MILP", "operating optimisation" + NL + "of 8,760 hours"),
             ("Certified interval", "[LB; UB] of the" + NL + "total annualised cost"), ("Differences", "S$_T$, B, I$_S$ as" + NL + "differences of intervals"),
             ("Verdict", "resolved: zero outside" + NL + "not resolved: zero inside"))
    bw, bh, gap = 30.0, 17.0, 7.0
    x = 6.0
    for i, (h, t) in enumerate(boxes):
        ax.add_patch(FancyBboxPatch((x, 94), bw, bh, boxstyle="round,pad=0,rounding_size=1.6", facecolor="white", edgecolor=st.INK_SOFT, linewidth=0.8))
        ax.text(x + bw / 2, 94 + 5.0, h, fontsize=st.FS_LABEL, fontweight="bold", ha="center", va="center", color=st.INK, linespacing=1.0)
        ax.text(x + bw / 2, 94 + 12.2, t, fontsize=st.FS_NOTE, ha="center", va="center", color=st.INK_SOFT, linespacing=1.05)
        if i < len(boxes) - 1:
            ax.add_patch(FancyArrowPatch((x + bw + 0.8, 94 + bh / 2), (x + bw + gap - 0.8, 94 + bh / 2), arrowstyle="-|>", mutation_scale=7, linewidth=0.8, color=st.INK_SOFT))
        fd.add("b", "chain box", f"{i + 1}", unit="text", note=f"{h.replace(NL, ' ')}: {t.replace(NL, ' ')}", source_file="schematic", source_sel="", source_col="")
        x += bw + gap
    paths = st.save_figure(fig, 1, "method")
    return family, paths, fd.write()


if __name__ == "__main__":
    fam, paths, csv = build()
    print(f"font {fam}: {len(paths)} files, data {csv.name}")
