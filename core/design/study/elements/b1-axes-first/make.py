# -*- coding: utf-8 -*-
# python-pptx로 편집되는 demo.pptx를 만든다. 글은 모두 글상자, 차트는 진짜 차트 개체.
# 실행: python3 make.py  →  demo.pptx (그림은 soffice --headless --convert-to pdf 뒤 pdftoppm -r 60 -jpeg)
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
from pptx.oxml.ns import qn
from lxml import etree

SANS = 'Pretendard'          # 없으면 Noto Sans KR로 바뀐다
SERIF = 'Noto Serif KR'
W, H = 13.333, 7.5           # 16:9, 인치
AL = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}
AN = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}

def rgb(h): return RGBColor.from_string(h.lstrip('#').upper())

def deck():
    p = Presentation(); p.slide_width = Inches(W); p.slide_height = Inches(H); return p

def slide(p, bg):
    s = p.slides.add_slide(p.slide_layouts[6])
    f = s.background.fill; f.solid(); f.fore_color.rgb = rgb(bg); return s

def _font(r, name, size, color, bold, italic, hl):
    r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
    r.font.color.rgb = rgb(color); r.font.name = name
    rPr = r._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        e = etree.SubElement(rPr, qn(tag)); e.set('typeface', name)
    if hl:                                   # 형광펜: 글자 뒤 배경색
        h = etree.Element(qn('a:highlight')); c = etree.SubElement(h, qn('a:srgbClr')); c.set('val', hl.lstrip('#').upper())
        rPr.find(qn('a:latin')).addprevious(h)

