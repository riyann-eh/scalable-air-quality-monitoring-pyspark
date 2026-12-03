# Requirements Document

## Introduction

This feature delivers a production-grade, publicly hostable showcase website for the project *Scalable Air-Quality Monitoring and Early Warning for Urban India using PySpark*. Today the project consists of PySpark scripts (`src/01`–`src/09`), static figures (`outputs/figures`), result tables (`outputs/tables`), processed Parquet data (`data/processed`, about 1.9 GB) and PDF deliverables (poster, poster template, slides, paper draft). No frontend exists.

The website presents the project's goals, method, findings, forecast and early-warning results, and research downloads, with interactive features that let visitors explore the data themselves. The site is static: a Python export step pre-aggregates the existing Parquet/CSV/JSON outputs into compact static data files at build time, and the deployed site has no runtime backend.

The site must report every number accurately and carry the project's honesty caveats: CAMS-derived 2026 values are calibrated model estimates and never regulatory AQI; lockdown and Diwali comparisons are descriptive, not causal; the benchmark ran on one laptop, not a cluster; the paper is an unsubmitted draft; GRAP-like labels are illustrative, not official CAQM notifications.

**Explicit exclusion:** the website has no "About the author" page and no author-biography section. The author's name may appear only in citation text, document credits and the footer credit line.

**Out of scope:** choosing the production domain, configuring the Static_Host and deploying the Website are handled by the project owner. The Site_Build only produces a deployable static directory.

## Glossary

- **Website**: The complete static showcase site delivered by this feature, including all pages, interactive components and static data files.
- **Export_Pipeline**: The Python build-time script that reads `data/processed` Parquet tables and `outputs/tables` files and writes the Static_Data_Bundle.
- **Static_Data_Bundle**: The set of compact static data files (JSON) written by the Export_Pipeline and served by the Website.
- **Fact_Registry**: A single file in the Static_Data_Bundle that holds every headline number shown on the Website, each with a value, unit, display precision, source file and caveat key.
- **Site_Build**: The build process that compiles the Website into a directory of static files ready to deploy.
- **Static_Host**: A static file-hosting service such as Vercel, Netlify or GitHub Pages.
- **NAQI**: CPCB National Air Quality Index (2014), as implemented in `src/aqi.py` with breakpoints and categories from `src/config.py`.
- **AQI_Category**: One of the six NAQI categories: Good (0–50), Satisfactory (51–100), Moderate (101–200), Poor (201–300), Very Poor (301–400), Severe (401–500).
- **Poor_Plus_Day**: A city-day with observed AQI of 201 or higher.
- **Episode_Onset**: A 1-day Test_Predictions record whose label (observed AQI on the target date) is 201 or higher and whose same-city observed city-day AQI on the issue date is below 201, matching `src/07_early_warning.py`.
- **Focus_City**: One of the ten cities in `config.FOCUS_CITIES`: Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Ahmedabad, Pune, Lucknow, Patna.
- **Test_Predictions**: The held-out 2024–2025 Focus_City forecasts in `outputs/tables/test_predictions_focus.csv` with columns city, date, label, prediction (forecast AQI) and horizon (days ahead). The `date` column is the issue date on which the forecast is made. The `label` column is the observed AQI on the target date, which is the issue date plus `horizon` days.
- **Alert_Threshold**: The forecast AQI value at or above which an early-warning alert is issued. The project's selected value is 184.
- **Hit_Rate**: The number of Poor_Plus_Days with a 1-day-ahead forecast at or above the Alert_Threshold, divided by the number of Poor_Plus_Days.
- **Onset_Capture**: The number of Episode_Onsets with a 1-day-ahead forecast at or above the Alert_Threshold, divided by the number of Episode_Onsets.
- **False_Alarm_Ratio**: The number of alerts issued on days that are not Poor_Plus_Days, divided by the total number of alerts issued.
- **Threshold_Explorer**: The interactive component that lets a visitor change the Alert_Threshold and see the resulting Hit_Rate, Onset_Capture and False_Alarm_Ratio.
- **Warning_Replay**: The "Would you have been warned?" component that shows, for a selected Focus_City and target date, the forecast issued in advance, the observed AQI and the alert outcome.
- **Station_Map**: The interactive map of CPCB monitoring stations with a year slider covering 2015–2025.
- **City_Calendar**: The calendar heatmap of daily city AQI for a selected city across 2015–2025.
- **AQI_Calculator**: The in-browser NAQI calculator that converts visitor-entered pollutant concentrations into sub-indices, AQI and AQI_Category.
- **Cleaning_Funnel**: The animated visual of record counts at each data-preparation stage, from raw rows to final clean rows.
- **Streaming_Replay_View**: The animation of station 24-hour AQI status over the Structured Streaming replay period of 1–14 November 2025.
- **Story**: A scroll-driven narrative section ("scrollytelling") for one finding: the matched-station trend, the 2020 lockdown comparison or the Delhi Diwali window.
- **CAMS_Estimate**: Any value derived from Copernicus CAMS model output, including the calibrated 2026 city AQI estimates and the November 2026 bulletin.
- **Caveat_Notice**: A visible text notice attached to a value, chart or section stating its limitation (for example "Model estimate, not regulatory AQI").
- **Shareable_State**: The URL query-string encoding of an interactive component's selections (for example threshold, city, date or calculator inputs).
- **Category_Swatch**: The visual token that represents an AQI_Category using the official CPCB colour together with the category's text label.

## Requirements

### Requirement 1: Static, hostable site build

**User Story:** As the project owner, I want the Website to build into plain static files, so that I can host the Website on a free Static_Host without running a server.

#### Acceptance Criteria

1. WHEN the Site_Build runs and completes successfully, THE Site_Build SHALL exit with status code zero and produce a single output directory whose files are limited to these types: HTML, CSS, JavaScript, JSON, image files, font files and PDFs. The directory SHALL contain no Parquet files and no server-side executable scripts.
2. WHEN the output directory is served by a plain static file server with no server-side processing, THE Website SHALL load every page and every interactive component (Threshold_Explorer, Warning_Replay, Station_Map, City_Calendar, AQI_Calculator, Cleaning_Funnel, Streaming_Replay_View and each Story) with zero failed requests, and without a runtime backend, database or server-side API.
3. WHERE a deployment base path is configured (for example "/repository-name"), THE Site_Build SHALL prefix every internal link, asset URL and Static_Data_Bundle URL with that base path, so that every internal link and asset resolves with zero "not found" responses when the Website is served from that GitHub Pages project subpath.
4. WHERE no deployment base path is configured, THE Site_Build SHALL generate internal links and asset URLs relative to the site root ("/").
5. IF any Static_Data_Bundle file is missing or fails schema validation, including a Fact_Registry entry that lacks a value, unit, display precision, source file or caveat key, THEN THE Site_Build SHALL stop with a non-zero exit status, print an error message that names each missing or invalid file and the failed rule, and leave any previously built output directory unchanged.
6. WHILE all requests to origins other than the Website's own origin are blocked, THE Website SHALL render every page and run every interactive feature with all of its data, and SHALL not require an API key or a third-party runtime data service.
7. THE Site_Build SHALL produce an output directory no larger than 200 MB in total, with no single file larger than 25 MB.
8. THE Site_Build SHALL emit a separate HTML file for each page, so that when a visitor loads any page URL directly, including a URL carrying a Shareable_State query string, the Static_Host returns that page without server-side rewrite rules.

### Requirement 2: Build-time data export

**User Story:** As the project owner, I want a script that converts the existing Parquet and table outputs into small static data files, so that the Website can show real project data without shipping the 1.9 GB data lake.

#### Acceptance Criteria

1. WHEN the Export_Pipeline runs, THE Export_Pipeline SHALL read inputs only from `data/processed` and `outputs/tables`, write the Static_Data_Bundle to a single output directory given in its configuration, and exit with status zero once every file has been written and has passed schema validation.
2. THE Export_Pipeline SHALL write each Static_Data_Bundle file to conform to a JSON schema for that file type, ship those schemas with the Export_Pipeline, and validate every written file against its schema before exiting with status zero.
3. IF a required input file or Parquet table is missing, cannot be read, or lacks a column that the Export_Pipeline needs, THEN THE Export_Pipeline SHALL exit with a non-zero status and an error message that names the missing or unreadable input and, where applicable, the missing column.
4. WHEN the Export_Pipeline runs twice with unchanged inputs and unchanged configuration, THE Export_Pipeline SHALL produce byte-identical output files, with no run timestamps or other values that change between runs (idempotence).
5. THE Export_Pipeline SHALL export every record so that parsing the exported JSON reproduces the source value (round-trip property): each numeric field within 0.5 × 10^-d of the source value, where d (0 to 6) is the number of decimal places declared for that field in its schema; integer counts exactly; text values exactly; dates exactly in ISO 8601 YYYY-MM-DD form; and source missing or NaN values as JSON null, never as 0.
6. WHEN the Export_Pipeline finishes writing the Static_Data_Bundle, THE Export_Pipeline SHALL print to standard output the name and the uncompressed size in bytes of every file it wrote.
7. IF any exported file exceeds 1.5 MB (1,572,864 bytes) before compression, THEN THE Export_Pipeline SHALL exit with a non-zero status and an error message that names the oversize file and its size in bytes.
8. THE Export_Pipeline SHALL write the Fact_Registry with every headline number listed in Requirement 3. Each entry SHALL have a value computed from its named source file and rounded to its display precision, a unit, a display precision, a source file inside `data/processed` or `outputs/tables`, and a caveat key that either names a defined Caveat_Notice or marks the fact as having no caveat.
9. IF a written file fails validation against its JSON schema, THEN THE Export_Pipeline SHALL exit with a non-zero status and an error message that names the failing file and the first field that violates the schema.
10. IF a headline number listed in Requirement 3 cannot be computed because its source value is missing or null, THEN THE Export_Pipeline SHALL exit with a non-zero status and an error message that names the headline number and its source file.
11. IF the Export_Pipeline exits with a non-zero status, THEN THE Export_Pipeline SHALL leave the configured output directory exactly as it was before the run, with no partially written or partially replaced Static_Data_Bundle files.

### Requirement 3: Accurate headline facts

**User Story:** As a visitor or judge, I want every number on the Website to match the project's recorded results, so that I can trust what I read.

#### Acceptance Criteria

