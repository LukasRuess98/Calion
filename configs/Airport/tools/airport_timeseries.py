"""
Airport (AEM) – Zeitreihen aus den Rohdaten aufbereiten.

Ergebnis (alle Zeitstempel in UTC, Intervallbeginn; Spalte 'time_local' zusätzlich):
  data/airport_plant_15min.csv     Erzeuger, Speicher, Strangmessungen (gemessen, bereinigt)
  data/airport_strands_15min.csv   Strangwärmelasten West/Süd/Nord/Ost inkl. Herkunfts-Flag
  data/airport_external_15min.csv  Day-Ahead-Preis, CO2-Intensität Strom, Außentemperatur DWD
  data/airport_stations_1h.csv     Wärmelast je Übergabestation + Rest je Strang (Verluste)
  data/airport_timeseries_1h.csv   Stundenwerte von Anlage + Strängen + extern (Bequemlichkeit)

Betrachtungszeitraum: 13.11.2025 00:00 bis 12.11.2026 23:45 Ortszeit (= 8760 h in UTC).

Benötigt: pandas, numpy, openpyxl
"""
from __future__ import annotations

import io
import json
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

TZ = "Europe/Berlin"
START_UTC = pd.Timestamp("2025-11-12 23:00", tz="UTC")
END_UTC = pd.Timestamp("2026-11-12 23:00", tz="UTC")          # exklusiv
IDX15 = pd.date_range(START_UTC, END_UTC, freq="15min", inclusive="left")
LOCAL = IDX15.tz_convert(TZ).tz_localize(None)            # Ortszeit ohne Zeitzone
TES_KWH_PER_K = 2 * 150 * 0.975 * 4.19 / 3.6   # 2 x 150 m³, rho*cp bei ~75 °C -> kWh/K

# physikalische Obergrenzen [kW] zum Entfernen von Zählerausreißern
CAPS = {"q_bhkw1_kw": 450, "q_bhkw2_kw": 2000, "q_notkuehler_kw": 1900, "q_gemischkuehler_kw": 250,
        "q_kessel1_kw": 5600, "q_kessel2_kw": 4400, "q_kessel3_kw": 4400,
        "q_west_kw": 4000, "q_sued_kw": 900, "q_nord_kw": 700, "p_el_bhkw2_kw": 1600}


# --------------------------------------------------------------------------- Einlesen
def load_trend(path: Path) -> pd.DataFrame:
    raw = path.read_bytes()
    try:
        txt = raw.decode("utf-8")
    except UnicodeDecodeError:
        txt = raw.decode("latin1")
    lines = [ln for ln in txt.splitlines() if ln.strip()]
    header = lines[0].rstrip(";").split(";")
    data = [ln for ln in lines[1:] if ln[:2].isdigit()]
    df = pd.read_csv(io.StringIO("\n".join(data)), sep=";", header=None, dtype=str)
    df = df.iloc[:, :len(header)]
    cols, seen = [], {}
    for h in header:
        k = seen.get(h, 0)
        cols.append(h if k == 0 else f"{h}#{k}")
        seen[h] = k + 1
    df.columns = cols
    t = pd.to_datetime(df["Datum"] + " " + df["Zeit"], format="%d.%m.%Y %H:%M:%S")
    t = pd.DatetimeIndex(t).tz_localize(TZ, ambiguous="infer", nonexistent="shift_forward").tz_convert("UTC")
    df = df.drop(columns=["Datum", "Zeit"])
    df = df.apply(lambda s: pd.to_numeric(s.str.replace(",", "."), errors="coerce"))
    df.index = t
    return df[~df.index.duplicated()]


def clean_power(s: pd.Series, cap: float) -> pd.Series:
    s = s.where((s >= -50) & (s <= cap)).clip(lower=0)
    return s.reindex(IDX15).interpolate(limit=4)          # Lücken bis 1 h linear füllen


