# -*- coding: utf-8 -*-
# python-pptx로 편집되는 demo.pptx를 만든다. 글은 모두 글상자, 도형은 진짜 도형, 차트는 진짜 차트 개체.
# 실행: python3 make.py → demo.pptx. 그림은 ../../tools/ppt2jpg.sh demo.pptx demo
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE
from pptx.oxml.ns import qn
from lxml import etree

SANS = 'Pretendard'
W, H = 13.333, 7.5           # 16:9, 인치
AL = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}
AN = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}

def rgb(h): return RGBColor.from_string(h.lstrip('#').upper())

def deck():
    p = Presentation(); p.slide_width = Inches(W); p.slide_height = Inches(H); return p

def grad(fill, stops, angle=270):
    """stops: [(자리 0~1, 색)]. angle 270이면 위에서 아래로, 0이면 왼쪽에서 오른쪽으로."""
    fill.gradient(); fill.gradient_angle = angle
    gs = fill._fill._gradFill if hasattr(fill._fill, '_gradFill') else fill._xPr.find(qn('a:gradFill'))
    lst = gs.find(qn('a:gsLst'))
    for g in list(lst): lst.remove(g)
    for pos, c in stops:
        g = etree.SubElement(lst, qn('a:gs')); g.set('pos', str(int(pos * 100000)))
        e = etree.SubElement(g, qn('a:srgbClr')); e.set('val', c.lstrip('#').upper())

def slide(p, bg, stops=None, angle=270):
    s = p.slides.add_slide(p.slide_layouts[6])
    f = s.background.fill
    if stops: grad(f, stops, angle)
    else: f.solid(); f.fore_color.rgb = rgb(bg)
    return s

def _font(r, name, size, color, bold, sp=None):
    r.font.size = Pt(size); r.font.bold = bold
    r.font.color.rgb = rgb(color); r.font.name = name
    rPr = r._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        e = etree.SubElement(rPr, qn(tag)); e.set('typeface', name)
    if sp is not None: rPr.set('spc', str(int(sp * 100)))      # 글자 사이(pt)

def text(s, x, y, w, h, paras, size=18, color='#000000', bold=False, align='l', anchor='t',
         font=SANS, name=None, line=1.15, after=0, sp=None):
    """paras: 문자열, 또는 문단 목록. 문단은 문자열이거나 (글, {size,color,bold,font,sp}) 조각 목록."""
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
            _font(r, o.get('font', font), o.get('size', size), o.get('color', color), o.get('bold', bold), o.get('sp', sp))
    return tb

def box(s, x, y, w, h, fill=None, line=None, lw=0.75, name=None, shape=MSO_SHAPE.RECTANGLE,
        stops=None, angle=270, radius=None, alpha=None):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name: b.name = name
    b.shadow.inherit = False
    if stops: grad(b.fill, stops, angle)
    elif fill:
        b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:                      # 투명도: 0(안 보임)~100(꽉 참)
            c = b.fill._xPr.find(qn('a:solidFill')).find(qn('a:srgbClr'))
            a = etree.SubElement(c, qn('a:alpha')); a.set('val', str(int(alpha * 1000)))
    else: b.fill.background()
    if line: b.line.color.rgb = rgb(line); b.line.width = Pt(lw)
    else: b.line.fill.background()
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        b.adjustments[0] = min(0.5, radius / min(w, h))       # radius는 인치
    return b

def rule(s, x1, y1, x2, y2, color, lw=1.0, dash=False, arrow=False, name=None):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    if name: c.name = name
    c.line.color.rgb = rgb(color); c.line.width = Pt(lw)
    if dash: c.line.dash_style = MSO_LINE.DASH
    if arrow:
        e = etree.SubElement(c.line._get_or_add_ln(), qn('a:tailEnd')); e.set('type', 'triangle')
    return c

HERE = os.path.dirname(os.path.abspath(__file__))
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION

# ── 틀: 흰 바탕, 위 가는 줄, 파란 굵은 제목, 파란 뚜껑을 쓴 판, 이번 분기만 파란 테두리 ─────────
BLUE, INK, GRAY, PANEL, SKY, MID, WHITE = '#052F9F', '#181818', '#6B6F76', '#EBECED', '#BDD5EB', '#315683', '#FFFFFF'
SRC = '출처: SK하이닉스 뉴스룸 2026-10-28 「2026년 3분기 경영실적 발표」와 앞선 네 분기 발표. 모두 발표 때의 잠정 값(K-IFRS)'

