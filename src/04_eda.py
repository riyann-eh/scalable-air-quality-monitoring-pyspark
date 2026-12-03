"""Step 4 - exploratory analysis with PySpark aggregations + matplotlib figures.

Figures (outputs/figures):
  fig01_network_growth      CPCB stations and hourly records per year
  fig02_city_ranking        mean AQI 2023-2025 + share of days by category (focus cities)
  fig03_monthly_heatmap     monthly mean AQI, focus cities, 2015-2025
  fig04_seasonality         monthly climatology of AQI
  fig05_diurnal             hour-of-day PM2.5 by season (Delhi, Mumbai, Bengaluru)
  fig06_trend_matched       annual PM2.5 at matched stations, 2019 vs 2025 (NCAP period)
  fig07_lockdown            PM2.5 / NO2 change, lockdown 2020 vs 2019 (matched stations)
  fig08_diwali              Delhi PM2.5 around Diwali, 2015-2025
  fig09_station_map         station mean PM2.5 in 2025 (all India)
  fig10_national_categories share of city-days per AQI category, all cities, by year
"""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pyspark.sql import functions as F

import config
import plot_style as ps
from spark_utils import get_spark

ps.setup()
spark = get_spark("04-eda", memory="12g")
hourly = spark.read.parquet(str(config.PROCESSED_DIR / "hourly"))
sd = spark.read.parquet(str(config.PROCESSED_DIR / "station_daily"))
cd = spark.read.parquet(str(config.PROCESSED_DIR / "city_daily"))
FOC = config.FOCUS_CITIES
facts = {}


def season_col(m):
    return (F.when(m.isin(12, 1, 2), "Winter (Dec-Feb)")
             .when(m.isin(3, 4, 5), "Pre-monsoon (Mar-May)")
             .when(m.isin(6, 7, 8, 9), "Monsoon (Jun-Sep)")
             .otherwise("Post-monsoon (Oct-Nov)"))


# ================================================================== fig01 network growth
dq = pd.read_csv(config.TABLE_DIR / "data_quality_by_year.csv")
fig, ax = plt.subplots(figsize=(7.5, 4))
ax.bar(dq.year, dq.stations, color=ps.TEAL)
ax.set_ylabel("Active CPCB stations")
ax.set_xticks(dq.year)
ax.set_xticklabels(dq.year, rotation=45)
ax2 = ax.twinx()
ax2.plot(dq.year, dq.rows / 1e6, color=ps.ORANGE, marker="o", lw=2.5)
ax2.set_ylabel("Clean hourly records (millions)", color=ps.ORANGE)
ax2.grid(False)
ax2.spines["right"].set_visible(True)
for x, s in zip(dq.year, dq.stations):
    ax.text(x, s + 8, str(s), ha="center", fontsize=9)
ax.set_title("India's continuous monitoring network grew 18x (2015-2025)")
ps.save(fig, "fig01_network_growth")
facts["stations_2015"], facts["stations_2025"] = int(dq.stations.iloc[0]), int(dq.stations.iloc[-1])

# ================================================================== fig02 city ranking + category share
recent = cd.filter(F.col("city").isin(FOC) & (F.col("year") >= 2023))
rank = recent.groupBy("city").agg(F.avg("aqi").alias("mean_aqi")).toPandas().sort_values("mean_aqi")
share = (recent.groupBy("city", "category").count().toPandas()
         .pivot(index="city", columns="category", values="count").fillna(0))
share = share.reindex(columns=ps.CAT_ORDER, fill_value=0)
share = share.div(share.sum(axis=1), axis=0) * 100
share = share.loc[rank.city]
share.to_csv(config.TABLE_DIR / "city_category_share_2023_2025.csv")
rank.to_csv(config.TABLE_DIR / "city_mean_aqi_2023_2025.csv", index=False)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.6]})
a1.barh(rank.city, rank.mean_aqi, color=[ps.CITY_COLORS[c] for c in rank.city])
for y, v in enumerate(rank.mean_aqi):
    a1.text(v + 3, y, f"{v:.0f}", va="center", fontsize=10)
a1.set_xlabel("Mean daily AQI (2023-2025)")
a1.set_title("City ranking")
left = np.zeros(len(share))
for cat in ps.CAT_ORDER:
    a2.barh(share.index, share[cat], left=left, color=ps.CAT_COLORS[cat], label=cat, edgecolor="white", lw=0.5)
    left += share[cat].values
