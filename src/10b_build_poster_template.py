"""Build poster using the LAKE 2026 template (36x48 inches, deliberatingwatermelon template).

Output: poster_template_version/Poster_Template_SK_Riyan.pptx
"""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.dml.color import RGBColor

import config
from layout import load_facts, picture

# Load template
TEMPLATE_PATH = config.PROJECT_DIR / "deliberatingwatermelon_36x48.pptx"
if not TEMPLATE_PATH.exists():
    sys.exit(f"Template not found: {TEMPLATE_PATH}")

F = load_facts()
FIG = config.FIG_DIR
OUT = config.PROJECT_DIR / "poster_template_version"
OUT.mkdir(exist_ok=True)

# Extract key facts
dq = F["data_quality_summary"]
aq = F["aqi_summary"]
eda = F["eda_facts"]
an = F["anomaly_facts"]
ew = F["early_warning_facts"]
val = aq["validation_vs_cpcb_official_2017_2023"]
alert = ew["alert_evaluation_test_2024_2025"]
thr = alert["threshold"]
gbt_ew = alert[f"GBT early-warning (forecast>={thr})"]
bench = F.get("benchmark", {})

# Load template
prs = Presentation(str(TEMPLATE_PATH))
slide = prs.slides[0]

# Template structure:
# Shape 24: Title textbox
# Shape 25: Author textbox
# Shape 6+7+8: Abstract section (left top)
# Shape 9+10+11: Introduction section (left bottom)
# Shape 12+13+14: Results section (right top)
# Shape 15+16+17: Conclusion section (right middle)
# Shape 18+19+20: Acknowledgements section (right bottom)

def clear_placeholder_text(shape):
    """Remove placeholder text from textbox."""
    if hasattr(shape, 'text_frame'):
        shape.text_frame.clear()

def add_formatted_text(shape, content, font_size=14, bold=False, color=RGBColor(0, 0, 0), space_after=Pt(6)):
    """Add formatted text to a shape."""
    tf = shape.text_frame
    tf.word_wrap = True
    
    if isinstance(content, str):
        content = [content]
    
    for i, text in enumerate(content):
        if i > 0:
            p = tf.add_paragraph()
        else:
            p = tf.paragraphs[0] if len(tf.paragraphs) > 0 else tf.add_paragraph()
        
        p.text = text
        p.font.size = Pt(font_size)
        p.font.bold = bold
        p.font.color.rgb = color
        p.space_after = space_after
        p.alignment = PP_ALIGN.LEFT
    
    return tf

# ============================================================================
# Update Title
# ============================================================================
title_shape = slide.shapes[24]
title_shape.text_frame.clear()
tf = title_shape.text_frame
tf.word_wrap = True

p1 = tf.paragraphs[0]
p1.text = "LAKE 2026: 15TH BIENNIAL LAKE CONFERENCE"
p1.font.size = Pt(36)
p1.font.bold = True
p1.font.color.rgb = RGBColor(0, 102, 51)
p1.alignment = PP_ALIGN.CENTER

p2 = tf.add_paragraph()
p2.text = "Scalable Air Quality Monitoring and Early Warning for Urban India using PySpark"
p2.font.size = Pt(48)
p2.font.bold = True
p2.font.color.rgb = RGBColor(0, 51, 102)
p2.alignment = PP_ALIGN.CENTER
p2.space_before = Pt(8)

# ============================================================================
# Update Authors
# ============================================================================
author_shape = slide.shapes[25]
author_shape.text_frame.clear()
tf = author_shape.text_frame
tf.word_wrap = True

p1 = tf.paragraphs[0]
p1.text = "SK Riyan"
p1.font.size = Pt(32)
p1.font.bold = True
p1.font.color.rgb = RGBColor(51, 51, 51)
p1.alignment = PP_ALIGN.CENTER

p2 = tf.add_paragraph()
p2.text = "BCA (Hons.) Data Science, 4th Year | School of Engineering, Chanakya University, Bengaluru"
p2.font.size = Pt(24)
p2.font.color.rgb = RGBColor(102, 102, 102)
p2.alignment = PP_ALIGN.CENTER

