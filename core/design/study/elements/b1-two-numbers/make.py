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

# ── 큰 숫자 둘과 그 아래 한 줄 (에어비앤비 2009년 투자 설명 자료 1, 2, 4번 장의 짜임) ──
# 내용: 도시 버스 노선 개편 제안. 도시와 숫자 모두 지어낸 예.
BLUE, PINK, INK, MUTE = '#129BF9', '#E6007E', '#404040', '#7F7F7F'
THIN = 'Pretendard ExtraLight'

def page(p, label, n):
    s = slide(p, '#FFFFFF')
    text(s, 0.34, 0.22, 8, 0.6, label, size=28, color=BLUE, bold=True, name='장 이름(왼쪽 위)')
    text(s, W - 1.34, 0.22, 1.0, 0.6, str(n), size=28, color=BLUE, bold=True, align='r', name='장 번호(오른쪽 위)')
    text(s, W - 5.3, 7.1, 5.0, 0.24, '지어낸 예: 도시와 숫자는 꾸민 것', size=9, color='#A6A6A6', align='r', name='알림')
    return s

p = deck()
# 1) 첫 장: 두 색 이름 + 일곱 낱말 안쪽의 한 문장
s = page(p, '안녕하세요', 1)
text(s, 0, 2.55, W, 1.2, [[('덜 갈아타는', {'color': BLUE}), ('버스', {'color': PINK})]], size=66, bold=True, align='c', anchor='m', name='이름(두 색)')
text(s, 0, 3.95, W, 0.6, '노선은 줄이고, 기다리는 시간은 절반으로.', size=26, color=MUTE, align='c', name='한 문장')

# 2) 문제 장: 세 문장, 문장마다 앞머리만 굵고 진하게
s = page(p, '문제', 2)
rows = [('기다림', '이 길다. 낮 배차 간격이 평균 18분이다.'),
        ('노선', '이 너무 많다. 62개 가운데 절반이 서로 겹친다.'),
        ('갈아탈 곳', '이 정해져 있지 않아 길에서 헤맨다.')]
for i, (a, b) in enumerate(rows):
    text(s, 2.9, 2.25 + i * 1.12, 8.6, 0.6, [[(a, {'bold': True, 'color': INK}), (b, {})]], size=25, color=MUTE, name='문제 한 줄')

# 3) 근거 장: 숫자 둘, 저마다 아래에 회색 두 줄
s = page(p, '먼저 해 본 곳', 4)
for cx, num, cap in ((3.72, '41,000', ['명이 하루에 시범 구간', '간선 2를 탔다']), (9.6, '6분', ['시범 구간의 낮 배차 간격', '개편 전에는 18분'])):
    text(s, cx - 3.0, 2.35, 6.0, 1.5, num, size=84, color=BLUE, font=THIN, align='c', anchor='m', name='큰 숫자')
    text(s, cx - 2.6, 4.05, 5.2, 0.9, cap, size=17, color=MUTE, align='c', line=1.25, name='숫자 아래 두 줄')
p.save(os.path.join(HERE, 'demo.pptx'))
