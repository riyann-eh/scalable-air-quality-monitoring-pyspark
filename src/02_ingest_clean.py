"""Step 2 - PySpark ingest + cleaning.

Inputs : XKDR hourly long-format Parquet (2015-2024) + Vonter 15-minute wide Parquet (2025)
Output : X:/aq_data/processed/hourly   (station-hour-pollutant, partitioned by year)
         outputs/tables/data_quality_*.csv

Cleaning rules (each counted in the data-quality report)
  R1  keep CPCB CAAQM stations only and the 7 NAQI pollutants
  R2  drop null / negative values; drop PM values == 0 (instrument off)
  R3  drop physically implausible values (config.PLAUSIBLE_MAX)
  R4  de-duplicate (station, pollutant, hour)
  R5  drop "flat-line" runs: the same value repeated for >= 24 consecutive hours (stuck sensor)
"""
import json
import time

from pyspark.sql import Window
from pyspark.sql import functions as F

import config
from spark_utils import get_spark

POLLUTANTS = ["PM2.5", "PM10", "NO2", "SO2", "CO", "O3", "NH3"]
VONTER_COLS = {"PM2.5": "PM2.5 (µg/m³)", "PM10": "PM10 (µg/m³)", "NO2": "NO2 (µg/m³)",
               "SO2": "SO2 (µg/m³)", "CO": "CO (mg/m³)", "O3": "Ozone (µg/m³)", "NH3": "NH3 (µg/m³)"}

t0 = time.time()
spark = get_spark("02-ingest-clean", memory="12g", shuffle_partitions=128)
dq = {}

# ------------------------------------------------------------------ station metadata
stations = (spark.read.parquet(str(config.XKDR_DIR / "stations.parquet"))
            .filter("source = 'cpcb_caaqm'")
            .select("station_id", F.col("station_name").alias("m_station"),
                    F.col("state_name").alias("m_state"), F.col("city_name").alias("m_city"),
                    "latitude", "longitude"))

# ------------------------------------------------------------------ A. XKDR 2015-2024
xk = spark.read.option("basePath", str(config.XKDR_DIR / "measurements")) \
    .parquet(str(config.XKDR_DIR / "measurements"))
dq["xkdr_rows_raw_2015_2026"] = xk.count()
xk = (xk.filter((F.col("source") == "cpcb_caaqm") & (F.col("year") <= 2024))
        .withColumn("pollutant", F.when(F.col("parameter_name") == "Ozone", "O3")
                    .otherwise(F.col("parameter_name")))
        .filter(F.col("pollutant").isin(POLLUTANTS))
        .select("station_id", "station_name", F.col("state_name").alias("state"),
                F.col("city_name").alias("city"), "pollutant",
                F.date_trunc("hour", "collected_at").cast("timestamp_ntz").alias("ts"), "value"))

# ------------------------------------------------------------------ B. Vonter 2025 (wide 15-min -> long hourly)
vo = spark.read.parquet(str(config.VONTER_DIR / "cpcb-air-quality-2025.parquet"))
dq["vonter_rows_raw_15min_2025"] = vo.count()
stack_expr = "stack({n}, {pairs}) as (pollutant, value)".format(
    n=len(VONTER_COLS), pairs=", ".join(f"'{p}', `{c}`" for p, c in VONTER_COLS.items()))
vo = (vo.select(F.col("Station ID").alias("station_id"), F.col("Station Name").alias("station_name"),
                F.col("State").alias("state"), F.col("City").alias("city"),
                # labelled UTC but values are IST wall-clock (verified against XKDR: r = 1.0)
                F.date_trunc("hour", F.col("Timestamp")).cast("timestamp_ntz").alias("ts"),
                F.expr(stack_expr))
        .filter(F.col("value").isNotNull())
        .groupBy("station_id", "station_name", "state", "city", "pollutant", "ts")
        .agg(F.avg("value").alias("value")))

raw = xk.unionByName(vo)
dq["R1_rows_cpcb_7_pollutants_hourly"] = raw.count()

# ------------------------------------------------------------------ harmonise station names via metadata
raw = (raw.join(F.broadcast(stations), "station_id", "left")
          .select("station_id",
                  F.coalesce("m_station", "station_name").alias("station_name"),
                  F.coalesce("m_state", "state").alias("state"),
                  F.coalesce("m_city", "city").alias("city"),
                  "latitude", "longitude", "pollutant", "ts", "value"))

# ------------------------------------------------------------------ R2 / R3 validity
max_map = F.create_map(*[x for p, m in config.PLAUSIBLE_MAX.items() for x in (F.lit(p), F.lit(float(m)))])
c = raw.filter(F.col("value").isNotNull() & ~F.isnan("value") & (F.col("value") >= 0))
c = c.filter(~((F.col("pollutant").isin("PM2.5", "PM10")) & (F.col("value") == 0)))
dq["R2_after_null_negative_zero"] = c.count()
c = c.filter(F.col("value") <= max_map[F.col("pollutant")])
dq["R3_after_implausible"] = c.count()

# ------------------------------------------------------------------ R4 de-duplicate
c = c.dropDuplicates(["station_id", "pollutant", "ts"])
dq["R4_after_dedup"] = c.count()

# ------------------------------------------------------------------ R5 flat-line (stuck sensor) removal
w = Window.partitionBy("station_id", "pollutant").orderBy("ts")
c = (c.withColumn("chg", F.when(F.lag("value").over(w) == F.col("value"), 0).otherwise(1))
      .withColumn("run_id", F.sum("chg").over(w))
      .withColumn("run_len", F.count("*").over(Window.partitionBy("station_id", "pollutant", "run_id"))))
flat = c.filter("run_len >= 24")
dq["R5_flatline_rows_removed"] = flat.count()
c = c.filter("run_len < 24").drop("chg", "run_id", "run_len")

c = c.withColumn("year", F.year("ts"))
(c.repartition("year").sortWithinPartitions("station_id", "pollutant", "ts")
  .write.mode("overwrite").partitionBy("year").parquet(str(config.PROCESSED_DIR / "hourly")))

# ------------------------------------------------------------------ data-quality report
h = spark.read.parquet(str(config.PROCESSED_DIR / "hourly"))
dq["final_clean_rows"] = h.count()
dq["final_stations"] = h.select("station_id").distinct().count()
dq["final_cities"] = h.select("city").distinct().count()
dq["final_states"] = h.select("state").distinct().count()
dq["date_min"], dq["date_max"] = [str(x) for x in h.agg(F.min("ts"), F.max("ts")).first()]
dq["runtime_sec"] = round(time.time() - t0, 1)

by_year = (h.groupBy("year").agg(F.count("*").alias("rows"),
                                 F.countDistinct("station_id").alias("stations"),
                                 F.countDistinct("city").alias("cities"))
           .orderBy("year").toPandas())
by_year.to_csv(config.TABLE_DIR / "data_quality_by_year.csv", index=False)

by_pol = h.groupBy("pollutant").agg(F.count("*").alias("rows"),
                                    F.countDistinct("station_id").alias("stations")).toPandas()
by_pol.to_csv(config.TABLE_DIR / "data_quality_by_pollutant.csv", index=False)

(config.TABLE_DIR / "data_quality_summary.json").write_text(json.dumps(dq, indent=2))
print(json.dumps(dq, indent=2))
print(by_year.to_string())
print(by_pol.to_string())
spark.stop()
