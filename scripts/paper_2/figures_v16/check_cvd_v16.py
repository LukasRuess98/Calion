"""Colour-vision-deficiency and greyscale check of the v16 figure PNGs (no extra packages).

Simulation: Machado, Oliveira & Fernandes (2009), severity 1.0, applied in linear sRGB (deuteranopia, protanopia, tritanopia).
Greyscale: ITU-R BT.601 luma on gamma-encoded sRGB (what a b/w print does).
Writes <Figure>_cvd.png (original + 3 simulations + greyscale in one sheet) and a table of the smallest colour distances (CIE76 dE in Lab, D65)
between the series colours of the figure under each simulation.

usage: python scripts/paper_2/figures_v16/check_cvd_v16.py Figure_3_serif [Figure_3_sans ...] [--palette F3]
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _style_v16 as st  # noqa: E402

MACHADO = {
    "deuteranopia": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]),
    "protanopia": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]),
    "tritanopia": np.array([[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]),
}
PALETTE = {   # series colours of each figure (name -> hex); extended per figure
    "F3": {"without HP (grey)": st.REF, "with HP (blue)": st.HP, "feeder WI (dark orange)": st.WORSE_DARK, "feeder BCHP (orange)": st.WORSE,
           "feeder GT (light orange)": st.WORSE_LIGHT, "marker (ink)": st.INK},
}


def to_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def simulate(rgb01, kind):
    return to_srgb(to_lin(rgb01) @ MACHADO[kind].T)


def grey(rgb01):
    y = rgb01[..., 0] * 0.299 + rgb01[..., 1] * 0.587 + rgb01[..., 2] * 0.114
    return np.repeat(y[..., None], 3, axis=-1)


def lab(rgb01):
    m = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = (to_lin(rgb01) @ m.T) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def hex01(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0


def sheet(name: str, width_px: int = 1500) -> Path:
    im = Image.open(st.FIG_DIR / f"{name}.png").convert("RGB")
    h = int(im.height * width_px / im.width)
    a = np.asarray(im.resize((width_px, h), Image.LANCZOS), float) / 255.0
    tiles = [("original", a)] + [(k, simulate(a, k)) for k in MACHADO] + [("greyscale", grey(a))]
    cols, rows = 2, 3
    canvas = np.ones((rows * (h + 30), cols * width_px, 3))
    from PIL import ImageDraw
    img = Image.fromarray((canvas * 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    for i, (lab_, arr) in enumerate(tiles):
        r, c = divmod(i, cols)
        img.paste(Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)), (c * width_px, r * (h + 30) + 30))
        dr.text((c * width_px + 10, r * (h + 30) + 8), f"{name}: {lab_}", fill=(0, 0, 0))
    out = st.FIG_DIR / f"{name}_cvd.png"
    img.save(out)
    return out


def distances(fig_key: str) -> list[dict]:
    pal = PALETTE[fig_key]
    rows = []
    for view in ("normal", *MACHADO, "greyscale"):
        cols = {}
        for n, h in pal.items():
            c = hex01(h)
            cols[n] = c if view == "normal" else (grey(c[None, :])[0] if view == "greyscale" else simulate(c[None, :], view)[0])
        for (n1, c1), (n2, c2) in itertools.combinations(cols.items(), 2):
            de = float(np.linalg.norm(lab(c1[None, :])[0] - lab(c2[None, :])[0]))
            rows.append(dict(view=view, a=n1, b=n2, dE76=round(de, 1)))
    return rows


def main(argv) -> int:
    names = [a for a in argv if not a.startswith("--")]
    key = "F3"
    for n in names:
        print("sheet:", sheet(n))
    rows = distances(key)
    out = st.FIG_DIR / f"cvd_distances_{key}.csv"
    import csv
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["view", "a", "b", "dE76"])
        w.writeheader()
        w.writerows(rows)
    for view in ("normal", *MACHADO, "greyscale"):
        sub = [r for r in rows if r["view"] == view]
        m = min(sub, key=lambda r: r["dE76"])
        print(f"{view:13s} smallest dE76 = {m['dE76']:5.1f}  ({m['a']} vs {m['b']})")
    print("table:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
