"""Step 5 - spike (anomaly) detection, pollution episodes and hyper-local hotspots (PySpark windows).

  Spike   : city-day AQI with z >= 3 against the trailing 30-day baseline (mean/std of the previous
            30 days, current day excluded) AND AQI >= 200 (only health-relevant jumps are flagged).
  Episode : run of consecutive days with AQI >= 201 (Poor or worse) in a city.
  Persistence : P(tomorrow Poor+ | today Poor+) - the reason a next-day warning is feasible.
  Hotspot : station whose daily AQI exceeds its own city's mean by > 50 points on many days
            (cities with >= 3 stations, 2024-2025).

Figures: fig11_spikes_delhi, fig12_episodes_persistence, fig13_hotspots
"""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pyspark.sql import Window
from pyspark.sql import functions as F

import config
import plot_style as ps
from spark_utils import get_spark

ps.setup()
spark = get_spark("05-anomalies", memory="10g")
cd = spark.read.parquet(str(config.PROCESSED_DIR / "city_daily"))
sd = spark.read.parquet(str(config.PROCESSED_DIR / "station_daily"))
facts = {}

# ------------------------------------------------------------------ spikes (rolling z-score)
day = F.datediff("date", F.lit("2015-01-01"))
w30 = Window.partitionBy("city").orderBy(day).rangeBetween(-30, -1)
sp = (cd.withColumn("base_mean", F.avg("aqi").over(w30))
        .withColumn("base_std", F.stddev("aqi").over(w30))
        .withColumn("base_n", F.count("aqi").over(w30))
        .withColumn("z", (F.col("aqi") - F.col("base_mean")) / F.greatest(F.col("base_std"), F.lit(10.0)))
        .withColumn("spike", (F.col("base_n") >= 20) & (F.col("z") >= 3) & (F.col("aqi") >= 200)))
sp.select("state", "city", "date", "aqi", "base_mean", "z", "spike", "category").write.mode("overwrite") \
  .parquet(str(config.PROCESSED_DIR / "city_spikes"))
sp = spark.read.parquet(str(config.PROCESSED_DIR / "city_spikes"))
spikes = sp.filter("spike")
facts["spike_days_total_all_cities"] = spikes.count()
facts["cities_with_spikes"] = spikes.select("city").distinct().count()
spm = spikes.withColumn("m", F.month("date")).groupBy("m").count().toPandas().set_index("m")["count"]
facts["spike_share_oct_nov_pct"] = round(float(spm.reindex([10, 11]).fillna(0).sum() / spm.sum() * 100), 1)
top_sp = spikes.orderBy(F.desc("z")).limit(15).toPandas()
top_sp.to_csv(config.TABLE_DIR / "top_spikes.csv", index=False)

# ------------------------------------------------------------------ episodes + persistence
wc = Window.partitionBy("city").orderBy("date")
ep = (cd.select("city", "date", "aqi")
        .withColumn("bad", (F.col("aqi") >= 201).cast("int"))
        .withColumn("prev_date", F.lag("date").over(wc))
        .withColumn("prev_bad", F.lag("bad").over(wc))
        .withColumn("consecutive", F.datediff("date", "prev_date") == 1))
pers = (ep.filter("consecutive and prev_bad = 1").groupBy("city")
          .agg(F.avg("bad").alias("p_bad_given_bad"), F.count("*").alias("n")))
base_rate = cd.groupBy("city").agg(F.avg((F.col("aqi") >= 201).cast("int")).alias("p_bad"))
pers = pers.join(base_rate, "city").filter(F.col("city").isin(config.FOCUS_CITIES)).toPandas()

starts = ep.withColumn("new_run", F.when((F.col("bad") == 1) & ~((F.col("prev_bad") == 1) & F.col("consecutive")), 1)
                       .otherwise(0))
runs = (starts.withColumn("run_id", F.sum("new_run").over(wc.rowsBetween(Window.unboundedPreceding, 0)))
              .filter("bad = 1").groupBy("city", "run_id")
              .agg(F.count("*").alias("length"), F.min("date").alias("start"), F.max("date").alias("end"),
                   F.max("aqi").alias("peak")))
runs_foc = runs.filter(F.col("city").isin(config.FOCUS_CITIES)).toPandas()
runs_foc.to_csv(config.TABLE_DIR / "poor_episodes_focus_cities.csv", index=False)
epi = runs_foc.groupby("city").agg(episodes=("length", "size"), mean_len=("length", "mean"),
                                   max_len=("length", "max")).reset_index()
pers = pers.merge(epi, on="city", how="left")
pers.to_csv(config.TABLE_DIR / "persistence.csv", index=False)
longest = runs_foc.sort_values("length", ascending=False).head(5)
facts["longest_episodes"] = [(r.city, str(r.start), str(r.end), int(r.length)) for r in longest.itertuples()]
dl = pers.set_index("city").loc["Delhi"]
facts["delhi_p_bad_given_bad"] = round(float(dl.p_bad_given_bad), 3)
facts["delhi_p_bad_base"] = round(float(dl.p_bad), 3)

