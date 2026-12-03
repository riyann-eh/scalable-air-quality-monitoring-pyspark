"""Redraw fig20 from tables/benchmark.json (no Spark run)."""
import json

import matplotlib.pyplot as plt

import config
import plot_style as ps

ps.setup()
b = json.loads((config.TABLE_DIR / "benchmark.json").read_text())
ds, cs = b["data_scaling"], b["core_scaling"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
a1.plot([r["rows"] / 1e6 for r in ds], [r["seconds"] for r in ds], marker="o", color=ps.NAVY, lw=2.5, label="Wall-clock time")
for r in ds:
    a1.annotate(f"{r['years']} y\n{r['rows_per_sec'] / 1e6:.1f} M rows/s", (r["rows"] / 1e6, r["seconds"]),
                xytext=(-10, 8), textcoords="offset points", fontsize=7.5)
a1.set_ylim(0, max(r["seconds"] for r in ds) * 1.35)
a1.set_xlabel("Hourly records processed (millions)")
a1.set_ylabel("Seconds (8 cores)")
r0, r1 = ds[0], ds[-1]
a1.set_title(f"{r1['rows'] / r0['rows']:.1f}x more data, {r1['seconds'] / r0['seconds']:.1f}x the time")
a2.plot([r["cores"] for r in cs], [r["speedup"] for r in cs], marker="o", color=ps.ORANGE, lw=2.5, label="Measured")
a2.plot([1, 8], [1, 8], ls="--", color=ps.GREY, label="Ideal (linear)")
for r in cs:
    a2.annotate(f"{r['seconds']:.0f} s", (r["cores"], r["speedup"]), xytext=(4, -12), textcoords="offset points", fontsize=8)
a2.set_xticks([1, 2, 4, 8])
a2.set_xlabel("CPU cores (Spark local[n])")
a2.set_ylabel("Speed-up vs 1 core")
a2.set_title(f"Core scaling on {cs[-1]['rows'] / 1e6:.0f} M rows")
a2.legend(fontsize=9)
fig.suptitle("NAQI computation over the full archive on one laptop (Spark 3.5.5)", fontweight="bold", y=1.02)
fig.tight_layout()
ps.save(fig, "fig20_scalability")
print(json.dumps(cs, indent=1))