a2.set_xlim(0, 100)
a2.set_xlabel("% of days")
a2.set_yticklabels([])
a2.set_title("Days by CPCB AQI category")
a2.legend(ncol=6, loc="upper center", bbox_to_anchor=(0.5, -0.14), fontsize=9)
fig.tight_layout()
ps.save(fig, "fig02_city_ranking")
facts["delhi_poor_or_worse_pct_2023_2025"] = round(float(share.loc["Delhi", ["Poor", "Very Poor", "Severe"]].sum()), 1)
facts["bengaluru_good_sat_pct_2023_2025"] = round(float(share.loc["Bengaluru", ["Good", "Satisfactory"]].sum()), 1)

# ================================================================== fig03 monthly heatmap
mon = (cd.filter(F.col("city").isin(FOC))
         .withColumn("ym", F.date_format("date", "yyyy-MM"))
         .groupBy("city", "ym").agg(F.avg("aqi").alias("aqi"), F.count("*").alias("n"))
         .filter("n >= 15").toPandas())
hm = mon.pivot(index="city", columns="ym", values="aqi").reindex(rank.city[::-1])
fig, ax = plt.subplots(figsize=(14, 4.6))
from matplotlib.colors import BoundaryNorm, ListedColormap  # noqa: E402
cmap = ListedColormap([ps.CAT_COLORS[c] for c in ps.CAT_ORDER])
norm = BoundaryNorm([0, 50, 100, 200, 300, 400, 500], cmap.N)
im = ax.imshow(hm.values, aspect="auto", cmap=cmap, norm=norm, interpolation="nearest")
ax.set_yticks(range(len(hm.index)))
ax.set_yticklabels(hm.index)
ticks = [i for i, c in enumerate(hm.columns) if c.endswith("-01")]
ax.set_xticks(ticks)
ax.set_xticklabels([hm.columns[i][:4] for i in ticks])
ax.grid(False)
cb = fig.colorbar(im, ax=ax, ticks=[25, 75, 150, 250, 350, 450], pad=0.01)
cb.ax.set_yticklabels(ps.CAT_ORDER, fontsize=9)
ax.set_title("Monthly mean AQI, 2015-2025: every winter the north turns red")
ps.save(fig, "fig03_monthly_heatmap")

# ================================================================== fig04 seasonality
clim = (cd.filter(F.col("city").isin(FOC)).withColumn("m", F.month("date"))
          .groupBy("city", "m").agg(F.avg("aqi").alias("aqi")).toPandas())
clim.to_csv(config.TABLE_DIR / "city_monthly_climatology.csv", index=False)
fig, ax = plt.subplots(figsize=(8, 4.6))
for c in rank.city[::-1]:
    d = clim[clim.city == c].sort_values("m")
    ax.plot(d.m, d.aqi, marker="o", ms=4, lw=2, color=ps.CITY_COLORS[c], label=c)
ax.axhspan(200, 500, color=ps.CAT_COLORS["Poor"], alpha=0.08)
ax.set_xticks(range(1, 13))
ax.set_xticklabels(list("JFMAMJJASOND"))
ax.set_ylabel("Mean AQI")
ax.set_title("Seasonal cycle: monsoon clean-out, winter build-up")
ax.legend(ncol=2, fontsize=9)
ps.save(fig, "fig04_seasonality")
dl = clim[clim.city == "Delhi"].set_index("m").aqi
facts["delhi_nov_vs_aug_ratio"] = round(float(dl[11] / dl[8]), 2)

# ================================================================== fig05 diurnal
diu = (hourly.filter((F.col("pollutant") == "PM2.5") & F.col("city").isin("Delhi", "Mumbai", "Bengaluru"))
             .withColumn("season", season_col(F.month("ts"))).withColumn("hr", F.hour("ts"))
             .groupBy("city", "season", "hr").agg(F.avg("value").alias("pm25")).toPandas())
diu.to_csv(config.TABLE_DIR / "diurnal_pm25.csv", index=False)
seasons = ["Winter (Dec-Feb)", "Post-monsoon (Oct-Nov)", "Pre-monsoon (Mar-May)", "Monsoon (Jun-Sep)"]
scol = dict(zip(seasons, [ps.NAVY, ps.ORANGE, ps.GOLD, ps.TEAL]))
fig, axes = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
for ax, c in zip(axes, ["Delhi", "Mumbai", "Bengaluru"]):
    for s in seasons:
        d = diu[(diu.city == c) & (diu.season == s)].sort_values("hr")
        ax.plot(d.hr, d.pm25, lw=2.2, color=scol[s], label=s)
    ax.axhline(60, color=ps.RED, ls="--", lw=1)
    ax.set_title(c)
    ax.set_xticks([0, 6, 12, 18, 23])
    ax.set_xlabel("Hour of day (IST)")
