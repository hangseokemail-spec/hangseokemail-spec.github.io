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

# 다리 차트: 큰 숫자에서 작은 숫자로 내려가는 까닭을 막대 넷으로. 쌓은 막대의 바닥 계열을 투명하게 둔 진짜 차트.
INK, NAVY, RED, RED2, DIM = "15171A", "14315C", "C8321F", "E8A39A", "7C828A"
p = new(); sl = p.slides.add_slide(p.slide_layouts[5])
title(sl, 0.55, 0.4, 12.2, 1.25, [[("영업이익은 83조 원으로 최대였지만, ", None, None, None), ("영업외비용 33조 원", RED, None, None), ("이 빠져", None, None, None)],
      "순이익은 40조 원에 그쳤다"], 30, bold=True, color=INK, line=1.12)
# 왼쪽 까닭 칸(선 두 줄 사이의 글, 상자 없음)
L(sl, 0.55, 2.05, 3.75, 2.05, color=INK, lw=1.5, name="까닭 윗줄")
T(sl, 0.55, 2.2, 3.2, 0.4, "무슨 일이 있었나", 14, bold=True, color=DIM, name="까닭 머리")
T(sl, 0.55, 2.65, 3.2, 2.6, ["원화가 강해져 외환 관련 손실이 11.6조 원 났다.", "", "이를 포함한 순영업외비용은 32.6조 원이다.", "", "순이익은 전분기 93.9조 원에서 58% 줄었다."], 17, color=INK, line=1.2, name="까닭 글")
L(sl, 0.55, 5.6, 3.75, 5.6, color="C9CCD1", lw=0.75, name="까닭 아랫줄")
T(sl, 0.55, 5.7, 3.2, 0.7, ["순이익률 38%", "영업이익률 80%"], 15, bold=True, color=NAVY, line=1.25, name="이익률")

cats = ["영업이익", "영업외비용", "법인세 등", "순이익"]
base = [0, 50.7, 39.8, 0]; ink = [83.3, 0, 0, 39.8]; fx = [0, 11.6, 0, 0]; other = [0, 21.0, 10.9, 0]
cd = CategoryChartData(); cd.categories = cats
cd.add_series("바닥", base); cd.add_series("합계", ink); cd.add_series("그 밖의 비용", other); cd.add_series("외환 관련 손실", fx)
CX, CY, CW, CH = 4.3, 1.95, 8.5, 4.55
gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, Inches(CX), Inches(CY), Inches(CW), Inches(CH), cd); gf.name = "다리 차트"
ch = gf.chart; chart_font(ch, 15); ch.has_legend = False
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = 95
ca = ch.category_axis; ca.format.line.color.rgb = rgb(INK); ca.tick_labels.font.size = Pt(17); ca.tick_labels.font.bold = True
from pptx.enum.chart import XL_TICK_MARK
ca.major_tick_mark = XL_TICK_MARK.NONE
pl = ch.plots[0]; pl.gap_width = 45; pl.overlap = 100
for s, col in zip(pl.series, [None, NAVY, RED, RED2]):
    if col is None: s.format.fill.background()
    else: s.format.fill.solid(); s.format.fill.fore_color.rgb = rgb(col)
    s.format.line.fill.background()
plot_layout(ch, 0.0, 0.1, 1.0, 0.78)
# 값 이름표는 글상자로(막대 가운데 = 차트 너비의 4등분 가운데). 차트 그림 영역: 위 10%, 높이 78%, 눈금 0~95
def yv(v): return CY + CH * (0.1 + 0.78 * (1 - v / 95.0))
for i, (txt, v, col) in enumerate([("83.3", 83.3, INK), ("−32.6", 83.3, RED), ("−10.9", 50.7, RED), ("39.8", 39.8, INK)]):
    cx = CX + CW * (i + 0.5) / 4
    T(sl, cx - 1.0, yv(v) - 0.5, 2.0, 0.45, txt, 26, bold=True, color=col, align="c", name="값 %s" % cats[i])
cx = CX + CW * 1.5 / 4
T(sl, cx - 0.9, yv(83.3 - 5.8) - 0.15, 1.8, 0.3, "외환 관련 손실 11.6", 13, bold=True, color="7A1B10", align="c", name="외환 이름표")
T(sl, cx - 0.9, yv(50.7 + 10.5) - 0.15, 1.8, 0.3, "그 밖 21.0", 13, bold=True, color="FFFFFF", align="c", name="그 밖 이름표")
T(sl, 0.55, 6.6, 12.2, 0.7, ["단위 조 원. 영업이익과 순이익: SK하이닉스 2026년 3분기 잠정 실적 공시와 경영실적 보도자료(2026.10.28).",
   "순영업외비용 32.6과 외환 관련 손실 11.6은 같은 날 언론 보도에서 옮긴 값이다. 회사 보도자료 본문에서는 확인하지 못했다.",
   "‘법인세 등 10.9’와 ‘그 밖 21.0’은 공시 숫자의 차이로 계산한 값이다(83.3 − 32.6 − 39.8, 32.6 − 11.6)."], 10, color=DIM, line=1.15, name="출처")
save(p)
