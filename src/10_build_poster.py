"""Build the A1 portrait poster (594 x 841 mm) as PPTX, then export PDF via PowerPoint.

Output: poster/Poster_A1_SK_Riyan.pptx, poster/Poster_A1_SK_Riyan.pdf, poster/poster_preview.png
"""
import sys

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Mm

import config
from layout import (DARK, GOLD, GREY, LIGHT, NAVY, ORANGE, RED, TEAL, WHITE, bullets, est_height, load_facts,
                    picture, rect, text)

F = load_facts()
FIG = config.FIG_DIR
OUT = config.PROJECT_DIR / "poster"
OUT.mkdir(exist_ok=True)

W, H = 594, 841
M = 14                      # outer margin
GAP = 10                    # column gap
COLW = (W - 2 * M - 2 * GAP) / 3
BODY, SMALL, CAP, HEAD = 18.5, 15.5, 14, 30

dq, aq, eda, an = F["data_quality_summary"], F["aqi_summary"], F["eda_facts"], F["anomaly_facts"]
ew, mB = F["early_warning_facts"], F.get("model_results_allcities", {})
val = aq["validation_vs_cpcb_official_2017_2023"]
alert = ew["alert_evaluation_test_2024_2025"]
thr = alert["threshold"]
gbt_ew = alert[f"GBT early-warning (forecast>={thr})"]
pers = alert["Persistence (AQI>=201)"]
bench = F.get("benchmark")

prs = Presentation()
prs.slide_width, prs.slide_height = Mm(W), Mm(H)
s = prs.slides.add_slide(prs.slide_layouts[6])
rect(s, 0, 0, W, H, WHITE)

# ================================================================== header
HDR = 104
rect(s, 0, 0, W, HDR, NAVY)
rect(s, 0, HDR, W, 3.5, ORANGE)
text(s, M, 9, W - 2 * M, 14, [[("LAKE 2026  |  15th Biennial Lake Symposium  |  18-20 November 2026  |  "
                                  "Chanakya University, Bengaluru  &  EWRG, CES, IISc", {"color": GOLD, "bold": True})]],
     size=17, align=PP_ALIGN.CENTER)
text(s, M, 22, W - 2 * M, 44, ["Scalable Air Quality Monitoring and Early Warning",
                                "for Urban India using PySpark"],
     size=60, color=WHITE, bold=True, align=PP_ALIGN.CENTER, spacing=0.92)
