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

# ── 틀: 밤하늘 바탕, 두 색 제목, 얇은 큰 숫자, 유리판 ─────────────────────────
BG = [(0, '#040B25'), (0.62, '#071A40'), (1, '#0A2C63')]      # 위는 거의 검정, 아래 3분의 1에서 파랑이 올라온다
WHITE, PALE, CYAN, DIM = '#FFFFFF', '#A7D7E5', '#6FD3F0', '#9FB4D6'
GLASS, EDGE = '#0D2042', '#2B4F86'
MX = 0.72                                                   # 왼쪽 여백 5.4%

def frame(p, eyebrow, t1, t2, sub, note='지어낸 예 · 도시와 숫자는 실제가 아니다'):
    s = slide(p, None, BG)
    text(s, MX, 0.5, 6, 0.3, '2026 버스 노선 개편 설명회', size=11, color=WHITE, name='자료 이름')
    y = 0.98
    if eyebrow:
        text(s, MX, y, 8, 0.32, eyebrow, size=15, color=WHITE, name='갈래'); y += 0.3
    text(s, MX, y, 12, 0.6, [[(t1 + ' ', {}), (t2, {'color': PALE})]], size=28, color=WHITE, bold=True, name='제목')
    text(s, MX, y + 0.62, 12, 0.4, sub, size=16, color='#D1DCFA', name='한 줄 풀이')
    text(s, MX, 7.02, 10, 0.25, note, size=10, color=DIM, name='주')
    return s

def kpi(s, x, w, label, num, unit, desc, delta):
    text(s, x, 2.62, w, 0.62, label, size=14, color=WHITE, bold=True, anchor='b', name='이름')
    rule(s, x, 3.32, x + w - 0.3, 3.32, '#5E86C2', 1.0)
    text(s, x, 3.42, w, 0.95, [[(num, {}), (unit, {'size': 18, 'color': DIM})]], size=50, color=PALE, name='숫자')
    text(s, x, 4.42, w - 0.2, 0.6, desc, size=12, color=WHITE, name='풀이')
    text(s, x, 5.05, w - 0.2, 0.3, delta, size=12, color=CYAN, name='달라진 것')

def glass(s, x, y, w, h, name=None):
    return box(s, x, y, w, h, fill=GLASS, alpha=78, line=EDGE, lw=1.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12, name=name)

p = deck()

# 1장: 숫자 다섯
s = frame(p, None, '지금 노선은', '갈아타는 시간이 길다', '하루 이용 기록으로 본 다섯 가지')
rows = [('하루\n이용', '41', '만 명', '평일 평균 타는 사람', '지난해보다 3% 줄었다'),
        ('갈아타는\n사람', '38', '%', '한 번 넘게 갈아탄다', '열에 넷 가까이'),
        ('기다리는\n시간', '11.5', '분', '갈아탈 때 평균', '출근 때는 14분'),
        ('겹치는\n구간', '27', '곳', '세 노선 넘게 겹친다', '도심에 몰려 있다'),
        ('빈 버스', '19', '%', '낮 시간 자리 열에 둘만 참', '외곽 순환 노선')]
for i, r in enumerate(rows):
    kpi(s, MX + i * 2.42, 2.42, *r)

# 2장: 갈래를 여는 장. 가운데 두 줄뿐
s = slide(p, None, BG)
text(s, 0, 3.18, W, 0.35, '둘째 이야기', size=15, color=CYAN, align='c', name='갈래')
text(s, 0, 3.55, W, 0.7, '줄기 노선 넷으로 묶는다', size=28, color=WHITE, bold=True, align='c', name='제목')

# 3장: 오르는 유리판 넷과 아래 숫자 띠
s = frame(p, '개편안', '가까운 정류장에서', '빠른 줄기로', '집 앞 노선은 남기고, 줄기 노선에 자주 오는 차를 얹는다')
cards = [('마을', '집 앞까지 가는\n작은 버스', '15분마다'), ('지선', '동네와 역을\n잇는다', '10분마다'),
         ('줄기', '큰길을 곧게\n달린다', '5분마다'), ('급행', '역 네 곳만\n선다', '8분마다')]
for i, (h, d, f) in enumerate(cards):
    x, y = MX + i * 3.02, 3.55 - i * 0.22
    glass(s, x, y, 2.74, 2.05, name='판 ' + h)
    text(s, x, y + 0.22, 2.74, 0.4, h, size=18, color=CYAN, bold=True, align='c')
    text(s, x, y + 0.68, 2.74, 0.7, d, size=14, color=WHITE, align='c')
    text(s, x, y + 1.5, 2.74, 0.3, f, size=12, color=DIM, align='c')
rule(s, 4.9, 5.98, W - MX, 5.98, '#5E86C2', 1.0)
for i, (n, u, k, d) in enumerate([('7', '분', '갈아타는 시간', '11.5분에서 줄어든다'), ('64', '%', '한 번에 가는 사람', '지금은 62%'), ('0', '원', '더 드는 요금', '갈아타도 그대로')]):
    x = 4.9 + i * 2.6
    text(s, x, 6.08, 1.1, 0.6, [[(n, {}), (u, {'size': 14})]], size=30, color=PALE, anchor='m', align='r')
    text(s, x + 1.2, 6.1, 1.4, 0.6, [k, [(d, {'size': 10, 'bold': False, 'color': DIM})]], size=12, color=WHITE, bold=True, anchor='m')

p.save(os.path.join(HERE, 'demo.pptx'))