def text(s, x, y, w, h, paras, size=18, color='#000000', bold=False, italic=False,
         align='l', anchor='t', font=SANS, name=None, line=1.15, after=0):
    """paras: 문자열, 또는 문단 목록. 문단은 문자열이거나 (글, {size,color,bold,italic,hl,font}) 조각 목록."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name: tb.name = name
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = AN[anchor]
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    if isinstance(paras, str): paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = AL[align]; p.line_spacing = line; p.space_after = Pt(after)
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            r = p.add_run(); r.text = t
            _font(r, o.get('font', font), o.get('size', size), o.get('color', color),
                  o.get('bold', bold), o.get('italic', italic), o.get('hl'))
    return tb

def box(s, x, y, w, h, fill=None, line=None, lw=0.75, name=None, shape=MSO_SHAPE.RECTANGLE):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name: b.name = name
    b.shadow.inherit = False
    if fill: b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
    else: b.fill.background()
    if line: b.line.color.rgb = rgb(line); b.line.width = Pt(lw)
    else: b.line.fill.background()
    return b

def rule(s, x1, y1, x2, y2, color, lw=1.0, dash=False, arrow=False, name=None):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    if name: c.name = name
    c.line.color.rgb = rgb(color); c.line.width = Pt(lw)
    if dash: c.line.dash_style = MSO_LINE.DASH
    if arrow:
        e = etree.SubElement(c.line._get_or_add_ln(), qn('a:tailEnd')); e.set('type', 'triangle')
    return c

def clear_chart_bg(chart):
    """차트 바탕과 그림 영역을 투명하게(어두운 바탕 위에서 흰 판이 뜨지 않게)."""
    cs = chart._chartSpace
    sp = etree.Element(qn('c:spPr')); etree.SubElement(sp, qn('a:noFill'))
    ln = etree.SubElement(sp, qn('a:ln')); etree.SubElement(ln, qn('a:noFill'))
    cs.find(qn('c:chart')).addnext(sp)
    pa = cs.find(qn('c:chart')).find(qn('c:plotArea'))
    sp2 = etree.SubElement(pa, qn('c:spPr')); etree.SubElement(sp2, qn('a:noFill'))

def axis(ax, lo, hi, unit, color, size=11, line='#666666', fmt=None, grid=False):
    ax.minimum_scale = lo; ax.maximum_scale = hi; ax.major_unit = unit
    ax.has_major_gridlines = grid
    ax.tick_labels.font.size = Pt(size); ax.tick_labels.font.color.rgb = rgb(color); ax.tick_labels.font.name = SANS
    ax.format.line.color.rgb = rgb(line); ax.format.line.width = Pt(0.75)
    if fmt: ax.tick_labels.number_format = fmt; ax.tick_labels.number_format_is_linked = False

HERE = os.path.dirname(os.path.abspath(__file__))

# ── 빈 축부터 한 줄씩 (엔비디아 GTC 2026 기조연설 32~40쪽의 짜임) ──
# 숫자는 지어낸 예다. 잔 쪽이 덜 잊는다는 방향만 Jenkins & Dallenbach(1924, Am. J. Psychol. 35: 605-612)에서 왔다.
# 원문의 표를 구하지 못해(2026-12-23, 재수록 자료 세 곳 확인) 값을 사실로 적지 않는다. facts/수면.json에 값이 굳으면 아래 두 줄만 바꾼다.
BG, WHITE, DIM, GREEN, SAND, GRAY = '#020202', '#E3E3E3', '#8C8C8C', '#77B700', '#D8CFA0', '#9A9A9A'
HOURS = [1, 2, 4, 8]
AWAKE = [46, 31, 22, 9]
SLEEP = [70, 54, 55, 56]

def base(p, title, page):
    s = slide(p, BG)
    text(s, 9.55, 2.55, 3.3, 1.6, title, size=21, color=WHITE, align='c', anchor='m', name='제목(늘 같은 자리)', line=1.2)
    text(s, 0.55, 1.05, 1.3, 0.5, ['떠올린 비율', '%'], size=10, color=DIM, align='c', name='세로축 이름')
    text(s, 4.0, 6.28, 3.0, 0.3, '외운 뒤 지난 시간', size=10, color=DIM, align='c', name='가로축 이름')
    text(s, 0.55, 6.95, 9.5, 0.3, '지어낸 예: 숫자는 꾸민 것. 잔 쪽이 덜 잊는다는 방향만 Jenkins & Dallenbach 1924에서 왔다',
         size=9, color='#6A6A6A', name='출처')
    text(s, 12.2, 6.95, 0.7, 0.3, str(page), size=9, color='#6A6A6A', align='r', name='쪽')
    return s

def curve(s, show_awake, show_sleep):
    cd = XyChartData()
    a = cd.add_series('깨어 있던 사람'); b = cd.add_series('잔 사람')
    for h, v in zip(HOURS, AWAKE): a.add_data_point(h, v)
    for h, v in zip(HOURS, SLEEP): b.add_data_point(h, v)
    gf = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES, Inches(1.35), Inches(0.75), Inches(7.9), Inches(5.6), cd)
    gf.name = '차트(축은 처음부터 끝까지 같다)'
    ch = gf.chart; ch.has_legend = False; ch.has_title = False; clear_chart_bg(ch)
    axis(ch.value_axis, 0, 100, 20, DIM); axis(ch.category_axis, 0, 9, 1, DIM, fmt='0"시간"')
    for ser, col, on in ((ch.plots[0].series[0], GRAY, show_awake), (ch.plots[0].series[1], GREEN, show_sleep)):
        ser.smooth = False
        if on:
            ser.format.line.color.rgb = rgb(col); ser.format.line.width = Pt(2.75)
            ser.marker.style = XL_MARKER_STYLE.CIRCLE; ser.marker.size = 8
            ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = rgb(SAND)
            ser.marker.format.line.color.rgb = rgb(SAND)
        else:                                   # 아직 말하지 않은 선은 자리만 잡고 보이지 않게
            ser.format.line.fill.background(); ser.marker.style = XL_MARKER_STYLE.NONE
    return ch

# 그림 영역 안의 자리(인치). 차트 틀 1.35~9.25 × 0.75~6.35 안에서 축이 차지하는 곳을 그림을 떠서 맞춘 값이다.
PX0, PX1, PY0, PY1 = 1.86, 9.05, 0.93, 5.93
def at(hour, pct): return PX0 + (PX1 - PX0) * hour / 9.0, PY1 - (PY1 - PY0) * pct / 100.0

p = deck()
s = base(p, ['외우고 8시간 뒤', '얼마나 남아 있을까'], 1); curve(s, False, False)

s = base(p, ['외우고 8시간 뒤', '얼마나 남아 있을까'], 2); curve(s, True, False)
x, y = at(8, 9);  text(s, x - 1.0, y - 0.62, 2.0, 0.3, [[('깨어 있던 사람 ', {}), ('9%', {'color': SAND, 'bold': True})]], size=12, color=GRAY, align='c', name='선 이름표')

s = base(p, ['외우고 8시간 뒤', '얼마나 남아 있을까'], 3); curve(s, True, True)
x, y = at(8, 9);  text(s, x - 1.0, y - 0.62, 2.0, 0.3, [[('깨어 있던 사람 ', {}), ('9%', {'color': SAND, 'bold': True})]], size=12, color=GRAY, align='c', name='선 이름표')
x, y = at(8, 56); text(s, x - 1.0, y - 0.62, 2.0, 0.3, [[('잔 사람 ', {}), ('56%', {'color': SAND, 'bold': True})]], size=12, color=GREEN, align='c', name='선 이름표')

s = base(p, ['잔 사람은 8시간 뒤에도', '절반을 넘게 기억했다', '깨어 있던 사람의 6배'], 4); curve(s, True, True)
x, y9 = at(8, 9); _, y56 = at(8, 56)
rule(s, x, y9 - 0.14, x, y56 + 0.14, SAND, 1.25, dash=True, arrow=True, name='배수 화살표')
text(s, x + 0.12, (y9 + y56) / 2 - 0.2, 0.9, 0.4, '6배', size=20, color=SAND, bold=True, name='배수')
x, y = at(8, 56); text(s, x - 1.0, y - 0.62, 2.0, 0.3, [[('잔 사람 ', {}), ('56%', {'color': SAND, 'bold': True})]], size=12, color=GREEN, align='c', name='선 이름표')
x, y = at(8, 9);  text(s, x - 2.2, y + 0.02, 1.9, 0.3, [[('깨어 있던 사람 ', {}), ('9%', {'color': SAND, 'bold': True})]], size=12, color=GRAY, align='r', name='선 이름표')

p.save(os.path.join(HERE, 'demo.pptx'))
