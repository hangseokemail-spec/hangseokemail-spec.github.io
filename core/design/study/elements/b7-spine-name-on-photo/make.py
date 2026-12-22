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

# ── 요소: 쪽 가득한 사진 위 왼쪽에 비치는 색 판, 그 왼쪽 끝 등에 세워 쓴 이름, 오른쪽 아래 흰 숫자 칸 ──
# 사진은 원본 것을 쓰지 않는다. 아래 stand_in()이 무늬 그림을 그려 진짜 '그림' 개체로 넣는다(파워포인트에서 '그림 바꾸기'로 갈아 끼운다).
from PIL import Image, ImageDraw, ImageFilter
import random

def stand_in(path, hue, seed):
    random.seed(seed); im = Image.new('RGB', (1280, 720), hue[0]); d = ImageDraw.Draw(im)
    for i in range(26):                                   # 비스듬한 빛줄기와 둥근 덩어리
        x = random.randint(300, 1400); y = random.randint(-100, 700); r = random.randint(60, 260)
        d.ellipse([x - r, y - r, x + r, y + r], fill=random.choice(hue))
    for i in range(14):
        x = random.randint(200, 1300); d.polygon([(x, 0), (x + 40, 0), (x - 260, 720), (x - 300, 720)], fill=random.choice(hue[1:]))
    im = im.filter(ImageFilter.GaussianBlur(22)); im.save(path, quality=72)

def page(p, n, spine, hue, pic, head, points, facts, src):
    """hue: (등 색, 판 색). points: [[(글, 굵게?)…]…]. facts: [(이름, 숫자, 단위, 풀이)]"""
    s = slide(p, '#101418')
    s.shapes.add_picture(pic, 0, 0, Inches(W), Inches(H)).name = '사진(바꿔 끼우기)'
    box(s, 0, 0, 1.5, H, fill=hue[0], alpha=92, name='등')
    box(s, 1.5, 0, 3.7, H, fill=hue[1], alpha=86, name='비치는 판')
    tb = text(s, -2.55, 3.35, 6.6, 0.8, spine, size=40, color='#FFFFFF', bold=True, anchor='m', name='세워 쓴 이름')
    tb.rotation = 270                                     # 아래에서 위로 읽힌다
    text(s, 1.72, 0.48, 3.25, 1.5, head, size=20, color='#FFFFFF', bold=True, line=1.2, name='머리말')
    paras = [[('▪  ', {})] + [(t, {'bold': b}) for t, b in pt] for pt in points]
    text(s, 1.72, 2.1, 3.25, 3.6, paras, size=15, color='#FFFFFF', line=1.25, after=10, name='세 가지')
    fw = (W - 5.75 - 0.55 - 0.1 * (len(facts) - 1)) / len(facts)
    for i, (k, v, u, d) in enumerate(facts):
        x = 5.75 + i * (fw + 0.1)
        box(s, x, 5.2, fw, 1.35, fill='#FFFFFF', name='숫자 칸')
        text(s, x + 0.18, 5.3, fw - 0.3, 0.3, k, size=14, color='#15171A', name='이름')
        text(s, x + 0.18, 5.58, fw - 0.3, 0.6, [[(v, {}), (u, {'size': 18})]], size=34, color=hue[1], name='숫자')
        text(s, x + 0.18, 6.18, fw - 0.3, 0.28, d, size=11, color='#15171A', name='풀이')
    text(s, 1.72, 6.45, 3.25, 0.7, src, size=9, color='#FFFFFF', name='출처')
    text(s, 0.25, 7.1, 1.2, 0.22, str(n), size=9, color='#FFFFFF', bold=True)
    text(s, 9.6, 0.3, 3.2, 0.3, '사진 자리 · 우리가 그린 무늬', size=10, color='#FFFFFF', align='r', name='사진 알림')

p = deck()
a = os.path.join(HERE, 'stand-in-1.jpg'); b = os.path.join(HERE, 'stand-in-2.jpg')
stand_in(a, ['#2A1338', '#7A3E9D', '#C9A3E0', '#4A2466', '#E9D8F4'], 3)
stand_in(b, ['#062C33', '#1E7C86', '#9AD6D2', '#0F4C5C', '#E3F3F0'], 8)
SRC = '출처: SK하이닉스 뉴스룸 2026-10-28 「2026년 3분기 경영실적 발표」. 발표 때의 잠정 값'
page(p, 6, '3분기 실적', ('#3A1650', '#5B2A86'), a, '매출이\n100조 원을 넘었다',
     [[('매출 ', 0), ('104조 6,155억 원', 1), (', 전분기보다 32% 늘었다', 0)],
      [('영업이익 ', 0), ('83조 3,338억 원', 1), (', 전분기보다 38% 늘었다', 0)],
      [('순이익은 39조 7,756억 원으로 ', 0), ('전분기보다 58% 줄었다', 1)]],
     [('매출', '104.6', '조 원', '전분기 79.3조 원'), ('영업이익', '83.3', '조 원', '전분기 60.5조 원'), ('영업이익률', '80', '%', '전분기 76%')], SRC)
page(p, 7, '재무 구조', ('#083840', '#0F5D6B'), b, '순현금이\n98.7조 원으로 늘었다',
     [[('현금성 자산 ', 0), ('114.5조 원', 1), (', 전분기 말보다 26.5조 원 늘었다', 0)],
      [('차입금은 2.8조 원 줄어 ', 0), ('15.8조 원', 1)],
      [('둘의 차이인 순현금은 ', 0), ('98.7조 원', 1)]],
     [('현금성 자산', '114.5', '조 원', '3분기 말'), ('차입금', '15.8', '조 원', '3분기 말')], SRC)
p.save(os.path.join(HERE, 'demo.pptx'))
