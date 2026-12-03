# Project Log: LAKE 2026 Air-Quality Poster Project

**Author:** SK Riyan, BCA (Hons.) Data Science, 4th year, School of Engineering, Chanakya University  
**Project title:** *Scalable Air-Quality Monitoring and Early Warning for Urban India using PySpark*  
**Prepared:** 1 November 2026

This log records what was built, why decisions were made, what data were used, and the exact results incorporated in the poster, paper and presentation.

## 1. Scope and event fit

The LAKE 2026 brochure was reviewed in full. The project aligns with these listed themes:

- Monitoring of ecosystems with Big Data, AI, ML and Deep Learning.
- Digital twins, predictive modelling and decision support for ecosystems.
- Smart sensing, IoT and environmental monitoring.
- Pollution monitoring and management.
- Traditional knowledge, community stewardship and innovative nature-based technologies.

The project topic focuses on air quality. The poster and paper therefore include an explicit lake/wetland connection: atmospheric particles and reactive nitrogen/sulphur deposit on urban lake catchments; wetlands, riparian buffers and tree canopy are nature-based cooling, runoff-retention and pollution-mitigation infrastructure; and the same streaming architecture can ingest water-quality sensors.

## 2. Data acquisition

| Dataset | Period | Volume / details | Decision |
|---|---:|---|---|
| XKDR India Air Quality Database | 2015-2024 | 191.81 M raw rows downloaded | Selected for public CPCB station-level historical coverage in Parquet format. |
| Vonter CPCB release | 2025 | 18.84 M raw 15-minute records | Added because XKDR 2025 records are sparse; this provides a full, up-to-date 2025 observational year. |
| ERA5 via Open-Meteo | 2015-Oct 2026 | 43,160 city-days for 10 focus cities | Provides weather predictors. |
| CAMS via Open-Meteo | Aug-Nov 2026 | 23,280 city-hours for 10 focus cities | Used only for post-2025 live demonstration / forecast estimates. |

### Data-location decision

The C: drive initially had 1.4 GB free and could not safely hold Spark temporary files and raw data. Safe user-level cache cleanup removed 2.02 GB from `npm-cache` and old `%LOCALAPPDATA%\Temp` files during project setup. When the project was finalised, all 1.86 GB of raw, processed, runtime and development data was moved from `X:\aq_data` into this workspace at `data/`, and the Windows Spark helper was moved to `tools\hadoop`. A later safe cache cleanup (temporary files, IDE cache, Windows Update download cache and browser HTTP caches only) freed a further 0.33 GB, followed by 0.67 GB from rebuildable Hugging Face, Whisper, Torch and MongoDB runtime caches. No personal download, ISO, VM or user document was deleted.

## 3. Data preparation

### Pipeline

1. Read CPCB/XKDR Parquet and CPCB/Vonter Parquet.
2. Map 2025 source columns to the same long format as XKDR.
3. Aggregate 15-minute 2025 values to hourly station-pollutant readings.
4. Harmonise station metadata and retain seven CPCB NAQI pollutants.
5. Apply range, duplicate and stuck-sensor checks.
6. Write a year-partitioned Parquet data lake.
7. Compute station-day and city-day AQI.
8. Aggregate for EDA, anomalies, forecasting, alerting and streaming.

### Quality results

| Stage | Result |
|---|---:|
| Raw XKDR rows read | 191,810,462 |
| Raw Vonter 2025 readings read | 18,838,322 |
| CPCB hourly records / seven pollutants | 138,123,667 |
| Flat-line records removed | 760,449 |
| Final clean rows | 137,363,218 |
| Stations | 565 |
| Cities | 289 |
| States/UTs | 34 |
| Date coverage | 1 Jan 2015 to 31 Dec 2025 |

### AQI validation

CPCB's published station AQI is a raw hourly product. To make a fair comparison, published hourly values were capped at the NAQI ceiling of 500 and averaged only on days with at least 16 valid hours. Against 372,421 station-days, the calculated daily AQI has correlation **0.892**, MAE **27.3**, median absolute difference **12.6**, exact category match **69.1%**, and category match within one level **96.5%**.

## 4. Analysis results used in deliverables

