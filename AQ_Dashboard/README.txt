AirWatch India - air-quality dashboard
=======================================
HOW TO RUN (2 steps)
1. Put this whole folder (AQ_Dashboard) inside your project folder, next to "outputs", "src", etc.:
       Poster_presentation/
           outputs/tables/...        <- already in your project
           AQ_Dashboard/             <- this folder
2. Open a terminal in AQ_Dashboard and run:
       pip install pandas numpy          (only needed once)
       python run_dashboard.py
   Your browser opens at http://localhost:8000 . Press Ctrl+C in the terminal to stop.

NO PYTHON PACKAGES? Just double-click index.html - the data is already bundled in data/data.js.

HOW IT WORKS
- run_dashboard.py reads ../outputs/tables (your real project results), rebuilds data/data.js via
  export_data.py, then serves index.html. No big data folder or Spark is needed.
- To use a different tables folder:  python export_data.py "C:\path\to\outputs\tables"
- Everything runs offline: no CDN, no API key, no internet.

FILES
index.html          the dashboard (HTML + CSS + JS, charts drawn with canvas/SVG)
data/data.js        compact result data for the dashboard (auto-generated)
export_data.py      converts outputs/tables into data/data.js
run_dashboard.py    one-command launcher
