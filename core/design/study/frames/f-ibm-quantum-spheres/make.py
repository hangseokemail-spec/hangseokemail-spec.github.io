#!/usr/bin/env python3
"""아이비엠 퀀텀 화면의 틀로 만든 석 장. 같은 구슬을 채운 만큼으로 값을 보인다"""
# 화소 좌표(100 = 1인치)로 편집되는 pptx를 짜는 작은 도구
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE as S, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN as A, MSO_ANCHOR as V, MSO_AUTO_SIZE
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP, XL_TICK_LABEL_POSITION as TL, XL_TICK_MARK as TM
from pptx.oxml.ns import qn
from lxml import etree
import copy
U = lambda v: Emu(int(round(v * 9144)))
C = lambda h: RGBColor.from_string(h.lstrip('#').upper())


class Deck:
    def __init__(s, w, h):
        s.p = Presentation(); s.p.slide_width, s.p.slide_height = U(w), U(h); s.w, s.h = w, h

    def page(s, bg):
        s.s = s.p.slides.add_slide(s.p.slide_layouts[6]); s.s.background.fill.solid(); s.s.background.fill.fore_color.rgb = C(bg); return s.s

    def shape(s, x, y, w, h, fill=None, line=None, lw=1, kind='RECTANGLE', rot=0, name=None):
        o = s.s.shapes.add_shape(getattr(S, kind), U(x), U(y), U(w), U(h)); o.shadow.inherit = False
        if fill: o.fill.solid(); o.fill.fore_color.rgb = C(fill)
        else: o.fill.background()
        if line: o.line.color.rgb = C(line); o.line.width = Pt(lw)
        else: o.line.fill.background()
        o.rotation = rot
        s.plain(o)
        if name: o.name = name
        return o

    def plain(s, o):                         # 테마가 얹는 그림자를 뺀다
        e = o._element.find(qn('p:style'))
        if e is not None: o._element.remove(e)

    def poly(s, pts, fill=None, line=None, lw=1, close=True, name=None):
        b = s.s.shapes.build_freeform(int(pts[0][0] * 100), int(pts[0][1] * 100), scale=91.44)
        b.add_line_segments([(int(x * 100), int(y * 100)) for x, y in pts[1:]], close=close); o = b.convert_to_shape(); o.shadow.inherit = False
        if fill: o.fill.solid(); o.fill.fore_color.rgb = C(fill)
        else: o.fill.background()
        if line: o.line.color.rgb = C(line); o.line.width = Pt(lw)
        else: o.line.fill.background()
        s.plain(o)
        if name: o.name = name
        return o

    def line(s, x1, y1, x2, y2, col, lw=1, heads='', dash=None):
        o = s.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, U(x1), U(y1), U(x2), U(y2)); o.line.color.rgb = C(col); o.line.width = Pt(lw)
        st = o._element.find(qn('p:style')); o._element.remove(st); ln = o.line._get_or_add_ln()
        if dash: etree.SubElement(ln, qn('a:prstDash')).set('val', dash)
        if 'l' in heads: etree.SubElement(ln, qn('a:headEnd')).set('type', 'triangle')
        if 'r' in heads: etree.SubElement(ln, qn('a:tailEnd')).set('type', 'triangle')
        return o

    def grad(s, o, stops, ang=90, path=None):
        """stops [(위치 %, 색, 불투명 %)]. path='circle'이면 둥근 번짐"""
        sp = o._element.spPr
        for t in ('a:solidFill', 'a:noFill', 'a:gradFill'):
            for e in sp.findall(qn(t)): sp.remove(e)
        g = etree.Element(qn('a:gradFill')); g.set('rotWithShape', '1'); l = etree.SubElement(g, qn('a:gsLst'))
        for p, c, *a in stops:
            e = etree.SubElement(etree.SubElement(l, qn('a:gs'), pos=str(int(p * 1000))), qn('a:srgbClr'), val=c.lstrip('#'))
            if a and a[0] < 100: etree.SubElement(e, qn('a:alpha'), val=str(int(a[0] * 1000)))
        if path: etree.SubElement(etree.SubElement(g, qn('a:path'), path=path), qn('a:fillToRect'), l='50000', t='50000', r='50000', b='50000')
        else: etree.SubElement(g, qn('a:lin'), ang=str(int(ang * 60000)), scaled='0')
        sp.find(qn('a:prstGeom') if sp.find(qn('a:prstGeom')) is not None else qn('a:custGeom')).addnext(g); return o

    def text(s, x, y, w, h, t, size, col, bold=False, font='Pretendard', al='l', v='t', lh=1.2, sp=0, rot=0, wrap=True, fill=None, pad=0, name=None):
        """t: 글 또는 줄 목록. 줄 안에서 색과 굵기를 바꾸려면 [(글, {col,bold,size,font})]"""
        o = s.s.shapes.add_textbox(U(x), U(y), U(w), U(h)); f = o.text_frame; f.word_wrap = wrap; f.auto_size = MSO_AUTO_SIZE.NONE; o.rotation = rot
        if fill: o.fill.solid(); o.fill.fore_color.rgb = C(fill)
        P = pad if isinstance(pad, (tuple, list)) else (pad, pad)
        f.margin_left = f.margin_right = U(P[0]); f.margin_top = f.margin_bottom = U(P[1]); f.vertical_anchor = {'t': V.TOP, 'm': V.MIDDLE, 'b': V.BOTTOM}[v]
        for i, ln in enumerate(t if isinstance(t, list) else t.split('\n')):
            p = f.paragraphs[0] if i == 0 else f.add_paragraph(); p.alignment = {'l': A.LEFT, 'c': A.CENTER, 'r': A.RIGHT}[al]
            runs = ln if isinstance(ln, list) else [(ln, {})]; p.line_spacing = Pt(max(r[1].get('size', size) for r in runs) * lh)
            for tx, k in runs:
                r = p.add_run(); r.text = tx; q = r.font; fn = k.get('font', font); q.size = Pt(k.get('size', size)); q.bold = k.get('bold', bold); q.name = fn; q.color.rgb = C(k.get('col', col))
                R = r._r.get_or_add_rPr(); R.set('lang', 'ko-KR'); n = k.get('sp', sp)
                if n: R.set('spc', str(int(n * 100)))
                etree.SubElement(R, qn('a:ea')).set('typeface', fn)
        if name: o.name = name
        return o

    def save(s, f): s.p.save(f)


