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

# ── 요소: 위에는 뿌리 이름과 괄호 줄, 그 아래 식구를 두 줄로 엇갈려 놓고, 화살표로 갈래를 내린다 ──
def family(s, th, groups, kinds, row1, row2, share, x0=1.85, x1=12.6):
    """groups: [(뿌리 이름, [(식구 이름, 종류 글자들, 내려가는 갈래 (이름, 곳) 또는 None)])]"""
    n = sum(len(g[1]) for g in groups); cw = (x1 - x0) / n          # 식구 한 칸의 너비
    # 범례: 작은 네모 + 이름. 오른쪽 위
    lx = x1
    for k in reversed(list(kinds)):
        nm, col = kinds[k]; lx -= 0.2 + 0.17 * len(nm) + 0.25
        box(s, lx, 1.4, 0.11, 0.11, fill=col, name='범례 점'); text(s, lx + 0.17, 1.32, 1.2, 0.26, nm, size=10, color=th['dim'], anchor='m')
    box(s, 0.72, 4.62, x1 - 0.72, 1.25, fill=th['band'], name='갈래 받침')
    text(s, 0.72, 3.0, 1.1, 0.6, row1, size=13, color=th['ink'], bold=True, anchor='m', name='윗줄 이름')
    text(s, 0.72, 5.0, 1.1, 0.6, row2, size=13, color=th['hi'], bold=True, anchor='m', name='아랫줄 이름')
    i = 0
    for gname, members in groups:
        gx0, gx1 = x0 + i * cw + 0.08, x0 + (i + len(members)) * cw - 0.08
        text(s, gx0, 1.95, gx1 - gx0, 0.34, gname, size=15, color=th['ink'], bold=True, align='c', name='뿌리 이름')
        rule(s, gx0, 2.36, gx1, 2.36, th['hi'], 2.25, name='괄호 줄')
        for j, (nm, ks, child) in enumerate(members):
            cx = x0 + (i + 0.5) * cw; y = 2.85 + (i % 2) * 0.62                # 한 칸 걸러 한 줄 내려 엇갈림
            box(s, cx - 0.36, y, 0.72, 0.3, fill=th['chip'], line=th['edge'], lw=0.75, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08, name='식구 표')
            text(s, cx - cw / 2, y + 0.34, cw, 0.26, nm, size=12, color=th['ink'], bold=True, align='c', name='식구 이름')
            kx = cx - (len(ks) * 0.15 - 0.04) / 2
            for q, k in enumerate(ks):
                box(s, kx + q * 0.15, y + 0.095, 0.11, 0.11, fill=kinds[k][1], name='종류 점')
            if child:
                rule(s, cx, y + 0.68, cx, 4.78, th['dim'], 1.5, arrow=True, name='내림 화살')
                text(s, cx - cw / 2 - 0.2, 4.9, cw + 0.4, 0.3, child[0], size=13, color=th['ink'], bold=True, align='c', name='갈래 이름')
                text(s, cx - cw / 2 - 0.2, 5.2, cw + 0.4, 0.26, child[1], size=11, color=th['dim'], align='c', name='갈래 곳')
            i += 1
    text(s, 0.72, 6.12, 2.2, 0.4, share[0], size=13, color=th['ink'], bold=True, anchor='m', name='함께 쓰는 것')
    rule(s, 5.2, 6.32, 2.95, 6.32, th['ink'], 1.5, arrow=True); rule(s, 10.35, 6.32, x1, 6.32, th['ink'], 1.5, arrow=True)
    text(s, 5.2, 6.12, 5.15, 0.4, share[1], size=14, color=th['ink'], align='c', anchor='m', name='함께 쓰는 것 풀이')

def head(s, th, t1, t2, sub, note):
    text(s, 0.72, 0.6, 12, 0.6, [[(t1 + ' ', {}), (t2, {'color': th['hi']})]], size=28, color=th['ink'], bold=True, name='제목')
    text(s, 0.72, 1.22, 12, 0.4, sub, size=16, color=th['dim'], name='한 줄 풀이')
    text(s, 0.72, 7.02, 11, 0.25, note, size=10, color=th['dim'])

DARK = dict(ink='#FFFFFF', hi='#A7D7E5', dim='#A9B9D6', band='#0E2A57', chip='#13294F', edge='#3C5C92')
LIGHT = dict(ink='#15202B', hi='#0B6E84', dim='#5B6876', band='#E6EEF2', chip='#FFFFFF', edge='#9FB0BF')
p = deck()

# 1장: 어두운 판. 줄기 노선 넷과 그 식구, 마을버스 갈래
s = slide(p, None, [(0, '#040B25'), (0.62, '#071A40'), (1, '#0A2C63')])
head(s, DARK, '줄기 넷이', '지선 열둘을 묶는다', '줄기마다 딸린 지선, 그리고 거기서 갈라져 나온 마을버스', '지어낸 예 · 노선 이름과 수는 실제가 아니다. 지선을 모두 적지는 않았다')
K = {'d': ('낮', '#D5DCEA'), 'n': ('밤', '#5B8DEF'), 'x': ('급행', '#7BE0A6')}
G = [('동서 줄기', [('101', 'd', None), ('102', 'dn', ('마을 1', '강변동'))]),
     ('남북 줄기', [('201', 'dx', None), ('202', 'd', ('마을 4', '언덕동')), ('203', 'dn', None), ('204', 'd', ('마을 5', '새터'))]),
     ('순환 줄기', [('301', 'dnx', ('마을 7', '산업 단지')), ('302', 'd', None), ('303', 'dn', ('마을 8', '신도시'))]),
     ('공항 줄기', [('401', 'dx', None), ('402', 'dnx', ('마을 9', '외곽')), ('403', 'x', None)])]
family(s, DARK, G, K, '지선', '마을버스', ('함께 쓰는 것', '차고지 둘과 충전소를 네 줄기가 나눠 쓴다'))

# 2장: 밝은 판. 다른 내용(부품 틀 셋과 제품, 지역판)
s = slide(p, '#F6F7F9')
head(s, LIGHT, '틀 셋에서', '제품 열과 지역판 다섯', '같은 틀을 쓰는 제품끼리 부품의 일곱 가운데 넷이 같다', '지어낸 예 · 회사와 제품은 실제가 아니다')
K = {'a': ('가정용', '#8A97A6'), 'b': ('업소용', '#0B6E84'), 'c': ('수출', '#E0A100')}
G = [('작은 틀', [('S1', 'a', None), ('S2', 'ac', ('S2 인도판', '낮은 전압')), ('S3', 'a', None)]),
     ('가운데 틀', [('M1', 'ab', ('M1 유럽판', '소음 규정')), ('M2', 'a', None), ('M3', 'abc', ('M3 북미판', '큰 용량')), ('M4', 'b', None)]),
     ('큰 틀', [('L1', 'b', ('L1 중동판', '더위 견딤')), ('L2', 'bc', None), ('L3', 'b', ('L3 한국판', '좁은 설치'))])]
family(s, LIGHT, G, K, '제품', '지역판', ('함께 쓰는 것', '모터와 제어판은 세 틀이 모두 같다'))
p.save(os.path.join(HERE, 'demo.pptx'))
