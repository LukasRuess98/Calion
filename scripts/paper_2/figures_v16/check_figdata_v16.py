"""v16 Teil C, check 1: figure_data_F<n>.csv against the source tables of the repo.

For every row with a table source (docs/paper_2/agent_reports/<source_file>) the selector (k=v pairs) and the column are parsed, the source value is read
again independently and compared with the stored exact value (lo_exact / hi_exact or value) and with the printed, outward-rounded lo / hi.
Rows that cannot be re-read automatically (hourly dump rows, derived quantities, schematic) are counted and named, not silently skipped.
Output: results/paper2_figures/v16/checks/check1_figure_data_vs_source.csv and a summary on stdout.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import _data_v16 as dv  # noqa: E402

ROOT = dv.ROOT
REP = ROOT / "docs" / "paper_2" / "agent_reports"
OUT = dv.FIG_OUT / "checks"
TOL_REL = 1e-9
LEVEL_DE = {"HK0": "measured", "HK2": "lowered supply", "HK2RL40": "lowered supply, 40 C return", "HK2RL35": "lowered supply, 35 C return"}


def read_table(rel: str) -> pd.DataFrame | None:
    p = REP / rel
    if not p.exists() or p.suffix != ".csv":
        return None
    return pd.read_csv(p, encoding_errors="replace")


def divisor(col: str) -> float:
    m = re.search(r"/\s*1e(\d)|divided by 1e(\d)", col)
    if not m:
        return 1.0
    return 10.0 ** int(m.group(1) or m.group(2))


def parse_selector(sel: str) -> dict | None:
    if not isinstance(sel, str) or "=" not in sel:
        return None
    if " minus " in re.sub(r"\s*\(derived[^)]*\)", "", sel):
        return None
    d = {}
    kv = re.sub(r"\s*\(derived[^)]*\)", "", sel)
    kv = re.sub(r",\s*(without HP|with HP|DHN-A|DHN-B)(?=,|$)", "", kv)
    for tok in re.split(r",\s*(?=\w[\w ]*=)", kv):                         # split only before the next "key="; values may contain commas
        if "=" in tok:
            k, v = tok.split("=", 1)
            d[k.strip()] = v.strip()
    for tok in re.split(r",\s*", sel):                                       # free tokens: heat pump yes / no, network name
        t = tok.strip()
        if t in ("without HP", "with HP"):
            d["_hp"] = t
        if t in ("DHN-A", "DHN-B"):
            d["_net"] = t
    return d or None


def parse_cols(col: str) -> tuple | str | None:
    """returns (lo_col, hi_col) for interval columns, a single column name for scalars, None if not parseable."""
    if not isinstance(col, str):
        return None
    c = col.strip()
    m2 = re.match(r"^(\w+) minus (\w+)$", c)
    if m2:
        return ("minus", m2.group(1), m2.group(2))
    if " minus " in c or "derived" in c or "divided by tank" in c or "solution dump" in c or "pipe_state" in c:
        return None
    m = re.match(r"^(\w+?)_lo / _hi", c)
    if m:
        return (m.group(1) + "_lo", m.group(1) + "_hi")
    m = re.match(r"^(\w+) / (\w+)", c)
    if m and "_lo" in m.group(1) and "_hi" in m.group(2):
        return (m.group(1), m.group(2))
    m = re.match(r"^(\w+)", c)
    return m.group(1) if m else None


def find_rows(tab: pd.DataFrame, sel: dict) -> pd.DataFrame | None:
    ok = tab
    for k, v in sel.items():
        if k == "_hp":
            if "HP" in ok.columns:
                ok = ok[ok["HP"].astype(str).str.strip() == v]
            elif "WP" in ok.columns:
                ok = ok[ok["WP"].astype(str).str.lower().str.startswith("ohne" if v == "without HP" else "mit")]
            else:
                return None
        elif k == "_net":
            continue                                                          # network is carried by the column prefix (SB_ / MM_) or by the file itself
        elif k == "network":
            if "net" in ok.columns:
                ok = ok[ok["net"].astype(str).str.strip() == {"DHN-A": "SB", "DHN-B": "MM"}.get(v, v)]
            elif "netz" in ok.columns:
                ok = ok[ok["netz"].astype(str).str.strip() == v]
            else:
                return None
        elif k == "level" and "level" not in ok.columns and "stufe" in ok.columns:
            ok = ok[ok["stufe"].astype(str).str.strip() == LEVEL_DE.get(v, v)]
        elif k not in ok.columns:
            return None
        else:
            ok = ok[ok[k].astype(str).str.strip() == v]
    return ok


def pick(row: pd.Series, name: str) -> str:
    """figure_data carries the pseudonyms; some repo columns carry plant ids -> compare under the same aliasing (case-insensitive)."""
    if name in row.index:
        return name
    return {dv.alias(c): c for c in row.index}.get(name, name)


def near(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-7, abs_tol=1e-7)


def special_row(r: pd.Series, tab: pd.DataFrame):
    """interval difference of two table rows (selector 'A minus B') and the break-even tank price ratio."""
    sel, col = str(r.source_selector), str(r.source_column)
    if " minus " in sel and re.match(r"^\w+_lo / \w+_hi", col):
        left, right = sel.split(" minus ", 1)
        shared = ""
        if "," in right:
            right, shared = right.split(",", 1)
        a, b = parse_selector(left + ("," + shared if shared else "")), parse_selector(right + ("," + shared if shared else ""))
        ra, rb = find_rows(tab, a), find_rows(tab, b)
        if ra is None or rb is None or len(ra) != 1 or len(rb) != 1:
            return "selector pair not unique, not re-read", ""
        base = re.match(r"^(\w+)_lo / ", col).group(1)
        div = divisor(col)
        lo = (float(ra.iloc[0][base + "_lo"]) - float(rb.iloc[0][base + "_hi"])) / div
        hi = (float(ra.iloc[0][base + "_hi"]) - float(rb.iloc[0][base + "_lo"])) / div
        ok = near(lo, r.lo_exact) and near(hi, r.hi_exact)
        return ("match" if ok else "DEVIATION"), f"difference of intervals [{lo:.6g};{hi:.6g}] vs figure_data [{r.lo_exact:.6g};{r.hi_exact:.6g}]"
    if col.startswith("breakeven_lo/hi divided by tank_EUR_per_m3"):
        rows = find_rows(tab, parse_selector(sel))
        if rows is None or len(rows) != 1:
            return "selector not unique, not re-read", ""
        w = rows.iloc[0]
        lo, hi = float(w.breakeven_lo) / float(w.tank_EUR_per_m3), float(w.breakeven_hi) / float(w.tank_EUR_per_m3)
        ok = near(lo, r.lo_exact) and near(hi, r.hi_exact)
        return ("match" if ok else "DEVIATION"), f"source [{lo:.6g};{hi:.6g}] vs figure_data [{r.lo_exact:.6g};{r.hi_exact:.6g}]"
    return None


HUB_RUN = "SB-HK2-WP0-T146-hub"
NET_RUN = {"DHN-A": "SB-HK2-WP0-T0-none", "DHN-B": "MM-HK2-WP0-T0-none"}
_cache: dict = {}


def _load(key: str, fn):
    if key not in _cache:
        _cache[key] = fn()
    return _cache[key]


def dedicated(fig: str, r: pd.Series, runs: pd.DataFrame):
    """figures whose source is a run folder or the run table: re-read from there."""
    if fig == "F1" and str(r.source_file) == "v14/runs_v14.csv":
        sel = parse_selector(r.source_selector)
        net = {"DHN-A": "SB", "DHN-B": "MM"}[sel["network"]]
        wp_pos = sel["HP"] == "with HP"
        rx = re.compile(rf"^{net}-{sel['level']}-WP(\d+)-T(\d+)-{sel['store']}$")
        hit = [i for i in runs.index if (m := rx.match(i)) and (int(m.group(1)) > 0) == wp_pos]
        computed = bool(hit)
        expect = (float(r.value) == 1.0)
        return ("match" if computed == expect else "DEVIATION"), f"run table: {hit[:1] or 'no run'}; figure_data value {r.value}"
    if fig == "F5" and str(r.source_file).startswith("dispatch_hourly") and r.source_column in ("lambda_buy_eur_MWh", "Q_storage_charge_MW", "Q_storage_discharge_MW", "SOC_MWh"):
        h = _load("hub", lambda: dv.hourly(HUB_RUN, runs).set_index(dv.hourly(HUB_RUN, runs).timestamp.dt.strftime("%Y-%m-%d %H:%M")))
        v = float(h.loc[r.x, r.source_column])
        ok = near(abs(v), abs(float(r.value)))
        return ("match" if ok else "DEVIATION"), f"dispatch_hourly {v:.6g} vs figure_data {float(r.value):.6g}"
    if fig == "F5" and ("solution dump" in str(r.source_column) or "pipe_state" in str(r.source_column)):
        is_hub = "hub run" in str(r.source_column) or "hub" in str(r.series)
        rid = HUB_RUN if (is_hub or "congested" in str(r.series)) else "SB-HK2-WP0-T0-none"
        ts = _load("ts", lambda: list(dv.hourly(HUB_RUN, runs).timestamp.dt.strftime("%Y-%m-%d %H:%M")))
        k = ts.index(r.x)
        if "congested" in str(r.series):
            rd = dv.run_dir(rid, runs)
            pipes = pd.read_csv(rd / "pipes.csv").set_index("pipe_id")
            stt = _load("pst", lambda: pd.read_parquet(rd / "pipe_state_hourly.parquet"))
            hit = False
            for pid in dv.FEED_PIPES:
                q = stt[stt.pipe_id == pid]["m_dot_kg_s"].to_numpy()
                hit = hit or abs(q[k]) >= 0.99 * float(pipes.loc[pid, "m_dot_max_kg_s"])
            ok = bool(hit) == (float(r.value) > 0.5)
            return ("match" if ok else "DEVIATION"), f"mass-flow rule recomputed: {hit}; figure_data {r.value}"
        vv = _load("dump_" + rid, lambda: json.loads((dv.run_dir(rid, runs) / "full_solution_dump.json").read_text(encoding="utf-8"))["vars"])
        tot = 0.0
        for n in ("HKW_Pel", "GTOST_Pel"):
            x = vv[n]
            tot += float((list(x.values()) if isinstance(x, dict) else x)[k])
        ok = near(tot, float(r.value))
        return ("match" if ok else "DEVIATION"), f"dump {tot:.6g} vs figure_data {float(r.value):.6g}"
    return None


def check_f2(runs: pd.DataFrame, d: pd.DataFrame) -> list[dict]:
    """F2: multisets of pipe diameters and node heat per network against pipes.csv / nodes_summary.csv of the run, plus the open comparison with D_a."""
    out = []
    ng = pd.read_csv(REP / "v16/tables/netzgroessen.csv", encoding_errors="replace")
    for panel, net in (("a", "DHN-A"), ("b", "DHN-B")):
        rd = dv.run_dir(NET_RUN[net], runs)
        pipes = pd.read_csv(rd / "pipes.csv")
        nodes = pd.read_csv(rd / "nodes_summary.csv")
        fp = d[(d.panel == panel) & (d.series == "pipe")].value.astype(float).sort_values().round(3).tolist()
        sp = sorted(round(float(x), 3) for x in pipes["diameter_mm"])
        fn = d[(d.panel == panel) & (d.series == "node")].value.astype(float).sort_values().round(3).tolist()
        sn = sorted(round(float(x) / 1e3, 3) for x in nodes["Q_demand_total_mwh"])
        out.append(dict(figure="F2", check=f"{net}: pipe diameters (multiset)", result="match" if fp == sp else "DEVIATION", detail=f"{len(fp)} pipes in figure_data, {len(sp)} in pipes.csv"))
        out.append(dict(figure="F2", check=f"{net}: node heat (multiset)", result="match" if fn == sn else "DEVIATION", detail=f"{len(fn)} nodes, sum {sum(fn):.3f} GWh/a"))
        da = float(ng[(ng.net == net) & (ng.quantity.str.startswith("consumer heat")) & (ng.level == "lowered supply")].value.iloc[0])
        gap = da - sum(sn)
        out.append(dict(figure="F2", check=f"{net}: sum of node heat vs D_a of Table 3 (open point)", result="DIFFERENT (see report)" if abs(gap) > 0.1 else "match",
                        detail=f"nodes_summary {sum(sn):.2f} GWh/a, dispatch_hourly (Table 3) {da:.2f} GWh/a, gap {gap:.2f} GWh/a ({100 * gap / da:.1f} %)"))
    return out


def run() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    runs = dv.load_runs()
    recs = []
    for f in sorted(dv.FIG_OUT.glob("figure_data_F*.csv"), key=lambda p: int(re.search(r"F(\d+)", p.name).group(1))):
        d = pd.read_csv(f)
        fig = f.stem.replace("figure_data_", "")
        for i, r in d.iterrows():
            rec = dict(figure=fig, row=i + 2, panel=r.panel, series=r.series, x=str(r.x).replace("\n", " "), source_file=r.source_file, status="", detail="")
            sf = r.source_file
            has_iv = pd.notna(r.lo) and pd.notna(r.hi)
            # (a) internal consistency of the interval rows: printed lo / hi enclose the exact values, deviation below one printed step
            if has_iv and pd.notna(r.lo_exact) and pd.notna(r.hi_exact):
                nd_hit = next((n for n in range(0, 5) if all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip(dv.round_out(float(r.lo_exact), float(r.hi_exact), n), (float(r.lo), float(r.hi))))), None)
                rec["rounding"] = f"outward, {nd_hit} decimals" if nd_hit is not None else "VIOLATION"
                if nd_hit is None:
                    rec["detail"] += f"printed [{r.lo};{r.hi}] is not the outward rounding of [{r.lo_exact:.6g};{r.hi_exact:.6g}]; "
            # (b) independent re-read of the source
            ded = dedicated(fig, r, runs)
            if ded is not None:
                rec["status"], extra = ded
                rec["detail"] += extra
                recs.append(rec)
                continue
            tab = read_table(sf) if isinstance(sf, str) else None
            if tab is None:
                rec["status"] = "not re-readable (schematic, hourly dump or run folder)" if not (isinstance(sf, str) and sf.endswith(".csv")) else "source file missing"
                recs.append(rec)
                continue
            special = special_row(r, tab)
            if special is not None:
                rec["status"], extra = special
                rec["detail"] += extra
                recs.append(rec)
                continue
            sel = parse_selector(r.source_selector)
            cols = parse_cols(r.source_column)
            if sel is None or cols is None:
                rec["status"] = "derived or free-text selector, not re-read"
                recs.append(rec)
                continue
            rows = find_rows(tab, sel)
            if rows is None:
                rec["status"] = "selector key is not a column of the table"
                recs.append(rec)
                continue
            if len(rows) != 1:
                rec["status"] = f"selector matches {len(rows)} rows, not re-read"
                recs.append(rec)
                continue
            row = rows.iloc[0]
            div = divisor(str(r.source_column))
            neg = "negative" in str(r.source_column)
            try:
                if isinstance(cols, tuple) and cols[0] == "minus":
                    v = (float(row[pick(row, cols[1])]) - float(row[pick(row, cols[2])])) / div
                    ok = (not pd.isna(r.value)) and near(v, float(r.value))
                    rec["status"] = "match" if ok else "DEVIATION"
                    rec["detail"] += f"source {v:.6g} vs figure_data {float(r.value):.6g}"
                elif isinstance(cols, tuple):
                    lo_s, hi_s = float(row[pick(row, cols[0])]) / div, float(row[pick(row, cols[1])]) / div
                    if pd.notna(r.lo_exact):
                        ok = near(lo_s, r.lo_exact) and near(hi_s, r.hi_exact)
                        ref_lo, ref_hi = r.lo_exact, r.hi_exact
                    else:
                        ok = (r.lo <= lo_s + 1e-9) and (r.hi >= hi_s - 1e-9)
                        ref_lo, ref_hi = r.lo, r.hi
                    if not ok:
                        for fac in (1e3, 1e6):
                            if near(lo_s / fac, ref_lo) and near(hi_s / fac, ref_hi) and div == 1.0:
                                ok, rec["detail"] = None, f"unit factor {fac:g} not stated in the annotation; "
                    rec["status"] = "match" if ok else ("match, annotation lacks unit divisor" if ok is None else "DEVIATION")
                    rec["detail"] += f"source [{lo_s:.6g};{hi_s:.6g}] vs figure_data [{ref_lo:.6g};{ref_hi:.6g}]"
                else:
                    v = float(row[pick(row, cols)]) / div
                    v = -v if neg else v
                    if pd.isna(r.value):
                        rec["status"] = "no scalar value in the row"
                    else:
                        ok = near(v, float(r.value)) or abs(v - float(r.value)) <= 0.5 * 10.0 ** (-3)
                        rec["status"] = "match" if ok else "DEVIATION"
                        rec["detail"] += f"source {v:.6g} vs figure_data {float(r.value):.6g}"
            except (KeyError, ValueError) as e:  # column absent or not numeric
                rec["status"] = f"column not readable ({type(e).__name__}: {e})"
            recs.append(rec)
    res = pd.DataFrame(recs)
    f2 = pd.DataFrame(check_f2(runs, pd.read_csv(dv.FIG_OUT / "figure_data_F2.csv")))
    f2.to_csv(OUT / "check1_F2_networks.csv", index=False, encoding="utf-8")
    print("F2 specific:" + chr(10) + f2.to_string() + chr(10))
    res.to_csv(OUT / "check1_figure_data_vs_source.csv", index=False, encoding="utf-8")
    print(res.groupby(["figure", "status"]).size().to_string())
    if "rounding" in res:
        print("\nrounding of intervals:\n" + res["rounding"].value_counts(dropna=False).to_string())
    bad = res[res.status.str.contains("DEVIATION") | (res.get("rounding", pd.Series(dtype=str)) == "VIOLATION")]
    print(f"\nviolations: {len(bad)}")
    if len(bad):
        print(bad[["figure", "row", "series", "x", "status", "detail"]].to_string())
    return len(bad)


if __name__ == "__main__":
    raise SystemExit(1 if run() else 0)
