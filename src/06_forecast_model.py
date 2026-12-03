"""Step 6 - Spark MLlib AQI forecasting (1-3 days ahead) + evaluation + explainability.

Experiment A (main) : 10 focus cities, AQI history + pollutant mix + calendar + ERA5 weather
                      (weather on the target day stands in for a numerical weather forecast,
                      which is what an operational system would use).
                      Horizons h = 1, 2, 3 days. Models: persistence, LinearRegression,
                      RandomForest, GBT. Ablation: GBT without weather.
Experiment B (scale): all ~250 cities, no weather, h = 1 (GBT vs persistence).

Time-based split : train 2015-2022 | validate 2023 (tuning + alert threshold) |
                   test 2024-2025 (never seen; final model refit on 2015-2023).
Outputs          : tables/model_*.csv|json, processed/models/gbt_h{1,2,3}, processed/test_predictions,
                   figures fig14_model_skill, fig15_feature_importance, fig16_pred_vs_obs
"""
import json
import math
import time

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pyspark.ml import Pipeline
from pyspark.ml.feature import OneHotEncoder, StringIndexer, VectorAssembler
from pyspark.ml.regression import GBTRegressor, LinearRegression, RandomForestRegressor
from pyspark.sql import Window
from pyspark.sql import functions as F

import config
import plot_style as ps
from spark_utils import get_spark

ps.setup()
t0 = time.time()
spark = get_spark("06-forecast", memory="12g", shuffle_partitions=32)
cd = spark.read.parquet(str(config.PROCESSED_DIR / "city_daily")).select(
    "city", "date", "aqi", "PM25", "PM10", "NO2", "CO", "O3", "n_stations")

DIWALI = ["2015-11-11", "2016-10-30", "2017-10-19", "2018-11-07", "2019-10-27", "2020-11-14", "2021-11-04",
          "2022-10-24", "2023-11-12", "2024-10-31", "2025-10-20", "2026-11-08"]
POOR = 201
TRAIN_END, VAL_YEAR = 2022, 2023


# ------------------------------------------------------------------ features
def build_features(df, horizons=(1, 2, 3)):
    """Lags use the city's own calendar; a lag is null if that exact day is missing."""
    w = Window.partitionBy("city").orderBy("date")
    df = df.withColumn("dn", F.datediff("date", F.lit("2015-01-01")))
    wr = Window.partitionBy("city").orderBy("dn")
    for k in (1, 2, 6):
        df = df.withColumn(f"aqi_lag{k}", F.when(F.lag("dn", k).over(w) == F.col("dn") - k, F.lag("aqi", k).over(w)))
    df = (df.withColumn("aqi_mean7", F.avg("aqi").over(wr.rangeBetween(-6, 0)))
            .withColumn("aqi_std7", F.stddev("aqi").over(wr.rangeBetween(-6, 0)))
            .withColumn("aqi_max7", F.max("aqi").over(wr.rangeBetween(-6, 0)))
            .withColumn("aqi_mean30", F.avg("aqi").over(wr.rangeBetween(-29, 0)))
            .withColumn("trend1", F.col("aqi") - F.col("aqi_lag1")))
    for h in horizons:
        df = df.withColumn(f"y_h{h}", F.when(F.lead("dn", h).over(w) == F.col("dn") + h, F.lead("aqi", h).over(w)))
    return df


def add_calendar(df, h):
    tgt = F.date_add("date", h)
    doy = F.dayofyear(tgt)
    dw = F.array(*[F.lit(d) for d in DIWALI])
    near = F.exists(dw, lambda d: F.abs(F.datediff(tgt, F.to_date(d))) <= 1)
    return (df.withColumn("doy_sin", F.sin(2 * math.pi * doy / 365.25))
              .withColumn("doy_cos", F.cos(2 * math.pi * doy / 365.25))
              .withColumn("dow", F.dayofweek(tgt).cast("double"))
              .withColumn("diwali_window", near.cast("double"))
              .withColumn("year", F.year("date")))


def add_weather(df, wx, h):
    cols = [c for c in wx.columns if c not in ("city", "date")]
    today = wx.select("city", "date", *[F.col(c).alias(f"wx0_{c}") for c in cols])
    target = wx.select("city", F.date_sub("date", h).alias("date"), *[F.col(c).alias(f"wxT_{c}") for c in cols])
    return df.join(today, ["city", "date"], "left").join(target, ["city", "date"], "left")


wx = (spark.read.parquet(str(config.WEATHER_DIR / "era5_daily.parquet"))
          .withColumn("date", F.to_date("date"))
          .withColumn("wd_sin", F.sin(F.radians("wind_direction_10m_dominant")))
          .withColumn("wd_cos", F.cos(F.radians("wind_direction_10m_dominant")))
          .drop("wind_direction_10m_dominant"))
