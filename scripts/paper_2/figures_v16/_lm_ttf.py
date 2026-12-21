"""Latin Modern Roman as TrueType (glyf) for matplotlib PDF export.

Why: matplotlib's PDF backend writes every embedded font as TrueType (/CIDFontType2 + /FontFile2). The local Latin Modern files (MiKTeX) are
CFF-flavoured OpenType; embedding them that way produces a font type mismatch (poppler: "Mismatch between font type and embedded font file").
This converts the four faces once to quadratic outlines (cu2qu) and renames them ("LM Roman TT") because the GUST Font License asks for a new
name on modified versions. The converted files are local build products (results/paper2_figures/v16/_fonts, not committed, not redistributed).
"""
from __future__ import annotations

from pathlib import Path

from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable

FAMILY = "LM Roman TT"
STYLES = {"regular": "Regular", "bold": "Bold", "italic": "Italic", "bolditalic": "Bold Italic"}


def _otf_to_ttf(src: Path, dst: Path, style: str) -> None:
    f = TTFont(str(src))
    assert f.sfntVersion == "OTTO" and "CFF " in f
    order = f.getGlyphOrder()
    gs = f.getGlyphSet()
    quad = {}
    for g in order:
        pen = TTGlyphPen(gs)
        gs[g].draw(Cu2QuPen(pen, 1.0, reverse_direction=True))
        quad[g] = pen.glyph()
    f["loca"] = newTable("loca")
    f["glyf"] = glyf = newTable("glyf")
    glyf.glyphOrder, glyf.glyphs = order, quad
    del f["CFF "]
    if "VORG" in f:
        del f["VORG"]
    glyf.compile(f)
    hmtx = f["hmtx"]
    for name, gl in glyf.glyphs.items():
        if hasattr(gl, "xMin"):
            hmtx[name] = (hmtx[name][0], gl.xMin)
    f["maxp"] = maxp = newTable("maxp")
    maxp.tableVersion = 0x00010000
    maxp.maxZones, maxp.maxTwilightPoints, maxp.maxStorage = 1, 0, 0
    maxp.maxFunctionDefs = maxp.maxInstructionDefs = maxp.maxStackElements = maxp.maxSizeOfInstructions = 0
    maxp.maxComponentElements = max((len(getattr(g, "components", [])) for g in glyf.glyphs.values()), default=0)
    maxp.compile(f)
    post = f["post"]
    post.formatType, post.extraNames, post.mapping, post.glyphOrder = 2.0, [], {}, order
    f.sfntVersion = "\000\001\000\000"
    names = f["name"]
    for rec in list(names.names):
        if rec.nameID in (16, 17, 21, 22, 25):
            names.removeNames(nameID=rec.nameID)
    for pid, eid, lid in ((3, 1, 0x409), (1, 0, 0)):
        names.setName(FAMILY, 1, pid, eid, lid)
        names.setName(style, 2, pid, eid, lid)
        names.setName(f"{FAMILY} {style}", 4, pid, eid, lid)
        names.setName(f"LMRomanTT-{style.replace(' ', '')}", 6, pid, eid, lid)
    f.save(str(dst))


def lm_ttf_files(lm_dir: Path, cache: Path) -> list[Path]:
    cache.mkdir(parents=True, exist_ok=True)
    out = []
    for key, style in STYLES.items():
        src, dst = lm_dir / f"lmroman10-{key}.otf", cache / f"lmromantt10-{key}.ttf"
        if not src.exists():
            raise FileNotFoundError(src)
        if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:
            _otf_to_ttf(src, dst, style)
        out.append(dst)
    return out
