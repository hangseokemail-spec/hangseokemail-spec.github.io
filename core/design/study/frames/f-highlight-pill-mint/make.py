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

# ── 틀: 옅은 민트 바탕, 제목의 한 구절에 노란 알약, 띄어 쓴 꼬리표, 둥근 판 ───────────
MINT, PANEL, NAVY, TEAL, DEEP, YEL, WHITE = '#EEF9F9', '#D0EDED', '#0F3548', '#74D2D1', '#0B8585', '#FFDB4A', '#FFFFFF'
RR = MSO_SHAPE.ROUNDED_RECTANGLE

def pill(s, x, y, w, h, t, fill=YEL, color=NAVY, size=12, bold=True, sp=None, name=None, line=None):
    b = box(s, x, y, w, h, fill=fill, shape=RR, radius=h / 2, name=name, line=line)
    tf = b.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE; pp = tf.paragraphs[0]; pp.alignment = PP_ALIGN.CENTER
    r = pp.add_run(); r.text = t; _font(r, SANS, size, color, bold, sp)
    return b

def crumb(s, tag, label, dark=False):
    """오른쪽 위: 띄어 쓴 꼬리표 ─ 지금 대목"""
    pill(s, 9.75, 0.2, 1.1, 0.26, tag, size=9, sp=2.5, name='꼬리표')       # 어두운 장도 오른쪽 끝은 밝아서 남색 글자 그대로
    rule(s, 10.95, 0.33, 11.3, 0.33, NAVY, 0.75)
    text(s, 11.4, 0.2, 1.8, 0.26, label, size=10, color=NAVY, anchor='m', name='지금 대목')

def foot(s, n, dark=False):
    text(s, 0.5, 7.08, 6, 0.22, [[(str(n), {'bold': True}), ('    지어낸 예 · 도시와 숫자는 실제가 아니다', {})]], size=9, color=WHITE if dark else NAVY, name='쪽 번호')

def title_c(s, a, hl, b, y=0.62, hw=4.6):
    """가운데 석 줄 제목. 가운데 줄만 노란 알약"""
    text(s, 0, y, W, 0.55, a, size=27, color=NAVY, align='c', name='제목 앞줄')
    pill(s, (W - hw) / 2, y + 0.58, hw, 0.6, hl, size=27, bold=False, name='제목 알약')
    text(s, 0, y + 1.22, W, 0.55, b, size=27, color=NAVY, align='c', name='제목 뒷줄')

def title_l(s, a, hl, sub, x=0.9, y=0.72, aw=3.5, hw=4.0):
    text(s, x, y, aw - 0.15, 0.6, a, size=27, color=NAVY, anchor='m', align='r', name='제목 앞말')
    pill(s, x + aw, y, hw, 0.6, hl, size=27, bold=False, name='제목 알약')
    text(s, x, y + 0.72, 11, 0.4, sub, size=16, color=NAVY, name='한 줄 풀이')

p = deck()

# 1장: 가운데 제목, 꼬리 달린 판 넷과 아래 할 일 알약
s = slide(p, MINT); crumb(s, '넓 히 기', '권역마다 다르게'); foot(s, 12)
title_c(s, '권역마다', '다른 처방', '네 가지')
cols = [('도심', '노선이 많이\n겹치는 곳', '46', TEAL, NAVY, '겹친 노선 줄이기'), ('신도시', '타는 사람이\n느는 곳', '31', YEL, NAVY, '줄기 노선 늘리기'),
        ('외곽', '빈 차가\n많은 곳', '9', NAVY, WHITE, '부르면 오는 버스'), ('산업 단지', '출퇴근 때만\n붐비는 곳', '14', DEEP, WHITE, '시간 맞춘 급행')]
for i, (tab, d, n, f, c, act) in enumerate(cols):
    x = 0.75 + i * 3.02
    box(s, x, 3.3, 2.72, 2.0, fill=f, shape=RR, radius=0.24, name='판 ' + tab)
    pill(s, x + 0.66, 3.08, 1.4, 0.44, tab, fill=WHITE, size=12, line=NAVY, name='꼬리 ' + tab)
    text(s, x, 3.62, 2.72, 0.6, d, size=13, color=c, bold=True, align='c')
    text(s, x, 4.3, 2.72, 0.55, [[(n, {}), ('%', {'size': 18})]], size=30, color=c, bold=True, align='c')
    text(s, x, 4.86, 2.72, 0.3, '하루 이용 가운데', size=11, color=c, align='c')
    ch = box(s, x + 1.2, 5.5, 0.32, 0.24, fill=f, shape=MSO_SHAPE.CHEVRON, name='아래로'); ch.rotation = 90
    pill(s, x + 0.1, 5.92, 2.52, 0.42, act, fill=f, color=c, size=13, bold=False, name='할 일 ' + tab)

