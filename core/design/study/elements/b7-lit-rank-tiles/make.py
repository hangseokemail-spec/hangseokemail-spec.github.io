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

# ── 요소: 등수 판 다섯을 한 줄로, 우리 것만 불을 켠다. 줄이 둘이면 아랫줄을 반 칸 밀어 놓는다 ──
BG = [(0, '#040B25'), (0.62, '#071A40'), (1, '#0A2C63')]
WHITE, PALE, DIM = '#FFFFFF', '#A7D7E5', '#7F93B5'
TW, TH, GAP = 1.8, 1.5, 0.16              # 판 너비, 높이, 사이

def tile(s, x, y, rank, who, on):
    if on:
        box(s, x + 0.35, y - 0.05, TW - 0.7, 0.05, fill='#BFEFFF', name='빛 띠')
        box(s, x, y, TW, TH, stops=[(0, '#0B5266'), (1, '#8FD3E3')], name='켜진 판')
    else:
        box(s, x, y, TW, TH, stops=[(0, '#141B2E'), (1, '#060A18')], line='#2A3550', lw=0.75, name='꺼진 판')
    text(s, x, y + 0.16, TW, 0.36, who, size=14 if not on else 16, color=WHITE if on else '#B8C4DA', bold=on, align='c', name='이름')
    text(s, x, y + 0.52, TW, 0.95, str(rank), size=54, color=WHITE if on else '#5C6B8A', align='c', anchor='m', name='등수')

def row(s, x0, y, head, label, names, mine):
    text(s, x0 - 1.75, y + 0.3, 1.6, 0.5, head, size=30, color=PALE, name='우리 등수')
    text(s, x0 - 1.75, y + 0.85, 1.6, 0.6, label, size=14, color=WHITE, bold=True, name='무엇의 등수')
    for i, n in enumerate(names):
        tile(s, x0 + i * (TW + GAP), y, i + 1, n, i == mine)

def head(s, t1, t2, sub):
    text(s, 0.72, 0.5, 6, 0.3, '2026 버스 노선 개편 설명회', size=11, color=WHITE)
    text(s, 0.72, 0.98, 12, 0.6, [[(t1 + ' ', {}), (t2, {'color': PALE})]], size=28, color=WHITE, bold=True, name='제목')
    text(s, 0.72, 1.6, 12, 0.4, sub, size=16, color='#D1DCFA', name='한 줄 풀이')
    text(s, 0.72, 7.02, 11, 0.25, '지어낸 예 · 도시 이름과 순위는 실제가 아니다', size=10, color=DIM)

p = deck()
# 1장: 등수 두 가지. 아랫줄은 반 칸 오른쪽으로
s = slide(p, None, BG); head(s, '타는 사람은 3등,', '만족은 2등', '인구가 비슷한 다섯 도시 가운데 우리 시의 자리')
row(s, 2.4, 2.75, '3등', '하루 이용', ['한솔시', '바람시', '우리 시', '마루시', '너울시'], 2)
row(s, 2.4 + 0.5, 4.42, '2등', '이용 만족', ['마루시', '우리 시', '한솔시', '너울시', '바람시'], 1)
# 2장: 등수 한 가지. 줄 하나를 화면 가운데에
s = slide(p, None, BG); head(s, '갈아타는 시간은', '다섯 가운데 넷째', '줄기 노선이 없는 도시 둘이 아래에 있다')
row(s, 2.65, 3.3, '4등', '갈아타는 시간', ['마루시', '한솔시', '너울시', '우리 시', '바람시'], 3)
for i, v in enumerate(['6분', '7분', '9분', '11.5분', '13분']):
    text(s, 2.65 + i * (TW + GAP), 4.95, TW, 0.3, v, size=14, color=PALE if i == 3 else DIM, bold=(i == 3), align='c', name='값')
p.save(os.path.join(HERE, 'demo.pptx'))