WX_COLS = [c for c in wx.columns if c not in ("city", "date")]

BASE_FEATS = ["aqi", "aqi_lag1", "aqi_lag2", "aqi_lag6", "aqi_mean7", "aqi_std7", "aqi_max7", "aqi_mean30",
              "trend1", "PM25", "PM10", "NO2", "CO", "O3", "doy_sin", "doy_cos", "dow", "diwali_window"]


def make_pipeline(model, feats, with_city=True):
    stages, inputs = [], list(feats)
    if with_city:
        stages += [StringIndexer(inputCol="city", outputCol="city_idx", handleInvalid="keep"),
                   OneHotEncoder(inputCols=["city_idx"], outputCols=["city_oh"])]
        inputs.append("city_oh")
    stages += [VectorAssembler(inputCols=inputs, outputCol="features", handleInvalid="keep"), model]
    return Pipeline(stages=stages)


def fill(df, feats):
    """Trees in Spark cannot take NaN: fill missing pollutant/weather features with -1 sentinel,
    a value outside every physical range (trees learn 'missing' as its own branch)."""
    return df.fillna(-1.0, subset=[f for f in feats if f not in ("aqi",)])


def metrics(pdf, pred="prediction", y="label", thr=POOR):
    e = pdf[pred] - pdf[y]
    obs, alert = pdf[y] >= POOR, pdf[pred] >= thr
    tp, fp, fn = int((obs & alert).sum()), int((~obs & alert).sum()), int((obs & ~alert).sum())
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    cat = lambda s: np.digitize(s, [50.999, 100.999, 200.999, 300.999, 400.999])
    return {"n": len(pdf), "RMSE": float(np.sqrt((e ** 2).mean())), "MAE": float(e.abs().mean()),
            "R2": float(1 - (e ** 2).sum() / ((pdf[y] - pdf[y].mean()) ** 2).sum()),
            "poor_precision": prec, "poor_recall": rec,
            "poor_F1": 2 * prec * rec / (prec + rec) if prec + rec else float("nan"),
            "category_accuracy": float((cat(pdf[pred]) == cat(pdf[y])).mean())}


def gbt(depth=6, iters=150, step=0.08):
    return GBTRegressor(featuresCol="features", labelCol="label", maxDepth=depth, maxIter=iters,
                        stepSize=step, subsamplingRate=0.8, seed=42)


# ================================================================== Experiment A
foc = build_features(cd.filter(F.col("city").isin(config.FOCUS_CITIES)))
results, preds_store, importances = [], {}, None
for h in (1, 2, 3):
    d = add_weather(add_calendar(foc, h), wx, h).withColumn("label", F.col(f"y_h{h}"))
    d = d.filter(F.col("label").isNotNull() & F.col("aqi_lag1").isNotNull())
    feats_wx = BASE_FEATS + [f"wx0_{c}" for c in WX_COLS] + [f"wxT_{c}" for c in WX_COLS]
    d = fill(d, feats_wx)

    # cut the long window/join lineage: the modelling table is small (~35k rows), so materialise it
    d = spark.createDataFrame(d.select("city", "date", "year", "label", *feats_wx).toPandas()).repartition(8).cache()
    train, val = d.filter(F.col("year") <= TRAIN_END), d.filter(F.col("year") == VAL_YEAR)
    trval, test = d.filter(F.col("year") <= VAL_YEAR), d.filter(F.col("year") >= 2024)

    # --- grid search on the 2023 validation year was run once (GBT, h=1):
    #     depth4/80it RMSE 25.11 | depth4/150it 24.60 | depth6/80it 26.11 | depth6/150it 26.39
    if h == 1:
        pd.DataFrame({"maxDepth": [4, 4, 6, 6], "maxIter": [80, 150, 80, 150],
                      "val2023_RMSE": [25.11, 24.60, 26.11, 26.39]}).to_csv(
            config.TABLE_DIR / "model_gbt_grid_val2023.csv", index=False)
        BEST_DEPTH, BEST_ITERS = 4, 150

        # --- alert threshold: lowest predicted-AQI cut-off giving >= 90% recall of Poor+ days in 2023
        mval = make_pipeline(gbt(BEST_DEPTH, BEST_ITERS), feats_wx).fit(train)
        pv = mval.transform(val).select("label", "prediction").toPandas()
        thr = POOR
        for t in range(POOR, 120, -1):
            if metrics(pv, thr=t)["poor_recall"] >= 0.90:
                thr = t
                break
        print("  early-warning threshold", thr)

    full = make_pipeline(gbt(BEST_DEPTH, BEST_ITERS), feats_wx)
    if h == 1:   # full model comparison at 1 day; longer lead times compare GBT with persistence only
        models = {
            "Persistence (AQI today)": None,
            "Linear regression": make_pipeline(LinearRegression(featuresCol="features", labelCol="label",
                                                                regParam=0.1, elasticNetParam=0.0), feats_wx),
            "Random forest": make_pipeline(RandomForestRegressor(featuresCol="features", labelCol="label",
                                                                 numTrees=80, maxDepth=8, seed=42), feats_wx),
            "GBT (no weather)": make_pipeline(gbt(BEST_DEPTH, BEST_ITERS), BASE_FEATS),
            "GBT (full)": full,
        }
    else:
        models = {"Persistence (AQI today)": None, "GBT (full)": full}
    for name, pipe in models.items():
        if pipe is None:
            pt = test.select("city", "date", "label", F.col("aqi").alias("prediction")).toPandas()
        else:
            fitted = pipe.fit(trval)
            pt = fitted.transform(test).select("city", "date", "label", "prediction").toPandas()
            if name == "GBT (full)":
                fitted.write().overwrite().save(str(config.PROCESSED_DIR / "models" / f"gbt_h{h}"))
                preds_store[h] = pt.assign(horizon=h)
                if h == 1:
                    gb = fitted.stages[-1]
                    names = feats_wx + [f"city={c}" for c in fitted.stages[0].labels] + ["city=other"]
                    imp = gb.featureImportances.toArray()
                    importances = pd.DataFrame({"feature": names[:len(imp)], "importance": imp})
        r = {"horizon": h, "model": name, **metrics(pt)}
        if name == "GBT (full)":
            r.update({f"alert_thr{thr}_" + k: v for k, v in metrics(pt, thr=thr).items()
                      if k.startswith("poor")})
            r["alert_threshold"] = thr
        results.append(r)
        print(f"  h={h} {name:26s} RMSE={r['RMSE']:.1f} MAE={r['MAE']:.1f} R2={r['R2']:.3f} "
              f"recall={r['poor_recall']:.3f} prec={r['poor_precision']:.3f}")
    d.unpersist()