axes[0].set_ylabel("PM2.5 (ug/m3)")
axes[0].text(0.3, 63, "NAAQS 24-h limit (60)", color=ps.RED, fontsize=8)
axes[2].legend(fontsize=8, loc="upper right")
fig.suptitle("Night-time inversion traps PM2.5; afternoon mixing dilutes it", fontweight="bold")
fig.tight_layout()
ps.save(fig, "fig05_diurnal")

# ================================================================== fig06 matched-station trend
ann = (sd.filter(F.col("PM25").isNotNull())
         .groupBy("station_id", "city", "year").agg(F.avg("PM25").alias("pm25"), F.count("*").alias("days"))
         .filter("days >= 240"))                                    # >= ~2/3 annual coverage
annp = ann.toPandas()
annp["year"] = annp["year"].astype(int)
annp.to_csv(config.TABLE_DIR / "station_annual_pm25.csv", index=False)
base, last = 2019, 2025
both = set(annp[annp.year == base].station_id) & set(annp[annp.year == last].station_id)
m = annp[annp.station_id.isin(both)]
nat = m.groupby("year").pm25.mean()
nat_n = m.groupby("year").station_id.nunique()
city_tr = m[m.city.isin(FOC)].pivot_table(index="city", columns="year", values="pm25", aggfunc="mean")
city_tr["pct_chg"] = (city_tr[last] / city_tr[base] - 1) * 100
city_tr["n_stations"] = m[m.city.isin(FOC) & (m.year == last)].groupby("city").station_id.nunique()
city_tr.to_csv(config.TABLE_DIR / "matched_trend_2019_2025.csv")
facts["matched_stations_2019_2025"] = len(both)
facts["national_matched_pm25_2019"] = round(float(nat[base]), 1)
facts["national_matched_pm25_2025"] = round(float(nat[last]), 1)
facts["national_matched_pct_chg"] = round(float((nat[last] / nat[base] - 1) * 100), 1)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw={"width_ratios": [1.2, 1]})
yrs = list(range(base, last + 1))
a1.plot(yrs, [nat.get(y, np.nan) for y in yrs], color=ps.NAVY, lw=3, marker="o", label=f"All {len(both)} matched stations")
for c in ["Delhi", "Patna", "Lucknow", "Kolkata", "Mumbai", "Bengaluru"]:
    if c in city_tr.index:
        a1.plot(yrs, [city_tr.loc[c].get(y, np.nan) for y in yrs], color=ps.CITY_COLORS[c], lw=1.6, alpha=0.9, label=c)
a1.axhline(40, color=ps.RED, ls="--", lw=1)
a1.text(base, 42, "NAAQS annual limit (40)", color=ps.RED, fontsize=8)
a1.axvspan(2019.95, 2020.6, color="grey", alpha=0.12)
a1.text(2020.05, a1.get_ylim()[1] * 0.95, "COVID", fontsize=8, color=ps.GREY)
a1.set_ylabel("Annual mean PM2.5 (ug/m3)")
a1.set_title("Matched-station PM2.5 trend under NCAP")
a1.legend(fontsize=8, ncol=2)
ct = city_tr.dropna(subset=["pct_chg"]).sort_values("pct_chg")
a2.barh(ct.index, ct.pct_chg, color=[ps.TEAL if v < 0 else ps.RED for v in ct.pct_chg])
for y, (v, n) in enumerate(zip(ct.pct_chg, ct.n_stations)):
    a2.text(1, y, f"{v:+.0f}%  (n={int(n)})", va="center", ha="left", fontsize=9)
a2.axvline(0, color="black", lw=0.8)
a2.axvline(-40, color=ps.GOLD, ls=":", lw=1.5)
a2.text(-40.5, -0.9, "NCAP target -40%", fontsize=8, color="#9A7D0A", ha="right")
a2.set_xlim(min(-45, ct.pct_chg.min() - 3), 16)
a2.set_ylim(-1.3, len(ct) - 0.5)
a2.set_xlabel(f"PM2.5 change {base} -> {last} (%)")
a2.set_title("City change, same stations only (n = stations)")
fig.tight_layout()
ps.save(fig, "fig06_trend_matched")