import math, random
BG, PANEL, INK, BLUE, EMPTY, GR = '#EDEDEE', '#F5F6F4', '#2A2A2E', '#2F62E0', '#E4E4E9', '#8E8E95'
IRIS, AZURE, SKY, MIST, PINK = '#6449F5', '#3A77FF', '#7FACFB', '#C9EEFF', '#E6B4F2'
MONO, LT, SS = 'Noto Sans Mono CJK KR', 'Pretendard Light', 'Pretendard'
W, H = 1600, 900
d = Deck(W, H)


def panel(title, note_b, note, src, no):
    """그대로인 것: 옅은 판 하나, 왼쪽 위 가는 제목(낱말 하나만 파랑), 오른쪽 아래 설명, 네 귀퉁이의 작은 글"""
    d.page(BG); o = d.shape(28, 28, 1544, 844, PANEL, kind='ROUNDED_RECTANGLE', name='판'); o.adjustments[0] = .012
    d.text(76, 66, 900, 190, title, 47, INK, font=LT, lh=1.2, sp=-1.5, name='제목')
    d.text(1040, 66, 484, 30, no, 13, GR, bold=True, al='r')
    d.text(1000, 730, 524, 100, [[(note_b, {'bold': True, 'col': INK})]] + note, 17, '#77777E', al='r', lh=1.4, v='b', name='설명')
    d.text(76, 806, 900, 26, src, 13, GR, v='b')


def ball(cx, cy, dia, v, warm=False, ang=270):
    """v: 0~1. 구슬을 그 높이까지 색으로 채운다. 끝은 옅게 번지며 빈 회색이 된다"""
    o = d.shape(cx - dia / 2, cy - dia / 2, dia, dia, EMPTY, kind='OVAL', name=f'구슬 {round(v * 100)}%'); p = v * 100
    if warm: st = [(0, IRIS), (p * .55, '#A66BF0'), (max(p - 6, 1), PINK), (min(p + 3, 100), EMPTY), (100, EMPTY)]
    else: st = [(0, IRIS), (p * .45, AZURE), (max(p * .8, 1), SKY), (max(p - 3, 1.5), MIST), (min(p + 2, 100), EMPTY), (100, EMPTY)]
    d.grad(o, st, ang); return o


def tag(cx, cy, t, up=62, w=None, size=15):
    """회색 이름표와 핀. 핀 끝이 구슬 안에 박힌다"""
    w = w or 26 + sum(16 if ord(c) > 0x2000 else 9.6 for c in t) * size / 15
    d.line(cx, cy - up + 34, cx, cy, INK, 1.2); d.shape(cx - 4, cy - 4, 8, 8, INK, kind='OVAL')
    o = d.shape(cx - w / 2, cy - up, w, 36, '#9A99A3', kind='ROUNDED_RECTANGLE', name='이름표'); o.adjustments[0] = .12; d.grad(o, [(0, '#8F8E98', 88), (100, '#A7A3B4', 88)], 0)
    d.text(cx - w / 2, cy - up, w, 36, t, size, '#FFFFFF', font=MONO, al='c', v='m', wrap=False)