def find(df: pd.DataFrame, *keys: str) -> pd.Series:
    col = [c for c in df.columns if all(k in c for k in keys)]
    if not col:
        raise KeyError(keys)
    return df[col[0]]


# --------------------------------------------------------------------------- Anlage
def build_plant(raw_dir: Path) -> pd.DataFrame:
    h = raw_dir / "Trenddaten AEM" / "Heizwerk AEM"
    b1 = load_trend(h / "trendexport BHKW 1.csv")
    b2a = load_trend(h / "trendexport BHWK 2 Teil 1.csv")
    b2b = load_trend(h / "trendexport BHWK 2 Teil 2.csv")
    b2c = load_trend(h / "trendexport BHWK 2 Teil 3.csv")
    k1 = load_trend(h / "trendexport Kessel 1.csv")
    k2 = load_trend(h / "trendexport Kessel 2.csv")
    k3 = load_trend(h / "trendexport Kessel32.csv")
    tes = load_trend(h / "trendexport Pufferspeicher.csv")
    w = load_trend(h / "trendexport Strang West.csv")
    s = load_trend(h / "trendexport Strang Süd.csv")
    n = load_trend(h / "trendexport Strang Custodial.csv")

    out = pd.DataFrame(index=IDX15)
    out["q_bhkw1_kw"] = clean_power(find(b1, "BHKW 1 Leistung"), CAPS["q_bhkw1_kw"])
    out["q_bhkw2_kw"] = clean_power(find(b2a, "BHKW 2 Netz Leistung"), CAPS["q_bhkw2_kw"])
    out["q_notkuehler_kw"] = clean_power(find(b2a, "Notkühler Leistung"), CAPS["q_notkuehler_kw"])
    out["q_gemischkuehler_kw"] = clean_power(find(b2b, "Gemischküh. Leistung"), CAPS["q_gemischkuehler_kw"])
    out["p_el_bhkw2_kw"] = clean_power(find(b2c, "P Ist BHKW 2"), CAPS["p_el_bhkw2_kw"])
    out["v_gas_bhkw2_m3h"] = find(b2a, "Gaszähler Durchfluss").reindex(IDX15).clip(lower=0)
    out["t_vl_bhkw2_c"] = find(b2a, "BHKW 2 Netz Vorlauftemperatur").reindex(IDX15)
    out["t_rl_bhkw2_c"] = find(b2a, "BHKW 2 Netz Rücklauftemperautur").reindex(IDX15)
    out["q_kessel1_kw"] = clean_power(find(k1, "Kessel 1", "Leistung"), CAPS["q_kessel1_kw"])
    out["q_kessel2_kw"] = clean_power(find(k2, "Kessel 2", "Leistung"), CAPS["q_kessel2_kw"])
    out["q_kessel3_kw"] = clean_power(find(k3, "Kessel 3", "Leistung"), CAPS["q_kessel3_kw"])
    # Status-/Freigabesignale (0/1)
    for name, df, key in [("bm_bhkw1", b1, "BM BHKW 1"), ("fg_bhkw1", b1, "FG BHKW 1"),
                          ("bm_bhkw2", b2c, "BM BHKW 2"), ("fg_bhkw2_biogas", b2c, "FG BHKW 2 -Biogasversorger-"),
                          ("fg_bhkw2_msr", b2c, "FG BHKW 2 MSR"),
                          ("bm_kessel1", k1, "BM Heizkessel 1"), ("bm_kessel2", k2, "BM Heizkessel 2"),
                          ("bm_kessel3", k3, "BM Heizkessel 3"), ("fg_kessel3", k3, "FG Heizkessel 3")]:
        out[name] = find(df, key).reindex(IDX15).ffill(limit=4)
    out["sw_kessel3_c"] = find(k3, "SW Heizkessel 3").reindex(IDX15)
    # Pufferspeicher: 2 Behälter (HS1, HS2) mit je 10 Fühlern (1 = oben, 10 = unten)
    for hs in (1, 2):
        for i in range(1, 11):
            out[f"t_tes{hs}_{i:02d}_c"] = find(tes, f"Temp. {i} HS {hs}").reindex(IDX15).interpolate(limit=4)
    tcols = [c for c in out.columns if c.startswith("t_tes")]
    out["t_tes_mean_c"] = out[tcols].mean(axis=1)
    # Speicherinhalt relativ zu 60 °C (Rücklaufniveau) – nur als Orientierung
    out["e_tes_rel60_kwh"] = (out["t_tes_mean_c"] - 60.0) * TES_KWH_PER_K
    # Strangabgänge an der Heizzentrale
    for tag, df, cap in [("west", w, CAPS["q_west_kw"]), ("sued", s, CAPS["q_sued_kw"]), ("nord", n, CAPS["q_nord_kw"])]:
        key = {"west": "Strang West", "sued": "Strang Süd", "nord": "Strang Custodial"}[tag]
        out[f"q_{tag}_meas_kw"] = clean_power(find(df, key, "Leistung"), cap)
        out[f"t_vl_{tag}_c"] = find(df, key, "Vorlauftemperatur").reindex(IDX15).where(lambda x: x.between(20, 110))
        out[f"t_rl_{tag}_c"] = find(df, key, "Rücklauftemperautur").reindex(IDX15).where(lambda x: x.between(10, 110))
        out[f"m3h_{tag}"] = find(df, key, "Durchfluss").reindex(IDX15).where(lambda x: x.between(0, 300))
    # Nord: Zähler liefert erst ab Ende April 2026 Werte
    first_nord = out["q_nord_meas_kw"].first_valid_index()
    out.loc[out.index < first_nord, ["q_nord_meas_kw", "t_vl_nord_c", "t_rl_nord_c", "m3h_nord"]] = np.nan
    return out