1. THE Website SHALL read every headline number from the Fact_Registry during the Site_Build. A headline number is any project result shown in page text, stat cards, chart titles, chart annotations or Caveat_Notices. No page source file SHALL contain a headline number as literal text.
2. THE Fact_Registry SHALL contain these values from the project outputs: 137,363,218 clean readings; 565 stations; 289 cities; 34 states/UTs; coverage 1 January 2015 to 31 December 2025; AQI validation r = 0.892, median absolute difference 12.6, 96.5% within one category over 372,421 station-days; matched-station PM2.5 change −15.6% over 117 stations and Delhi −10.1%; lockdown PM2.5 −42.2% and NO2 −45.9% over 133 matched stations; 1-day GBT RMSE 22.3, MAE 14.9, R² 0.896; Alert_Threshold 184 with Hit_Rate 90.3%, Onset_Capture 60.9% and False_Alarm_Ratio 32.6%; streaming replay 155,967 readings, 509 stations and 609 rows per second; benchmark 45.9 s on 1 core, 16.2 s on 8 logical cores and 2.83× speed-up. Each entry SHALL have a non-empty value, unit, display precision and source file. The display precision of each entry SHALL equal the number of decimal places shown in this list.
3. WHEN the Site_Build runs, THE Site_Build SHALL check three things: every Fact_Registry key referenced by a page exists in the Fact_Registry, every Fact_Registry entry has a non-empty value, unit, display precision and source file, and every caveat key in the Fact_Registry matches a defined Caveat_Notice.
4. IF a page references a Fact_Registry key that does not exist, THEN THE Site_Build SHALL stop with an error that names the page and the missing key, and SHALL produce no deployable output directory.
5. THE Website SHALL display each Fact_Registry value with these formatting rules: the value is rounded half away from zero to the entry's display precision; integer parts of 1,000 or more use comma thousands separators; negative values use a leading minus sign; the unit or symbol recorded in the entry (for example %, s, ×) appears; and the value shows as the same text on every page where the same key appears.
6. WHERE a Fact_Registry entry has a caveat key, THE Website SHALL show the matching Caveat_Notice in one of two ways. The notice can sit in the same card, chart or section as the value and be visible without any visitor interaction. Otherwise, a link placed directly next to the value SHALL reveal the Caveat_Notice or scroll to it with a single click or tap.
7. IF a Fact_Registry entry lacks a value, unit, display precision or source file, or has a caveat key that matches no defined Caveat_Notice, THEN THE Site_Build SHALL stop with an error that names the key and the missing field or caveat key, and SHALL produce no deployable output directory.
8. WHEN the Export_Pipeline writes the Fact_Registry, THE Export_Pipeline SHALL read each entry's value from the entry's source file instead of copying it from a manually maintained list.
9. IF a value the Export_Pipeline reads from a source file differs from the value listed in criterion 2 after both are rounded to the entry's display precision, THEN THE Export_Pipeline SHALL stop with an error that names the key, the expected value and the value read, and SHALL leave any existing Fact_Registry file unchanged.

### Requirement 4: Site structure and navigation

**User Story:** As a visitor, I want clear navigation between the main pages, so that I can find the part of the project I care about.

#### Acceptance Criteria

1. THE Website SHALL provide these 10 pages, each at its own distinct URL path: Home, Explore, Forecast & Early Warning, Findings, Method & Pipeline, AQI Calculator, Air & Water, Research & Downloads, Limitations & Data Attribution, and a 404 page.
2. THE Website SHALL display a header navigation at the top of every page, including the 404 page, containing exactly one link to each of the 9 pages listed in Requirement 4.1 other than the 404 page, in the same order on every page.
3. WHILE the viewport width is below 768 CSS pixels, THE Website SHALL hide the header navigation links behind a single menu button that opens and closes the full list of 9 links when activated by pointer, touch, Enter key or Space key, and SHALL expose the open or closed state of the list through the menu button's `aria-expanded` attribute.
4. WHILE a page listed in Requirement 4.1 other than the 404 page is displayed, THE Website SHALL mark the header navigation link for that page, and no other link, with the `aria-current="page"` attribute and with a visual style that differs from the other header links in at least one property other than colour (for example underline or font weight).
5. THE Website SHALL display on every page, including the 404 page, a footer containing an attribution link for each external data source presented on the Website (including CPCB and Copernicus CAMS), a licence note for each attributed data source, a link to the Limitations & Data Attribution page, and the project credit line.
6. WHEN a visitor requests a URL path on the Website that does not match any page listed in Requirement 4.1, THE Website SHALL display the 404 page containing the header navigation and a link to the Home page, without redirecting the browser to a different URL.
7. THE Website SHALL omit any "About the author" page, author-biography section or author-biography navigation link.
8. WHILE the viewport width is 768 CSS pixels or wider, THE Website SHALL display all 9 header navigation links inline in the header without a menu button.
9. WHILE the viewport width is below 768 CSS pixels and the header navigation menu is open, WHEN the visitor activates a link in the menu or presses the Escape key, THE Website SHALL close the menu, set the menu button's `aria-expanded` attribute to false, and, for the Escape key, move keyboard focus to the menu button.

### Requirement 5: Home page

**User Story:** As a first-time visitor, I want a polished landing page that explains the project in seconds, so that I understand the goal and know where to go next.

#### Acceptance Criteria

1. THE Home page SHALL display the project title "Scalable Air-Quality Monitoring and Early Warning for Urban India using PySpark", a tagline of one sentence of at most 25 words, and a goals statement that names all four project goals: scalable processing of the CPCB record, a validated NAQI implementation, fair trend measurement and day-ahead early warning.
2. THE Home page SHALL display exactly seven headline number cards, one each for clean readings, stations, cities, states/UTs, AQI validation agreement (the percentage of station-days within one AQI_Category), 1-day GBT forecast RMSE and early-warning Hit_Rate, with each card showing a text label, the Fact_Registry value at its recorded display precision and its unit, and with every value read from the Fact_Registry entry listed in Requirement 3.2.
3. THE Home page SHALL state on the Hit_Rate card that the value is computed at the Alert_Threshold of 184 on the held-out 2024–2025 Test_Predictions, with both values read from the Fact_Registry.
4. THE Home page SHALL display three call-to-action links labelled with the destination page names Explore, Forecast & Early Warning and AQI Calculator, and WHEN a visitor activates a call-to-action link by pointer or by keyboard (Enter key), THE Website SHALL navigate to the named page, including under a configured deployment base path.
5. THE Home page SHALL display the pipeline stages from raw CPCB data ingestion to early-warning alerts as an ordered sequence, with each stage showing a name and a description of at most one sentence, and SHALL include a link from the pipeline summary to the Method & Pipeline page.
6. THE Home page SHALL display the LAKE 2026 context as text: the 15th Biennial Lake Symposium, 18–20 November 2026, Technical Session 12, poster presentation.
7. WHERE the November 2026 bulletin is shown on the Home page, THE Home page SHALL label every bulletin value as a CAMS_Estimate and SHALL display a Caveat_Notice adjacent to the bulletin stating that the values are calibrated model estimates and not regulatory AQI.
8. THE Home page SHALL display, without requiring scrolling past the headline number cards or any click or hover, a statement that the Website is a research demonstration and not an official CPCB or government air-quality alert service.
9. WHEN the Home page loads in a viewport of 1280×720 CSS pixels or 375×667 CSS pixels, THE Home page SHALL show the project title, the tagline and at least one call-to-action link within the initial viewport without scrolling.
10. THE Home page SHALL omit any author biography, author photograph or author-profile link, and SHALL show the author's name only in the footer credit line.

### Requirement 6: Station map with year slider

**User Story:** As a visitor, I want an animated map of India's monitoring stations over 2015–2025, so that I can see how the network grew and where air is worst.

#### Acceptance Criteria

1. THE Station_Map SHALL plot each station that qualifies for the selected year (as defined in criterion 10) at the latitude and longitude recorded for that station in `data/processed/station_daily`, coloured with the Category_Swatch colour of the AQI_Category of the station's annual mean AQI, where annual mean AQI is the arithmetic mean of the station's valid-day AQI values in the selected calendar year, rounded to the nearest integer.
2. THE Station_Map SHALL provide a year slider with 11 discrete positions, one for each calendar year from 2015 to 2025 inclusive, SHALL display the selected year as a four-digit number, and SHALL have 2025 selected when the Station_Map first loads.
3. WHEN the visitor changes the selected year by dragging or clicking the slider or by pressing an arrow key while the slider has focus, THE Station_Map SHALL, within 1 second, show only the stations that qualify for that year and display a station count equal to the number of stations plotted, showing 0 when no station qualifies.
4. WHEN the visitor activates the play control, THE Station_Map SHALL advance the selected year by one at a constant interval between 0.8 and 2 seconds, starting with the year after the currently selected year (or with 2015 if 2025 is selected), and SHALL stop with 2025 selected after 2025 has been displayed.
5. WHEN the visitor activates the pause control or changes the year slider during playback, THE Station_Map SHALL stop advancing the year and keep the currently displayed year selected.
6. WHEN the visitor hovers over, keyboard-focuses or taps a station marker, THE Station_Map SHALL show the station name, city, annual mean AQI for the selected year as an integer, the AQI_Category text label and the number of valid days for the selected year, and SHALL hide this information when the pointer leaves the marker, focus moves away, or the visitor taps outside the marker.
7. THE Station_Map SHALL provide a keyboard-accessible, screen-reader-readable table alternative with one row per station plotted for the selected year, a row count equal to the displayed station count, columns for station name, city, annual mean AQI, AQI_Category and number of valid days, rows sorted by annual mean AQI from highest to lowest, and contents that update whenever the selected year changes.
8. THE Station_Map SHALL render the India base outline from a boundary file bundled into the Site_Build output (with no request to a third-party server at view time), derived from the Natural Earth "Admin 0 – Countries, point-of-view" dataset for India (the IND point-of-view version, public domain). The outline SHALL depict India's boundary as officially claimed by India, including all of Jammu & Kashmir, Ladakh and Arunachal Pradesh. THE Station_Map SHALL display, on or directly below the map, visible attribution text naming Natural Earth as the source and stating that the data is in the public domain.
9. THE Station_Map SHALL display a legend of all six AQI_Categories using Category_Swatches, ordered from Good to Severe, with each swatch showing the category's AQI range as defined in the AQI_Category glossary entry.
10. THE Export_Pipeline SHALL include a station in the Static_Data_Bundle for a given year from 2015 to 2025 only if the station has a non-null latitude and longitude and at least 240 valid days in that calendar year, where a valid day is a station-day in `data/processed/station_daily` with a non-null daily AQI, matching the coverage rule used for `outputs/tables/station_annual_pm25.csv`.
11. IF the Station_Map's data from the Static_Data_Bundle or its boundary file fails to load or cannot be parsed, THEN THE Station_Map SHALL display, in place of the map, an error message indicating that the station map data is unavailable, SHALL disable the year slider and play control, and SHALL leave all other sections of the page displayed and usable.

