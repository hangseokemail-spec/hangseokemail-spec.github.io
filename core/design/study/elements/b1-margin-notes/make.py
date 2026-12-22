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

# ── 장 하나를 가운데 놓고 둘레에서 짚는다 (Edward Tufte가 보잉의 컬럼비아호 장을 뜯어본 쪽의 짜임) ──
# 내용: 버스 노선 개편 보고의 나쁜 장 하나를 지어내어 뜯어본다. 도시와 숫자 모두 지어낸 예.
PAPER, SHEET, INK, LEAD, HL = '#FEFFEB', '#FFFFFF', '#2A2A2A', '#7A7A7A', '#E9F27B'
p = deck(); s = slide(p, PAPER)
text(s, 0.55, 0.38, 8, 0.4, '이 장 하나에 ‘상당히’가 네 번 나온다. 뜻은 네 번 다 다르다', size=17, color=INK, font=SERIF, bold=True, name='결론 한 줄')
text(s, 9.5, 0.45, 3.3, 0.3, '지어낸 예: 도시, 숫자 모두 꾸민 것', size=9, color=LEAD, font=SERIF, align='r', name='알림')

# 가운데의 장(뜯어볼 대상). 일부러 나쁘게 쓴 글머리표 장이다
X, Y, WW, HH = 5.15, 1.55, 7.6, 4.55
box(s, X, Y, WW, HH, fill=SHEET, line='#9A9A9A', lw=0.75, name='뜯어볼 장')
text(s, X, Y + 0.16, WW, 0.5, '노선 개편 시범 운영 결과: 전반적으로 양호', size=16, color='#1A1A1A', bold=True, align='c', name='장 제목')
rule(s, X + 0.25, Y + 0.72, X + WW - 0.25, Y + 0.72, '#555555', 0.75, name='장 제목 밑줄')
h = {'hl': HL, 'bold': True}
rows = [(0.0, 13, True,  [('● 시범 구간 이용객이 ', {}), ('상당히', h), (' 늘어남', {})]),
        (0.4, 11.5, False, [('– 평일 기준, 3주 평균(1,840명 → 1,910명)', {})]),
        (0.0, 13, True,  [('● 배차 간격 준수율은 ', {}), ('상당히', h), (' 개선', {})]),
        (0.4, 11.5, False, [('– 출근 시간대 제외 시 91%', {})]),
        (0.0, 13, True,  [('● 환승 대기 시간 ', {}), ('상당히', h), (' 단축 예상', {})]),
        (0.4, 11.5, False, [('– 간선 2 구간 한정, 모형 추정', {})]),
        (0.4, 11.5, True,  [('– 다만 출근 시간대 지연은 ', {}), ('상당히', h), (' 남아 있음', {})]),
        (0.8, 10.5, False, [('· 07~09시 평균 지연 11분(개편 전 4분)', {})])]
yy = Y + 0.92
for ind, sz, b, runs in rows:
    text(s, X + 0.4 + ind, yy, WW - 0.8 - ind, 0.36, [runs], size=sz, color='#1A1A1A', bold=b, name='장 속 글')
    yy += 0.42 if ind == 0 else 0.4

# 둘레의 주석과 이끄는 선. 선은 0.5pt, 끝은 짚는 낱말 바로 옆
def note(x, y, w, t, to, nm):
    text(s, x, y, w, 1.2, t, size=11, color=INK, font=SERIF, line=1.25, name='주석: ' + nm)
    rule(s, to[0], to[1], to[2], to[3], LEAD, 0.5, arrow=True, name='이끄는 선: ' + nm)
note(0.55, 1.2, 4.0, ['제목은 “양호”라고 안심시킨다. 맨 아래 줄을 읽으면 출근길 지연이 4분에서 11분으로 늘었다. 제목은 “출근길 지연이 세 배 가까이 늘었다”여야 한다.'],
     (4.55, 1.55, 7.0, 1.93), '제목')
note(0.55, 2.75, 4.0, ['이용객 “상당히”는 1,840명에서 1,910명, 곧 3.8%다. 숫자를 적었으면 꾸밈말은 지운다.'],
     (4.55, 2.95, 7.55, 2.62), '첫째')
note(0.55, 3.85, 4.0, ['준수율 “상당히 개선”은 가장 붐비는 시간을 뺀 값이다. 뺀 까닭과 넣은 값을 함께 적어야 한다.'],
     (4.55, 4.05, 7.5, 3.5), '둘째')
note(0.55, 4.95, 4.0, ['가장 무거운 사실이 넷째 단계 들여쓰기, 가장 작은 글자에 있다. 들여쓰기가 깊을수록 덜 중요해 보인다.'],
     (4.55, 5.25, 6.3, 5.02), '맨 아래 줄')
text(s, 5.15, 6.3, 7.6, 0.75, ['고쳐 쓰면: 제목 한 문장에 가장 무거운 숫자를 넣고, 글머리표 여덟 줄은 지연 시간을 시간대별로 그린 차트 하나로 바꾼다.'],
     size=12, color=INK, font=SERIF, line=1.3, name='고치는 법')
text(s, 0.55, 6.98, 6, 0.26, '짜임의 출처: E. Tufte, PowerPoint Does Rocket Science (2005)', size=9, color=LEAD, font=SERIF, name='출처')
p.save(os.path.join(HERE, 'demo.pptx'))
