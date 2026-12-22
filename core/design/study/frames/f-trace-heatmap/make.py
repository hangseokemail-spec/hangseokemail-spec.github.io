#!/usr/bin/env python3
"""트레이스 행사 정체성의 틀로 만든 석 장. 값이 곧 색이 되는 칸을 화면 끝까지 깐다"""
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


import json, os
K, G, MONO, SS = '#000000', '#DEDEDE', 'Noto Sans Mono CJK KR', 'Pretendard'
W, H = 1600, 900
d = Deck(W, H)
RAMP = [(0, '020101'), (12, '1E0006'), (25, '4C0003'), (40, '6B011F'), (52, '8C033B'), (66, 'B4044F'), (80, 'C80480'), (90, 'D8033C'), (100, 'F80203')]


def heat(v):
    """0~100 값을 검정, 자주, 분홍, 빨강으로. 빨강은 가장 큰 값 언저리에만 온다"""
    for (a, x), (b, y) in zip(RAMP, RAMP[1:]):
        if v <= b:
            t = max(0, (v - a) / (b - a)); return '#' + ''.join('%02X' % round(int(x[i:i + 2], 16) * (1 - t) + int(y[i:i + 2], 16) * t) for i in (0, 2, 4))
    return '#' + RAMP[-1][1]


def cell(x, y, w, h, v, t='', size=12, col='#FFFFFF'):
    o = d.shape(x, y, w + .6, h + .6, heat(v))
    if t:
        f = o.text_frame; f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0; f.vertical_anchor = V.MIDDLE; f.word_wrap = False
        p = f.paragraphs[0]; p.alignment = A.CENTER; r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.name = MONO; r.font.color.rgb = C(col)
        etree.SubElement(r._r.get_or_add_rPr(), qn('a:ea')).set('typeface', MONO)
    return o


def foot(words, l, m, r, dark=False):
    """맨 아래 띠. 작은 글 세 자리와, 제목을 칸으로 나눠 폭을 꽉 채운 검정 덩어리"""
    bg, fg = (K, G) if dark else (G, K)
    d.shape(0, 742, W, 158, bg)
    for x, t, a in ((20, l, 'l'), (400, m, 'l'), (980, r, 'r')):
        d.text(x, 750, 600, 26, t, 11.5, fg, font=MONO, al=a, v='m')
    n = sum(k for _, k in words); x = 20; u = (W - 40 - 4 * (len(words) - 1)) / n
    for t, k in words:
        d.text(x, 782, u * k, 98, t, 45, bg, bold=True, font='Pretendard Black', al='c', v='m', fill=fg, lh=1, sp=-1.5); x += u * k + 4


# 1 띠 둘: 시간마다 한 칸. 위는 개편 전, 아래는 개편 뒤
hr = [(5, 828, 1383), (6, 3104, 4024), (7, 8071, 9557), (8, 9519, 11192), (9, 6001, 7293), (10, 4553, 5785), (11, 4449, 5659), (12, 4760, 6036), (13, 4760, 6036), (14, 4966, 6287), (15, 5794, 7168), (16, 7036, 8551), (17, 9105, 10814), (18, 9519, 11317), (19, 6415, 7796), (20, 4553, 5910), (21, 3725, 5030), (22, 2794, 3898), (23, 1448, 2264)]
d.page(K); cw = W / len(hr)
for i, (h, a, b) in enumerate(hr):
    for j, v in enumerate((a, b)):
        cell(i * cw, 60 + j * 341, cw, 341, v / 11317 * 100, f'{v / 1000:.1f}', 21)
    d.text(i * cw, 14, cw, 32, f'{h}시', 14, G, font=MONO, al='c', v='m')
d.text(18, 74, 400, 26, '개편 전', 14, '#FFFFFF', font=MONO); d.text(18, 415, 400, 26, '개편 뒤', 14, '#FFFFFF', font=MONO)
foot([('아침 여덟 시와', 5), ('저녁 여섯 시에', 5), ('몰린다', 3)], '한빛시 버스 (지어낸 예)', '칸의 수는 그 시간에 탄 횟수, 천 번', '개편 뒤는 2027년 예상')

# 2 가로띠: 분기마다 한 띠. 수만 크게, 가운데
q = [('2025년 3분기', 47, '24.4'), ('4분기', 58, '32.8'), ('2026년 1분기', 72, '52.6'), ('2분기', 76, '79.3'), ('3분기', 80, '104.6')]
d.page(K); bh = 742 / 5
for i, (n, v, s) in enumerate(q):
    d.shape(0, i * bh, W, bh + .6, heat((v - 40) / 40 * 100), name=n)
    d.text(500, i * bh, 600, bh, str(v), 76, '#FFFFFF', font=MONO, al='c', v='m', lh=1.05, name='수')
    d.text(20, i * bh, 460, bh, n, 17, '#FFFFFF', font=MONO, v='m'); d.text(1100, i * bh, 480, bh, f'매출 {s}조 원', 17, '#FFFFFF', font=MONO, al='r', v='m')
foot([('100원 팔아', 4), ('80원', 2), ('남겼다', 3)], 'SK하이닉스 영업이익률, %', '자료: 회사 분기 실적 발표(잠정)', '띠의 색은 40에서 80 사이')

# 3 띠 셋: 낮의 순서를 길게, 밤의 되풀이를 짧게. 폭이 곧 시간
d.page(K); X0, seq = 0, list(range(1, 21))
val = lambda i: 8 + 92 * (i / 19) ** .9
for i, s in enumerate(seq):
    cell(i * 80, 60, 80, 341, val(i), f'{s:02d}', 21)
for x0 in (240, 640, 1160):
    for i in range(20): d.shape(x0 + i * 4, 401, 4.6, 341, heat(val(i)))
    d.text(x0 - 60, 706, 200, 28, '0.1초', 14, '#FFFFFF', font=MONO, al='c')
for x, w, t in ((0, 800, '낮. 쥐가 길을 지날 때 세포 스무 개가 켜진 순서'), ):
    d.text(18, 18, 1100, 28, t, 14, G, font=MONO, v='m')
d.text(980, 18, 600, 28, '전체 폭 2초', 14, G, font=MONO, al='r', v='m')
d.text(760, 415, 380, 28, '깊은 잠. 같은 순서', 14, G, font=MONO)
foot([('자는 동안', 4), ('스무 배 빨리', 5), ('되풀이한다', 4)], '자료: Lee·Wilson 2002, 쥐', '한 번 약 0.1초, 약 20배는 잰 값', '세포 수, 낮의 2초, 켜진 자리는 뜻만 나타냄')
d.save('demo.pptx')