# ================================================================== fig07 lockdown natural experiment
lk = (sd.withColumn("md", F.date_format("date", "MM-dd"))
        .filter((F.col("md") >= "03-25") & (F.col("md") <= "05-31") & F.col("year").isin(2019, 2020))
        .groupBy("station_id", "city", "year").agg(F.avg("PM25").alias("PM25"), F.avg("NO2").alias("NO2"),
                                                  F.count("PM25").alias("n")).filter("n >= 45").toPandas())
lk["year"] = lk["year"].astype(int)
st2 = lk.groupby("station_id").year.nunique()
lk = lk[lk.station_id.isin(st2[st2 == 2].index)]
res = []
for p in ["PM25", "NO2"]:
    pv = lk.pivot_table(index="station_id", columns="year", values=p).dropna()
    res.append(("All matched", p, (pv[2020].mean() / pv[2019].mean() - 1) * 100, len(pv)))
    for c in FOC:
        ids = lk[lk.city == c].station_id.unique()
        q = pv[pv.index.isin(ids)]
        if len(q) >= 1:
            res.append((c, p, (q[2020].mean() / q[2019].mean() - 1) * 100, len(q)))
lkr = pd.DataFrame(res, columns=["city", "pollutant", "pct_chg", "n_stations"])
lkr.to_csv(config.TABLE_DIR / "lockdown_2020_vs_2019.csv", index=False)
facts["lockdown_pm25_pct"] = round(float(lkr.query("city=='All matched' and pollutant=='PM25'").pct_chg.iloc[0]), 1)
facts["lockdown_no2_pct"] = round(float(lkr.query("city=='All matched' and pollutant=='NO2'").pct_chg.iloc[0]), 1)
facts["lockdown_matched_stations"] = int(lkr.query("city=='All matched' and pollutant=='PM25'").n_stations.iloc[0])

pv = lkr.pivot(index="city", columns="pollutant", values="pct_chg").dropna()
order = ["All matched"] + [c for c in pv.drop("All matched").sort_values("PM25").index]
pv = pv.loc[order]
fig, ax = plt.subplots(figsize=(8, 4.6))
y = np.arange(len(pv))
ax.barh(y - 0.2, pv.PM25, 0.4, color=ps.NAVY, label="PM2.5")
ax.barh(y + 0.2, pv.NO2, 0.4, color=ps.ORANGE, label="NO2 (traffic tracer)")
ax.set_yticks(y)
ax.set_yticklabels(pv.index)
ax.invert_yaxis()
ax.axvline(0, color="black", lw=0.8)
ax.set_xlabel("Change, 25 Mar-31 May 2020 vs same window 2019 (%)")
ax.set_title("Lockdown as a natural experiment: what human activity adds")
ax.legend(loc="lower right")
ps.save(fig, "fig07_lockdown")

# ================================================================== fig08 Diwali
DIWALI = {2015: "2015-11-11", 2016: "2016-10-30", 2017: "2017-10-19", 2018: "2018-11-07", 2019: "2019-10-27",
          2020: "2020-11-14", 2021: "2021-11-04", 2022: "2022-10-24", 2023: "2023-11-12", 2024: "2024-10-31",
          2025: "2025-10-20"}
dd = cd.filter(F.col("city") == "Delhi").select("date", "PM25", "aqi").toPandas()
dd["date"] = pd.to_datetime(dd["date"])
rows = []
for yv, ds in DIWALI.items():
    d0 = pd.Timestamp(ds)
    w = dd[(dd.date >= d0 - pd.Timedelta(days=10)) & (dd.date <= d0 + pd.Timedelta(days=10))].copy()
    w["rel"] = (w.date - d0).dt.days
    w["year"] = yv
    rows.append(w)
dw = pd.concat(rows)
dw.to_csv(config.TABLE_DIR / "delhi_diwali_window.csv", index=False)
fig, ax = plt.subplots(figsize=(8, 4.6))
cm = plt.get_cmap("viridis", len(DIWALI))
for k, yv in enumerate(DIWALI):
    d = dw[dw.year == yv].sort_values("rel")
    ax.plot(d.rel, d.PM25, color=cm(k), lw=2 if yv >= 2024 else 1.1, alpha=1 if yv >= 2024 else 0.7, label=str(yv))
