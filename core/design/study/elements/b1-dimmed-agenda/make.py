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

# ── 차례를 다시 보여 주되 지금 할 것만 남기고 옅게 (BOND 2025의 3쪽과 9쪽, 넷플릭스 문화 자료 4쪽과 22쪽의 짜임) ──
# 내용: 잠이 기억을 굳히는 과정. 교과서 수준의 사실만(해마에서 겉질로 옮겨 가는 체계 굳히기, 느린 뇌파와 수면 방추, 해마 재생).
BAND, INK, DOT, PALE, GHOST = '#005179', '#595959', '#2E4162', '#D6EEFF', '#D2D2D2'
ITEMS = [('낮에 배운 것은 어디에 먼저 적히나 =', '해마에 빠르게, 그러나 약하게', '2-6'),
         ('깊은 잠에서 무슨 일이 벌어지나 =', '느린 뇌파 + 수면 방추 + 해마의 재생', '7-15'),
         ('기억은 어디로 옮겨 가나 =', '해마에서 겉질로, 여러 밤에 걸쳐', '16-22'),
         ('잠을 못 자면 무엇을 잃나 =', '새로 배운 것부터', '23-28'),
         ('그래서 언제 자야 하나 =', '배운 날 밤', '29-33')]

def agenda(p, now, page):
    s = slide(p, '#FFFFFF')
    box(s, 0, 0, W, 0.94, fill=BAND, name='머리띠')
    text(s, 0.33, 0, 6, 0.94, '차례', size=22, color='#FFFFFF', anchor='m', name='제목')
    text(s, W - 1.2, 1.08, 0.86, 0.25, '쪽', size=10, color=INK, bold=True, align='r', name='쪽 머리')
    top, step, x = 1.55, 1.04, 0.95
    rule(s, x, top + 0.1, x, top + step * (len(ITEMS) - 1) + 0.62, DOT, 1.25, arrow=True, name='차례 선')
    for i, (q, a, pg) in enumerate(ITEMS):
        y = top + step * i; live = now is None or now == i
        c = box(s, x - 0.14, y, 0.28, 0.28, fill=DOT if live else PALE, line=DOT, lw=1, shape=MSO_SHAPE.OVAL, name='번호 동그라미')
        text(s, x - 0.14, y, 0.28, 0.28, str(i + 1), size=10, color='#FFFFFF' if live else DOT, bold=True, align='c', anchor='m', name='번호')
        text(s, x + 0.42, y - 0.07, 10, 0.75, [[(q, {'bold': True})], a], size=17, color=INK if live else GHOST, line=1.12, name='물음과 답')
        text(s, W - 1.9, y + 0.1, 1.56, 0.3, pg, size=11, color=INK if live else GHOST, align='r', name='쪽 범위')
    rule(s, 0, 7.2, W, 7.2, '#8C8C8C', 0.75, name='바닥선')
    text(s, W - 1.2, 7.26, 0.8, 0.2, str(page), size=9, color='#8C8C8C', align='r', name='쪽')
    return s

p = deck()
agenda(p, None, 1)        # 처음: 모두 진하게
agenda(p, 1, 7)           # 둘째 갈래로 들어갈 때: 둘째만 남긴다
agenda(p, 3, 23)          # 넷째 갈래로 들어갈 때
p.save(os.path.join(HERE, 'demo.pptx'))
