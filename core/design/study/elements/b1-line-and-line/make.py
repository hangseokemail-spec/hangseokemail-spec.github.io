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

# ── 말 한 줄, 선 한 줄 (넷플릭스 문화 자료 2009, 21~24쪽과 41~44쪽의 짜임) ──
# 내용: 잠이 기억을 굳히는 과정. 잔 쪽이 덜 잊는다는 것은 Berres·Erdfelder 2021 메타분석(g = 0.44)으로 받친다.
# Jenkins & Dallenbach 1924 원문은 열지 못해 '여덟 시간'이라는 말은 쓰지 않는다. 되풀이해 튼다는 것은 Lee·Wilson 2002.
INK, ASIDE, BLUE, GREEN, RED, MARK = '#000000', '#989898', '#0E86D4', '#008A1E', '#D62900', '#B84540'

def page(p, n):
    s = slide(p, '#FFFFFF')
    box(s, 0.43, 6.36, 1.02, 0.46, fill=MARK, name='왼쪽 아래 표지(늘 같은 자리)')
    text(s, 0.43, 6.36, 1.02, 0.46, '잠과 기억', size=11, color='#FFFFFF', bold=True, align='c', anchor='m', name='표지 글')
    text(s, W - 1.5, 6.56, 0.7, 0.22, str(n), size=8, color=ASIDE, align='r', name='쪽')
    return s

p = deck()
# 1) 문장만 있는 장: 위에서 35% 자리에 가운데 정렬, 그 아래 62% 크기의 회색 곁말
s = page(p, 1)
text(s, 1.6, 1.9, W - 3.2, 2.0, ['잠은 그날 배운 것을', [('지키기만', {'italic': True}), (' 하는 걸까', {})]], size=36, color=INK, align='c', anchor='b', line=1.3, name='한 문장')
text(s, 2.6, 4.2, W - 5.2, 1.0, ['아니면 자는 동안', '기억을 다시 쓰는 걸까'], size=22, color=ASIDE, align='c', line=1.25, name='회색 곁말')

# 2) 선 두 개만 있는 장: 한 점에서 갈라진다
s = page(p, 2)
text(s, 1.0, 0.7, W - 2.0, 1.5, ['같은 것을 외운 두 사람', [('자고 난 쪽이', {}), (' 덜 잊는다', {'color': RED})]], size=34, color=INK, align='c', line=1.3, name='제목 두 줄(색은 낱말 하나)')
rule(s, 2.0, 4.1, 10.6, 3.3, GREEN, 2.5, arrow=True, name='위로 가는 선')
rule(s, 2.0, 4.1, 10.5, 5.7, RED, 2.5, arrow=True, name='아래로 가는 선')
text(s, 6.9, 3.05, 3.0, 0.4, '잔 사람', size=16, color=INK, name='선 이름')
text(s, 6.9, 5.6, 3.0, 0.4, '깨어 있던 사람', size=16, color=INK, name='선 이름')
text(s, 3.2, 6.5, 8.6, 0.3, '선이 벌어진 폭은 잰 값이 아니다. 방향만 그렸다(Berres·Erdfelder 2021 메타분석, g = 0.44, 치우침을 바로잡으면 0.28)', size=10, color=ASIDE, align='r', name='밝힘')

# 3) 문장 + 괄호 속 혼잣말: 듣는 사람이 속으로 할 말을 먼저 적는다
s = page(p, 3)
text(s, 1.2, 2.0, W - 2.4, 3.0, ['깨어 있으면 새 일이 자꾸 들어와', '앞의 기억을 밀어낸다', '(그럼 잠은 그저 방해가 없는 시간일까)'], size=36, color=INK, align='c', anchor='m', line=1.35, name='한 문장과 혼잣말')

# 4) 선 하나만 있는 장
s = page(p, 4)
text(s, 1.0, 0.75, W - 2.0, 1.4, ['아니다, 깊은 잠에서 해마는', [('낮의 일을 ', {}), ('되풀이해 틀어 준다', {'color': BLUE})]], size=34, color=INK, align='c', line=1.3, name='제목 두 줄')
rule(s, 1.9, 6.0, 9.6, 2.7, INK, 2.0, arrow=True, name='선 하나')
text(s, 9.75, 2.5, 3.2, 0.4, '겉질에 남는 기억', size=16, color=INK, name='선 끝 이름')
text(s, 5.2, 5.0, 3.4, 0.4, '밤마다 조금씩', size=16, color=INK, name='선 가운데 이름')
p.save(os.path.join(HERE, 'demo.pptx'))
