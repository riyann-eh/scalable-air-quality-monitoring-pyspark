# Scalable Air-Quality Monitoring and Early Warning for Urban India using PySpark

**Author:** SK Riyan, BCA (Hons.) Data Science, 4th year  
**Institution:** School of Engineering, Chanakya University, Bengaluru  
**Event:** LAKE 2026, 15th Biennial Lake Symposium, 18-20 November 2026  
**Poster:** Technical Session 12, poster presentation

> **Submission status:** The project outputs are complete. `paper/Paper_Draft_SK_Riyan_LAKE2026.docx` is a draft only and has **not** been submitted to LAKE 2026. Review it before any submission.

## Deliverables

| Deliverable | Location |
|---|---|
| A1 portrait poster, editable | `poster/Poster_A1_SK_Riyan.pptx` |
| A1 portrait poster, print PDF | `poster/Poster_A1_SK_Riyan.pdf` |
| Poster preview | `poster/poster_preview.png` |
| 13-slide presentation, with speaker notes | `presentation/Presentation_SK_Riyan.pptx` |
| Presentation PDF | `presentation/Presentation_SK_Riyan.pdf` |
| 10-page conference-paper draft, editable | `paper/Paper_Draft_SK_Riyan_LAKE2026.docx` |
| Paper PDF | `paper/Paper_Draft_SK_Riyan_LAKE2026.pdf` |
| Judge preparation | `JUDGE_QA.md` |
| Reproducibility and decisions log | `PROJECT_LOG.md` |
| Code | `src/` |
| Figures and result tables | `outputs/` |

## Key results

- **137.36 million** clean CPCB readings from **565 stations**, **289 cities** and **34 states/UTs**, 1 Jan 2015 to 31 Dec 2025.
- Calculated CPCB NAQI agrees with CPCB-published station AQI: **r = 0.892**, median absolute difference **12.6 AQI points** and **96.5%** within one AQI category.
- At **117 matched stations**, annual PM2.5 declined **15.6%** from 2019 to 2025. Delhi declined only **10.1%**.
- 2020 lockdown comparison (same calendar period versus 2019, 133 matched stations): PM2.5 **−42.2%**, NO2 **−45.9%**. It is descriptive, not a causal estimate.
- The 1-day GBT forecast has **RMSE 22.3**, **MAE 14.9**, **R² 0.896** on held-out 2024-2025 focus-city data.
- A health-protective early-warning threshold of forecast AQI **184** detected **90.3%** of Poor-or-worse days and **60.9%** of episode onsets one day ahead. The trade-off is a **32.6%** false-alarm ratio.

## Data sources and date coverage

| Source | Coverage used | Use |
|---|---|---|
| [XKDR India Air Quality Database](https://airquality.xkdr.org/) | 2015-2024 CPCB CAAQM, with limited 2025 overlap | Station-level historical readings; CC BY 4.0 |
| [Vonter india-cpcb-aqi](https://github.com/Vonter/india-cpcb-aqi) | Full 2025 CPCB 15-minute readings | Latest full regulatory observation year; ODbL |
| [Open-Meteo](https://open-meteo.com/) / ERA5 | 2015-Oct 2026 | Daily historical weather inputs |
| [Open-Meteo Air Quality](https://open-meteo.com/en/docs/air-quality-api) / CAMS | Aug-Nov 2026 | Live demonstration and short-range forecast estimates, not regulatory observations |

The main observed CPCB analysis ends **31 December 2025**. The November 2026 bulletin uses calibrated CAMS model output and is labelled as an estimate/forecast in all outputs.

## Project structure

```text
src/
  01_download_data.py       Download data and weather data
  02_ingest_clean.py        Harmonise sources and clean in PySpark
  aqi.py                    CPCB NAQI implementation
  03_compute_aqi.py         Station-day and city-day AQI plus validation
  04_eda.py                 Exploratory analysis and Figures 1-10
  05_anomalies.py           Spikes, episodes and hotspots
  06_forecast_model.py      Spark MLlib GBT model and Figures 14-16
  07_early_warning.py       Alert evaluation, streaming replay and live demo
  08_benchmark.py           PySpark scalability benchmark
  09_pipeline_diagram.py    Pipeline figure
  10_build_poster.py        Poster generator
  11_build_slides.py        Presentation generator
  12_build_paper.py         Paper generator
data/
  README.md                 Folder map, contents and script ownership
  raw/                      Original CPCB, ERA5 and CAMS data
  processed/                Clean hourly, station-day and city-day Parquet tables
  runtime/                  Reproducible Spark / streaming runtime artefacts
  development_artifacts/    Build logs and document-preview files
tools/hadoop/               Windows Spark helper binaries (winutils)
outputs/
  figures/                  PNG figures at 300 dpi
  tables/                   CSV/JSON analysis outputs
poster/                     A1 PPTX, PDF and preview
presentation/               PPTX with speaker notes, and PDF
paper/                      10-page DOCX and PDF draft
```

## Run the analysis

### Requirements

- Windows, Python 3.11
- Java 8+ and PySpark 3.5.5
- About 4 GB free disk for raw and processed data. All data stays under this workspace in `data/`; approximately 1.9 GB is currently present.
- `XKDR_API_KEY` stored in `.env`, never commit this file.

Install packages:

```powershell
pip install -r requirements.txt
```

Run scripts from `src` in this order:

```powershell
python 01_download_data.py all
python 02_ingest_clean.py
python 03_compute_aqi.py
python 04_eda.py
python 05_anomalies.py
python 06_forecast_model.py
python 07_early_warning.py
python 08_benchmark.py
python 09_pipeline_diagram.py
python 10_build_poster.py --pdf
python 11_build_slides.py --pdf
python 12_build_paper.py --pdf
```

`01_download_data.py all` downloads the full raw archive again. Do not run it when you only need to rebuild figures or documents. Rebuilding the model and benchmark can take several minutes.

## Method notes

- **Cleaning:** null/negative/value-range checks, zero PM exclusion, de-duplication and 24-hour flat-line stuck-sensor detection. No imputation is used for measured concentrations.
- **AQI:** 24-hour averages for PM2.5, PM10, NO2, SO2 and NH3; maximum valid 8-hour running average for CO and O3. A daily AQI requires three pollutants including particulate matter.
- **Trend fairness:** 2019-2025 comparisons use stations with valid data in both endpoint years, preventing network expansion from becoming a false trend.
- **Forecast design:** time-based split. Training 2015-2022, validation 2023, held-out test 2024-2025. No random split is used.
- **Early warning:** the threshold is selected to protect recall. It gives more false alarms than the default CPCB Poor threshold, deliberately.

## Important limitations

- CPCB operational records have gaps and station-placement differences.
- City AQI is a mean of reporting stations, not population-weighted exposure.
- Lockdown and Diwali comparisons show associations, not causal effects.
- CAMS values are calibrated model estimates. Do not use them as regulatory AQI values.
- The scalability result is a single-laptop benchmark, not a cloud-cluster benchmark.

## Attribution

Credit the Central Pollution Control Board (CAAQM network), XKDR Forum, Vonter, Open-Meteo, ECMWF ERA5 and Copernicus CAMS in any public use. See the paper reference list for complete citations.
