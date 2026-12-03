"""Build the 16:9 presentation (PPTX with speaker notes) and export PDF via PowerPoint.

Output: presentation/Presentation_SK_Riyan.pptx (+ .pdf)
"""
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Mm

import config
from layout import (DARK, GOLD, GREY, LIGHT, NAVY, ORANGE, RED, TEAL, WHITE, bullets, load_facts, picture, rect,
                    text)

F = load_facts()
dq, aq, eda, an = F["data_quality_summary"], F["aqi_summary"], F["eda_facts"], F["anomaly_facts"]
ew, bench = F["early_warning_facts"], F["benchmark"]
val = aq["validation_vs_cpcb_official_2017_2023"]
al = ew["alert_evaluation_test_2024_2025"]
thr = al["threshold"]
g = al[f"GBT early-warning (forecast>={thr})"]
pe = al["Persistence (AQI>=201)"]
FIG = config.FIG_DIR
OUT = config.PROJECT_DIR / "presentation"
OUT.mkdir(exist_ok=True)

W, H = 338.67, 190.5
prs = Presentation()
prs.slide_width, prs.slide_height = Mm(W), Mm(H)
n_slide = [0]


def new(title, notes, section=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    n_slide[0] += 1
    rect(s, 0, 0, W, 22, NAVY)
    rect(s, 0, 22, W, 1.2, ORANGE)
    text(s, 10, 3, W - 60, 17, title, size=26, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    if section:
        text(s, W - 75, 3, 65, 17, section, size=12, color=GOLD, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 10, H - 9, W - 20, 7, [[("SK Riyan  |  Chanakya University  |  LAKE 2026", {"color": GREY}),
                                     (f"      {n_slide[0]}", {"color": NAVY, "bold": True})]],
         size=10, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def img(s, name, x, y, w=None, h=None):
    return picture(s, FIG / f"{name}.png", x, y, w=w, h=h)


def callout(s, x, y, w, h, big, small, color):
    rect(s, x, y, w, h, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x, y + 2, w, 13, big, size=28, bold=True, color=color, align=PP_ALIGN.CENTER)
    text(s, x + 2, y + 15, w - 4, h - 16, small, size=12, align=PP_ALIGN.CENTER)


# ---------------------------------------------------------------- 1 title
s = prs.slides.add_slide(prs.slide_layouts[6])
n_slide[0] += 1
rect(s, 0, 0, W, H, NAVY)
rect(s, 0, 128, W, 1.5, ORANGE)
text(s, 15, 20, W - 30, 12, "LAKE 2026  |  15th Biennial Lake Symposium  |  Poster session, 19 Nov 2026",
     size=16, color=GOLD, bold=True, align=PP_ALIGN.CENTER)
text(s, 15, 40, W - 30, 50, ["Scalable Air Quality Monitoring and Early Warning", "for Urban India using PySpark"],
     size=38, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
text(s, 15, 95, W - 30, 25, ["SK Riyan", "BCA (Hons.) Data Science, 4th year  |  School of Engineering, Chanakya University"],
     size=18, color=WHITE, align=PP_ALIGN.CENTER)
text(s, 15, 140, W - 30, 30, [f"{dq['final_clean_rows'] / 1e6:.0f} million CPCB readings  |  {dq['final_stations']} stations  |  "
                              "2015-2025  |  forecasts to Nov 2026", "riyanmd475@gmail.com"],
     size=15, color=WHITE, align=PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = (
    "Good afternoon. I am SK Riyan, a fourth-year BCA Data Science student at Chanakya University. "
    "My poster shows how one PySpark pipeline can turn India's entire public air-quality record, about 137 million "
    "hourly readings, into city-level monitoring and a 1-3 day early-warning system. Time: about 20 seconds.")

# ---------------------------------------------------------------- 2 problem
s = new("The problem: lots of data, warnings that come too late",
        "India's CPCB network grew from 30 stations in 2015 to 549 in 2025. The data is public, but it is spread "
        "across portals, formats and time resolutions, so cities mostly react when smog has already arrived. "
        f"Delhi spent {eda['delhi_poor_or_worse_pct_2023_2025']:.0f} percent of days in 2023-25 in Poor or worse air. "
        "Every station with a full 2025 record is above the WHO guideline. My objectives are on the right: "
        "one pipeline, the official AQI, insight, forecasts, and warnings that scale. Time: about 30 seconds.", "Motivation")
callout(s, 12, 32, 72, 42, f"{eda['stations_2015']} to {eda['stations_2025']}", "CPCB continuous stations,\n2015 to 2025", NAVY)
callout(s, 12, 80, 72, 42, f"{eda['delhi_poor_or_worse_pct_2023_2025']:.0f}%", "of days in Delhi were Poor\nor worse (2023-25)", RED)
callout(s, 12, 128, 72, 42, f"{eda['stations_on_map_2025']}/{eda['stations_on_map_2025']}", "stations above the WHO\nPM2.5 guideline in 2025", ORANGE)
text(s, 95, 32, 230, 140, [[("Objectives", {"bold": True, "size": 20, "color": NAVY})]] + bullets([
    "One PySpark pipeline for every CPCB reading, 2015-2025",
    "The official CPCB National AQI, validated against CPCB's own numbers",
    "Where, when and why air turns bad: season, hour, festivals, policy, hotspots",
    "Forecast AQI 1-3 days ahead with Spark MLlib",
    "GRAP-style early warnings, a live 2026 bulletin and real-time streaming",
    "Show that it scales with data and cores"]), size=18, space_after=8)

# ---------------------------------------------------------------- 3 data & pipeline
s = new("Data and the PySpark pipeline",
        f"Data: CPCB hourly readings for 2015-2024 from the XKDR India Air Quality Database, {dq['xkdr_rows_raw_2015_2026'] / 1e6:.0f} "
        f"million raw rows, plus CPCB 15-minute data for 2025 ({dq['vonter_rows_raw_15min_2025'] / 1e6:.1f} million rows), which "
        "I aggregate to hourly. Weather comes from ERA5 and live pollution forecasts from Copernicus CAMS. Everything "
        "is stored as Parquet partitioned by year. Spark does the cleaning with window functions: duplicates, impossible "
        f"values, and {dq['R5_flatline_rows_removed'] / 1e3:.0f} thousand flat-line readings from stuck sensors. "
        "It runs on my laptop in local mode, and the same code runs on a cluster unchanged. Time: about 40 seconds.", "Method")
img(s, "fig00_pipeline", 10, 28, w=205)
img(s, "fig01_network_growth", 222, 30, w=108)
text(s, 222, 92, 108, 80, bullets([
    f"{dq['final_clean_rows'] / 1e6:.0f} M clean hourly rows",
    f"{dq['final_stations']} stations, {dq['final_cities']} cities, {dq['final_states']} states/UTs",
    "7 NAQI pollutants",
    "Parquet data lake, partitioned by year"]), size=15, space_after=5)

# ---------------------------------------------------------------- 4 AQI + validation
s = new("Computing the official CPCB AQI at scale",
        "I implemented the CPCB National AQI in Spark: 24-hour means for PM2.5, PM10, NO2, SO2 and ammonia, and the "
        "maximum 8-hour running mean for CO and ozone. Each becomes a sub-index; the AQI is the highest one, reported "
        "only if at least three pollutants including PM are available. To check it, I compared "
        f"{val['n'] / 1e3:.0f} thousand station-days with CPCB's own published AQI: correlation {val['pearson_r']:.2f}, "
        f"median difference {val['median_abs_err']:.0f} points, and {val['category_within_one'] * 100:.0f} percent within one "
        "category. CPCB's file is raw and unvalidated, so I don't expect a perfect match. Time: about 30 seconds.", "Method")
text(s, 12, 30, 160, 140, bullets([
    [("24-h mean: ", {"bold": True}), ("PM2.5, PM10, NO2, SO2, NH3 (at least 16 valid hours)", {})],
    [("8-h running max: ", {"bold": True}), ("CO, O3", {})],
    [("Sub-index: ", {"bold": True}), ("piecewise-linear on the CPCB breakpoints", {})],
    [("AQI = max sub-index ", {"bold": True}), ("(at least 3 pollutants, one of them PM)", {})],
    [("City AQI = ", {"bold": True}), ("mean of station AQIs, as in CPCB bulletins", {})],
    [("Output: ", {"bold": True}), (f"{aq['station_days_with_aqi'] / 1e3:.0f} k station-days, {aq['city_days'] / 1e3:.0f} k city-days", {})]]),
     size=17, space_after=7)
callout(s, 185, 32, 68, 45, f"r = {val['pearson_r']:.2f}", "agreement with CPCB\nofficial AQI", TEAL)
callout(s, 260, 32, 68, 45, f"{val['median_abs_err']:.0f} pts", "median absolute\ndifference", NAVY)
callout(s, 185, 85, 68, 45, f"{val['category_within_one'] * 100:.0f}%", "within one AQI\ncategory", ORANGE)
callout(s, 260, 85, 68, 45, f"{val['n'] / 1e3:.0f} k", "station-days\ncompared (2017-23)", GREY)

# ---------------------------------------------------------------- 5 where & when
s = new("Where and when the air turns bad", f"The heatmap shows monthly AQI for ten big cities over eleven years. Every winter "
        f"the Indo-Gangetic cities turn red: Delhi's November AQI is {eda['delhi_nov_vs_aug_ratio']} times its August AQI. "
        "The diurnal plot explains why. On winter nights a shallow inversion layer traps PM2.5, and afternoon mixing "
        "dilutes it. Southern and coastal cities stay close to the national standard all year. Time: about 30 seconds.", "Results")
img(s, "fig03_monthly_heatmap", 30, 26, h=92)
img(s, "fig05_diurnal", 55, 122, h=58)

# ---------------------------------------------------------------- 6 trends
s = new("Is India's air getting cleaner?", f"Measuring a trend needs care because new stations keep joining. I only use "
        f"stations with a full record in both years. On {eda['matched_stations_2019_2025']} matched stations, PM2.5 fell "
        f"{abs(eda['national_matched_pct_chg']):.0f} percent from 2019 to 2025. Lucknow and Patna improved about 40 percent, "
        "but Delhi only 10 percent, far from the NCAP target. The 2020 lockdown was a natural experiment: PM2.5 fell "
        f"{abs(eda['lockdown_pm25_pct']):.0f} percent and NO2 {abs(eda['lockdown_no2_pct']):.0f} percent, which shows how "
        "much comes from human activity. Time: about 40 seconds.", "Results")
img(s, "fig06_trend_matched", 8, 27, w=200)
img(s, "fig07_lockdown", 212, 27, w=120)
text(s, 10, 112, 195, 60, bullets([
    f"Matched stations: {eda['national_matched_pm25_2019']} to {eda['national_matched_pm25_2025']} ug/m3 "
    f"({eda['national_matched_pct_chg']:.0f}%)",
    "Delhi -10%, still more than twice the NAAQS",
    f"Diwali: Delhi PM2.5 +{eda['delhi_diwali_post_vs_pre_pct_mean']:.0f}% in the two days after"]), size=16, space_after=6)

# ---------------------------------------------------------------- 7 anomalies
s = new("Spikes, persistence and hotspots", f"A rolling 30-day z-score flags sudden jumps: {an['spike_days_total_all_cities']:,} "
        f"spike days across {an['cities_with_spikes']} cities, {an['spike_share_oct_nov_pct']:.0f} percent of them in October "
        f"and November. Bad air persists: in Delhi, a Poor day is followed by another Poor day {an['delhi_p_bad_given_bad'] * 100:.0f} "
        "percent of the time, which makes forecasting feasible. At station level, Mundka, Anand Vihar and Jahangirpuri "
        "run 40 to 50 AQI points above the Delhi average. These are places for targeted enforcement. Time: about 30 seconds.", "Results")
img(s, "fig11_spikes_delhi", 50, 26, h=82)
img(s, "fig13_hotspots", 8, 112, h=68)
img(s, "fig12_episodes_persistence", 132, 113, h=66)

# ---------------------------------------------------------------- 8 model
s = new("Forecasting 1-3 days ahead with Spark MLlib", "I trained a gradient-boosted tree model in Spark MLlib on 2015-2022, "
        "tuned it on 2023, and tested on 2024-2025, which the model never saw. Features: AQI history, today's pollutant "
        "mix, season, a Diwali flag, and weather for today and the target day. GBT beats persistence at every lead time. "
        "At three days its RMSE is 29 against 38. The model is explainable: today's air accounts for about 72 percent "
        "of importance and weather for 26 percent, mainly wind and rain. Time: about 40 seconds.", "Early warning")
img(s, "fig14_model_skill", 8, 27, w=210)
img(s, "fig15_feature_importance", 222, 27, w=110)
text(s, 10, 107, 205, 70, bullets([
    "Time split: train 2015-22, tune 2023, test 2024-25 (unseen)",
    "GBT (depth 4, 150 trees) beats persistence, linear regression and random forest",
    f"All-India model: {F['model_results_allcities']['cities']} cities, {F['model_results_allcities']['rows'] / 1e3:.0f} k rows, "
    f"trained in {F['model_results_allcities']['train_seconds']:.0f} s"]), size=15, space_after=6)

# ---------------------------------------------------------------- 9 early warning
s = new("From forecasts to warnings", f"For warnings, missing a bad day costs more than a false alarm. On 2023 I chose the "
        f"lowest forecast threshold that catches 90 percent of Poor days: AQI {thr}. On the unseen test years it warned "
        f"{g['hit_rate'] * 100:.0f} percent of Poor-or-worse days, against {pe['hit_rate'] * 100:.0f} for persistence. More "
        f"importantly, it warned {g['onset_capture'] * 100:.0f} percent of episode onsets, the first bad day after a clean one. "
        "Persistence can never warn those. The price is more false alarms, 33 percent. Alerts map to CAQM's GRAP stages "
        "I to IV with advice for each. Time: about 40 seconds.", "Early warning")
img(s, "fig17_alert_evaluation", 8, 27, w=185)
rows = [("Stage I - Watch", "201-300", "Sensitive groups limit outdoor exertion; dust control"),
        ("Stage II - Warning", "301-400", "Reduce outdoor activity; no diesel gensets"),
        ("Stage III - Alert", "401-450", "Halt construction; restrict old diesel vehicles"),
        ("Stage IV - Emergency", "> 450", "Schools online; stop truck entry; WFH")]
y = 30
for (st, rng, adv), c in zip(rows, [GOLD, ORANGE, RED, DARK]):
    rect(s, 200, y, 130, 32, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    rect(s, 200, y, 4, 32, c)
    text(s, 207, y + 2, 120, 8, [[(st, {"bold": True, "color": NAVY}), (f"   AQI {rng}", {"color": GREY})]], size=14)
    text(s, 207, y + 12, 120, 18, adv, size=12)
    y += 36

# ---------------------------------------------------------------- 10 live + streaming
cc = ew["cams_check_2025"]
sf = ew["streaming_demo"]
s = new("Live demo: early-warning bulletin for November 2026", "The CPCB archive ends in December 2025, so for the live "
        "demo I use Copernicus CAMS forecasts. Raw CAMS is biased, so I calibrated it city by city against CPCB data "
        f"for 2024 and checked it on 2025: mean error dropped from {cc['raw']['MAE']:.0f} to {cc['calibrated']['MAE']:.0f} "
        "AQI points. The bulletin forecasts Delhi as Very Poor on 3 and 4 November 2026. I also replayed 14 days of hourly "
        f"data from {sf['stations']} stations through Spark Structured Streaming, using 24-hour sliding windows and a "
        "watermark. That is the real-time path. Time: about 40 seconds.", "Early warning")
img(s, "fig19_live_2026", 20, 26, h=96)
img(s, "fig18_streaming", 8, 126, h=54)
text(s, 175, 130, 155, 50, bullets([
    f"CAMS calibration (2025 check): MAE {cc['raw']['MAE']:.0f} to {cc['calibrated']['MAE']:.0f}",
    f"Streaming: {sf['input_files']} hourly files, {sf['input_rows']:,} readings, {sf['micro_batches']} micro-batches",
    "Event-time windows (24 h, sliding 1 h) + 2 h watermark"]), size=13, space_after=4)

# ---------------------------------------------------------------- 11 scalability
ds, cs = bench["data_scaling"], bench["core_scaling"]
s = new("Does it scale?", f"I timed the core AQI computation. All {ds[-1]['rows'] / 1e6:.0f} million rows take "
        f"{ds[-1]['seconds']:.0f} seconds on 8 cores, against {cs[0]['seconds']:.0f} seconds on one core. Time grows much "
        "more slowly than data because fixed costs are spread out. Speed-up is below ideal because the laptop has 4 "
        "physical cores and one disk. On a cluster, Spark adds machines and the code stays the same. Time: about 25 seconds.",
        "Scalability")
img(s, "fig20_scalability", 10, 28, w=230)
callout(s, 250, 32, 80, 42, f"{ds[-1]['seconds']:.0f} s", f"{ds[-1]['rows'] / 1e6:.0f} M rows, 8 cores", NAVY)
callout(s, 250, 80, 80, 42, f"{cs[-1]['speedup']:.1f}x", "speed-up, 1 to 8 cores", ORANGE)
callout(s, 250, 128, 80, 42, f"{ds[-1]['rows_per_sec'] / 1e6:.1f} M/s", "rows per second", TEAL)

# ---------------------------------------------------------------- 12 lakes + conclusions
s = new("Why this belongs at a lake symposium, and what to do next", "Air and water are linked. Particles, nitrogen and sulphur "
        "from the air settle on urban lakes and their catchments, adding nutrients and acidity. Wetlands, lake buffers "
        "and trees are nature-based solutions that capture particles and cool cities. The same pipeline can ingest lake "
        "water-quality sensors for monitoring, anomaly detection and early warning. My recommendations: trigger GRAP from "
        "forecasts, not from today's AQI; target hotspots; publish CPCB data as an open Parquet lake; measure NCAP with "
        "matched stations; and protect urban wetlands in clean-air plans. Thank you. Time: about 40 seconds.", "Conclusions")
blocks = [("Air meets water", TEAL, ["Deposition of PM, NOx, NH3 and SO2 adds nutrients and acidity to urban lakes",
                                     "Wetlands, buffers and trees capture particles and cool the city",
                                     "The same pipeline can ingest lake sensors: monitor, detect, warn"]),
          ("Conclusions", NAVY, [f"{dq['final_clean_rows'] / 1e6:.0f} M readings on a laptop with PySpark",
                                 f"AQI matches CPCB (r = {val['pearson_r']:.2f})",
                                 "PM2.5 -16% since 2019; Delhi only -10%",
                                 f"{g['hit_rate'] * 100:.0f}% of bad days and {g['onset_capture'] * 100:.0f}% of onsets warned"]),
          ("Recommendations", ORANGE, ["Trigger GRAP from 1-3 day forecasts",
                                       "Target hyper-local hotspots",
                                       "Open CPCB data as a Parquet data lake",
                                       "Track NCAP with matched stations",
                                       "Protect urban wetlands in city clean-air plans"])]
for i, (t, c, b) in enumerate(blocks):
    x = 10 + i * 108
    rect(s, x, 30, 102, 12, c, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x + 3, 30.5, 96, 11, t, size=17, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x, 46, 102, 128, bullets(b), size=15, space_after=8)

# ---------------------------------------------------------------- 13 thanks
s = prs.slides.add_slide(prs.slide_layouts[6])
n_slide[0] += 1
rect(s, 0, 0, W, H, NAVY)
text(s, 15, 55, W - 30, 25, "Thank you  |  Questions?", size=44, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
text(s, 15, 90, W - 30, 40, ["SK Riyan  |  riyanmd475@gmail.com", "Data: CPCB via XKDR (CC BY 4.0) and Vonter (ODbL); "
                             "ERA5 & CAMS via Open-Meteo", "Built with Python 3.11, PySpark 3.5.5, Spark MLlib"],
     size=16, color=WHITE, align=PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = "Thank the judges. Point to the poster figures when answering. See JUDGE_QA.md."

path = OUT / "Presentation_SK_Riyan.pptx"
prs.save(path)
print("saved", path, "slides", n_slide[0])
if "--pdf" in sys.argv:
    import comtypes.client
    pp = comtypes.client.CreateObject("PowerPoint.Application")
    pres = pp.Presentations.Open(str(path), WithWindow=False)
    pres.SaveAs(str(OUT / "Presentation_SK_Riyan.pdf"), 32)
    pres.Close()
    pp.Quit()
    import fitz
    d = fitz.open(OUT / "Presentation_SK_Riyan.pdf")
    for i in range(d.page_count):
        d[i].get_pixmap(dpi=45).save(config.DEVELOPMENT_DIR / f"slide_{i + 1:02d}.png")
    print("pdf pages", d.page_count)
