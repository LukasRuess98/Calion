# Memmingen input file v15 (Paper 2, order v15 Teil B, 2026-12-11)

Made by `scripts/paper_2/mm_prepare_inputs.py` from `data/Import_Data_Memmingen_epronet_cleaned.xlsx` (the quality-flag cleaned 15 min workbook; sha256 and row
count are in `Import_Data_Memmingen_v15_report.json`) and the DWD station Memmingen (03244). The loader stays strict; this file is what the Memmingen
configuration (`configs/paper_2/Memmingen_P2_base.yaml`, `site.input_xlsx`) reads.

| file | content |
|---|---|
| `Import_Data_Memmingen_v15.csv` | hourly, 2025-01-01 00:00 .. 2025-12-31 23:00 (the clock-change hour 2025-03-30 02:00 does not exist and is not written, as before); price, CO2, total heat (= sum of the 27 consumers), outdoor temperature (DWD), V_1 .. V_27 demand |
| `Import_Data_Memmingen_v15_flags.csv` | one flag per value: `measured` (equals the loader's hourly mean of the source, bit for bit), `regression`, `profile`; outdoor temperature `dwd` / `dwd_one_reading`; price and CO2 `measured` / `missing_loader_ffill` (the one hour that is empty in the whole source; the loader carries it forward exactly as before) |
| `Import_Data_Memmingen_v15_plus30.csv`, `..._minus30.csv` | same file with the profile-filled hours (V_22, V_15) scaled by 1.3 / 0.7 (sensitivity the order demands when their share exceeds 15 % of the annual heat); NOT used by any configuration until released |
| `Import_Data_Memmingen_v15_report.json` | method parameters, per-consumer figures (missing hours, longest gap, method, blocked cross-validation R2 / MAPE, energies), validation of the profile method, temperature comparison, hashes |
| `dwd_03244/*.zip` | the two DWD CDC products as downloaded (hourly air temperature TT_TU, `stundenwerte_TU_03244_*_hist.zip` checked values to 2025-12-31, `..._akt.zip` recent values); https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/hourly/air_temperature/ |

Regenerate: `python scripts/paper_2/mm_prepare_inputs.py` (reads the xlsx with openpyxl, about 5 min; `--src <parquet|csv>` with `--source-xlsx-for-hash` for a cache of it).
Hour-by-hour test against the old workbook through the strict loader: `python scripts/paper_2/mm_input_filetest.py --old <xlsx>`.
