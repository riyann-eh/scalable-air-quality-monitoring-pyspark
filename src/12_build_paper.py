"""Create the 8-10 page LAKE 2026 paper draft (DOCX, then PDF using Word)."""
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
import json
import os
import sys

import config

OUT = config.PROJECT_DIR / "paper"
FIG = config.FIG_DIR
TBL = config.TABLE_DIR
OUT.mkdir(exist_ok=True)

facts = {p.stem: json.loads(p.read_text()) for p in TBL.glob("*.json")}
dq, aq = facts["data_quality_summary"], facts["aqi_summary"]
eda, an = facts["eda_facts"], facts["anomaly_facts"]
ew, bm = facts["early_warning_facts"], facts["benchmark"]
val = aq["validation_vs_cpcb_official_2017_2023"]
alert = ew["alert_evaluation_test_2024_2025"]
thr = alert["threshold"]
gbt_alert = alert[f"GBT early-warning (forecast>={thr})"]

D = Document()
sec = D.sections[0]
sec.top_margin, sec.bottom_margin = Cm(2.5), Cm(2.5)
sec.left_margin, sec.right_margin = Cm(2.5), Cm(2.5)
sec.page_width, sec.page_height = Cm(21), Cm(29.7)

styles = D.styles
styles["Normal"].font.name = "Times New Roman"
styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
styles["Normal"].font.size = Pt(10)
styles["Normal"].paragraph_format.line_spacing = 1.0
styles["Normal"].paragraph_format.space_after = Pt(4)
for name, size in [("Title", 14), ("Heading 1", 10), ("Heading 2", 10)]:
    st = styles[name]
    st.font.name = "Times New Roman"
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.font.size = Pt(size)
    st.font.bold = True
styles["Heading 1"].font.all_caps = True
styles["Heading 1"].paragraph_format.space_before = Pt(10)
styles["Heading 1"].paragraph_format.space_after = Pt(4)
styles["Heading 2"].paragraph_format.space_before = Pt(7)
styles["Heading 2"].paragraph_format.space_after = Pt(3)

# header/footer
header = sec.header.paragraphs[0]
header.text = "LAKE 2026 PAPER DRAFT | NOT SUBMITTED"
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
header.runs[0].font.size = Pt(8)
header.runs[0].font.italic = True
footer = sec.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = footer.add_run("SK Riyan | Chanakya University | ")
r.font.size = Pt(8)
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
footer._p.append(fld)


def p(text="", bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None):
    par = D.add_paragraph()
    par.alignment = align
    run = par.add_run(text)
    run.bold, run.italic = bold, italic
    if size:
        run.font.size = Pt(size)
    return par