def frame(p, n, title, sub=None):
    s = slide(p, WHITE)
    rule(s, 0.33, 0.25, 11.05, 0.25, INK, 0.75, name='위 가는 줄')
    text(s, 11.3, 0.1, 1.7, 0.3, '2026년 3분기', size=12, color=BLUE, bold=True, align='r', anchor='m', name='자료 이름')
    text(s, 0.33, 0.38, 11, 0.6, title, size=28, color=BLUE, bold=True, name='제목')
    if sub: text(s, 0.36, 0.98, 11, 0.3, sub, size=13, color=GRAY, name='기준')
    text(s, 0.33, 7.08, 11.5, 0.25, SRC, size=9, color=GRAY, name='출처')
    text(s, 12.4, 7.08, 0.6, 0.25, str(n), size=9, color=GRAY, align='r', name='쪽 번호')
    return s

def cap(s, x, y, w, label=None):
    """파란 뚜껑: 굵은 파란 줄 하나. 이름이 있으면 줄 위에"""
    if label: text(s, x + 0.08, y - 0.36, w, 0.32, label, size=15, color=BLUE, bold=True, name='판 이름')
    box(s, x, y, w, 0.07, fill=BLUE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.035, name='파란 뚜껑')

def panel(s, x, y, w, h, label):
    box(s, x, y, w, h, fill=PANEL, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12, name='판')
    cap(s, x + 0.12, y + 0.5, w - 0.24, label)

def subhead(s, x, y, w, t):
    text(s, x, y, w, 0.3, t, size=13, color=INK, bold=True, name='작은 머리'); rule(s, x, y + 0.32, x + w, y + 0.32, INK, 0.75)

p = deck()

# 1장: 큰 숫자 셋과 한 문장
s = frame(p, 5, '3분기 실적', '연결 기준, 잠정 값')
for i, (k, v, q, yv) in enumerate([('매출', '104.6', '+32%', '+328%'), ('영업이익', '83.3', '+38%', '+632%'), ('순이익', '39.8', '−58%', '+216%')]):
    x = 0.75 + i * 4.1
    cap(s, x, 1.95, 3.3)
    text(s, x + 0.2, 2.15, 3, 0.3, k, size=15, color=GRAY, name='이름')
    text(s, x + 0.2, 2.5, 3.2, 0.95, [[(v, {}), (' 조 원', {'size': 20})]], size=52, color=BLUE, bold=True, name='큰 숫자')
    text(s, x + 0.2, 3.5, 3.2, 0.35, [[('전분기보다 ', {'color': GRAY}), (q, {'bold': True}), ('   지난해보다 ', {'color': GRAY}), (yv, {'bold': True})]], size=14, color=INK, name='달라진 것')
rule(s, 0.75, 6.35, 12.55, 6.35, '#B9BCC2', 1.0); rule(s, 12.55, 4.45, 12.55, 6.35, '#B9BCC2', 1.0)      # 오른쪽과 아래에만 줄: 종이가 들린 듯
text(s, 0.95, 4.6, 11.3, 0.45, '매출과 영업이익은 전분기보다 늘고, 순이익은 줄었다', size=20, color=INK, bold=True, name='한 문장')
text(s, 1.3, 5.1, 11, 0.4, '•  영업이익률은 80%, 전분기는 76%였다', size=16, color=INK)
text(s, 0.95, 5.65, 11.3, 0.45, '→  3분기 말 순현금은 98.7조 원', size=18, color=BLUE, bold=True, name='맺는 줄')

