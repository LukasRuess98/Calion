"""F5 Mechanism of the hub TES value, DHN-A without HP (190 mm, 3 panels). No solver, nothing typed in (R1).

(a) one week (median week of the heating period, v16.1: chosen by rule from v16/tables/woche_f5a.csv), lowered supply with 45 degC return, hub TES:
    day-ahead price; storage charge (+) and discharge (-) with state of charge; electricity of the gas CHP and the GT with the hub TES and in the reference run (no storage).
(b) energy charged into / discharged from the hub TES per price quartile of the year (quartile 1 = cheapest hours), three temperature levels.
(c) change of annual heat generation by generator when the hub TES is added (hub run - reference run), and hours with a full feed line without / with the store.

Sources: dispatch_hourly.csv and the solution dump of the two runs of the lowered-supply pair (panel a), v15/tables/hub_mechanismus.csv (panels b, c). Values of panels (b), (c) are
those of the best solution found (incumbent), not certified bounds (stated in the figure data). usage: python scripts/paper_2/figures_v16/fig_f5_mechanism.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _data_v16 as dv  # noqa: E402
import _style_v16 as st  # noqa: E402
from matplotlib.gridspec import GridSpec, GridSpecFromSubplotSpec  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

NL = chr(10)
LEVELS = ("HK0", "HK2", "HK2RL35")
NAME1 = {"HK0": "measured", "HK2": "lowered supply, 45 °C return", "HK2RL35": "lowered supply, 35 °C return"}
SHORT = {"HK0": "measured", "HK2": "lowered, 45 °C", "HK2RL35": "lowered, 35 °C"}
COL = {"HK0": "#9ADBC9", "HK2": st.STORAGE, "HK2RL35": "#0A5C4A"}          # shades of the storage green: lighter = measured, darker = lower return temperature
REF_RUN, HUB_RUN = "SB-HK2-WP0-T0-none", "SB-HK2-WP0-T146-hub"
SRC_MECH, SRC_WEEK = "v15/tables/hub_mechanismus.csv", "v16/tables/woche_f5a.csv"
NOTE_INC = "best solution found (incumbent), not a certified bound"
CLASSES = (("WI", "phys_{}_AVA_GWh"), ("BCHP", "phys_{}_BMHKW_heat_GWh"), ("GCHP + GT", "phys_{}_HKW_GTOST_heat_GWh"), ("GB", "phys_{}_boiler_heat_GWh"), ("EB", "phys_{}_P2H_heat_GWh"))


def dump_series(rid: str, runs: pd.DataFrame, names: tuple[str, ...]) -> dict[str, np.ndarray]:
    v = json.loads((dv.run_dir(rid, runs) / "full_solution_dump.json").read_text(encoding="utf-8"))["vars"]
    out = {}
    for n in names:
        x = v[n]
        out[n] = np.asarray(list(x.values()) if isinstance(x, dict) else x, dtype=float)
    return out


def pick_week(wk: pd.DataFrame) -> pd.Series:
    """Median week of the heating period: the heating-period week whose discharge is closest to the median of the heating-period weeks."""
    h = wk[wk.heating_season.astype(bool)]
    med = h.discharge_MWh.median()
    return h.loc[(h.discharge_MWh - med).abs().idxmin()]


def build():
    family = st.apply("serif")
    runs = dv.load_runs()                                                                          # R2
    for r in (REF_RUN, HUB_RUN):
        assert runs.loc[r, "point_status"] in dv.OK_STATUS
    mech = pd.read_csv(dv.V15_TABLES / "hub_mechanismus.csv", encoding="utf-8", encoding_errors="replace").set_index("HK")
    for lvl in LEVELS:
        for rid in (mech.loc[lvl, "ref"], mech.loc[lvl, "run"]):
            assert runs.loc[rid, "point_status"] in dv.OK_STATUS and rid in runs.index                # R2
    wk = pd.read_csv(dv.V16_TABLES / "woche_f5a.csv")
    w = pick_week(wk)
    t0, t1 = pd.Timestamp(w.start), pd.Timestamp(w.end) + pd.Timedelta(days=1)
    fd = dv.FigData("F5")

    # ── hourly data of the week ────────────────────────────────────────────────
    hh, hr = dv.hourly(HUB_RUN, runs), dv.hourly(REF_RUN, runs)
    dh = dump_series(HUB_RUN, runs, ("HKW_Pel", "GTOST_Pel"))
    dr = dump_series(REF_RUN, runs, ("HKW_Pel", "GTOST_Pel"))
    assert len(hh) == len(dh["HKW_Pel"]) == len(dr["HKW_Pel"]) == 8760
    el_hub = pd.Series(dh["HKW_Pel"] + dh["GTOST_Pel"], index=hh.timestamp)
    el_ref = pd.Series(dr["HKW_Pel"] + dr["GTOST_Pel"], index=hr.timestamp)
    m = ((hh.timestamp >= t0) & (hh.timestamp < t1)).to_numpy()
    tt = hh.timestamp[m]
    price = hh.lambda_buy_eur_MWh[m].to_numpy()
    qc, qd = hh.Q_storage_charge_MW[m].to_numpy(), hh.Q_storage_discharge_MW[m].to_numpy()
    soc = hh.SOC_MWh[m].to_numpy()
    e_hub, e_ref = el_hub.loc[tt].to_numpy(), el_ref.loc[tt].to_numpy()
    end = pd.read_csv(dv.V14_TABLES / "endtabelle.csv")
    cap = float(end[(end.HK == "HK2") & (end.WP_MW == 0) & (end.site == "hub")].E_MWh.iloc[0])
    vol = float(end[(end.HK == "HK2") & (end.WP_MW == 0) & (end.site == "hub")].V_m3.iloc[0])

    sat = dv.feeder_saturation(HUB_RUN, runs)["any"].to_numpy()[m]                                 # hours with a feed line at >= 99 % of its mass-flow limit (hub run)
    fig = st.new_figure(190, 158)
    gs = GridSpec(2, 2, figure=fig, left=0.10, right=0.925, top=0.955, bottom=0.105, hspace=0.30, wspace=0.40, height_ratios=[1.0, 1.0])
    # ── (a) three stacked rows sharing the time axis ──────────────────────────
    ga = GridSpecFromSubplotSpec(3, 1, subplot_spec=gs[0, :], hspace=0.12, height_ratios=[1.05, 1.15, 1.0])
    a1, a2, a3 = fig.add_subplot(ga[0]), fig.add_subplot(ga[1], sharex=None), fig.add_subplot(ga[2])
    x = np.arange(len(tt)) / 24.0
    for ax in (a1, a2, a3):
        st.style_axes(ax)
        ax.set_xlim(0, len(tt) / 24.0)
    a1.step(x, price, where="post", color=st.INK, linewidth=0.8)
    a1.set_ylabel("Day-ahead" + NL + "price [€/MWh]")
    a1.set_ylim(20, 345)
    st.zero_line(a2)
    a2.bar(x + 1 / 48, qc, width=1 / 24, color=st.STORAGE, linewidth=0, zorder=4)
    a2.bar(x + 1 / 48, -qd, width=1 / 24, color=COL["HK0"], edgecolor=st.STORAGE, linewidth=0.3, zorder=4)
    a2.set_ylabel("Hub TES" + NL + "power [MW]")
    a2.set_ylim(-58, 58)
    a2b = a2.twinx()
    a2b.spines["right"].set_visible(True)
    a2b.plot(x + 1 / 48, soc, color=st.INK, linewidth=0.8, zorder=6)
    a2b.set_ylim(0, 150)
    a2b.set_ylabel("State of charge [MWh]")
    a2b.tick_params(length=2.5, width=0.6, colors=st.INK_SOFT, labelcolor=st.INK)
    a3.step(x, e_ref, where="post", color=st.REF, linewidth=1.0)
    a3.step(x, e_hub, where="post", color=st.STORAGE, linewidth=1.0)
    a3.set_ylabel("GCHP + GT" + NL + "electricity [MW]")
    days = pd.date_range(t0, t1, freq="D", inclusive="left")
    for ax in (a1, a2):
        ax.tick_params(axis="x", labelbottom=False)
    a3.set_xticks(np.arange(len(days)) + 0.5, [d.strftime("%a %d %b") for d in days])
    a3.tick_params(axis="x", length=0, pad=3)
    for ax in (a1, a2, a3):
        for k in range(1, len(days)):
            ax.axvline(k, color=st.GRID, linewidth=0.5, zorder=1)
    a1.legend(handles=[Patch(facecolor=st.STORAGE, edgecolor=st.STORAGE, label="hub TES charge"), Patch(facecolor=COL["HK0"], edgecolor=st.STORAGE, linewidth=0.3, label="hub TES discharge"),
                       Line2D([0], [0], color=st.INK, linewidth=0.8, label="state of charge")], loc="upper right", ncol=3, handlelength=1.4, borderaxespad=0.2, frameon=True,
              facecolor="white", edgecolor="none", framealpha=0.9, columnspacing=1.4)
    a3.legend(handles=[Line2D([0], [0], color=st.REF, linewidth=1.0, label="without storage"), Line2D([0], [0], color=st.STORAGE, linewidth=1.0, label="with hub TES"), Patch(facecolor="#E3E8EB", edgecolor="none", label="feed line full")],
              loc="upper right", ncol=3, handlelength=1.6, borderaxespad=0.2, frameon=True, facecolor="white", edgecolor="none", framealpha=0.9)
    k0 = 0
    while k0 < len(sat):                                                                           # shade the congested hours (grey, behind the data)
        if sat[k0]:
            k1 = k0
            while k1 + 1 < len(sat) and sat[k1 + 1]:
                k1 += 1
            for ax in (a1, a2, a3):
                ax.axvspan(k0 / 24.0, (k1 + 1) / 24.0, facecolor="#E3E8EB", edgecolor="none", zorder=0)
            k0 = k1 + 1
        else:
            k0 += 1
    fig.align_ylabels([a1, a2, a3])
    d0, d1 = pd.Timestamp(w.start), pd.Timestamp(w.end)
    st.panel_label(a1, "a", f"{d0.day}–{d1.day} {d1.strftime('%B %Y')} (median week of the heating period), lowered supply, 45 °C return, hub TES {cap:,.0f} MWh ({vol:,.0f} m³)", y=1.06)
    src_w = dict(source_file="dispatch_hourly.csv and solution dump of the lowered-supply pair (hub run and reference run)", source_sel=f"week {w.week}: {w.start} to {w.end}")
    for i, ts in enumerate(tt):
        xs = ts.strftime("%Y-%m-%d %H:00")
        fd.add("a", "day-ahead price", xs, value=float(price[i]), unit="EUR/MWh", source_col="lambda_buy_eur_MWh", **src_w)
        fd.add("a", "hub TES charge", xs, value=float(qc[i]), unit="MW", source_col="Q_storage_charge_MW", **src_w)
        fd.add("a", "hub TES discharge", xs, value=float(qd[i]), unit="MW", source_col="Q_storage_discharge_MW", **src_w)
        fd.add("a", "state of charge", xs, value=float(soc[i]), unit="MWh", source_col="SOC_MWh", **src_w)
        fd.add("a", "GCHP + GT electricity, without storage", xs, value=float(e_ref[i]), unit="MW", source_col="HKW_Pel + GTOST_Pel (solution dump, reference run)", **src_w)
        fd.add("a", "GCHP + GT electricity, with hub TES", xs, value=float(e_hub[i]), unit="MW", source_col="HKW_Pel + GTOST_Pel (solution dump, hub run)", **src_w)
        fd.add("a", "congested hour (grey shading)", xs, value=float(sat[i]), unit="0/1", source_col="feed-line mass flow >= 99 % of limit (pipe_state_hourly.parquet, hub run)", **src_w)

    # ── (b) charge / discharge per price quartile ─────────────────────────────
    axb = fig.add_subplot(gs[1, 0])
    st.style_axes(axb)
    st.zero_line(axb)
    bw = 0.25
    qlab = []
    pq = [float(mech.loc["HK0", f"timing_price_q_{k}"]) for k in (1, 2, 3)]
    assert all(abs(float(mech.loc[l_, f"timing_price_q_{k}"]) - pq[k - 1]) < 1e-9 for l_ in LEVELS for k in (1, 2, 3))     # same price series for the three levels
    qlab = [f"up to {pq[0]:.0f}", f"{pq[0]:.0f} to {pq[1]:.0f}", f"{pq[1]:.0f} to {pq[2]:.0f}", f"above {pq[2]:.0f}"]
    qtop = ["1 (cheapest)", "2", "3", "4 (dearest)"]
    for k in range(4):
        for j, lvl in enumerate(LEVELS):
            xk = k + (j - 1) * (bw + 0.03)
            c, d = float(mech.loc[lvl, f"timing_charge_by_q_{k + 1}"]), float(mech.loc[lvl, f"timing_discharge_by_q_{k + 1}"])
            axb.bar(xk, c, width=bw, color=COL[lvl], linewidth=0, zorder=4)
            axb.bar(xk, -d, width=bw, color=COL[lvl], linewidth=0, zorder=4)
            for v, kind in ((c, "charge"), (d, "discharge")):
                fd.add("b", f"{kind} per price quartile, {NAME1[lvl]}", f"quartile {k + 1} ({qlab[k]} EUR/MWh)", value=v, unit="GWh/a", source_file=SRC_MECH, source_sel=f"HK={lvl}",
                       source_col=f"timing_{kind}_by_q_{k + 1}", note=NOTE_INC)
    axb.set_xticks(range(4), [qtop[k] + NL + q for k, q in enumerate(qlab)])
    axb.tick_params(axis="x", length=0, pad=3, labelsize=st.FS_NOTE)
    axb.set_xlim(-0.55, 3.55)
    axb.set_ylim(-14, 33)
    axb.set_xlabel("Price quartile of the year [€/MWh]")
    axb.set_ylabel("Hub TES, energy per year [GWh/a]")
    axb.text(0.995, 0.97, "charge", transform=axb.transAxes, ha="right", va="top", fontsize=st.FS_NOTE, color=st.INK_SOFT)
    axb.text(0.995, 0.03, "discharge", transform=axb.transAxes, ha="right", va="bottom", fontsize=st.FS_NOTE, color=st.INK_SOFT)
    st.panel_label(axb, "b", "Charge and discharge by electricity price")

    # ── (c) change of annual heat by generator + hours with a full feed line ─
    gc = GridSpecFromSubplotSpec(2, 1, subplot_spec=gs[1, 1], hspace=0.62, height_ratios=[1.45, 1.15])
    c1, c2 = fig.add_subplot(gc[0]), fig.add_subplot(gc[1])
    for ax in (c1, c2):
        st.style_axes(ax, grid_axis="x")
    st.zero_line(c1, horizontal=False)
    bh = 0.26
    for i, (cname, pat) in enumerate(CLASSES):
        for j, lvl in enumerate(LEVELS):
            colname_t, colname_r = pat.format("t"), pat.format("ref")
            dlt = float(mech.loc[lvl, colname_t]) - float(mech.loc[lvl, colname_r])
            y = i + (j - 1) * (bh + 0.03)
            c1.barh(y, dlt, height=bh, color=COL[lvl], linewidth=0, zorder=4)
            fd.add("c", f"change of annual heat, {NAME1[lvl]}", cname, value=dlt, unit="GWh/a", source_file=SRC_MECH, source_sel=f"HK={lvl}",
                   source_col=f"{colname_t} minus {colname_r}", note=NOTE_INC)
    c1.set_yticks(range(len(CLASSES)), [c for c, _ in CLASSES])
    c1.invert_yaxis()
    c1.tick_params(axis="y", length=0)
    c1.set_xlim(-12, 12)
    c1.set_xlabel("Change of annual heat generation [GWh/a]")
    for j, lvl in enumerate(LEVELS):
        sref, st_ = int(mech.loc[lvl, "phys_ref_sat_any_h"]), int(mech.loc[lvl, "phys_t_sat_any_h"])
        y = j
        c2.barh(y - 0.17, sref, height=0.3, color=st.REF, linewidth=0, zorder=4)
        c2.barh(y + 0.17, st_, height=0.3, color=COL[lvl], linewidth=0, zorder=4)
        c2.text(sref + 60, y - 0.17, f"{sref:,}", va="center", ha="left", fontsize=st.FS_NOTE, color=st.INK)
        c2.text(st_ + 60, y + 0.17, f"{st_:,} ({st_ - sref:+,})", va="center", ha="left", fontsize=st.FS_NOTE, color=st.INK)
        for kind, v, col in (("without storage", sref, "phys_ref_sat_any_h"), ("with hub TES", st_, "phys_t_sat_any_h")):
            fd.add("c", f"hours with a full feed line, {kind}", NAME1[lvl], value=float(v), unit="h/a", source_file=SRC_MECH, source_sel=f"HK={lvl}", source_col=col,
                   note="at least one of the three feed lines at >= 99 % of its mass-flow limit; " + NOTE_INC)
    c2.set_yticks(range(3), [NAME1[l_].replace(", ", "," + NL) for l_ in LEVELS])
    c2.invert_yaxis()
    c2.tick_params(axis="y", length=0)
    c2.set_xlim(0, 7300)
    c2.set_xlabel("Hours with a full feed line [h/a]")
    c2.legend(handles=[Patch(facecolor=st.REF, edgecolor=st.REF, label="without storage"), Patch(facecolor=st.STORAGE, edgecolor=st.STORAGE, label="with hub TES")], loc="upper right",
              ncol=2, handlelength=1.2, borderaxespad=0.1, frameon=True, facecolor="white", edgecolor="none", framealpha=0.9, columnspacing=1.0)
    st.panel_label(c1, "c", "Generation and congestion", y=1.07)
    fig.legend(handles=[Patch(facecolor="white", edgecolor="white", label="Panels (b) and (c):")] + [Patch(facecolor=COL[l_], edgecolor=COL[l_], label=NAME1[l_]) for l_ in LEVELS],
               loc="lower center", ncol=4, handlelength=1.4, frameon=False, bbox_to_anchor=(0.5, 0.0), columnspacing=2.2)
    paths = st.save_figure(fig, 5, "mechanism")
    return family, paths, fd.write(), w


if __name__ == "__main__":
    fam, paths, csv, week = build()
    print(f"font {fam}: week {week.week} {week.start}..{week.end}; {len(paths)} files; data {csv.name}")