def rich(parts, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    par = D.add_paragraph()
    par.alignment = align
    for txt, st in parts:
        r = par.add_run(txt)
        r.bold = st.get("bold", False)
        r.italic = st.get("italic", False)
        if st.get("size"):
            r.font.size = Pt(st["size"])
    return par


def h(txt, level=1):
    return D.add_heading(txt, level=level)


def fig(name, caption, width=6.2):
    # Slightly reduced figures keep the submitted draft inside the organiser's 8-10 page limit.
    width = width * 0.86
    D.add_picture(str(FIG / f"{name}.png"), width=Inches(width))
    D.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cp = p(caption, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=9)
    cp.paragraph_format.space_after = Pt(5)


def table(headers, rows, widths=None):
    t = D.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for i, x in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = str(x)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for r in cell.paragraphs[0].runs:
            r.bold = True
            r.font.size = Pt(8)
    for row in rows:
        cells = t.add_row().cells
        for i, x in enumerate(row):
            cells[i].text = str(x)
            for rr in cells[i].paragraphs[0].runs:
                rr.font.size = Pt(8)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    D.add_paragraph().paragraph_format.space_after = Pt(1)


def page():
    # Let Word flow sections naturally. This keeps the requested 8-10 page paper length
    # without leaving sparse figure-only overflow pages.
    pass


# ================================================================ Page 1
p("SCALABLE AIR-QUALITY MONITORING AND EARLY WARNING FOR URBAN INDIA USING PYSPARK", bold=True,
  align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
p("SK Riyan", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12)
p("BCA (Hons.) Data Science, 4th Year, School of Engineering, Chanakya University, Bengaluru", italic=True,
  align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
p("E-mail: riyanmd475@gmail.com", align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
p("Paper draft prepared for LAKE 2026. This document has not been submitted to the conference.", italic=True,
  align=WD_ALIGN_PARAGRAPH.CENTER, size=9)

h("SYNOPSIS")
p(f"India's continuous air-quality monitoring network produces a large, fragmented sensor record. This study develops an end-to-end PySpark pipeline for scalable monitoring and early warning using Central Pollution Control Board (CPCB) observations from 2015 to 2025. The pipeline harmonises hourly CPCB data for 2015-2024 with 15-minute CPCB data for 2025, stores records as partitioned Parquet, removes duplicate, invalid and stuck-sensor values, and computes the CPCB National Air Quality Index (NAQI). The cleaned archive contains {dq['final_clean_rows'] / 1e6:.1f} million hourly readings from {dq['final_stations']} stations in {dq['final_cities']} cities. Calculated AQI agrees with {val['n'] / 1e3:.0f} thousand CPCB-published station-day values (r = {val['pearson_r']:.2f}; median absolute difference {val['median_abs_err']:.1f} points). Analysis identifies persistent Indo-Gangetic winter pollution, a matched-station PM2.5 decline of 16% from 2019 to 2025, and a 42% reduction in the 2020 lockdown comparison. A Spark MLlib gradient-boosted-tree model uses AQI history, pollutant mix, calendar features and weather for 1-3 day prediction. On unseen 2024-2025 data, a recall-tuned 1-day warning detects 90% of Poor-or-worse city-days and 61% of episode onsets. Streaming and a calibrated CAMS demonstration show an operational path. Urban wetlands and green buffers are linked nature-based solutions because atmospheric deposition and heat-island processes connect air quality to lake ecosystems.")
p("Keywords: air quality; PySpark; National Air Quality Index; early warning; CPCB; gradient-boosted trees; urban wetlands; nature-based solutions.", bold=True, align=WD_ALIGN_PARAGRAPH.LEFT)

h("1. INTRODUCTION")
p("Air pollution is a data-intensive environmental-management problem. India operates a national continuous ambient-air-quality monitoring network under CPCB and State Pollution Control Boards. The network grew from 30 active stations in this archive in 2015 to 549 in 2025. It records particulate matter, gases and meteorological variables at hourly or finer intervals. These measurements can identify current risk, but their volume, missing data and heterogeneous formats make timely analysis difficult with spreadsheet workflows.")
p("This work addresses four questions: (i) can the nationwide CPCB archive be converted into a reproducible, analysis-ready PySpark data lake; (ii) where and when do city-level pollution burdens peak; (iii) can current and forecast meteorology improve next-day AQI prediction; and (iv) can predictions be translated into transparent, health-protective early warnings? The study directly addresses LAKE 2026 themes on Big Data, AI/ML monitoring, smart sensing, pollution management and predictive decision support.")

# ================================================================ Page 2
page()
h("2. MATERIALS AND METHODS")
h("2.1 Data sources")
p("Three data streams were used. First, hourly CPCB CAAQM readings were accessed through the XKDR India Air Quality Database, which republishes CPCB continuous-monitoring records as partitioned Parquet. This supplied 2015-2024 data and limited 2025 overlap. Second, CPCB 15-minute readings for the full 2025 calendar year were obtained from the Vonter india-cpcb-aqi release and averaged to station-hour values. Together, the raw sources contained 210.6 million observations. Third, ERA5 daily weather reanalysis was accessed through Open-Meteo for the ten focus cities. Temperature, humidity, wind speed, wind direction, pressure, precipitation and solar radiation were included as forecast-model covariates. Copernicus Atmosphere Monitoring Service (CAMS) PM2.5 and PM10 data accessed through Open-Meteo were used only for the post-2025 live demonstration.")
table(["Source", "Period", "Role"], [
    ["XKDR / CPCB CAAQM", "2015-2024", f"{dq['xkdr_rows_raw_2015_2026'] / 1e6:.1f} M raw hourly readings; core historical archive"],
    ["Vonter / CPCB CAAQM", "2025", f"{dq['vonter_rows_raw_15min_2025'] / 1e6:.1f} M 15-minute readings; aggregated hourly"],
    ["ERA5 via Open-Meteo", "2015-Oct 2026", "Historical daily weather covariates"],
    ["CAMS via Open-Meteo", "Aug-Nov 2026", "Recent/forecast PM2.5 and PM10 live-demo inputs"]], [4.0, 3.0, 9.0])
h("2.2 PySpark ingest, cleaning and storage")
p("The pipeline uses Python 3.11, PySpark 3.5.5 and Parquet. Input tables are harmonised to a long station-hour-pollutant structure. The CPCB pollutants considered in NAQI are PM2.5, PM10, NO2, SO2, NH3, CO and O3. The 2025 15-minute values are averaged to hours. Cleaning retains CPCB CAAQM records, removes null and negative values, excludes zero PM values, checks pollutant-specific physical limits, de-duplicates station-pollutant-hour records and detects flat-line runs of 24 or more repeated hours using Spark window functions. A total of 760,449 flat-line readings were removed. The final data lake contains 137.36 million clean hourly readings.")
fig("fig00_pipeline", "Figure 1. Reproducible PySpark architecture. Large files and Spark temporary data reside on a local data volume; code and deliverables remain in the project workspace.", 6.25)

# ================================================================ Page 3
page()
h("2.3 CPCB National Air Quality Index")
p("The NAQI follows CPCB (2014). PM2.5, PM10, NO2, SO2 and NH3 use a 24-hour mean and require at least 16 valid hourly values. CO and O3 use the maximum valid 8-hour running mean, requiring at least six readings per window. For each pollutant concentration C, its sub-index I is calculated through the CPCB piecewise-linear breakpoint equation:")
p("I = [(I_high − I_low) / (C_high − C_low)] × (C − C_low) + I_low", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
p("The station-day AQI is the maximum sub-index if at least three pollutants are available and at least one is particulate matter. City-day AQI is the mean of valid station AQIs. This produces 866,299 valid station-days and 430,801 city-days. Validation uses CPCB's published hourly station AQI: daily values are capped at NAQI's 500 ceiling and averaged only on days with at least 16 reported hours, making the published raw hourly series comparable to the calculated daily AQI.")
table(["Validation metric", "Result"], [
    ["Station-days compared (2017-2023)", f"{val['n']:,}"], ["Pearson correlation", f"{val['pearson_r']:.3f}"],
    ["Mean absolute error", f"{val['mae']:.1f} AQI points"], ["Median absolute error", f"{val['median_abs_err']:.1f} AQI points"],
    ["Same CPCB category", f"{val['category_exact_match'] * 100:.1f}%"],
    ["Within one CPCB category", f"{val['category_within_one'] * 100:.1f}%"]], [9.0, 7.0])
h("2.4 Analysis, anomaly detection and fair comparisons")
p("The exploratory analysis summarises annual, monthly and hourly patterns. To avoid treating monitoring-network expansion as an environmental trend, 2019-2025 comparisons retain only stations present with adequate annual coverage in both endpoint years. For the lockdown comparison, 25 March-31 May 2020 is compared with the same 2019 calendar window, using stations with adequate coverage in both years. This is a descriptive natural experiment; weather, regional transport and season-specific factors are not controlled well enough for causal attribution.")
p("A city-day spike is defined as AQI at least 200 and at least three standard deviations above its trailing 30-day baseline, after at least 20 baseline days. A Poor-or-worse episode is a consecutive run of days with AQI ≥ 201. A hyper-local hotspot is a station whose daily AQI exceeds its city mean by more than 50 points frequently in 2024-2025, among cities with at least three reporting stations.")
fig("fig09_station_map", "Figure 2. 2025 annual mean PM2.5 at 460 CPCB stations with at least 120 valid days. Northern and industrial hotspots dominate; map points are monitoring locations, not spatial interpolation.", 4.3)

# ================================================================ Page 4
page()
h("2.5 Forecasting and early-warning design")
p("The forecast model uses ten focus cities: Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Ahmedabad, Pune, Lucknow and Patna. City-day data are augmented with AQI lags (1, 2 and 6 days), 7-day and 30-day summaries, pollutant concentrations, seasonality encoded as sine/cosine of day-of-year, weekday, a Diwali-window flag and daily weather. Gradient-boosted trees (GBT), random forest, linear regression and persistence (today's AQI as tomorrow's) are compared. Training uses 2015-2022; the GBT hyperparameters are selected on 2023; 2024-2025 is a strictly held-out test period.")
p("For the warning application, a Poor-or-worse day means AQI ≥ 201. A lower threshold than 201 can be rational when missing a bad day has a larger public-health cost than issuing a precautionary warning. Therefore, 2023 validation selects the lowest GBT forecast threshold achieving at least 90% recall. This was AQI 184. Results report recall, precision, false-alarm ratio and onset capture, where an onset is a Poor-or-worse day preceded by a cleaner day.")
h("2.6 Streaming and live demonstration")
p("Spark Structured Streaming replays station-hour PM2.5 data for 1-14 November 2025 as 336 sequential hourly files. It forms event-time 24-hour sliding windows every hour, applies a two-hour watermark and reports stations crossing the PM2.5 Poor-equivalent threshold. For the post-CPCB-archive live demonstration, CAMS PM2.5 and PM10 are calibrated separately for each focus city using 2024 CPCB overlap, then evaluated against 2025. CAMS estimates are labelled as model-based estimates rather than regulatory measurements.")
fig("fig01_network_growth", "Figure 3. Monitoring-network expansion and clean hourly data volume. The fast growth motivates distributed data processing.", 5.5)

# ================================================================ Page 5
page()
h("3. RESULTS")
h("3.1 Spatial and temporal pollution burden")
p("The 2025 map includes 460 stations with a sufficient annual PM2.5 record. Of these, 248 exceeded India's annual PM2.5 NAAQS of 40 µg m⁻³, and all 460 exceeded the WHO annual guideline of 5 µg m⁻³. The highest station means in this data subset occur in Delhi-NCR, including a Charkhi Dadri station (106.9 µg m⁻³), followed by Delhi and Gurugram stations. Byrnihat, Assam also stands out at 104.9 µg m⁻³. These results identify monitoring locations rather than the full exposure of city populations.")
p("Across the ten focus cities in 2023-2025, mean daily AQI is highest in Delhi (about 210), Patna (170) and Lucknow (131), and lowest in Bengaluru (76), Chennai (78) and Hyderabad (83). Delhi recorded Poor-or-worse air on 45.5% of analysed days, whereas Bengaluru recorded Good or Satisfactory air on 85.1% of days. The monthly heatmap shows strong seasonal concentration in northern cities. Delhi's mean November AQI is 3.5 times its August AQI. The diurnal analysis shows that winter night-time PM2.5 increases, consistent with shallow mixing and stable boundary layers, while afternoon concentrations fall.")
fig("fig02_city_ranking", "Figure 4. Focus-city AQI ranking and category shares, 2023-2025. Values are mean city-day AQI from valid station-day AQIs.", 6.2)
fig("fig03_monthly_heatmap", "Figure 5. Monthly mean AQI, 2015-2025. Missing tiles represent months with fewer than 15 valid city-days.", 6.2)

# ================================================================ Page 6
page()
h("3.2 Trends, lockdown comparison and Diwali")
p("At 117 stations with adequate observations in both 2019 and 2025, annual mean PM2.5 fell from 75.8 to 64.0 µg m⁻³, a 15.6% reduction. City-level matched-station changes range from roughly −10% in Delhi to −38% in Lucknow; small samples for Ahmedabad, Chennai and Patna require caution. Although the direction is encouraging, Delhi remains far from the NCAP reduction ambition and above national standards. The matched-station design is important: a simple comparison of all stations would be distorted by the many cleaner or differently located stations that joined later.")
p("During the 25 March-31 May lockdown period, average PM2.5 was 42.2% lower and NO2 was 45.9% lower than in the same 2019 window across 133 matched stations. This is consistent with the reduction in traffic, industrial and construction activity but should not be interpreted as a fully causal estimate. In Delhi, the mean PM2.5 for the two days after Diwali was 66.1% above the preceding week average over the 2015-2025 series. The figure also shows why attribution to one festival is difficult: Diwali occurs during the region's broader post-monsoon/stubble-burning episode.")
fig("fig06_trend_matched", "Figure 6. PM2.5 trend using the same stations in both endpoints. The right panel annotates the number of matched stations for each city.", 6.2)
fig("fig07_lockdown", "Figure 7. Descriptive comparison of the 2020 lockdown window with the same calendar period in 2019; it is not a causal attribution study.", 5.5)
fig("fig08_diwali", "Figure 8. Delhi city mean PM2.5 in the 10 days before and after Diwali, 2015-2025. The dashed curve is the multi-year mean.", 5.5)

# ================================================================ Page 7
page()
h("3.3 Spikes, episodes and hotspots")
p("The rolling z-score detector identifies 4,317 health-relevant spike days in 240 cities. Forty-four percent occur in October and November. This concentration supports season-specific preparedness. Delhi's largest Poor-or-worse episodes include 126 consecutive days between 31 October 2015 and 4 March 2016 and 104 days from 20 October 2023 to 31 January 2024. Conditional persistence is high: after a Poor-or-worse day in Delhi, the following day is Poor-or-worse 88.5% of the time, compared with an unconditional rate of 52.3%.")
p("The hotspot analysis exposes within-city inequity that is hidden by city averages. In 2024-2025, Mundka exceeded the Delhi city mean by 47 AQI points on average, with Anand Vihar (+44), Jahangirpuri (+44) and Wazirpur (+37) also prominent. This ranking should guide siting of additional sensors and focused inspection, while recognising that station placement and data completeness affect the result.")
fig("fig11_spikes_delhi", "Figure 9. Delhi city AQI and the trailing 30-day baseline. Red markers meet the health-relevant spike definition: z ≥ 3 and AQI ≥ 200.", 6.2)
fig("fig12_episodes_persistence", "Figure 10. Pollution persistence supports early warning: a bad day makes another bad day more likely, but cannot warn about episode onset by itself.", 6.2)
fig("fig13_hotspots", "Figure 11. Stations persistently worse than their own city average, 2024-2025. Values are mean station AQI minus city AQI.", 5.7)

# ================================================================ Page 8
page()
h("3.4 Forecast skill and early-warning evaluation")
p("The best validated focus-city model is a GBT with maximum depth 4 and 150 boosting iterations. On unseen 2024-2025 data, the 1-day GBT produces RMSE 22.3 AQI points, MAE 14.9 and R² 0.896. It improves on persistence (RMSE 25.2) and retains an advantage as the horizon increases: at 3 days, GBT RMSE is 28.8 compared with 38.0 for persistence. The all-city 1-day model covers 254 cities and 398,816 trainable city-days, fits in 25 seconds in the local test setting, and improves RMSE from 34.7 (persistence) to 31.7.")
p("Feature importance is transparent at the group level: air-quality history contributes 72.3%, weather 26.2% and city identity 1.5%. Today's AQI is dominant, followed by recent AQI, PM2.5, wind speed and rain. These patterns are physically plausible: weather affects dispersion, wet deposition and secondary-pollutant formation, but previous pollution carries substantial short-term information.")
p("At the 184 early-warning threshold, the 1-day GBT warns 90.3% of Poor-or-worse test days versus 77.1% for a simple persistence rule at AQI 201. The warning captures 60.9% of episode onsets; persistence at 201 captures none because it cannot flag tomorrow's first bad day until today is already bad. The trade-off is a higher false-alarm ratio (32.6% versus 22.8%). This trade-off is explicit and should be set with public-health agencies, not assumed to be optimal.")
fig("fig14_model_skill", "Figure 12. Held-out test skill, 2024-2025. The GBT forecast is consistently more accurate than persistence; the early-warning threshold prioritises recall.", 6.2)
fig("fig15_feature_importance", "Figure 13. GBT feature importance at the 1-day horizon. Group summaries: air-quality history 72.3%, weather 26.2%, city identity 1.5%.", 5.5)
fig("fig17_alert_evaluation", "Figure 14. Health-protective warning evaluation on 7,300 unseen forecasts. Onset capture is the key advantage over persistence.", 5.5)

# ================================================================ Page 9
page()
h("3.5 Streaming, live demonstration and scalability")
p("The Structured Streaming replay read 155,967 PM2.5 records from 509 stations over 336 hourly files. It completed 14 micro-batches, emitted 147,589 valid station-window estimates and processed approximately 609 rows per second on the study laptop. The pipeline's event-time windows and watermark handle late data without recomputing the entire history. In a production deployment, the same logic would consume a message broker or object-store arrival stream and write alerts to an API or dashboard.")
p("For 2026 demonstration, the CAMS PM forecast was calibrated against 2024 CPCB data separately in each focus city and tested on 2025. Calibration improves the 2025 city-day MAE from 50.6 to 37.8 AQI points and correlation from 0.69 to 0.73. It is useful as a supplementary forecast when station data are unavailable, but it is not a substitute for regulatory CPCB measurements. The 1-4 November 2026 demonstration forecast indicates Delhi in Poor to Very Poor conditions, with a predicted rise into the 300s on 3-4 November.")
p("For the core daily-AQI calculation, the full 137.36-million-row archive completed in 16.2 seconds on eight logical cores, compared with 45.9 seconds on one core. The measured 2.83× speed-up is below ideal because of physical-core, disk and local-mode limits. The benchmark demonstrates practical scaling in this environment, but it should not be treated as a cloud-cluster benchmark.")
fig("fig19_live_2026", "Figure 15. Live CAMS-based, CPCB-calibrated demonstration for October-November 2026. Shaded/forecast portions are estimates, not measured CPCB AQI.", 6.2)
fig("fig20_scalability", "Figure 16. Measured PySpark scalability for the core NAQI workload on a Windows laptop with 24 GB RAM and 8 logical cores.", 6.0)

# ================================================================ Page 10
page()
h("4. LINK TO WETLANDS, LIMITATIONS AND RECOMMENDATIONS")
h("4.1 Air quality and lake ecosystems")
p("The project fits LAKE 2026 because urban air and lake systems share a catchment and a set of stressors. Atmospheric particulate matter can carry metals and organic contaminants; nitrogen oxides and ammonia contribute reactive nitrogen deposition; and sulphur compounds can contribute acidity. These loads can enter lakes directly or through stormwater runoff. Conversely, urban wetlands, lake buffers, riparian vegetation and tree canopy are nature-based infrastructure: they cool local microclimates, retain stormwater, capture a portion of deposited particles and provide ecological co-benefits. The present pipeline can be extended to lake water-quality, weather, flow and biodiversity sensors, allowing one data architecture to detect both air- and water-quality anomalies.")
h("4.2 Limitations")
p("CPCB data are operational monitoring records and contain gaps, station-placement differences and unvalidated raw values. The city AQI is an average of reporting station AQIs and is not population-weighted exposure. The model predicts city-average AQI rather than individual exposure and uses reanalysis/target-day weather as a proxy for the weather forecast available operationally. CAMS live-demo values are calibrated model estimates. Trend and lockdown comparisons are descriptive, not causal. Finally, the benchmark uses one laptop and does not measure a distributed cloud cluster.")
h("4.3 Recommendations")
for x in [
    "Publish CPCB CAAQM records in an official, versioned, analysis-ready Parquet data lake with station metadata and clear data-quality flags.",
    "Use 1-3 day AQI forecasts to trigger preparatory GRAP actions, alongside current AQI, with thresholds set jointly by environmental and health agencies.",
    "Prioritise repeated hotspot stations such as Mundka, Anand Vihar and Jahangirpuri for local source assessment, enforcement and denser monitoring.",
    "Assess NCAP progress with matched-station or population-weighted indicators so that network expansion is not mistaken for an air-quality trend.",
    "Include urban lakes, wetlands, riparian buffers and tree cover in city clean-air plans as multi-benefit nature-based infrastructure.",
    "Extend the pipeline with water-quality sensors (temperature, pH, dissolved oxygen, conductivity, nutrients and turbidity) to build a cross-media urban environmental early-warning system."]:
    rich([("• ", {"bold": True}), (x, {})], align=WD_ALIGN_PARAGRAPH.JUSTIFY)
h("5. CONCLUSION")
p(f"This study converted {dq['final_clean_rows'] / 1e6:.1f} million CPCB records into a reproducible PySpark monitoring, analysis and early-warning workflow. The NAQI calculation agrees well with published CPCB daily values (r = {val['pearson_r']:.2f}), identifies seasonal, regional and hyper-local burdens, and supports held-out next-day predictions. The recall-tuned warning detects {gbt_alert['hit_rate'] * 100:.0f}% of Poor-or-worse city-days and {gbt_alert['onset_capture'] * 100:.0f}% of episode onsets one day in advance. Open data, transparent model evaluation and explicit warning trade-offs are necessary for responsible environmental decision support. Combining this system with urban wetland monitoring can strengthen nature-based, community-centred environmental management.")
h("ACKNOWLEDGEMENT")
p("The author acknowledges the Central Pollution Control Board for the monitoring network; XKDR Forum and Vonter for accessible data releases; Open-Meteo, ECMWF ERA5 and CAMS for environmental data services; and Chanakya University for academic support. This work used public data and did not collect personal data.")
h("REFERENCES")
refs = [
    "CAQM. 2024. Schedule of the Graded Response Action Plan (GRAP). Commission for Air Quality Management, National Capital Region and Adjoining Areas.",
    "CPCB. 2014. National Air Quality Index. Central Pollution Control Board, Ministry of Environment, Forest and Climate Change, Government of India. CUPS/82/2014-15.",
    "Hersbach, H. et al. 2020. The ERA5 global reanalysis. Quarterly Journal of the Royal Meteorological Society 146, 1999-2049. https://doi.org/10.1002/qj.3803.",
    "MoEFCC. 2019. National Clean Air Programme. Ministry of Environment, Forest and Climate Change, Government of India.",
    "Open-Meteo. 2026. Open-Meteo weather and air-quality APIs, including ERA5 and CAMS data. https://open-meteo.com/.",
    "Vonter. 2026. india-cpcb-aqi: 15-minute air quality and hourly AQI measurements in India, sourced from CPCB. Open Database License. https://github.com/Vonter/india-cpcb-aqi.",
    "XKDR Forum. 2026. India Air Quality Database: hourly CPCB continuous-monitoring network readings. CC BY 4.0. https://airquality.xkdr.org/.",
    "Zaharia, M. et al. 2016. Apache Spark: a unified engine for big data processing. Communications of the ACM 59(11), 56-65. https://doi.org/10.1145/2934664."]
for i, x in enumerate(refs, 1):
    p(f"{i}. {x}", align=WD_ALIGN_PARAGRAPH.LEFT, size=9)
h("AUTHOR BIO-DATA (62 WORDS)")
p("SK Riyan is a fourth-year BCA (Hons.) Data Science student at the School of Engineering, Chanakya University, Bengaluru. His academic interests include scalable data engineering, environmental analytics, machine learning and spatial decision support. This project applies PySpark, time-series analysis and explainable machine learning to transform public air-quality data into practical early-warning information for cities and, in future, connected lake and wetland monitoring.")
h("RECOMMENDATIONS FOR LAKE 2026 FORUM")
p("Promote open, quality-flagged environmental data; integrate air, lake and wetland sensor networks; include forecast-based early warnings in local action plans; and protect urban wetlands, vegetated lake buffers and tree cover as climate and pollution-resilience infrastructure.")

path = OUT / "Paper_Draft_SK_Riyan_LAKE2026.docx"
D.save(path)
print("saved", path)

if "--pdf" in sys.argv:
    import comtypes.client
    word = comtypes.client.CreateObject("Word.Application")
    word.Visible = False
    doc = word.Documents.Open(str(path))
    pdf = OUT / "Paper_Draft_SK_Riyan_LAKE2026.pdf"
    doc.SaveAs(str(pdf), FileFormat=17)
    doc.Close(False)
    word.Quit()
    import fitz
    f = fitz.open(pdf)
    print("pdf", pdf, "pages", f.page_count)
    for i in range(f.page_count):
        f[i].get_pixmap(dpi=50).save(config.DEVELOPMENT_DIR / f"paper_{i+1:02d}.png")
