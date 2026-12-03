"""Central configuration for the project (paths, date range, cities, CPCB constants)."""
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------- paths
PROJECT_DIR = Path(__file__).resolve().parents[1]
# All project data stays inside the workspace for portability and future analysis.
DATA_DIR = PROJECT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
XKDR_DIR = RAW_DIR / "cpcb_xkdr_2015_2024"
VONTER_DIR = RAW_DIR / "cpcb_vonter_2025"
WEATHER_DIR = RAW_DIR / "weather_era5_cams"
PROCESSED_DIR = DATA_DIR / "processed"
RUNTIME_DIR = DATA_DIR / "runtime"
DEVELOPMENT_DIR = DATA_DIR / "development_artifacts"
SPARK_TMP = RUNTIME_DIR / "spark_temp"
STREAM_INPUT_DIR = RUNTIME_DIR / "streaming_input"
STREAM_OUTPUT_DIR = RUNTIME_DIR / "streaming_output"
STREAM_CHECKPOINT_DIR = RUNTIME_DIR / "streaming_checkpoint"
HADOOP_HOME = PROJECT_DIR / "tools" / "hadoop"

OUT_DIR = PROJECT_DIR / "outputs"
FIG_DIR = OUT_DIR / "figures"
TABLE_DIR = OUT_DIR / "tables"
for _d in (XKDR_DIR, VONTER_DIR, WEATHER_DIR, PROCESSED_DIR, SPARK_TMP, STREAM_INPUT_DIR, STREAM_OUTPUT_DIR,
           STREAM_CHECKPOINT_DIR, DEVELOPMENT_DIR, FIG_DIR, TABLE_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- data range
START_YEAR = 2015            # CPCB network expands sharply from 2015
END_MONTH = "2026-03"        # last month published by XKDR at download time

XKDR_BASE = "https://airquality.xkdr.org"


def load_env():
    """Read KEY=VALUE lines from .env into os.environ (no external dependency)."""
    env_file = PROJECT_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def xkdr_key():
    load_env()
    key = os.environ.get("XKDR_API_KEY")
    if not key:
        sys.exit("XKDR_API_KEY missing: put it in .env")
    return key


# focus cities
# Ten large urban agglomerations used for the city-level figures, model and alerts.
# Spark processes ALL cities; these are the ones shown on the poster.
FOCUS_CITIES = ["Delhi", "Mumbai", "Kolkata", "Chennai", "Bengaluru",
                "Hyderabad", "Ahmedabad", "Pune", "Lucknow", "Patna"]

# ---------------------------------------------------------------- CPCB National AQI (2014)
# Breakpoints: (C_low, C_high, I_low, I_high). Units: ug/m3 except CO in mg/m3.
# Averaging: 24-h for PM10, PM2.5, NO2, SO2, NH3; 8-h max for CO and O3.
NAQI_BREAKPOINTS = {
    "PM10":  [(0, 50, 0, 50), (51, 100, 51, 100), (101, 250, 101, 200), (251, 350, 201, 300), (351, 430, 301, 400), (431, 1000, 401, 500)],
    "PM2.5": [(0, 30, 0, 50), (31, 60, 51, 100), (61, 90, 101, 200), (91, 120, 201, 300), (121, 250, 301, 400), (251, 500, 401, 500)],
    "NO2":   [(0, 40, 0, 50), (41, 80, 51, 100), (81, 180, 101, 200), (181, 280, 201, 300), (281, 400, 301, 400), (401, 1000, 401, 500)],
    "SO2":   [(0, 40, 0, 50), (41, 80, 51, 100), (81, 380, 101, 200), (381, 800, 201, 300), (801, 1600, 301, 400), (1601, 2620, 401, 500)],
    "NH3":   [(0, 200, 0, 50), (201, 400, 51, 100), (401, 800, 101, 200), (801, 1200, 201, 300), (1201, 1800, 301, 400), (1801, 2400, 401, 500)],
    "CO":    [(0, 1.0, 0, 50), (1.1, 2.0, 51, 100), (2.1, 10, 101, 200), (10.1, 17, 201, 300), (17.1, 34, 301, 400), (34.1, 50, 401, 500)],
    "O3":    [(0, 50, 0, 50), (51, 100, 51, 100), (101, 168, 101, 200), (169, 208, 201, 300), (209, 748, 301, 400), (749, 1000, 401, 500)],
}
AQI_CATEGORIES = [(0, 50, "Good"), (51, 100, "Satisfactory"), (101, 200, "Moderate"),
                  (201, 300, "Poor"), (301, 400, "Very Poor"), (401, 500, "Severe")]
AQI_COLORS = {"Good": "#00B050", "Satisfactory": "#92D050", "Moderate": "#FFFF00",
              "Poor": "#FF9900", "Very Poor": "#FF0000", "Severe": "#C00000"}

# Physically plausible upper limits used in cleaning (anything above is a sensor fault).
PLAUSIBLE_MAX = {"PM2.5": 1000, "PM10": 1500, "NO2": 1000, "SO2": 2000,
                 "NH3": 2400, "CO": 50, "O3": 1000}