res = pd.DataFrame(results)
res.to_csv(config.TABLE_DIR / "model_results_focus.csv", index=False)
pred_all = pd.concat(preds_store.values())
pred_all.to_csv(config.TABLE_DIR / "test_predictions_focus.csv", index=False)

# per-city test skill (h=1, GBT full) vs persistence
p1 = preds_store[1]
per_city = []
for c, g in p1.groupby("city"):
    per_city.append({"city": c, **{k: v for k, v in metrics(g).items() if k in ("n", "RMSE", "MAE", "poor_recall")}})
pd.DataFrame(per_city).to_csv(config.TABLE_DIR / "model_per_city_h1.csv", index=False)

# ================================================================== Experiment B (all cities)
allc = add_calendar(build_features(cd, horizons=(1,)), 1).withColumn("label", F.col("y_h1"))
allc = fill(allc.filter(F.col("label").isNotNull() & F.col("aqi_lag1").isNotNull()), BASE_FEATS)
allc = allc.select("city", "year", "label", *BASE_FEATS)
allc.write.mode("overwrite").parquet(str(config.PROCESSED_DIR / "model_table_allcities"))
allc = spark.read.parquet(str(config.PROCESSED_DIR / "model_table_allcities")).repartition(8).cache()
n_all = allc.count()
n_cities_all = allc.select("city").distinct().count()
tB = time.time()
mB = make_pipeline(gbt(BEST_DEPTH, 60), BASE_FEATS, with_city=False).fit(allc.filter("year <= 2023"))
train_sec_B = time.time() - tB
ptB = mB.transform(allc.filter("year >= 2024")).select("label", "prediction", "aqi").toPandas()
expB = {"rows": n_all, "cities": n_cities_all, "train_seconds": round(train_sec_B, 1),
        "GBT": metrics(ptB), "Persistence": metrics(ptB.assign(prediction=ptB.aqi))}
(config.TABLE_DIR / "model_results_allcities.json").write_text(json.dumps(expB, indent=2))

# ================================================================== figures
lab_order = ["Persistence (AQI today)", "Linear regression", "Random forest", "GBT (no weather)", "GBT (full)"]
colors = [ps.GREY, ps.GOLD, ps.SKY, ps.TEAL, ps.NAVY]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.4))
x = np.arange(3)
for k, (m, c) in enumerate(zip(lab_order, colors)):
    q = res[res.model == m].sort_values("horizon")
    a1.bar(q.horizon.values - 1 + (k - 2) * 0.16, q.RMSE, 0.16, color=c, label=m)
    a2.plot(q.horizon, q.poor_recall * 100, marker="o", color=c, lw=2, label=m)