### Requirement 7: City exploration and calendar heatmap

**User Story:** As a visitor, I want to explore any city's daily air quality over eleven years, so that I can see seasonal patterns and bad-air periods.

#### Acceptance Criteria

1. THE Explore page SHALL provide a city selector listing every city with at least one city-day AQI value in the Static_Data_Bundle, each city exactly once. The ten Focus_Cities SHALL come first, in the order Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Ahmedabad, Pune, Lucknow, Patna, followed by all other cities in alphabetical order.
2. WHEN the visitor selects a city, THE City_Calendar SHALL display exactly 4,018 cells, one per calendar day from 1 January 2015 to 31 December 2025, grouped into eleven year blocks labelled 2015 to 2025 in chronological order. Each day that has a city AQI value SHALL be filled with the Category_Swatch colour of its AQI_Category, assigned by the NAQI category rule: below 51 is Good, 51 to below 101 is Satisfactory, 101 to below 201 is Moderate, 201 to below 301 is Poor, 301 to below 401 is Very Poor, and 401 or higher is Severe.
3. THE City_Calendar SHALL render every day without a city AQI value in a single "No data" style that differs from all six Category_Swatch colours, and SHALL show a legend listing the six AQI_Categories from Good to Severe, each with its Category_Swatch, followed by a "No data" entry in that style.
4. WHEN the visitor hovers over, keyboard-focuses or taps a City_Calendar cell, THE City_Calendar SHALL show the cell's date (day, month and year), the city AQI truncated to a whole number, and the AQI_Category name. For a "No data" cell, it SHALL show the date and the label "No data" in place of the AQI value and AQI_Category.
5. WHEN the visitor selects a city, THE Explore page SHALL request exactly one city calendar data file from the Static_Data_Bundle, the file for the selected city, and SHALL request no calendar data file for any other city.
6. WHEN the visitor selects a city, THE Explore page SHALL display, if `city_monthly_climatology.csv` contains the city, its monthly AQI climatology as 12 values for January to December, and, if `city_category_share_2023_2025.csv` contains the city, its 2023–2025 shares of the six AQI_Categories as percentages to one decimal place. For each of these two tables that does not contain the selected city, the Explore page SHALL show a notice stating that the data is not available for that city where the chart would otherwise appear.
7. THE Explore page SHALL display the city ranking of mean AQI for 2023–2025 from `city_mean_aqi_2023_2025.csv`. The ranking SHALL list every city in that file exactly once, ordered from highest to lowest mean AQI, with a rank number and the mean AQI rounded to the nearest whole number. WHILE a city is selected that appears in the ranking, its row SHALL be highlighted in a style distinct from all other rows.
8. FOR ALL city calendar files, each calendar day from 1 January 2015 to 31 December 2025 SHALL appear exactly once, the count of cells with data plus the count of "No data" cells SHALL equal 4,018, and the count of cells with data SHALL equal the number of non-null city AQI values for that city in that date range in the `data/processed/city_daily` source (invariant).
9. WHEN the Explore page loads with no city specified, THE Explore page SHALL select Delhi in the city selector and display Delhi's City_Calendar.
10. IF the selected city's calendar data file fails to load, cannot be parsed, or has not finished loading within 10 seconds, THEN THE Explore page SHALL show an error message indicating that the city's data could not be loaded. It SHALL show no partial City_Calendar cells for that city, keep the city selector enabled, and offer a retry control that requests the same file again.
11. IF the visitor selects another city before the previous city's calendar data file has finished loading, THEN THE City_Calendar SHALL show only the most recently selected city's data, and SHALL never show the earlier city's cells after the later selection has been made.

### Requirement 8: Forecast results

**User Story:** As a judge, I want to see how the forecast model performs against a simple baseline, so that I can judge whether the model adds value.

#### Acceptance Criteria

1. THE Forecast & Early Warning page SHALL display a results table of the held-out 2024–2025 test results from `model_results_focus.csv` containing exactly six rows, one for each pairing of model ("Persistence (AQI today)" and "GBT (full)") with horizon (1, 2 and 3 days). Each row SHALL show the test sample size n, RMSE and MAE in AQI points to 1 decimal place, R² to 3 decimal places, and Poor_Plus_Day recall as a percentage to 1 decimal place, matching these values: horizon 1: Persistence n 7,300, RMSE 25.2, MAE 15.9, R² 0.868, recall 77.1%; GBT n 7,300, RMSE 22.3, MAE 14.9, R² 0.896, recall 80.8%. Horizon 2: Persistence n 7,290, RMSE 33.8, MAE 21.9, R² 0.761, recall 66.7%; GBT n 7,290, RMSE 27.3, MAE 18.5, R² 0.844, recall 79.3%. Horizon 3: Persistence n 7,280, RMSE 38.0, MAE 24.8, R² 0.698, recall 63.8%; GBT n 7,280, RMSE 28.8, MAE 19.8, R² 0.826, recall 77.8%.
2. THE Forecast & Early Warning page SHALL display, next to the results table, a label stating that the Poor_Plus_Day recall column counts a Poor_Plus_Day as detected when the forecast AQI is 201 or higher, and that this column differs from the Hit_Rate at the Alert_Threshold of 184.
3. THE Forecast & Early Warning page SHALL state the time-based split as training 2015–2022, validation 2023 and held-out test 2024–2025, and SHALL state that the held-out test years were used for neither training nor model tuning.
4. THE Forecast & Early Warning page SHALL display the 1-day GBT (full) feature-group importance from `feature_importance_h1.csv` as percentages to 1 decimal place: air-quality history 72.3%, weather 26.2% and city identity 1.5%. The three values SHALL sum to 100.0%. The page SHALL state that weather covers all weather features for today and the target day, city identity covers the city indicator features, and air-quality history covers all remaining features, including AQI lags and rolling statistics, today's pollutant concentrations, season, day of week and the Diwali flag.
5. THE Forecast & Early Warning page SHALL display a predicted-versus-observed scatter chart of the 1-day Test_Predictions (rows with horizon equal to 1). The chart SHALL plot one point per city-day, with observed AQI on the horizontal axis, forecast AQI on the vertical axis, both axes labelled in AQI units, and a reference line where forecast equals observed.
6. WHEN a visitor selects an option in the Focus_City filter of the predicted-versus-observed chart, THE Forecast & Early Warning page SHALL redraw the chart within 500 milliseconds, showing only that city's 1-day Test_Predictions (730 points per Focus_City). The filter SHALL offer "All Focus_Cities" (7,300 points, the default on page load) and each of the ten Focus_Cities.
7. THE Forecast & Early Warning page SHALL display a per-city table from `alert_eval_by_city.csv` with one row for each of the ten Focus_Cities, showing the count of 1-day Poor_Plus_Days, the Hit_Rate and the False_Alarm_Ratio at the Alert_Threshold of 184. Rates SHALL be shown as percentages to 1 decimal place, matching: Ahmedabad 27 days, 66.7%, 67.3%; Chennai 4, 25.0%, 50.0%; Delhi 336, 95.8%, 20.3%; Kolkata 78, 87.2%, 40.4%; Lucknow 108, 82.4%, 42.6%; Mumbai 4, 50.0%, 89.5%; Patna 204, 93.6%, 29.3%; Pune 22, 72.7%, 46.7%.
8. IF a Focus_City has zero Poor_Plus_Days in the held-out test period (Bengaluru and Hyderabad in the current data), THEN THE Forecast & Early Warning page SHALL show the Poor_Plus_Day count as 0 and SHALL display "not applicable", with a note that no Poor_Plus_Days and no alerts occurred, in place of both the Hit_Rate and the False_Alarm_Ratio, instead of 0.0%.
9. IF a Static_Data_Bundle file needed by the results table, feature-group importance, predicted-versus-observed chart or per-city table fails to load or cannot be parsed, THEN THE Forecast & Early Warning page SHALL show an error message in place of that component stating that the forecast results could not be loaded, SHALL show no placeholder or zero values for that component, and SHALL keep all other page components displayed.

### Requirement 9: Interactive alert-threshold explorer

**User Story:** As a visitor, I want to move the alert threshold and watch the trade-off change, so that I understand why the project chose 184 instead of 201.

#### Acceptance Criteria

1. THE Threshold_Explorer SHALL provide a slider for the Alert_Threshold covering 120 to 250 inclusive in steps of 1. The slider SHALL start at 184 when no Shareable_State threshold is present. It SHALL be operable by mouse drag, touch drag and keyboard, where each Left or Down arrow key press lowers the Alert_Threshold by 1 and each Right or Up arrow key press raises it by 1. The current Alert_Threshold SHALL be shown as an integer next to the slider.
2. WHEN the visitor changes the Alert_Threshold, THE Threshold_Explorer SHALL, within 100 ms of the input event, recompute from the 1-day Test_Predictions and display Hit_Rate, Onset_Capture and False_Alarm_Ratio as percentages rounded to one decimal place, and the alert count as an integer, where an alert is a record whose forecast AQI is greater than or equal to the Alert_Threshold.
3. THE Threshold_Explorer SHALL show a labelled mark on the slider at 184 identifying it as the project threshold and a labelled mark at 201 identifying it as the regulatory Poor threshold, with both marks visible at every slider position.
4. THE Threshold_Explorer SHALL display the persistence baseline at threshold 201 for comparison, independent of the slider position, where the persistence baseline issues an alert when the observed city-day AQI on the issue date is 201 or higher: Hit_Rate 77.1%, Onset_Capture 0.0% and False_Alarm_Ratio 22.8%.
5. WHEN the Alert_Threshold equals 184, THE Threshold_Explorer SHALL display Hit_Rate 90.3%, Onset_Capture 60.9% and False_Alarm_Ratio 32.6%, each rounded to one decimal place and equal to the corresponding Fact_Registry value.
6. WHEN the Alert_Threshold equals 201, THE Threshold_Explorer SHALL display Hit_Rate 80.8%, Onset_Capture 35.2% and False_Alarm_Ratio 22.5%, each rounded to one decimal place.
7. FOR ALL pairs of integer thresholds t1 < t2 within 120 to 250, THE Threshold_Explorer SHALL compute a Hit_Rate, Onset_Capture and alert count at t2 that are less than or equal to the corresponding values at t1 (monotonicity property).
8. FOR ALL integer thresholds within 120 to 250, THE Threshold_Explorer SHALL compute Hit_Rate and Onset_Capture between 0 and 1 inclusive and, whenever the alert count is 1 or more, a False_Alarm_Ratio between 0 and 1 inclusive, so that every displayed percentage lies between 0.0% and 100.0% (invariant).
9. IF the alert count at the current Alert_Threshold is zero, THEN THE Threshold_Explorer SHALL display "Not defined (no alerts)" in place of the False_Alarm_Ratio percentage, and SHALL display Hit_Rate 0.0%, Onset_Capture 0.0% and alert count 0.
10. THE Threshold_Explorer SHALL treat each 1-day Test_Predictions record's date as the issue date and its label as the observed AQI on the target date (the issue date plus 1 day). It SHALL count a record as a Poor_Plus_Day when its label is 201 or higher. It SHALL count a record as an Episode_Onset when its label is 201 or higher and the observed city-day AQI for the same Focus_City on the issue date is below 201, using the issue-date city-day AQI that the Export_Pipeline joins from the processed city-day table on city and issue date, matching `src/07_early_warning.py`.
11. WHEN the visitor stops changing the Alert_Threshold for 500 ms, THE Threshold_Explorer SHALL announce the current Alert_Threshold, Hit_Rate, Onset_Capture, False_Alarm_Ratio and alert count once through a polite live region, and SHALL NOT announce intermediate values during a continuous drag or key repeat.
12. THE Threshold_Explorer SHALL count exactly 7,300 1-day forecasts, 783 Poor_Plus_Days and 179 Episode_Onsets, and these counts SHALL be the same at every Alert_Threshold.
13. IF the Static_Data_Bundle file holding the 1-day Test_Predictions fails to load, THEN THE Threshold_Explorer SHALL disable the slider, show no recomputed metric values, and display an error message stating that the threshold data could not be loaded, while the persistence baseline values in criterion 4 remain displayed.