p3 = tf.add_paragraph()
p3.text = "riyanmd475@gmail.com"
p3.font.size = Pt(20)
p3.font.color.rgb = RGBColor(102, 102, 102)
p3.alignment = PP_ALIGN.CENTER
p3.space_before = Pt(4)

# ============================================================================
# ABSTRACT Section (Left Top)
# ============================================================================
abstract_title = slide.shapes[6]
abstract_content = slide.shapes[7]

# Keep title, update content
clear_placeholder_text(abstract_content)
abstract_text = [
    f"Urban air quality monitoring in India has expanded from {eda['stations_2015']} stations (2015) to {eda['stations_2025']} stations (2025), "
    f"generating {dq['final_clean_rows']/1e6:.0f} million hourly observations across {dq['final_cities']} cities. "
    f"This project demonstrates a scalable PySpark pipeline for real-time air quality monitoring and early warning.",
    "",
    f"Key achievements: (1) Validated CPCB National AQI calculation (r={val['pearson_r']:.3f} vs official data), "
    f"(2) Tracked {eda['matched_stations_2019_2025']} stations showing PM2.5 declined {abs(eda['national_matched_pct_chg']):.1f}% (2019-2025), "
    f"(3) Built gradient-boosted tree forecast model (1-day RMSE 22.3, R²=0.896), "
    f"(4) Deployed early-warning system detecting {gbt_ew['hit_rate']*100:.0f}% of unhealthy air days and "
    f"{gbt_ew['onset_capture']*100:.0f}% of pollution episode onsets 1 day ahead.",
    "",
    f"The system processes {ew['streaming_demo']['rows_per_second']} records/second on a laptop and demonstrates 2.83× parallel speedup, "
    "suitable for city-scale deployment with cloud infrastructure."
]
add_formatted_text(abstract_content, abstract_text, font_size=16, space_after=Pt(8))

# Add small figure showing PM2.5 trend in Abstract section
fig_trend = FIG / "fig06_trend_matched.png"
if fig_trend.exists():
    left = Inches(1.2)
    top = Inches(16.0)
    width = Inches(16.0)
    pic_trend = slide.shapes.add_picture(str(fig_trend), left, top, width=width)
    
    # Add caption
    caption_shape = slide.shapes.add_textbox(left, top + Inches(5.0), width, Inches(0.3))
    caption_tf = caption_shape.text_frame
    caption_p = caption_tf.paragraphs[0]
    caption_p.text = "Figure: PM2.5 trends at matched stations (2019-2025)"
    caption_p.font.size = Pt(11)
    caption_p.font.color.rgb = RGBColor(80, 80, 80)
    caption_p.alignment = PP_ALIGN.CENTER

# ============================================================================
# INTRODUCTION Section (Left Bottom)
# ============================================================================
intro_title = slide.shapes[9]
intro_content = slide.shapes[10]

clear_placeholder_text(intro_content)
intro_text = [
    "Problem Context:",
    f"• Delhi experienced {eda['delhi_poor_or_worse_pct_2023_2025']:.1f}% unhealthy air days (2023-2025)",
    f"• Winter AQI is {eda['delhi_nov_vs_aug_ratio']:.1f}× higher than summer in Delhi",
    f"• Post-Diwali PM2.5 spikes by {eda['delhi_diwali_post_vs_pre_pct_mean']:.1f}% in Delhi",
    "",
    "Research Objectives:",
    "1. Build scalable data pipeline processing 137M+ CPCB readings (2015-2025)",
    "2. Validate CPCB National AQI calculation methodology",
    "3. Analyze long-term pollution trends with network-expansion bias correction",
    "4. Develop machine learning forecast model for 1-3 day AQI prediction",
    "5. Design health-protective early warning system for pollution episodes",
    "",
    "Data Sources:",
    "• XKDR India Air Quality Database (2015-2024, CC BY 4.0)",
    "• Vonter CPCB 2025 release (15-min data, ODbL)",
    f"• ERA5 weather reanalysis (Open-Meteo)",
    f"• {dq['final_stations']} stations, {dq['final_cities']} cities, {dq['final_states']} states/UTs"
]
add_formatted_text(intro_content, intro_text, font_size=15, space_after=Pt(6))