| Analysis | Result |
|---|---|
| Monitoring expansion | 30 active stations (2015) to 549 (2025) |
| Delhi poor-or-worse days, 2023-25 | 45.5% |
| Bengaluru Good/Satisfactory days, 2023-25 | 85.1% |
| Delhi November/August AQI ratio | 3.5× |
| Matched-station PM2.5, 2019 to 2025 | 75.8 to 64.0 µg/m³, **−15.6%** |
| Delhi matched-station change | **−10.1%** |
| Lockdown PM2.5 comparison | **−42.2%**, 2020 vs same 2019 window, 133 matched stations |
| Lockdown NO2 comparison | **−45.9%**, same design |
| Delhi post-Diwali PM2.5 change | **+66.1%** relative to preceding week average |
| Spike days | 4,317 in 240 cities; 44.0% in October-November |
| Delhi next-day Poor+ persistence | 88.5% after a Poor+ day vs base rate 52.3% |
| Major 2024-25 hotspot | Mundka, Delhi: +47 AQI above city mean |

## 5. Forecast model decision record

### Why a time split?

Random splits leak future seasonal and persistence information into training. The design uses training through 2022, model selection in 2023 and a final test on the unseen 2024-2025 period.

### Why gradient-boosted trees?

GBT handled non-linear relationships between AQI, weather and seasonality, marginally outperformed linear regression and random forest in the held-out data, and provides feature importance.

### Held-out model results

| Horizon | Model | RMSE | MAE | R² | Poor+ recall |
|---:|---|---:|---:|---:|---:|
| 1 day | Persistence | 25.15 | 15.93 | 0.868 | 77.1% |
| 1 day | GBT, full features | **22.29** | **14.87** | **0.896** | 80.8% |
| 2 days | Persistence | 33.78 | 21.89 | 0.761 | 66.7% |
| 2 days | GBT, full features | **27.29** | **18.50** | **0.844** | 79.3% |
| 3 days | Persistence | 37.95 | 24.83 | 0.698 | 63.8% |
| 3 days | GBT, full features | **28.83** | **19.76** | **0.826** | 77.8% |

Feature-group importance in the 1-day GBT: air-quality history 72.3%, weather 26.2%, city identity 1.5%.

## 6. Early-warning design

- Regulatory `Poor` begins at AQI 201.
- The validation set selected a forecast threshold of **184** because it was the lowest threshold that reached at least 90% recall in 2023.
- The held-out test result is a 90.3% hit rate for Poor-or-worse days, 60.9% capture of episode onsets and 32.6% false-alarm ratio.
- The ordinary persistence rule at AQI 201 catches 77.1% of bad days but 0% of episode onsets.
- GRAP-like categories are shown as practical alert labels, not an official CAQM notification system.

## 7. Streaming, live demonstration and benchmark

- Structured Streaming replay: 336 sequential hourly files, 155,967 readings, 509 stations, 14 micro-batches, 147,589 valid 24-hour station windows and 609 rows/second on this laptop.
- CAMS calibration: 2025 test MAE drops from 50.6 to 37.8 AQI points after city-level calibration. It remains a model estimate.
- Benchmark: full 137.36 M-row AQI workload takes 45.9 s on one core and 16.2 s on eight logical cores, a 2.83× speed-up. This is not a cloud benchmark.

## 8. Deliverable verification

| Item | Verification |
|---|---|
| Poster PPTX | Created and editable. |
| Poster PDF | One page; measured 594 × 841 mm, A1 portrait. |
| Poster layout | Figures/text visually reviewed; all columns finish above bottom band. |
| Presentation PPTX | 13 slides with speaker notes. |
| Presentation PDF | Exported successfully, 13 pages. Corrected visual overlaps on slides 5, 7 and 10. |
| Paper DOCX/PDF | Exported successfully, 10 A4 pages. |
| Data API key | Stored in `.env`, which is listed in `.gitignore`. |

## 9. Limitations to say clearly

- CPCB data are operational records, with gaps and uneven station siting.
- City means are not population-weighted exposure estimates.
- Diwali and lockdown comparisons are descriptive associations, not causal effects.
- CAMS live values are calibrated estimates and should not be described as measured CPCB AQI.
- The laptop test demonstrates code scalability, but not cluster throughput.
