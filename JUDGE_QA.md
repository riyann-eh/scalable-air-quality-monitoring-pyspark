# LAKE 2026 Judge Q&A and 4-Minute Poster Talk

## 4-minute poster talk

### Opening, 20 seconds

“Good afternoon. I am SK Riyan from Chanakya University. This project turns India’s public CPCB air-quality record into a scalable PySpark monitoring and early-warning pipeline. It processes 137 million clean hourly readings from 2015 to 2025 and demonstrates an operational bulletin into November 2026.”

### Data and method, 45 seconds

“CPCB data arrive in different formats. I combined the hourly CPCB archive for 2015-2024 with full 15-minute CPCB data for 2025, then used PySpark to harmonise the files, aggregate 15-minute readings to hours, remove duplicates and stuck sensors, and store results as Parquet. I implemented the official CPCB National AQI with its 24-hour and 8-hour averaging rules. Against 372,000 CPCB-published station-day values, my AQI has correlation 0.89 and is within one AQI category 96.5% of the time.”

### Findings, 60 seconds

“The map and heatmap show the main result: a winter hotspot across Delhi-NCR and the Indo-Gangetic Plain. Delhi spent 45.5% of days in Poor-or-worse air during 2023-25. To make the trend fair, I compared only stations present in both 2019 and 2025. PM2.5 fell 15.6% nationally at those matched stations, but Delhi fell only 10%. The lockdown comparison shows PM2.5 down 42% and NO2 down 46% versus the same 2019 window, although I treat this as descriptive rather than causal. The station-level hotspot analysis flags Mundka, Anand Vihar and Jahangirpuri.”

### Forecast and warning, 70 seconds

“The key contribution is early warning. The Spark MLlib gradient-boosted-tree model uses AQI history, pollutants, calendar and weather. I trained on 2015-2022, tuned on 2023, and tested only on unseen 2024-25. One day ahead, it has an RMSE of 22 AQI points. A normal threshold catches 81% of Poor-or-worse days. I lowered the alert threshold to 184 after validation because missing a dangerous day matters more than a false alarm. This detects 90% of bad-air days and 61% of new episode onsets. A persistence rule cannot warn an onset because it only knows that today is already bad.”

### Wetland link and close, 45 seconds

“This fits the lake symposium because air and water share an urban catchment. Airborne particles, nitrogen and sulphur deposit into lake catchments, while wetlands, lake buffers and trees cool cities, manage runoff and provide nature-based pollution benefits. The same Spark streaming pipeline can ingest water-quality sensors. My recommendations are to trigger GRAP preparation from forecasts, target local hotspots, measure NCAP fairly with matched stations, publish analysis-ready data, and include urban wetlands in clean-air planning. Thank you.”

---

## Likely judge questions

### 1. Why is an air-quality project in a lake/wetland conference?

Atmospheric particles and nitrogen/sulphur compounds deposit directly on urban lakes and catchments. They can add nutrient and contaminant loads. Lakes, wetlands, riparian buffers and urban trees also cool cities, manage runoff and have pollution-mitigation co-benefits. The data architecture is transferable: station air data can be replaced or combined with pH, dissolved oxygen, turbidity, nutrient and conductivity sensors in lakes.

### 2. What exactly is “scalable” here?

The input contains 137.36 million clean readings. The pipeline stores them as year-partitioned Parquet and uses Spark SQL/window operations rather than loading everything in a spreadsheet. The core AQI workload processed all rows in 16.2 seconds on eight logical cores. The code uses standard Spark APIs, so the same scripts can run on a multi-node cluster by changing deployment configuration.

### 3. Why did you use PySpark instead of pandas?

Pandas is good for small, in-memory datasets. This archive has more than 137 million rows and includes repeated window calculations, joins and group-bys. Spark partitions the data and distributes work across cores or cluster executors. I used pandas only after Spark aggregation reduced data to small chart/model result tables.

### 4. How did you calculate AQI?