mean_curve = dw.groupby("rel").PM25.mean()
ax.plot(mean_curve.index, mean_curve.values, color="black", lw=3, ls="--", label="mean")
ax.axvline(0, color=ps.RED, lw=1)
ax.set_xticks(range(-10, 11, 2))
ax.text(0.2, ax.get_ylim()[1] * 0.93, "Diwali", color=ps.RED)
ax.set_xlabel("Days relative to Diwali")
ax.set_ylabel("Delhi city mean PM2.5 (ug/m3)")
ax.set_title("Delhi: Diwali night lands on top of the stubble-burning season")
ax.legend(ncol=4, fontsize=8)
ps.save(fig, "fig08_diwali")
pre = dw[dw.rel.between(-7, -1)].groupby("year").PM25.mean()
post = dw[dw.rel.between(1, 2)].groupby("year").PM25.mean()
facts["delhi_diwali_post_vs_pre_pct_mean"] = round(float(((post / pre - 1) * 100).mean()), 1)

# ================================================================== fig09 station map 2025
mp = (sd.filter((F.col("year") == 2025) & F.col("PM25").isNotNull())
        .groupBy("station_id", "city", "latitude", "longitude").agg(F.avg("PM25").alias("pm25"),
                                                                    F.count("*").alias("days"))
        .filter("days >= 120 and latitude is not null").toPandas())
mp.to_csv(config.TABLE_DIR / "station_pm25_2025.csv", index=False)
fig, ax = plt.subplots(figsize=(6.5, 7.2))
sc = ax.scatter(mp.longitude, mp.latitude, c=mp.pm25, cmap="RdYlGn_r", vmin=15, vmax=110, s=26,
                edgecolor="black", lw=0.3)
cb = fig.colorbar(sc, ax=ax, shrink=0.7, pad=0.02)
cb.set_label("Annual mean PM2.5, 2025 (ug/m3)")
ax.set_aspect("equal")
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")
offsets = {"Bengaluru": (-62, -12), "Chennai": (6, 4), "Pune": (6, -10), "Mumbai": (-50, 6)}
for c in FOC + ["Byrnihat"]:
    q = mp[mp.city == c]
    if len(q):
        lab = f"{c} ({q.pm25.mean():.0f})"
        ax.annotate(lab, (q.longitude.mean(), q.latitude.mean()), xytext=offsets.get(c, (6, 4)),
                    textcoords="offset points", fontsize=8, fontweight="bold")
top = mp.sort_values("pm25", ascending=False).head(5)[["city", "pm25"]]
facts["top5_stations_2025"] = [(r.city, round(r.pm25, 1)) for r in top.itertuples()]
ax.set_title(f"{len(mp)} CPCB stations, 2025 annual PM2.5\n(Delhi-NCR and industrial Byrnihat stand out)",
             fontsize=11)
ps.save(fig, "fig09_station_map")
facts["stations_on_map_2025"] = len(mp)
facts["stations_2025_above_naaqs_40"] = int((mp.pm25 > 40).sum())
facts["stations_2025_above_who_5"] = int((mp.pm25 > 5).sum())

# ================================================================== fig10 national category share by year
ny = (cd.groupBy("year", "category").count().toPandas()
        .pivot(index="year", columns="category", values="count").fillna(0).reindex(columns=ps.CAT_ORDER, fill_value=0))
ny = ny.div(ny.sum(axis=1), axis=0) * 100
ny.index = ny.index.astype(int)
ny = ny.sort_index()
ny.to_csv(config.TABLE_DIR / "national_category_share_by_year.csv")
fig, ax = plt.subplots(figsize=(8, 4.3))
bottom = np.zeros(len(ny))
for cat in ps.CAT_ORDER:
    ax.bar(ny.index, ny[cat], bottom=bottom, color=ps.CAT_COLORS[cat], label=cat, edgecolor="white", lw=0.4)
    bottom += ny[cat].values
ax.set_xticks(ny.index)
ax.set_ylabel("% of city-days")
ax.set_ylim(0, 100)
ax.set_title("All monitored cities: share of days in each AQI category")
ax.legend(ncol=6, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.1))
ps.save(fig, "fig10_national_categories")
facts["national_poor_or_worse_pct_2025"] = round(float(ny.loc[2025, ["Poor", "Very Poor", "Severe"]].sum()), 1)

(config.TABLE_DIR / "eda_facts.json").write_text(json.dumps(facts, indent=2))
print(json.dumps(facts, indent=2))
print(city_tr.round(1).to_string())
print(lkr.round(1).to_string())
spark.stop()
