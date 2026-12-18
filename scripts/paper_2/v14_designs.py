"""v14 Teil B: design files of the re-computation points (output/v14/_designs/<run_id>.yaml), one per point.

A design fixes HP MW, EK MW, TES energy, TES site and (v14 A5) the TES connection power, which is ONE value per network for every
storage point, hub and source site alike: Stadtbach 50 MW, Memmingen 4.8 MW (same C-rate, 50/146 x 14 MWh = 4.79 MW). Pricing of the
used peak stays variant (ii); the connection power is a fixed input, no longer the used peak of another run (v13 C3 -cap25/-cap42).

  B1  SB HK0 and HK2:   WP0-T0, WP8-T0
  B2  SB HK2:           WP8-T146-hub, WP8-T146-source, WP0-T146-hub
  B3  SB HK0:           the same three
  B4  SB HK2RL40, HK2RL35: WP0-T0, WP8-T0
  B5  SB HK2RL35:       WP8-T146 at the better site of B2   (--rl35-site hub|source, given after B2)
  B7  SB HK2RL35:       WP0-T146-hub (author 2026-12-10, lane A after B3; scenario SB-S1-HK2RL35, 50 MW connection)
  B6  MM HK0 and HK2:   WP0-T0, WP0-T14-hub, WP1-T0, WP1-T14-hub, WP1-T14-source (10 points as in Stufe 1; WP0 with the store at the
                        source stays analytical, it is not solved)   -- only after A6 is released

Not computed any more: hub without connection limit, RL40 storage point.

usage: python scripts/paper_2/v14_designs.py [--rl35-site hub|source] [--mm] | --align
"""
from __future__ import annotations

import argparse
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DES = ROOT / "output" / "v14" / "_designs"
ALIGN_DES = ROOT / "output" / "v14" / "_designs_align"           # designs of the alignment test cases (build only, never solved)
POWER = {"SB": 50.0, "MM": 4.8}
TES = {"SB": 146.0, "MM": 14.0}


def design(net: str, hk: str, wp: float, tes: float, site: str, part: str) -> dict:
    rid = f"{net}-{hk}-WP{wp:g}-T{tes:g}-{site}"
    d = {"run_id": rid, "hp_mw": float(wp), "ek_mw": 0.0, "tes_mwh": float(tes), "tes_site": site}
    if tes > 0:
        d["tes_power_mw"] = POWER[net]
    d["note"] = (f"v14 {part} {net} {hk} WP {wp:g} MW, TES {tes:g} MWh ({site})"
                 + (f", connection power {POWER[net]:g} MW for every storage point of the network (A5)" if tes > 0 else ""))
    return d


def points(rl35_site: str | None, mm: bool, rl35_wp0_hub: bool = False) -> list[dict]:
    p = []
    for hk in ("HK0", "HK2"):                                                       # B1
        p += [design("SB", hk, wp, 0, "none", "B1") for wp in (0, 8)]
    for hk, part in (("HK2", "B2"), ("HK0", "B3")):                                 # B2, B3
        p += [design("SB", hk, 8, 146, "hub", part), design("SB", hk, 8, 146, "source", part), design("SB", hk, 0, 146, "hub", part)]
    for hk in ("HK2RL40", "HK2RL35"):                                               # B4
        p += [design("SB", hk, wp, 0, "none", "B4") for wp in (0, 8)]
    if rl35_site:                                                                   # B5
        p.append(design("SB", "HK2RL35", 8, 146, rl35_site, "B5"))
    if rl35_wp0_hub:                                                                # B7 (author 2026-12-10): RL35 storage value without a heat pump
        p.append(design("SB", "HK2RL35", 0, 146, "hub", "B7"))
    if mm:                                                                          # B6
        for hk in ("HK0", "HK2"):
            p += [design("MM", hk, 0, 0, "none", "B6"), design("MM", hk, 1, 0, "none", "B6"), design("MM", hk, 0, 14, "hub", "B6"),
                  design("MM", hk, 1, 14, "hub", "B6"), design("MM", hk, 1, 14, "source", "B6")]
    return p


def align_points() -> list[dict]:
    """The seven cases of scripts/paper_2/v12/align_test.py: both sites, both heat curves, both networks and the RL stage at both sites
    (the seventh, SB-S1-HK2RL35 at the hub, was added 2026-12-10 with the scenario of the same name)."""
    return [design("SB", "HK0", 8, 146, "source", "align"), design("SB", "HK2", 8, 146, "hub", "align"),
            design("MM", "HK0", 1, 14, "source", "align"), design("MM", "HK2", 1, 14, "hub", "align"),
            design("SB", "HK2RL35", 8, 146, "source", "align"), design("SB", "HK0", 8, 146, "hub", "align"),
            design("SB", "HK2RL35", 8, 146, "hub", "align")]


