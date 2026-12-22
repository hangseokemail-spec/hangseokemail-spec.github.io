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

# 막대 옆 큰 숫자: 왼쪽 58%는 진짜 막대 차트, 오른쪽에 숫자 하나를 96pt로. 막대 아래에 증감률 줄을 막대와 줄 맞춘다.
INK, BAR, DIM, ACC = "15171A", "0F6B4F", "8A9099", "0F6B4F"
p = new(); sl = p.slides.add_slide(p.slide_layouts[5])   # 5 = 제목만
title(sl, 0.55, 0.42, 8.0, 0.75, "매출", 44, bold=True, color=INK)
T(sl, 0.55, 1.2, 8.0, 0.4, "조 원, K-IFRS 연결 기준", 20, color=INK, name="단위")

cats = ["2025 3분기", "2026 2분기", "2026 3분기"]; vals = [24.4, 79.3, 104.6]
cd = CategoryChartData(); cd.categories = cats; cd.add_series("매출", vals)
CX, CY, CW, CH = 0.55, 1.85, 7.2, 3.75
gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(CX), Inches(CY), Inches(CW), Inches(CH), cd); gf.name = "매출 막대"
ch = gf.chart; chart_font(ch, 16); ch.has_legend = False; ch.has_title = False
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = 110
ca = ch.category_axis; ca.format.line.color.rgb = rgb(INK); ca.format.line.width = Pt(1); ca.tick_labels.font.size = Pt(18); ca.tick_labels.font.bold = True
ca.has_major_gridlines = False
from pptx.enum.chart import XL_TICK_MARK
ca.major_tick_mark = XL_TICK_MARK.NONE
pl = ch.plots[0]; pl.gap_width = 18; pl.has_data_labels = True
dl = pl.data_labels; dl.position = XL_LABEL_POSITION.INSIDE_END; dl.font.size = Pt(16); dl.font.color.rgb = rgb("FFFFFF"); dl.number_format = '0.0'; dl.number_format_is_linked = False
s = pl.series[0]; s.format.fill.solid(); s.format.fill.fore_color.rgb = rgb(BAR)
plot_layout(ch, 0.0, 0.02, 1.0, 0.84)

# 막대 가운데에 맞춘 증감률 줄(그림 영역 너비를 3등분한 가운데)
row = [("", ""), ("+32%", "전분기 대비"), ("+328%", "전년 동기 대비")]
for i, (g, lab) in enumerate(row):
    cx = CX + CW * (i + 0.5) / 3
    if g:
        T(sl, cx - 1.1, 5.68, 2.2, 0.4, g, 20, bold=True, color=ACC, align="c", name="증감률 %d" % i)
        T(sl, cx - 1.1, 6.08, 2.2, 0.3, lab, 12, color=DIM, align="c", name="증감률 이름 %d" % i)

T(sl, 8.45, 2.55, 4.5, 1.5, "+328%", 96, color=INK, name="큰 숫자")
T(sl, 8.5, 4.15, 4.3, 1.0, ["분기 매출이 처음으로", "100조 원을 넘었다"], 24, color=INK, line=1.15, name="큰 숫자 풀이")
L(sl, 0.55, 6.72, 12.78, 6.72, color="D5D8DC", lw=0.75, name="바닥 줄")
T(sl, 0.55, 6.82, 11.6, 0.5, ["출처: SK하이닉스 2026년 3분기 경영실적 보도자료와 잠정 실적 공시(2026.10.28). 2026 3분기 104조 6,155억 원, 2025 3분기 24조 4,489억 원.",
   "2026 2분기 79.3조 원은 회사가 밝힌 전분기 대비 +32%에서 거꾸로 계산한 값이다."], 10, color=DIM, line=1.15, name="출처")
T(sl, 12.0, 6.82, 0.8, 0.3, "5", 10, color=DIM, align="r", name="쪽")
save(p)
