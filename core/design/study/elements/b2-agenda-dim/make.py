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

# 흐린 차례: 차례를 장 사이에 되풀이해 끼우되, 지금 갈래만 색을 주고 나머지는 흐리게. 상자, 번호 동그라미, 아이콘 없음.
INK, ON, OFF, DIM = "15171A", "1D4ED8", "C9CCD1", "8A9099"
items = ["낮에 해마가 받아 적는다", "깊은 잠에서 다시 튼다", "겉질로 옮겨 적는다", "남길 것만 남긴다"]
notes = ["새 기억은 먼저 해마에 기대어 저장된다", "느린 뇌파, 방추파, 해마의 잔물결이 한 박자로 겹친다",
         "되풀이해 틀수록 겉질의 연결이 굵어진다", "잠든 동안 약한 연결이 줄어든다는 가설이 있다"]
p = new()
for cur in (1, 2):
    sl = p.slides.add_slide(p.slide_layouts[5])
    title(sl, 0.9, 0.55, 8.0, 0.4, "잠이 기억을 굳히는 네 걸음", 16, bold=True, color=DIM)
    y = 1.45
    for i, it in enumerate(items):
        on = (i == cur)
        T(sl, 0.9, y, 8.6, 0.95, it, 50, bold=on, color=ON if on else OFF, name="차례 %d%s" % (i + 1, " (지금)" if on else ""))
        if on:
            T(sl, 9.0, y + 0.2, 3.6, 0.8, notes[i], 17, color=INK, line=1.2, name="지금 갈래 풀이")
            L(sl, 8.72, y + 0.14, 8.72, y + 0.92, color=ON, lw=1.5, name="풀이 세로줄")
        y += 1.18
    T(sl, 0.9, 6.75, 10.5, 0.4, "출처: Diekelmann & Born (2010), Nature Reviews Neuroscience 11; Rasch & Born (2013), Physiological Reviews 93; Tononi & Cirelli (2014), Neuron 81.", 10, color=DIM, name="출처")
    T(sl, 11.8, 6.75, 0.9, 0.3, "%d / 4" % (cur + 1), 10, color=DIM, align="r", name="쪽")
save(p)
