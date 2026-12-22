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

# 오르는 계단: 지금 자리에서 목표까지를 높이가 다른 칸 다섯으로. 칸은 윗줄만 굵고, 왼쪽 위 빈 곳에 목표 숫자를 크게.
BG, INK, CY, DIM, STEP, NOW = "0E1A22", "E9EEF2", "39C6D6", "7F8E99", "13252F", "1B4350"
p = new(); sl = p.slides.add_slide(p.slide_layouts[5]); bg(sl, BG)
title(sl, 0.6, 0.4, 9.5, 0.7, "네 걸음으로 기다리는 시간을 반으로 줄인다", 30, bold=True, color=INK)
T(sl, 10.4, 0.5, 2.35, 0.4, "지어낸 예 (도시와 숫자 모두)", 11, color=DIM, align="r", name="지어낸 예")
T(sl, 0.6, 1.55, 5.6, 1.5, [[("12분 ", DIM, False, 40), ("→ ", CY, True, 54), ("6분", CY, True, 88)]], 88, color=CY, name="목표 숫자")
T(sl, 0.62, 3.05, 4.2, 0.4, "한솔시 간선 버스 평균 배차 간격", 16, color=INK, name="목표 풀이")
steps = [("지금", "평균 배차 12분", ["노선 41개 가운데", "17개가 같은 길을 달린다"], NOW),
         ("1", "겹치는 노선 합치기", ["17개를 9개로 묶어", "차량 38대를 돌린다"], STEP),
         ("2", "간선 4개를 6분 간격으로", ["돌린 차량을 사람이", "몰리는 축에 넣는다"], STEP),
         ("3", "환승 거점 3곳", ["지선은 거점까지만", "가고 바로 갈아탄다"], STEP),
         ("4", "심야 노선 2개", ["밤 11시부터 1시까지", "간선 둘만 남긴다"], STEP)]
x0, w, gap, bottom = 0.6, 2.3, 0.14, 6.6
tops = [4.55, 3.95, 3.35, 2.75, 2.15]
for i, (no, head, body, col) in enumerate(steps):
    x = x0 + i * (w + gap); y = tops[i]
    if i > 0 and x < 6.3 and y < 3.6: pass
    R(sl, x, y, w, bottom - y, fill=col, name="계단 %s" % no)
    L(sl, x, y, x + w, y, color=CY, lw=2.25, name="계단 윗줄 %s" % no)
    T(sl, x + 0.2, y + 0.18, w - 0.4, 0.3, no, 12, color=CY if i else INK, bold=(i == 0), name="번호 %s" % no)
    T(sl, x + 0.2, y + 0.55, w - 0.4, 0.8, head, 19, bold=True, color=CY if i else INK, line=1.1, name="걸음 %s" % no)
    T(sl, x + 0.2, bottom - 0.95, w - 0.4, 0.7, body, 13, color=INK, line=1.25, name="풀이 %s" % no)
T(sl, 0.6, 6.85, 12.1, 0.3, "숫자는 모두 지어낸 것이다. 계단의 높이는 순서를 뜻하고 크기를 뜻하지 않는다.", 10, color=DIM, name="각주")
save(p)
