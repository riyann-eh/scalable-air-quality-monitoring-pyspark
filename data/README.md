# Project data directory

All raw data, derived data and small runtime artefacts for this project live under this folder. `src/config.py` makes this the default location. No project data needs `X:`.

## Folder map

| Folder | Contents | Used by |
|---|---|---|
| `raw/cpcb_xkdr_2015_2024/` | XKDR-published CPCB hourly station readings, yearly/monthly Parquet partitions, station metadata and source manifest | `01_download_data.py`, `02_ingest_clean.py` |
| `raw/cpcb_vonter_2025/` | Full 2025 CPCB 15-minute Parquet, plus CPCB hourly AQI benchmark file | `01_download_data.py`, `02_ingest_clean.py`, `03_compute_aqi.py` |
| `raw/weather_era5_cams/` | ERA5 daily weather, CAMS historical overlap and CAMS recent/forecast data for the ten focus cities | `01_download_data.py`, `06_forecast_model.py`, `07_early_warning.py` |
| `processed/hourly/` | Clean station-hour pollutant data, partitioned by year | Analysis pipeline input after ingestion |
| `processed/station_daily/` | CPCB NAQI results per station per day | AQI validation, trend and hotspot analysis |
| `processed/city_daily/` | City-day AQI and pollution summaries | EDA, model and early-warning input |
| `processed/city_spikes/` | Rolling z-score spike results | Anomaly analysis |
| `processed/models/` | Saved Spark MLlib GBT model artefacts | Forecast model output |
| `runtime/` | Spark temporary files and reproducible Structured Streaming replay state | Runtime-only; can be recreated by relevant scripts |
| `development_artifacts/` | Development logs and rendered previews used to check documents | Not required to run the analysis |

## Do not edit raw Parquet files manually

The analysis uses the exact paths configured in `src/config.py`. If you need to rebuild the project, run the scripts in the order shown in the root `README.md`.

## Size and Git note

This folder contains approximately 1.9 GB of data. It is intentionally kept local and should not normally be added to a Git repository. The code and documentation explain how to recreate it.