### Requirement 10: "Would you have been warned?" replay

**User Story:** As a visitor, I want to pick a city and a day and see whether the system would have warned me the day before, so that I can feel what early warning means in practice.

#### Acceptance Criteria

1. THE Warning_Replay SHALL let the visitor select one Focus_City and one target date, meaning the day the air was experienced, from 2 January 2024 to 1 January 2026 inclusive. This is the range of issue dates 1 January 2024 to 31 December 2025 plus one day. THE Warning_Replay SHALL not accept a target date outside that range.
2. WHEN the visitor selects a Focus_City and a target date D that has a 1-day Test_Predictions record (horizon 1, issue date D − 1), THE Warning_Replay SHALL display within 1 second, without a page reload, the issue date D − 1, the 1-day forecast AQI, the observed AQI on D, and the AQI_Category of both the forecast and the observed AQI. AQI values SHALL be rounded to the nearest whole number, and each AQI_Category SHALL be assigned from the unrounded value using the NAQI category rule in `src/aqi.py`.
3. WHEN the visitor selects a Focus_City and a target date D that has a 1-day Test_Predictions record, THE Warning_Replay SHALL classify the outcome as exactly one of the following: "Warned and bad air came" (hit) when an alert fired and the observed AQI on D is 201 or higher; "Bad air came without warning" (miss) when no alert fired and the observed AQI on D is 201 or higher; "Warning but air stayed below Poor" (false alarm) when an alert fired and the observed AQI on D is below 201; "No warning, no bad air" (correct rejection) when no alert fired and the observed AQI on D is below 201.
4. WHEN the visitor selects a Focus_City and a target date D, THE Warning_Replay SHALL display the 2-day forecast AQI with its issue date D − 2 if a horizon-2 Test_Predictions record exists, and the 3-day forecast AQI with its issue date D − 3 if a horizon-3 record exists. Both SHALL be rounded to the nearest whole number. For any horizon without a record, THE Warning_Replay SHALL show an indication that no forecast exists for that horizon.
5. WHEN the visitor selects a target date D that is an Episode_Onset for the selected Focus_City, meaning the observed AQI on D is 201 or higher and the city's observed AQI on D − 1 is below 201, THE Warning_Replay SHALL label D as an episode onset. THE Warning_Replay SHALL not apply this label when the observed AQI on D − 1 is missing.
6. WHEN the visitor selects a Focus_City and a target date D, THE Warning_Replay SHALL display a strip of 14 consecutive calendar days from D − 7 to D + 6 inclusive. The strip SHALL show the observed AQI and the 1-day forecast AQI for each target day and visually mark D. Each day without a 1-day Test_Predictions record SHALL appear as a gap with no interpolated value.
7. WHEN the visitor changes the Alert_Threshold in the Threshold_Explorer, THE Warning_Replay SHALL use the new Alert_Threshold to recompute the alert indicator and the outcome classification within 1 second. The selected Focus_City and target date SHALL stay unchanged and the page SHALL not reload.
8. WHEN the visitor activates the "Surprise me" control, THE Warning_Replay SHALL pick one Focus_City and Episode_Onset target-date pair at random from all Episode_Onsets that have a 1-day Test_Predictions record. THE Warning_Replay SHALL set both the city and date selections to that pair and display the results defined in criteria 2 to 6.
9. IF the visitor selects a target date within the range in criterion 1 that has no 1-day Test_Predictions record for the selected Focus_City, THEN THE Warning_Replay SHALL display a message stating that no forecast exists for that date. In that case it SHALL display no 1-day forecast value, alert indicator or outcome classification, and SHALL keep the selected Focus_City and target date.
10. FOR ALL 1-day Test_Predictions records, overall and for each Focus_City, and for every Alert_Threshold value the Threshold_Explorer allows, the counts of hits, misses, false alarms and correct rejections SHALL sum to the total number of 1-day records, and hits plus misses SHALL equal the number of Poor_Plus_Days among those records (invariant).
11. WHEN the visitor selects a Focus_City and a target date D that has a 1-day Test_Predictions record, THE Warning_Replay SHALL display the current Alert_Threshold value and whether an alert fired. An alert fires if and only if the unrounded 1-day forecast AQI is at or above the Alert_Threshold.

### Requirement 11: November 2026 CAMS bulletin

**User Story:** As a visitor, I want to see the 2026 operational demonstration, so that I can see how the system would run beyond the observed data, without mistaking estimates for measurements.

#### Acceptance Criteria

1. WHEN the Forecast & Early Warning page loads, THE Website SHALL display (a) the November 2026 bulletin from `live_bulletin_nov2026.csv` as a table of the ten Focus_Cities, in the file's row order, against the four dates 1, 2, 3 and 4 November 2026, where each of the 40 cells shows the AQI value as a whole number together with the AQI_Category (as a Category_Swatch) and the GRAP-like label taken from the record for the same city and date in `live_2026_city_aqi.csv`, and (b) the daily city estimates from `live_2026_city_aqi.csv` for all ten Focus_Cities from 1 October to 4 November 2026 (per city, 31 records of kind "estimate" for 1–31 October and 4 records of kind "forecast" for 1–4 November), with each value rounded to the nearest whole number.
2. THE Website SHALL label every displayed CAMS_Estimate value, in bulletin cells, chart legends and chart tooltips, with the text "CAMS, CPCB-calibrated estimate" where the record's kind is "estimate" and "CAMS, CPCB-calibrated forecast" where the record's kind is "forecast".
3. WHEN the Forecast & Early Warning page loads, THE Website SHALL display the CAMS calibration check in the same section as the bulletin, visible without any visitor interaction, using values from the Fact_Registry: a 2025 test MAE of 50.6 AQI points before calibration and 37.8 AQI points after calibration, computed over 3,650 city-days (ten Focus_Cities × 365 days of 2025), each MAE shown to one decimal place.
4. THE Website SHALL draw CAMS_Estimate values in every chart with a style that differs from observed CPCB values in at least one non-colour attribute (line pattern, marker shape or fill pattern), and the chart legend SHALL contain one entry for observed CPCB values and one entry for CAMS_Estimate values that name the style used for each.
5. WHEN a bulletin cell or daily estimate carries a GRAP-like label other than "No alert", THE Website SHALL display the advice text mapped to that exact label in `grap_advice.json` ("Stage I - Watch", "Stage II - Warning", "Stage III - Alert" or "Stage IV - Emergency") beside the label, together with a Caveat_Notice stating that the labels are illustrative and not official CAQM notifications.
6. THE Website SHALL display a Caveat_Notice in the November 2026 bulletin section, visible without any visitor interaction, stating that the bulletin and daily city estimates are calibrated CAMS model estimates and not regulatory AQI.
7. IF `live_bulletin_nov2026.csv` does not contain exactly the ten Focus_Cities and the four dates 1–4 November 2026, or a bulletin value does not equal the matching "forecast" record's AQI in `live_2026_city_aqi.csv` rounded to the nearest whole number, or a record's kind is neither "estimate" nor "forecast", or a GRAP-like label is neither "No alert" nor a key in `grap_advice.json`, THEN THE Export_Pipeline SHALL stop without writing the Static_Data_Bundle and report the file and record that failed the check, so that the Site_Build fails.
8. IF the static data file for the November 2026 bulletin fails to load in the browser, THEN THE Website SHALL show an error message in the bulletin section indicating that the 2026 demonstration data is unavailable, show no bulletin, estimate or calibration numbers in that section, and keep the rest of the Forecast & Early Warning page working.

### Requirement 12: Findings page and scrollytelling stories

**User Story:** As a visitor, I want the key findings told as short visual stories, so that I can understand what changed and why it matters.

#### Acceptance Criteria