# ------------------------------------------------------------------ hotspots
multi = sd.filter((F.col("year") >= 2024) & F.col("aqi").isNotNull())
cm_ = multi.groupBy("city", "date").agg(F.avg("aqi").alias("city_aqi"), F.count("*").alias("ns"))
hs = (multi.join(cm_, ["city", "date"]).filter("ns >= 3")
           .withColumn("excess", F.col("aqi") - F.col("city_aqi"))
           .groupBy("station_id", "station_name", "city")
           .agg(F.avg("excess").alias("mean_excess"), F.avg((F.col("excess") > 50).cast("int")).alias("share_gt50"),
                F.count("*").alias("days"), F.avg("aqi").alias("mean_aqi"))
           .filter("days >= 300").orderBy(F.desc("mean_excess")).limit(15).toPandas())
hs.to_csv(config.TABLE_DIR / "hotspots_2024_2025.csv", index=False)

# ================================================================== fig11 Delhi spikes
dd = sp.filter((F.col("city") == "Delhi") & (F.col("date") >= "2024-09-01")).orderBy("date").toPandas()
dd["date"] = pd.to_datetime(dd["date"])
fig, ax = plt.subplots(figsize=(13, 4.4))
for (lo, hi, name) in config.AQI_CATEGORIES:
    ax.axhspan(lo, hi + 1, color=config.AQI_COLORS[name], alpha=0.18, lw=0)
    ax.text(dd.date.max() + pd.Timedelta(days=4), (lo + hi) / 2, name, fontsize=8, va="center")
ax.plot(dd.date, dd.aqi, color=ps.NAVY, lw=1.5, label="Daily city AQI")
ax.plot(dd.date, dd.base_mean, color=ps.GREY, lw=1, ls="--", label="Trailing 30-day baseline")
s = dd[dd.spike]
ax.scatter(s.date, s.aqi, s=60, color=ps.RED, zorder=5, edgecolor="black", label=f"Detected spike (z>=3), n={len(s)}")
ax.set_ylim(0, 500)
ax.set_ylabel("AQI")
ax.set_title("Delhi Sep 2024 - Dec 2025: rolling z-score flags sudden jumps on top of the seasonal rise")
ax.legend(loc="upper center", ncol=3, fontsize=9)
ps.save(fig, "fig11_spikes_delhi")

# ================================================================== fig12 persistence
pp = pers.sort_values("p_bad_given_bad")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2))
y = np.arange(len(pp))
a1.barh(y - 0.2, pp.p_bad * 100, 0.4, color=ps.GREY, label="P(Poor+ day) - base rate")
a1.barh(y + 0.2, pp.p_bad_given_bad * 100, 0.4, color=ps.RED, label="P(Poor+ tomorrow | Poor+ today)")
a1.set_yticks(y)
a1.set_yticklabels(pp.city)
a1.set_xlabel("%")
a1.set_xlim(0, 100)
a1.legend(fontsize=8, loc="lower right")
a1.set_title("Bad air persists: yesterday predicts tomorrow")
pe = pers.dropna(subset=["mean_len"]).sort_values("max_len")
a2.barh(pe.city, pe.max_len, color=ps.ORANGE, label="Longest episode")
a2.barh(pe.city, pe.mean_len, color=ps.NAVY, label="Mean episode")
for yy, v in enumerate(pe.max_len):
    a2.text(v + 0.5, yy, f"{int(v)} d", va="center", fontsize=9)
a2.set_xlabel("Consecutive Poor-or-worse days")
a2.set_title("Pollution episodes, 2015-2025")
a2.legend(fontsize=8, loc="lower right")
fig.tight_layout()
ps.save(fig, "fig12_episodes_persistence")

# ================================================================== fig13 hotspots
hh = hs.head(12).iloc[::-1]
lab = [f"{n.split(',')[0].split(' - ')[0][:28]} ({c})" for n, c in zip(hh.station_name, hh.city)]
fig, ax = plt.subplots(figsize=(8.5, 5))
ax.barh(lab, hh.mean_excess, color=ps.RED)
for yy, (v, sh) in enumerate(zip(hh.mean_excess, hh.share_gt50)):
    ax.text(v + 1, yy, f"+{v:.0f}  ({sh * 100:.0f}% of days >50)", va="center", fontsize=8)
ax.set_xlabel("Mean AQI above own city's average (2024-2025)")
ax.set_title("Hyper-local hotspots: stations persistently worse than their city")
ax.set_xlim(0, hh.mean_excess.max() * 1.45)
ps.save(fig, "fig13_hotspots")
facts["top_hotspot"] = f"{hs.station_name.iloc[0]} ({hs.city.iloc[0]}): +{hs.mean_excess.iloc[0]:.0f}"

(config.TABLE_DIR / "anomaly_facts.json").write_text(json.dumps(facts, indent=2, default=str))
print(json.dumps(facts, indent=2, default=str))
print(pers.round(3).to_string())
print(hs.head(8).round(1).to_string())
spark.stop()