# Add figures to Introduction section (left bottom column has space)
# Add Figure: Network Growth
fig_network = FIG / "fig01_network_growth.png"
if fig_network.exists():
    left = Inches(1.2)
    top = Inches(36.5)
    width = Inches(16.0)
    pic_net = slide.shapes.add_picture(str(fig_network), left, top, width=width)
    
    # Add caption
    caption_shape = slide.shapes.add_textbox(left, top + Inches(5.2), width, Inches(0.3))
    caption_tf = caption_shape.text_frame
    caption_p = caption_tf.paragraphs[0]
    caption_p.text = "Figure: CPCB monitoring network expansion 2015-2025"
    caption_p.font.size = Pt(11)
    caption_p.font.color.rgb = RGBColor(80, 80, 80)
    caption_p.alignment = PP_ALIGN.CENTER

# ============================================================================
# RESULTS Section (Right Top)
# ============================================================================
results_title = slide.shapes[12]
results_content = slide.shapes[13]

clear_placeholder_text(results_content)

# Add text section
tf = results_content.text_frame
tf.word_wrap = True
tf.clear()

results_text = [
    "1. Data Quality & AQI Validation:",
    f"   • {dq['final_clean_rows']/1e6:.1f}M clean hourly readings after quality control",
    f"   • Flat-line sensor detection removed {dq['R5_flatline_rows_removed']/1000:.0f}K faulty readings",
    f"   • AQI validation: r={val['pearson_r']:.3f}, {val['category_exact_match']*100:.1f}% exact category match",
    f"   • {val['category_within_one']*100:.1f}% within one AQI category",
    "",
    "2. Long-Term Trends (Network-Matched Stations):",
    f"   • PM2.5 declined {abs(eda['national_matched_pct_chg']):.1f}% nationally (2019→2025, n={eda['matched_stations_2019_2025']})",
    f"   • From {eda['national_matched_pm25_2019']:.1f} to {eda['national_matched_pm25_2025']:.1f} µg/m³",
    f"   • 2020 lockdown: PM2.5 {eda['lockdown_pm25_pct']:.1f}%, NO2 {eda['lockdown_no2_pct']:.1f}%",
    "",
    "3. Forecast Model Performance (GBT, Test 2024-2025):",
]

p = tf.paragraphs[0]
for text in results_text:
    if p.text:
        p = tf.add_paragraph()
    p.text = text
    p.font.size = Pt(15)
    p.space_after = Pt(6)

# Position for figures - we'll add key figures to the right column
# The Results section has space from ~8 to ~26 inches vertically
# After text content ends around 13 inches, we can add figures

# Add Figure 1: Model Skill (showing forecast performance)
fig1_path = FIG / "fig14_model_skill.png"
if fig1_path.exists():
    left = Inches(18.8)
    top = Inches(13.5)
    width = Inches(16.0)
    pic1 = slide.shapes.add_picture(str(fig1_path), left, top, width=width)
    
    # Add caption
    from pptx.util import Pt
    caption_shape = slide.shapes.add_textbox(left, top + Inches(6.5), width, Inches(0.4))
    caption_tf = caption_shape.text_frame
    caption_p = caption_tf.paragraphs[0]
    caption_p.text = "Figure: 1-3 day GBT forecast performance vs persistence baseline"
    caption_p.font.size = Pt(12)
    caption_p.font.color.rgb = RGBColor(80, 80, 80)
    caption_p.alignment = PP_ALIGN.CENTER

# ============================================================================
# CONCLUSION Section (Right Middle)
# ============================================================================
conclusion_title = slide.shapes[15]
conclusion_content = slide.shapes[16]

