"""Step 7 - early-warning engine.

  A. Alert levels aligned with CAQM's Graded Response Action Plan (GRAP, NCR):
       Stage I   AQI 201-300 (Poor)        -> "Watch"
       Stage II  AQI 301-400 (Very Poor)   -> "Warning"
       Stage III AQI 401-450 (Severe)      -> "Alert"
       Stage IV  AQI > 450   (Severe+)     -> "Emergency"
  B. Evaluation on the unseen 2024-2025 test years: hit rate / false-alarm ratio, and capture of
     episode ONSETS (first Poor+ day after a cleaner day) - the case persistence cannot warn about.
  C. Spark Structured Streaming replay: hourly CPCB PM2.5 from all stations, 1-14 Nov 2025, arriving
     as one file per hour; sliding 24-h event-time windows per station with a watermark; stations
     crossing the Poor threshold raise alerts.
  D. Live demo, Oct-Nov 2026 (after the CPCB archive ends): CAMS (Copernicus) PM forecasts from
     Open-Meteo, bias-corrected per city against CPCB 2024 data and checked on 2025, turned into
     AQI estimates and GRAP-style alerts for the coming days.

Figures: fig17_alert_evaluation, fig18_streaming, fig19_live_2026
"""
import json
import shutil
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, StringType, StructField, StructType, TimestampType

import config
import plot_style as ps
from aqi import category_py
from spark_utils import get_spark

ps.setup()
spark = get_spark("07-early-warning", memory="10g", shuffle_partitions=16)
facts = {}
GRAP = [(201, 300, "Stage I - Watch"), (301, 400, "Stage II - Warning"), (401, 450, "Stage III - Alert"),
        (451, 1000, "Stage IV - Emergency")]
ADVICE = {
    "Stage I - Watch": "Sensitive groups limit long outdoor exertion; enforce dust control at sites.",
    "Stage II - Warning": "Everyone reduce outdoor activity; ban diesel gensets, step up road cleaning.",
    "Stage III - Alert": "Avoid outdoor activity; halt construction, restrict older diesel vehicles.",
    "Stage IV - Emergency": "Stay indoors; schools online, truck entry stopped, work-from-home advisories.",
}


def grap(aqi):
    for lo, hi, name in GRAP:
        if lo <= aqi <= hi:
            return name
    return "No alert"


# ================================================================== B. evaluation
res = pd.read_csv(config.TABLE_DIR / "model_results_focus.csv")
thr = int(res[(res.model == "GBT (full)") & (res.horizon == 1)].alert_threshold.iloc[0])
pred = pd.read_csv(config.TABLE_DIR / "test_predictions_focus.csv", parse_dates=["date"])
cd = (spark.read.parquet(str(config.PROCESSED_DIR / "city_daily"))
      .filter(F.col("city").isin(config.FOCUS_CITIES)).select("city", "date", "aqi").toPandas())
cd["date"] = pd.to_datetime(cd["date"])
p1 = pred[pred.horizon == 1].merge(cd.rename(columns={"aqi": "aqi_issue"}), on=["city", "date"])
p1["target_date"] = p1.date + pd.Timedelta(days=1)
obs_bad = p1.label >= 201
onset = obs_bad & (p1.aqi_issue < 201)          # tomorrow Poor+, today cleaner


def rates(alert):
    hits = (alert & obs_bad).sum()
    return {"hit_rate": hits / obs_bad.sum(), "false_alarm_ratio": (alert & ~obs_bad).sum() / max(alert.sum(), 1),
            "onset_capture": (alert & onset).sum() / onset.sum()}


ev = {"n_forecasts": int(len(p1)), "n_poor_days": int(obs_bad.sum()), "n_onsets": int(onset.sum()),
      "threshold": thr,
      "Persistence (AQI>=201)": rates(p1.aqi_issue >= 201),
      f"Persistence (AQI>={thr})": rates(p1.aqi_issue >= thr),
      "GBT (forecast>=201)": rates(p1.prediction >= 201),
      f"GBT early-warning (forecast>={thr})": rates(p1.prediction >= thr)}
facts["alert_evaluation_test_2024_2025"] = ev
by_city = []
for c, g in p1.groupby("city"):
    b = g.label >= 201
    a = g.prediction >= thr
    by_city.append({"city": c, "poor_days": int(b.sum()), "hit_rate": (a & b).sum() / max(b.sum(), 1),
                    "false_alarm_ratio": (a & ~b).sum() / max(a.sum(), 1)})
