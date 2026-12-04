"""
Airport (AEM) – alle Daten und Configs neu erzeugen.

Aufruf (aus dem Repo-Root):
    python configs/Airport/tools/build_airport_configs.py

Liest:   configs/Airport/RAW/...                (Rohdaten AEM / e-con)
         configs/Airport/data/stations.csv       (Stationen aus GeoPDF – editierbar)
         configs/Airport/data/meter_mapping.csv  (Excel-Zähler -> Station – editierbar)
         configs/Airport/data/external/...       (Preise, CO2, DWD – siehe fetch_external())
Schreibt:
         configs/Airport/airport_network.yaml    (Feinnetz: Knoten, Leitungen, Stationen)
         configs/Airport/airport_strands.yaml    (Strangmodell: HZ + West/Ost/Süd/Nord)
         configs/Airport/data/*.csv              (Zeitreihen)

airport_plant.yaml wird NICHT erzeugt, sondern von Hand gepflegt.
"""
from __future__ import annotations

import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # configs/Airport
sys.path.insert(0, str(HERE))

from airport_network import build_network, pipe_table          # noqa: E402
from airport_timeseries import (LOCAL, TZ, build_external, build_plant, build_stations,  # noqa: E402
                                build_strands, loss_model, read_excel_meters, to_csv)

RAW = ROOT / "RAW"
DATA = ROOT / "data"
GPKG = RAW / "AEM - Airport" / "26-11-25_FW-Netz_AEM.gpkg"
XLSX = RAW / "AEM - Airport" / "Endkunden Verbräuche Airport 2025_2026.xlsx"
EXT = DATA / "external"
STRANDS = ("west", "ost", "sued", "nord")
STRAND_LABEL = {"west": "West", "ost": "Ost", "sued": "Süd", "nord": "Nord (Custodial)"}


def fetch_external():
    """Externe Daten neu laden (nur bei Bedarf aufrufen, braucht Internet).

    energy-charts.info (Fraunhofer ISE; Daten BNetzA/SMARD, CC BY 4.0) und Bright Sky (DWD).
    """
    import json
    import urllib.request
    EXT.mkdir(parents=True, exist_ok=True)
    s, e = "2025-11-12T22:00Z", "2026-11-13T00:00Z"
    for url, fn in [(f"https://api.energy-charts.info/price?bzn=DE-LU&start={s}&end={e}", "energycharts_price_DE-LU.json"),
                    (f"https://api.energy-charts.info/co2eq?country=de&start={s}&end={e}", "energycharts_co2eq_DE.json")]:
        urllib.request.urlretrieve(url, EXT / fn)
    frames = []
    t = pd.Timestamp("2025-11-12")
    while t < pd.Timestamp("2026-11-14"):
        t2 = min(t + pd.Timedelta(days=30), pd.Timestamp("2026-11-14"))
        url = (f"https://api.brightsky.dev/weather?dwd_station_id=03244&date={t.date()}"
               f"&last_date={t2.date()}&tz=UTC")
        frames.append(pd.DataFrame(json.load(urllib.request.urlopen(url))["weather"]))
        t = t2
    # Gas-Index-Proxy: TTF-Frontmonat (Yahoo Finance, inoffiziell; im neuen Repo durch THE ersetzen)
    p1, p2 = int(pd.Timestamp("2025-11-01").timestamp()), int(pd.Timestamp("2026-11-20").timestamp())
    j = json.load(urllib.request.urlopen(urllib.request.Request(
        f"https://query1.finance.yahoo.com/v8/finance/chart/TTF=F?period1={p1}&period2={p2}&interval=1d",
        headers={"User-Agent": "Mozilla/5.0"})))["chart"]["result"][0]
    ttf = pd.Series(j["indicators"]["quote"][0]["close"],
                    index=pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("Europe/Berlin").date).dropna()
    ttf = ttf.groupby(level=0).last()
    pd.DataFrame({"date": pd.to_datetime(ttf.index), "ttf_front_month_eur_mwh": ttf.values.round(3)}).to_csv(
        EXT / "ttf_front_month_daily_yahoo.csv", index=False)
    w = pd.concat(frames).drop_duplicates("timestamp")
    w["time_utc"] = pd.to_datetime(w.timestamp, utc=True)
    w = w.rename(columns={"temperature": "temperature_c", "solar": "solar_kwh_m2", "wind_speed": "wind_speed_kmh",
                          "relative_humidity": "rel_humidity_pct", "cloud_cover": "cloud_cover_pct"})
    w.set_index("time_utc")[["temperature_c", "solar_kwh_m2", "wind_speed_kmh", "rel_humidity_pct",
                             "cloud_cover_pct", "source_id"]].to_csv(EXT / "dwd_03244_memmingen_hourly.csv")


