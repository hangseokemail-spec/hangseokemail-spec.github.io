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
    st = c._element.find(qn('p:style'))          # 테마가 몰래 붙이는 그림자를 없앤다
    if st is not None: c._element.remove(st)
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

# ── 다투는 물음은 두 답을 마주 놓는다 (2회차 시안 specimens/ppt/수면-read 7쪽) ──
# 내용: facts/수면.json의 논쟁 세 가지. 출처는 쪽 아래에 물음 번호로.
INK, GREEN, RED, SOFT = '#1B1D1C', '#0A6A4C', '#C23B22', '#666C69'
Q = [('느린 물결을 키우면 기억이 좋아지나', '좋아졌다', '약한 전기나 박자를 맞춘 소리로 느린 물결을 키우자 외운 것이 더 남았다. 2006년과 2013년의 연구다.',
      '그대로였다', '2019년에 12명과 19명에게 한 두 실험에서는 물결이 커졌는데도 기억은 나아지지 않았다.'),
     ('잘 자는 사람이 더 잘 기억하나', '그렇다', '52명을 재 보니 느린 물결과 방추파가 잘 맞물리는 사람일수록 밤새 기억이 더 남았다.',
      '찾지 못했다', '929명에게 그림을 외우게 한 연구에서는 잠과 기억 사이에 뚜렷한 관계가 없었다.'),
     ('자는 동안 신경의 연결은 굵어지나, 가늘어지나', '굵어진다', '되풀이가 겉질의 연결을 다져서 기억을 오래 남긴다는 설명이다.',
      '가늘어진다', '생쥐의 시냅스 6,920개를 재 보니 자고 난 뒤 맞닿은 넓이가 약 18% 작았다. 큰 시냅스는 줄지 않았다.')]
p = deck(); p.slide_width = Inches(7.5); p.slide_height = Inches(10); s = slide(p, '#FFFFFF')
text(s, 0.56, 0.56, 6.38, 0.5, '아직 결론이 나지 않은 세 가지', size=30, color=INK, bold=True, name='제목')
text(s, 0.56, 1.2, 6.38, 0.7, '왼쪽만 읽으면 과장하게 되고, 오른쪽만 읽으면 앞 쪽의 실험을 놓친다.', size=15, color=INK, line=1.45, name='읽는 법 한 줄')
for i, (q, a, at, b, bt) in enumerate(Q):
    y = 1.95 + i * 2.38
    rule(s, 0.56, y, 6.94, y, INK, 1.25, name=f'물음 {i+1} 윗줄')
    text(s, 0.56, y + 0.22, 6.38, 0.35, q, size=18, color=INK, bold=True, name=f'물음 {i+1}')
    for x, w, c, t in ((0.56, a, GREEN, at), (3.86, b, RED, bt)):
        text(s, x, y + 0.78, 3.0, 0.4, w, size=23, color=c, bold=True, name=f'물음 {i+1} 답')
        text(s, x, y + 1.22, 3.05, 1.0, t, size=13, color=INK, line=1.45, name=f'물음 {i+1} 근거')
text(s, 0.56, 9.4, 6.0, 0.4, '1: Marshall 외 2006, Ngo 외 2013, Henin 외 2019. 2: Helfrich 외 2018, Ackermann 외 2015. 3: Feld·Diekelmann 2015, de Vivo 외 2017', size=10, color=SOFT, line=1.3, name='출처')
p.save(os.path.join(HERE, 'demo.pptx'))
