"""Architecture diagram of the PySpark pipeline (fig00_pipeline.png)."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

import plot_style as ps

ps.setup()
fig, ax = plt.subplots(figsize=(12, 5.2))
ax.set_xlim(0, 12)
ax.set_ylim(0, 5.2)
ax.axis("off")


def box(x, y, w, h, title, body, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12",
                                fc=color, ec="none", alpha=0.95))
    ax.text(x + w / 2, y + h - 0.28, title, ha="center", va="top", color="white", fontsize=11.5, fontweight="bold")
    ax.text(x + w / 2, y + h - 0.72, body, ha="center", va="top", color="white", fontsize=8.6, linespacing=1.35)


def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=18, color=ps.GREY, lw=2))


box(0.1, 2.75, 2.25, 2.3, "1  Ingest", "CPCB CAAQM (XKDR)\n2015-2024, hourly\nCPCB 15-min (2025)\nERA5 weather\nCAMS forecasts", ps.GREY)
box(2.65, 2.75, 2.25, 2.3, "2  Clean", "union + harmonise\n15-min -> hourly\nrange & duplicate checks\nflat-line (stuck sensor)\nremoval, window fns", ps.SKY)
box(5.2, 2.75, 2.25, 2.3, "3  CPCB NAQI", "24-h means (PM, NO2,\nSO2, NH3), 8-h max\n(CO, O3), 7 sub-indices\nstation -> city-day\nvalidated vs CPCB", ps.TEAL)
box(7.75, 2.75, 2.0, 2.3, "4  Analyse", "trends (matched\nstations), season,\ndiurnal, lockdown,\nDiwali, hotspots,\nz-score spikes", ps.GOLD)
box(10.0, 2.75, 1.9, 2.3, "5  Forecast", "Spark MLlib GBT\nlags + weather\n+ calendar\n1-3 days ahead", ps.ORANGE)
box(5.2, 0.15, 3.3, 2.1, "6  Early warning", "GRAP-style stages\nrecall-tuned threshold\nStructured Streaming\n24-h sliding windows\nlive bulletin (CAMS)", ps.RED)
box(0.1, 0.15, 4.8, 2.1, "Storage: Parquet data lake", "partitioned by year | 137 M clean hourly rows\nstation-day (0.94 M) and city-day (0.43 M) tables\nlocal[8] Spark 3.5 on a laptop; the same code\nruns unchanged on a cluster (Dataproc / EMR / HDInsight)", ps.NAVY)
box(8.8, 0.15, 3.1, 2.1, "Outputs", "figures & tables\nalert bulletins\nmodel artefacts\n(poster, paper)", "#34495E")
for x1, x2 in ((2.35, 2.65), (4.9, 5.2), (7.45, 7.75), (9.75, 10.0)):
    arrow(x1, 3.9, x2, 3.9)
arrow(10.95, 2.75, 8.2, 2.25)
arrow(8.5, 1.2, 8.8, 1.2)
arrow(3.8, 2.75, 3.8, 2.25)
ps.save(fig, "fig00_pipeline")
