"""Redraw model figures (fig14, fig15) from saved result tables - no retraining needed."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
import plot_style as ps

ps.setup()
res = pd.read_csv(config.TABLE_DIR / "model_results_focus.csv")
imp = pd.read_csv(config.TABLE_DIR / "feature_importance_h1.csv")

# ---------------- fig14: 1-day model comparison + lead-time skill
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.4), gridspec_kw={"width_ratios": [1, 1.1]})
h1 = res[res.horizon == 1].set_index("model")
order = ["Persistence (AQI today)", "Linear regression", "Random forest", "GBT (no weather)", "GBT (full)"]
cols = [ps.GREY, ps.GOLD, ps.SKY, ps.TEAL, ps.NAVY]
a1.bar(range(5), h1.loc[order, "RMSE"], color=cols)
for i, m in enumerate(order):
    a1.text(i, h1.loc[m, "RMSE"] + 0.4, f"{h1.loc[m, 'RMSE']:.1f}", ha="center", fontsize=10)
a1.set_xticks(range(5))
a1.set_xticklabels(["Persist-\nence", "Linear\nreg.", "Random\nforest", "GBT\nno weather", "GBT\n+ weather"])
a1.set_ylabel("RMSE (AQI points)")
a1.set_ylim(0, 30)
a1.set_title("1-day-ahead error, unseen 2024-2025")

g = res[res.model == "GBT (full)"].sort_values("horizon")
p = res[res.model == "Persistence (AQI today)"].sort_values("horizon")
thr = int(g.alert_threshold.iloc[0])
tuned = g[f"alert_thr{thr}_poor_recall"]
a2.plot(p.horizon, p.RMSE, marker="o", color=ps.GREY, lw=2.5, label="RMSE persistence")
a2.plot(g.horizon, g.RMSE, marker="o", color=ps.NAVY, lw=2.5, label="RMSE GBT")
a2.set_ylabel("RMSE (AQI points)")
a2.set_ylim(15, 45)
a3 = a2.twinx()
a3.plot(p.horizon, p.poor_recall * 100, marker="s", ls=":", color=ps.GREY, lw=2, label="Poor+ caught, persistence")
a3.plot(g.horizon, tuned * 100, marker="s", ls="--", color=ps.RED, lw=2.5, label=f"Poor+ caught, GBT alert (>= {thr})")
a3.set_ylim(50, 100)
a3.set_ylabel("% of Poor-or-worse days warned", color=ps.RED)
a3.grid(False)
a3.spines["right"].set_visible(True)
a2.set_xticks([1, 2, 3])
a2.set_xticklabels(["1 day", "2 days", "3 days"])
a2.set_title("Lead time: GBT keeps its skill, persistence decays")
l1, n1 = a2.get_legend_handles_labels()
l2, n2 = a3.get_legend_handles_labels()
a2.legend(l1 + l2, n1 + n2, fontsize=8, loc="upper left")
fig.tight_layout()
ps.save(fig, "fig14_model_skill")

# ---------------- fig15: feature importance with readable names
pretty = {"precipitation_sum": "rain", "wd_sin": "wind direction (E-W)", "wd_cos": "wind direction (N-S)",
          "temperature_2m_mean": "temperature", "relative_humidity_2m_mean": "humidity",
          "wind_speed_10m_mean": "wind speed", "wind_speed_10m_max": "max wind",
          "surface_pressure_mean": "pressure", "shortwave_radiation_sum": "sunshine"}


def lab(row):
    f = row.feature
    for pre, when in (("wx0_", "today"), ("wxT_", "target day")):
        if f.startswith(pre):
            return f"{pretty.get(f[len(pre):], f[len(pre):]).capitalize()} ({when})"
    return row.label


imp["nice"] = imp.apply(lab, axis=1)
imp["group"] = np.where(imp.feature.str.startswith("wx"), "weather",
                        np.where(imp.feature.str.startswith("city="), "city", "air"))
share = imp.groupby("group").importance.sum() * 100
top = imp.sort_values("importance", ascending=False).head(14).iloc[::-1]
fig, ax = plt.subplots(figsize=(7.8, 5.2))
ax.barh(top.nice, top.importance * 100, color=[ps.TEAL if g == "weather" else ps.NAVY for g in top.group])
ax.set_xlabel("GBT feature importance (%)")
ax.set_title("What drives tomorrow's AQI?")
ax.text(0.97, 0.06, f"Air-quality history: {share.get('air', 0):.0f}%\nWeather: {share.get('weather', 0):.0f}%"
        f"\nCity identity: {share.get('city', 0):.0f}%", transform=ax.transAxes, ha="right", fontsize=10,
        bbox=dict(fc="white", ec=ps.GREY))
ps.save(fig, "fig15_feature_importance")
print(share.round(1).to_dict())
