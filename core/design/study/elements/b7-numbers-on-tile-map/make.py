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

# ── 요소: 네모 조각으로 짠 지도 위에 권역 숫자를 얹고, 합계 하나를 가장 크게 ─────────────
# 지도는 그림이 아니라 네모 도형이다. 글자 하나가 조각 하나, 글자가 권역이다.
MAP = ['..AAA.....EE..',
       '.AAAAA...EEEE.',
       '.AAAABBB.EEEE.',
       '..AABBBBBEEE..',
       '...CBBBBBDD...',
       '..CCCBBBDDDD..',
       '.CCCCC.DDDDD..',
       '.CCCC...DDD...',
       '..CC..........']
T, G = 0.5, 0.04                       # 조각 한 변, 사이

def tilemap(s, x0, y0, fills):
    cen = {}
    for r, line in enumerate(MAP):
        for c, k in enumerate(line):
            if k == '.': continue
            box(s, x0 + c * T, y0 + r * T, T - G, T - G, fill=fills[k], name='조각 ' + k)
            cen.setdefault(k, []).append((x0 + c * T + T / 2, y0 + r * T + T / 2))
    return {k: (sum(a for a, _ in v) / len(v), sum(b for _, b in v) / len(v)) for k, v in cen.items()}

def label(s, cx, cy, num, name, color, sub, big=False):
    w = 2.4
    text(s, cx - w / 2, cy - (0.52 if big else 0.42), w, 0.6, num, size=34 if big else 24, color=color, bold=True, align='c', anchor='m', name='권역 숫자')
    text(s, cx - w / 2, cy + (0.12 if big else 0.1), w, 0.3, name, size=13, color=sub, bold=big, align='c', name='권역 이름')

DATA = {'A': ('+0.3만', '산업 단지'), 'B': ('−0.8만', '도심'), 'C': ('+2.1만', '신도시'), 'D': ('+0.5만', '남동'), 'E': ('−0.2만', '외곽')}

p = deck()
# 1장: 어두운 바탕. 가장 크게 달라진 권역만 자홍, 나머지는 청회색 두 단계
NAVY, PINK, WHITE, DIM = '#06142B', '#BF337A', '#FFFFFF', '#9FB4D6'
s = slide(p, None, [(0, '#06142B'), (1, '#0B2748')])
text(s, 0.72, 0.55, 9, 0.55, '늘어난 사람은 신도시에 있다', size=28, color=WHITE, bold=True, name='제목')
text(s, 0.72, 1.15, 9, 0.4, '권역마다 하루 이용이 지난해보다 얼마나 달라졌나', size=16, color='#D1DCFA', name='한 줄 풀이')
cen = tilemap(s, 5.55, 1.95, {'A': '#2F5F96', 'B': '#3B4F6E', 'C': PINK, 'D': '#2F5F96', 'E': '#3B4F6E'})
text(s, 0.72, 3.05, 5, 0.3, '시 전체, 하루 이용', size=13, color=WHITE, name='합계 이름')
text(s, 0.72, 3.3, 5.2, 1.3, [[('+1.9', {}), ('만 명', {'size': 30})]], size=80, color=WHITE, bold=True, name='합계')
box(s, 0.76, 4.98, 1.35, 0.09, fill=PINK, name='짧은 줄')
text(s, 0.72, 5.28, 4.2, 0.6, '41.0만 명에서 42.9만 명으로.\n도심과 외곽은 줄었다.', size=14, color=DIM, name='풀이')
for k, (n, nm) in DATA.items():
    label(s, cen[k][0], cen[k][1], n, nm, WHITE, WHITE, big=(k == 'C'))
text(s, 0.72, 7.02, 11, 0.25, '지어낸 예 · 도시와 숫자는 실제가 아니다. 조각 하나는 동 하나쯤', size=10, color=DIM)

# 2장: 밝은 보고용. 같은 지도에 장부를 왼쪽에 붙인다
INK, MUTE, LINE = '#15202B', '#5B6876', '#C9D2DC'
s = slide(p, '#F6F7F9')
text(s, 0.72, 0.55, 11, 0.55, '권역별 하루 이용: 신도시 +2.1만, 도심 −0.8만', size=26, color=INK, bold=True, name='제목')
text(s, 0.72, 1.12, 11, 0.4, '2026년 평일 평균, 지난해와 견줌', size=15, color=MUTE, name='한 줄 풀이')
cen = tilemap(s, 5.75, 1.95, {'A': '#C9D6E6', 'B': '#DCE1E8', 'C': PINK, 'D': '#C9D6E6', 'E': '#DCE1E8'})
for k, (n, nm) in DATA.items():
    label(s, cen[k][0], cen[k][1], n, nm, WHITE if k == 'C' else INK, WHITE if k == 'C' else MUTE, big=(k == 'C'))
rows = [('신도시', '9.6', '11.7', '+2.1'), ('남동', '7.2', '7.7', '+0.5'), ('산업 단지', '5.4', '5.7', '+0.3'), ('외곽', '3.9', '3.7', '−0.2'), ('도심', '14.9', '14.1', '−0.8'), ('시 전체', '41.0', '42.9', '+1.9')]
y0 = 2.2
for j, hname in enumerate(['만 명', '지난해', '올해', '달라진 것']):
    text(s, 0.72 + [0, 1.5, 2.45, 3.4][j], y0, 1.3 if j == 0 else 0.9, 0.3, hname, size=11, color=MUTE, align='l' if j == 0 else 'r')
rule(s, 0.72, y0 + 0.36, 5.02, y0 + 0.36, INK, 1.0)
for i, r in enumerate(rows):
    y = y0 + 0.5 + i * 0.52; last = i == len(rows) - 1
    if last: rule(s, 0.72, y - 0.08, 5.02, y - 0.08, INK, 1.0)
    elif i: rule(s, 0.72, y - 0.08, 5.02, y - 0.08, LINE, 0.5)
    for j, v in enumerate(r):
        text(s, 0.72 + [0, 1.5, 2.45, 3.4][j], y, 1.4 if j == 0 else 0.9, 0.36, v, size=15, bold=(last or (i == 0 and j in (0, 3))),
             color=PINK if (i == 0 and j == 3) else INK, align='l' if j == 0 else 'r', anchor='m')
text(s, 0.72, 7.02, 11, 0.25, '지어낸 예 · 도시와 숫자는 실제가 아니다. 조각 하나는 동 하나쯤', size=10, color=MUTE)
p.save(os.path.join(HERE, 'demo.pptx'))
