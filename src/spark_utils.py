"""Spark session factory that works on a Windows laptop."""
import os
import sys

from config import HADOOP_HOME, SPARK_TMP

os.environ.setdefault("HADOOP_HOME", str(HADOOP_HOME))
os.environ["PATH"] = str(HADOOP_HOME / "bin") + os.pathsep + os.environ["PATH"]
os.environ.setdefault("JAVA_HOME", r"C:\Program Files\Java\jre1.8.0_441")
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from pyspark.sql import SparkSession  # noqa: E402


def get_spark(app="AQ-EarlyWarning", cores="*", memory="10g", shuffle_partitions=64):
    spark = (
        SparkSession.builder.appName(app)
        .master(f"local[{cores}]")
        .config("spark.driver.memory", memory)
        .config("spark.sql.shuffle.partitions", shuffle_partitions)
        .config("spark.local.dir", str(SPARK_TMP))
        # All source timestamps are naive Indian Standard Time. Running the session in UTC means
        # Spark never shifts wall-clock values (Vonter's "UTC" label is really IST, verified).
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.parquet.int96RebaseModeInRead", "CORRECTED")
        .config("spark.sql.parquet.datetimeRebaseModeInRead", "CORRECTED")
        .config("spark.sql.adaptive.enabled", "true")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark
