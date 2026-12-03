"""Builds data/data.js for the dashboard from the project's outputs/tables folder.
Usage:  python export_data.py [path_to_outputs_tables]
Default path: ../outputs/tables  (dashboard folder placed inside the project folder)."""
import json, sys, os
import numpy as np, pandas as pd

T = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "outputs", "tables")
J = lambda n: json.load(open(os.path.join(T, n), encoding="utf-8"))
C = lambda n: pd.read_csv(os.path.join(T, n))
r = lambda v, d=1: None if pd.isna(v) else round(float(v), d)

dq, aq, bm, ew, eda = J("data_quality_summary.json"), J("aqi_summary.json"), J("benchmark.json"), J("early_warning_facts.json"), J("eda_facts.json")
gbt = ew["alert_evaluation_test_2024_2025"]["GBT early-warning (forecast>=184)"]
mr = C("model_results_focus.csv")
g1 = mr[(mr.horizon == 1) & (mr.model == "GBT (full)")].iloc[0]

facts = dict(
    readings=dq["final_clean_rows"], stations=dq["final_stations"], cities=dq["final_cities"], states=dq["final_states"],
    r=aq["validation_vs_cpcb_official_2017_2023"]["pearson_r"], within1=aq["validation_vs_cpcb_official_2017_2023"]["category_within_one"] * 100,
    val_n=aq["validation_vs_cpcb_official_2017_2023"]["n"], rmse=float(g1.RMSE), mae=float(g1.MAE), r2=float(g1.R2),
    hit=gbt["hit_rate"] * 100, onset=gbt["onset_capture"] * 100, far=gbt["false_alarm_ratio"] * 100,
    matched=eda["national_matched_pct_chg"], matched_n=eda["matched_stations_2019_2025"], lock_pm=eda["lockdown_pm25_pct"], lock_no2=eda["lockdown_no2_pct"],
    lock_n=eda["lockdown_matched_stations"], diwali=eda["delhi_diwali_post_vs_pre_pct_mean"], delhi_poor=eda["delhi_poor_or_worse_pct_2023_2025"],
    stream=ew["streaming_demo"], above40=eda["stations_2025_above_naaqs_40"], map_n=eda["stations_on_map_2025"],
    speedup=bm["core_scaling"][-1]["speedup"], t1=bm["core_scaling"][0]["seconds"], t8=bm["core_scaling"][-1]["seconds"],
)

# --- threshold explorer: recomputed from held-out 1-day forecasts
d = C("test_predictions_focus.csv"); d = d[d.horizon == 1].copy(); d["date"] = pd.to_datetime(d.date)
d = d.sort_values(["city", "date"]); d["prev"] = d.groupby("city").label.shift(1)
d["obs_today"] = d.prev.where(d.groupby("city").date.diff().dt.days == 1)
poor = d.label >= 201; onset = poor & (d.obs_today < 201)
thr = []
for t in range(100, 301):
    al = d.prediction >= t
    thr.append([t, r((al & poor).sum() / poor.sum() * 100), r((al & onset).sum() / onset.sum() * 100), r((al & ~poor).sum() / max(al.sum(), 1) * 100), int(al.sum())])

# --- city / seasonal / trend
clim = C("city_monthly_climatology.csv").pivot(index="city", columns="m", values="aqi")
clim = clim.loc[clim.mean(axis=1).sort_values(ascending=False).index]
mt = C("matched_trend_2019_2025.csv"); yrs = [str(y) for y in range(2015, 2026)]
lk = C("lockdown_2020_vs_2019.csv"); dw = C("delhi_diwali_window.csv"); st = C("station_pm25_2025.csv")
fi = C("feature_importance_h1.csv").head(8); hs = C("hotspots_2024_2025.csv").head(8)
nat = C("national_category_share_by_year.csv"); dy = C("data_quality_by_year.csv"); pers = C("persistence.csv")
bul = C("live_bulletin_nov2026.csv")

data = dict(
    facts=facts,
    funnel=[["Raw rows (XKDR + CPCB 2025)", dq["xkdr_rows_raw_2015_2026"] + dq["vonter_rows_raw_15min_2025"]], ["CPCB hourly, 7 pollutants", dq["R1_rows_cpcb_7_pollutants_hourly"]],
            ["After de-duplication & range checks", dq["R4_after_dedup"]], ["Clean rows (stuck sensors removed)", dq["final_clean_rows"]]],
    flat=dq["R5_flatline_rows_removed"],
    yearly=dy.values.tolist(), thr=thr, thr_n=[int(poor.sum()), int(onset.sum()), int(len(d))],
    bulletin=dict(days=list(bul.columns[1:]), rows=bul.values.tolist()),
    clim=dict(cities=list(clim.index), vals=[[r(v, 0) for v in row] for row in clim.values]),
    stations=[[round(a, 2), round(b, 2), r(c)] for a, b, c in st[["latitude", "longitude", "pm25"]].values],
    trend=dict(years=yrs, cities=[dict(c=row.city, n=int(row.n_stations), pct=r(row.pct_chg), v=[r(row[y]) for y in yrs]) for row in mt.itertuples(index=False) for row in [pd.Series(row._asdict() if False else dict(zip(mt.columns, row)))]]),
    lock=[[x.city, x.pollutant, r(x.pct_chg), int(x.n_stations)] for x in lk.itertuples()],
    diwali={str(y): [[int(a), r(b)] for a, b in g[["rel", "PM25"]].dropna().values] for y, g in dw.groupby("year")},
    model=[[int(x.horizon), x.model, r(x.RMSE, 2), r(x.R2, 3)] for x in mr.itertuples()],
    fi=[[x.label, r(x.importance * 100, 1)] for x in fi.itertuples()],
    hot=[[x.station_name.split(" - ")[0], r(x.mean_excess, 0), r(x.mean_aqi, 0)] for x in hs.itertuples()],
    nat=dict(years=nat.year.tolist(), cats=list(nat.columns[1:]), vals=[[r(v, 1) for v in row[1:]] for row in nat.values]),
    bench=[[x["cores"], x["seconds"], x["speedup"]] for x in bm["core_scaling"]],
    pers=[[x.city, r(x.p_bad_given_bad * 100), r(x.p_bad * 100), r(x.mean_len)] for x in pers.sort_values("p_bad", ascending=False).itertuples()][:5],
)
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"), exist_ok=True)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "data.js")
open(out, "w", encoding="utf-8").write("window.AQ=" + json.dumps(data, separators=(",", ":"), allow_nan=False) + ";")
print("wrote", out, os.path.getsize(out) // 1024, "KB | hit/onset/far @184:", [x for x in thr if x[0] == 184])
