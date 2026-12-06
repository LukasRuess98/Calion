from __future__ import annotations

import csv
import os
import re
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

import numpy as np

from calion.io._utils import _is_empty
from calion.logging_config import get_logger
from calion.utils.timeseries import TimeSeriesTable, fill_gaps
from calion.utils.xlsx import read_xlsx

logger = get_logger(__name__)


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _require(cond: bool, msg: str) -> None:
    if not cond:
        raise RuntimeError(msg)


def _normalise(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def _resolve_input_path(path: str, site_cfg: dict[str, Any]) -> Path:
    candidate = Path(path)
    if candidate.is_absolute():
        if candidate.exists():
            return candidate
        raise RuntimeError(f"Datei nicht gefunden: {candidate}")

    search_roots = []

    for key in ("input_base_dir", "input_dir", "data_root"):
        base = site_cfg.get(key)
        if isinstance(base, str) and base:
            search_roots.append(Path(base))

    env_root = os.getenv("ENERGIS_INPUT_ROOT")
    if env_root:
        search_roots.append(Path(env_root))

    search_roots.extend([Path.cwd(), PROJECT_ROOT])

    seen = set()
    for root in search_roots:
        if root in seen:
            continue
        seen.add(root)
        resolved = (root / candidate).expanduser()
        if resolved.exists():
            return resolved.resolve()

    raise RuntimeError(f"Datei nicht gefunden: {path}")


def _read_tabular(path: Path, sheet_name: str | None) -> tuple[list[str], list[list[Any]]]:
    """Return ``(header, rows)`` from CSV or XLSX input.

    CSV keeps diffs text-only for synthetic examples; XLSX remains supported for
    backwards compatibility.
    """

    if path.suffix.lower() == ".csv":
        with path.open(newline="", encoding="utf-8") as handle:
            reader = list(csv.reader(handle))
        if not reader:
            return [], []
        header = [col.strip() for col in reader[0]]
        data_rows: list[list[Any]] = []
        for row in reader[1:]:
            if not any(str(cell).strip() for cell in row):
                continue
            cells = list(row)
            if len(cells) < len(header):
                cells.extend([""] * (len(header) - len(cells)))
            elif len(cells) > len(header):
                cells = cells[: len(header)]
            data_rows.append(cells)
        return header, data_rows

    return read_xlsx(str(path), sheet_name=sheet_name)


def _whole_second(value: datetime) -> datetime:
    """Round to the nearest whole second (v14 A1): the grid lookup must not depend on float noise of the file's serials."""
    if value.microsecond == 0:
        return value
    return (value + timedelta(microseconds=500_000)).replace(microsecond=0)


def _parse_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        return _whole_second(value)
    if isinstance(value, (int, float)):
        # Excel serial date numbers are already converted by the XLSX helper.
        base = datetime(1899, 12, 30)
        return _whole_second(base + timedelta(days=float(value)))
    text = str(value).strip()
    for fmt in [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d.%m.%Y %H:%M",
        "%Y/%m/%d %H:%M",
    ]:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    # last resort: ISO parser
    try:
        return datetime.fromisoformat(text)
    except ValueError as exc:
        raise RuntimeError(f"Cannot parse datetime value: {value!r}") from exc


def _to_float(value: Any) -> float:
    if value is None or value == "":
        return float("nan")
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", ".")
    try:
        return float(text)
    except ValueError as exc:
        raise RuntimeError(f"Expected numeric value, got {value!r}") from exc


def _find_time_column(header: list[str]) -> str:
    candidates = ["datum", "date", "datetime", "zeit", "timestamp", "time"]
    norm = {_normalise(col): col for col in header}
    for cand in candidates:
        if cand in norm:
            return norm[cand]
    raise RuntimeError("Time column not found (e.g., 'Datum', 'Date', 'Time').")


def _map_column(header: list[str], candidates: list[str]) -> str | None:
    norm = {_normalise(col): col for col in header}
    for cand in candidates:
        key = _normalise(cand)
        if key in norm:
            return norm[key]
        for norm_key, original in norm.items():
            if norm_key.startswith(key) or key in norm_key:
                return original
    return None


def _build_records(header: list[str], rows: list[list[Any]]) -> list[dict[str, Any]]:
    records = []
    for row in rows:
        if all(_is_empty(value) for value in row):
            continue
        record = {}
        for col, value in zip(header, row, strict=False):
            record[col] = value
        records.append(record)
    return records


# Largest number of grid hours without any value in the file that a USED series may have before the load is refused
# (v14 A1). The hour that does not exist on the clock-change day is not counted.
MAX_MISSING_HOURS = 2


def eu_dst_gap_hours(first: datetime, last: datetime) -> set[datetime]:
    """Wall-clock hours that do not exist in naive local time (EU spring forward: last Sunday of March, 02:00-03:00)."""
    out: set[datetime] = set()
    for year in range(first.year, last.year + 1):
        d = date(year, 3, 31)
        d -= timedelta(days=(d.weekday() + 1) % 7)          # last Sunday of March
        out.add(datetime.combine(d, time(2, 0)))
    return {h for h in out if first <= h <= last}


def _to_grid(
    stamps: list[datetime], columns: dict[str, list[float]], dt_hours: float
) -> tuple[list[datetime], dict[str, np.ndarray], dict[str, np.ndarray], float]:
    """Bring the columns from the file's own stamps onto the model grid (v14 A1).

    Each grid point t carries the MEAN of the file values with stamp in [t, t + dt) (left-closed, labelled at the start of the
    interval); a 15 min file is therefore averaged per hour, not sampled. NaN values do not count. Returns the grid, the values
    (NaN where no valid value fell into the interval), the number of valid values per grid point, and the file's own step [s].
    """
    dt_s = int(round(dt_hours * 3600.0))
    if dt_s <= 0:
        raise RuntimeError(f"Invalid time step dt_h={dt_hours!r}")
    first = stamps[0]
    midnight = datetime.combine(first.date(), time.min)
    origin = midnight + timedelta(seconds=((first - midnight).total_seconds() // dt_s) * dt_s)
    sec = np.array([(t - origin).total_seconds() for t in stamps], dtype=float)
    pos = (sec // dt_s).astype(np.int64)
    n = int(pos[-1]) + 1
    native = float(np.median(np.diff(sec))) if len(sec) > 1 else float(dt_s)
    grid = [origin + timedelta(seconds=dt_s * i) for i in range(n)]
    values: dict[str, np.ndarray] = {}
    counts: dict[str, np.ndarray] = {}
    for key, col in columns.items():
        v = np.asarray(col, dtype=float)
        ok = ~np.isnan(v)
        cnt = np.bincount(pos[ok], minlength=n)
        tot = np.bincount(pos[ok], weights=v[ok], minlength=n)
        with np.errstate(invalid="ignore", divide="ignore"):
            values[key] = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)
        counts[key] = cnt
    return grid, values, counts, native


def _fill_grid(a: np.ndarray) -> np.ndarray:
    """Forward fill, then backward fill the leading gap (what the loader always did for hours without a value)."""
    out = a.copy()
    ok = ~np.isnan(out)
    if not ok.any():
        return out
    idx = np.where(ok, np.arange(len(out)), 0)
    np.maximum.accumulate(idx, out=idx)
    out = out[idx]
    lead = np.argmax(ok)
    out[:lead] = out[lead]
    return out


def load_input_excel(
    path: str,
    site_cfg: dict[str, Any],
    *,
    dt_hours: float | None = None,
    tz: str | None = None,
    input_time_is_local: bool | None = None,
    duplicate_strategy: str = "drop_first",
    gap_strategy: str = "ffill",
    ambiguous_policy: str = "first",
    strict_columns: Iterable[str] | None = None,
    check_window: tuple[datetime, datetime] | None = None,
) -> TimeSeriesTable:
    """Read the input workbook and return the hourly (``dt_hours``) model table.

    v14 A1: time stamps are rounded to whole seconds; a file finer than the grid is AVERAGED per grid interval; the grid hours
    without any value in the file are counted per series, reported, and a USED series (price, heat, CO2, outdoor temperature,
    WRG, plus ``strict_columns`` -- the columns the configuration refers to) with more than ``MAX_MISSING_HOURS`` of them
    inside ``check_window`` (default: the whole table; the clock-change hour is exempt) makes the load fail instead of being
    carried forward silently. ``site_cfg["max_missing_hours"]`` overrides the limit (diagnostics only).
    """
    resolved_path = _resolve_input_path(path, site_cfg)
    header, rows = _read_tabular(resolved_path, site_cfg.get("sheet_name"))
    _require(header, f"Input file {resolved_path} contains no data")
    records = _build_records(header, rows)

    time_col = _find_time_column(header)
    records = [rec for rec in records if not _is_empty(rec.get(time_col))]
    _require(records, f"Time column '{time_col}' contains no valid values.")
    timestamps = [_parse_datetime(rec[time_col]) for rec in records]

    year_target = site_cfg.get("year_target")
    if year_target is not None:
        year_target = int(year_target)
        filtered = [(ts, rec) for ts, rec in zip(timestamps, records, strict=False) if ts.year == year_target]
        _require(filtered, f"Im Zieljahr {year_target} keine Daten.")
        timestamps = [ts for ts, _ in filtered]
        records = [rec for _, rec in filtered]

    combined = sorted(zip(timestamps, records, strict=False), key=lambda item: item[0])
    unique_ts: list[datetime] = []
    unique_records: list[dict[str, Any]] = []
    seen = set()
    for ts, rec in combined:
        if ts in seen:
            continue
        seen.add(ts)
        unique_ts.append(ts)
        unique_records.append(rec)
    timestamps = unique_ts
    records = unique_records

    cols_cfg = site_cfg.get("columns", {})
    def pick(name: str, fallbacks: list[str]) -> str:
        if cols_cfg.get(name):
            value = cols_cfg[name]
            if isinstance(value, str):
                col = _map_column(header, [value])
            else:
                col = _map_column(header, [str(v) for v in value])
            if col:
                return col
        col = _map_column(header, fallbacks)
        _require(col is not None, f"Missing column for {name}")
        return col

    price_col = pick("price_candidates", ["Day_Ahead_Price €/MWh", "strompreis"])
    heat_col = pick("heat_candidates", ["Wärmebedarf MW", "waermebedarf"])
    co2_col = pick("co2_candidates", ["CO2_consumption_based kgCO2/MWh", "co2"])

    # Outdoor temperature for heating curve (optional)
    outdoor_temp_col = _map_column(header, [
        "Außentemperatur °C",
        "Außentemperatur",
        "aussentemperatur",
        "outdoor_temp",
        "T_outdoor",
        "T_amb",
        "Ambient_Temp",
        "ambient_temperature",
        "temperature_c",
    ])
    if "outdoor_temp_candidates" in cols_cfg:
        custom_col = cols_cfg["outdoor_temp_candidates"]
        if isinstance(custom_col, str):
            outdoor_temp_col = _map_column(header, [custom_col]) or outdoor_temp_col
        elif isinstance(custom_col, list):
            outdoor_temp_col = _map_column(header, custom_col) or outdoor_temp_col

    wrg_cols: dict[int, dict[str, str | None]] = {}
    for i in range(1, 5):
        q_key = f"wrg{i}_q_candidates"
        t_key = f"wrg{i}_t_candidates"
        wrg_cols[i] = {
            "q": pick(q_key, []) if q_key in cols_cfg else _map_column(header, [
                f"WRG{i}Q MW",
                f"WRG{i} Q MW",
                f"WRG{i}_Q MW",
                f"WRG{i}_Q MW_th",
                f"wrg{i}qmw",
            ]),
            "t": pick(t_key, []) if t_key in cols_cfg else _map_column(header, [
                f"WRG{i}_T °C",
                f"WRG{i} T °C",
                f"wrg{i} temp c",
            ]),
        }

    price = [_to_float(rec.get(price_col)) for rec in records]
    price_scale = float(site_cfg.get("price_scale_factor", 1.0))
    if price_scale != 1.0:
        price = [p * price_scale for p in price]
        logger.info("[LOAD] Electricity price scaled by %.3f", price_scale)
    # Z3 "Preisspreizung" sensitivity (2026-10-13): scales the SPREAD/amplitude of the
    # real spot-price series around its own mean, leaving the mean (and hence average
    # buy/sell revenue level) unchanged -- unlike price_scale_factor above, which shifts
    # the whole level. This is what makes storage/flexibility more or less valuable
    # without confounding it with a cheaper/more expensive grid overall. No existing
    # hook did this (price_scale_factor is a flat multiplier, grid.sell_spread_eur_mwh
    # is a flat EUR/MWh fee, neither touches variance) -- new, narrowly-scoped mechanism.
    price_amplitude = float(site_cfg.get("price_amplitude_factor", 1.0))
    if price_amplitude != 1.0 and price:
        price_mean = sum(price) / len(price)
        price = [price_mean + price_amplitude * (p - price_mean) for p in price]
        logger.info("[LOAD] Electricity price amplitude scaled by %.3f (mean %.3f preserved)",
                    price_amplitude, price_mean)
    heat = [_to_float(rec.get(heat_col)) for rec in records]
    co2 = [_to_float(rec.get(co2_col)) for rec in records] if co2_col else [0.0] * len(records)

    # Outdoor temperature (optional, for heating curve)
    outdoor_temp: list[float] = []
    if outdoor_temp_col:
        outdoor_temp = [_to_float(rec.get(outdoor_temp_col)) for rec in records]
        logger.info(f"[LOAD] Outdoor temperature found: column '{outdoor_temp_col}'")
    else:
        logger.info("[LOAD] No outdoor temperature column found (heating curve disabled)")

    data: dict[str, list[float]] = {
        "strompreis_EUR_MWh": price,
        "waermebedarf_MWth": heat,
        "grid_co2_kg_MWh": co2,
    }

    # Extract individual demand columns (V_*_demand_MWth, zone_*_demand_MWth, etc.)
    demand_pattern = re.compile(r"^[vV]_?\d+_demand_MWth$|^zone_\d+_demand_MWth$", re.IGNORECASE)
    demand_columns = [col for col in header if demand_pattern.match(col)]
    for demand_col in demand_columns:
        demand_values = [_to_float(rec.get(demand_col)) for rec in records]
        data[demand_col] = demand_values

    # Pass through any remaining Excel columns not yet loaded (e.g. ACRON station demand
    # columns like "August-Wessels-Str_MW" that don't match the V_*_demand_MWth pattern,
    # or WRG columns referenced by original name in YAML like "WRG1Q_MW").
    # Exclude only columns that are loaded under a DIFFERENT normalized key (price/heat/co2/
    # outdoor) to avoid double-loading. WRG source cols are included so configs can reference
    # them by their original Excel name.
    _already_renamed = {time_col, price_col, heat_col, co2_col, outdoor_temp_col} | set(demand_columns)
    _already_renamed.discard(None)
    for col in header:
        if col not in _already_renamed and col not in data:
            try:
                data[col] = [_to_float(rec.get(col)) for rec in records]
            except (RuntimeError, ValueError, TypeError):
                pass  # skip non-numeric columns (e.g. Tag/Zeit date-only columns)

    # Add outdoor temperature if available
    if outdoor_temp and any(t == t for t in outdoor_temp):  # Check for non-NaN values
        data["outdoor_temp_C"] = outdoor_temp

    wrg_scale = float(site_cfg.get("wrg_scale_factor", 1.0))
    for i in range(1, 5):
        q_col = wrg_cols[i]["q"]
        t_col = wrg_cols[i]["t"]
        if q_col:
            cap_vals = [_to_float(rec.get(q_col)) for rec in records]
            if wrg_scale != 1.0:
                cap_vals = [v * wrg_scale for v in cap_vals]
            data[f"WRG{i}_Q_cap"] = cap_vals
        if t_col:
            temps = [_to_float(rec.get(t_col)) for rec in records]
            data[f"WRG{i}_T_K"] = [temp + 273.15 if temp == temp else temp for temp in temps]
    if wrg_scale != 1.0:
        logger.info("[LOAD] WRG capacity scaled by %.3f", wrg_scale)

    _required_columns = {"strompreis_EUR_MWh", "waermebedarf_MWth", "grid_co2_kg_MWh"}

    # negative heat demand is clipped on the file's own stamps (NaN stays NaN until the grid is built)
    for key in list(data):
        if key == "waermebedarf_MWth" or demand_pattern.match(key):
            vals = np.asarray(data[key], dtype=float)
            negative_count = int(np.sum(vals < 0))
            if negative_count:
                logger.warning(
                    "[LOAD] Clipping %d negative heat demand value(s) to zero in column '%s'",
                    negative_count,
                    key,
                )
                data[key] = [max(0.0, v) if v == v else v for v in vals.tolist()]

    dt_hours = float(dt_hours if dt_hours is not None else site_cfg.get("dt_h", 1.0))

    # v14 A1: file stamps -> model grid (mean per interval), count the hours without a value, then fill the rest as before
    grid, gvalues, gcounts, native_s = _to_grid(timestamps, data, dt_hours)
    if native_s < dt_hours * 3600.0 - 1e-6:
        logger.info("[LOAD] file step %.0f s is finer than the grid (%.0f s): values averaged per grid interval",
                    native_s, dt_hours * 3600.0)
    elif native_s > dt_hours * 3600.0 + 1e-6:
        logger.warning("[LOAD] file step %.0f s is COARSER than the grid (%.0f s): grid hours without a stamp are carried forward",
                       native_s, dt_hours * 3600.0)

    max_missing = int(site_cfg.get("max_missing_hours", MAX_MISSING_HOURS))
    used = set(_required_columns)
    used.update(k for k in ("outdoor_temp_C",) if k in data)
    used.update(k for k in data if re.fullmatch(r"WRG\d_(Q_cap|T_K)", k))
    used.update(c for c in (strict_columns or ()) if c in data)
    w0, w1 = check_window if check_window else (grid[0], grid[-1])
    exempt = eu_dst_gap_hours(grid[0], grid[-1])
    in_window = np.array([(w0 <= g <= w1) and (g not in exempt) for g in grid], dtype=bool)
    missing: dict[str, int] = {}
    for key in data:
        miss = (gcounts[key] == 0) & in_window
        missing[key] = int(miss.sum())
    bad = {k: missing[k] for k in sorted(used) if missing.get(k, 0) > max_missing}
    summary = {k: missing[k] for k in sorted(used) if missing.get(k, 0) > 0}
    if summary:
        logger.warning("[LOAD] grid hours without any value in the file (used series, limit %d): %s", max_missing, summary)
    else:
        logger.info("[LOAD] no used series has grid hours without a value in the file")
    if bad:
        first = {}
        for k in bad:
            idx = np.flatnonzero((gcounts[k] == 0) & in_window)[:3]
            first[k] = [grid[i].strftime("%Y-%m-%d %H:%M") for i in idx]
        raise RuntimeError(
            f"[LOAD] {os.path.basename(str(path))}: used input series with more than {max_missing} grid hours that have no "
            f"value in the file (hours; first missing in brackets): "
            + "; ".join(f"{k}: {bad[k]} {first[k]}" for k in bad)
            + ". Not carried forward silently -- fix the input file, or lift the limit with site.max_missing_hours "
              "for a diagnostic load.")

    series: dict[str, list[float]] = {}
    _nan_passthrough: list[str] = []
    for key in data:
        filled = _fill_grid(gvalues[key])
        series[key] = filled.tolist()
        if bool(np.isnan(filled).any()):
            if key in _required_columns:
                _require(False, f"NaN in column {key}")
            else:
                _nan_passthrough.append(key)
    for key in _nan_passthrough:
        del series[key]
        logger.debug("[LOAD] Dropped pass-through column '%s' (NaN after fill)", key)

    table = TimeSeriesTable(grid, list(series.keys()), series)
    table.meta["missing_hours"] = missing
    table.meta["file_step_s"] = native_s

    if table.data["waermebedarf_MWth"] and max(table.data["waermebedarf_MWth"]) == 0:
        raise RuntimeError("Heat demand is zero everywhere. Please check column mapping.")

    logger.info(
        "[LOAD] %s -> %d steps from %s to %s",
        os.path.basename(path), len(table), table.index[0], table.index[-1],
    )

    return table