pd.DataFrame(by_city).to_csv(config.TABLE_DIR / "alert_eval_by_city.csv", index=False)

# GRAP stage confusion (forecast stage vs observed stage), test period
p1["stage_obs"] = p1.label.apply(grap)
p1["stage_fc"] = p1.prediction.apply(grap)
conf = pd.crosstab(p1.stage_obs, p1.stage_fc)
conf.to_csv(config.TABLE_DIR / "grap_stage_confusion.csv")
facts["grap_stage_exact_match"] = round(float((p1.stage_obs == p1.stage_fc).mean()), 3)

fig, ax = plt.subplots(figsize=(8.5, 4.4))
labels = ["Hit rate\n(Poor+ days warned)", "Onset capture\n(first bad day warned)", "False-alarm ratio"]
keys = ["hit_rate", "onset_capture", "false_alarm_ratio"]
series = [("Persistence (AQI>=201)", ps.GREY), ("GBT (forecast>=201)", ps.SKY),
          (f"GBT early-warning (forecast>={thr})", ps.NAVY)]
x = np.arange(3)
for k, (name, col) in enumerate(series):
    v = [ev[name][kk] * 100 for kk in keys]
    ax.bar(x + (k - 1) * 0.27, v, 0.27, color=col, label=name.replace("early-warning ", "EW "))
    for xx, vv in zip(x + (k - 1) * 0.27, v):
        ax.text(xx, vv + 1.5, f"{vv:.0f}", ha="center", fontsize=9)
ax.set_xticks(x)
ax.set_xticklabels(labels)
ax.set_ylabel("%")
ax.set_ylim(0, 105)
ax.set_title(f"1-day-ahead warnings, unseen 2024-2025 ({ev['n_poor_days']} Poor+ city-days, {ev['n_onsets']} onsets)")
ax.legend(fontsize=8, loc="upper right")
ps.save(fig, "fig17_alert_evaluation")

# ================================================================== C. Structured Streaming replay
src_dir, out_dir = config.STREAM_INPUT_DIR, config.STREAM_OUTPUT_DIR
ckpt = config.STREAM_CHECKPOINT_DIR
for d in (src_dir, out_dir, ckpt):
    shutil.rmtree(d, ignore_errors=True)
src_dir.mkdir(parents=True)
h = (spark.read.parquet(str(config.PROCESSED_DIR / "hourly")).filter("year = 2025 and pollutant = 'PM2.5'")
     .filter((F.col("ts") >= "2025-11-01") & (F.col("ts") < "2025-11-15"))
     .select("station_id", "city", F.col("ts").cast("timestamp").alias("ts"), F.col("value").alias("pm25"))
     .toPandas())
h["ts_str"] = pd.to_datetime(h["ts"]).dt.strftime("%Y-%m-%d %H:%M:%S")
for ts_, g in h.groupby("ts_str"):                      # one file per hour = one "sensor upload"
    g[["station_id", "city", "ts_str", "pm25"]].rename(columns={"ts_str": "ts"}).to_parquet(
        src_dir / f"pm25_{pd.Timestamp(ts_):%Y%m%d_%H}.parquet", index=False)
n_files = len(list(src_dir.glob("*.parquet")))
schema = StructType([StructField("station_id", StringType()), StructField("city", StringType()),
                     StructField("ts", StringType()), StructField("pm25", DoubleType())])
stream = (spark.readStream.schema(schema).option("maxFilesPerTrigger", 24).parquet(str(src_dir))
          .withColumn("ts", F.to_timestamp("ts"))
          .withWatermark("ts", "2 hours")
          .groupBy(F.window("ts", "24 hours", "1 hour"), "station_id", "city")
          .agg(F.avg("pm25").alias("pm25_24h"), F.count("*").alias("n_hours")))
q = (stream.writeStream.outputMode("append").format("parquet").option("path", str(out_dir))
     .option("checkpointLocation", str(ckpt)).trigger(availableNow=True).start())
