# -*- coding: utf-8 -*-
# 혼자 돌아가는 make.py: python3 make.py → demo.pptx (16:9, 13.333×7.5인치)
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree
import os
F = "Pretendard"
AL = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
AN = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}
def rgb(h): return RGBColor.from_string(h.replace("#", ""))
def new():
    p = Presentation(); p.slide_width = Inches(13.333); p.slide_height = Inches(7.5); return p
def fill_tf(tf, paras, size, color="15171A", bold=False, align="l", anchor="t", line=None, font=F):
    """paras: 문단 목록. 문단은 글자열이거나 [(글, 색 또는 None, 굵게 또는 None, 크기 또는 None), ...]"""
    tf.word_wrap = True; tf.vertical_anchor = AN[anchor]
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = AL[align]
        if line: p.line_spacing = line
        runs = [(para, None, None, None)] if isinstance(para, str) else para
        for t, c, b, s in runs:
            r = p.add_run(); r.text = t; f = r.font; f.name = font; f.size = Pt(s or size)
            f.bold = bold if b is None else b; f.color.rgb = rgb(c or color)
            rPr = r._r.get_or_add_rPr()
            for tag in ("a:ea", "a:cs"):  # 한글도 같은 글꼴 이름으로
                e = rPr.find(qn(tag)); e = e if e is not None else etree.SubElement(rPr, qn(tag)); e.set("typeface", font)
def T(sl, x, y, w, h, paras, size, name=None, **k):
    s = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); fill_tf(s.text_frame, paras if isinstance(paras, list) else [paras], size, **k)
    if name: s.name = name
    return s
def title(sl, x, y, w, h, paras, size, **k):
    """레이아웃의 제목 틀을 그대로 쓴다(개요 보기와 읽기 순서에 잡힌다)."""
    s = sl.shapes.title; s.left, s.top, s.width, s.height = Inches(x), Inches(y), Inches(w), Inches(h)
    s.text_frame.clear(); fill_tf(s.text_frame, paras if isinstance(paras, list) else [paras], size, **k); s.name = "제목"; return s
def R(sl, x, y, w, h, fill=None, line=None, lw=0.75, name=None, shape=MSO_SHAPE.RECTANGLE):
    s = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h)); s.shadow.inherit = False
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = rgb(line); s.line.width = Pt(lw)
    else: s.line.fill.background()
    if name: s.name = name
    return s
def L(sl, x1, y1, x2, y2, color="15171A", lw=1.0, name=None):
    s = sl.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2)); s.line.color.rgb = rgb(color); s.line.width = Pt(lw)
    if name: s.name = name
    return s
def bg(sl, color):
    sl.background.fill.solid(); sl.background.fill.fore_color.rgb = rgb(color)
def plot_layout(chart, x, y, w, h):
    """그림 영역을 차트 틀 안의 비율로 못박는다(막대 아래에 글을 줄 맞추려고)."""
    pa = chart._chartSpace.find(qn("c:chart")).find(qn("c:plotArea"))
    old = pa.find(qn("c:layout"))
    if old is not None: pa.remove(old)
    lay = etree.SubElement(pa, qn("c:layout")); pa.remove(lay); pa.insert(0, lay)
    ml = etree.SubElement(lay, qn("c:manualLayout"))
    for tag, v in (("layoutTarget", "inner"), ("xMode", "edge"), ("yMode", "edge"), ("x", x), ("y", y), ("w", w), ("h", h)):
        etree.SubElement(ml, qn("c:" + tag)).set("val", str(v))
def chart_font(chart, size, color="15171A"):
    chart.font.name = F; chart.font.size = Pt(size); chart.font.color.rgb = rgb(color)
def save(p):
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo.pptx"); p.save(out); print(out)

# 한 문장 장: 가운데에 문장 하나(굵지 않게 46pt), 낱말 둘만 색과 굵기, 아래 회색 한 줄. 개체 셋.
INK, GREEN, SUB, DIM = "15171A", "0E9F6E", "9AA0A6", "B4B8BD"
p = new()
sl = p.slides.add_slide(p.slide_layouts[5])
title(sl, 1.6, 2.0, 10.13, 2.4, [[("잠은 기억을 ", None, None, None), ("쉬게 하지", None, None, None), (" 않는다", None, None, None)],
      [("해마에서 겉질로 ", None, None, None), ("옮겨 적는다", GREEN, True, None), ("고 본다", None, None, None)]], 46, color=INK, align="c", anchor="m", line=1.25)
T(sl, 2.6, 4.75, 8.13, 1.0, ["깊은 잠의 느린 뇌파가 오르는 순간에 방추파와 해마의 잔물결이 겹치고,", "그때 낮의 활동이 다시 재생된다"], 20, color=SUB, align="c", line=1.3, name="받치는 줄")
T(sl, 0.9, 6.8, 9.0, 0.3, "Diekelmann & Born (2010); Wilson & McNaughton (1994), Science 265", 10, color=DIM, name="출처")
T(sl, 11.5, 6.8, 0.93, 0.3, "3", 10, color=DIM, align="r", name="쪽")
sl = p.slides.add_slide(p.slide_layouts[5])
title(sl, 1.6, 2.2, 10.13, 2.4, ["쥐가 달린 길을, 뒤이어 든 잠에서", [("해마가 ", None, None, None), ("같은 순서로", GREEN, True, None), (" 다시 달렸다", None, None, None)]], 46, color=INK, align="c", anchor="m", line=1.25)
T(sl, 2.6, 4.95, 8.13, 0.6, "낮에 함께 켜진 장소세포 짝은 잠든 뒤에도 함께 켜졌고(1994), 켜지는 순서도 낮과 같았다(2002)", 20, color=SUB, align="c", name="받치는 줄")
T(sl, 0.9, 6.8, 9.0, 0.3, "Wilson & McNaughton (1994), Science 265: 676–679; Lee & Wilson (2002), Neuron 36: 1183–1194", 10, color=DIM, name="출처")
T(sl, 11.5, 6.8, 0.93, 0.3, "4", 10, color=DIM, align="r", name="쪽")
save(p)
