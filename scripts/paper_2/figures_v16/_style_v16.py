"""v16 figure style (order v16_Abbildungen.md, rules R3, R6, R7). Imports palette and ink tokens from ``figures/_style.py`` and adds only what
the order fixes: ECM format, two font variants, panel letters, interval bars with the resolved / not-resolved coding, export.

Font variants (Lukas chose serif on 2026-12-22, v16.1; the sans variant stays available for the pilot only):
  ``serif``  Latin Modern Roman (the face of the LaTeX text; OTF files of the local MiKTeX tree), maths in Computer Modern
  ``sans``   the stack of ``_style.py`` (Frutiger LT Com 45 Light, then Arial, then DejaVu Sans)
Export: PDF (Type 42, fonts embedded), SVG (text kept as text), PNG at 600 dpi. No bbox_inches="tight": the page width stays exactly 90 / 190 mm.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "figures"))
import _style as base  # noqa: E402  (palette, ink tokens, FONT_STACK)

FIG_DIR = Path(__file__).resolve().parents[3] / "results" / "paper2_figures" / "v16"

# ── colours (R6) ─────────────────────────────────────────────────────────────
STORAGE = base.FHG_GREEN        # #179C7D  hub TES, storage
HP = base.FHG_BLUE              # #005B7F  heat pump
REF = base.P1_SILVER            # #8C9EA8  reference / without storage / without HP
WORSE = base.FHG_ORANGE         # #F58220  deterioration, congestion
WORSE_DARK, WORSE_LIGHT = "#A8520A", "#FBC48F"
INK, INK_SOFT, INK_MUTED, GRID = base.INK, base.INK_SOFT, base.INK_MUTED, base.GRID

# ── ECM format (R7) ──────────────────────────────────────────────────────────
MM = 1 / 25.4
W_SINGLE, W_DOUBLE = 90 * MM, 190 * MM
FS_TICK, FS_LABEL, FS_NOTE, FS_PANEL = 7.5, 8.0, 7.2, 9.0      # points in print, none below 7 pt
LW_MIN = 0.5                                                   # no line thinner than 0.5 pt

LM_DIR = Path(r"C:/Users/LKR/AppData/Local/Programs/MiKTeX/fonts/opentype/public/lm")   # Latin Modern of the local TeX tree (CFF OpenType)
LM_FAMILY = "LM Roman TT"                                                                # converted copy, see _lm_ttf.py


def _register_lm() -> bool:
    """Register Latin Modern as TrueType (matplotlib embeds fonts as TrueType only; CFF files give a font type mismatch in the PDF)."""
    from _lm_ttf import lm_ttf_files
    try:
        for p in lm_ttf_files(LM_DIR, FIG_DIR / "_fonts"):
            fm.fontManager.addfont(str(p))
    except FileNotFoundError:
        return False
    return True


def apply(variant: str = "serif") -> str:
    """Install rcParams for a font variant; returns the family name actually used."""
    base.apply_rcparams()
    if variant == "serif":
        if not _register_lm():
            raise SystemExit("Latin Modern files not found: " + str(LM_DIR))
        family = LM_FAMILY
        plt.rcParams.update({"font.family": "serif", "font.serif": [family], "mathtext.fontset": "cm"})
    elif variant == "sans":
        family = next((f for f in base.FONT_STACK if any(f == x.name for x in fm.fontManager.ttflist)), "DejaVu Sans")
        plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": base.FONT_STACK, "mathtext.fontset": "custom",
                             "mathtext.rm": family, "mathtext.it": f"{family}:italic", "mathtext.bf": f"{family}:bold"})
    else:
        raise ValueError(variant)
    plt.rcParams.update({
        "font.size": FS_TICK, "axes.labelsize": FS_LABEL, "xtick.labelsize": FS_TICK, "ytick.labelsize": FS_TICK, "legend.fontsize": FS_NOTE,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "grid.linewidth": LW_MIN, "grid.color": GRID, "lines.linewidth": 0.9, "hatch.linewidth": LW_MIN,
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none", "axes.spines.top": False, "axes.spines.right": False,
        "axes.axisbelow": True, "figure.dpi": 150,
    })
    return family


def new_figure(width_mm: float, height_mm: float):
    return plt.figure(figsize=(width_mm * MM, height_mm * MM))


def panel_label(ax, letter: str, title: str = "", dx: float = -0.0, y: float = 1.045) -> None:
    """Bold '(a)' at the top left of the axes (R6), optional regular-weight short title behind it."""
    t = ax.text(dx, y, f"({letter})", transform=ax.transAxes, fontsize=FS_PANEL, fontweight="bold", va="bottom", ha="left", color=INK)
    if title:
        ax.annotate(f"  {title}", xy=(1, 0.5), xycoords=t, va="center", ha="left", fontsize=FS_LABEL, color=INK)


def style_axes(ax, grid_axis: str = "y") -> None:
    ax.grid(True, axis=grid_axis, linewidth=LW_MIN, color=GRID)
    ax.grid(False, axis="x" if grid_axis == "y" else "y")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=2.5, width=0.6, colors=INK_SOFT, labelcolor=INK)


def zero_line(ax, horizontal: bool = True) -> None:
    """The zero line is always visible (R3): INK_SOFT, 0.8 pt."""
    (ax.axhline if horizontal else ax.axvline)(0, color=INK_SOFT, linewidth=0.8, zorder=3)


def interval_bar(ax, x: float, lo: float, hi: float, color: str, width: float = 0.34, resolved: bool = True, min_h: float = 0.0, zorder: float = 4):
    """Floating bar from the certified lower to the upper bound (R3). Resolved (zero outside [lo, hi]) = filled; not resolved = hollow with grey edge."""
    h = max(hi - lo, min_h)
    kw = dict(facecolor=color, edgecolor=color, linewidth=0.6) if resolved else dict(facecolor="white", edgecolor=INK_MUTED, linewidth=0.8)
    r = Rectangle((x - width / 2, lo - (h - (hi - lo)) / 2), width, h, zorder=zorder, **kw)
    ax.add_patch(r)
    return r


def fmt(v: float, nd: int = 2, sign: bool = False) -> str:
    s = f"{abs(v):,.{nd}f}"
    return ("\u2212" if v < 0 else ("+" if sign else "")) + s


def fmt_iv(lo: float, hi: float, nd: int = 2, sign: bool = False) -> str:
    """Interval text, rounded OUTWARD (v16.1 rule 3: lower bound down, upper bound up)."""
    import math
    f = 10 ** nd
    lo, hi = math.floor(lo * f + 1e-9) / f, math.ceil(hi * f - 1e-9) / f
    return f"{fmt(lo, nd, sign)} to {fmt(hi, nd, sign)}"


def storage_label(e_mwh: float, v_m3: float) -> str:
    """R5: storage always with MWh and m3."""
    return f"{e_mwh:,.0f} MWh ({v_m3:,.0f} m\u00b3)"


def metadata(title: str) -> dict:
    return {"Title": title, "Creator": "", "Producer": "", "Author": "", "Subject": "", "Keywords": ""}


def save_figure(fig, n: int | str, slug: str, variant: str | None = None, dpi: int = 600, formats=("pdf", "svg", "png")) -> list[Path]:
    """Figure_<n>.pdf (manuscript order) plus the descriptive name; the pilot adds the variant to both names."""
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    suffix = f"_{variant}" if variant else ""
    out = []
    for stem in (f"Figure_{n}{suffix}", f"F{n}_{slug}{suffix}"):
        for ext in formats:
            p = FIG_DIR / f"{stem}.{ext}"
            kw = {"metadata": metadata(f"Figure {n}")} if ext in ("pdf", "svg") else {}
            if ext == "svg":
                kw["metadata"] = {"Title": f"Figure {n}", "Creator": "", "Date": None}
            if ext == "png":
                kw = {"metadata": {"Software": ""}}
            fig.savefig(p, dpi=dpi, **kw)
            out.append(p)
    plt.close(fig)
    return out