1. THE Findings page SHALL contain exactly three Stories, in this order: the 2019–2025 matched-station PM2.5 trend, the 2020 lockdown comparison and the Delhi Diwali window.
2. WHEN the top edge of a Story step crosses the vertical midpoint of the browser viewport, in either scroll direction, THE Story SHALL update the associated chart to the state described by that step and SHALL complete any transition within 1,000 ms.
3. THE matched-trend Story SHALL state that only stations with adequate valid data in both 2019 and 2025 are compared, and SHALL show the national matched-station annual mean PM2.5 change from 75.8 µg/m³ to 64.0 µg/m³ (−15.6%) across 117 stations and the Delhi change of −10.1% across 37 matched stations.
4. THE lockdown Story SHALL display the 25 March–31 May 2020 changes versus the same 2019 calendar window, PM2.5 −42.2% across 133 matched stations and NO2 −45.9% across 130 matched stations, with a Caveat_Notice stating the comparison is descriptive and not causal shown in the same Story step as those numbers.
5. THE Diwali Story SHALL display the Delhi PM2.5 change of +66.1% for the mean of the two days after Diwali relative to the preceding-week average, together with a chart of Delhi city mean PM2.5 from 10 days before to 10 days after Diwali for each year from 2015 to 2025 from `delhi_diwali_window.csv`, with a Caveat_Notice stating the comparison is descriptive and not causal shown in the same Story step as the +66.1% value.
6. THE Findings page SHALL display all 15 rows of the 2024–2025 station hotspot table from `hotspots_2024_2025.csv`, ordered from highest to lowest mean daily AQI excess over the city mean, showing for each station its name, city, mean AQI excess, percentage of days more than 50 AQI points above the city mean, number of days and mean AQI, with Mundka (+47.1), Anand Vihar (+44.4) and Jahangirpuri (+43.5) at ranks 1, 3 and 4.
7. THE Findings page SHALL display the seasonality result (Delhi November/August AQI ratio 3.5×), the Delhi Poor_Plus_Day share for 2023–2025 (45.5%) and the next-day persistence result (in Delhi, 88.5% of days following a Poor_Plus_Day are also Poor_Plus_Days, versus a 52.3% base rate of Poor_Plus_Days).
8. THE Findings page SHALL display the spike-day summary, 4,317 spike days across 240 cities with 44.0% in October–November, together with the definition of a spike day as a city-day with AQI of at least 200 and at least three standard deviations above its trailing 30-day baseline, computed only after at least 20 baseline days.
9. WHILE the visitor's browser or operating system reports a reduced-motion preference, THE Story SHALL switch each chart directly to the state of the current step without animated transitions.
10. THE Findings page SHALL take each number stated in criteria 3, 4, 5, 7 and 8 from its Fact_Registry entry and SHALL display it at the precision shown in those criteria.
11. IF the data for a Story chart or for the hotspot table fails to load, THEN THE Findings page SHALL show an error message saying the data is unavailable in place of that chart or table, and SHALL keep the Story step text, the other charts and all Caveat_Notices visible.

### Requirement 13: Method & Pipeline page

**User Story:** As a technical reviewer, I want to see how the data were processed end to end, so that I can judge whether the method is sound and scalable.

#### Acceptance Criteria

1. THE Method & Pipeline page SHALL display these ten pipeline stages as a numbered sequence in this order, each with a text label: (1) download, (2) harmonise, (3) aggregate 15-minute to hourly, (4) clean, (5) write year-partitioned Parquet, (6) compute station-day and city-day AQI, (7) analyse, (8) forecast, (9) alert, (10) stream. The clean stage SHALL be described as range, duplicate and stuck-sensor (flat-line) checks.
2. THE Method & Pipeline page SHALL list four data sources, each with its coverage period: XKDR India Air Quality Database, 2015–2024 CPCB station data; Vonter 2025 CPCB 15-minute data, full year 2025; ERA5 weather via Open-Meteo, 2015 to October 2026; CAMS via Open-Meteo, August to November 2026. The CAMS entry SHALL carry a Caveat_Notice stating that CAMS_Estimate values are model estimates and not regulatory AQI.
3. THE Method & Pipeline page SHALL describe the NAQI method with all of the following: a 24-hour calendar-day mean for PM2.5, PM10, NO2, SO2 and NH3, valid only when at least 16 hourly values exist; the maximum rolling 8-hour mean within the day for CO and O3, where each 8-hour window is valid only when it has at least 6 hourly values; breakpoint linear interpolation of each sub-index, capped at 500; station AQI as the maximum sub-index; station AQI reported only when at least three pollutants are available and at least one of them is PM2.5 or PM10; and city-day AQI as the mean of that city's station AQIs on that day.
4. THE Method & Pipeline page SHALL display the AQI validation results against official CPCB AQI for 2017–2023, read from the Fact_Registry and rendered at each entry's display precision: 372,421 station-days compared, Pearson correlation 0.892, MAE 27.3, median absolute difference 12.6, exact AQI_Category match 69.1% and AQI_Category match within one level 96.5%.
5. THE Method & Pipeline page SHALL display the benchmark results read from the Fact_Registry: the full 137,363,218-row AQI workload took 45.9 s on 1 core and 16.2 s on 8 logical cores, a 2.83× speed-up (45.9 ÷ 16.2). It SHALL also show the test machine as a Windows laptop with 8 logical cores, 24 GB RAM and Spark 3.5.5 in local mode.
6. THE Method & Pipeline page SHALL explain the two validation comparison rules next to the validation results: published CPCB hourly AQI values are capped at the NAQI ceiling of 500, and a station-day is compared only when it has at least 16 valid hourly values.
7. THE Method & Pipeline page SHALL show a Caveat_Notice in the same section as the benchmark results, visible without any visitor interaction, stating that the benchmark ran on a single laptop and is not a cluster benchmark.
8. IF a Fact_Registry entry referenced by the Method & Pipeline page is missing or has no value, THEN THE Site_Build SHALL fail with an error that names the missing entry, and THE Website SHALL NOT be produced with a hard-coded or placeholder value in its place.

### Requirement 14: Animated data-cleaning funnel

**User Story:** As a technical reviewer, I want to see how many records survive each cleaning rule, so that I can see the data-quality work behind the numbers.

#### Acceptance Criteria

1. THE Cleaning_Funnel SHALL display, from the Static_Data_Bundle and in this pipeline order, the stage counts recorded in `data_quality_summary.json`: (a) raw inputs, shown as two separate counts: 191,810,462 XKDR rows and 18,838,322 Vonter 15-minute readings; (b) 138,123,667 CPCB hourly records for the seven NAQI pollutants (rule R1); (c) 138,123,667 records after null, negative and zero-PM removal (rule R2); (d) 138,123,667 records after implausible-value removal (rule R3); (e) 138,123,667 records after duplicate removal (rule R4); (f) 137,363,218 final clean rows after flat-line removal (rule R5). Each count SHALL be shown as an exact integer with comma thousands separators, equal to the source value.
2. THE Cleaning_Funnel SHALL display a removed-row count for each of the rule R2, R3, R4 and R5 stages, showing 0, 0, 0 and 760,449 respectively. A stage that removed zero rows SHALL still be displayed with a removed count of 0, not hidden.
3. THE Cleaning_Funnel SHALL show, for each of the rule R2, R3, R4 and R5 stages, a stage count equal to the previous stage's count minus that stage's removed count. For example, 138,123,667 − 760,449 = 137,363,218 for rule R5.
4. WHEN at least 50% of the Cleaning_Funnel's area first enters the browser viewport during a page load, THE Cleaning_Funnel SHALL animate each stage's bar from zero width to its final width. The animation SHALL run once per page load and finish within 2 seconds of the trigger. Final bar widths SHALL be linearly proportional to stage counts, with the largest displayed count (191,810,462) at full width. Every bar's numeric label SHALL show its exact final count no later than the end of the animation.
5. WHILE the visitor's operating system or browser requests reduced motion, THE Cleaning_Funnel SHALL render every bar at its final width and every label at its final count on first display, with no width or count transition.
6. THE Cleaning_Funnel SHALL display two tables: a per-pollutant data-quality table from `data_quality_by_pollutant.csv`, with columns pollutant, rows and stations, and one row for each of the seven NAQI pollutants; and a per-year data-quality table from `data_quality_by_year.csv`, with columns year, rows, stations and cities, and one row for each year from 2015 to 2025 in ascending order. All table counts SHALL be shown as exact integers with comma thousands separators.
7. THE Cleaning_Funnel SHALL display a Caveat_Notice on the step from the raw-input stage to the rule R1 hourly stage. The notice SHALL state three things: the step keeps only CPCB CAAQM stations, XKDR years up to 2024 and the seven NAQI pollutants; it aggregates Vonter 15-minute readings to hourly records; and the difference between raw and hourly counts is therefore not a removed-row count. The Cleaning_Funnel SHALL NOT display a removed-row count for this step.
8. THE Cleaning_Funnel SHALL display per-pollutant row counts that sum to 137,363,218 and per-year row counts that sum to 137,363,218, both equal to the displayed final clean row count.
9. IF the Static_Data_Bundle file holding the cleaning-stage counts or either data-quality table fails to load, or lacks a stage value or table row listed in criteria 1, 2 or 6, THEN THE Cleaning_Funnel SHALL show a visible error notice in place of the affected funnel or table, saying the data-quality data is unavailable. It SHALL NOT display placeholder, zero or partial counts for the missing values, and other sections of the Website SHALL stay unaffected.

### Requirement 15: Streaming replay animation

**User Story:** As a technical reviewer, I want to watch the Structured Streaming replay play out, so that I can see event-time alerting in action.

#### Acceptance Criteria

1. THE Streaming_Replay_View SHALL animate one frame per distinct 24-hour window end time, in ascending time order, taken from the valid station windows that the Structured Streaming replay produced from the hourly PM2.5 readings of 1 November 2025 00:00 to 14 November 2025 23:00. A valid station window is a 24-hour window, sliding by 1 hour, that contains at least 16 hourly PM2.5 readings. In each frame, THE Streaming_Replay_View SHALL show every station that has a valid window ending at that frame time on the station map, drawn with the Category_Swatch of that station's 24-hour mean PM2.5 category.
2. WHEN a frame is displayed, THE Streaming_Replay_View SHALL show the frame's window end time (date and hour in 24-hour format, labelled as the end of the 24-hour window, in the same clock time as the streamed CPCB readings with no conversion to the visitor's time zone). It SHALL also show the number of stations with a valid window ending at that time and the number of those stations whose 24-hour mean PM2.5 is greater than 90 µg/m³ (Poor or worse).
3. THE Streaming_Replay_View SHALL provide a play/pause toggle and a frame scrubber, each operable by mouse, by touch and by keyboard. On the keyboard, Space or Enter toggles play/pause when the toggle has focus. When the scrubber has focus, the Left and Right arrow keys move one frame back or forward and the Home and End keys jump to the first and last frame.
4. THE Streaming_Replay_View SHALL display the replay facts read from the Fact_Registry, with values equal to the `streaming_demo` entry of `outputs/tables/early_warning_facts.json`: 336 input files, 155,967 readings, 509 stations, 14 micro-batches, 147,589 station windows and 609 rows per second.
5. THE Streaming_Replay_View SHALL display a Caveat_Notice, visible without interacting with the component. The notice SHALL state that the replay is a reproducible technical demonstration and not a production deployment, that station categories come from 24-hour PM2.5 alone and are not full NAQI values, and that the 609 rows per second throughput was measured on one laptop, not a cluster.
6. THE Streaming_Replay_View SHALL assign each station's 24-hour mean PM2.5 (µg/m³) to an AQI_Category as follows: 30 or less is Good, above 30 up to 60 is Satisfactory, above 60 up to 90 is Moderate, above 90 up to 120 is Poor, above 120 up to 250 is Very Poor, and above 250 is Severe. Stations without a valid window at the current frame SHALL be omitted from the map and from the frame counts.
7. WHEN the Streaming_Replay_View loads, THE Streaming_Replay_View SHALL show the first frame in the paused state. WHEN the visitor presses play, it SHALL advance at 4 frames per second. WHEN the visitor moves the scrubber, it SHALL pause and show the selected frame. WHEN playback reaches the last frame, it SHALL stop on the last frame in the paused state.
8. IF the replay frame data in the Static_Data_Bundle fails to load or contains no frames, THEN THE Streaming_Replay_View SHALL show an error message indicating the replay is unavailable in place of the map animation, disable the play/pause toggle and the scrubber, and keep the replay facts and the Caveat_Notice visible.