def write(rl35_site: str | None = None, mm: bool = False, out: Path = DES, align: bool = False, rl35_wp0_hub: bool = False) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for d in (align_points() if align else points(rl35_site, mm, rl35_wp0_hub)):
        f = out / f"{d['run_id']}.yaml"
        f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
        files.append(f)
    return files


def write_b7(out: Path = DES) -> Path:
    """Only the B7 design (SB-HK2RL35-WP0-T146-hub); the files of running points are not touched."""
    out.mkdir(parents=True, exist_ok=True)
    d = design("SB", "HK2RL35", 0, 146, "hub", "B7")
    f = out / f"{d['run_id']}.yaml"
    f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return f


MASK_RID = "SB-HK2-WP0-T146-hub-mask"


def write_mask(out: Path = DES) -> Path:
    """v15 Teil C, lane A (author 2026-12-11): SB-HK2-WP0-T146-hub with DIRECT discharge only (CALION_TES_DISCHARGE_MODE=mask, existing setting,
    no code change). Same design as SB-HK2-WP0-T146-hub, other run_id (own work directory: the finished reference is never touched)."""
    out.mkdir(parents=True, exist_ok=True)
    d = design("SB", "HK2", 0, 146, "hub", "C1")
    d["run_id"] = MASK_RID
    d["note"] = ("v15 C1 SB HK2 WP 0 MW, TES 146 MWh (hub), connection power 50 MW; discharge mode MASK (CALION_TES_DISCHARGE_MODE=mask: "
                 "direct discharge only, none where T_VL > store top - HX approach) instead of the default preheat")
    f = out / f"{d['run_id']}.yaml"
    f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return f


def mm_points() -> list[dict]:
    """v15 Teil C (author 2026-12-11): the Memmingen points per heat curve -- WP0-T0 (the C0 seed of its stage), WP1-T0, WP1-T14-hub, WP0-T14-hub and
    WP1-T14-source (WP0-T14-source stays analytic). Store 14 MWh, connection power 4.8 MW for every storage point (A5)."""
    p = []
    for hk in ("HK0", "HK2"):
        p += [design("MM", hk, 0, 0, "none", "C2"), design("MM", hk, 1, 0, "none", "C2"), design("MM", hk, 1, 14, "hub", "C2"),
              design("MM", hk, 0, 14, "hub", "C2"), design("MM", hk, 1, 14, "source", "C2")]
    return p


def write_mm(out: Path = DES) -> list[Path]:
    """Only the ten MM designs (v15 stage 6); no SB design file is rewritten."""
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for d in mm_points():
        f = out / f"{d['run_id']}.yaml"
        f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
        files.append(f)
    return files


SENS_VARIANTS = ("plus30", "minus30")
SENS_ROOT = ROOT / "output" / "v15_sens"                         # staging root of the input variants (ENERGIS_INPUT_ROOT of the point)
MM_INPUT_REL = Path("inputs_v15") / "mm" / "Import_Data_Memmingen_v15.csv"


def mm_sens_points() -> list[dict]:
    """v15 (author 2026-12-17): the Memmingen hub value with the profile-filled hours of V_22 and V_15 scaled by +30 % / -30 % (input files
    Import_Data_Memmingen_v15_plus30.csv / _minus30.csv): WP0-T0 and WP0-T14-hub per heat curve and variant = 8 points. Same designs as the base points,
    other run_id (own work directory: the finished base points are never touched); the variant is selected by the input root of the run, no code change."""
    p = []
    for var in SENS_VARIANTS:
        for hk in ("HK2", "HK0"):
            for wp, t, site in ((0, 0, "none"), (0, 14, "hub")):
                d = design("MM", hk, wp, t, site, "C4")
                d["run_id"] += f"-{var}"
                d["note"] += (f"; input variant {var}: the profile-filled hours of V_22 and V_15 scaled by {'1.3' if var == 'plus30' else '0.7'} "
                              f"(inputs_v15/mm/Import_Data_Memmingen_v15_{var}.csv), everything else as {d['run_id'][: -len(var) - 1]}")
                p.append(d)
    return p


MINLOAD_VARIANT = "minlast0"
MINLOAD_VARIANTS = {"minlast0": 0.0, "minlast25": 0.25}          # run-id suffix -> design key gasboiler_min_load (fraction of the 13 MW boiler; the configuration has 0.1)
MINLOAD_PART = {"minlast0": "C5", "minlast25": "C6"}