# 2장: 왼쪽 제목, 번호 붙은 남색 판 둘과 목표 띠
s = slide(p, WHITE); crumb(s, '넓 히 기', '갈아타기'); foot(s, 13)
title_l(s, '갈아타기를', '한 정류장에서', '줄기와 지선이 같은 승강장에 선다', aw=2.75, hw=3.9)
for i, (h, sub, items) in enumerate([('같은 승강장', '걷는 길 0m', ['지붕', '도착 알림', '낮은 턱']), ('맞춘 시간표', '기다림 4분 안', ['줄기 5분', '지선 10분', '막차 연결'])]):
    x = 1.35 + i * 5.3
    box(s, x, 2.55, 4.95, 2.6, fill=NAVY, shape=RR, radius=0.24, name='남색 판')
    b = pill(s, x - 0.28, 2.3, 0.62, 0.62, str(i + 1), fill=TEAL, size=22, bold=False, name='번호')
    text(s, x, 2.8, 4.95, 0.36, h, size=17, color=WHITE, bold=True, align='c')
    text(s, x, 3.17, 4.95, 0.3, sub, size=13, color=WHITE, align='c')
    for j, it in enumerate(items):
        cx = x + 0.55 + j * 1.45
        box(s, cx + 0.2, 3.72, 0.56, 0.56, fill=TEAL, shape=MSO_SHAPE.OVAL, name='점')
        text(s, cx - 0.2, 4.4, 1.36, 0.3, it, size=12, color=WHITE, bold=True, align='c')
box(s, 1.35, 5.62, 10.25, 1.2, shape=RR, radius=0.3, stops=[(0, '#FFF6D0'), (0.45, '#BFE6DC'), (1, '#5FB5B8')], angle=0, name='목표 띠')
pill(s, 1.75, 5.47, 0.95, 0.32, '목표', size=12, bold=False, name='목표 꼬리')
rule(s, 1.9, 6.42, 11.1, 6.42, NAVY, 0.75, arrow=True)
for (yr, v, x, big) in [('지금', '11.5분', 2.3, 0), ('1년 뒤', '9분', 6.2, 0), ('3년 뒤', '7분', 10.0, 1)]:
    box(s, x - 0.06 - big * 0.04, 6.36 - big * 0.04, 0.12 + big * 0.08, 0.12 + big * 0.08, fill=YEL, shape=MSO_SHAPE.OVAL)
    text(s, x - 0.8, 5.96, 1.6, 0.3, [[(yr + '  ', {'size': 11, 'bold': False}), (v, {})]], size=15, color=NAVY, bold=True, align='c')

# 3장: 어두운 장. 같은 뼈대에 색만 뒤집힘. 왼쪽 흰 판, 오른쪽 노란 목표 칸
s = slide(p, None, [(0, '#0F3548'), (0.55, '#2F7F8A'), (0.82, '#74D2D1'), (1, '#FFF1B8')], angle=0); crumb(s, '맺 음', '목표', dark=True); foot(s, 14, dark=True)
text(s, 0.9, 0.62, 5.2, 0.6, '세 해 뒤의', size=27, color=WHITE, anchor='m', align='r', name='제목 앞말')
pill(s, 6.25, 0.62, 2.6, 0.6, '약속 넷', size=27, bold=False, name='제목 알약')
box(s, 0.75, 1.85, 6.0, 4.75, fill=WHITE, shape=RR, radius=0.2, name='흰 판')
for i, (tag, d) in enumerate([('묶 기', '겹치는 구간 27곳을 줄기 노선 넷으로 묶는다'), ('잇 기', '갈아타는 곳 열두 곳을 한 승강장으로 만든다'), ('지 키 기', '집 앞 정류장은 한 곳도 없애지 않는다')]):
    y = 2.25 + i * 1.45
    pill(s, 1.1, y, 1.15, 0.3, tag, size=10, sp=2, name='꼬리표')
    rule(s, 2.4, y + 0.15, 6.35, y + 0.15, NAVY, 0.75)
    text(s, 1.1, y + 0.45, 5.3, 0.7, d, size=15, color=NAVY)
ch = box(s, 7.05, 3.75, 0.55, 0.95, fill=WHITE, shape=MSO_SHAPE.CHEVRON, name='그래서')
for i, (k, v, note) in enumerate([('기다리는 시간', '7분', '지금 11.5분'), ('한 번에 가는 사람', '64%', '지금 62%'), ('빈 버스', '12%', '지금 19%'), ('더 드는 요금', '0원', '갈아타도 그대로')]):
    y = 1.95 + i * 1.2
    box(s, 8.0, y, 4.3, 0.98, fill='#FFE27A', name='목표 칸')
    pill(s, 9.2, y - 0.13, 1.9, 0.26, k, fill=NAVY, color=WHITE, size=10, name='목표 이름')
    text(s, 8.0, y + 0.16, 4.3, 0.5, v, size=24, color=NAVY, bold=True, align='c')
    text(s, 8.0, y + 0.66, 4.3, 0.25, note, size=10, color=NAVY, align='c')

p.save(os.path.join(HERE, 'demo.pptx'))