### Requirement 16: In-browser NAQI calculator

**User Story:** As a visitor, I want to enter pollutant concentrations and get the AQI, so that I can understand how CPCB's index works.

#### Acceptance Criteria

1. THE AQI_Calculator SHALL provide one numeric input field for each of PM2.5, PM10, NO2, SO2, NH3, CO and O3. Each field SHALL accept decimal values from 0 to the pollutant's `config.PLAUSIBLE_MAX` value inclusive (PM2.5 1000 µg/m³, PM10 1500 µg/m³, NO2 1000 µg/m³, SO2 2000 µg/m³, NH3 2400 µg/m³, CO 50 mg/m³, O3 1000 µg/m³). Each field SHALL show its unit (µg/m³ for all pollutants except CO, which uses mg/m³) and its averaging period: "24-hour" for PM2.5, PM10, NO2, SO2 and NH3, and "maximum 8-hour" for CO and O3.
2. WHEN the visitor enters, changes or clears a value in any field, THE AQI_Calculator SHALL update the displayed results within 200 ms without the visitor pressing a submit control. The results SHALL show the sub-index of each pollutant with a valid value, the overall AQI, the AQI_Category, and the pollutant or pollutants with the highest sub-index. If two or more pollutants tie for the highest sub-index, all of them SHALL be named.
3. THE AQI_Calculator SHALL compute each sub-index as I = (I_hi − I_lo) / (C_hi − C_lo) × (C − C_lo) + I_lo, using contiguous segments built from `config.NAQI_BREAKPOINTS` in the same way as `aqi._segments`. The first segment SHALL start at concentration 0 and sub-index 0. Each later segment's lower concentration and lower sub-index SHALL equal the previous segment's upper concentration and upper sub-index. A concentration exactly equal to a segment's upper concentration SHALL take that segment's upper sub-index (for example, PM2.5 = 30 gives 50). A concentration above the highest breakpoint (for example, PM2.5 above 500 or PM10 above 1000) SHALL receive a sub-index of 500.
4. THE AQI_Calculator SHALL assign the AQI_Category from the unrounded overall AQI using the same boundaries as `aqi.category_py`: Good for AQI ≤ 50.999, Satisfactory for ≤ 100.999, Moderate for ≤ 200.999, Poor for ≤ 300.999, Very Poor for ≤ 400.999, and Severe above that. The category SHALL be displayed as a Category_Swatch.
5. THE AQI_Calculator SHALL display each sub-index and the overall AQI rounded to one decimal place.
6. IF fewer than three fields hold valid values, or neither PM2.5 nor PM10 holds a valid value, THEN THE AQI_Calculator SHALL display sub-indices only for the pollutants with valid values, SHALL state that NAQI requires at least three pollutants including PM2.5 or PM10, and SHALL display no overall AQI, no AQI_Category and no highest-sub-index pollutant. Empty fields and invalid fields SHALL NOT count towards the three-pollutant rule.
7. IF the visitor enters a negative value, a non-numeric value, or a value above the pollutant's `config.PLAUSIBLE_MAX`, THEN THE AQI_Calculator SHALL mark that field as invalid with a message naming the accepted range and unit (for example "0 to 1000 µg/m³"). It SHALL keep the entered text in the field, exclude the field from all sub-index and AQI computation, and leave the other fields and their results unchanged. An empty field SHALL NOT be marked invalid.
8. FOR ALL valid concentrations, THE AQI_Calculator SHALL produce sub-indices within 0.01 of the Python `aqi.sub_index` result. This is a model-based property, checked against fixtures generated from the Python implementation. For every pollutant, the fixtures SHALL include concentration 0, every breakpoint upper concentration, the midpoint of every segment, a value 0.5 above every breakpoint upper concentration, and the `config.PLAUSIBLE_MAX` value.
9. FOR ALL pollutants and valid concentrations c1 ≤ c2, THE AQI_Calculator SHALL produce a sub-index at c2 greater than or equal to the sub-index at c1, and every sub-index SHALL lie between 0 and 500 inclusive (monotonicity and range properties).
10. FOR ALL valid input sets that meet the three-pollutant rule, THE AQI_Calculator SHALL produce an overall AQI equal to the maximum sub-index among the fields with valid values, and the named highest-sub-index pollutant or pollutants SHALL be those whose sub-index equals that maximum (invariant).
11. THE AQI_Calculator SHALL provide at least two preset examples: a typical Delhi November day and a typical Bengaluru monsoon day. Each preset's values and a description of their source SHALL be shown next to the preset, and each preset SHALL meet the three-pollutant rule.
12. WHEN the visitor selects a preset, THE AQI_Calculator SHALL replace the contents of all seven fields with the preset's values, leaving empty any pollutant the preset does not define, clear any invalid markings, and update the results as specified in criterion 2.
13. WHEN the AQI_Calculator computes sub-indices, AQI or AQI_Category, it SHALL do so entirely in the browser without sending any network request.
14. THE AQI_Calculator SHALL display a Caveat_Notice stating two things: entered values are treated as concentrations already averaged over each field's labelled averaging period, and the result is an illustrative calculation, not an official CPCB AQI reading.

### Requirement 17: Shareable links

**User Story:** As a visitor, I want to share a link to a specific view, so that someone else sees the same threshold, city, date or calculator inputs.

#### Acceptance Criteria