q.awaitTermination()
prog = [p for p in q.recentProgress if p["numInputRows"] > 0]
rows_in = sum(p["numInputRows"] for p in prog)
dur = sum(p["durationMs"]["triggerExecution"] for p in prog) / 1000
win = spark.read.parquet(str(out_dir)).filter("n_hours >= 16").toPandas()
win["end"] = pd.to_datetime(win["window"].apply(lambda w: w["end"]))
win["alert"] = win.pm25_24h > 90                         # PM2.5 sub-index > 200 -> Poor
stream_facts = {"input_files": n_files, "input_rows": int(rows_in), "micro_batches": len(prog),
                "total_batch_seconds": round(dur, 1), "rows_per_second": round(rows_in / dur, 0),
                "station_windows_emitted": int(len(win)), "stations": int(win.station_id.nunique()),
                "alert_windows": int(win.alert.sum())}
facts["streaming_demo"] = stream_facts
per_hour = win.groupby("end").agg(stations=("station_id", "nunique"), alerts=("alert", "sum")).reset_index()
delhi = win[win.city == "Delhi"].groupby("end").agg(alerts=("alert", "sum"), n=("station_id", "nunique")).reset_index()

fig, ax = plt.subplots(figsize=(12, 4))
ax.fill_between(per_hour.end, per_hour.alerts, color=ps.RED, alpha=0.35, label="Stations in Poor+ (24-h PM2.5 > 90), all India")
ax.plot(per_hour.end, per_hour.stations, color=ps.GREY, lw=1, label="Stations reporting a valid 24-h window")
ax.plot(delhi.end, delhi.alerts, color=ps.NAVY, lw=2, label="of which in Delhi")
ax.set_ylabel("Stations")
ax.set_title(f"Structured Streaming replay, 1-14 Nov 2025: {n_files} hourly files, {rows_in:,} readings, "
             f"{len(prog)} micro-batches, ~{rows_in / dur:,.0f} rows/s on a laptop")
ax.legend(fontsize=8, loc="upper left")
ps.save(fig, "fig18_streaming")

# ================================================================== D. live 2026 demo (CAMS, calibrated)
def cams_daily(path):
    c = pd.read_parquet(path)
    c["date"] = pd.to_datetime(c["time"]).dt.normalize()
    g = c.groupby(["city", "date"]).agg(pm25=("pm2_5", "mean"), pm10=("pm10", "mean"), n=("pm2_5", "count"))
    return g[g.n >= 18].reset_index()


hist = cams_daily(config.WEATHER_DIR / "cams_2024_2025_hourly.parquet")
obs = (spark.read.parquet(str(config.PROCESSED_DIR / "city_daily"))
       .filter(F.col("city").isin(config.FOCUS_CITIES) & (F.col("year") >= 2024))
       .select("city", "date", "aqi", "PM25", "PM10").toPandas())
obs["date"] = pd.to_datetime(obs["date"])
m = hist.merge(obs, on=["city", "date"]).dropna(subset=["PM25", "PM10", "pm25", "pm10"])
m = m[(m.pm25 > 0) & (m.pm10 > 0) & (m.PM25 > 0) & (m.PM10 > 0)]

from aqi import _segments  # noqa: E402


def si(pol, c):
    for lo, hi, ilo, ihi in _segments(pol):
        if c <= hi:
            return (ihi - ilo) / (hi - lo) * (c - lo) + ilo
    return 500.0


calib, val_rows = {}, []
for c, g in m.groupby("city"):
    tr, te = g[g.date.dt.year == 2024], g[g.date.dt.year == 2025]
    coef = {}
    for src_col, obs_col in (("pm25", "PM25"), ("pm10", "PM10")):
        b, a = np.polyfit(np.log(tr[src_col]), np.log(tr[obs_col]), 1)      # log-log linear calibration
        coef[src_col] = (a, b)
    calib[c] = coef
    for _, r in te.iterrows():
        raw = max(si("PM2.5", r.pm25), si("PM10", r.pm10))
        pm25c = np.exp(coef["pm25"][0]) * r.pm25 ** coef["pm25"][1]
        pm10c = np.exp(coef["pm10"][0]) * r.pm10 ** coef["pm10"][1]
        val_rows.append({"city": c, "date": r.date, "aqi_cpcb": r.aqi, "aqi_cams_raw": raw,
                         "aqi_cams_cal": max(si("PM2.5", pm25c), si("PM10", pm10c))})
val = pd.DataFrame(val_rows)
val.to_csv(config.TABLE_DIR / "cams_calibration_2025_check.csv", index=False)