# 2장: 왼쪽 실적 판(진짜 차트), 오른쪽 재무 판
s = frame(p, 6, '다섯 분기의 흐름')
panel(s, 0.33, 1.25, 7.7, 5.65, '실적'); panel(s, 8.2, 1.25, 4.8, 5.65, '재무')
subhead(s, 0.55, 1.98, 3.4, '매출과 영업이익'); text(s, 5.9, 2.0, 2.0, 0.3, '단위: 조 원', size=11, color=GRAY, align='r')
cd = CategoryChartData(); cd.categories = ['25년 3분기', '4분기', '26년 1분기', '2분기', '3분기']
cd.add_series('매출', (24.4, 32.8, 52.6, 79.3, 104.6)); cd.add_series('영업이익', (11.4, 19.2, 37.6, 60.5, 83.3))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(2.45), Inches(7.2), Inches(4.3), cd); gf.name = '차트(진짜 차트 개체)'
ch = gf.chart; ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.TOP; ch.legend.include_in_layout = False; ch.legend.font.size = Pt(11); ch.legend.font.name = SANS
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False
ch.category_axis.tick_labels.font.size = Pt(12); ch.category_axis.tick_labels.font.name = SANS; ch.category_axis.format.line.color.rgb = rgb('#9AA0A8')
pl = ch.plots[0]; pl.gap_width = 60; pl.overlap = -5; pl.has_data_labels = True
pl.data_labels.font.size = Pt(12); pl.data_labels.font.name = SANS; pl.data_labels.number_format = '0.0'; pl.data_labels.number_format_is_linked = False; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
for ser, col in zip(pl.series, (MID, SKY)):
    ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(col)
subhead(s, 8.42, 1.98, 4.35, '3분기 말')
for i, (k, v, d) in enumerate([('현금성 자산', '114.5', '전분기 말보다 26.5조 원 늘었다'), ('차입금', '15.8', '2.8조 원 줄었다'), ('순현금', '98.7', '현금성 자산에서 차입금을 뺀 값')]):
    y = 2.55 + i * 1.4
    box(s, 8.42, y, 4.35, 1.22, fill=WHITE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.1, name='흰 칸')
    text(s, 8.62, y + 0.12, 2, 0.3, k, size=13, color=GRAY)
    text(s, 8.62, y + 0.4, 2.3, 0.6, [[(v, {}), (' 조 원', {'size': 13})]], size=28, color=BLUE if i == 2 else INK, bold=True)
    text(s, 10.75, y + 0.48, 1.95, 0.62, d, size=11, color=INK)

# 3장: 장부. 이번 분기 칸만 파란 테두리
s = frame(p, 12, '붙임 1: 3분기 실적 장부', '단위: 억 원')
cap(s, 0.5, 1.85, 12.3, '3분기와 견준 두 분기')
cols = [('', 0.6, 2.6, 'l'), ('25년 3분기', 3.4, 1.9, 'r'), ('26년 2분기', 5.5, 1.9, 'r'), ('26년 3분기', 7.6, 1.9, 'r'), ('전분기 대비', 9.6, 1.4, 'r'), ('전년 동기 대비', 11.1, 1.6, 'r')]
rows = [('매출액', '244,489', '793,187', '1,046,155', '32%', '328%', 1), ('영업이익', '113,834', '605,426', '833,338', '38%', '632%', 1),
        ('영업이익률', '47%', '76%', '80%', '3%p', '33%p', 0), ('당기순이익', '125,975', '939,226', '397,756', '−58%', '216%', 1)]
for (h, x, w, al) in cols:
    text(s, x, 2.15, w, 0.35, h, size=13, color=INK, bold=True, align=al, anchor='m')
rule(s, 0.5, 2.58, 12.8, 2.58, INK, 1.0)
for i, r in enumerate(rows):
    y = 2.68 + i * 0.72
    if r[6]: box(s, 0.5, y, 12.3, 0.62, fill=SKY, name='굵은 줄 바탕')
    for j, (h, x, w, al) in enumerate(cols):
        text(s, x, y, w, 0.62, r[j], size=15, color=INK, bold=bool(r[6]), align=al, anchor='m')
rule(s, 0.5, 2.68 + 4 * 0.72 - 0.05, 12.8, 2.68 + 4 * 0.72 - 0.05, INK, 1.0)
box(s, 7.75, 2.08, 1.85, 3.5, line=BLUE, lw=2.25, name='이번 분기 테두리')
text(s, 0.5, 5.9, 12, 0.3, '전분기 대비와 전년 동기 대비는 회사가 낸 비교표의 값 그대로다', size=12, color=GRAY)
p.save(os.path.join(HERE, 'demo.pptx'))
