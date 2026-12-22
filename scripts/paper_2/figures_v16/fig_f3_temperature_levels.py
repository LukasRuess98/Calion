"""F3 Temperature levels, DHN-A (190 mm, 3 panels). Sources: v14/tables/hk2rl.csv, v14/tables/t2_interaction_IS.csv, runs_v14.csv (via
v16/tables/sw_je_stufe.csv for the level without a table). No solver, nothing typed in (R1).

(a) change of total annualised cost against measured [M EUR/a] per level, without HP (grey) and with HP (blue), certified intervals; at the right the
    DHN-B control case (lowered supply against measured, no HP, no storage, gas boiler minimum load 10 %): no feeder bottleneck
    (v16 supplement 2026-12-22; source v15/tables/mm_minlast_0_10_25.csv, cross-checked against runs_v14.csv)
(b) hours at the feeder limit (>= 99 % of the mass-flow limit) per level, without HP, stacked by feeder, marker = at least one feeder
(c) value of the heat pump S_W [k EUR/a] per level with SCOP written above the bar
(b), (c): second label under every level = mean hourly spread of the level [K] (v16/tables/nachtrag_basis.csv)

usage: python scripts/paper_2/figures_v16/fig_f3_temperature_levels.py [serif|sans|both]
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
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

LEVELS = ("HK0", "HK2", "HK2RL40", "HK2RL35")
TICK = {"HK0": "measured", "HK2": "lowered supply,\n45 °C return", "HK2RL40": "lowered supply\n40 °C return", "HK2RL35": "lowered supply\n35 °C return"}
TICK3 = {"HK0": "measured", "HK2": "lowered\nsupply,\n45 °C return", "HK2RL40": "lowered\nsupply,\n40 °C return", "HK2RL35": "lowered\nsupply,\n35 °C return"}  # 3 lines, narrow panels
FEEDERS = (("WI", "sat_ava_WP0", st.WORSE_DARK, ""), ("BCHP", "sat_bmhkw_WP0", st.WORSE, "////"), ("GT", "sat_gtost_WP0", st.WORSE_LIGHT, "...."))
HALO = dict(boxstyle="square,pad=0.08", fc="white", ec="none")
SRC_HK, SRC_IS, SRC_SW = "v14/tables/hk2rl.csv", "v14/tables/t2_interaction_IS.csv", "v16/tables/sw_je_stufe.csv"
SRC_MM, SRC_SPREAD = "v15/tables/mm_minlast_0_10_25.csv", "v16/tables/nachtrag_basis.csv"
LEVEL_OF = {"measured": "HK0", "lowered supply": "HK2", "lowered supply, 40 C return": "HK2RL40", "lowered supply, 35 C return": "HK2RL35"}


def load():
    runs = dv.load_runs()                                                       # R2: aborts on any other status
    hk = pd.read_csv(dv.V14_TABLES / "hk2rl.csv").set_index("level")
    is_ = pd.read_csv(dv.V14_TABLES / "t2_interaction_IS.csv")
    sw = pd.read_csv(dv.V16_TABLES / "sw_je_stufe.csv")
    sw["key"] = ["HK0", "HK2", "HK2RL40", "HK2RL35"]
    sw = sw.set_index("key")
    for lvl in LEVELS:                                                           # status guard for the two runs behind each level
        for wp in (0, 8):
            assert hk.loc[lvl, f"status_WP{wp}"] == "ok" and runs.loc[f"SB-{lvl}-WP{wp}-T0-none", "point_status"] in dv.OK_STATUS
    # cross-checks: derived S_W against the existing table (three levels) and dTAC against the run table
    for lvl in ("HK0", "HK2", "HK2RL35"):
        t = is_[(is_.HK == lvl) & (is_.site == "hub")].iloc[0]
        assert abs(t.S_W_lo / 1e3 - sw.loc[lvl, "S_W_lo_kEUR"]) < 0.01 and abs(t.S_W_hi / 1e3 - sw.loc[lvl, "S_W_hi_kEUR"]) < 0.01, lvl
    for lvl in LEVELS:
        for wp in (0, 8):
            a, m = runs.loc[f"SB-{lvl}-WP{wp}-T0-none"], runs.loc[f"SB-HK0-WP{wp}-T0-none"]
            lo, hi = dv.iv_diff(a.LB_EUR, a.UB_EUR, m.LB_EUR, m.UB_EUR)
            assert abs(lo - hk.loc[lvl, f"d_vs_HK0_WP{wp}_lo"]) < 1 and abs(hi - hk.loc[lvl, f"d_vs_HK0_WP{wp}_hi"]) < 1, (lvl, wp)
    sp = pd.read_csv(dv.V16_TABLES / "nachtrag_basis.csv")
    sp = sp[sp.netz == "DHN-A"].copy()
    sp["key"] = sp["stufe"].map(LEVEL_OF)
    sp = sp.set_index("key")
    spb = pd.read_csv(dv.V16_TABLES / "nachtrag_basis.csv")
    spb = spb[spb.netz == "DHN-B"].copy()
    spb["key"] = spb["stufe"].map(LEVEL_OF)
    spb = spb.set_index("key")
    mm = pd.read_csv(dv.REPORTS / "v15" / "tables" / "mm_minlast_0_10_25.csv")
    mm = mm[mm.min_load_pct == 10].set_index("HK")
    a, m = runs.loc["MM-HK2-WP0-T0-none"], runs.loc["MM-HK0-WP0-T0-none"]               # cross-check of the control case against the run table
    assert abs(mm.loc["HK2", "TAC_ref_lo"] - a.LB_EUR) < 1 and abs(mm.loc["HK2", "TAC_ref_hi"] - a.UB_EUR) < 1
    assert abs(mm.loc["HK0", "TAC_ref_lo"] - m.LB_EUR) < 1 and abs(mm.loc["HK0", "TAC_ref_hi"] - m.UB_EUR) < 1
    assert a.point_status in dv.OK_STATUS and m.point_status in dv.OK_STATUS
    return hk, is_, sw, sp, mm, spb


FINAL = True


def build(variant: str):
    family = st.apply(variant)
    hk, is_, sw, sp, mm, spb = load()
    fd = dv.FigData("F3")
    fig = st.new_figure(190, 118)
    gs = GridSpec(2, 2, figure=fig, left=0.092, right=0.992, top=0.94, bottom=0.165, hspace=0.62, wspace=0.27, height_ratios=[1.0, 1.0])
    axa, axb, axc = fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    xs = np.arange(len(LEVELS))
    NL = chr(10)
    TICK4 = {l: TICK3[l] + NL + f"spread {sp.loc[l, 'spreizung_mittel']:.0f} K" for l in LEVELS}      # second label: mean hourly spread of the level

    # ── (a) dTAC against measured ──────────────────────────────────────────────
    st.style_axes(axa)
    st.zero_line(axa)
    for i, lvl in enumerate(LEVELS):
        if lvl == "HK0":
            axa.text(i, 0.07, "reference", ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK_SOFT)
            continue
        for wp, off, col in ((0, -0.19, st.REF), (8, +0.19, st.HP)):
            lo, hi = hk.loc[lvl, f"d_vs_HK0_WP{wp}_lo"] / 1e6, hk.loc[lvl, f"d_vs_HK0_WP{wp}_hi"] / 1e6
            res = dv.verdict(lo, hi) == "resolved"
            st.interval_bar(axa, i + off, lo, hi, col, width=0.30, resolved=res, min_h=0.012)
            txt = st.fmt_iv(lo, hi, 2, sign=True)
            if lo > 0:
                axa.text(i + off, hi + 0.045, txt, ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK, bbox=HALO, zorder=5)
            else:
                axa.text(i + off, lo - 0.045, txt, ha="center", va="top", fontsize=st.FS_NOTE, color=st.INK, bbox=HALO, zorder=5)
            fd.add("a", "with HP" if wp else "without HP", TICK[lvl].replace("\n", " "), lo, hi, nd=2, unit="M EUR/a", verdict_=dv.verdict(lo, hi),
                   source_file=SRC_HK, source_sel=f"level={lvl}", source_col=f"d_vs_HK0_WP{wp}_lo / _hi (EUR, divided by 1e6)")
    # DHN-B control case: lowered supply against measured, no HP, no storage -- a network WITHOUT a feeder bottleneck
    xc = len(LEVELS) + 0.40
    clo, chi = (v / 1e6 for v in dv.iv_diff(mm.loc["HK2", "TAC_ref_lo"], mm.loc["HK2", "TAC_ref_hi"], mm.loc["HK0", "TAC_ref_lo"], mm.loc["HK0", "TAC_ref_hi"]))
    st.interval_bar(axa, xc, clo, chi, st.REF, width=0.30, resolved=dv.verdict(clo, chi) == "resolved", min_h=0.012)
    axa.text(xc, clo - 0.045, st.fmt_iv(clo * 1e3, chi * 1e3, 1, sign=True) + " k€/a", ha="center", va="top", fontsize=st.FS_NOTE, color=st.INK, bbox=HALO, zorder=5)
    fd.add("a", "without HP", "DHN-B lowered supply (no bottleneck)", clo, chi, nd=4, unit="M EUR/a", verdict_=dv.verdict(clo, chi), source_file=SRC_MM,
           source_sel="HK=HK2 minus HK=HK0, min_load_pct=10", source_col="TAC_ref_lo / TAC_ref_hi (EUR, divided by 1e6)", note="DHN-B: no feeder bottleneck; mean spread %.1f to %.1f K (nachtrag_basis.csv)" % (spb.loc["HK0", "spreizung_mittel"], spb.loc["HK2", "spreizung_mittel"]))
    axa.axvline(len(LEVELS) - 0.45 + 0.12, color=st.INK_SOFT, lw=st.LW_MIN, ls=(0, (2, 2)), zorder=1)
    axa.text(1.5, -0.97, "DHN-A (feeder bottleneck)", ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK_SOFT)
    axa.text(xc, -0.97, "DHN-B (no bottleneck)", ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK_SOFT)
    axa.set_xlim(-0.55, xc + 0.62)
    axa.set_ylim(-1.0, 1.85)
    axa.set_xticks(list(xs) + [xc], [TICK[l] for l in LEVELS] + ["lowered supply" + NL + f"spread {spb.loc['HK0', 'spreizung_mittel']:.0f} → {spb.loc['HK2', 'spreizung_mittel']:.0f} K"])
    axa.set_ylabel("Change in total annualised cost\nagainst measured [M€/a]")
    axa.legend(handles=[Patch(facecolor=st.REF, edgecolor=st.REF, label="without HP"), Patch(facecolor=st.HP, edgecolor=st.HP, label="with HP")],
               loc="upper left", bbox_to_anchor=(0.0, 1.0), ncol=1, handlelength=1.2, handleheight=0.9, borderaxespad=0.2)
    st.panel_label(axa, "a", "Total annualised cost, no storage")

    # ── (b) hours at the feeder limit, without HP ───────────────────────────────
    st.style_axes(axb)
    st.zero_line(axb)
    for i, lvl in enumerate(LEVELS):
        bottom = 0.0
        for name, col, colour, hatch in FEEDERS:
            v = float(hk.loc[lvl, col])
            axb.bar(i, v, bottom=bottom, width=0.58, color=colour, edgecolor=st.INK_SOFT if hatch else colour, hatch=hatch, linewidth=st.LW_MIN, zorder=4)
            fd.add("b", name, TICK[lvl].replace("\n", " "), value=v, unit="h", source_file=SRC_HK, source_sel=f"level={lvl}", source_col=col)
            bottom += v
        fd.add("b", "mean spread", TICK[lvl].replace("\n", " "), value=float(sp.loc[lvl, "spreizung_mittel"]), unit="K", source_file=SRC_SPREAD,
               source_sel=f"network=DHN-A, level={lvl}", source_col="spreizung_mittel (unweighted mean of T_supply - T_return, 8760 h)")
        anyv = float(hk.loc[lvl, "sat_any_WP0"])
        axb.plot([i], [anyv], marker="D", ms=4.2, mfc=st.INK, mec="white", mew=0.5, ls="none", zorder=6)
        fd.add("b", "any feeder", TICK[lvl].replace("\n", " "), value=anyv, unit="h", source_file=SRC_HK, source_sel=f"level={lvl}", source_col="sat_any_WP0")
        axb.text(i + 0.36, anyv, f"{int(anyv):,}", ha="left", va="center", fontsize=st.FS_NOTE, color=st.INK)
    axb.set_xlim(-0.55, len(LEVELS) - 0.15)
    axb.set_ylim(0, 7400)
    axb.set_xticks(xs, [TICK4[l] for l in LEVELS])
    axb.yaxis.set_major_formatter(lambda v, p: f"{int(v):,}")
    axb.set_ylabel("Hours at the feeder limit\n[h/a]")
    h = [Patch(facecolor=c, edgecolor=st.INK_SOFT if hh else c, hatch=hh, label=n, linewidth=st.LW_MIN) for n, _, c, hh in FEEDERS]
    h.append(Line2D([], [], marker="D", ms=4.2, mfc=st.INK, mec="white", mew=0.5, ls="none", label="at least one feeder"))
    axb.legend(handles=h, loc="upper right", bbox_to_anchor=(1.0, 1.0), ncol=2, columnspacing=0.9, handlelength=1.2, handleheight=0.9, borderaxespad=0.1, frameon=True, facecolor="white", edgecolor="none", framealpha=1.0, title="stack: hours per feeder", title_fontsize=st.FS_NOTE, alignment="left")
    st.panel_label(axb, "b", "Congested feeders, without HP")

    # ── (c) heat pump value ─────────────────────────────────────────────────────
    st.style_axes(axc)
    st.zero_line(axc)
    for i, lvl in enumerate(LEVELS):
        lo, hi = float(sw.loc[lvl, "S_W_lo_kEUR"]), float(sw.loc[lvl, "S_W_hi_kEUR"])
        scop = float(hk.loc[lvl, "SCOP_WP8"])
        res = dv.verdict(lo, hi) == "resolved"
        st.interval_bar(axc, i, lo, hi, st.HP, width=0.40, resolved=res, min_h=7.0)
        axc.text(i, hi + 28, f"SCOP {scop:.2f}\n{st.fmt_iv(lo, hi, 0)}", ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK, linespacing=1.15)
        src = SRC_IS if lvl != "HK2RL40" else SRC_SW
        fd.add("c", "value of the HP S_W", TICK[lvl].replace("\n", " "), lo, hi, nd=0, unit="kEUR/a", verdict_=dv.verdict(lo, hi), source_file=src,
               source_sel=f"HK={lvl}, site=hub" if lvl != "HK2RL40" else "level=lowered supply, 40 C return (derived from runs_v14.csv, WP0 none minus WP8 none)",
               source_col="S_W_lo / S_W_hi (EUR, /1e3)" if lvl != "HK2RL40" else "S_W_lo_kEUR / S_W_hi_kEUR")
        fd.add("c", "SCOP", TICK[lvl].replace("\n", " "), value=scop, unit="-", source_file=SRC_HK, source_sel=f"level={lvl}", source_col="SCOP_WP8")
    axc.set_xlim(-0.55, len(LEVELS) - 0.45)
    axc.set_ylim(0, 1120)
    axc.set_xticks(xs, [TICK4[l] for l in LEVELS])
    axc.yaxis.set_major_formatter(lambda v, p: f"{int(v):,}")
    axc.set_ylabel("Value of the heat pump\n[k€/a]")
    st.panel_label(axc, "c", "Value of the heat pump")

    for ax in (axa, axb, axc):
        ax.tick_params(axis="x", length=0, pad=3)
    fig.align_ylabels([axa, axb])
    paths = st.save_figure(fig, 3, "temperature_levels", None if FINAL else variant)
    csv = fd.write()
    return family, paths, csv


def main() -> int:
    which = sys.argv[1] if len(sys.argv) > 1 else "final"            # v16.1: serif is the style; "both" re-creates the pilot pair
    for v in (("serif", "sans") if which == "both" else ("serif",) if which == "final" else (which,)):
        globals()["FINAL"] = which == "final"
        family, paths, csv = build(v)
        print(f"[{v}] font {family}: {len(paths)} files, data {csv.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
