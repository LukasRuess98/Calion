# -*- coding: utf-8 -*-
"""Baut Abb. 2-5 (Blautöne, Legenden außerhalb) NEU aus den bereits
berechneten Ergebnissen eines Laufs (outputs/<run_ts>/), ohne die
Solver-Kampagne erneut auszuführen. Nur für reine Stil-Änderungen an
bereits korrekten Daten gedacht.

Aufruf: python regenerate_figures.py [run_ts]
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import yaml

BASE_DIR = Path(__file__).resolve().parent


def latest_run_dir() -> Path:
    runs = sorted((BASE_DIR / "outputs").iterdir(), key=lambda p: p.name)
    return runs[-1]


run_ts = sys.argv[1] if len(sys.argv) > 1 else None
RUN_DIR = (BASE_DIR / "outputs" / run_ts) if run_ts else latest_run_dir()
FIG_DIR = RUN_DIR / "figures"
if not RUN_DIR.exists():
    raise SystemExit(f"Run-Ordner nicht gefunden: {RUN_DIR}")
print(f"Quelle: {RUN_DIR}")

with open(BASE_DIR / "config.yaml", "r", encoding="utf-8") as fh:
    CONFIG = yaml.safe_load(fh)

DT_H = CONFIG["study"]["timestep_min"] / 60.0
SITE_IDS = list(CONFIG["sites"].keys())
SITE_LABEL_DE = {sid: CONFIG["sites"][sid]["label_de"].split(" (")[0] for sid in SITE_IDS}
SITE_LABEL_SHORT = {"food": "Lebensmittel", "chemistry": "Chemie", "metal": "Metall", "paper": "Papier"}
SITE_ORDER = [s for s in ("food", "chemistry", "metal", "paper") if s in SITE_IDS]

# --- Palette (identisch zu agnes_p2h.py) -----------------------------------
OKABE_ITO = {"schwarz": "#000000", "blau": "#0072B2"}
BLUE_SHADES = ["#08306B", "#2171B5", "#4292C6", "#9ECAE1"]
BLUE_DARK, BLUE_MED, BLUE_MED2, BLUE_LIGHT = BLUE_SHADES
SITE_COLOR = dict(zip(("food", "chemistry", "metal", "paper"), BLUE_SHADES))
TECH_SHADES = ["#045A8D", "#2B8CBE", "#74A9CF", "#BDC9E1"]
TECH_COLOR = dict(zip(("hp", "ek", "gb", "tes"), TECH_SHADES))
TECH_LABEL = {"hp": "Wärmepumpe (HP)", "ek": "Elektrodenkessel (EK)", "gb": "Gaskessel (GB)", "tes": "Wärmespeicher (TES)"}
REGIME_COLOR = {"stromnev": BLUE_MED2, "agnes": BLUE_DARK}
REGIME_LS = {"stromnev": "--", "agnes": "-"}

# --- ZWF-Druckqualität (identisch zu agnes_p2h.py, 2026-10-26) -------------
FIG_WIDTH_CM = 16.0
FIG_WIDTH_IN = FIG_WIDTH_CM / 2.54


def fig_size(height_cm: float) -> tuple[float, float]:
    return (FIG_WIDTH_IN, height_cm / 2.54)


def _de_fmt(x: float, pos=None) -> str:
    if x == 0:
        return "0"
    s = f"{x:,.0f}" if abs(x) >= 1 else f"{x:.2f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


DE_FORMATTER = mticker.FuncFormatter(_de_fmt)


def apply_de_format(ax, axis: str = "y"):
    if axis in ("y", "both"):
        ax.yaxis.set_major_formatter(DE_FORMATTER)
    if axis in ("x", "both"):
        ax.xaxis.set_major_formatter(DE_FORMATTER)


plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7.5,
    "lines.linewidth": 0.9, "axes.linewidth": 0.8,
    "figure.dpi": 150, "savefig.dpi": 600, "axes.spines.top": False, "axes.spines.right": False,
})


def save_fig(fig, name: str):
    fig.savefig(FIG_DIR / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIG_DIR / f"{name}.png", bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {name}.pdf / .png")


# --- Analytik neu berechnen (billig, kein Solve) ----------------------------
def cfg_value(node):
    return node["value"]


def annuity_factor(wacc, lifetime_a):
    if wacc <= 1e-9:
        return 1.0 / lifetime_a
    return wacc / (1.0 - (1.0 + wacc) ** (-lifetime_a))


class ResolvedTariff:
    pass


def resolve_tariffs(voltage_level: str):
    sn = CONFIG["stromnev"]["by_level"][voltage_level]
    tar = CONFIG["tariffs"]
    alpha = cfg_value(tar["alpha"])
    f = cfg_value(tar["f"])
    beta = cfg_value(tar["beta_min_order"])
    t_B = cfg_value(tar["t_B_h"])
    k = cfg_value(tar["k_by_level"][voltage_level])
    KP = (1 - alpha) * k
    AP1 = 1000.0 * alpha * k / t_B
    AP2 = f * AP1
    h_star = 1000.0 * KP / (AP2 - AP1)
    rt = ResolvedTariff()
    rt.voltage_level = voltage_level
    rt.KP_eur_kw_a, rt.AP1_eur_mwh, rt.AP2_eur_mwh = KP, AP1, AP2
    rt.h_star_h = h_star
    rt.t_B_h = t_B
    rt.beta_min_order = beta
    rt.stromnev_ge2500h_lp = sn["pair_ge2500h"]["lp_eur_kw_a"]
    return rt


TARIFFS = {lvl: resolve_tariffs(lvl) for lvl in ("ms", "ns", "hs_ms")}

# --- Standort -> Ebene (aus table02_cases.csv) ------------------------------
table02 = pd.read_csv(RUN_DIR / "tables" / "table02_cases.csv")
label_to_id = {v: k for k, v in SITE_LABEL_DE.items()}
site_level = {}
for _, row in table02.iterrows():
    sid = label_to_id.get(row["Standort"].split(" (")[0], None)
    if sid:
        site_level[sid] = row["Spannungsebene"]

# %% ==========================================================================
# Abbildung 2
# ==============================================================================
def sigma_stromnev(h, lp):
    with np.errstate(divide="ignore"):
        return 1000.0 * lp / h


def sigma_agnes(h, KP, AP2_minus_AP1):
    with np.errstate(divide="ignore"):
        return np.minimum(1000.0 * KP / h, AP2_minus_AP1)


def fig02_analytics():
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.8))
    ax = axes[0]
    lvl = "ms"
    rt = TARIFFS[lvl]
    h_grid = np.geomspace(10, 8760, 400)
    s_nev = sigma_stromnev(h_grid, rt.stromnev_ge2500h_lp)
    s_agn = sigma_agnes(h_grid, rt.KP_eur_kw_a, rt.AP2_eur_mwh - rt.AP1_eur_mwh)
    ax.plot(h_grid, s_nev, color=REGIME_COLOR["stromnev"], ls=REGIME_LS["stromnev"], lw=1.8,
            label="StromNEV (>=2500h-Paar)")
    ax.plot(h_grid, s_agn, color=REGIME_COLOR["agnes"], ls=REGIME_LS["agnes"], lw=1.8, label="AgNes")
    ax.axvline(rt.h_star_h, color=OKABE_ITO["schwarz"], lw=0.9, ls=":")
    ax.text(rt.h_star_h, ax.get_ylim()[1] * 0.9 if ax.get_ylim()[1] else 1,
            f"  h*={rt.h_star_h:.0f} h", fontsize=7.5, rotation=90, va="top")
    ax.set_xscale("log")
    ax.set_xlabel("Bedarfsdauer h [h/a]")
    ax.set_ylabel("$\\sigma$ [EUR/MWh]")
    ax.set_title(f"(a) $\\sigma_{{NEV}}$ vs. $\\sigma_{{AgNes}}$ (Ebene {lvl.upper()})")
    ax.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)

    ax2 = axes[1]
    alpha_fine = np.linspace(0.30, 0.60, 61)
    f_fine = np.linspace(2.0, 3.5, 61)
    theta_rows = [{"alpha": a, "f": f_, "theta": (1 - a) / ((f_ - 1) * a)}
                  for a in alpha_fine for f_ in f_fine]
    fig02_theta = pd.DataFrame(theta_rows)
    piv = fig02_theta.pivot(index="f", columns="alpha", values="theta")
    cmap = plt.get_cmap("Blues")
    im = ax2.pcolormesh(piv.columns, piv.index, piv.values, cmap=cmap, shading="auto")
    cs = ax2.contour(piv.columns, piv.index, piv.values, levels=[1.0], colors=BLUE_DARK, linewidths=1.6)
    ax2.clabel(cs, fmt={1.0: "theta=1"}, fontsize=7.5)
    fig.colorbar(im, ax=ax2, label="theta = h*/t_B")
    ax2.set_xlabel("alpha (Kapazitätspreis-Erlösanteil)")
    ax2.set_ylabel("f = AP2/AP1")
    ax2.set_title("(b) theta(alpha, f)")

    fig.suptitle("Zusatzabbildung: Analytik – Aufschlagsvergleich und dimensionslose Kennzahl "
                 "(nicht Teil der Haupttext-Abbildungen)", y=1.03)
    fig.tight_layout()
    save_fig(fig, "fig02_analytics")


# %% ==========================================================================
# Abbildung 3
# ==============================================================================
def fig03_core_results():
    df_lcoh = pd.read_csv(RUN_DIR / "lcoh_inc.csv", dtype={"kennung": str})
    df_lcoh["kennung"] = df_lcoh["kennung"].str.zfill(2)  # CSV-Rundreise verliert führende Null (0 statt "00")
    caps_df = pd.read_csv(RUN_DIR / "fig03_core_results.csv").set_index("site_id")

    fig, axes = plt.subplots(1, 3, figsize=fig_size(6.2),
                              gridspec_kw={"width_ratios": [1.3, 1.0, 1.0]})

    ax = axes[0]
    kenn_order = ["00", "01", "10", "11"]
    kenn_label = {"00": "StromNEV Fix", "01": "StromNEV DA",
                  "10": "AgNes Fix", "11": "AgNes DA"}
    width = 0.2
    xpos = np.arange(len(kenn_order))
    site_handles = []
    for i, site in enumerate(SITE_ORDER):
        vals = [df_lcoh[(df_lcoh["site"] == site) & (df_lcoh["kennung"] == k)]["LCOH_inc_eur_mwh"].iloc[0]
                for k in kenn_order]
        bars = ax.bar(xpos + (i - 1.5) * width, vals, width=width, color=SITE_COLOR[site],
                       label=SITE_LABEL_SHORT[site])
        site_handles.append(bars)
    ax.set_xticks(xpos)
    ax.set_xticklabels([kenn_label[k] for k in kenn_order], fontsize=7, rotation=20, ha="right")
    ax.set_ylabel("$LCOH_{inc}$ [€/MWh$_{th}$]")
    apply_de_format(ax, "y")
    ax.set_title("(a) $LCOH_{inc}$ je Netzentgeltmodell\nund Beschaffung", fontsize=7.5, pad=4)

    ax = axes[1]
    bottom = np.zeros(len(SITE_ORDER))
    tech_handles = []
    for tech in ("hp", "ek", "gb"):
        vals = np.array([caps_df.loc[s, f"x_{tech}_kw"] / 1000.0 for s in SITE_ORDER])
        bars = ax.bar([SITE_LABEL_SHORT[s] for s in SITE_ORDER], vals, bottom=bottom,
                      color=TECH_COLOR[tech], label=TECH_LABEL[tech])
        tech_handles.append(bars)
        bottom += vals
    plt.setp(ax.get_xticklabels(), rotation=40, ha="right", fontsize=7)
    ax.set_ylabel("Erzeugerkapazität [MW$_{th}$]")
    apply_de_format(ax, "y")
    ax.set_title("(b) Anlagenauslegung", fontsize=8, pad=4)

    ax = axes[2]
    vals_tes = np.array([caps_df.loc[s, "x_tes_kwh"] / 1000.0 for s in SITE_ORDER])
    tes_bars = ax.bar([SITE_LABEL_SHORT[s] for s in SITE_ORDER], vals_tes, color=TECH_COLOR["tes"],
                      label=TECH_LABEL["tes"])
    plt.setp(ax.get_xticklabels(), rotation=40, ha="right", fontsize=7)
    ax.set_ylabel("Speicherkapazität [MWh$_{th}$]")
    apply_de_format(ax, "y")
    ax.set_title("(c) Wärmespeicher", fontsize=8, pad=4)

    fig.tight_layout()
    fig.subplots_adjust(bottom=0.37, wspace=0.45, top=0.85)
    site_leg_handles = [h[0] for h in site_handles]
    site_leg_labels = [SITE_LABEL_SHORT[s] for s in SITE_ORDER]
    fig.legend(site_leg_handles, site_leg_labels, loc="lower center", ncol=2,
               bbox_to_anchor=(0.19, -0.09), frameon=False, fontsize=7.5,
               title="Standorte (a)", title_fontsize=7.5)
    tech_leg_handles = [h[0] for h in tech_handles] + [tes_bars[0]]
    tech_leg_labels = [TECH_LABEL[t] for t in ("hp", "ek", "gb")] + [TECH_LABEL["tes"]]
    fig.legend(tech_leg_handles, tech_leg_labels, loc="lower center", ncol=2,
               bbox_to_anchor=(0.70, -0.09), frameon=False, fontsize=7.5,
               title="Technologien (b, c)", title_fontsize=7.5)
    save_fig(fig, "fig03_core_results")


# %% ==========================================================================
# Abbildung 4
# ==============================================================================
def fig04_load_duration():
    # HINWEIS: dieses leichtgewichtige Skript lädt keine rohen Standort-
    # Lastgänge (nur bereits berechnete CSV/parquet-Outputs) und kann daher
    # die graue "vor Elektrifizierung"-Jahresdauerlinie + "C nach Regel"
    # (ZWF-Nutzeranforderung 2026-10-26, s. agnes_p2h.py::fig04_load_duration)
    # NICHT reproduzieren. Für diese Erweiterung bitte agnes_p2h.py (vollen
    # Lauf) verwenden - hier nur Stil-/Formatangleichung (Breite, Schrift,
    # Dezimalkomma, Kurz-Standortnamen, kein Bildtitel, gemeinsame Legende).
    ldc = pd.read_csv(RUN_DIR / "fig04_load_duration.csv")
    kpi = pd.read_parquet(RUN_DIR / "kpi_s1_s4.parquet")

    def make_run_id(site):
        return f"{site}__ELEC__agnes__dayahead__optimize__1h"

    fig, axes = plt.subplots(2, 2, figsize=fig_size(14.0))
    legend_handles = None
    for ax, site in zip(axes.flat, SITE_ORDER):
        sub = ldc[ldc["site"] == site].sort_values("rank_h")
        if sub.empty:
            ax.set_visible(False)
            continue
        run_id = make_run_id(site)
        row = kpi[kpi["run_id"] == run_id]
        if row.empty:
            ax.set_visible(False)
            continue
        kpi_row = row.iloc[0]
        C = kpi_row["C_kw"]
        p_sorted = sub["P_kw"].to_numpy()
        hours = sub["rank_h"].to_numpy()
        ax.plot(hours, p_sorted / 1000.0, color=OKABE_ITO["schwarz"], lw=1.0, label="Jahresdauerlinie $P_t$ (gekoppelt)")
        ax.axhline(C / 1000.0, color=BLUE_DARK, lw=1.0, ls="-", label="C optimal (bestellt)")
        ax.axhline(kpi_row["P_max_kw"] / 1000.0, color=BLUE_MED2, lw=0.9, ls="--", label="$P_{max}$")
        rt = TARIFFS[site_level[site]]
        ax.axvline(rt.h_star_h, color=BLUE_MED, lw=0.8, ls=":", label="h*")
        above = p_sorted > C
        ax.fill_between(hours, C / 1000.0, p_sorted / 1000.0, where=above,
                         color=BLUE_LIGHT, alpha=0.5, label="$E_2$-Fläche")
        ax.set_title(SITE_LABEL_SHORT[site])
        ax.set_xlim(0, 8760)
        ax.set_xlabel("Dauer [h/a]")
        ax.set_ylabel("Leistung [MW]")
        apply_de_format(ax, "y")
        if legend_handles is None:
            legend_handles, legend_labels = ax.get_legend_handles_labels()
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.14)
    fig.legend(legend_handles, legend_labels, loc="lower center", ncol=3,
               bbox_to_anchor=(0.5, -0.06), frameon=False, fontsize=7.5)
    save_fig(fig, "fig04_load_duration")


# %% ==========================================================================
# Abbildung 5
# ==============================================================================
def fig05_breakeven():
    from matplotlib.patches import Patch

    df_breakeven = pd.read_csv(RUN_DIR / "breakeven.csv")
    GAS_PRICE = cfg_value(CONFIG["energy"]["gas_eur_mwh_hu"])
    CO2_PRICE = cfg_value(CONFIG["energy"]["co2_eur_t"])

    fig, axes = plt.subplots(1, 2, figsize=(10.0, 3.8))
    regimes = CONFIG["design"]["netz_regimes"]
    xpos = np.arange(len(SITE_ORDER))
    regime_hatch = {"stromnev": "//", "agnes": None}
    regime_label = {"stromnev": "StromNEV", "agnes": "AgNes"}
    bar_w, gap = 0.30, 0.04
    single_w = 0.42

    for ax, kind, label, ref, unit in (
        (axes[0], "gas", "Gaspreis-Break-even", GAS_PRICE, "EUR/MWh$_{Hu}$"),
        (axes[1], "co2", "CO$_2$-Preis-Break-even", CO2_PRICE, "EUR/t"),
    ):
        sub = df_breakeven[df_breakeven["kind"] == kind]
        for si, site in enumerate(SITE_ORDER):
            avail = []
            for regime in regimes:
                row = sub[(sub["site"] == site) & (sub["netz_regime"] == regime)]
                if len(row) and bool(row.iloc[0]["found"]):
                    avail.append((regime, float(row.iloc[0]["breakeven"])))
            n = len(avail)
            if n == 0:
                continue
            if n == 1:
                regime, val = avail[0]
                ax.bar(si, val, width=single_w, color=SITE_COLOR[site],
                       hatch=regime_hatch[regime], edgecolor=OKABE_ITO["schwarz"], linewidth=0.6)
            else:
                for j, (regime, val) in enumerate(avail):
                    offset = (j - (n - 1) / 2) * (bar_w + gap)
                    ax.bar(si + offset, val, width=bar_w, color=SITE_COLOR[site],
                           hatch=regime_hatch[regime], edgecolor=OKABE_ITO["schwarz"], linewidth=0.6)
        ax.axhline(ref, color=OKABE_ITO["schwarz"], lw=1.0, ls=":")
        ax.set_xticks(xpos)
        ax.set_xticklabels([SITE_LABEL_DE[s] for s in SITE_ORDER], rotation=20, ha="right")
        ax.set_xlim(-0.6, len(SITE_ORDER) - 0.4)
        ax.set_ylabel(f"Break-even [{unit}]")
        ax.set_title(label)
        legend_elems = [
            Patch(facecolor="#D9D9D9", edgecolor=OKABE_ITO["schwarz"], hatch=regime_hatch["stromnev"],
                  label=regime_label["stromnev"]),
            Patch(facecolor="#D9D9D9", edgecolor=OKABE_ITO["schwarz"], label=regime_label["agnes"]),
            plt.Line2D([0], [0], color=OKABE_ITO["schwarz"], lw=1.0, ls=":",
                       label=f"Referenz-Szenariowert ({ref:.0f})"),
        ]
        ax.legend(handles=legend_elems, frameon=False, fontsize=7, loc="lower center",
                  bbox_to_anchor=(0.5, 1.12), ncol=3)
    fig.tight_layout()
    fig.subplots_adjust(top=0.72)
    fig.suptitle("Abb. 4: Fossiler Break-even je Standort x Netzregime (Hybrid-ELEC vs. GAS, Day-Ahead)", y=1.1)
    save_fig(fig, "fig05_breakeven")


if __name__ == "__main__":
    print("Baue Zusatzabbildung (Analytik, nicht im Haupttext)...")
    fig02_analytics()
    print("Baue Abb. 2...")
    fig03_core_results()
    print("Baue Abb. 3...")
    fig04_load_duration()
    print("Baue Abb. 4...")
    fig05_breakeven()
    print("Fertig.")