def skill(a, b):
    return {"r": round(float(np.corrcoef(a, b)[0, 1]), 3), "MAE": round(float(np.abs(a - b).mean()), 1),
            "poor_recall": round(float(((b >= 201) & (a >= 201)).sum() / max((b >= 201).sum(), 1)), 3)}


facts["cams_check_2025"] = {"raw": skill(val.aqi_cams_raw, val.aqi_cpcb), "calibrated": skill(val.aqi_cams_cal, val.aqi_cpcb),
                            "n_city_days": int(len(val))}
json.dump({c: {k: list(v) for k, v in d.items()} for c, d in calib.items()},
          open(config.TABLE_DIR / "cams_calibration_coefficients.json", "w"), indent=1)

live = cams_daily(config.WEATHER_DIR / "cams_recent_hourly.parquet")
live = live[live.date >= "2026-10-01"].copy()
live["pm25_cal"] = [np.exp(calib[c]["pm25"][0]) * v ** calib[c]["pm25"][1] for c, v in zip(live.city, live.pm25)]
live["pm10_cal"] = [np.exp(calib[c]["pm10"][0]) * v ** calib[c]["pm10"][1] for c, v in zip(live.city, live.pm10)]
live["aqi_est"] = [max(si("PM2.5", a), si("PM10", b)) for a, b in zip(live.pm25_cal, live.pm10_cal)]
live["category"] = live.aqi_est.apply(category_py)
live["grap"] = live.aqi_est.apply(grap)
TODAY = pd.Timestamp("2026-10-31")
live["kind"] = np.where(live.date > TODAY, "forecast", "estimate")
live.to_csv(config.TABLE_DIR / "live_2026_city_aqi.csv", index=False)
bulletin = live[(live.date > TODAY)].pivot(index="city", columns="date", values="aqi_est").round(0)
bulletin.columns = [d.strftime("%d %b") for d in bulletin.columns]
bulletin = bulletin.sort_values(bulletin.columns[0], ascending=False)
bulletin.to_csv(config.TABLE_DIR / "live_bulletin_nov2026.csv")
facts["live_bulletin_nov2026"] = bulletin.to_dict()

fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 4.8), gridspec_kw={"width_ratios": [1.5, 1]})
for (lo, hi, name) in config.AQI_CATEGORIES:
    a1.axhspan(lo, hi + 1, color=config.AQI_COLORS[name], alpha=0.15, lw=0)
for c in ["Delhi", "Lucknow", "Patna", "Kolkata", "Mumbai", "Bengaluru"]:
    d = live[live.city == c].sort_values("date")
    a1.plot(d.date, d.aqi_est, color=ps.CITY_COLORS[c], lw=2, label=c)
a1.axvspan(TODAY + pd.Timedelta(hours=12), live.date.max() + pd.Timedelta(hours=12), color="grey", alpha=0.18)
a1.text(TODAY + pd.Timedelta(days=1), 470, "forecast", fontsize=9, color=ps.GREY)
a1.set_ylim(0, 500)
a1.set_ylabel("Estimated AQI (CAMS, CPCB-calibrated)")
a1.set_title("Live demo, Oct-Nov 2026")
a1.legend(fontsize=8, ncol=3, loc="upper left")
a1.tick_params(axis="x", rotation=30)
a2.axis("off")
cells = [[c] + [f"{int(v)}" for v in row] for c, row in bulletin.iterrows()]
tab = a2.table(cellText=cells, colLabels=["City"] + list(bulletin.columns), loc="center", cellLoc="center")
tab.auto_set_font_size(False)
tab.set_fontsize(9)
tab.scale(1, 1.45)
for (r, cc), cell in tab.get_celld().items():
    if r > 0 and cc > 0:
        v = float(cells[r - 1][cc])
        cell.set_facecolor(config.AQI_COLORS[category_py(v)])
a2.set_title("Early-warning bulletin (AQI forecast)", fontweight="bold")
fig.tight_layout()
ps.save(fig, "fig19_live_2026")

(config.TABLE_DIR / "early_warning_facts.json").write_text(json.dumps(facts, indent=2, default=str))
(config.TABLE_DIR / "grap_advice.json").write_text(json.dumps(ADVICE, indent=2))
print(json.dumps(facts, indent=2, default=str))
print(conf)
spark.stop()