I implemented CPCB National AQI (2014). PM2.5, PM10, NO2, SO2 and NH3 use a 24-hour mean; CO and O3 use the maximum valid rolling 8-hour mean. Each concentration is converted using CPCB breakpoint interpolation. The maximum sub-index is AQI. I require at least three pollutants including PM, following CPCB's design.

### 5. How did you validate the AQI calculation?

I compared it with 372,421 station-days from CPCB's published AQI record. CPCB's record is raw hourly AQI, so I used a daily average only with at least 16 hours and capped values to 500, matching the official NAQI scale. The result is r = 0.892, median absolute difference 12.6 AQI points and 96.5% within one category. It is not perfect because both the raw source record and completeness differ.

### 6. Why do you say PM2.5 fell after 2019? Could that just be new monitoring stations?

I avoided that issue by using matched stations only: a station had to have adequate observations in both 2019 and 2025. This keeps the monitoring locations comparable. On 117 such stations, PM2.5 fell 15.6%. I do not claim that this proves a policy caused the fall.

### 7. Does the lockdown comparison prove traffic caused pollution?

No. It is a descriptive natural-experiment comparison. PM2.5 and NO2 were markedly lower in the same calendar period in 2020 than in 2019, which is consistent with lower activity. However, meteorology and regional transport also matter, so causal attribution would require a separate controlled study.

### 8. Why lower the warning threshold from AQI 201 to 184?

AQI 201 is still the legal `Poor` category threshold. The model score is uncertain. When the public-health cost of missing a dangerous day is high, an alert can be sent before the predicted AQI crosses 201. The threshold was selected on 2023 validation to catch at least 90% of Poor days. It increases recall from 81% to 90%, but it also increases false alarms to 33%. That trade-off is visible, not hidden.

### 9. What does 61% episode-onset capture mean?

An episode onset is the first Poor-or-worse day following a cleaner day. A persistence model cannot identify it in advance because today is still clean. The forecast model captures 61% of these first days one day in advance, which is the most useful point for preparation.

### 10. Why is weather important?

Wind disperses emissions. Rain removes particles by wet deposition. Humidity, temperature and solar radiation affect mixing and chemical formation. In the GBT model, weather contributes 26.2% of feature importance. AQI history still contributes 72.3%, which reflects persistence from day to day.

### 11. Are CAMS values real measurements?

No. CPCB readings are measured station observations. CAMS values are a Copernicus atmospheric model product. I calibrated CAMS using CPCB overlap data and labelled every 2026 result as a `CAMS, CPCB-calibrated estimate/forecast`, not as an official AQI measurement.

### 12. What does your streaming demo prove?

It proves the code path works with event-time data. I replayed 336 hourly files from 509 stations through Spark Structured Streaming, used 24-hour sliding windows and a watermark, and emitted station alerts. It is a reproducible technical demonstration, not a production deployment.

### 13. What are the strongest limitations?

Station siting is uneven; city averages are not population-weighted exposure; operational CPCB data have gaps; association is not causation; the 2026 bulletin is CAMS-based; and the benchmark is on one laptop, not a cloud cluster.

### 14. What would you implement next?

Add official real-time CPCB feeds, numerical weather forecasts, population-weighted exposure, health outcome data under ethical approvals, a web dashboard, and lake-sensor data for a linked air-water early-warning system.

## Numbers worth memorising

| Question | Number |
|---|---:|
| Clean records | 137.36 million |
| Stations / cities / states-UTs | 565 / 289 / 34 |
| Observational period | 2015-2025 |
| AQI validation correlation | 0.892 |
| AQI within one category | 96.5% |
| Matched-station PM2.5 change, 2019-25 | −15.6% |
| Lockdown PM2.5 / NO2 change | −42.2% / −45.9% |
| One-day GBT RMSE / MAE | 22.3 / 14.9 |
| Warning hit rate / onset capture | 90.3% / 60.9% |
| Early-warning threshold | 184 |
| Delhi Poor-or-worse days, 2023-25 | 45.5% |
| Core AQI full archive, 8 cores | 16.2 seconds |
