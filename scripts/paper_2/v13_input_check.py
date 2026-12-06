"""Input data check (finding of 2026-12-04), READ ONLY, no solver, no model change: the table the model is built from against the
input workbook, and the exported series of every run for constant 3 h blocks.

Writes docs/paper_2/agent_reports/v13/tables/eingangsdaten_3h.md. The file values are read with openpyxl (which rounds the date serials),
the model values come from calion.run.workflow._build_workflow_inputs. A file finer than one hour is averaged per hour for comparison.
Heat demand = sum of the consumer columns of the network nodes (what the model dispatches against; checked against the runs).

usage: python scripts/paper_2/v13_input_check.py     (tests: tests/v12/test_v13_cop.py)
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
import v12_eval as ev  # noqa: E402
import v13_cop as vc  # noqa: E402
import v13_decomp as dc  # noqa: E402
from calion.utils.xlsx import read_xlsx  # noqa: E402

ROOT, OUT = ev.ROOT, ev.OUT_V13
HOURS = 8760
NETS = {
    "SB": (ROOT / "configs" / "paper_2" / "Stadtbach_topo.yaml", ROOT / "data" / "Stadtbach" / "stadtbach_acron_combined_cleaned.xlsx"),
    "MM": (ROOT / "configs" / "paper_2" / "Memmingen_P2_base.yaml", ROOT / "data" / "Import_Data_Memmingen_epronet_cleaned.xlsx"),
}
DEMAND = "Wärmebedarf Knoten [MW]"
# label -> (column in the model table, how to find the column in the file header)
SERIES = {
    "Strompreis [€/MWh]": ("strompreis_EUR_MWh", lambda h: h == "strompreis_EUR_MWh"),
    "CO₂ Netzstrom [kg/MWh]": ("grid_co2_kg_MWh", lambda h: h == "grid_co2_kg_MWh"),
    "Außentemperatur [°C]": ("outdoor_temp_C", lambda h: h == "outdoor_temp_C"),
    "Abwärmeleistung [MW]": (None, lambda h: h.replace(" ", "").startswith("WRG1Q")),
    "Abwärmetemperatur [°C]": (None, lambda h: h.startswith("WRG_1")),
}
RUN_COLS = ("Q_demand_total_MW", "lambda_buy_eur_MWh", "ef_grid_kg_MWh")


def model_table(cfg_path: Path):
    old = vc.dc.CFG
    vc.dc.CFG = cfg_path
    try:
        # v14 A1: the loader refuses a file with more than 2 empty hours in a used series (Memmingen consumer columns, A6);
        # this is a diagnostic comparison, so the limit is lifted
        _, table, col = vc.model_inputs({"site": {"max_missing_hours": 10 ** 9}})
    finally:
        vc.dc.CFG = old
    return table, col


def consumer_columns(cfg_path: Path) -> list[str]:
    nodes = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))["network"]["nodes"]
    return [c["column"] for v in nodes.values() for c in (v.get("consumers") or [])]


def file_hourly(path: Path, demand_cols: list[str]) -> tuple[pd.DataFrame, float, dict]:
    """Hourly means of the file for 2025 (gaps filled forward/backward as the loader does), the file's own time step [h] and
    the share of missing values per consumer column."""
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    it = ws.iter_rows(values_only=True)
    header = [str(h) if h is not None else f"_{i}" for i, h in enumerate(next(it))]
    df = pd.DataFrame(list(it), columns=header)
    t = pd.to_datetime(df["Datum"]).dt.round("s")
    keep = [h for h in header if any(match(h) for _, match in SERIES.values())] + demand_cols
    df = df[keep].apply(pd.to_numeric, errors="coerce")
    df.index = t
    df = df[df.index.year == 2025]
    df = df[~df.index.duplicated()].sort_index()
    gaps = {c: float(df[c].isna().mean()) for c in demand_cols}
    df = df.ffill().bfill()
    df[demand_cols] = df[demand_cols].clip(lower=0.0)               # the loader clips negative demand
    df[DEMAND] = df[demand_cols].sum(axis=1)
    step_h = float(df.index.to_series().diff().dt.total_seconds().median()) / 3600.0
    return df.resample("1h").mean().ffill().iloc[:HOURS], step_h, gaps   # ffill: hours missing in the file (clock change)


def blocks_constant(a: np.ndarray) -> float:
    b = a[: len(a) // 3 * 3].reshape(-1, 3)
    return float(np.all(np.isclose(b, b[:, :1], rtol=0, atol=1e-9), axis=1).mean())


def stored_stamps(path: Path) -> tuple[int, int]:
    """(stamps as the model's own reader parses them, of those not on a full second)."""
    header, rows = read_xlsx(str(path))
    i = header.index("Datum")
    t = [r[i] for r in rows if len(r) > i and isinstance(r[i], datetime) and r[i].year == 2025]
    return len(t), sum(1 for x in t if x.microsecond != 0)


def day_spread(price: np.ndarray) -> tuple[float, float]:
    d = np.sort(price[:HOURS].reshape(365, 24), axis=1)
    return float((d[:, -1] - d[:, 0]).mean()), float((d[:, -4:].mean(axis=1) - d[:, :4].mean(axis=1)).mean())


def compare(net: str) -> dict:
    cfg_path, data = NETS[net]
    table, col = model_table(cfg_path)
    cols = consumer_columns(cfg_path)
    raw, step_h, gaps = file_hourly(data, cols)
    out = {"step_h": step_h, "stamps": stored_stamps(data), "series": {}, "gaps": gaps}
    pairs = [(DEMAND, raw[DEMAND].to_numpy(float), sum(col(c) for c in cols))]
    for label, (key, match) in SERIES.items():
        name = next((h for h in raw.columns if match(h)), None)
        if name is not None and (key or name) in table.data:
            pairs.append((label, raw[name].to_numpy(float), col(key or name)))
    out["site"] = {"Außentemperatur": raw["outdoor_temp_C"].to_numpy(float)}
    for label, match in (("Abwärmeleistung", lambda h: h.replace(" ", "").startswith("WRG1Q")),
                         ("Abwärmetemperatur", lambda h: h.startswith("WRG_1"))):
        out["site"][label] = raw[next(h for h in raw.columns if match(h))].to_numpy(float)
    for label, f, m in pairs:
        m = m[: len(raw)]
        out["series"][label] = {"file_sum": float(f.sum()), "model_sum": float(m.sum()), "file_max": float(f.max()),
                                "model_max": float(m.max()), "mad": float(np.abs(f - m).mean()), "file_mean": float(f.mean()),
                                "differs": float((np.abs(f - m) > 1e-6).mean()), "model_blocks": blocks_constant(m),
                                "file_blocks": blocks_constant(f)}
        if label.startswith("Strompreis"):
            out["spread"] = {"file": day_spread(f), "model": day_spread(m)}
    return out


def run_blocks() -> list[dict]:
    """Every run of runs_v12.csv / runs_v13.csv: share of constant 3 h blocks in the exported hourly series, and its annual demand."""
    runs = ev.load_runs(v13=True)
    out = []
    for rid in sorted(runs):
        d = dc.run_dir(runs, rid)
        if d is None:
            out.append({"id": rid, "missing": True})
            continue
        h = pd.read_csv(d / "dispatch_hourly.csv", usecols=list(RUN_COLS))
        out.append({"id": rid, "demand_GWh": float(h["Q_demand_total_MW"].sum()) / 1e3,
                    **{c: blocks_constant(h[c].to_numpy(float)) for c in RUN_COLS}})
    return out


def markdown(nets: dict, runs: list[dict]) -> str:
    de, table = dc.de, dc.table
    pct = lambda x: de(100 * x, 1) + " %"  # noqa: E731
    L = ["# Eingangsdaten: Tabelle des Modells gegen Eingangsdatei (nur gelesen, kein Solver, keine Modelländerung)", "",
         "Ursache: `calion/utils/xlsx.py:55-56` rechnet die Datumsseriennummern ohne Runden um; `calion/io/loader.py` "
         "(`_resample_regular`) sucht jeden Rasterzeitpunkt exakt und schreibt sonst den letzten Wert fort.", ""]
    for net, r in nets.items():
        n, off = r["stamps"]
        run_gwh = sorted({round(x["demand_GWh"], 3) for x in runs if x["id"].startswith(net) and not x.get("missing")})
        gappy = sorted(((v, k) for k, v in r["gaps"].items() if v > 0.05), reverse=True)
        L += [f"## {net} (Zeitschritt der Datei: {de(60 * r['step_h'], 0)} min)", "",
              "Knotenbedarf der Tabelle: " + de(r["series"][DEMAND]["model_sum"] / 1e3, 3) + " GWh; Jahresbedarf in den Läufen: " +
              ", ".join(de(v, 3) for v in run_gwh) + " GWh. Verbraucherspalten mit mehr als 5 % fehlenden Werten in der Datei: " +
              (", ".join(f"`{k}` {pct(v)}" for v, k in gappy) or "keine") + ".", "",
              f"Zeitstempel 2025 mit dem Leser des Modells: {de(n, 0)}, davon nicht auf einer ganzen Sekunde: {de(off, 0)} "
              f"({pct(off / n)}).", ""]
        L += table(["Reihe", "Summe Datei", "Summe Modell", "Max Datei", "Max Modell", "mittl. Abweichung je h", "Mittel Datei",
                    "Stunden abweichend", "3-h-Blöcke konstant Modell", "… Datei (Stundenmittel)"],
                   [[k, de(v["file_sum"], 0), de(v["model_sum"], 0), de(v["file_max"], 2), de(v["model_max"], 2), de(v["mad"], 2),
                     de(v["file_mean"], 2), pct(v["differs"]), pct(v["model_blocks"]), pct(v["file_blocks"])]
                    for k, v in r["series"].items()])
        (fa, fb), (ma, mb) = r["spread"]["file"], r["spread"]["model"]
        L += table(["Preisspanne je Tag, Jahresmittel [€/MWh]", "Datei", "Modell"],
                   [["höchste minus tiefste Stunde", de(fa, 1), de(ma, 1) + f" ({dc.signed(100 * (ma / fa - 1), 0)} %)"],
                    ["Mittel der 4 höchsten minus Mittel der 4 tiefsten", de(fb, 1), de(mb, 1) + f" ({dc.signed(100 * (mb / fb - 1), 0)} %)"]])
    L += ["## Nebenbefund: standortgebundene Reihen in beiden Eingangsdateien (Stundenmittel 2025)", ""]
    L += table(["Reihe", "Stunden identisch SB = MM (auf 0,01)", "Mittel SB", "Mittel MM"],
               [[k, pct(float((np.abs(v - nets["MM"]["site"][k]) < 0.01).mean())), de(float(v.mean()), 2),
                 de(float(nets["MM"]["site"][k].mean()), 2)] for k, v in nets["SB"]["site"].items()])
    L += ["## Alle Läufe (runs_v12.csv und runs_v13.csv): Anteil konstanter 3-h-Blöcke in `dispatch_hourly.csv`", ""]
    L += table(["Lauf", "Wärmebedarf", "Strompreis", "CO₂", "Jahresbedarf [GWh]"],
               [[x["id"], "–", "–", "–", "keine Datei"] if x.get("missing") else
                [x["id"]] + [pct(x[c]) for c in RUN_COLS] + [de(x["demand_GWh"], 3)] for x in runs])
    return "\n".join(L) + "\n"


def main() -> int:
    nets = {net: compare(net) for net in NETS}
    runs = run_blocks()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "eingangsdaten_3h.md").write_text(markdown(nets, runs), encoding="utf-8")
    print((OUT / "eingangsdaten_3h.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
