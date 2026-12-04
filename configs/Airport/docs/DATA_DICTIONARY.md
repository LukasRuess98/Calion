# Data Dictionary – Airport AEM

Automatisch erzeugt mit `tools/make_manifest.py`. Zeitstempel UTC (Intervallbeginn).

## data/airport_external_15min.csv

35040 Zeilen, Auflösung 15min.

| Spalte | Einheit | Bedeutung | Qualität | fehlend |
|---|---|---|---|---|
| `time_utc` | - | Zeitstempel UTC, Intervallbeginn | - | 0% |
| `time_local` | - | Ortszeit Europe/Berlin mit UTC-Offset | - | 0% |
| `price_da_eur_mwh` | €/MWh | Day-Ahead DE-LU (energy-charts / SMARD) | extern | 0% |
| `co2_grid_g_kwh` | g/kWh | CO2-Intensität Strommix DE (energy-charts) | extern | 0% |
| `t_out_dwd_c` | °C | Außentemperatur DWD 03244 Memmingen, stündlich -> 15 min interpoliert | extern | 0% |
| `gas_index_eur_mwh` | €/MWh | Gas-Index: TTF-Frontmonat (Yahoo TTF=F) als Proxy für THE-Spot, Tageswert | extern, Proxy | 0% |

## data/airport_plant_15min.csv

35040 Zeilen, Auflösung 15min.

| Spalte | Einheit | Bedeutung | Qualität | fehlend |
|---|---|---|---|---|
| `time_utc` | - | Zeitstempel UTC, Intervallbeginn | - | 0% |
| `time_local` | - | Ortszeit Europe/Berlin mit UTC-Offset | - | 0% |
| `q_bhkw1_kw` | kW | Wärme BHKW 1 (WMZ 02WMZ.441) | gemessen | 0% |
| `q_bhkw2_kw` | kW | Wärme BHKW 2 ins Netz (WMZ 01WMZ.330) | gemessen | 0% |
| `q_notkuehler_kw` | kW | BHKW 2 Notkühler – verworfene Wärme (01WMZ.340) | gemessen | 0% |
| `q_gemischkuehler_kw` | kW | BHKW 2 Gemischkühler ~48 °C (01WMZ.350) | gemessen ab 02/2026 | 22% |
| `p_el_bhkw2_kw` | kW | elektrische Leistung BHKW 2 (P Ist) | gemessen | 0% |
| `v_gas_bhkw2_m3h` | m³/h | Biogasdurchfluss BHKW 2 (01.GZ.480) | gemessen | 0% |
| `t_vl_bhkw2_c` | °C | Vor-/Rücklauf BHKW 2 Netzseite | gemessen | 0% |
| `t_rl_bhkw2_c` | °C | Vor-/Rücklauf BHKW 2 Netzseite | gemessen | 0% |
| `q_kessel1_kw` | kW | Wärme Spitzenlastkessel | gemessen (K2-Zähler mit Fehlwerten) | 0% |
| `q_kessel2_kw` | kW | Wärme Spitzenlastkessel | gemessen (K2-Zähler mit Fehlwerten) | 0% |
| `q_kessel3_kw` | kW | Wärme Spitzenlastkessel | gemessen (K2-Zähler mit Fehlwerten) | 0% |
| `bm_bhkw1` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `fg_bhkw1` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `bm_bhkw2` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `fg_bhkw2_biogas` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `fg_bhkw2_msr` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `bm_kessel1` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `bm_kessel2` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `bm_kessel3` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `fg_kessel3` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `sw_kessel3_c` | °C | Sollwert Kessel 3 | gemessen | 0% |
| `t_tes1_01_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_02_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_03_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_04_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_05_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_06_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_07_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_08_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_09_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_10_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_01_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_02_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_03_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_04_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_05_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_06_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_07_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_08_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_09_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_10_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes_mean_c` | °C | Mittel aller 20 Speicherfühler | abgeleitet | 0% |
| `e_tes_rel60_kwh` | kWh | Speicherinhalt relativ zu 60 °C (340 kWh/K) | abgeleitet | 0% |
| `q_west_meas_kw` | kW | Strangabgang laut Strangzähler | gemessen (Nord ab 27.04.2026) | 0% |
| `t_vl_west_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `t_rl_west_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `m3h_west` | m³/h | Volumenstrom am Strangabgang | gemessen | 0% |
| `q_sued_meas_kw` | kW | Strangabgang laut Strangzähler | gemessen (Nord ab 27.04.2026) | 0% |
| `t_vl_sued_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `t_rl_sued_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `m3h_sued` | m³/h | Volumenstrom am Strangabgang | gemessen | 0% |
| `q_nord_meas_kw` | kW | Strangabgang laut Strangzähler | gemessen (Nord ab 27.04.2026) | 45% |
| `t_vl_nord_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 45% |
| `t_rl_nord_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 45% |
| `m3h_nord` | m³/h | Volumenstrom am Strangabgang | gemessen | 45% |
| `q_pellet_est_kw` | kW | Pelletkessel – Monatsenergie als Konstantleistung | geschätzt | 0% |
| `q_netz_bilanz_kw` | kW | Erzeugung (inkl. Pellets) minus Speicherladung = Netzeinspeisung | abgeleitet | 0% |