def flow(d: dict) -> str:
    """Ein Dict als einzeilige YAML-Flow-Mapping (kompakt für lange Listen)."""
    clean = {}
    for k, v in d.items():
        if isinstance(v, (np.integer,)):
            v = int(v)
        elif isinstance(v, (np.floating,)):
            v = None if np.isnan(v) else float(v)
        elif isinstance(v, float) and np.isnan(v):
            v = None
        clean[k] = v
    return yaml.safe_dump(clean, default_flow_style=True, allow_unicode=True, width=10_000, sort_keys=False).strip()


def main():
    # ------------------------------------------------------------------ Netz
    G, st, _ = build_network(GPKG, DATA / "stations.csv")
    P = pipe_table(G)
    station_strand = dict(zip(st.station_id, st.strand_graph))

    # ------------------------------------------------------------------ Zeitreihen
    plant = build_plant(RAW)
    monthly = read_excel_meters(XLSX)
    strands = build_strands(plant, monthly)
    ext = build_external(EXT / "energycharts_price_DE-LU.json", EXT / "energycharts_co2eq_DE.json",
                         EXT / "dwd_03244_memmingen_hourly.csv", EXT / "ttf_front_month_daily_yahoo.csv")
    ua = P.groupby("strand").ua_w_k.sum().to_dict()
    losses = loss_model(strands, ua)
    stations = pd.read_csv(DATA / "stations.csv")
    meters = pd.read_csv(DATA / "meter_mapping.csv", dtype=str).fillna("")
    loads, info, balance = build_stations(RAW, stations[~stations.is_plant_outlet], meters, monthly,
                                          strands, station_strand, losses)
    strands = pd.concat([strands, losses], axis=1)

    to_csv(plant, DATA / "airport_plant_15min.csv")
    to_csv(strands, DATA / "airport_strands_15min.csv")
    to_csv(ext, DATA / "airport_external_15min.csv")
    st_cols = sorted([c for c in loads.columns if not c.startswith("rest_")]) + [f"rest_{s}" for s in STRANDS]
    to_csv(loads[st_cols], DATA / "airport_stations_1h.csv", freq="1h")
    hourly = pd.concat([plant, strands.drop(columns=[c for c in strands.columns if c in plant.columns]), ext], axis=1)
    to_csv(hourly, DATA / "airport_timeseries_1h.csv", freq="1h")

    # ------------------------------------------------------------------ Kennzahlen je Strang
    T = nx.Graph()
    for r in P.itertuples():
        T.add_edge(r.from_node, r.to_node, length=r.length_m)
    dist = nx.single_source_dijkstra_path_length(T, "HZ", weight="length")
    h = strands.resample("1h").mean(numeric_only=True)
    stats = {}
    for s in STRANDS:
        q = strands[f"q_{s}_kw"]
        ps = P[P.strand == s]
        flow_col = f"m3h_{s}"
        vol = float(ps.water_volume_m3.sum())
        mean_flow = float(plant[flow_col].mean()) if flow_col in plant and plant[flow_col].notna().any() else None
        ids = [i for i, v in station_strand.items() if v == s]
        stats[s] = dict(
            energy_mwh=round(float(q.sum() * 0.25 / 1000), 1),
            mean_kw=round(float(q.mean()), 1),
            peak_kw_15min=round(float(q.max()), 1),
            peak_kw_1h=round(float(h[f"q_{s}_kw"].max()), 1),
            trench_length_m=round(float(ps.length_m.sum()), 1),
            length_twin_pipe_m=round(float(ps[ps.pipe_type == "DR"].length_m.sum()), 1),
            length_single_pipe_pair_m=round(float(ps[ps.pipe_type == "ER"].length_m.sum()), 1),
            ua_w_k=round(float(ps.ua_w_k.sum()), 1),
            water_volume_m3=round(vol, 1),
            max_path_length_m=round(max(dist[n] for n in dist if n != "HZ" and G.nodes[n]["strand"] == s), 0),
            mean_flow_m3h=None if mean_flow is None else round(mean_flow, 1),
            residence_time_mean_h=None if not mean_flow else round(vol / 2 / mean_flow, 2),
            loss_model_mwh=round(float(losses[f"q_loss_model_{s}_kw"].sum() * 0.25 / 1000), 1),
            rest_measured_mwh=round(float(loads[f"rest_{s}"].sum() * 0.25 / 1000), 1),
            stations_mwh=round(float(loads[ids].sum().sum() * 0.25 / 1000), 1),
            n_stations=len(ids),
            station_ids=sorted(ids),
        )

    # ------------------------------------------------------------------ airport_network.yaml
    info_i = info.set_index("station_id")
    hl = loads.resample("1h").mean()
    mm = meters.groupby("station_id")
    lines = [
        "# =============================================================================",
        "# AIRPORT (AEM, Memmingerberg) – FEINNETZ  (automatisch erzeugt, nicht von Hand ändern)",
        "# =============================================================================",
        "# Erzeugt mit: configs/Airport/tools/build_airport_configs.py",
        "# Quelle Topologie: e-con GIS (26-11-25_FW-Netz_AEM.gpkg), Stationen: GeoPDFs Bestandskunden",
        "# Änderungen an Stationen/Zählerzuordnung -> data/stations.csv, data/meter_mapping.csv, dann neu erzeugen.",
        "#",
        "# Netz = Baum (keine Maschen), Wurzel = Heizzentrale 'HZ'. Leitungsrichtung from -> to = vom",
        "# Erzeuger weg (Vorlauf). Je Leitung ist das Rohrpaar (VL+RL) gemeint.",
        "# Wärmeverlust einer Leitung:  Q_loss = u_per_pipe * L * [(T_VL - T_E) + (T_RL - T_E)]",
        "#                              = ua_w_k/2 * (T_VL + T_RL - 2 T_E)",
        "# =============================================================================",
        "",
    ]
    meta = {
        "meta": {
            "name": "Airport AEM – Feinnetz",
            "level": "feinnetz",
            "plant_config": "airport_plant.yaml",
            "strand_config": "airport_strands.yaml",
            "crs": "EPSG:25832",
            "timezone_data": "UTC (Spalte time_local = Europe/Berlin)",
            "period_local": ["2025-11-13 00:00", "2026-11-12 23:45"],
            "n_nodes": G.number_of_nodes(),
            "n_pipes": len(P),
            "n_stations": len(st),
            "trench_length_m": round(float(P.length_m.sum()), 1),
        },
        "assumptions": {
            "soil_temperature_c": 10.0,
            "lambda_insulation_w_mk": 0.027,
            "lambda_soil_w_mk": 1.5,
            "cover_depth_m": 0.8,
            "u_value_method": "EN 13941 / Wallentén aus Mantelrohr-Ø (GIS) und Stahlrohr-Ø (DN); "
                              "Einzelrohr-Paar inkl. Wechselwirkung, Doppelrohr symmetrischer Anteil",
            "dn_gaps": "fehlende DN: 1) aus parallelem Rücklauf, 2) vom vorgelagerten Rohr, "
                       "Hausanschluss max. DN32 (Spalte dn_source)",
            "gis_gaps_closed": "Gebäude 31a/32A/Simulator (15,5 m) und Kolbhalle/Alte Turnhalle (5,6 m) "
                               "an Strang West angebunden",
            "ost_nord_split": "Ost und Nord teilen im GIS die ersten ~7 m; als getrennte Abgänge modelliert",
            "plant_location_xy": [591490.0, 5315735.8],
        },
        "timeseries": {
            "station_loads": {"file": "data/airport_stations_1h.csv", "unit": "kW", "resolution": "1h",
                              "columns": "je Station die station id; rest_<strang> = Strangabgang - Summe Stationen"},
            "strand_loads": {"file": "data/airport_strands_15min.csv", "unit": "kW", "resolution": "15min"},
        },
    }
    lines.append(yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=120))
    lines.append("nodes:")
    for n, d in sorted(G.nodes(data=True), key=lambda x: (x[0] != "HZ", x[0])):
        lines.append("  - " + flow(dict(id=n, type="plant" if n == "HZ" else ("station" if d.get("stations") else "junction"),
                                         strand=None if n == "HZ" else d["strand"],
                                         x=round(float(d["xy"][0]), 2), y=round(float(d["xy"][1]), 2),
                                         stations=d.get("stations", []))))
    lines.append("")
    lines.append("pipes:")
    for r in P.itertuples():
        lines.append("  - " + flow(dict(id=r.pipe_id, **{"from": r.from_node}, to=r.to_node, strand=r.strand,
                                         length_m=r.length_m, dn=r.dn, pipe_type=r.pipe_type, function=r.function,
                                         casing_mm=r.casing_mm, inner_diameter_mm=r.inner_diameter_mm,
                                         u_per_pipe_w_mk=r.u_per_pipe_w_mk, ua_w_k=r.ua_w_k,
                                         water_volume_m3=r.water_volume_m3, year=r.year, dn_source=r.dn_source,
                                         gis_fid=list(r.gis_fid), note=r.note)))
    lines.append("")
    lines.append("stations:")
    for r in st.sort_values(["strand_graph", "station_id"]).itertuples():
        mtr = mm.get_group(r.station_id) if r.station_id in mm.groups else None
        lines.append("  - " + flow(dict(
            id=r.station_id, name=r.station_name, strand=r.strand_graph, node=r.node,
            meters=[] if mtr is None else list(mtr.excel_id),
            mapping=None if mtr is None else ",".join(sorted(set(mtr.confidence))),
            load_column=r.station_id,
            load_source=info_i.load_source.get(r.station_id),
            energy_mwh=round(float(info_i.e_mwh.get(r.station_id, 0.0)), 1),
            peak_kw_1h=round(float(hl[r.station_id].max()), 1),
            trend_file=r.trend_file if isinstance(r.trend_file, str) else None,
            snap_dist_m=r.snap_dist_m)))
    lines.append("")
    unassigned = meters[meters.station_id == ""]
    lines.append("# Excel-Zähler ohne eindeutige Station: Energie wird gleichmäßig auf Stationen ohne eigene Daten")
    lines.append("# desselben Strangs verteilt, höchstens so viel, dass Strangabgang = Stationen + Netzverluste.")
    lines.append(yaml.safe_dump({"unassigned_meters": {
        "meters": list(unassigned.excel_id),
        "balance_factor": balance,
        "note": "Ost-Faktor < 1: Excel-Zähler mit Strang 'Ost' liefern mehr Energie als der Ost-Strangzähler "
                "abgibt – vermutlich hängen einzelne Gebäude an anderen Strängen (mit AEM klären)."},
        "balance_check_mwh": {s: {k: stats[s][k] for k in ("energy_mwh", "stations_mwh", "rest_measured_mwh",
                                                            "loss_model_mwh")} for s in STRANDS}},
        allow_unicode=True, sort_keys=False, width=120))
    (ROOT / "airport_network.yaml").write_text("\n".join(lines), encoding="utf-8")

    # ------------------------------------------------------------------ airport_strands.yaml
    meter_tag = {"west": "03.WMZ.430", "sued": "03.WMZ.420", "nord": "03.WMZ.451", "ost": "03.WMZ.440"}
    src = {"west": "gemessen (Strangzähler 15 min)", "sued": "gemessen (Strangzähler 15 min)",
           "nord": "gemessen ab 27.04.2026, davor rekonstruiert",
           "ost": "rekonstruiert (Trend nur 25.11.2026 vorhanden)"}
    econ = {"west": {"stations": 23, "connected_load_kw_2022": 4904, "heat_2022_mwh": 3819, "out_2025_mwh": 5196},
            "ost": {"stations": 27, "connected_load_kw_2022": 3151, "heat_2022_mwh": 2929, "out_2025_mwh": 2109,
                    "note": "e-con-Werte vor Abtrennung Nord/Custodial (09/2025)"},
            "sued": {"stations": 9, "connected_load_kw_2022": 860, "heat_2022_mwh": 421, "out_2025_mwh": 1921},
            "nord": {"stations": None, "connected_load_kw_2022": None, "heat_2022_mwh": None, "out_2025_mwh": 416,
                     "note": "Inbetriebnahme 09/2025"}}
    doc = {
        "meta": {
            "name": "Airport AEM – Strangmodell",
            "level": "straenge",
            "plant_config": "airport_plant.yaml",
            "network_config": "airport_network.yaml",
            "period_local": ["2025-11-13 00:00", "2026-11-12 23:45"],
            "description": "Heizzentrale (HZ) mit vier Abgängen; jeder Strang = ein Verbraucherknoten mit "
                           "Transportverhalten (Wasserinhalt, Verweilzeit) und Verlustmodell (UA aus Feinnetz).",
        },
        "timeseries": {
            "file_15min": "data/airport_strands_15min.csv",
            "file_1h": "data/airport_timeseries_1h.csv",
            "index": "time_utc (Intervallbeginn); time_local = Europe/Berlin",
            "unit_power": "kW",
            "unit_temperature": "°C",
        },
        "plant_node": "HZ",
        "total": {
            "column": "q_total_kw",
            "energy_mwh": round(float(strands.q_total_kw.sum() * 0.25 / 1000), 1),
            "peak_kw_1h": round(float(h.q_total_kw.max()), 1),
            "check_plant_balance_mwh": round(float(plant.q_netz_bilanz_kw.sum() * 0.25 / 1000), 1),
            "note": "check_plant_balance = Erzeugung (inkl. geschätzter Pellets) minus Speicherladung",
        },
        "strands": {},
        "loss_model": {
            "formula": "q_loss = ua_w_k/2 * (T_VL + T_RL - 2*T_E) / 1000  [kW]",
            "soil_temperature_c": 10.0,
            "columns": {s: f"q_loss_model_{s}_kw" for s in STRANDS},
            "note": "rest_measured enthält zusätzlich nicht erfasste Verbraucher und Messfehler (Süd: 4 Stationen ohne Daten)",
        },
    }
    for s in STRANDS:
        doc["strands"][s] = {
            "label": STRAND_LABEL[s],
            "outlet_meter": meter_tag[s],
            "load": {"column": f"q_{s}_kw", "source_flag_column": f"src_{s}", "source": src[s]},
            "temperatures": ({"t_supply": f"t_vl_{s}_c", "t_return": f"t_rl_{s}_c"} if s != "ost"
                             else {"t_supply": None, "t_return": None, "note": "nicht gemessen"}),
            "flow_m3h_column": f"m3h_{s}" if s != "ost" else None,
            "network": {k: stats[s][k] for k in ("trench_length_m", "length_twin_pipe_m", "length_single_pipe_pair_m",
                                                  "ua_w_k", "water_volume_m3", "max_path_length_m",
                                                  "mean_flow_m3h", "residence_time_mean_h")},
            "statistics": {k: stats[s][k] for k in ("energy_mwh", "mean_kw", "peak_kw_15min", "peak_kw_1h",
                                                     "stations_mwh", "rest_measured_mwh", "loss_model_mwh")},
            "stations": {"n": stats[s]["n_stations"], "ids": stats[s]["station_ids"]},
            "econ_study_info": econ[s],
        }
    header = ("# =============================================================================\n"
              "# AIRPORT (AEM, Memmingerberg) – STRANGMODELL  (automatisch erzeugt)\n"
              "# =============================================================================\n"
              "# Erzeugt mit: configs/Airport/tools/build_airport_configs.py\n"
              "# Netzkennwerte (Länge, UA, Wasserinhalt) aus dem Feinnetz aggregiert.\n"
              "# residence_time_mean_h = halber Wasserinhalt (nur Vorlauf) / mittlerer Volumenstrom.\n"
              "# =============================================================================\n\n")
    (ROOT / "airport_strands.yaml").write_text(header + yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=120),
                                              encoding="utf-8")
    print("fertig:", {s: stats[s]["energy_mwh"] for s in STRANDS}, "Bilanzfaktoren:", balance)


if __name__ == "__main__":
    main()
