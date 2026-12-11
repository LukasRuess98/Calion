"""v15 Teil B: prepare the Memmingen (MM) input file -- a separate script, the loader stays strict.

What it does (order v15, Teil B 1.-3.):
  * reads the quality-cleaned 15 min workbook of the MM consumers and brings every series onto the hourly model grid with the
    SAME function the loader uses (``calion.io.loader._to_grid``: left-closed mean of the valid values per hour, negative demand
    clipped to zero first). Hours that carry a value in the source are written unchanged ("measured").
  * outdoor temperature: DWD station Memmingen (03244, CDC hourly TT_TU, UTC -> local clock time as in the loader, hourly mean =
    mean of the readings at the hour's start and end).  Replaces the temperature column of the old file (which is not Memmingen).
  * consumers with <= 30 % of the horizon hours missing: regression  Q = a + b * HG(t) + weekly-hour factor  (168 classes),
    HG = max(0, T_HG - T_out), T_HG = 15 degC, additive or multiplicative weekly factor (chosen per consumer by blocked
    cross-validation); R2 / MAPE from the blocked cross-validation are reported.
  * consumers with > 30 % missing (V_22, V_15): normalized mean profile of the complete MM consumers, scaled to the annual energy
    that the consumer's own available hours imply (ratio estimator over its energy share); the extrapolation error of that
    method is measured with the complete consumers (pseudo gaps with the real availability pattern, leave one out).
  * every filled hour carries a flag (measured / regression / profile) in the flags file next to the value file.
  * the file starts at the horizon start and stops at the horizon end; the clock-change hour that does not exist is not written
    (as in the old file); the fall-back hour that is missing in the whole source is filled for the consumers and the temperature
    and left empty for price / CO2 (the loader carries those forward, exactly as before).

Outputs (default): inputs_v15/mm/Import_Data_Memmingen_v15.csv (+ _flags.csv, _plus30 / _minus30 sensitivity values, report json)
and docs/paper_2/agent_reports/v15/tables/mm_inputs_*.csv.

Usage:  python scripts/paper_2/mm_prepare_inputs.py [--src <xlsx|parquet|csv>] [--dwd inputs_v15/mm/dwd_03244]
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from calion.io.loader import _to_grid, eu_dst_gap_hours  # noqa: E402  (same hourly mean / clock-change rule as the loader)

HORIZON = (datetime(2025, 1, 1, 0, 0), datetime(2025, 12, 31, 23, 0))
T_HG = 15.0                 # heating limit temperature of the regression [degC] (order)
GAP_LIMIT = 0.30            # share of missing horizon hours: <= regression, > profile (order, F3)
N_BLOCKS = 12               # blocked cross-validation (contiguous blocks of the whole source span)
COMPLETE_MIN = 0.98         # a consumer is "complete" (profile basis) if >= 98 % of the source hours carry a value
MAPE_FLOOR = 0.10           # MAPE only over hours with demand >= 10 % of the consumer's mean
SHARE_WARN = 0.15           # share of the profile-filled consumers in the annual heat above which a sensitivity is required
SENSITIVITY = 0.30          # +-30 % on the profile-filled hours
DEMAND_RE = re.compile(r"^V_(\d+)_demand_MWth$")
DWD_STATION = "03244"
SHEET = "Data"


# ----------------------------------------------------------------------------------------------------------------- source
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_source(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".parquet":
        return pd.read_parquet(path)
    if suffix == ".csv":
        return pd.read_csv(path)
    return pd.read_excel(path, sheet_name=SHEET, engine="openpyxl")


@dataclass
class Hourly:
    """The source on the hourly model grid, exactly as the loader builds it before it fills anything."""
    grid: list[datetime]
    values: dict[str, np.ndarray]            # NaN where no valid value fell into the hour
    counts: dict[str, np.ndarray]            # valid source values per hour
    native_step_s: float
    exempt: set[datetime]                    # clock-change hours that do not exist in local time

    def idx(self, when: datetime) -> int:
        return int(round((when - self.grid[0]).total_seconds() / 3600.0))


def to_hourly(df: pd.DataFrame, columns: list[str]) -> Hourly:
    t = pd.to_datetime(df["Datum"]).dt.round("s")
    frame = df.assign(_t=t).sort_values("_t", kind="stable").drop_duplicates("_t", keep="first")   # loader: drop_first
    stamps = [x.to_pydatetime() for x in frame["_t"]]
    cols: dict[str, np.ndarray] = {}
    for c in columns:
        v = pd.to_numeric(frame[c], errors="coerce").to_numpy(dtype=float)
        if DEMAND_RE.match(c):
            v = np.where(v < 0, 0.0, v)                      # the loader clips negative demand on the file's own stamps
        cols[c] = v
    grid, values, counts, native = _to_grid(stamps, cols, 1.0)
    return Hourly(grid, values, counts, native, eu_dst_gap_hours(grid[0], grid[-1]))


# ------------------------------------------------------------------------------------------------------------------- DWD
def _read_dwd_product(raw: bytes) -> pd.Series:
    x = pd.read_csv(io.BytesIO(raw), sep=";", skipinitialspace=True, usecols=["MESS_DATUM", "TT_TU"])
    x["t"] = pd.to_datetime(x["MESS_DATUM"].astype(str), format="%Y%m%d%H")
    x.loc[x["TT_TU"] <= -999, "TT_TU"] = np.nan
    return x.set_index("t")["TT_TU"].astype(float)


def read_dwd(directory: Path) -> tuple[pd.Series, dict]:
    """Hourly 2 m air temperature [degC], index = UTC hour. The checked historical product wins over the 'recent' one."""
    parts, meta = [], {"files": {}}
    for z in sorted(directory.glob("*.zip")):
        with zipfile.ZipFile(z) as zf:
            prod = [n for n in zf.namelist() if n.startswith("produkt_tu_stunde")]
            if not prod:
                continue
            parts.append((("hist" if "_hist" in z.name else "recent"), _read_dwd_product(zf.read(prod[0]))))
            geo = [n for n in zf.namelist() if n.startswith("Metadaten_Geographie")]
            if geo and "geo" not in meta:
                meta["geo"] = zf.read(geo[0]).decode("latin-1").strip()
        meta["files"][z.name] = sha256(z)
    if not parts:
        raise RuntimeError(f"no DWD product zip in {directory}")
    parts.sort(key=lambda p: 0 if p[0] == "hist" else 1)
    out = parts[0][1]
    for _, s in parts[1:]:
        out = pd.concat([out, s[s.index > out.index.max()]])
    out = out[~out.index.duplicated(keep="first")].sort_index()
    meta["utc_first"], meta["utc_last"] = str(out.index.min()), str(out.index.max())
    return out, meta


def dwd_hourly_local(utc: pd.Series, grid: list[datetime]) -> tuple[np.ndarray, np.ndarray]:
    """Outdoor temperature on the model grid: local clock time (as the loader's naive stamps), duplicate hour of the clock change
    -> first, hourly mean = mean of the readings at the start and at the end of the hour. Returns (T, number of readings 0..2)."""
    loc = utc.copy()
    loc.index = loc.index.tz_localize("UTC").tz_convert("Europe/Berlin").tz_localize(None)
    loc = loc[~loc.index.duplicated(keep="first")]
    start = pd.DatetimeIndex(grid)
    a = loc.reindex(start).to_numpy(dtype=float)
    b = loc.reindex(start + pd.Timedelta(hours=1)).to_numpy(dtype=float)
    n = (~np.isnan(a)).astype(int) + (~np.isnan(b)).astype(int)
    with np.errstate(invalid="ignore"):
        t = np.where(n > 0, np.nansum(np.c_[a, b], axis=1) / np.maximum(n, 1), np.nan)
    return t, n


# ------------------------------------------------------------------------------------------------------------- regression
def heating_degrees(t: np.ndarray) -> np.ndarray:
    return np.maximum(0.0, T_HG - t)


def how_class(grid: list[datetime]) -> np.ndarray:
    return np.array([g.weekday() * 24 + g.hour for g in grid], dtype=int)


@dataclass
class Model:
    kind: str                    # "additive" | "multiplicative"
    a: float
    b: float
    f: np.ndarray                # weekly-hour factor: additive -> level per class [MW]; multiplicative -> factor with mean 1

    def predict(self, how: np.ndarray, hg: np.ndarray) -> np.ndarray:
        if self.kind == "additive":
            return np.maximum(0.0, self.f[how] + self.b * hg)
        return np.maximum(0.0, (self.a + self.b * hg) * self.f[how])


def fit_additive(y: np.ndarray, how: np.ndarray, hg: np.ndarray, tr: np.ndarray) -> Model:
    n = int(tr.sum())
    x = np.zeros((n, 169))
    x[np.arange(n), how[tr]] = 1.0
    x[:, 168] = hg[tr]
    beta, *_ = np.linalg.lstsq(x, y[tr], rcond=None)
    return Model("additive", 0.0, float(beta[168]), beta[:168].copy())


def fit_multiplicative(y: np.ndarray, how: np.ndarray, hg: np.ndarray, tr: np.ndarray, iterations: int = 30) -> Model:
    yt, ht, kt = y[tr], hg[tr], how[tr]
    f = np.ones(168)
    a = b = 0.0
    for _ in range(iterations):
        g = f[kt]
        (a, b), *_ = np.linalg.lstsq(np.c_[g, g * ht], yt, rcond=None)
        base = a + b * ht
        num = np.bincount(kt, weights=yt * base, minlength=168)
        den = np.bincount(kt, weights=base * base, minlength=168)
        f = np.where(den > 1e-12, num / np.maximum(den, 1e-12), 1.0)
        s = f.mean()
        f = f / s if s > 0 else np.ones(168)
    return Model("multiplicative", float(a), float(b), f)


FITTERS = {"additive": fit_additive, "multiplicative": fit_multiplicative}


def blocked_cv(y: np.ndarray, how: np.ndarray, hg: np.ndarray, kind: str, n_blocks: int = N_BLOCKS) -> dict:
    """Contiguous-block cross-validation over the measured hours (blocks of the whole source span, so a gap of weeks is tested
    the way it occurs). Pooled held-out R2, MAPE (hours >= MAPE_FLOOR x mean), MAE/mean and the bias of the held-out energy."""
    ok = ~np.isnan(y)
    pred = np.full(len(y), np.nan)
    for blk in np.array_split(np.arange(len(y)), n_blocks):
        te = np.zeros(len(y), bool)
        te[blk] = True
        tr = ok & ~te
        sel = te & ok
        if tr.sum() < 500 or not sel.any():
            continue
        pred[sel] = FITTERS[kind](y, how, hg, tr).predict(how[sel], hg[sel])
    m = ok & ~np.isnan(pred)
    if m.sum() < 200:
        return {"kind": kind, "n_test": int(m.sum()), "r2": np.nan, "mape": np.nan, "nmae": np.nan, "bias": np.nan, "mse": np.inf}
    yt, pt = y[m], pred[m]
    sst = float(((yt - yt.mean()) ** 2).sum())
    sse = float(((yt - pt) ** 2).sum())
    big = yt >= MAPE_FLOOR * yt.mean() if yt.mean() > 0 else np.zeros(len(yt), bool)
    return {
        "kind": kind, "n_test": int(m.sum()),
        "r2": 1.0 - sse / sst if sst > 0 else np.nan,
        "mape": float(np.mean(np.abs(yt[big] - pt[big]) / yt[big]) * 100.0) if big.any() else np.nan,
        "nmae": float(np.abs(yt - pt).sum() / yt.sum() * 100.0) if yt.sum() > 0 else np.nan,
        "bias": float((pt.sum() - yt.sum()) / yt.sum() * 100.0) if yt.sum() > 0 else np.nan,
        "mse": sse / len(yt),
    }


def regression_fill(y: np.ndarray, how: np.ndarray, hg: np.ndarray) -> tuple[np.ndarray, dict]:
    """Fill the NaN hours of ``y``; the form (additive / multiplicative) is the one with the smaller blocked-CV error."""
    ok = ~np.isnan(y)
    cv = {k: blocked_cv(y, how, hg, k) for k in FITTERS}
    kind = "multiplicative" if cv["multiplicative"]["mse"] <= cv["additive"]["mse"] else "additive"
    if not np.isfinite(cv[kind]["mse"]):
        kind = "multiplicative"
    model = FITTERS[kind](y, how, hg, ok)
    out = y.copy()
    miss = ~ok
    out[miss] = model.predict(how[miss], hg[miss])
    return out, {"kind": kind, "cv": cv[kind], "cv_other": cv["additive" if kind == "multiplicative" else "multiplicative"],
                 "a": model.a, "b": model.b}


# ----------------------------------------------------------------------------------------------------------------- profile
def make_profile(q: dict[str, np.ndarray], members: list[str], ref: np.ndarray) -> np.ndarray:
    """Normalized mean profile of the member consumers: per hour the energy-weighted mean of q_c / mean_c over the members that
    carry a value (mean_c = mean over the reference hours); dimensionless, about 1 on average. Hours without any member value
    are interpolated linearly."""
    num = np.zeros(len(next(iter(q.values()))))
    den = np.zeros_like(num)
    for c in members:
        v = q[c]
        m = float(np.nanmean(v[ref]))
        if not np.isfinite(m) or m <= 0:
            continue
        ok = ~np.isnan(v)
        num[ok] += v[ok]
        den[ok] += m
    with np.errstate(invalid="ignore", divide="ignore"):
        p = np.where(den > 0, num / den, np.nan)
    if np.isnan(p).any():
        i = np.arange(len(p))
        good = ~np.isnan(p)
        p = np.interp(i, i[good], p[good])
    return p


def profile_scale(y: np.ndarray, p: np.ndarray) -> float:
    """Ratio estimator: scale s [MW] so that s * p reproduces the consumer's own available energy (its energy share)."""
    ok = ~np.isnan(y)
    den = float(p[ok].sum())
    return float(y[ok].sum() / den) if den > 0 else float("nan")


def profile_validation(q: dict[str, np.ndarray], complete: list[str], patterns: dict[str, np.ndarray], ref: np.ndarray,
                       year: np.ndarray) -> list[dict]:
    """Extrapolation error of the profile method: each complete consumer is cut to the availability of a real profile-filled
    consumer, its annual energy is re-estimated with a profile from the OTHER complete consumers, and compared with the truth."""
    rows = []
    for pname, avail in patterns.items():
        errs = []
        for c in complete:
            others = [x for x in complete if x != c]
            p = make_profile({x: q[x] for x in others}, others, ref)
            v = q[c]
            truth_mw = float(np.nanmean(v[year]))
            cut = np.where(avail, v, np.nan)
            if np.isnan(cut).all() or truth_mw <= 0:
                continue
            s = profile_scale(cut, p)
            est_mw = s * float(p[year].mean())
            errs.append((c, (est_mw - truth_mw) / truth_mw * 100.0, truth_mw))
        e = np.array([x[1] for x in errs])
        w = np.array([x[2] for x in errs])
        rows.append({
            "pattern": pname, "n_standins": len(errs), "hours_available": int(avail.sum()),
            "mean_err_pct": float(e.mean()), "median_err_pct": float(np.median(e)), "std_err_pct": float(e.std()),
            "p10_pct": float(np.percentile(e, 10)), "p90_pct": float(np.percentile(e, 90)),
            "min_pct": float(e.min()), "max_pct": float(e.max()),
            "energy_weighted_err_pct": float((e * w).sum() / w.sum()),
            "within_30pct": float(np.mean(np.abs(e) <= 30.0) * 100.0),
            "per_standin": {c: round(x, 1) for c, x, _ in errs},
        })
    return rows


# ----------------------------------------------------------------------------------------------------------------- build
@dataclass
class Prepared:
    stamps: list[datetime]
    values: dict[str, np.ndarray]            # output columns (horizon rows only)
    flags: dict[str, list[str]]
    report: dict = field(default_factory=dict)


def prepare(src: pd.DataFrame, dwd_utc: pd.Series, horizon: tuple[datetime, datetime] = HORIZON,
            *, source_meta: dict | None = None, dwd_meta: dict | None = None) -> Prepared:
    demand_cols = sorted((c for c in src.columns if DEMAND_RE.match(c)), key=lambda c: int(DEMAND_RE.match(c).group(1)))
    shared = [c for c in ("strompreis_EUR_MWh", "grid_co2_kg_MWh", "outdoor_temp_C") if c in src.columns]
    hr = to_hourly(src, demand_cols + shared)
    n = len(hr.grid)
    i0, i1 = hr.idx(horizon[0]), hr.idx(horizon[1])
    if i0 < 0 or i1 >= n:
        raise RuntimeError(f"horizon {horizon} outside the source span {hr.grid[0]} .. {hr.grid[-1]}")
    year = np.zeros(n, bool)
    year[i0:i1 + 1] = True
    exempt = np.array([g in hr.exempt for g in hr.grid], bool)
    out_rows = year & ~exempt                                  # hours that are written
    how = how_class(hr.grid)

    # --- outdoor temperature (DWD)
    t_dwd, nread = dwd_hourly_local(dwd_utc, hr.grid)
    t_flag = np.where(nread == 2, "dwd", np.where(nread == 1, "dwd_one_reading", "interpolated"))
    if np.isnan(t_dwd).any():
        i = np.arange(n)
        good = ~np.isnan(t_dwd)
        t_dwd = np.interp(i, i[good], t_dwd[good])
    hg = heating_degrees(t_dwd)
    t_old = hr.values.get("outdoor_temp_C")

    # --- consumers
    q = {c: hr.values[c].copy() for c in demand_cols}
    n_year = int(out_rows.sum())
    miss_year = {c: int((np.isnan(q[c]) & out_rows).sum()) for c in demand_cols}
    frac = {c: miss_year[c] / n_year for c in demand_cols}
    complete = [c for c in demand_cols
                if float((~np.isnan(q[c])).mean()) >= COMPLETE_MIN and float(np.nanmean(q[c][year])) > 0]
    filled: dict[str, np.ndarray] = {}
    flags: dict[str, np.ndarray] = {}
    info: dict[str, dict] = {}
    profile_ids = [c for c in demand_cols if frac[c] > GAP_LIMIT]
    p_all = make_profile({c: q[c] for c in complete}, complete, year)
    for c in demand_cols:
        y = q[c]
        measured = ~np.isnan(y)
        fl = np.where(measured, "measured", "")
        if frac[c] == 0.0:
            val = y.copy()
            meth = "measured"
            extra: dict = {}
        elif c in profile_ids:
            s = profile_scale(y, p_all)
            val = np.where(measured, y, s * p_all)
            fl = np.where(measured, "measured", "profile")
            meth = "profile"
            extra = {"scale_mw": s, "annual_gwh_extrapolated": s * float(p_all[year].sum()) / 1000.0,
                     "hours_available_source": int(measured.sum()),
                     "first_measured": str(hr.grid[int(np.argmax(measured))])}
        else:
            val, extra = regression_fill(y, how, hg)
            fl = np.where(measured, "measured", "regression")
            meth = "regression"
        # the hours of the year that are still empty can only be the clock-change hour (exempt) -> nothing to flag
        filled[c], flags[c] = val, fl
        info[c] = {"method": meth, "missing_hours": miss_year[c], "missing_pct": 100.0 * frac[c],
                   "longest_gap_h": _longest_run(np.isnan(y) & out_rows),
                   "measured_gwh_year": float(np.nansum(np.where(year, y, np.nan)) / 1000.0), **extra}
    # --- annual energies / shares
    for c in demand_cols:
        info[c]["annual_gwh"] = float(filled[c][out_rows].sum() / 1000.0)
        info[c]["filled_gwh"] = float((filled[c] * (flags[c] != "measured"))[out_rows].sum() / 1000.0)
    total_gwh = sum(info[c]["annual_gwh"] for c in demand_cols)
    prof_gwh = sum(info[c]["annual_gwh"] for c in profile_ids)
    for c in demand_cols:
        info[c]["share_pct"] = 100.0 * info[c]["annual_gwh"] / total_gwh if total_gwh else float("nan")

    # --- validation of the profile extrapolation (real availability patterns of the profile consumers)
    patterns = {c: ~np.isnan(q[c]) for c in profile_ids}
    pv = profile_validation(q, complete, patterns, year, year) if patterns and len(complete) > 2 else []

    # --- outputs
    sel = np.flatnonzero(out_rows)
    stamps = [hr.grid[i] for i in sel]
    values: dict[str, np.ndarray] = {}
    flagcols: dict[str, list[str]] = {}
    for c in ("strompreis_EUR_MWh", "grid_co2_kg_MWh"):
        if c in hr.values:
            values[c] = hr.values[c][sel]
            flagcols[c] = ["measured" if not np.isnan(v) else "missing_loader_ffill" for v in values[c]]
    total = np.zeros(len(sel))
    for c in demand_cols:
        total += filled[c][sel]
    values["Waermebedarf_MWth"] = total
    values["outdoor_temp_C"] = t_dwd[sel]
    flagcols["outdoor_temp_C"] = [str(x) for x in t_flag[sel]]
    for c in demand_cols:
        values[c] = filled[c][sel]
        flagcols[c] = [str(x) for x in flags[c][sel]]

    rep = {
        "horizon": [str(horizon[0]), str(horizon[1])], "rows": len(sel), "source_span": [str(hr.grid[0]), str(hr.grid[-1])],
        "source_native_step_s": hr.native_step_s, "exempt_clock_change_hours": sorted(str(x) for x in hr.exempt),
        "consumers": info, "profile_consumers": profile_ids, "complete_consumers": complete,
        "annual_total_gwh": total_gwh, "profile_share_pct": 100.0 * prof_gwh / total_gwh if total_gwh else float("nan"),
        "profile_gwh": prof_gwh, "share_warning": bool(total_gwh and prof_gwh / total_gwh > SHARE_WARN),
        "profile_validation": pv,
        "temperature": {
            "readings_missing_hours_in_file_window": int((nread == 0).sum()),
            "old_column_mean": float(np.nanmean(t_old[out_rows])) if t_old is not None else None,
            "dwd_mean": float(t_dwd[out_rows].mean()),
            "mean_diff_old_minus_dwd": float(np.nanmean((t_old - t_dwd)[out_rows])) if t_old is not None else None,
            "mae_old_vs_dwd": float(np.nanmean(np.abs(t_old - t_dwd)[out_rows])) if t_old is not None else None,
            "corr_old_dwd": float(np.corrcoef(t_old[out_rows & ~np.isnan(t_old)], t_dwd[out_rows & ~np.isnan(t_old)])[0, 1])
            if t_old is not None else None,
            "hours_one_reading": int((nread[out_rows] == 1).sum()), "hours_interpolated": int((nread[out_rows] == 0).sum()),
        },
        "source": source_meta or {}, "dwd": dwd_meta or {},
        "parameters": {"T_HG": T_HG, "gap_limit": GAP_LIMIT, "n_blocks": N_BLOCKS, "complete_min": COMPLETE_MIN,
                       "mape_floor": MAPE_FLOOR, "sensitivity": SENSITIVITY},
        "flag_counts": {c: {k: int(v) for k, v in pd.Series(flagcols[c]).value_counts().items()} for c in flagcols},
    }
    return Prepared(stamps, values, flagcols, rep)


def _longest_run(mask: np.ndarray) -> int:
    best = cur = 0
    for v in mask:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def sensitivity(prep: Prepared, factor: float) -> dict[str, np.ndarray]:
    """Values with the profile-filled hours scaled by ``factor`` (+-30 % sensitivity of the extrapolated consumers)."""
    vals = {k: v.copy() for k, v in prep.values.items()}
    for c in prep.report["profile_consumers"]:
        fl = np.array(prep.flags[c])
        vals[c] = np.where(fl == "profile", vals[c] * factor, vals[c])
    vals["Waermebedarf_MWth"] = sum(vals[c] for c in prep.report["consumers"])
    return vals


# ------------------------------------------------------------------------------------------------------------------ write
VALUE_ORDER = ["strompreis_EUR_MWh", "grid_co2_kg_MWh", "Waermebedarf_MWth", "outdoor_temp_C"]


def _fmt(v: float) -> str:
    return "" if v != v else repr(float(v))


def write_csv(path: Path, stamps: list[datetime], values: dict[str, np.ndarray]) -> None:
    cols = [c for c in VALUE_ORDER if c in values] + [c for c in values if DEMAND_RE.match(c)]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        fh.write(",".join(["Datum"] + cols) + "\n")
        for i, s in enumerate(stamps):
            fh.write(",".join([s.strftime("%Y-%m-%d %H:%M:%S")] + [_fmt(values[c][i]) for c in cols]) + "\n")


def write_flags(path: Path, stamps: list[datetime], flags: dict[str, list[str]]) -> None:
    cols = [c for c in VALUE_ORDER if c in flags] + [c for c in flags if DEMAND_RE.match(c)]
    with path.open("w", newline="", encoding="utf-8") as fh:
        fh.write(",".join(["Datum"] + [c + "_flag" for c in cols]) + "\n")
        for i, s in enumerate(stamps):
            fh.write(",".join([s.strftime("%Y-%m-%d %H:%M:%S")] + [flags[c][i] for c in cols]) + "\n")


def consumer_table(rep: dict) -> pd.DataFrame:
    rows = []
    for c, d in rep["consumers"].items():
        cv = d.get("cv") or {}
        rows.append({
            "consumer": c.replace("_demand_MWth", ""), "method": d["method"], "missing_h": d["missing_hours"],
            "missing_pct": round(d["missing_pct"], 2), "longest_gap_h": d["longest_gap_h"],
            "form": d.get("kind", ""), "cv_r2": _r(cv.get("r2"), 3), "cv_mape_pct": _r(cv.get("mape"), 1),
            "cv_nmae_pct": _r(cv.get("nmae"), 1), "cv_energy_bias_pct": _r(cv.get("bias"), 2),
            "measured_gwh": round(d["measured_gwh_year"], 4), "filled_gwh": round(d["filled_gwh"], 4),
            "annual_gwh": round(d["annual_gwh"], 4), "share_pct": round(d["share_pct"], 2),
        })
    return pd.DataFrame(rows)


def _r(x, k):
    return "" if x is None or x != x else round(float(x), k)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=str(ROOT / "data" / "Import_Data_Memmingen_epronet_cleaned.xlsx"))
    ap.add_argument("--dwd", default=str(ROOT / "inputs_v15" / "mm" / "dwd_03244"))
    ap.add_argument("--out", default=str(ROOT / "inputs_v15" / "mm" / "Import_Data_Memmingen_v15.csv"))
    ap.add_argument("--tables", default=str(ROOT / "docs" / "paper_2" / "agent_reports" / "v15" / "tables"))
    ap.add_argument("--source-xlsx-for-hash", default=None, help="original workbook (hash only) when --src is a cache of it")
    a = ap.parse_args(argv)
    src_path, out = Path(a.src), Path(a.out)
    df = read_source(src_path)
    hash_path = Path(a.source_xlsx_for_hash) if a.source_xlsx_for_hash else src_path
    dwd_utc, dwd_meta = read_dwd(Path(a.dwd))
    prep = prepare(df, dwd_utc, source_meta={"file": hash_path.name, "sha256": sha256(hash_path), "rows": int(len(df)),
                                             "bytes": hash_path.stat().st_size}, dwd_meta=dwd_meta)
    write_csv(out, prep.stamps, prep.values)
    write_flags(out.with_name(out.stem + "_flags.csv"), prep.stamps, prep.flags)
    for tag, f in (("plus30", 1.0 + SENSITIVITY), ("minus30", 1.0 - SENSITIVITY)):
        write_csv(out.with_name(out.stem + f"_{tag}.csv"), prep.stamps, sensitivity(prep, f))
    prep.report["output"] = {"csv": out.name, "sha256": sha256(out), "bytes": out.stat().st_size}
    out.with_name(out.stem + "_report.json").write_text(json.dumps(prep.report, indent=1, default=str), encoding="utf-8")
    tables = Path(a.tables)
    tables.mkdir(parents=True, exist_ok=True)
    consumer_table(prep.report).to_csv(tables / "mm_inputs_consumers.csv", index=False)
    pv = [{k: v for k, v in r.items() if k != "per_standin"} for r in prep.report["profile_validation"]]
    pd.DataFrame(pv).to_csv(tables / "mm_inputs_profile_validation.csv", index=False)
    print(f"rows {prep.report['rows']}, profile share {prep.report['profile_share_pct']:.1f} %, out {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