text(s, M, 70, W - 2 * M, 12, "SK Riyan", size=30, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
text(s, M, 82, W - 2 * M, 18, ["BCA (Hons.) Data Science, 4th year  |  School of Engineering, Chanakya University, "
                                "Bengaluru  |  riyanmd475@gmail.com",
                                [("Themes: 3 Big Data & AI/ML monitoring  |  14 Smart Sensing & Environmental Monitoring  |  "
                                  "19 Pollution Monitoring & Management  |  12 Predictive Modelling & Decision Support",
                                  {"color": GOLD, "size": 15})]],
     size=18, color=WHITE, align=PP_ALIGN.CENTER)

# ================================================================== key-numbers strip
KY = HDR + 9
stats = [(f"{dq['final_clean_rows'] / 1e6:.0f} M", "clean hourly readings\n2015-2025"),
         (f"{dq['final_stations']}", f"CPCB stations,\n{dq['final_cities']} cities, {dq['final_states']} states/UTs"),
         (f"r = {val['pearson_r']:.2f}", "our AQI vs CPCB\nofficial AQI"),
         (f"{gbt_ew['hit_rate'] * 100:.0f}%", "Poor-or-worse days\nwarned 1 day ahead"),
         (f"{gbt_ew['onset_capture'] * 100:.0f}%", "episode onsets warned\n(persistence: 0%)")]
bw = (W - 2 * M - 4 * 6) / 5
for i, (big, small) in enumerate(stats):
    x = M + i * (bw + 6)
    rect(s, x, KY, bw, 30, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x, KY + 1.5, bw, 14, big, size=36, bold=True, color=[RED, NAVY, TEAL, ORANGE, RED][i], align=PP_ALIGN.CENTER)
    text(s, x, KY + 16, bw, 13, small.split("\n"), size=14, color=DARK, align=PP_ALIGN.CENTER, spacing=0.9)

TOP = KY + 38
BOTTOM_BAND = 138
COL_BOTTOM = H - BOTTOM_BAND - 6
cols_x = [M + k * (COLW + GAP) for k in range(3)]
cursor = [TOP, TOP, TOP]
overflow = []


def header(c, title):
    x, y = cols_x[c], cursor[c]
    rect(s, x, y, COLW, 13, NAVY, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x + 3, y + 0.6, COLW - 6, 12, title, size=HEAD - 6, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    cursor[c] = y + 16


def para(c, paragraphs, size=BODY, gap=3, **kw):
    x, y = cols_x[c], cursor[c]
    h = est_height(paragraphs, COLW - 2, size, space_after_pt=kw.get("space_after", 2))
    text(s, x, y, COLW, h, paragraphs, size=size, space_after=kw.pop("space_after", 2), **kw)
    cursor[c] = y + h + gap


def fig(c, name, caption=None, width=None, x_off=0, advance=True):
    x, y = cols_x[c] + x_off, cursor[c]
    w = width or COLW
    _, h = picture(s, FIG / f"{name}.png", x, y, w=w)
    ch = 0
    if caption:
        ch = est_height(caption, w - 2, CAP) + 1
        text(s, x, y + h + 0.5, w, ch, [[(caption, {"italic": True})]], size=CAP, color=GREY)
    if advance:
        cursor[c] = y + h + ch + 4
    return h + ch


def pair(c, left, right, cap_l, cap_r, ratio=0.5):
    wl = (COLW - 4) * ratio
    wr = COLW - 4 - wl
    y0 = cursor[c]
    hl = fig(c, left, cap_l, width=wl, advance=False)
    cursor[c] = y0
    hr = fig(c, right, cap_r, width=wr, x_off=wl + 4, advance=False)
    cursor[c] = y0 + max(hl, hr) + 4


# ================================================================== column 1: problem, data, methods
header(0, "1  Why this matters")
para(0, [f"India runs one of the world's largest continuous air-quality networks: {eda['stations_2025']} CPCB stations "
         f"in 2025, up from {eda['stations_2015']} in 2015, each reporting 7 pollutants every 15 minutes. "
         "The data is public but fragmented, and most cities still react to smog after it arrives.",
         [("In 2023-25, Delhi spent ", {}), (f"{eda['delhi_poor_or_worse_pct_2023_2025']:.0f}% of days", {"bold": True}),
          (" in Poor-or-worse air, and ", {}), (f"all {eda['stations_on_map_2025']} stations", {"bold": True}),
          (" with a full 2025 record exceeded the WHO PM2.5 guideline (5 ug/m3).", {})]])
header(0, "2  Objectives")
para(0, bullets(["Build one PySpark pipeline that ingests every CPCB reading from 2015 to 2025.",
                 "Compute the official CPCB National AQI and validate it against CPCB's own numbers.",
                 "Find where, when and why air turns bad (season, hour, festivals, policy, hotspots).",
                 "Forecast AQI 1-3 days ahead and turn forecasts into GRAP-style early warnings.",
                 "Show that the system streams in real time and scales with data and cores."]))
header(0, "3  Data and PySpark pipeline")
fig(0, "fig00_pipeline")
para(0, bullets([[("CPCB CAAQM hourly 2015-2024", {"bold": True}),
                  (f" via XKDR India Air Quality Database: {dq['xkdr_rows_raw_2015_2026'] / 1e6:.1f} M raw rows.", {})],
                 [("CPCB 15-minute data, 2025", {"bold": True}),
                  (f" (Vonter/india-cpcb-aqi): {dq['vonter_rows_raw_15min_2025'] / 1e6:.1f} M rows, aggregated to hourly.", {})],
                 [("Weather:", {"bold": True}), (" ERA5 reanalysis via Open-Meteo, 2015 to Oct 2026.", {})],
                 [("Live forecasts:", {"bold": True}), (" Copernicus CAMS PM2.5/PM10, Aug-Nov 2026.", {})]]),
     size=SMALL)
fig(0, "fig01_network_growth", "Fig. 1  The network grew 18x and data volume 30x: a job for Spark.",
    width=COLW * 0.78, x_off=COLW * 0.11)
header(0, "4  Methods")
para(0, bullets([[("Cleaning (Spark window functions): ", {"bold": True}),
                  (f"de-duplication, range checks, and removal of {dq['R5_flatline_rows_removed'] / 1e3:.0f} k "
                   "'flat-line' readings (stuck sensors, same value 24 h or longer).", {})],
                 [("CPCB NAQI: ", {"bold": True}),
                  ("24-h means for PM2.5, PM10, NO2, SO2 and NH3; 8-h running maximum for CO and O3. "
                   "AQI = max sub-index, with at least 3 pollutants including PM.", {})],
                 [("Validation: ", {"bold": True}),
                  (f"{val['n'] / 1e3:.0f} k station-days vs CPCB official AQI: r = {val['pearson_r']:.2f}, "
                   f"median error {val['median_abs_err']:.0f} points, {val['category_within_one'] * 100:.1f}% "
                   "within one category.", {})],
                 [("Fair trends: ", {"bold": True}),
                  ("only matched stations (same stations both years), so network growth cannot fake a trend.", {})],
                 [("Forecast: ", {"bold": True}),
                  ("Spark MLlib gradient-boosted trees; AQI lags, pollutant mix, season, Diwali flag, weather. "
                   "Train 2015-22, tune 2023, test on unseen 2024-25.", {})]]),
     size=SMALL)

# ================================================================== column 2: results - where & when
header(1, "5  Where and when air turns bad")
pair(1, "fig09_station_map", "fig02_city_ranking",
     "Fig. 2  2025 annual PM2.5 at 460 stations (ug/m3).",
     "Fig. 3  Mean AQI and days per category, 2023-25.", ratio=0.40)
fig(1, "fig03_monthly_heatmap", f"Fig. 4  Every winter the Indo-Gangetic cities turn red; Delhi's November AQI "
                                f"is {eda['delhi_nov_vs_aug_ratio']}x its August AQI.")
fig(1, "fig05_diurnal", "Fig. 5  Winter nights trap PM2.5 under a shallow inversion layer; afternoon mixing "
                        "halves it. Southern cities stay near the NAAQS line.")
header(1, "6  Is the air getting cleaner?")
fig(1, "fig06_trend_matched",
    f"Fig. 6  At {eda['matched_stations_2019_2025']} matched stations, PM2.5 fell "
    f"{abs(eda['national_matched_pct_chg']):.0f}% (2019 to 2025), "
    f"from {eda['national_matched_pm25_2019']} to {eda['national_matched_pm25_2025']} ug/m3. "
    "Delhi fell only 10%, far from the NCAP target of 40%.")
pair(1, "fig07_lockdown", "fig08_diwali",
     f"Fig. 7  2020 lockdown: PM2.5 {eda['lockdown_pm25_pct']:.0f}%, NO2 {eda['lockdown_no2_pct']:.0f}% "
     f"({eda['lockdown_matched_stations']} matched stations).",
     f"Fig. 8  Delhi PM2.5 the two days after Diwali averages {eda['delhi_diwali_post_vs_pre_pct_mean']:.0f}% "
     "above the week before.")
fig(1, "fig13_hotspots", "Fig. 9  Hotspots: Mundka, Anand Vihar, Jahangirpuri run 40-50 AQI points above "
                         "Delhi's average: targets for enforcement.", width=COLW * 0.8, x_off=COLW * 0.1)

# ================================================================== column 3: early warning
header(2, "7  Spikes, episodes and persistence")
fig(2, "fig11_spikes_delhi", f"Fig. 10  Rolling 30-day z-score spike detector: {an['spike_days_total_all_cities']:,} "
                             f"spike days in {an['cities_with_spikes']} cities; {an['spike_share_oct_nov_pct']:.0f}% "
                             "fall in Oct-Nov.")
fig(2, "fig12_episodes_persistence", f"Fig. 11  In Delhi, a Poor day is followed by another "
                                     f"{an['delhi_p_bad_given_bad'] * 100:.0f}% of the time; the longest episode "
                                     "lasted 126 days (2015-16).", width=COLW * 0.9, x_off=COLW * 0.05)
header(2, "8  Forecasting 1-3 days ahead (Spark MLlib)")
fig(2, "fig14_model_skill", f"Fig. 12  GBT beats persistence at every lead time; 3-day RMSE 29 vs 38. With a "
                            f"recall-tuned alert threshold (AQI {thr}), 87-90% of Poor+ days are warned.")
pair(2, "fig15_feature_importance", "fig17_alert_evaluation",
     "Fig. 13  Explainable: today's air drives 72%, weather 26% (wind, rain).",
     f"Fig. 14  Test 2024-25: hit rate {gbt_ew['hit_rate'] * 100:.0f}% vs {pers['hit_rate'] * 100:.0f}%; "
     f"onsets {gbt_ew['onset_capture'] * 100:.0f}% vs 0%.", ratio=0.47)
header(2, "9  Live early warning, Nov 2026")
fig(2, "fig19_live_2026", "Fig. 15  After the CPCB archive ends, CAMS forecasts are calibrated city by city against "
                          f"CPCB data (2025 check: MAE {ew['cams_check_2025']['raw']['MAE']:.0f} to "
                          f"{ew['cams_check_2025']['calibrated']['MAE']:.0f}). Delhi is forecast Very Poor on 3-4 Nov 2026.")
sf = ew["streaming_demo"]
if bench:
    fig(2, "fig20_scalability", None, width=COLW * 0.88, x_off=COLW * 0.06)
    ds, cs = bench["data_scaling"], bench["core_scaling"]
    para(2, [f"Fig. 16  Scaling on one laptop: {ds[-1]['rows'] / 1e6:.0f} M rows in {ds[-1]['seconds']:.0f} s on 8 cores "
             f"({cs[-1]['speedup']:.1f}x faster than 1 core). Structured Streaming replay: {sf['input_files']} hourly files "
             f"from {sf['stations']} stations, 24-h sliding windows with watermark."], size=CAP, color=GREY)

# ================================================================== bottom band
BY = H - BOTTOM_BAND
rect(s, 0, BY - 2, W, BOTTOM_BAND + 2, LIGHT)
rect(s, 0, BY - 2, W, 2.5, TEAL)
bw4 = (W - 2 * M - 3 * 8) / 4
blocks = [
    ("Why air quality at a lake symposium?", TEAL, bullets([
        "Urban lakes receive what the air carries: PM, nitrogen (NO2, NH3) and sulphur settle on water and "
        "catchments, adding nutrients and acidity.",
        "Wetlands, lake buffers and tree cover are nature-based solutions: vegetation captures particles "
        "and water bodies cool the city.",
        "The same Spark pipeline can ingest lake water-quality sensors: monitor, detect anomalies, warn early."]), 18),
    ("Conclusions", NAVY, bullets([
        f"{dq['final_clean_rows'] / 1e6:.0f} M readings processed end-to-end on a laptop with PySpark; the same code runs on a cluster.",
        f"Our AQI matches CPCB's official AQI (r = {val['pearson_r']:.2f}).",
        "PM2.5 fell 16% at matched stations since 2019, but Delhi is far off the NCAP target.",
        f"1-day forecasts warn of {gbt_ew['hit_rate'] * 100:.0f}% of bad-air days and {gbt_ew['onset_capture'] * 100:.0f}% "
        "of episode onsets that persistence misses."]), 18),
    ("Recommendations", ORANGE, bullets([
        "Trigger GRAP stages from 1-3 day forecasts, not from today's AQI.",
        "Target hyper-local hotspots for enforcement and sensors.",
        "Publish CPCB data as an open, analysis-ready Parquet data lake.",
        "Measure NCAP progress with matched stations.",
        "Protect urban wetlands and green buffers inside city clean-air plans."]), 18),
    ("References & data", GREY, [
        "CPCB (2014) National Air Quality Index. CUPS/82/2014-15.",
        "XKDR Forum, India Air Quality Database (CC BY 4.0).",
        "Vonter, india-cpcb-aqi (ODbL), CPCB 2025 data.",
        "Hersbach et al. (2020) ERA5, QJRMS 146; CAMS via Open-Meteo.",
        "Zaharia et al. (2016) Apache Spark, CACM 59(11).",
        "MoEFCC (2019) NCAP; CAQM (2024) GRAP schedule.",
        "Code: Python 3.11, PySpark 3.5.5, Spark MLlib."], 15),
]
for i, (title, colr, body, sz) in enumerate(blocks):
    x = M + i * (bw4 + 8)
    rect(s, x, BY + 4, bw4, 11, colr, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    text(s, x + 2, BY + 4.3, bw4 - 4, 10.5, title, size=19, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x, BY + 17, bw4, BOTTOM_BAND - 22, body, size=sz, space_after=2)

for c in range(3):
    if cursor[c] > COL_BOTTOM:
        overflow.append((c, round(cursor[c] - COL_BOTTOM, 1)))
print("column ends (mm):", [round(v, 1) for v in cursor], "limit", COL_BOTTOM, "overflow", overflow)

pptx_path = OUT / "Poster_A1_SK_Riyan.pptx"
prs.save(pptx_path)
print("saved", pptx_path)

if "--pdf" in sys.argv:
    import comtypes.client  # noqa: E402
    pp = comtypes.client.CreateObject("PowerPoint.Application")
    pres = pp.Presentations.Open(str(pptx_path), WithWindow=False)
    pdf_path = OUT / "Poster_A1_SK_Riyan.pdf"
    pres.SaveAs(str(pdf_path), 32)
    pres.Close()
    pp.Quit()
    import fitz  # noqa: E402
    d = fitz.open(pdf_path)
    d[0].get_pixmap(dpi=40).save(OUT / "poster_preview.png")
    print("pdf", pdf_path, "pages", d.page_count, "size mm", round(d[0].rect.width / 72 * 25.4), "x",
          round(d[0].rect.height / 72 * 25.4))
