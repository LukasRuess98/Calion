"""F8 Storage size and temperature level, DHN-A (190 mm, 2 panels). Sources: agent_reports/v17/tables/groessenreihe.csv (D1) and grenzwerte.csv (D2). No solver, nothing typed in (R1).

(a) storage value S_T over the energy capacity E for the three temperature levels (measured, lowered supply with 45 degC return, lowered supply with 35 degC return), certified
    intervals as floating bars, base point (146 MWh) shaded, points with more hours at the connection limit than the base point (flag "leistungsbegrenzt") hollow.
(b) marginal operating value dB/dE (interval) and marginal tank cost dA_tank/dE (line) for each step between neighbouring sizes and level.

Numbers shown are rounded outward (v16.1 rule 3). Storage sizes always with the volume (R5): the x axis carries the volume of the 45 degC level, the other volumes of the base point
are in the axis note. usage: python scripts/paper_2/figures_v16/fig_f8_storage_size.py   (build after v17 Teil D, order v16_Abbildungen.md F8)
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
from matplotlib.patches import Patch, Rectangle  # noqa: E402

NL = chr(10)
V17_TABLES = dv.REPORTS / "v17" / "tables"
SRC_D1, SRC_D2 = "v17/tables/groessenreihe.csv", "v17/tables/grenzwerte.csv"
LEVELS = ("HK0", "HK2", "HK2RL35")
NAME = {"HK0": "measured", "HK2": "lowered supply, 45 °C return", "HK2RL35": "lowered supply, 35 °C return"}
DARK_GREEN = "#0B5E4B"                                    # darker shade of the storage green for the 35 degC level
COL = {"HK0": st.REF, "HK2": st.STORAGE, "HK2RL35": DARK_GREEN}
OFF = {"HK0": -0.27, "HK2": 0.0, "HK2RL35": 0.27}          # slot of the level inside a group
BW = 0.22


def level_of(s: str) -> str:
    s = str(s)
    if "35" in s:
        return "HK2RL35"
    return "HK2" if s.startswith("lowered") else "HK0"


def build():
    family = st.apply("serif")
    runs = dv.load_runs()                                                          # R2: aborts for any status other than ok / imprecise
    g = pd.read_csv(V17_TABLES / "groessenreihe.csv", encoding="utf-8")
    g = g[g.Netz == "DHN-A"].copy()
    g["lvl"] = g.Stufe.map(level_of)
    assert set(g.Status) <= set(dv.OK_STATUS), set(g.Status)                       # R2
    d = pd.read_csv(V17_TABLES / "grenzwerte.csv", encoding="utf-8")
    d = d[d.Netz == "DHN-A"].copy()
    d["lvl"] = d.Stufe.map(level_of)
    ladder = sorted(g.E_MWh.unique())
    pos = {e: i for i, e in enumerate(ladder)}
    base_e = 146.0
    fd = dv.FigData("F8")
    fig = st.new_figure(190, 120)
    gs = GridSpec(2, 1, figure=fig, left=0.085, right=0.992, top=0.945, bottom=0.085, hspace=0.62, height_ratios=[1.25, 1.0])
    axa, axb = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    # ── (a) S_T over E ───────────────────────────────────────────────────────────
    st.style_axes(axa)
    st.zero_line(axa)
    axa.add_patch(Rectangle((pos[base_e] - 0.5, -1e4), 1.0, 2e4, facecolor="#EEF2F4", edgecolor="none", zorder=0))
    top = float(g.S_T_hi_kEUR.max())
    unresolved = []
    for _, r in g.iterrows():
        lvl, x = r.lvl, pos[r.E_MWh] + OFF[r.lvl]
        lo, hi = float(r.S_T_lo_kEUR), float(r.S_T_hi_kEUR)
        limited = r.leistungsbegrenzt is True or str(r.leistungsbegrenzt) == "True"
        res = dv.verdict(lo, hi) == "resolved"
        if not res:
            unresolved.append((lvl, r.E_MWh))
        h = max(hi - lo, 6.0)
        mid = (lo + hi) / 2
        axa.add_patch(Rectangle((x - BW / 2, mid - h / 2), BW, h, facecolor=("white" if limited else COL[lvl]), edgecolor=COL[lvl], linewidth=(1.0 if limited else 0.6),
                                hatch=(None if res else "////"), zorder=4))
        a, b = st.fmt_iv(lo, hi, 0, sign=False).split(" to ")
        axa.text(x, hi + 0.012 * top, a + NL + "to " + b, ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK, linespacing=1.05, zorder=5)
        src = dict(source_file=SRC_D1, source_sel=f"Netz=DHN-A, Stufe={r.Stufe}, E_MWh={r.E_MWh:.1f}")
        x_lab = f"{NAME[lvl]}, E={r.E_MWh:g} MWh ({r.V_m3:,.0f} m³)"
        fd.add("a", "storage value S_T", x_lab, lo, hi, nd=0, unit="kEUR/a", verdict_=dv.verdict(lo, hi), source_col="S_T_lo_kEUR / S_T_hi_kEUR",
               note=("hollow: more hours at the connection limit than the base point" if limited else ("base point" if r.E_MWh == base_e else "")), **src)
        fd.add("a", "volume", x_lab, value=float(r.V_m3), unit="m3", source_col="V_m3", **src)
    if unresolved:
        print("WARNING: S_T not resolved for", unresolved, "- drawn with hatching")
    axa.text(pos[base_e], 0.985, "base point", transform=axa.get_xaxis_transform(), ha="center", va="top", fontsize=st.FS_NOTE, color=st.INK_SOFT)
    v45 = g[g.lvl == "HK2"].set_index("E_MWh").V_m3
    axa.set_xticks([pos[e] for e in ladder], [f"{e:g}{NL}{v45[e]:,.0f} m³" if e in v45.index else f"{e:g}" for e in ladder])
    axa.tick_params(axis="x", length=0, pad=3)
    base = g[g.E_MWh == base_e].set_index("lvl").V_m3
    note = NL.join([f"Volume under the tick labels: lowered supply, 45 °C return. At the base point also {base['HK0']:,.0f} m³ (measured) and {base['HK2RL35']:,.0f} m³ (35 °C return)."])
    axa.set_xlabel("Storage energy capacity [MWh]" + NL + note, fontsize=st.FS_LABEL, labelpad=2)
    axa.set_xlim(-0.55, len(ladder) - 0.45)
    axa.set_ylim(0, top * 1.22)
    axa.set_ylabel("Storage value S$_T$ [k€/a]")
    axa.legend(handles=[Patch(facecolor=COL[l], edgecolor=COL[l], label=NAME[l]) for l in LEVELS] + [Patch(facecolor="white", edgecolor=st.INK_SOFT, linewidth=1.0, label="hollow: more hours at the connection limit")],
               loc="lower right", ncol=1, handlelength=1.2, handleheight=0.9, borderaxespad=0.3, frameon=True, facecolor="white", edgecolor="none", framealpha=1.0)
    st.panel_label(axa, "a", "Storage value over the size")

    # ── (b) marginal values ───────────────────────────────────────────────────────
    st.style_axes(axb)
    st.zero_line(axb)
    steps = sorted({(r.E1_MWh, r.E2_MWh) for _, r in d.iterrows()})
    spos = {s: i for i, s in enumerate(steps)}
    ymax = float(max(d.dB_je_MWh_hi_kEUR.max(), d.dA_tank_je_MWh_kEUR.max()))
    ymin = float(min(0.0, d.dB_je_MWh_lo_kEUR.min()))
    for _, r in d.iterrows():
        lvl, x = r.lvl, spos[(r.E1_MWh, r.E2_MWh)] + OFF[r.lvl]
        lo, hi, ta = float(r.dB_je_MWh_lo_kEUR), float(r.dB_je_MWh_hi_kEUR), float(r.dA_tank_je_MWh_kEUR)
        h = max(hi - lo, 0.02)
        axb.add_patch(Rectangle((x - BW / 2, (lo + hi) / 2 - h / 2), BW, h, facecolor=COL[lvl], edgecolor=COL[lvl], linewidth=0.6, zorder=4))
        axb.plot([x - BW / 2 - 0.04, x + BW / 2 + 0.04], [ta, ta], color=st.INK, linewidth=1.3, solid_capstyle="butt", zorder=6)
        a, b = st.fmt_iv(lo, hi, 2, sign=False).split(" to ")
        axb.text(x, hi + 0.02 * ymax, a + NL + "to " + b, ha="center", va="bottom", fontsize=st.FS_NOTE, color=st.INK, linespacing=1.05, zorder=5)
        src = dict(source_file=SRC_D2, source_sel=f"Netz=DHN-A, Stufe={r.Stufe}, E1_MWh={r.E1_MWh:.1f}, E2_MWh={r.E2_MWh:.1f}")
        x_lab = f"{NAME[lvl]}, {r.E1_MWh:g} to {r.E2_MWh:g} MWh"
        fd.add("b", "marginal operating value dB/dE", x_lab, lo, hi, nd=2, unit="kEUR/(MWh a)", source_col="dB_je_MWh_lo_kEUR / dB_je_MWh_hi_kEUR", **src)
        fd.add("b", "marginal tank cost dA_tank/dE", x_lab, value=ta, unit="kEUR/(MWh a)", source_col="dA_tank_je_MWh_kEUR", **src)
    axb.set_xticks([spos[s] for s in steps], [f"{a:g} to {b:g}" for a, b in steps])
    axb.tick_params(axis="x", length=0, pad=3)
    axb.set_xlabel("Step between neighbouring sizes, energy capacity [MWh]", fontsize=st.FS_LABEL, labelpad=2)
    axb.set_xlim(-0.55, len(steps) - 0.45)
    axb.set_ylim(ymin - 0.05 * ymax, ymax * 1.38)
    axb.set_ylabel("Marginal value and cost" + NL + "[k€ per MWh and year]")
    axb.legend(handles=[Patch(facecolor=st.STORAGE, edgecolor=st.STORAGE, label="marginal operating value (interval, colours as in a)"),
                        Line2D([0], [0], color=st.INK, linewidth=1.3, label="marginal tank cost")],
               loc="upper right", ncol=1, handlelength=1.4, handleheight=0.9, borderaxespad=0.2, frameon=True, facecolor="white", edgecolor="none", framealpha=1.0)
    st.panel_label(axb, "b", "Marginal operating value against marginal tank cost")
    paths = st.save_figure(fig, 8, "storage_size")
    return family, paths, fd.write()


if __name__ == "__main__":
    fam, paths, csv = build()
    print(f"font {fam}: {len(paths)} files, data {csv.name}")
