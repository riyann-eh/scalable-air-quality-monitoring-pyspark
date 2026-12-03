"""Step 8 - scalability benchmark on one laptop (8 logical cores, 24 GB RAM).

Workload = the core monitoring query: hourly readings -> station-day 24-h means for every pollutant
           (group-by over station, day, pollutant) -> CPCB sub-index -> station-day max.
  (a) data scaling : 1, 2, 4, 8, 11 years of data (2025 backwards), 8 cores
  (b) core scaling : 1, 2, 4, 8 cores on the full 137 M rows
Each configuration runs in a fresh Spark session; time = wall clock of a full write to Parquet.
Output: tables/benchmark.json, figures/fig20_scalability.png
"""
import json
import shutil
import time

import matplotlib.pyplot as plt
from pyspark.sql import functions as F

import config
import plot_style as ps
from aqi import sub_index
from spark_utils import get_spark

ps.setup()
OUT = config.RUNTIME_DIR / "benchmark_output"


def workload(spark, years):
    h = spark.read.parquet(str(config.PROCESSED_DIR / "hourly")).filter(F.col("year") >= 2026 - years)
    n = h.count()
    t = time.time()
    d = (h.groupBy("station_id", F.to_date("ts").alias("date"), "pollutant")
          .agg(F.avg("value").alias("conc"), F.count("*").alias("n")).filter("n >= 16"))
    expr = F.lit(None).cast("double")
    for p in ("PM2.5", "PM10", "NO2", "SO2", "NH3", "CO", "O3"):
        expr = F.when(F.col("pollutant") == p, sub_index(p, F.col("conc"))).otherwise(expr)
    res = d.withColumn("si", expr).groupBy("station_id", "date").agg(F.max("si").alias("aqi"))
    res.write.mode("overwrite").parquet(str(OUT))
    return n, time.time() - t


runs = []
for cores, years in [(8, 1), (8, 2), (8, 4), (8, 8), (8, 11), (4, 11), (2, 11), (1, 11)]:
    spark = get_spark(f"bench-{cores}-{years}", cores=str(cores), memory="10g", shuffle_partitions=max(8, cores * 4))
    workload(spark, 1) if not runs else None          # JVM warm-up on the first session
    n, sec = workload(spark, years)
    spark.stop()
    runs.append({"cores": cores, "years": years, "rows": n, "seconds": round(sec, 1),
                 "rows_per_sec": round(n / sec)})
    print(runs[-1])
shutil.rmtree(OUT, ignore_errors=True)

data_scale = [r for r in runs if r["cores"] == 8]
core_scale = sorted([r for r in runs if r["years"] == 11], key=lambda r: r["cores"])
t1 = core_scale[0]["seconds"]
for r in core_scale:
    r["speedup"] = round(t1 / r["seconds"], 2)
bench = {"data_scaling": data_scale, "core_scaling": core_scale,
         "machine": "Windows laptop, 8 logical cores, 24 GB RAM, Spark 3.5.5 local mode"}
(config.TABLE_DIR / "benchmark.json").write_text(json.dumps(bench, indent=2))

fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
a1.plot([r["rows"] / 1e6 for r in data_scale], [r["seconds"] for r in data_scale], marker="o", color=ps.NAVY, lw=2.5)
for r in data_scale:
    a1.annotate(f"{r['years']} y", (r["rows"] / 1e6, r["seconds"]), xytext=(4, -12), textcoords="offset points", fontsize=8)
a1.set_xlabel("Hourly records processed (millions)")
a1.set_ylabel("Wall-clock time (s)")
a1.set_ylim(0, max(r["seconds"] for r in data_scale) * 1.25)
a1.set_title("Data scaling: 5x more rows, 2x the time")
a2.plot([r["cores"] for r in core_scale], [r["speedup"] for r in core_scale], marker="o", color=ps.ORANGE, lw=2.5,
        label="Measured")
a2.plot([1, 8], [1, 8], ls="--", color=ps.GREY, label="Ideal (linear)")
a2.set_xticks([1, 2, 4, 8])
a2.set_xlabel("CPU cores (Spark local[n])")
a2.set_ylabel("Speed-up vs 1 core")
a2.set_title(f"Core scaling on {core_scale[-1]['rows'] / 1e6:.0f} M rows")
a2.legend(fontsize=9)
fig.tight_layout()
ps.save(fig, "fig20_scalability")
print(json.dumps(bench, indent=2))
