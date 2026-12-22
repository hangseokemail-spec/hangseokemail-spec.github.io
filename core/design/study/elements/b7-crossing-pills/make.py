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

# ── 요소: 우리와 남을 세로줄로 가르고, 줄마다 알약 하나씩. 점선 아래 줄에서 색이 서로 바뀐다 ──
NAVY, TEAL, PALE, PANEL, YEL, WHITE, BG = '#0F3548', '#0B8585', '#74D2D1', '#E3F4F4', '#FFDB4A', '#FFFFFF', '#FBFEFE'
RR = MSO_SHAPE.ROUNDED_RECTANGLE
KIND = {'n': (NAVY, WHITE), 't': (TEAL, WHITE), 'p': (PALE, NAVY)}       # 알약 색이 곧 '무엇'이다

def pill(s, x, y, w, h, t, kind, size=14):
    f, c = KIND[kind]
    b = box(s, x, y, w, h, fill=f, shape=RR, radius=h / 2, name='알약')
    tf = b.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE; tf.margin_left = tf.margin_right = 0
    pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER; r = pp.add_run(); r.text = t; _font(r, SANS, size, c, False)

def page(p, t1, hl, t2, us, them, rows, ask, note, hw=3.6):
    """rows: [(줄 이름, (우리 알약 글, 색), (남 알약 글, 색))]. 마지막 줄이 점선 아래 '앞으로' 줄"""
    s = slide(p, BG)
    text(s, 0, 0.5, W / 2 - hw / 2 - 0.15 + 0.6, 0.6, t1, size=27, color=NAVY, align='r', anchor='m', name='제목 앞말')
    b = box(s, W / 2 - hw / 2 + 0.6, 0.5, hw, 0.6, fill=YEL, shape=RR, radius=0.3, name='제목 알약')
    tf = b.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE; pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    r = pp.add_run(); r.text = hl; _font(r, SANS, 27, NAVY, False)
    text(s, 0, 1.15, W, 0.55, t2, size=27, color=NAVY, align='c', name='제목 뒷줄')
    LX, MX, RX = 2.6, 6.9, 12.6                       # 판 왼쪽, 가르는 세로줄, 판 오른쪽
    box(s, LX, 3.42, RX - LX, 2.72, fill=PANEL, name='받침 판')
    rule(s, MX, 2.05, MX, 5.9, NAVY, 1.0, name='가르는 줄')
    # 머리: 점 달린 짧은 줄 아래 이름
    heads = [((LX + MX) / 2, us)] + [(MX + (RX - MX) * (i + 0.5) / len(them), t) for i, t in enumerate(them)]
    for i, (cx, nm) in enumerate(heads):
        if i == 0: box(s, cx - 0.9, 2.02, 1.8, 0.42, fill=NAVY, shape=RR, radius=0.1, name='우리 표')
        else: box(s, cx - 0.24, 2.0, 0.48, 0.48, line=NAVY, lw=1.5, shape=MSO_SHAPE.OVAL, name='남 표')
        if i == 0: text(s, cx - 0.9, 2.02, 1.8, 0.42, '우리', size=14, color=WHITE, bold=True, align='c', anchor='m')
        rule(s, cx, 2.56, cx, 2.84, NAVY, 1.0); box(s, cx - 0.035, 2.82, 0.07, 0.07, fill=NAVY, shape=MSO_SHAPE.OVAL)
        text(s, cx - 1.2, 2.95, 2.4, 0.34, nm, size=15, color=NAVY, bold=True, align='c', name='이름')
    for i, (lab, a, b2) in enumerate(rows):
        last = i == len(rows) - 1
        y = 3.68 + i * 0.78 + (0.24 if last else 0)
        if last:
            for (xa, xb) in [(0.72, 2.3), (LX + 0.35, MX - 0.3), (MX + 0.5, RX - 0.45)]:
                rule(s, xa, y - 0.2, xb, y - 0.2, NAVY, 0.75, dash=True, name='점선')
        text(s, 0.72, y - 0.1, 1.8, 0.62, lab, size=14, color=NAVY, bold=True, anchor='m', name='줄 이름')
        pill(s, LX + 0.4, y, MX - LX - 0.8, 0.42, a[0], a[1])
        pill(s, MX + 0.5, y, RX - MX - 1.0, 0.42, b2[0], b2[1])
    text(s, LX, 6.3, RX - LX, 0.4, ask, size=16, color=NAVY, bold=True, name='정할 것')
    text(s, 0.72, 7.02, 11, 0.25, note, size=10, color='#4E6472')
    return s

p = deck()
page(p, '서로의 손님으로', '넘어가는 중', '버스와 다른 탈것', '시내버스', ['지하철', '택시', '자가용'],
     [('지금\n주로 하는 일', ('정해진 길을 자주 다닌다', 'n'), ('문 앞에서 문 앞까지', 't')),
      ('지금\n주된 손님', ('출퇴근하는 사람, 학생', 'n'), ('짐이 있거나 급한 사람', 'p')),
      ('앞으로\n넓히는 곳', ('부르면 오는 버스: 급한 사람에게', 'p'), ('함께 타기, 정기권: 출퇴근하는 사람에게', 'n'))],
     '정할 것: 부르면 오는 버스를 외곽 세 동에서 먼저 해 볼 것인가', '지어낸 예 · 도시와 내용은 실제가 아니다')
page(p, '동네 책방과', '큰 온라인 서점', '누가 누구의 자리로 가나', '동네 책방', ['온라인 서점', '중고 장터'],
     [('지금\n주로 파는 것', ('골라 놓은 책, 모임', 'n'), ('모든 책, 내일 도착', 't')),
      ('지금\n주된 손님', ('걸어서 오는 이웃', 'n'), ('제목을 알고 찾는 사람', 'p')),
      ('앞으로\n넓히는 곳', ('달마다 보내는 꾸러미: 멀리 사는 사람에게', 'p'), ('추천과 독서 모임: 무엇을 읽을지 모르는 사람에게', 'n'))],
     '정할 것: 꾸러미를 달마다 백 상자로 시작할 것인가', '지어낸 예 · 가게와 내용은 실제가 아니다', hw=3.9)
p.save(os.path.join(HERE, 'demo.pptx'))