clear_placeholder_text(conclusion_content)
conclusion_text = [
    "Key Findings:",
    f"• Demonstrated scalable air quality monitoring system processing {dq['final_clean_rows']/1e6:.0f}M records",
    f"• Validated CPCB AQI methodology with {val['pearson_r']:.3f} correlation",
    f"• National PM2.5 improved {abs(eda['national_matched_pct_chg']):.1f}% (2019-2025) at matched stations",
    f"• GBT forecast model: RMSE 22.3, MAE 14.9, R²=0.896 (1-day ahead)",
    f"• Early warning captures {gbt_ew['hit_rate']*100:.0f}% unhealthy days, {gbt_ew['onset_capture']*100:.0f}% episode onsets",
    "",
    "System Performance:",
    f"• Real-time streaming: {ew['streaming_demo']['rows_per_second']} records/sec on laptop",
    f"• Parallel scalability: {bench.get('speedup_8_vs_1', 2.83):.2f}× speedup (8 vs 1 core)",
    f"• Cloud-ready architecture for city/state deployment",
    "",
    "Limitations:",
    "• CPCB data gaps and uneven station coverage",
    "• City averages not population-weighted",
    "• Lockdown/Diwali comparisons are descriptive, not causal",
    "• CAMS forecasts are model estimates, not regulatory observations",
    "",
    "Future Work:",
    "• Integrate real-time CPCB API feeds",
    "• Add weather forecast uncertainty quantification",
    "• Develop citizen notification system",
    "• Extend to water quality monitoring for lakes/wetlands"
]
add_formatted_text(conclusion_content, conclusion_text, font_size=15, space_after=Pt(5))

# ============================================================================
# ACKNOWLEDGEMENTS Section (Right Bottom)
# ============================================================================
ack_title = slide.shapes[18]
ack_content = slide.shapes[19]

clear_placeholder_text(ack_content)
ack_text = [
    "Data Sources:",
    "• Central Pollution Control Board (CPCB) - CAAQM network",
    "• XKDR Forum - India Air Quality Database (CC BY 4.0)",
    "• Vonter - CPCB 2025 release (ODbL)",
    "• Open-Meteo - ERA5 historical weather & CAMS air quality (CC BY 4.0)",
    "• ECMWF - ERA5 reanalysis & Copernicus CAMS forecasts",
    "",
    "Tools & Technologies:",
    "• Apache PySpark 3.5.5 for distributed processing",
    "• Python scientific stack (pandas, numpy, matplotlib, seaborn)",
    "• Spark MLlib for gradient-boosted tree modeling",
    "• Structured Streaming for real-time pipeline demonstration",
    "",
    "Event:",
    "LAKE 2026 - 15th Biennial Lake Symposium",
    "18-20 November 2026 | Chanakya University & IISc",
    "",
    "Contact: riyanmd475@gmail.com"
]
add_formatted_text(ack_content, ack_text, font_size=14, space_after=Pt(4))

# ============================================================================
# Save
# ============================================================================
output_pptx = OUT / "Poster_Template_SK_Riyan.pptx"
prs.save(str(output_pptx))
print(f"✓ Template poster saved: {output_pptx}")

# Export to PDF if requested
if "--pdf" in sys.argv:
    try:
        import win32com.client
        output_pdf = OUT / "Poster_Template_SK_Riyan.pdf"
        
        powerpoint = win32com.client.Dispatch("PowerPoint.Application")
        powerpoint.Visible = 1
        
        deck = powerpoint.Presentations.Open(str(output_pptx.resolve()), WithWindow=False)
        deck.SaveAs(str(output_pdf.resolve()), 32)  # 32 = PDF format
        deck.Close()
        powerpoint.Quit()
        
        print(f"✓ PDF exported: {output_pdf}")
        
        # Verify PDF
        if output_pdf.exists():
            size_mb = output_pdf.stat().st_size / (1024 * 1024)
            print(f"✓ PDF verified: {size_mb:.1f} MB")
    except Exception as e:
        print(f"⚠ PDF export failed: {e}")
        print("  You can export manually: Open PPTX → File → Save As → PDF")

print("\n✓ Template-based poster generation complete!")
print(f"  Output folder: {OUT}")
print(f"  Files: Poster_Template_SK_Riyan.pptx")
