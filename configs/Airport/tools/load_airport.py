"""
Airport (AEM) – schlanker Loader für Prognose- und MILP-Modelle.

Nur pandas + pyyaml nötig. Keine Abhängigkeit zu CALION. Zum Kopieren ins neue Repo gedacht.

Beispiele
---------
>>> from load_airport import AirportData
>>> d = AirportData("configs/Airport")              # Pfad zum Ordner mit den YAMLs
>>> cfg = d.config()                                 # dict: plant, economics, strands, network
>>> ts = d.timeseries("15min")                       # Anlage + Stränge + extern, UTC-Index
>>> X, y = d.forecast_frame(target="q_total_kw", resolution="1h")
>>> units = d.milp_units()                           # Erzeugerparameter als Tabelle
>>> nodes, pipes, stations = d.network_tables()
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml


class AirportData:
    def __init__(self, root: str | Path):
        self.root = Path(root)

    # ------------------------------------------------------------------ Configs
    def _yaml(self, name: str) -> dict:
        return yaml.safe_load((self.root / name).read_text(encoding="utf-8"))

    def config(self) -> dict:
        return {
            "plant": self._yaml("airport_plant.yaml"),
            "economics": self._yaml("airport_economics.yaml"),
            "strands": self._yaml("airport_strands.yaml"),
            "network": self._yaml("airport_network.yaml"),
            "splits": self._yaml("splits.yaml"),
        }

    # ------------------------------------------------------------------ Zeitreihen
    def _csv(self, name: str) -> pd.DataFrame:
        df = pd.read_csv(self.root / "data" / name, index_col="time_utc", parse_dates=["time_utc"])
        return df.drop(columns=["time_local"], errors="ignore")

    def timeseries(self, resolution: str = "15min") -> pd.DataFrame:
        """Anlage, Stränge und externe Daten in einem DataFrame (Index UTC)."""
        if resolution == "1h":
            return self._csv("airport_timeseries_1h.csv")
        plant = self._csv("airport_plant_15min.csv")
        strands = self._csv("airport_strands_15min.csv")
        ext = self._csv("airport_external_15min.csv")
        strands = strands.drop(columns=[c for c in strands.columns if c in plant.columns])
        return pd.concat([plant, strands, ext], axis=1)

    def station_loads(self) -> pd.DataFrame:
        """Wärmelast je Übergabestation [kW], stündlich (Spalten = Stations-IDs, rest_<strang>)."""
        return self._csv("airport_stations_1h.csv")

    # ------------------------------------------------------------------ Kalender
    def calendar(self, index: pd.DatetimeIndex) -> pd.DataFrame:
        loc = index.tz_convert("Europe/Berlin")
        hol = pd.read_csv(self.root / "data" / "external" / "holidays_BY.csv")
        hol = hol[hol.scope == "Bayern"]
        hol_dates = set(pd.to_datetime(hol.date).dt.date)
        cal = pd.DataFrame(index=index)
        cal["hour"] = loc.hour + loc.minute / 60
        cal["weekday"] = loc.weekday
        cal["is_weekend"] = (loc.weekday >= 5).astype(int)
        cal["is_holiday"] = pd.Series(loc.date, index=index).isin(hol_dates).astype(int)
        cal["is_workday"] = ((cal.is_weekend == 0) & (cal.is_holiday == 0)).astype(int)
        cal["doy"] = loc.dayofyear
        return cal

    # ------------------------------------------------------------------ Prognose
    def forecast_frame(self, target: str = "q_total_kw", resolution: str = "1h",
                       exog: tuple = ("t_out_dwd_c", "price_da_eur_mwh")) -> tuple[pd.DataFrame, pd.Series]:
        """Zielgröße + exogene Merkmale (Wetter, Kalender). Lags baut das Prognosemodell selbst.

        target: z. B. q_total_kw, q_west_kw, q_sued_kw, q_nord_kw, q_ost_kw oder eine Stations-ID (HA_...)
        """
        if target.startswith("HA_") or target.startswith("rest_"):
            y = self.station_loads()[target]
            ts = self.timeseries("1h")
        else:
            ts = self.timeseries(resolution)
            y = ts[target]
        X = pd.concat([ts[list(exog)].reindex(y.index), self.calendar(y.index)], axis=1)
        return X, y

    def split(self, df: pd.DataFrame | pd.Series, part: str) -> pd.DataFrame | pd.Series:
        """Zeitlichen Teil (train / validation / test) laut splits.yaml ausschneiden."""
        s = self._yaml("splits.yaml")["holdout"][part]
        a = pd.Timestamp(s["start_local"], tz="Europe/Berlin").tz_convert("UTC")
        b = pd.Timestamp(s["end_local"], tz="Europe/Berlin").tz_convert("UTC")
        return df[(df.index >= a) & (df.index < b)]

    # ------------------------------------------------------------------ MILP
    def milp_units(self) -> pd.DataFrame:
        """Erzeuger als Tabelle mit Nennleistung, Wirkungsgraden, Brennstoff und Brennstoffkosten."""
        cfg = self.config()
        fuels = cfg["economics"]["fuels"]
        co2 = cfg["economics"]["co2"]
        rows = []
        for uid, u in cfg["plant"]["units"].items():
            fuel = u.get("fuel") or (u.get("fuels") or [None])[0]
            f = fuels.get(fuel, {}) if fuel else {}
            fixed_total = (f.get("fixed") or {}).get("total_eur_per_mwh")
            rows.append(dict(
                unit=uid, type=u["type"], fuel=fuel,
                q_th_nom_kw=u.get("q_th_nom_kw"), p_el_nom_kw=u.get("p_el_nom_kw"),
                eta_th=u.get("eta_th"), eta_el=u.get("eta_el"),
                q_th_min_kw=u.get("min_load_q_th_kw") or u.get("q_th_min_kw"),
                p_el_min_kw=u.get("min_load_p_el_kw"),
                fuel_price_model=f.get("price_model"),
                fuel_cost_fixed_eur_per_mwh=fixed_total,
                ef_g_per_kwh=co2["emission_factors_g_per_kwh"].get(fuel),
                signal_q_th=(u.get("signals") or {}).get("q_th") or (u.get("signals") or {}).get("q_net"),
            ))
        return pd.DataFrame(rows).set_index("unit")

    def fuel_price(self, fuel: str, index: pd.DatetimeIndex | None = None,
                   model: str | None = None) -> pd.Series | float:
        """Brennstoffpreis [€/MWh] nach airport_economics.yaml.

        model=None -> Einstellung aus der YAML (price_model); 'fixed' -> Zahl; 'indexed' -> Zeitreihe
        (Index-Spalte + Aufschläge) auf dem angegebenen Index.
        """
        f = self.config()["economics"]["fuels"][fuel]
        model = model or f.get("price_model", "fixed")
        if model == "fixed":
            return f["fixed"]["total_eur_per_mwh"]
        ts = self._csv("airport_external_15min.csv")
        series = ts[f["indexed"]["index_column"]] + f["adders_total_eur_per_mwh"]
        if index is not None:
            series = series.reindex(series.index.union(index)).ffill().reindex(index)
        return series

    def chp_revenue_bhkw2(self, index: pd.DatetimeIndex | None = None) -> pd.Series:
        """Erlös BHKW 2 [€/MWh_el] = max(Day-Ahead, anzulegender Wert) – ohne Jahresgrenze."""
        eco = self.config()["economics"]["electricity"]["chp_revenue"]["bhkw2"]
        da = self._csv("airport_external_15min.csv")["price_da_eur_mwh"]
        r = da.clip(lower=eco["anzulegender_wert_eur_per_mwh"])
        return r if index is None else r.reindex(index)

    def network_tables(self):
        """Feinnetz als drei DataFrames: Knoten, Leitungen, Stationen."""
        nw = self._yaml("airport_network.yaml")
        return (pd.DataFrame(nw["nodes"]).set_index("id"),
                pd.DataFrame(nw["pipes"]).set_index("id"),
                pd.DataFrame(nw["stations"]).set_index("id"))


if __name__ == "__main__":
    import sys
    d = AirportData(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
    print(d.milp_units())
    X, y = d.forecast_frame()
    print(X.tail(3)); print(y.describe())
