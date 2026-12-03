"""Step 1 - download raw data.

Sources
  A. XKDR India Air Quality Database (CPCB CAAQM, hourly, long format), 2015-01 .. 2026-03
     https://airquality.xkdr.org  (CC BY 4.0). Full CPCB coverage ends Dec-2024 in this archive.
  B. Vonter/india-cpcb-aqi GitHub release, CPCB 15-minute wide-format file for 2025 (ODbL)
     https://github.com/Vonter/india-cpcb-aqi
  C. Open-Meteo: ERA5 historical weather (2015 .. today) and CAMS air-quality model (2025-10 .. today
     + 5-day forecast) for the focus cities. https://open-meteo.com (CC BY 4.0)

Usage: python 01_download_data.py [xkdr|vonter|weather|cams|all]
"""
import json
import sys
import time
from datetime import date, timedelta

import pandas as pd
import requests

import config

H_TIMEOUT = 300


def _get(url, headers=None, params=None, retries=4, stream=False):
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=headers, params=params, timeout=H_TIMEOUT, stream=stream)
            if r.status_code == 429:
                time.sleep(20 * (attempt + 1))
                continue
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            print(f"   retry {attempt + 1}: {e}")
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed: {url}")


# ------------------------------------------------------------------ A. XKDR
def download_xkdr():
    h = {"Authorization": "Bearer " + config.xkdr_key()}
    files = _get(f"{config.XKDR_BASE}/v1/files", headers=h).json()
    (config.XKDR_DIR / "files_manifest.json").write_text(json.dumps(files, indent=1))
    keys = [f for f in files["files"] if f["kind"] != "measurements"
            or (f["year"] >= config.START_YEAR and f"{f['year']}-{f['month']:02d}" <= config.END_MONTH)]
    total = 0
    for f in keys:
        rel = f["key"].replace("v1/", "")
        out = config.XKDR_DIR / rel
        if out.exists() and out.stat().st_size == f["bytes"]:
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        r = _get(f"{config.XKDR_BASE}/v1/files/{f['key']}", headers=h)
        out.write_bytes(r.content)
        total += len(r.content)
        print(f"   {rel}  {len(r.content) / 1e6:.1f} MB")
    print(f"XKDR done: {len(keys)} files, {total / 1e6:.0f} MB downloaded this run")


# ------------------------------------------------------------------ B. Vonter 2025
def download_vonter(year=2025):
    url = f"https://github.com/Vonter/india-cpcb-aqi/releases/download/{year}/cpcb-air-quality-{year}.parquet"
    out = config.VONTER_DIR / f"cpcb-air-quality-{year}.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 100e6:
        print("Vonter already present")
        return
    r = _get(url, stream=True)
    n = 0
    with open(out, "wb") as fh:
        for chunk in r.iter_content(chunk_size=8 << 20):
            fh.write(chunk)
            n += len(chunk)
    print(f"Vonter {year}: {n / 1e6:.0f} MB")


# ------------------------------------------------------------------ city coordinates
def city_coords():
    """Mean lat/lon of each focus city's CPCB stations."""
    st = pd.read_parquet(config.XKDR_DIR / "stations.parquet")
    st = st[st.source == "cpcb_caaqm"]
    c = st.groupby("city_name")[["latitude", "longitude"]].mean()
    return {city: (round(c.loc[city, "latitude"], 3), round(c.loc[city, "longitude"], 3))
            for city in config.FOCUS_CITIES}


# ------------------------------------------------------------------ C1. ERA5 weather
WEATHER_VARS = ["temperature_2m_mean", "relative_humidity_2m_mean", "wind_speed_10m_mean",
                "wind_speed_10m_max", "precipitation_sum", "surface_pressure_mean",
                "wind_direction_10m_dominant", "shortwave_radiation_sum"]


def download_weather():
    end = (date.today() - timedelta(days=6)).isoformat()      # ERA5 lags ~5 days
    frames = []
    for city, (lat, lon) in city_coords().items():
        p = {"latitude": lat, "longitude": lon, "start_date": f"{config.START_YEAR}-01-01",
             "end_date": end, "daily": ",".join(WEATHER_VARS), "timezone": "Asia/Kolkata"}
        d = _get("https://archive-api.open-meteo.com/v1/archive", params=p).json()["daily"]
        df = pd.DataFrame(d)
        df["city"] = city
        frames.append(df)
        print(f"   weather {city}: {len(df)} days")
        time.sleep(3)
    out = pd.concat(frames).rename(columns={"time": "date"})
    out.to_parquet(config.WEATHER_DIR / "era5_daily.parquet", index=False)
    print("weather done", out.shape)


# ------------------------------------------------------------------ C2. CAMS recent + forecast
def download_cams(past_days=92):
    frames = []
    for city, (lat, lon) in city_coords().items():
        p = {"latitude": lat, "longitude": lon,
             "hourly": "pm2_5,pm10,nitrogen_dioxide,sulphur_dioxide,ozone,carbon_monoxide,ammonia",
             "past_days": past_days, "forecast_days": 5, "timezone": "Asia/Kolkata"}
        d = _get("https://air-quality-api.open-meteo.com/v1/air-quality", params=p).json()["hourly"]
        df = pd.DataFrame(d)
        df["city"] = city
        frames.append(df)
        print(f"   cams {city}: {len(df)} hours")
        time.sleep(2)
    out = pd.concat(frames)
    out.to_parquet(config.WEATHER_DIR / "cams_recent_hourly.parquet", index=False)
    print("cams done", out.shape, "range", out.time.min(), "..", out.time.max())


# ------------------------------------------------------------------ C3. CAMS 2024-2025 (overlap with CPCB, for calibration)
def download_cams_hist(start="2024-01-01", end="2025-12-31"):
    frames = []
    for city, (lat, lon) in city_coords().items():
        p = {"latitude": lat, "longitude": lon, "hourly": "pm2_5,pm10", "start_date": start, "end_date": end,
             "timezone": "Asia/Kolkata"}
        d = _get("https://air-quality-api.open-meteo.com/v1/air-quality", params=p).json()["hourly"]
        df = pd.DataFrame(d)
        df["city"] = city
        frames.append(df)
        print(f"   cams-hist {city}: {len(df)} hours")
        time.sleep(3)
    out = pd.concat(frames)
    out.to_parquet(config.WEATHER_DIR / "cams_2024_2025_hourly.parquet", index=False)
    print("cams-hist done", out.shape)


# ------------------------------------------------------------------ C4. weather forecast (recent past + 7 days ahead)
def download_weather_forecast():
    frames = []
    for city, (lat, lon) in city_coords().items():
        p = {"latitude": lat, "longitude": lon, "daily": ",".join(WEATHER_VARS), "past_days": 31,
             "forecast_days": 7, "timezone": "Asia/Kolkata"}
        d = _get("https://api.open-meteo.com/v1/forecast", params=p).json()["daily"]
        df = pd.DataFrame(d)
        df["city"] = city
        frames.append(df)
        time.sleep(2)
    out = pd.concat(frames).rename(columns={"time": "date"})
    out.to_parquet(config.WEATHER_DIR / "weather_forecast_daily.parquet", index=False)
    print("weather forecast done", out.shape, out.date.min(), "..", out.date.max())


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("cams_hist", "all"):
        download_cams_hist()
    if what in ("wxfc", "all"):
        download_weather_forecast()
    if what in ("xkdr", "all"):
        download_xkdr()
    if what in ("vonter", "all"):
        download_vonter()
    if what in ("weather", "all"):
        download_weather()
    if what in ("cams", "all"):
        download_cams()