def mm_minload_points(variant: str = MINLOAD_VARIANT) -> list[dict]:
    """v15 (author 2026-12-18 / 2026-12-18 later): sensitivity 'minimum load of the gas boiler' of the Memmingen hub value: WP0-T0 and WP0-T14-hub per heat curve = 4 points per variant
    (minlast0 = 0 %, minlast25 = 25 %). Same designs as the base points plus the design key gasboiler_min_load, other run_id (own work directory: the finished base points are never touched)."""
    ml = MINLOAD_VARIANTS[variant]
    p = []
    for hk in ("HK2", "HK0"):
        for wp, t, site in ((0, 0, "none"), (0, 14, "hub")):
            d = design("MM", hk, wp, t, site, MINLOAD_PART[variant])
            base = d["run_id"]
            d["run_id"] += f"-{variant}"
            d["gasboiler_min_load"] = ml
            d["note"] += f"; sensitivity: minimum load of the gas boiler {100 * ml:g} % instead of 10 % (design key gasboiler_min_load), everything else as {base}"
            p.append(d)
    return p


def write_mm_minload(out: Path = DES, variant: str = MINLOAD_VARIANT) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for d in mm_minload_points(variant):
        f = out / f"{d['run_id']}.yaml"
        f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
        files.append(f)
    return files


def write_mm_sens(out: Path = DES) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for d in mm_sens_points():
        f = out / f"{d['run_id']}.yaml"
        f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
        files.append(f)
    return files


def stage_sens_inputs(root: Path = SENS_ROOT, src_dir: Path | None = None) -> dict:
    """Copy each variant file to <root>/<variant>/inputs_v15/mm/Import_Data_Memmingen_v15.csv, the path the Memmingen configuration asks for;
    the loader looks in ENERGIS_INPUT_ROOT before the repository, so a run with ENERGIS_INPUT_ROOT=<root>/<variant> reads the variant. The copy is
    verified by sha256 (a different file in place is replaced). Returns {variant: sha256}."""
    import hashlib
    import shutil
    src_dir = src_dir or (ROOT / "inputs_v15" / "mm")
    res = {}
    for var in SENS_VARIANTS:
        src = src_dir / f"Import_Data_Memmingen_v15_{var}.csv"
        dst = root / var / MM_INPUT_REL
        dst.parent.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256(src.read_bytes()).hexdigest()
        if not dst.exists() or hashlib.sha256(dst.read_bytes()).hexdigest() != h:
            shutil.copyfile(src, dst)
        if hashlib.sha256(dst.read_bytes()).hexdigest() != h:
            raise RuntimeError(f"staging of {src} failed (hash differs)")
        res[var] = h
    return res


RID_100MW = "SB-HK2-WP0-T146-hub-100MW"


def write_100mw(out: Path = DES) -> Path:
    """v15 Teil C (author 2026-12-11): SB-HK2-WP0-T146-hub with a 100 MW connection (value of the 50 MW limit; 498 h at the limit). Same design as the
    finished hub point except tes_power_mw 100; own run_id, so the finished reference is never touched."""
    out.mkdir(parents=True, exist_ok=True)
    d = design("SB", "HK2", 0, 146, "hub", "C3")
    d["run_id"] = RID_100MW
    d["tes_power_mw"] = 100.0
    d["uniform_power_exception"] = True      # named exception to the uniform 50 MW (v14 A5), read by scenario_runner._fixed_tes_power_mw
    d["note"] = ("v15 C3 SB HK2 WP 0 MW, TES 146 MWh (hub), connection power 100 MW instead of the uniform 50 MW (what does the 50 MW limit cut off?); "
                 "everything else as SB-HK2-WP0-T146-hub")
    f = out / f"{d['run_id']}.yaml"
    f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return f


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rl35-site", choices=["hub", "source"])
    ap.add_argument("--mm", action="store_true", help="write the MM designs too (only after A6 is released)")
    ap.add_argument("--rl35-wp0-hub", action="store_true", help="B7: also write SB-HK2RL35-WP0-T146-hub (author 2026-12-10)")
    ap.add_argument("--align", action="store_true", help="write the designs of the alignment test cases (output/v14/_designs_align)")
    a = ap.parse_args()
    for f in write(a.rl35_site, a.mm, ALIGN_DES if a.align else DES, a.align, a.rl35_wp0_hub):
        print(f.relative_to(ROOT))