# 1 구슬 다섯. 채운 높이가 영업이익률
panel([[('100원 팔아', {})], [('80원', {'col': BLUE}), ('을 남겼다', {})]], 'SK하이닉스 영업이익률', ['구슬을 채운 높이가 그 분기의 비율이다.'], '자료: SK하이닉스 분기 실적 발표(잠정)', '실적')
for i, (n, v) in enumerate((('25년 3분기', .47), ('4분기', .58), ('26년 1분기', .72), ('2분기', .76), ('3분기', .80))):
    x = 204 + i * 298; ball(x, 500, 250, v)
    tag(x, 625 - 250 * v + 14, n, up=190 - (.8 - v) * 250 + 0, size=15)
    d.text(x - 125, 540, 250, 60, f'{round(v * 100)}%', 30, '#FFFFFF', font=LT, al='c', v='m')

# 2 점 하나가 논문 한 편. 오른쪽 두 구슬은 넓이가 효과 크기
panel([[('논문 ', {}), ('177편', {'col': BLUE}), ('을 모으면', {})], [('잠은 기억을 돕는다, 크지는 않게', {})]], '자고 났을 때 덜 잊는 정도', ['발표되지 않은 연구를 감안하면 효과는 0.28로 준다.', '구슬 넓이가 효과 크기(g)다.'], '자료: Berres·Erdfelder 2021 초록. 왼쪽 점의 색과 자리는 꾸밈', '잠과 기억')
for i in range(177):
    r, t = 18 * math.sqrt(i + .6), i * 2.39996
    x, y = 400 + r * math.cos(t), 525 + r * math.sin(t); a = math.degrees(math.atan2(y - 525, x - 400))
    ball(x, y, 25, .3 + .65 * (.5 + .5 * math.sin(t * .13 + r / 70)), warm=(r > 150 and -60 < a < 40), ang=(a + 180) % 360)
tag(400, 420, '점 하나가 논문 한 편')
for x, g, n in ((925, .44, '모두 합치면 0.44'), (1335, .28, '바로잡으면 0.28')):
    D_ = 390 * math.sqrt(g / .44); o = d.shape(x - D_ / 2, 480 - D_ / 2, D_, D_, AZURE, kind='OVAL', name=n); d.grad(o, [(0, IRIS), (38, AZURE), (72, SKY), (100, MIST)], 90)
    tag(x, 480 - D_ * .18, n, size=17, up=74)

# 3 노선 스물. 넓이는 하루 승객, 채운 높이는 얼마나 자주 오나
R = [('100', 6, 18728), ('200', 6, 18017), ('300', 6, 15409), ('400', 7, 11379), ('22', 9, 7586), ('21', 9, 6875), ('23', 10, 6164), ('24', 11, 5215), ('13', 15, 4860), ('12', 18, 4267), ('14', 19, 4149), ('15', 19, 3912), ('11', 18, 3674), ('18', 22, 3082), ('32', 15, 2726), ('31', 16, 2371), ('33', 17, 2252), ('16', 25, 2015), ('17', 25, 1778), ('19', 25, 1541)]
panel([[('네 노선이 승객의', {})], [('절반', {'col': BLUE}), ('을 나른다', {})]], '한빛시 버스 개편안 (지어낸 예)', ['구슬 넓이는 하루 승객, 채운 높이는 버스가 오는 횟수다.', '가득 차면 한 시간에 열 번.'], '자료: 지어낸 예. 개편 뒤 첫해(2027년) 예상', '버스 노선')
random.seed(4); P = [[800 + random.uniform(-300, 300), 480 + random.uniform(-120, 120), 200 * math.sqrt(p / 18728) / 2 + 7] for _, _, p in R]
for _ in range(1500):                        # 서로 밀어내며 가운데로 모은다
    for i, a in enumerate(P):
        a[0] += (830 - a[0]) * .004; a[1] += (505 - a[1]) * .012
        for b in P[i + 1:]:
            dx, dy = b[0] - a[0], b[1] - a[1]; q = math.hypot(dx, dy) or 1; o = a[2] + b[2] - q
            if o > 0: a[0] -= dx / q * o / 2; a[1] -= dy / q * o / 2; b[0] += dx / q * o / 2; b[1] += dy / q * o / 2
for (n, m, p), (x, y, r) in zip(R, P):
    ball(x, y, 2 * (r - 7), 6 / m, warm=m > 14)
for (n, m, p), (x, y, r) in list(zip(R, P))[:4]: tag(x, y, f'{n}번 {m}분마다', size=15, up=58)
d.save('demo.pptx')