# --------------------------------------------------------------------------- Excel (Monatsablesung)
def read_excel_meters(xlsx: Path) -> pd.DataFrame:
    """Kumulierte Zählerstände -> Monatsverbräuche [MWh] (Spalten = Monatsbeginn)."""
    ws = openpyxl.load_workbook(xlsx, data_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    head = rows[2]
    date_cols = []
    for j, v in enumerate(head):
        if isinstance(v, str) and v[:2].isdigit():
            d, m, y = v.split(".")
            d = min(int(d), 28) if int(m) == 2 else min(int(d), 30 if int(m) in (4, 6, 9, 11) else 31)
            ts = pd.Timestamp(int(y), int(m), d)
            if v.startswith("01.11"):
                ts = pd.Timestamp(int(y), 10, 31)      # Ablesung 01.11.2023 = Monatsende Okt.
            date_cols.append((j, ts))
    recs = {}
    for r in rows[3:]:
        name = r[0] if r[0] is not None else r[1]
        key = f"{r[0]}|{r[1]}|{r[3]}"
        vals = {ts: r[j] for j, ts in date_cols if isinstance(r[j], (int, float))}
        if len(vals) >= 2:
            recs[key] = pd.Series(vals).sort_index()
    cum = pd.DataFrame(recs)
    me = pd.date_range("2019-12-31", "2026-09-30", freq="ME")
    cum = cum.reindex(cum.index.union(me)).interpolate(limit_area="inside").reindex(me)
    monthly = cum.diff()
    monthly = monthly.where(monthly >= 0)          # Zählertausch/Reset -> unbekannt
    monthly.index = monthly.index.to_period("M").to_timestamp()
    return monthly


def excel_col(monthly: pd.DataFrame, excel_id: str) -> pd.Series:
    cand = [c for c in monthly.columns if c.split("|")[0] == excel_id]
    if not cand:
        cand = [c for c in monthly.columns if c.split("|")[1] == excel_id or c.split("|")[2] == excel_id]
    return monthly[cand[0]] if cand else None


# --------------------------------------------------------------------------- Stränge
def month_targets(series_monthly: pd.Series, ref_window: pd.Series, ref_monthly: pd.Series,
                  fallback_months: dict | None = None) -> pd.Series:
    """Monatsenergie [MWh] eines Zählers auf den Betrachtungszeitraum zuschneiden.

    series_monthly : Monatsverbrauch laut Excel (Index = Monatsbeginn)
    ref_window     : gemessene Referenzleistung [kW] im Zeitraum (Strang West, Ortszeit-Index)
    ref_monthly    : Monatsverbrauch der Referenz laut Excel
    fallback_months: fehlende Monate (Okt./Nov. 2026) -> Vorjahresmonat
    Angeschnittene Monate (Nov. 2025, Nov. 2026) werden anteilig angesetzt:
    Anteil = Referenzenergie im Zeitraum / Referenzenergie im ganzen Monat
    (falls die Referenz für den ganzen Monat fehlt: Anteil nach Tagen).
    """
    fallback_months = fallback_months or {}
    ref_in = ref_window.resample("MS").sum() * 0.25 / 1000
    days_in = ref_window.resample("MS").count() / 96
    out = {}
    for m in ref_in.index:
        val = series_monthly.get(m, np.nan)
        if pd.isna(val) and m in fallback_months:
            val = series_monthly.get(fallback_months[m], np.nan)
        full = ref_monthly.get(m, np.nan)
        if pd.notna(full) and full > 0:
            share = min(1.0, ref_in[m] / full)
        else:
            share = days_in[m] / pd.Period(m, "M").days_in_month
        out[m] = max(val, 0.0) * share if pd.notna(val) else np.nan
    return pd.Series(out)


def distribute(daily_raw: pd.Series, targets_m: pd.Series, shape15: pd.Series) -> pd.Series:
    """Monatsenergie [MWh] -> Tage (Gewichte daily_raw) -> Viertelstunden (Form shape15) in kW."""
    d = daily_raw.clip(lower=0) + 1e-6
    month = d.index.to_period("M").to_timestamp()
    tgt = targets_m.reindex(month).fillna(0).values
    e_day = d / d.groupby(month).transform("sum") * tgt * 1000          # kWh je Tag
    day_of = LOCAL.normalize()
    sh = pd.Series(np.asarray(shape15, dtype=float), index=IDX15).clip(lower=0) + 1e-9
    sh = sh / sh.groupby(day_of).transform("sum").values
    return sh * e_day.reindex(day_of).fillna(0).values / 0.25


def build_strands(plant: pd.DataFrame, monthly: pd.DataFrame) -> pd.DataFrame:
    st = pd.DataFrame(index=IDX15)
    st["q_west_kw"] = plant.q_west_meas_kw
    st["q_sued_kw"] = plant.q_sued_meas_kw
    st["src_west"] = np.where(st.q_west_kw.notna(), "gemessen", "fehlt")
    st["src_sued"] = np.where(st.q_sued_kw.notna(), "gemessen", "fehlt")

    # Pellets (keine Trenddaten): Monatsenergie Zähler 'Pelletkessel 1' als Konstantleistung
    pel_m = monthly[[c for c in monthly.columns if c.endswith("|Pelletkessel 1")][0]]
    pel = pd.Series(np.nan, index=IDX15)
    for m, e in pel_m.items():
        sl = (IDX15.tz_convert(TZ).tz_localize(None).to_period("M") == m.to_period("M"))
        if sl.any() and pd.notna(e):
            pel[sl] = e * 1000 / (pd.Period(m, "M").days_in_month * 24)
    # Okt./Nov. 2026 nicht abgelesen -> Vorjahresmonate
    for m_new, m_old in [("2026-10", "2025-10"), ("2026-11", "2025-11")]:
        sl = IDX15.tz_convert(TZ).tz_localize(None).to_period("M") == pd.Period(m_new)
        e = pel_m.get(pd.Timestamp(m_old + "-01"), np.nan)
        pel[sl] = e * 1000 / (pd.Period(m_old).days_in_month * 24)
    plant["q_pellet_est_kw"] = pel

    gen = plant[["q_bhkw1_kw", "q_bhkw2_kw", "q_kessel1_kw", "q_kessel2_kw", "q_kessel3_kw"]].sum(axis=1, min_count=1) + pel
    d_tes = plant.t_tes_mean_c.diff() * TES_KWH_PER_K / 0.25
    plant["q_netz_bilanz_kw"] = gen - d_tes            # Erzeugung minus Speicherladung = Netzlast
    resid = plant.q_netz_bilanz_kw - st.q_west_kw - st.q_sued_kw   # = Ost + Nord (+ Messfehler)
    nord_meas = plant.q_nord_meas_kw
    local = IDX15.tz_convert(TZ).tz_localize(None)
    day_index = pd.DatetimeIndex(local.normalize())

    def daily(s):
        return pd.Series(s.values, index=day_index).groupby(level=0).sum() * 0.25 / 1000

    # Tagesform: West+Süd normiert
    shape = (st.q_west_kw + st.q_sued_kw).fillna(0) + 1.0

    # Monatsziele aus Zählern (Ost, Custodial)
    ost_m = monthly[[c for c in monthly.columns if c.endswith("|Oststrang")][0]]
    cus_m = monthly[[c for c in monthly.columns if c.endswith("|Custodial")][0]]
    west_m = monthly[[c for c in monthly.columns if c.endswith("|Weststrang")][0]]
    west_win = pd.Series(st.q_west_kw.fillna(0).values, index=local)
    fb = {pd.Timestamp("2026-10-01"): pd.Timestamp("2025-10-01"), pd.Timestamp("2026-11-01"): pd.Timestamp("2025-11-01")}
    t_ost = month_targets(ost_m, west_win, west_m, fb)
    t_cus = month_targets(cus_m, west_win, west_m, fb)
    # Ost Okt.–12.Nov 2026: Zählerstand Trend Strang OST am 25.11.2026 = 7860.9 MWh
    # (Excel 30.09.2026 = 7632.9) -> 228 MWh für 01.10.–25.11.; Anteil bis 12.11. über Residuum
    t_ost[pd.Timestamp("2026-10-01")] = 228.0 * 31 / 56
    t_ost[pd.Timestamp("2026-11-01")] = 228.0 * 12 / 56

    # Nord gemessen? -> Ost = Residuum - Nord ; sonst Ost+Nord gemeinsam, Aufteilung nach Monatsverhältnis
    has_n = nord_meas.notna()
    raw_on = daily(resid.where(~has_n).fillna(0))
    raw_o = daily((resid - nord_meas).where(has_n).fillna(0))
    tgt_on, tgt_o = {}, {}
    ratio = {}
    for m in t_ost.index:
        mm = m
        days_m = (raw_on.index >= mm) & (raw_on.index < mm + pd.offsets.MonthBegin(1))
        # Anteil des Monats ohne Nord-Messung (über Tage)
        nd = pd.Series(has_n.values, index=day_index).groupby(level=0).mean()
        f_un = 1 - nd[days_m].mean() if days_m.any() else 1
        tgt_on[m] = (t_ost[m] + t_cus[m]) * f_un
        tgt_o[m] = t_ost[m] * (1 - f_un)
        ratio[m] = t_cus[m] / (t_ost[m] + t_cus[m]) if (t_ost[m] + t_cus[m]) > 0 else 0.5
    on = distribute(raw_on, pd.Series(tgt_on), shape)
    o_only = distribute(raw_o, pd.Series(tgt_o), shape)
    r15 = pd.Series([ratio[pd.Timestamp(t.year, t.month, 1)] for t in local], index=IDX15)
    st["q_nord_kw"] = np.where(has_n, nord_meas, on * r15)
    st["q_ost_kw"] = np.where(has_n, o_only, on * (1 - r15))
    st["src_nord"] = np.where(has_n, "gemessen", "rekonstruiert")
    st["src_ost"] = "rekonstruiert"
    st["q_total_kw"] = st[["q_west_kw", "q_sued_kw", "q_nord_kw", "q_ost_kw"]].sum(axis=1)
    for tag in ("west", "sued", "nord"):
        st[f"t_vl_{tag}_c"] = plant[f"t_vl_{tag}_c"]
        st[f"t_rl_{tag}_c"] = plant[f"t_rl_{tag}_c"]
    return st


# --------------------------------------------------------------------------- extern
def build_external(price_json: Path, co2_json: Path, weather_csv: Path,
                   ttf_csv: Path | None = None) -> pd.DataFrame:
    ex = pd.DataFrame(index=IDX15)
    for path, key, col in [(price_json, "price", "price_da_eur_mwh"), (co2_json, "co2eq", "co2_grid_g_kwh")]:
        j = json.loads(Path(path).read_text())
        s = pd.Series(j[key], index=pd.to_datetime(j["unix_seconds"], unit="s", utc=True))
        ex[col] = s.reindex(IDX15).interpolate(limit=8)
    w = pd.read_csv(weather_csv, parse_dates=["time_utc"]).set_index("time_utc")
    w.index = pd.DatetimeIndex(w.index).tz_convert("UTC") if w.index.tz else pd.DatetimeIndex(w.index).tz_localize("UTC")
    ex["t_out_dwd_c"] = w["temperature_c"].reindex(w.index.union(IDX15)).interpolate("time").reindex(IDX15)
    if ttf_csv is not None and Path(ttf_csv).exists():
        # Gas-Index (Proxy für THE-Spot): Tageswert gilt für den ganzen Ortszeit-Tag,
        # Wochenenden/Feiertage mit letztem Handelstag aufgefüllt
        t = pd.read_csv(ttf_csv, parse_dates=["date"]).set_index("date")["ttf_front_month_eur_mwh"]
        days = pd.Series(LOCAL.normalize(), index=IDX15)
        full = t.reindex(pd.date_range(t.index.min(), t.index.max(), freq="D")).ffill()
        ex["gas_index_eur_mwh"] = days.map(full).values
    return ex


# --------------------------------------------------------------------------- Stationen
STATION_TREND = {   # Datei -> (Leistungsspalte, Energiezählerspalte); None = unbrauchbar
    "trendexport Continental.csv": ("Zähler 001 Leistung aktuell", "Zähler 001 Verbrauch gesamt"),
    "trendexport Fabrino.csv": ("Wärmemengenzähler Leistung", "Wärmemengenzähler Energie"),
    "trendexport Fakt Dienstleistungszentrum.csv": ("WMZ Leistung aktuell in kW", "WMZ Verbrauch gesamt in MWh"),
    "trendexport GT Hub.csv": ("Zähler 001 Leistung aktuell#1", "Zähler 001 Verbrauch gesamt"),
    "trendexport Josef Hebel.csv": ("Wärmemengenzähler Leistung aktuell", "Wärmemengenzähler Verbrauch gesamt"),
    "trendexport Mdynamix.csv": ("Wärmemengenzähler Leistung aktuell", "Wärmemengenzähler Verbrauch gesamt"),
    "trendexport Berger Hotel.csv": ("Zähler 001 Leistung aktuell#1", None),
    "trendexport VR-Bank Haus1.csv": ("Zähler 001 Leistung aktuell#1", "Zähler 001 Verbrauch gesamt"),
    "trendexport VR-Bank Haus2.csv": ("Zähler 001 Leistung aktuell#1", "Zähler 001 Verbrauch gesamt"),
    "trendexport VR-Bank Haus3.csv": ("Zähler 001 Leistung aktuell#1", "Zähler 001 Verbrauch gesamt"),
    # unbrauchbar: Shelter23 (Leistung ~0), Feneberg (Ausreißer/Zähler defekt), NEUN (nur Nullen),
    # conzero (86 % fehlend), Fakt Prüfzentrum (Zähler defekt)
}


def loss_model(strands: pd.DataFrame, ua_w_k: dict, t_soil_c: float = 10.0) -> pd.DataFrame:
    """Netzverluste je Strang [kW] = UA/2 * (T_VL + T_RL - 2 T_Erde).

    ua_w_k: Summe UA [W/K] je Strang aus dem Feinnetz (beide Rohre).
    Fehlen Strangtemperaturen (Ost; Nord vor 27.04.2026), wird das Mittel der gemessenen
    Stränge verwendet.
    """
    tv = strands[[f"t_vl_{s}_c" for s in ("west", "sued", "nord")]]
    tr = strands[[f"t_rl_{s}_c" for s in ("west", "sued", "nord")]]
    tv_m, tr_m = tv.mean(axis=1), tr.mean(axis=1)
    out = pd.DataFrame(index=strands.index)
    for s, ua in ua_w_k.items():
        v = strands.get(f"t_vl_{s}_c", tv_m).fillna(tv_m)
        r = strands.get(f"t_rl_{s}_c", tr_m).fillna(tr_m)
        out[f"q_loss_model_{s}_kw"] = (ua / 2 * (v + r - 2 * t_soil_c) / 1000).interpolate(limit_direction="both")
    return out


def build_stations(raw_dir: Path, stations: pd.DataFrame, meters: pd.DataFrame, monthly: pd.DataFrame,
                   strands: pd.DataFrame, station_strand: dict,
                   losses: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    local = IDX15.tz_convert(TZ).tz_localize(None)
    loads = pd.DataFrame(index=IDX15)
    info = []
    # 1) gemessene Stationen
    for _, s in stations.iterrows():
        f = s.trend_file if isinstance(s.trend_file, str) else ""
        fn = Path(f).name
        if fn in STATION_TREND:
            df = load_trend(raw_dir / "Trenddaten AEM" / f)
            key = STATION_TREND[fn][0]
            p = df[key] if key in df.columns else find(df, key)
            p = p.where((p >= 0) & (p < 2000)).reindex(IDX15).interpolate(limit=8)
            loads[s.station_id] = p
            info.append(dict(station_id=s.station_id, load_source="gemessen (Trend)", e_mwh=p.sum() * 0.25 / 1000))
    # 2) Excel-Zähler je Station (Monatsenergie)
    west_m = monthly[[c for c in monthly.columns if c.endswith("|Weststrang")][0]]
    ref = pd.Series(strands.q_west_kw.fillna(0).values, index=local)
    fb = {pd.Timestamp("2026-10-01"): pd.Timestamp("2025-10-01"), pd.Timestamp("2026-11-01"): pd.Timestamp("2025-11-01")}
    meter_targets = {}
    for _, m in meters.iterrows():
        col = excel_col(monthly, str(m.excel_id))
        if col is None or col.dropna().abs().sum() == 0:
            continue
        meter_targets[m.excel_id] = month_targets(col.fillna(0), ref, west_m, fb)
    # Form je Strang: Mittel der gemessenen Stationen (normiert) bzw. Stranglast
    shapes = {}
    for strand in ("west", "sued", "ost", "nord"):
        ids = [i for i in loads.columns if station_strand.get(i) == strand]
        if ids:
            norm = loads[ids].div(loads[ids].resample("D").transform("mean").replace(0, np.nan)).mean(axis=1)
            shapes[strand] = norm.fillna(1.0) * strands[f"q_{strand}_kw"].fillna(0).resample("D").transform("mean")
        else:
            shapes[strand] = strands[f"q_{strand}_kw"].fillna(0)
        shapes[strand] = shapes[strand].clip(lower=0) + 1e-3
    day_index = pd.DatetimeIndex(local.normalize())

    def daily(s):
        return pd.Series(s.values, index=day_index).groupby(level=0).sum()

    measured = set(loads.columns)
    for sid, grp in meters[meters.station_id.fillna("") != ""].groupby("station_id"):
        if sid in measured:
            continue
        strand = station_strand[sid]
        parts = [meter_targets[e] for e in grp.excel_id if e in meter_targets]
        tot = pd.concat(parts, axis=1).sum(axis=1, min_count=1) if parts else None
        if tot is not None:
            loads[sid] = distribute(daily(shapes[strand]), tot, shapes[strand])
            info.append(dict(station_id=sid, load_source="Excel-Monatswerte x Strangprofil",
                             e_mwh=loads[sid].sum() * 0.25 / 1000))
    balance_factor = {}
    # 3) nicht zugeordnete Zähler: gleichmäßig auf Stationen ohne eigene Daten im selben Strang
    un = meters[meters.station_id.fillna("") == ""]
    for strand in ("west", "sued", "ost", "nord"):
        excel_strand = {"west": ["West", "Nord", "STOV"], "ost": ["Ost"], "nord": ["Custodial", "Custodial (Nord)", "von 10"], "sued": ["Süd"]}[strand]
        ids = [e for e in un.excel_id if e in meter_targets and
               any(c.split("|")[0] == e and c.split("|")[2] in excel_strand for c in monthly.columns)]
        targets = [st_id for st_id, s2 in station_strand.items() if s2 == strand and st_id not in loads.columns]
        if not ids or not targets:
            continue
        tot = pd.concat([meter_targets[e] for e in ids], axis=1).sum(axis=1, min_count=1)
        full = distribute(daily(shapes[strand]), tot, shapes[strand])
        # Bilanzausgleich: nicht zugeordnete Zähler höchstens so weit ansetzen, dass
        # Strangabgang = Stationen + berechnete Netzverluste (Faktor <= 1)
        f = 1.0
        if losses is not None:
            ids_known = [i for i in loads.columns if station_strand.get(i) == strand]
            e_strand = strands[f"q_{strand}_kw"].sum()
            e_known = loads[ids_known].sum().sum() if ids_known else 0.0
            e_loss = losses[f"q_loss_model_{strand}_kw"].sum()
            f = float(np.clip((e_strand - e_known - e_loss) / max(full.sum(), 1e-9), 0.0, 1.0))
        balance_factor[strand] = round(f, 3)
        prof = full * f / len(targets)
        for sid in targets:
            loads[sid] = prof
            info.append(dict(station_id=sid, load_source=f"verteilt: nicht zugeordnete Zähler {ids} x Bilanzfaktor {f:.2f}",
                             e_mwh=prof.sum() * 0.25 / 1000))
    # 4) Stationen ganz ohne Daten -> 0
    for sid in station_strand:
        if sid not in loads.columns:
            loads[sid] = 0.0
            info.append(dict(station_id=sid, load_source="keine Daten (0)", e_mwh=0.0))
    # 5) Rest je Strang = Strangabgang - Summe Stationen (Netzverluste + Messfehler)
    for strand in ("west", "sued", "ost", "nord"):
        ids = [i for i in loads.columns if station_strand.get(i) == strand]
        loads[f"rest_{strand}"] = strands[f"q_{strand}_kw"] - loads[ids].sum(axis=1)
    info = pd.DataFrame(info)
    info.loc[(info.e_mwh < 0.05) & info.load_source.str.startswith("Excel"), "load_source"] = "Excel: keine plausiblen Werte im Zeitraum (0)"
    return loads, info, balance_factor


def to_csv(df: pd.DataFrame, path: Path, freq: str | None = None):
    out = df.copy()
    if freq:
        num = out.select_dtypes("number").resample(freq).mean()
        oth = out.select_dtypes(exclude="number").resample(freq).first()
        out = pd.concat([num, oth], axis=1)
    out.insert(0, "time_local", out.index.tz_convert(TZ).strftime("%Y-%m-%d %H:%M%z"))
    out.index.name = "time_utc"
    out.round(3).to_csv(path)
