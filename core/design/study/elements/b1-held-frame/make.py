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

# ── 받침판은 그대로, 윗줄만 바꾼다 (엔비디아 GTC 2026 기조연설 16~21쪽, 24쪽의 짜임) ──
# 내용: 도시 버스 노선 개편 제안. 도시, 노선, 숫자 모두 지어낸 예.
BG, WHITE, DIM, EDGE, SAND, GREEN = '#020202', '#E6E6E6', '#8C8C8C', '#2B2B31', '#CFC6A0', '#77B700'
TRUNK = [('간선 1', '시청 ↔ 북부터미널', '6분'), ('간선 2', '강변역 ↔ 대학병원', '6분'),
         ('간선 3', '공단 ↔ 중앙시장', '8분'), ('간선 4', '신도심 순환', '8분')]
HUBS = ['시청', '중앙시장', '강변역', '대학병원', '북부터미널', '공단입구']
AREAS = [
 ('북구', ['솔밭마을', '북구청', '약수터', '새터', '한빛초교', '북부시장'],
  [('11', '솔밭 ↔ 북부터미널', '12분'), ('12', '약수터 ↔ 시청', '15분'), ('13', '새터 순환', '15분')], '지선 3개가 모두 북부터미널에서 간선 1에 닿는다'),
 ('강변', ['나루터', '강변아파트', '수변공원', '둑길', '물빛도서관'],
  [('21', '나루터 ↔ 강변역', '10분'), ('22', '수변공원 순환', '12분')], '지선 2개가 강변역에서 간선 2에 닿는다'),
 ('대학가', ['정문', '기숙사', '공학관', '후문상가', '하숙촌', '체육관'],
  [('31', '기숙사 ↔ 대학병원', '8분'), ('32', '후문상가 ↔ 중앙시장', '10분'), ('33', '하숙촌 ↔ 강변역', '12분'), ('34', '심야 순환', '20분')], '지선 4개가 간선 2와 3에 나뉘어 닿는다'),
]
L, R = 0.56, 12.78                      # 좌우 4.2% 여백(원본에서 눈으로 어림)
def spread(n, pad=0.5):                  # 띠 안에서 n개를 고르게 놓는 가운데 자리
    w = (R - L - 2 * pad) / n
    return [L + pad + w * (i + 0.5) for i in range(n)], w

p = deck()
for k, (area, stops, feeders, link) in enumerate(AREAS):
    s = slide(p, BG)
    # 1) 윗줄: 이 장에서 바뀌는 단 하나의 이름
    text(s, 0, 0.42, W, 0.7, [[('간선망', {'color': WHITE}), ('  ×  ', {'color': '#C8302A'}), (area, {'color': WHITE, 'bold': True})]],
         size=32, align='c', anchor='m', name='윗줄(장마다 바뀜)')
    # 2) 그 동네 정류장 띠
    box(s, L, 1.5, R - L, 0.58, line=EDGE, name='정류장 띠')
    xs, w = spread(len(stops))
    for x, t in zip(xs, stops): text(s, x - w / 2, 1.5, w, 0.58, t, size=14, color=WHITE, align='c', anchor='m', name='정류장')
    # 3) 지선 띠
    box(s, L, 2.18, R - L, 1.72, line=EDGE, name='지선 띠')
    xs, w = spread(len(feeders), 0.8)
    for x, (no, way, gap) in zip(xs, feeders):
        text(s, x - w / 2, 2.34, w, 0.7, no, size=40, color=GREEN, align='c', anchor='m', name='지선 번호')
        text(s, x - w / 2, 3.06, w, 0.3, way, size=13, color=WHITE, align='c', name='지선 구간')
        text(s, x - w / 2, 3.38, w, 0.3, '배차 ' + gap, size=11, color=DIM, align='c', name='지선 배차')
    # 4) 이음 띠: 위와 아래가 어떻게 만나는지 한 줄
    box(s, L, 4.0, R - L, 0.52, line=EDGE, name='이음 띠')
    text(s, L, 4.0, R - L, 0.52, link, size=13, color=WHITE, align='c', anchor='m', name='이음 말')
    # 5) 받침판: 세 장 내내 글자 하나 바뀌지 않는다
    box(s, L, 4.82, R - L, 1.9, fill='#0E0E12', line=SAND, lw=1.5, name='받침판')
    box(s, W / 2 - 0.85, 4.68, 1.7, 0.3, fill='#5E5947', name='받침판 이름표')
    text(s, W / 2 - 0.85, 4.68, 1.7, 0.3, '간선 4개 노선', size=11, color='#F2EEDD', align='c', anchor='m', name='받침판 이름')
    xs, w = spread(len(HUBS), 0.25)
    for x, t in zip(xs, HUBS):
        box(s, x - w / 2 + 0.08, 5.1, w - 0.16, 0.34, line=SAND, lw=0.75, name='환승 거점 칸')
        text(s, x - w / 2 + 0.08, 5.1, w - 0.16, 0.34, t, size=10.5, color=SAND, align='c', anchor='m', name='환승 거점')
    xs, w = spread(len(TRUNK), 0.25)
    for x, (no, way, gap) in zip(xs, TRUNK):
        text(s, x - w / 2, 5.62, w, 0.34, no, size=15, color=WHITE, bold=True, align='c', name='간선 이름')
        text(s, x - w / 2, 5.97, w, 0.28, way, size=11, color=DIM, align='c', name='간선 구간')
        text(s, x - w / 2, 6.25, w, 0.28, '배차 ' + gap, size=11, color=SAND, align='c', name='간선 배차')
    text(s, L, 6.98, 6, 0.26, '지어낸 예: 도시와 노선, 배차 간격은 모두 꾸민 것', size=9, color='#6A6A6A', name='알림')
    text(s, R - 1, 6.98, 1, 0.26, str(k + 1), size=9, color='#6A6A6A', align='r', name='쪽')
p.save(os.path.join(HERE, 'demo.pptx'))