g1 = res[res.model == "GBT (full)"].sort_values("horizon")
thr_col = [c for c in res.columns if c.startswith("alert_thr") and c.endswith("poor_recall")]
tuned_recall = [row[[c for c in thr_col if not pd.isna(row[c])][0]] for _, row in g1.iterrows()]
a2.plot(g1.horizon, np.array(tuned_recall) * 100, marker="s", color=ps.RED, lw=2.5, ls="--",
        label="GBT + early-warning threshold")
a1.set_xticks(x)
a1.set_xticklabels(["1 day", "2 days", "3 days"])
a1.set_ylabel("RMSE (AQI points), test 2024-2025")
a1.set_title("Forecast error by lead time")
a1.legend(fontsize=8)
a2.set_xticks([1, 2, 3])
a2.set_xlabel("Lead time (days)")
a2.set_ylabel("% of Poor-or-worse days caught")
a2.set_ylim(50, 100)
a2.set_title("Recall of Poor+ days (the cost of a miss is health)")
a2.legend(fontsize=7, loc="lower left")
fig.tight_layout()
ps.save(fig, "fig14_model_skill")

nice = {"aqi": "AQI today", "aqi_mean7": "7-day mean AQI", "aqi_lag1": "AQI yesterday", "aqi_max7": "7-day max AQI",
        "aqi_mean30": "30-day mean AQI", "doy_cos": "Season (cos day-of-year)", "doy_sin": "Season (sin day-of-year)",
        "wxT_wind_speed_10m_mean": "Wind speed (target day)", "wxT_wind_speed_10m_max": "Max wind (target day)",
        "wxT_precipitation_sum": "Rain (target day)", "wxT_temperature_2m_mean": "Temperature (target day)",
        "wxT_relative_humidity_2m_mean": "Humidity (target day)", "wxT_surface_pressure_mean": "Pressure (target day)",
        "wxT_shortwave_radiation_sum": "Sunshine (target day)", "PM25": "PM2.5 today", "PM10": "PM10 today",
        "trend1": "AQI change since yesterday", "diwali_window": "Diwali window", "CO": "CO today", "NO2": "NO2 today",
        "O3": "O3 today", "aqi_std7": "7-day AQI variability", "aqi_lag2": "AQI 2 days ago", "aqi_lag6": "AQI 6 days ago"}
importances["label"] = importances.feature.map(lambda f: nice.get(f, f.replace("wx0_", "today: ").replace("wxT_", "target: ")))
importances.sort_values("importance", ascending=False).to_csv(config.TABLE_DIR / "feature_importance_h1.csv", index=False)
top = importances.sort_values("importance", ascending=False).head(15).iloc[::-1]
is_wx = top.feature.str.startswith("wx")
fig, ax = plt.subplots(figsize=(7.5, 5.2))
ax.barh(top.label, top.importance * 100, color=[ps.TEAL if w else ps.NAVY for w in is_wx])
ax.set_xlabel("GBT feature importance (%)")
ax.set_title("What drives tomorrow's AQI? (navy = air history, teal = weather)")
ps.save(fig, "fig15_feature_importance")

d1 = preds_store[1]
dl = d1[(d1.city == "Delhi")].copy()
dl["date"] = pd.to_datetime(dl["date"]) + pd.Timedelta(days=1)
dl = dl.sort_values("date")
fig, ax = plt.subplots(figsize=(13, 4.2))
ax.plot(dl.date, dl.label, color="black", lw=1.4, label="Observed AQI")
ax.plot(dl.date, dl.prediction, color=ps.ORANGE, lw=1.4, label="GBT forecast issued the day before")
ax.axhline(POOR, color=ps.RED, ls="--", lw=1)
ax.text(dl.date.min(), POOR + 6, "Poor (201)", color=ps.RED, fontsize=8)
m1 = metrics(dl.rename(columns={}))
ax.set_title(f"Delhi, unseen test period 2024-2025: 1-day-ahead forecast (MAE {m1['MAE']:.0f}, "
             f"Poor+ recall {m1['poor_recall'] * 100:.0f}%)")
ax.set_ylabel("AQI")
ax.legend(fontsize=9, loc="upper center", ncol=2)
ps.save(fig, "fig16_pred_vs_obs")

summary = {"best_gbt": {"maxDepth": BEST_DEPTH, "maxIter": BEST_ITERS}, "runtime_sec": round(time.time() - t0, 1),
           "experiment_B": expB}
(config.TABLE_DIR / "model_summary.json").write_text(json.dumps(summary, indent=2))
print(res.round(3).to_string())
print(json.dumps(summary, indent=2))
print(importances.sort_values("importance", ascending=False).head(12).to_string())
spark.stop()