## data/airport_stations_1h.csv

8760 Zeilen, Auflösung 1h.

| Spalte | Einheit | Bedeutung | Qualität | fehlend |
|---|---|---|---|---|
| `time_utc` | - | Zeitstempel UTC, Intervallbeginn | - | 0% |
| `time_local` | - | Ortszeit Europe/Berlin mit UTC-Offset | - | 0% |
| `HA_N00` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N01` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N02` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N03` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N04` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N05` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N06` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N07` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N08` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N09` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N10` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N11` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N12` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N17` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N18` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N19` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N20` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N21` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N22` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N23` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N24` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N25` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N26` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N27` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N28` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N29` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N30` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N31` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N32` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N33` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N34` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N35` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N36` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N37` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N38` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N39` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N40` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N41` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N42` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N43` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N44` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N45` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_N46` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S00` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S01` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S02` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 4% |
| `HA_S03` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S04` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S05` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S06` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S07` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S08` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S09` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `HA_S10` | kW | Wärmelast Übergabestation (Herkunft je Station in airport_network.yaml) | gemessen/abgeleitet | 0% |
| `rest_west` | kW | Strangabgang minus Summe Stationen (Netzverluste + nicht erfasste Last) | abgeleitet | 0% |
| `rest_ost` | kW | Strangabgang minus Summe Stationen (Netzverluste + nicht erfasste Last) | abgeleitet | 0% |
| `rest_sued` | kW | Strangabgang minus Summe Stationen (Netzverluste + nicht erfasste Last) | abgeleitet | 0% |
| `rest_nord` | kW | Strangabgang minus Summe Stationen (Netzverluste + nicht erfasste Last) | abgeleitet | 0% |

## data/airport_strands_15min.csv

35040 Zeilen, Auflösung 15min.

| Spalte | Einheit | Bedeutung | Qualität | fehlend |
|---|---|---|---|---|
| `time_utc` | - | Zeitstempel UTC, Intervallbeginn | - | 0% |
| `time_local` | - | Ortszeit Europe/Berlin mit UTC-Offset | - | 0% |
| `q_west_kw` | kW | Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste) | siehe src_<strang> | 0% |
| `q_sued_kw` | kW | Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste) | siehe src_<strang> | 0% |
| `src_west` | - | Herkunft: gemessen / rekonstruiert | - | 0% |
| `src_sued` | - | Herkunft: gemessen / rekonstruiert | - | 0% |
| `q_nord_kw` | kW | Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste) | siehe src_<strang> | 0% |
| `q_ost_kw` | kW | Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste) | siehe src_<strang> | 0% |
| `src_nord` | - | Herkunft: gemessen / rekonstruiert | - | 0% |
| `src_ost` | - | Herkunft: gemessen / rekonstruiert | - | 0% |
| `q_total_kw` | kW | Summe der vier Stränge | teils rekonstruiert | 0% |
| `t_vl_west_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `t_rl_west_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `t_vl_sued_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `t_rl_sued_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `t_vl_nord_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 45% |
| `t_rl_nord_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 45% |
| `q_loss_model_nord_kw` | kW | Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen | berechnet | 0% |
| `q_loss_model_ost_kw` | kW | Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen | berechnet | 0% |
| `q_loss_model_sued_kw` | kW | Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen | berechnet | 0% |
| `q_loss_model_west_kw` | kW | Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen | berechnet | 0% |

## data/airport_timeseries_1h.csv

8760 Zeilen, Auflösung 1h.

| Spalte | Einheit | Bedeutung | Qualität | fehlend |
|---|---|---|---|---|
| `time_utc` | - | Zeitstempel UTC, Intervallbeginn | - | 0% |
| `time_local` | - | Ortszeit Europe/Berlin mit UTC-Offset | - | 0% |
| `q_bhkw1_kw` | kW | Wärme BHKW 1 (WMZ 02WMZ.441) | gemessen | 0% |
| `q_bhkw2_kw` | kW | Wärme BHKW 2 ins Netz (WMZ 01WMZ.330) | gemessen | 0% |
| `q_notkuehler_kw` | kW | BHKW 2 Notkühler – verworfene Wärme (01WMZ.340) | gemessen | 0% |
| `q_gemischkuehler_kw` | kW | BHKW 2 Gemischkühler ~48 °C (01WMZ.350) | gemessen ab 02/2026 | 22% |
| `p_el_bhkw2_kw` | kW | elektrische Leistung BHKW 2 (P Ist) | gemessen | 0% |
| `v_gas_bhkw2_m3h` | m³/h | Biogasdurchfluss BHKW 2 (01.GZ.480) | gemessen | 0% |
| `t_vl_bhkw2_c` | °C | Vor-/Rücklauf BHKW 2 Netzseite | gemessen | 0% |
| `t_rl_bhkw2_c` | °C | Vor-/Rücklauf BHKW 2 Netzseite | gemessen | 0% |
| `q_kessel1_kw` | kW | Wärme Spitzenlastkessel | gemessen (K2-Zähler mit Fehlwerten) | 0% |
| `q_kessel2_kw` | kW | Wärme Spitzenlastkessel | gemessen (K2-Zähler mit Fehlwerten) | 0% |
| `q_kessel3_kw` | kW | Wärme Spitzenlastkessel | gemessen (K2-Zähler mit Fehlwerten) | 0% |
| `bm_bhkw1` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `fg_bhkw1` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `bm_bhkw2` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `fg_bhkw2_biogas` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `fg_bhkw2_msr` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `bm_kessel1` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `bm_kessel2` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `bm_kessel3` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `fg_kessel3` | 0/1 | Betriebs- (bm) bzw. Freigabemeldung (fg) | gemessen | 0% |
| `sw_kessel3_c` | °C | Sollwert Kessel 3 | gemessen | 0% |
| `t_tes1_01_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_02_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_03_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_04_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_05_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_06_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_07_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_08_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_09_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes1_10_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_01_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_02_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_03_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_04_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_05_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_06_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_07_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_08_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_09_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes2_10_c` | °C | Pufferspeicher HS1/HS2, Fühler 01 (oben) … 10 (unten) | gemessen | 0% |
| `t_tes_mean_c` | °C | Mittel aller 20 Speicherfühler | abgeleitet | 0% |
| `e_tes_rel60_kwh` | kWh | Speicherinhalt relativ zu 60 °C (340 kWh/K) | abgeleitet | 0% |
| `q_west_meas_kw` | kW | Strangabgang laut Strangzähler | gemessen (Nord ab 27.04.2026) | 0% |
| `t_vl_west_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `t_rl_west_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `m3h_west` | m³/h | Volumenstrom am Strangabgang | gemessen | 0% |
| `q_sued_meas_kw` | kW | Strangabgang laut Strangzähler | gemessen (Nord ab 27.04.2026) | 0% |
| `t_vl_sued_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `t_rl_sued_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 0% |
| `m3h_sued` | m³/h | Volumenstrom am Strangabgang | gemessen | 0% |
| `q_nord_meas_kw` | kW | Strangabgang laut Strangzähler | gemessen (Nord ab 27.04.2026) | 45% |
| `t_vl_nord_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 45% |
| `t_rl_nord_c` | °C | Vor-/Rücklauftemperatur am Strangabgang | gemessen | 45% |
| `m3h_nord` | m³/h | Volumenstrom am Strangabgang | gemessen | 45% |
| `q_pellet_est_kw` | kW | Pelletkessel – Monatsenergie als Konstantleistung | geschätzt | 0% |
| `q_netz_bilanz_kw` | kW | Erzeugung (inkl. Pellets) minus Speicherladung = Netzeinspeisung | abgeleitet | 0% |
| `q_west_kw` | kW | Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste) | siehe src_<strang> | 0% |
| `q_sued_kw` | kW | Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste) | siehe src_<strang> | 0% |
| `q_nord_kw` | kW | Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste) | siehe src_<strang> | 0% |
| `q_ost_kw` | kW | Wärmelast Strang am Abgang Heizzentrale (inkl. Netzverluste) | siehe src_<strang> | 0% |
| `q_total_kw` | kW | Summe der vier Stränge | teils rekonstruiert | 0% |
| `q_loss_model_nord_kw` | kW | Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen | berechnet | 0% |
| `q_loss_model_ost_kw` | kW | Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen | berechnet | 0% |
| `q_loss_model_sued_kw` | kW | Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen | berechnet | 0% |
| `q_loss_model_west_kw` | kW | Netzverluste Strang aus UA (EN 13941) und Strangtemperaturen | berechnet | 0% |
| `price_da_eur_mwh` | €/MWh | Day-Ahead DE-LU (energy-charts / SMARD) | extern | 0% |
| `co2_grid_g_kwh` | g/kWh | CO2-Intensität Strommix DE (energy-charts) | extern | 0% |
| `t_out_dwd_c` | °C | Außentemperatur DWD 03244 Memmingen, stündlich -> 15 min interpoliert | extern | 0% |
| `gas_index_eur_mwh` | €/MWh | Gas-Index: TTF-Frontmonat (Yahoo TTF=F) als Proxy für THE-Spot, Tageswert | extern, Proxy | 0% |
| `src_west` | - | Herkunft: gemessen / rekonstruiert | - | 0% |
| `src_sued` | - | Herkunft: gemessen / rekonstruiert | - | 0% |
| `src_nord` | - | Herkunft: gemessen / rekonstruiert | - | 0% |
| `src_ost` | - | Herkunft: gemessen / rekonstruiert | - | 0% |
