"""v16 Teil C, checks 2 to 4 for every figure file (PDF, SVG, PNG).

2  anonymity: text, metadata and file paths of every PDF / SVG / PNG against the forbidden list of _data_v16.FORBIDDEN (any hit is an error)
3  format:    pdffonts (all embedded, TrueType = fonttype 42), page width 90 or 190 mm, smallest font size, PNG at 600 dpi and the same width, colour-vision simulation
4  terms:     no scenario codes (HK0, HK2, RL3, RL4, WP0, WP8, T146, T14) and not the word "source"; every storage size with its volume "MWh (m3)"

Outputs under results/paper2_figures/v16/checks/: check2_anonymity.csv, check3_format.csv, check3_cvd.csv, check4_terms.csv; sheets Figure_<n>_cvd.png.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _data_v16 as dv  # noqa: E402
import check_cvd_v16 as cvd  # noqa: E402

FIG = dv.FIG_OUT
OUT = FIG / "checks"
TERMS = ("HK0", "HK2", "RL3", "RL4", "WP0", "WP8", "T146", "T14")
WIDTHS_MM = (90.0, 190.0)
MIN_PT = 7.0
PDFTOOLS = Path(r"C:\Users\LKR\AppData\Local\Programs\MiKTeX\miktex\bin\x64")


def tool(name: str) -> str:
    p = PDFTOOLS / f"{name}.exe"
    return str(p) if p.exists() else name


def run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120).stdout


def figure_files() -> list[Path]:
    keys = sorted(p for p in FIG.glob("*.pdf"))
    return keys


def pdf_text(p: Path) -> str:
    exe = "pdftotext"
    return run([exe, "-layout", str(p), "-"])


def pdf_info(p: Path) -> dict:
    txt = run([tool("pdfinfo"), str(p)])
    d = {}
    for line in txt.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            d[k.strip()] = v.strip()
    return d


def pdf_fonts(p: Path) -> list[dict]:
    lines = run([tool("pdffonts"), str(p)]).splitlines()[2:]
    out = []
    for ln in lines:
        m = re.match(r"^(\S+)\s+(.+?)\s{2,}(yes|no)\s+(yes|no)\s+(yes|no)\s+\d+", ln.strip() + "  ")
        if m:
            out.append(dict(name=m.group(1), type=m.group(2).strip(), emb=m.group(3), sub=m.group(4)))
        elif ln.strip():
            out.append(dict(name=ln.strip()[:40], type="?", emb="?", sub="?"))
    return out


def font_sizes(p: Path) -> tuple[float, list[tuple[str, float]]]:
    """smallest effective font size (pt) of the text runs of the PDF, and the runs below MIN_PT with their text."""
    from pypdf import PdfReader
    runs = []

    def visitor(text, cm, tm, font_dict, font_size):
        if not text.strip():
            return
        sx = abs(tm[0] * cm[0] + tm[1] * cm[2]) if (tm and cm) else 1.0
        sy = abs(tm[2] * cm[1] + tm[3] * cm[3]) if (tm and cm) else 1.0
        scale = (sx * sy) ** 0.5 if sx * sy > 0 else max(sx, sy, 1.0)
        runs.append((text.strip(), float(font_size) * scale))

    rd = PdfReader(str(p))
    rd.pages[0].extract_text(visitor_text=visitor)
    smallest = min((s for _, s in runs), default=float("nan"))
    small = sorted({(t, round(s, 2)) for t, s in runs if s < MIN_PT - 0.05}, key=lambda x: x[1])
    return smallest, small


def png_info(p: Path) -> tuple[tuple[int, int], tuple | None, dict]:
    im = Image.open(p)
    return im.size, im.info.get("dpi"), {k: str(v) for k, v in im.info.items() if isinstance(v, (str, bytes)) or k in ("Software", "Author", "Description", "Title")}


def raw_hits(t: str) -> list[str]:
    """forbidden terms in the raw PDF bytes: only runs of >= 6 printable characters are read (compressed binary streams produce random short matches),
    then the same whole-word rules as for every other text."""
    readable = chr(10).join(re.findall(r"[ -~]{6,}", t))
    return dv.forbidden_hits(readable)


def check_2_3_4() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    anon, fmt, terms = [], [], []
    for pdf in figure_files():
        base = pdf.stem
        svg, png = pdf.with_suffix(".svg"), pdf.with_suffix(".png")
        texts = {}
        texts["pdf text"] = pdf_text(pdf)
        info = pdf_info(pdf)
        texts["pdf metadata"] = " | ".join(f"{k}={v}" for k, v in info.items())
        texts["pdf raw bytes"] = pdf.read_bytes().decode("latin-1")
        if svg.exists():
            texts["svg"] = svg.read_text(encoding="utf-8", errors="replace")
        if png.exists():
            _, _, meta = png_info(png)
            texts["png metadata"] = " | ".join(f"{k}={v}" for k, v in meta.items()) or "(no text chunks)"
        texts["file name"] = pdf.name
        for where, t in texts.items():
            hits = raw_hits(t) if where == "pdf raw bytes" else dv.forbidden_hits(t)
            anon.append(dict(figure=base, where=where, chars=len(t), hits=", ".join(hits) if hits else "none"))
        # terms (readable text of the figure only)
        readable = texts["pdf text"]
        for code in TERMS:
            n = len(re.findall(rf"(?<![A-Za-z0-9]){code}(?![A-Za-z0-9])", readable))
            terms.append(dict(figure=base, term=code, count=n))
        terms.append(dict(figure=base, term='"source"', count=len(re.findall(r"(?i)\bsources?\b", readable))))
        # storage sizes always with their volume
        sizes = re.findall(r"(\d[\d,\.]*)\s*MWh(?!\s*\()(?![\w/·\-])", re.sub(r"\s+", " ", readable))
        n_mwh = len(re.findall(r"hub TES[^\n]{0,12}?\d[\d,]*\s*MWh|\d[\d,]*\s*MWh\s*\(", readable))
        flow = run(["pdftotext", "-raw", str(pdf), "-"])
        bare = re.findall(r"hub TES[^\n]{0,12}?\d[\d,]*\s*MWh(?!\s*\()", flow)         # \s* also spans the line break before "(5,530 m3)"
        terms.append(dict(figure=base, term="storage size without volume", count=len(bare), note="; ".join(b.strip() for b in bare[:3])))
        # format
        w_mm = float(re.search(r"([\d.]+) x", info.get("Page size", "0 x 0")).group(1)) / 72 * 25.4 if "Page size" in info else float("nan")
        fonts = pdf_fonts(pdf)
        smallest, small = font_sizes(pdf)
        row = dict(figure=base, page_width_mm=round(w_mm, 1), width_ok=any(abs(w_mm - w) < 0.6 for w in WIDTHS_MM), pages=info.get("Pages"),
                   fonts_embedded=all(f["emb"] == "yes" for f in fonts), n_fonts=len(fonts), font_types=", ".join(sorted({f["type"] for f in fonts})),
                   smallest_text_pt=round(smallest, 2), n_runs_below_7pt=len(small), runs_below_7pt="; ".join(f"{t} ({s} pt)" for t, s in small[:8]))
        if png.exists():
            (wpx, hpx), dpi, _ = png_info(png)
            wmm = wpx / 600 * 25.4
            row.update(png_px=f"{wpx}x{hpx}", png_dpi=(round(dpi[0]) if dpi else None), png_width_mm=round(wmm, 1), png_matches_pdf=abs(wmm - w_mm) < 0.8)
        row["svg_exists"] = svg.exists()
        fmt.append(row)
    pd.DataFrame(anon).to_csv(OUT / "check2_anonymity.csv", index=False, encoding="utf-8")
    pd.DataFrame(fmt).to_csv(OUT / "check3_format.csv", index=False, encoding="utf-8")
    pd.DataFrame(terms).to_csv(OUT / "check4_terms.csv", index=False, encoding="utf-8")


def dominant_colours(png: Path, min_share: float = 0.0004, max_n: int = 30) -> list[str]:
    a = np.asarray(Image.open(png).convert("RGB").resize((1500, int(Image.open(png).height * 1500 / Image.open(png).width)), Image.NEAREST))
    flat = (a[..., 0].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 2].astype(np.int64)
    vals, cnt = np.unique(flat, return_counts=True)
    keep = []
    for v, c in sorted(zip(vals, cnt), key=lambda x: -x[1]):
        r, g, b = (v >> 16) & 255, (v >> 8) & 255, v & 255
        if min(r, g, b) > 238:                                              # background / white
            continue
        if c / flat.size >= min_share:
            rgb = np.array([r, g, b]) / 255.0
            if max(r, g, b) < 100 and (max(r, g, b) - min(r, g, b)) < 20:   # text ink and dark neutrals are not series colours
                continue
            lab_new = cvd.lab(rgb[None, :])[0]
            if any(np.linalg.norm(lab_new - cvd.lab(cvd.hex01(h)[None, :])[0]) < 8 for h in keep):   # anti-aliasing neighbours of a colour already kept
                continue
            keep.append(f"#{r:02X}{g:02X}{b:02X}")
        if len(keep) >= max_n:
            break
    return keep


def check_cvd() -> None:
    rows = []
    for png in sorted(FIG.glob("Figure_[0-9].png")):
        name = png.stem
        cvd.sheet(name)
        cols = dominant_colours(png)
        for view in ("normal", *cvd.MACHADO, "greyscale"):
            cs = {}
            for h in cols:
                c = cvd.hex01(h)
                cs[h] = c if view == "normal" else (cvd.grey(c[None, :])[0] if view == "greyscale" else cvd.simulate(c[None, :], view)[0])
            best = None
            for (n1, c1), (n2, c2) in __import__("itertools").combinations(cs.items(), 2):
                # dark text/ink colours against each other are not a legend problem: compare only pairs where both are saturated or mid-tone fills
                de = float(np.linalg.norm(cvd.lab(c1[None, :])[0] - cvd.lab(c2[None, :])[0]))
                if best is None or de < best[0]:
                    best = (de, n1, n2)
            rows.append(dict(figure=name, view=view, n_colours=len(cols), smallest_dE76=round(best[0], 1) if best else None, pair=f"{best[1]} vs {best[2]}" if best else ""))
    pd.DataFrame(rows).to_csv(OUT / "check3_cvd.csv", index=False, encoding="utf-8")


if __name__ == "__main__":
    check_2_3_4()
    check_cvd()
    for n in ("check2_anonymity", "check3_format", "check4_terms", "check3_cvd"):
        d = pd.read_csv(OUT / f"{n}.csv")
        print("=" * 20, n, d.shape)
        if n == "check2_anonymity":
            print(d[d.hits != "none"].to_string() if (d.hits != "none").any() else f"no hits in {len(d)} scans")
        elif n == "check4_terms":
            print(d[d["count"] > 0].to_string() if (d["count"] > 0).any() else "no hits")
        else:
            print(d.to_string())
