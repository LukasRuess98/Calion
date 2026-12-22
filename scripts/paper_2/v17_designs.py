"""v17 (order 2026-12-22, "Speichergroesse und Kausalitaet des Engpasses"): design files of the storage-size series and of the feeder-line causality runs.

No model code: every point is a fixed design (hp_mw, ek_mw, tes_mwh, tes_site, tes_power_mw) of the existing mechanism, plus -- for Teil B only -- one of the three
scenario ids with widened feeder lines (suffix -FL, configs/paper_2/scenarios.yaml). The connection power is the uniform value of the network (v14 A5: DHN-A 50 MW,
DHN-B 4.8 MW); the two power-control points of A2 name the exception with `uniform_power_exception: true` (as the 100 MW point of v15 C3).

Sizes are in MWh (binding). The hours of mean load are only labels: DHN-A 1 / 4 / 8 h at 73.06 MW = 73 / 292 / 585 MWh, DHN-B 2 / 4 / 20 h at 1.34 MW = 2.7 / 5.4 / 26.8 MWh.
The base points (146 MWh = 2.0 h, 14 MWh = 10.4 h) are not rewritten here.

  A1 (energy capacity at fixed connection, hub, WP0): the points of `size_points()`
  A2 (power control, DHN-A lowered supply, WP0, hub):  8 h with 100 MW, 1 h with 25 MW
  A3 (one case with a heat pump):                       DHN-A lowered supply, WP 8 MW, hub, 4 h
  B  (feeder lines widened, DHN-A only):                B1 HK0 / B2 HK2 (WP0, no store), B4 HK2 WP 8 MW (no store), B5 HK2 hub 146 MWh (WP0)

usage: python scripts/paper_2/v17_designs.py [--out DIR]
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DES = ROOT / "output" / "v17" / "_designs"
POWER = {"SB": 50.0, "MM": 4.8}

# sizes of A1 per network and level in the order of the order (priority list), MWh
SIZES = {
    ("MM", "HK0"): (2.7, 5.4, 26.8), ("MM", "HK2"): (2.7, 5.4, 26.8),                   # DHN-B measured / lowered supply: 2 h, 4 h, 20 h
    ("SB", "HK2"): (292.0, 73.0, 585.0), ("SB", "HK0"): (292.0, 73.0, 585.0),           # DHN-A lowered supply / measured: 4 h, 1 h, 8 h
    ("SB", "HK2RL35"): (292.0, 585.0),                                                  # DHN-A 35 degC return: 4 h, 8 h
}
HOURS_LABEL = {("MM", 2.7): "2 h", ("MM", 5.4): "4 h", ("MM", 26.8): "20 h", ("SB", 73.0): "1 h", ("SB", 292.0): "4 h", ("SB", 585.0): "8 h"}
RID_RE = re.compile(r"(SB|MM)-(HK\w+?)-WP(\d+)-T([\d.]+)-(none|hub|source)(-FL)?(?:-(\d+)MW)?$")
SITE_SCEN = {"none": "S0", "hub": "S1", "source": "S3"}


def rid_of(net: str, hk: str, wp: float, tes: float, site: str, fl: bool = False, mw: float | None = None) -> str:
    return f"{net}-{hk}-WP{wp:g}-T{tes:g}-{site}" + ("-FL" if fl else "") + (f"-{mw:g}MW" if mw is not None else "")


def parse_rid(rid: str) -> dict:
    m = RID_RE.fullmatch(rid)
    if not m:
        raise ValueError(f"not a v17 run id: {rid}")
    net, hk, wp, tes, site, fl, mw = m.groups()
    return dict(net=net, hk=hk, wp=float(wp), tes=float(tes), site=site, fl=bool(fl), mw=float(mw) if mw else None)


def scenario_of(rid: str) -> str:
    """Base scenario id of the scenario runner for a v17 run id (site map none->S0, hub->S1, source->S3; -FL -> the feeder-widened scenario)."""
    p = parse_rid(rid)
    return f"{p['net']}-{SITE_SCEN[p['site']]}-{p['hk']}" + ("-FL" if p["fl"] else "")


def design(net: str, hk: str, wp: float, tes: float, site: str, part: str, *, fl: bool = False, power: float | None = None, label: str = "") -> dict:
    rid = rid_of(net, hk, wp, tes, site, fl, power if power is not None and power != POWER[net] else None)
    d = {"run_id": rid, "hp_mw": float(wp), "ek_mw": 0.0, "tes_mwh": float(tes), "tes_site": site}
    if tes > 0:
        d["tes_power_mw"] = float(power) if power is not None else POWER[net]
        if power is not None and abs(power - POWER[net]) > 1e-9:
            d["uniform_power_exception"] = True
    d["note"] = (f"v17 {part} {net} {hk} WP {wp:g} MW, TES {tes:g} MWh ({site})" + (f" [{label}]" if label else "")
                 + (f", connection power {d['tes_power_mw']:g} MW" if tes > 0 else "") + (", feeder lines widened (scenario -FL)" if fl else ""))
    return d


def size_points() -> list[dict]:
    """A1: hub, WP0, connection power uniform; DHN-B with the gas-boiler minimum load of the configuration (10 %, no design key)."""
    out = []
    for (net, hk), sizes in SIZES.items():
        for e in sizes:
            out.append(design(net, hk, 0, e, "hub", "A1", label=HOURS_LABEL.get((net, e), "")))
    return out


def power_points() -> list[dict]:
    """A2 (2 runs) and A3 (1 run)."""
    return [design("SB", "HK2", 0, 585.0, "hub", "A2", power=100.0, label="8 h, 100 MW"),
            design("SB", "HK2", 0, 73.0, "hub", "A2", power=25.0, label="1 h, 25 MW"),
            design("SB", "HK2", 8, 292.0, "hub", "A3", label="4 h, with heat pump")]


def feeder_points() -> list[dict]:
    """Teil B (B3 is not a design: it needs a new heat-curve stage -> see report)."""
    return [design("SB", "HK0", 0, 0, "none", "B1", fl=True),                     # B1 measured, no store, lines widened
            design("SB", "HK2", 0, 0, "none", "B2", fl=True),                     # B2 lowered supply
            design("SB", "HK2", 8, 0, "none", "B4", fl=True),                     # B4 WP 8 MW, no store
            design("SB", "HK2", 0, 146.0, "hub", "B5", fl=True)]                  # B5 hub 146 MWh, WP0


def extreme_points() -> list[dict]:
    """Teil 0.2: the smallest and the largest NEW point per network and level (A1 sizes, the connection power of the network)."""
    out = []
    for (net, hk), sizes in SIZES.items():
        for e in (min(sizes), max(sizes)):
            out.append(design(net, hk, 0, e, "hub", "A1"))
    return out


def all_points() -> list[dict]:
    seen, out = set(), []
    for d in size_points() + power_points() + feeder_points():
        if d["run_id"] not in seen:
            seen.add(d["run_id"])
            out.append(d)
    return out


def write(out: Path = DES) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for d in all_points():
        f = out / f"{d['run_id']}.yaml"
        f.write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True), encoding="utf-8")
        files.append(f)
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DES))
    a = ap.parse_args()
    for f in write(Path(a.out)):
        print(f.name)
