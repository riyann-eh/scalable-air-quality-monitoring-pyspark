"""Small layout helpers shared by the poster and slide builders (python-pptx)."""
import json
import math

from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Mm, Pt

import config

NAVY = RGBColor(0x0B, 0x3C, 0x5D)
TEAL = RGBColor(0x1D, 0x78, 0x74)
ORANGE = RGBColor(0xF2, 0x64, 0x19)
RED = RGBColor(0xC0, 0x39, 0x2B)
GOLD = RGBColor(0xF6, 0xAE, 0x2D)
LIGHT = RGBColor(0xEE, 0xF4, 0xF7)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x1C, 0x28, 0x33)
GREY = RGBColor(0x5D, 0x6D, 0x7E)
FONT = "Calibri"


def load_facts():
    t = config.TABLE_DIR
    f = {}
    for name in ("data_quality_summary", "aqi_summary", "eda_facts", "anomaly_facts", "model_summary",
                 "early_warning_facts", "benchmark", "model_results_allcities"):
        p = t / f"{name}.json"
        if p.exists():
            f[name] = json.loads(p.read_text())
    return f


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Mm(x), Mm(y), Mm(w), Mm(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
    s.shadow.inherit = False
    return s


def text(slide, x, y, w, h, paragraphs, size=12, color=DARK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=FONT, spacing=1.0, space_after=0):
    """paragraphs: str | list of str | list of list of (text, {bold, color, size, italic}) runs."""
    tb = slide.shapes.add_textbox(Mm(x), Mm(y), Mm(w), Mm(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Mm(1)
    tf.margin_top = tf.margin_bottom = Mm(0.5)
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    for i, par in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        runs = [(par, {})] if isinstance(par, str) else par
        for t, st in runs:
            r = p.add_run()
            r.text = t
            r.font.name = font
            r.font.size = Pt(st.get("size", size))
            r.font.bold = st.get("bold", bold)
            r.font.italic = st.get("italic", False)
            r.font.color.rgb = st.get("color", color)
    return tb


def est_height(paragraphs, width_mm, size_pt, spacing=1.0, space_after_pt=0, char_factor=0.50):
    """Rough text-height estimate in mm for Calibri (avg glyph ~0.5 em)."""
    if isinstance(paragraphs, str):
        paragraphs = [paragraphs]
    char_mm = size_pt * 0.3528 * char_factor
    per_line = max(1, int(width_mm / char_mm))
    lines = 0
    for par in paragraphs:
        s = par if isinstance(par, str) else "".join(t for t, _ in par)
        lines += max(1, math.ceil(len(s) / per_line))
    line_mm = size_pt * 0.3528 * 1.2 * spacing
    return lines * line_mm + len(paragraphs) * space_after_pt * 0.3528 + 2


def picture(slide, path, x, y, w=None, h=None):
    """Insert image keeping aspect ratio; returns height in mm."""
    with Image.open(path) as im:
        ar = im.height / im.width
    if w is not None and h is None:
        h = w * ar
    elif h is not None and w is None:
        w = h / ar
    slide.shapes.add_picture(str(path), Mm(x), Mm(y), Mm(w), Mm(h))
    return w, h


def bullets(items, sym="\u25B8 "):
    return [[(sym, {"color": ORANGE, "bold": True})] + (it if isinstance(it, list) else [(it, {})]) for it in items]