1. WHEN the visitor changes the Alert_Threshold in the Threshold_Explorer, the Focus_City or date in the Warning_Replay, the city in the City_Calendar, the year in the Station_Map or any pollutant concentration in the AQI_Calculator, THE Website SHALL update the page URL query string with the Shareable_State within 500 ms after the last change, replacing the current browser history entry rather than adding a new one.
2. WHEN the Website updates the Shareable_State for one interactive component, THE Website SHALL keep unchanged the query-string parameters that belong to the other interactive components on the same page.
3. THE Website SHALL produce page URLs that are no longer than 2,000 characters for every valid combination of Shareable_State values on a page.
4. WHEN a page loads with a Shareable_State in the URL, THE Website SHALL set each component's controls to the encoded selections and show the outputs computed from those selections (Hit_Rate, Onset_Capture and False_Alarm_Ratio for the Threshold_Explorer; forecast, observed AQI and alert outcome for the Warning_Replay; the selected city for the City_Calendar; the selected year for the Station_Map; sub-indices, AQI and AQI_Category for the AQI_Calculator) before the visitor interacts with the page.
5. IF a Shareable_State parameter is malformed, unrecognised, or out of range (a Warning_Replay city that is not a Focus_City, a Warning_Replay date with no Test_Predictions row for that city, a Station_Map year outside 2015–2025, a City_Calendar city not offered by the City_Calendar, an Alert_Threshold or AQI_Calculator concentration that is non-numeric, negative or outside the range accepted by the component's input control), THEN THE Website SHALL ignore that parameter, use the component default (an Alert_Threshold of 184 for the Threshold_Explorer), apply the remaining valid parameters, and render the page without showing a blocking error.
6. WHEN the visitor activates the "Copy link" control on an interactive component, THE Website SHALL copy the current page URL, including the Shareable_State, to the clipboard and show a confirmation message for 2 to 5 seconds that is both visible and announced to screen readers.
7. IF copying to the clipboard fails or the clipboard is unavailable, THEN THE Website SHALL show the current page URL in a selectable text field and show a visible, screen-reader-announced message saying that automatic copying failed, without changing the component's current state.
8. FOR ALL valid component states, encoding the state to a query string and then decoding that query string SHALL produce an equal state, where numeric values are equal at the display precision of the component's input control (round-trip property).

### Requirement 18: Air & Water page

**User Story:** As a LAKE 2026 attendee, I want to see how air quality connects to lakes and wetlands, so that I understand why this project belongs at a lake symposium.

#### Acceptance Criteria

1. THE Air & Water page SHALL include an atmospheric deposition section that names all three deposited pollutant groups (airborne particles, reactive nitrogen compounds and reactive sulphur compounds), states that they deposit onto urban lakes and their catchments, and states that this deposition can add nutrient and contaminant loads to those lakes.
2. THE Air & Water page SHALL include a nature-based benefits section that names all four features (wetlands, lake buffers, riparian vegetation and urban trees) and names all three benefits (urban cooling, runoff management and pollution mitigation), with each benefit described as a co-benefit of those features.
3. THE Air & Water page SHALL describe how the project's Spark Structured Streaming architecture can ingest water-quality sensor readings, naming all five parameters (pH, dissolved oxygen, turbidity, nutrients and conductivity), to feed a linked air-water early-warning system.
4. THE Air & Water page SHALL display a Caveat_Notice next to the water-quality extension description from criterion 3, stating that the linked air-water early-warning system is a proposed extension that has not been built and that the project ingested no water-quality data.
5. THE Air & Water page SHALL present the project's policy recommendations as a list of exactly five items, in this order: (1) trigger GRAP preparation from forecasts, (2) target local hotspots, (3) measure NCAP progress with matched stations, (4) publish analysis-ready data, (5) include urban wetlands in clean-air planning.
6. THE Air & Water page SHALL define "matched stations" within or next to the NCAP recommendation as stations with adequate observations in both 2019 and 2025, and SHALL state that the matched-station PM2.5 decline is descriptive and does not prove that any policy caused it.
7. THE Air & Water page SHALL display a Caveat_Notice next to the GRAP recommendation stating that the project's GRAP-like alert labels are illustrative and are not official CAQM notifications.
8. WHEN the Air & Water page displays a numeric value (for example the matched-station count of 117 or the matched-station PM2.5 change of −15.6%), THE Website SHALL render that value from the Fact_Registry, using the unit and display precision recorded there.

### Requirement 19: Research & Downloads page

**User Story:** As a judge or researcher, I want to download the poster, slides and paper and reuse the figures, so that I can study the work in detail.

#### Acceptance Criteria

1. THE Research & Downloads page SHALL offer one download entry for each of `poster/Poster_A1_SK_Riyan.pdf`, `poster_template_version/Poster_Template_SK_Riyan.pdf`, `presentation/Presentation_SK_Riyan.pdf` and `paper/Paper_Draft_SK_Riyan_LAKE2026.pdf`, each showing its title, the format "PDF", the page count read from that file at Site_Build time, and the file size in megabytes rounded to one decimal place (for example "4.2 MB"), with a download link that serves the file byte-for-byte unchanged under its original file name.
2. THE Research & Downloads page SHALL display the label "Draft, not submitted to LAKE 2026" adjacent to the paper's title in the paper's download entry, visible without any visitor interaction.
3. THE Research & Downloads page SHALL display `poster/poster_preview.png` within the poster's download entry and `poster_template_version/poster_template_preview.png` within the poster template's download entry, each with non-empty alternative text naming the document it previews.
4. THE Research & Downloads page SHALL display a figure gallery of all 21 figures `fig00_pipeline.png` through `fig20_scalability.png` from `outputs/figures`, in ascending figure-number order, each with a caption stating what the figure shows, alternative text of 1 to 250 characters that describes the figure content and is not the file name, and a download link that serves the full-resolution PNG byte-for-byte unchanged.
5. WHEN the visitor activates a gallery figure, THE Website SHALL open a dialog that shows the full figure and its caption, moves keyboard focus into the dialog, keeps Tab and Shift+Tab focus within the dialog while it is open, and provides a visible close control.
6. WHEN the visitor presses the Escape key or activates the close control while a gallery figure dialog is open, THE Website SHALL close the dialog and return keyboard focus to the gallery control that opened it.
7. THE Research & Downloads page SHALL provide a suggested citation in plain text and in BibTeX that identify the paper as an unpublished draft and do not state that it was published in or submitted to LAKE 2026, each with its own "Copy" control.
8. WHEN the visitor activates a "Copy" control, THE Website SHALL copy the full text of the corresponding citation to the clipboard, exactly as displayed, and show a confirmation message next to that control for at least 2 seconds.
9. IF the clipboard write fails or the browser does not permit clipboard access, THEN THE Website SHALL show a message next to the "Copy" control stating that copying failed, and SHALL select the full citation text so the visitor can copy it manually.
10. WHERE a source repository URL is set in the Site_Build configuration, THE Research & Downloads page SHALL link to it; WHERE it is not set, THE Research & Downloads page SHALL omit the link.
11. THE Research & Downloads page SHALL display a Caveat_Notice in the caption of `fig07_lockdown.png` and `fig08_diwali.png` stating that the comparison is descriptive and not causal, in the caption of `fig19_live_2026.png` stating that the values are CAMS_Estimates and not regulatory AQI, and in the caption of `fig20_scalability.png` stating that the benchmark ran on one laptop and not on a cluster.
12. IF any of the four PDF files, either of the two preview images or any of the 21 figure PNGs is missing at Site_Build time, THEN THE Site_Build SHALL fail with an error naming each missing item and SHALL produce no deployable output.

### Requirement 20: Limitations & Data Attribution page

**User Story:** As a careful reader, I want the limitations and data licences stated plainly, so that I can use the results responsibly.

#### Acceptance Criteria

1. THE Limitations & Data Attribution page SHALL list each of the following limitations as a separate item, each under its own heading with its own linkable section anchor: (a) CPCB operational records have data gaps and stations are sited unevenly; (b) city AQI is the mean of reporting stations and is not population-weighted exposure; (c) the 2020 lockdown and Delhi Diwali comparisons show associations, not causal effects; (d) CAMS_Estimate values are calibrated model estimates and are not regulatory AQI; (e) the scalability benchmark ran on a single laptop, not a cloud cluster; (f) GRAP-like labels are illustrative and are not official CAQM notifications; (g) the paper is a draft that has not been submitted to LAKE 2026.
2. THE Limitations & Data Attribution page SHALL credit each of these six sources as a separate entry, each showing the source name, the coverage period used, its use in the project, its licence where the project states one, and a hyperlink to the source's public website: CPCB (CAAQM network) as the originating regulatory monitoring network; XKDR Forum India Air Quality Database (2015–2024 CPCB CAAQM data with limited 2025 overlap, station-level historical readings, CC BY 4.0); Vonter india-cpcb-aqi (full-year 2025 CPCB 15-minute readings, ODbL); Open-Meteo (provider of the weather and air-quality data services); ECMWF ERA5 (January 2015 to October 2026 daily historical weather inputs); Copernicus CAMS (August to November 2026 data downloaded for the live demonstration, of which the Website shows 1 October to 4 November 2026 as estimates and short-range forecasts, not regulatory observations).
3. THE Limitations & Data Attribution page SHALL attribute the bundled India boundary file used by the Station_Map and Streaming_Replay_View as the Natural Earth "Admin 0 – Countries, point-of-view" dataset for India (IND point-of-view version), state that the data is in the public domain, and link to https://www.naturalearthdata.com/.
4. THE Limitations & Data Attribution page SHALL display, above the first limitation item, a statement that the Website is a research demonstration and is not an official air-quality alert or health-advice service.
5. WHEN a visitor activates the link on a Caveat_Notice, THE Website SHALL open the Limitations & Data Attribution page scrolled to the limitation item whose section anchor matches that Caveat_Notice's caveat key, with that item's heading visible in the viewport.
6. THE Limitations & Data Attribution page SHALL state that observed CPCB analysis covers 1 January 2015 to 31 December 2025 and that every 2026 value shown on the Website is a CAMS_Estimate.
7. IF a caveat key used by a Caveat_Notice or recorded in the Fact_Registry has no matching limitation section anchor on the Limitations & Data Attribution page, THEN THE Site_Build SHALL fail without producing deployable output and SHALL report each unmatched caveat key.
8. THE Website SHALL show a link to the Limitations & Data Attribution page in the footer of every page.

### Requirement 21: AQI colour and colour-blind-safe presentation

**User Story:** As a colour-blind visitor, I want AQI categories to be readable without relying on colour, so that I can use every chart and map.

#### Acceptance Criteria

1. THE Website SHALL represent each AQI_Category with a Category_Swatch that is filled at full opacity with the exact colour assigned to that category in `config.AQI_COLORS`, with no tint, shade or transparency applied, and that shows the category's text label exactly as one of Good, Satisfactory, Moderate, Poor, Very Poor or Severe.
2. THE Website SHALL convey AQI_Category through text in addition to colour by including, in every chart tooltip, map tooltip and table cell that shows an AQI value, the text label of the AQI_Category whose range in the AQI_Category definition contains that value (for example, an AQI of 201 is labelled Poor and an AQI of 200 is labelled Moderate).
3. THE Website SHALL render all text placed on a Category_Swatch, at every text size, in either black or white, choosing the one that gives a contrast ratio of at least 4.5:1 against the swatch colour as computed with the WCAG 2.x relative-luminance formula. For the `config.AQI_COLORS` values this means black text on the Good, Satisfactory, Moderate, Poor and Very Poor swatches and white text on the Severe swatch. White text on the Very Poor swatch, at about 4.0:1, does not pass.
4. THE Station_Map, City_Calendar and Streaming_Replay_View SHALL each provide a "pattern mode" toggle that is off when the page loads, can be operated with both mouse and keyboard, and shows its current on/off state as visible text. When pattern mode is on, each of the six AQI_Category values SHALL have its own pattern or symbol, and no two categories SHALL share one.
5. WHEN the visitor switches pattern mode on or off in the Station_Map, City_Calendar or Streaming_Replay_View, THE Website SHALL, within 1 second and without reloading the page, add or remove the per-category patterns or symbols on every coloured mark and in that component's legend. The component's current selections (year, city, date and replay position) SHALL stay unchanged.
6. THE Website SHALL show a legend in every chart and map that colours marks by AQI_Category. The legend SHALL list all six Category_Swatches in order from Good to Severe, each with its AQI range (for example "Poor 201–300").
7. IF a station, city-day or replay time step has no AQI value, THEN THE Website SHALL draw it with a neutral fill that matches none of the six `config.AQI_COLORS` colours, label it "No data" in its tooltip and in the component's legend, and not assign it to any AQI_Category.

### Requirement 22: Accessibility

**User Story:** As a visitor using a keyboard or screen reader, I want to use the whole site, so that I am not excluded from the content.

#### Acceptance Criteria

1. THE Website SHALL meet every WCAG 2.1 Level A and Level AA success criterion on every page, including normal text contrast of at least 4.5:1, large text contrast of at least 3:1 and content reflow without horizontal scrolling at a viewport width of 320 CSS pixels.
2. WHEN automated accessibility checks run during testing on every page, with each interactive component (Threshold_Explorer, Warning_Replay, Station_Map, City_Calendar, AQI_Calculator, Cleaning_Funnel, Streaming_Replay_View and every Story) in its default state, THE Website SHALL report zero violations of serious or critical impact.
3. THE Website SHALL make every interactive control, including sliders, map markers, calendar cells, form inputs, play/pause buttons and download links, operable with the keyboard alone (Tab, Shift+Tab, Enter, Space and arrow keys), with no keyboard trap and with a visible focus indicator that is at least 2 CSS pixels thick and has a contrast ratio of at least 3:1 against adjacent colours.
4. WHEN a visitor activates the "Skip to main content" link, which is the first focusable element on every page, THE Website SHALL move keyboard focus to the start of the page's main content region.
5. THE Website SHALL provide descriptive alternative text for every informative image, empty alternative text for every decorative image, and for every chart a text or table alternative that contains the same data values shown in the chart, at the display precision defined in the Fact_Registry.
6. WHILE the visitor's operating system or browser requests reduced motion, THE Website SHALL show the static final state of the Cleaning_Funnel, Streaming_Replay_View, Story transitions and every other animation, and SHALL start playback only after the visitor activates a play control.
7. THE Website SHALL use exactly one level-1 heading per page and SHALL never skip a heading level when moving to a lower level (for example, a level-2 heading is never followed directly by a level-4 heading).
8. WHEN an interactive component updates its displayed results without a page reload, such as Threshold_Explorer metrics, a Warning_Replay outcome or an AQI_Calculator result, THE Website SHALL announce the updated values to screen readers as a status message without moving keyboard focus.
9. THE Website SHALL represent every AQI_Category with a Category_Swatch that shows the category's text label next to its colour, so that colour is never the only way to tell categories apart.
10. WHERE an animation or auto-updating content runs for longer than 5 seconds, THE Website SHALL provide a keyboard-operable control to pause, stop or hide it.

### Requirement 23: Responsive layout and theming

**User Story:** As a visitor on a phone, tablet or desktop, I want the site to fit my screen, so that I can read and interact comfortably.

#### Acceptance Criteria

1. THE Website SHALL render every page without horizontal page scrolling at viewport widths from 320 to 2560 CSS pixels, and any data table wider than the viewport SHALL scroll horizontally inside its own container while the rest of the page stays within the viewport width.
2. WHILE the viewport width is below 768 CSS pixels, THE Website SHALL stack multi-column layouts into a single column and keep every interactive element (links, buttons, toggles, form inputs and slider handles, including those of the Station_Map, Threshold_Explorer, Warning_Replay and AQI_Calculator) at least 44 by 44 CSS pixels in touch-target size.
3. WHEN the Website first loads and no stored theme choice exists, THE Website SHALL apply the light or dark theme matching the visitor's system colour-scheme preference, and SHALL apply the light theme if the browser reports no colour-scheme preference, without first showing the other theme.
4. WHEN the visitor activates the theme toggle, THE Website SHALL switch between the light and dark themes without a page reload and SHALL store the choice in browser storage on the same browser, applying the stored choice in place of the system colour-scheme preference on every later page load until the visitor activates the toggle again.
5. THE Website SHALL show the theme toggle on every page at every viewport width from 320 to 2560 CSS pixels, with an accessible name that states the theme it will switch to.
6. THE Website SHALL meet the contrast requirements of Requirement 21 and Requirement 22 in both themes.
7. WHEN the theme switches, THE Website SHALL recolour every chart, the Station_Map, the City_Calendar and the Streaming_Replay_View to the new theme without a page reload, keep each interactive component's current selections, and keep every Category_Swatch in its official CPCB colour with its text label.
8. IF browser storage is unavailable or blocked, THEN THE Website SHALL apply the theme from criterion 3 on each page load, let the theme toggle switch themes for the current page view, and show no error message.
9. WHEN the viewport width changes, including a device orientation change, THE Website SHALL re-fit every chart, the Station_Map, the City_Calendar and the Streaming_Replay_View to the new width within 1 second, without a page reload and without changing any component's current selections or Shareable_State.

### Requirement 24: Performance

**User Story:** As a visitor on a mobile connection, I want pages to load fast, so that I do not give up before the content appears.

#### Acceptance Criteria

1. WHEN the Home page of the production Site_Build, served from a Static_Host, is measured with Lighthouse in mobile mode using Lighthouse's default mobile throttling, THE Website SHALL score at least 90 in each of the Performance, Accessibility, Best Practices and SEO categories, taking the median of 3 consecutive runs.
2. WHEN any page produced by the Site_Build, served from a Static_Host, is measured with Lighthouse in mobile mode using Lighthouse's default mobile throttling, THE Website SHALL achieve a Largest Contentful Paint of 2.5 s or less and a Cumulative Layout Shift of 0.1 or less, taking the median of 3 consecutive runs.
3. THE Website SHALL keep the total compressed transfer size of all JavaScript files requested during the initial Home page load, before any visitor scroll or interaction, at or below 200 KB, as measured from the production Site_Build served from a Static_Host.
4. WHEN an interactive component's placeholder comes within one viewport height of the visible area, or the visitor opens the component, or the page URL contains a Shareable_State for that component, THE Website SHALL request that component's data file from the Static_Data_Bundle, and THE Website SHALL NOT request it before any of these events occurs.
5. THE Website SHALL serve each raster figure in a compressed image format whose file size is smaller than the original PNG, in at least 2 width variants no wider than the original, with the browser receiving the smallest variant at least as wide as the figure's rendered width multiplied by the device pixel ratio.
6. THE Website SHALL provide, for each raster figure, a download link that delivers the byte-identical original PNG file.
7. WHILE an interactive component's data file is loading, THE Website SHALL display in the component's position a placeholder with the same width and height as the rendered component and a visible text message stating that the component is loading, so that replacing the placeholder with the component does not move surrounding content.
8. IF an interactive component's data file request fails with a network error, returns a non-success response, contains data that cannot be parsed, or does not complete within 15 s, THEN THE Website SHALL replace the placeholder with an error message stating that the component's data could not be loaded and a retry control, while all other page content and components stay usable.
9. WHEN the visitor activates the retry control of an interactive component, THE Website SHALL show the loading placeholder again and re-request that component's data file, applying criteria 7 and 8 to the new request, with no limit on the number of retries.

### Requirement 25: SEO and sharing metadata

**User Story:** As the project owner, I want the site to look good in search results and when shared, so that more people find and open it.

#### Acceptance Criteria

1. THE Website SHALL give every page a title element of 10 to 60 characters and a meta description of 50 to 160 characters, with no two pages sharing the same title text or the same meta description text.
2. THE Website SHALL give every page Open Graph and Twitter card metadata that states the page title, the page meta description, the page canonical URL and a preview image, where the preview image is referenced by an absolute URL, measures exactly 1200 by 630 pixels, has alt text of 1 to 420 characters and is declared as a large-image Twitter card.
3. THE Website SHALL give every page exactly one canonical URL, formed as an absolute URL from the configured site URL (or the placeholder site URL from criterion 8) followed by the page path, using the same trailing-slash convention on every page.
4. WHEN the Site_Build runs, THE Site_Build SHALL generate `sitemap.xml` listing the canonical URL of every page except the 404 page, and `robots.txt` that permits all crawlers and references the sitemap by its absolute URL, and SHALL mark the 404 page as not to be indexed by search engines.
5. THE Website SHALL include schema.org structured data containing one Dataset entry for the project dataset (with name, description, temporal coverage 2015–2025 and spatial coverage India) and one entry for each downloadable PDF deliverable (poster, poster template, slides and paper draft) with name, absolute file URL and file format, where the structured data reports zero errors in the Schema.org validator and the paper draft entry describes the paper as an unsubmitted draft with no publication venue or publication date.
6. THE Website SHALL include a favicon set of 16 by 16 and 32 by 32 pixel icons and a 180 by 180 pixel touch icon, and a web app manifest stating the site name, a short name of at most 12 characters, a theme colour and icons of 192 by 192 and 512 by 512 pixels.
7. THE Website SHALL include in the static HTML file served by the Static_Host for each page every heading, every body paragraph, every Caveat_Notice text and every Fact_Registry headline number shown on that page, so that this text is present when JavaScript is disabled.
8. WHERE the site URL setting is not configured, THE Site_Build SHALL use a documented placeholder site URL, print a warning naming the setting, and still produce the output directory.
9. IF any page has a missing title element, a missing meta description, a title or meta description that duplicates another page's, a meta description outside 50 to 160 characters, or a missing preview image or one that is not 1200 by 630 pixels, THEN THE Site_Build SHALL stop with a non-zero exit status and output an error message naming each affected page and each failed check.
10. THE Website SHALL take every number that appears in a title, meta description, Open Graph text, Twitter card text or structured data from the Fact_Registry at its display precision, and SHALL NOT describe a CAMS_Estimate as regulatory AQI or describe the lockdown or Diwali comparisons as causal in that text.

### Requirement 26: Privacy and security of the static site

**User Story:** As a visitor, I want the site to respect my privacy and be safe to use, so that visiting it carries no risk.

#### Acceptance Criteria

1. THE Website SHALL load every script, style sheet, font, image, map asset and Static_Data_Bundle file from the Website's own origin, and on page load and during interaction SHALL make zero network requests to any other origin, except navigations the visitor starts by activating a link.
2. THE Website SHALL include no analytics, tracking, advertising or third-party embed scripts.
3. THE Website SHALL set no cookies, and SHALL write exactly one entry to browser storage: the theme preference, with a value of either light or dark.
4. THE Website SHALL include in every page a Content-Security-Policy meta element that limits script, style, font, image and data-fetch sources to the Website's own origin, and THE Site_Build SHALL write a `SECURITY_HEADERS.md` note in the output's parent folder listing the response headers (`X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Content-Security-Policy` with `frame-ancestors 'none'`) that the project owner should configure on the Static_Host.
5. THE Site_Build SHALL exclude from the static output directory any `.env` file, any file from `data/raw`, `data/processed` or `data/runtime`, and any file whose contents include the value of an API key defined in the project's environment configuration.
6. IF the static output directory contains a file that criterion 5 excludes, THEN THE Site_Build SHALL exit with a failure status, report the path of each offending file, and leave no deployable output directory in place.
7. WHEN the Website reads Shareable_State values from the URL, THE Website SHALL treat each value as untrusted data, SHALL render it only as plain text or as a number that has passed validation, and SHALL never interpret it as markup, script or a style rule.
8. IF a Shareable_State value fails validation (a city that is not a Focus_City, a date outside the component's data range, a non-numeric value, a number outside the component's permitted input range, or a value longer than 100 characters), THEN THE Website SHALL discard that value, use the component's default for it, keep any other valid Shareable_State values, and show no error dialog.
9. IF browser storage is unavailable or blocked, THEN THE Website SHALL use the default theme, keep every page and interactive component working, and show no error to the visitor.

### Requirement 27: Automated quality checks

**User Story:** As the project owner, I want automated tests for the logic and the build, so that future edits do not silently break numbers or features.

#### Acceptance Criteria

1. THE Website SHALL include property-based tests for the AQI_Calculator, the Threshold_Explorer metrics, the Warning_Replay outcome classification, the Shareable_State encoding and the Export_Pipeline transforms, with at least one test for each property stated in Requirements 2, 9, 10, 16 and 17 and at least 100 generated inputs per property on every test run.
2. THE Website SHALL include AQI_Calculator tests that compare against a fixture file generated from the Python `aqi.py` implementation, where the fixture contains, for each pollutant, the concentrations at both ends of every NAQI breakpoint range and at least one concentration inside each range, each with its expected sub-index, AQI and AQI_Category, and where a test fails if any computed sub-index, AQI or AQI_Category differs from the fixture value.
3. THE Website SHALL include tests that, for every Fact_Registry entry, read the entry's source file in `outputs/tables` and fail, naming the entry, if the entry's value differs from the source value rounded to the entry's display precision or if the source file or source value cannot be found.
4. WHEN the project owner runs the single documented check command, THE Website SHALL run the Export_Pipeline, then all tests, then the Site_Build, in that order, and exit with status 0 only if all three stages succeed.
5. THE Website SHALL include a README section documenting the required runtime versions, the local preview command, the export command, the build command, the single check command from criterion 4, and a short note naming the Site_Build output directory to publish on any Static_Host.
6. IF any stage of the single check command fails, THEN THE Website SHALL stop without running the later stages, exit with a non-zero status, and print output that names the failed stage.
7. IF a property-based test fails, THEN THE Website SHALL report the failing input and the random seed that reproduces the failure, and the test run SHALL exit with a non-zero status.
8. WHEN the Site_Build stage of the single check command completes, THE Website SHALL verify that the build output contains every page of the Website and every Static_Data_Bundle file, and SHALL fail the check command, naming each missing item, if any page or file is absent.
