"""Step 3 - CPCB NAQI at station-day and city-day level (PySpark).

Averaging rules (CPCB NAQI 2014):
  * PM2.5, PM10, NO2, SO2, NH3 : 24-hour (calendar-day) mean, valid if >= 16 hourly values
  * CO, O3                     : maximum of the running 8-hour mean within the day,
                                 each 8-h window valid if >= 6 hourly values
  * AQI = max(sub-indices), reported only if >= 3 pollutants are available and one of them is
    PM2.5 or PM10.
City AQI = mean of station AQIs in the city on that day (as in CPCB daily bulletins).

Outputs : processed/station_daily, processed/city_daily, tables/aqi_validation.json
"""
import json
import sys
import time

import pandas as pd
from pyspark.sql import Window
from pyspark.sql import functions as F

import config
from aqi import category, category_rank, sub_index
from spark_utils import get_spark

t0 = time.time()
spark = get_spark("03-aqi", memory="12g", shuffle_partitions=128)
h = spark.read.parquet(str(config.PROCESSED_DIR / "hourly"))
meta = h.select("station_id", "station_name", "city", "state", "latitude", "longitude").dropDuplicates(["station_id"])

h = h.withColumn("date", F.to_date("ts"))

# ------------------------------------------------------------------ 24-h pollutants
d24 = (h.filter(F.col("pollutant").isin("PM2.5", "PM10", "NO2", "SO2", "NH3"))
        .groupBy("station_id", "date", "pollutant")
        .agg(F.avg("value").alias("conc"), F.count("*").alias("n"))
        .filter("n >= 16").drop("n"))

# ------------------------------------------------------------------ 8-h running mean pollutants
w8 = (Window.partitionBy("station_id", "pollutant")
      .orderBy(F.col("ts").cast("timestamp").cast("long"))
      .rangeBetween(-7 * 3600, 0))
d8 = (h.filter(F.col("pollutant").isin("CO", "O3"))
       .withColumn("m8", F.avg("value").over(w8))
       .withColumn("n8", F.count("value").over(w8))
       .filter("n8 >= 6")
       .groupBy("station_id", "date", "pollutant")
       .agg(F.max("m8").alias("conc")))

long = d24.unionByName(d8)
POLS = ["PM2.5", "PM10", "NO2", "SO2", "NH3", "CO", "O3"]
wide = long.groupBy("station_id", "date").pivot("pollutant", POLS).agg(F.first("conc"))
safe = {p: p.replace(".", "") for p in POLS}             # PM2.5 -> PM25 (dots break column refs)
for p, s in safe.items():
    wide = wide.withColumnRenamed(p, s)

for p, s in safe.items():
    wide = wide.withColumn(f"si_{s}", sub_index(p, F.col(s)))
si_cols = [f"si_{s}" for s in safe.values()]

n_avail = sum(F.when(F.col(c).isNotNull(), 1).otherwise(0) for c in si_cols)
has_pm = F.col("si_PM25").isNotNull() | F.col("si_PM10").isNotNull()
aqi = F.greatest(*[F.col(c) for c in si_cols])
dominant = F.when(F.lit(False), None)
for p, s in safe.items():
    dominant = dominant.when(F.col(f"si_{s}") == aqi, F.lit(p))

sd = (wide.withColumn("n_pollutants", n_avail)
          .withColumn("aqi", F.when((F.col("n_pollutants") >= 3) & has_pm, F.round(aqi, 0)))
          .withColumn("dominant", F.when(F.col("aqi").isNotNull(), dominant))
          .withColumn("category", category(F.col("aqi")))
          .join(F.broadcast(meta), "station_id", "left")
          .withColumn("year", F.year("date")))
VALIDATE_ONLY = "--validate-only" in sys.argv          # reuse existing outputs, rerun validation only
if not VALIDATE_ONLY:
    sd.write.mode("overwrite").partitionBy("year").parquet(str(config.PROCESSED_DIR / "station_daily"))
sd = spark.read.parquet(str(config.PROCESSED_DIR / "station_daily"))

# ------------------------------------------------------------------ city-day
conc_cols = list(safe.values())
cd = (sd.filter(F.col("aqi").isNotNull())
        .groupBy("state", "city", "date")
        .agg(F.round(F.avg("aqi"), 1).alias("aqi"),
             F.max("aqi").alias("aqi_worst_station"),
             F.countDistinct("station_id").alias("n_stations"),
             *[F.round(F.avg(c), 2).alias(c) for c in conc_cols],
             F.mode("dominant").alias("dominant"))
        .withColumn("category", category(F.col("aqi")))
        .withColumn("cat_rank", category_rank(F.col("aqi")))
        .withColumn("year", F.year("date")))
if not VALIDATE_ONLY:
    cd.write.mode("overwrite").parquet(str(config.PROCESSED_DIR / "city_daily"))
cd = spark.read.parquet(str(config.PROCESSED_DIR / "city_daily"))

# ------------------------------------------------------------------ validation vs official CPCB AQI
# (file uses nanosecond timestamps which Spark 3.5 cannot read -> load the 3 needed columns via pandas)
# The official file holds CPCB's *hourly* running AQI (raw, unvalidated, values up to 900).
# Fair daily comparison: cap at the NAQI ceiling of 500, average the hours with >= 16 valid values.
_hours = [f"{x:02d}:00:00" for x in range(24)]
_o = pd.read_parquet(config.VONTER_DIR / "cpcb-aqi.parquet", columns=["Station ID", "Date"] + _hours)
_v = _o[_hours].astype("float64").clip(upper=500)
_o = pd.DataFrame({"station_id": _o["Station ID"].astype(str), "date": _o["Date"].dt.date,
                   "aqi_official": _v.mean(axis=1), "n_hours": _v.notna().sum(axis=1)})
_o = _o[_o.n_hours >= 16].drop(columns="n_hours")
off = spark.createDataFrame(_o)
j = (sd.filter(F.col("aqi").isNotNull()).select("station_id", "date", "aqi")
       .join(off, ["station_id", "date"])
       .withColumn("cat_me", category_rank(F.col("aqi")))
       .withColumn("cat_off", category_rank(F.col("aqi_official"))))
v = j.agg(F.count("*").alias("n"), F.corr("aqi", "aqi_official").alias("pearson_r"),
          F.avg(F.abs(F.col("aqi") - F.col("aqi_official"))).alias("mae"),
          F.expr("percentile_approx(abs(aqi - aqi_official), 0.5)").alias("median_abs_err"),
          F.avg((F.col("cat_me") == F.col("cat_off")).cast("int")).alias("category_exact_match"),
          F.avg((F.abs(F.col("cat_me") - F.col("cat_off")) <= 1).cast("int")).alias("category_within_one")).first().asDict()

summary = {
    "station_days_total": sd.count(),
    "station_days_with_aqi": sd.filter("aqi is not null").count(),
    "city_days": cd.count(),
    "cities_with_aqi": cd.select("city").distinct().count(),
    "validation_vs_cpcb_official_2017_2023": {k: (round(x, 4) if isinstance(x, float) else x) for k, x in v.items()},
    "runtime_sec": round(time.time() - t0, 1),
}
(config.TABLE_DIR / "aqi_summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
cd.filter(F.col("city").isin(config.FOCUS_CITIES)).groupBy("city").agg(
    F.count("*").alias("days"), F.min("date"), F.max("date"), F.round(F.avg("aqi"), 1).alias("mean_aqi")
).orderBy("mean_aqi").show()
spark.stop()
