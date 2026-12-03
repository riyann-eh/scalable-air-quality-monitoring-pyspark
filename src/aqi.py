"""CPCB National Air Quality Index (NAQI, 2014) as Spark column expressions."""
from pyspark.sql import Column
from pyspark.sql import functions as F

import config


def _segments(pollutant):
    """Make breakpoints contiguous: (C_lo, C_hi, I_lo, I_hi) with C_lo = previous C_hi.
    CPCB tables list integer ranges (0-30, 31-60 ...); real concentrations are continuous,
    so a value of 30.5 must fall in a segment rather than a gap."""
    segs, prev_c, prev_i = [], 0.0, 0.0
    for _, c_hi, _, i_hi in config.NAQI_BREAKPOINTS[pollutant]:
        segs.append((prev_c, float(c_hi), prev_i, float(i_hi)))
        prev_c, prev_i = float(c_hi), float(i_hi)
    return segs


def sub_index(pollutant: str, conc: Column) -> Column:
    """I = (I_hi - I_lo) / (C_hi - C_lo) * (C - C_lo) + I_lo, capped at 500."""
    segs = _segments(pollutant)
    expr = F.when(conc.isNull(), F.lit(None))
    for c_lo, c_hi, i_lo, i_hi in segs:
        expr = expr.when(conc <= c_hi, (i_hi - i_lo) / (c_hi - c_lo) * (conc - c_lo) + i_lo)
    return expr.otherwise(F.lit(500.0))


def category(aqi: Column) -> Column:
    expr = F.when(aqi.isNull(), F.lit(None))
    for lo, hi, name in config.AQI_CATEGORIES:
        expr = expr.when(aqi <= hi + 0.999, F.lit(name))
    return expr.otherwise(F.lit("Severe"))


def category_rank(aqi: Column) -> Column:
    """0 = Good ... 5 = Severe."""
    expr = F.when(aqi.isNull(), F.lit(None))
    for k, (lo, hi, _) in enumerate(config.AQI_CATEGORIES):
        expr = expr.when(aqi <= hi + 0.999, F.lit(k))
    return expr.otherwise(F.lit(5))


def category_py(aqi):
    if aqi is None:
        return None
    for lo, hi, name in config.AQI_CATEGORIES:
        if aqi <= hi + 0.999:
            return name
    return "Severe"
