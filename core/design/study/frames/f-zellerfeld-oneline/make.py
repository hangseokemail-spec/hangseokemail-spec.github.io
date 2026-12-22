#!/usr/bin/env python3
"""젤러펠트 정체성의 틀로 만든 석 장. 검정, 주황, 한 줄로 이은 윤곽선"""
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


import math
K, D1, OR, OR2, WH, DIM = '#000000', '#1D1C1D', '#FF4D2D', '#EE2C0A', '#FDFDFD', '#8C8C8A'
MONO, BLK = 'Noto Sans Mono CJK KR', 'Pretendard Black'
W, H = 1600, 900
d = Deck(W, H)


def smooth(p, n=10, close=False):
    """점들을 부드러운 한 선으로 잇는다(캣멀롬)"""
    q = [p[-1]] + p + p[:2] if close else [p[0]] + p + [p[-1]]; out = []
    for a, b, c, e in zip(q, q[1:], q[2:], q[3:]):
        for i in range(n):
            t = i / n; out.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - e[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + e[k]) * t ** 3) for k in (0, 1)))
    return out + ([] if close else [p[-1]])


def foot(col, *t):                           # 아래 끝의 고정폭 글 세 자리
    for (x, w, a), s in zip(((60, 620, 'l'), (560, 480, 'c'), (900, 640, 'r')), t):
        d.text(x, 846, w, 28, s, 13, col, font=MONO, al=a, v='m')


# 1 상자 이름표 셋: 같은 틀에 선 그림과 세 칸짜리 정보만 바꿔 끼운다
d.page(D1)
rows = [('느린 물결', '빠르기', '0.75Hz 안팎\n1초에 한 번이\n안 된다', '맞물림', '오르막에\n방추파가 실린다'),
        ('방추파', '빠르기', '11~15Hz\n한 번에\n0.5~2초', '맞물림', '골에\n잔물결이 실린다'),
        ('잔물결', '빠르기', '사람 80~100Hz\n쥐 약 200Hz', '뜻', '기억이 옮겨 가는\n순간이라는 가설')]
for i, (n, k1, v1, k2, v2) in enumerate(rows):
    y = 66 + i * 270
    d.text(60, y - 50, 900, 44, ['깊은 잠의 물결 셋은 차례로 맞물린다', '', ''][i], 23, WH, bold=True, v='m')
    d.text(900, y - 50, 640, 44, f'{i + 1}/3', 23, '#4A474A', font=BLK, al='r', v='m')
    o = d.shape(56, y, 1488, 212, OR, kind='ROUNDED_RECTANGLE', name='이름표'); o.adjustments[0] = .045; d.grad(o, [(0, OR2), (100, '#FF5A32')], 12)
    d.text(76, y + 8, 520, 64, n, 36, D1, font=BLK, sp=-1.5, v='m')
    for x, k, v in ((760, k1, v1), (1150, k2, v2)):
        d.text(x, y + 16, 90, 26, k, 11, D1, font=MONO, v='t'); d.text(x + 92, y + 10, 300, 110, v, 19, D1, font=MONO, lh=1.3)
    for x, yy in ((76, y + 92), (680, y + 92), (76, y + 196), (680, y + 196)): d.shape(x - 2, yy - 2, 4, 4, D1, kind='OVAL')
    for off in range(4):                     # 겹선 넷이 신발 윤곽선 자리를 맡는다
        A0, c = 44 - off * 9, [1.5, 7, 16][i]
        def f(t):
            env = 1 if i == 0 else math.exp(-((t - .5) / (.23 if i == 1 else .16)) ** 2)
            return y + 144 - A0 * env * math.sin(2 * math.pi * c * t + off * .16)
        d.poly([(80 + 596 * t / 420, f(t / 420)) for t in range(421)], line=D1, lw=1.3, close=False, name='겹선')
foot(DIM, '자료: Staresina 외 2015, Purcell 외 2017', '물결 모양은 뜻만 그린 것', '사람 자료는 뇌전증 환자 12명')

# 2 검정 바탕: 주황 큰 제목 아래 흰 선 스무 개를 겹친다
d.page(K)
d.text(40, 26, 1520, 300, '차는 180대 그대로,\n길만 스물로 줄인다', 104, OR, font=BLK, al='c', lh=1.02, sp=-5, name='제목')
ROUTES = [[(480, 150), (440, 270), (500, 370), (455, 430), (500, 480), (530, 570), (480, 620), (520, 760)], [(90, 470), (240, 450), (350, 470), (380, 430), (455, 430), (500, 480), (540, 440), (640, 430), (720, 420), (820, 460), (900, 420)], [(300, 560), (420, 500), (500, 480), (540, 440), (620, 360), (700, 300)], [(520, 760), (620, 680), (700, 630), (850, 600), (930, 640)], [(150, 330), (280, 350), (410, 380), (455, 430)], [(200, 250), (340, 290), (440, 270), (560, 290), (620, 360)], [(760, 260), (700, 300), (620, 360)], [(380, 850), (450, 790), (430, 680), (480, 620), (530, 570), (540, 440)], [(880, 520), (740, 540), (610, 560), (560, 510), (540, 440)], [(200, 760), (230, 620), (180, 560), (240, 450)], [(590, 850), (660, 770), (560, 690)], [(620, 110), (560, 200), (560, 290), (620, 360)], [(470, 900), (450, 790), (520, 760), (560, 690)], [(300, 120), (390, 180), (340, 290), (410, 380), (455, 430), (500, 480)], [(830, 220), (790, 330), (720, 420), (660, 480), (500, 480)], [(300, 800), (380, 640), (470, 540), (500, 480)], [(780, 800), (660, 770), (620, 680), (530, 570), (500, 480)], [(780, 100), (700, 160), (620, 110), (560, 200), (480, 150)], [(950, 740), (930, 640), (850, 600), (740, 540)], [(230, 620), (180, 560), (240, 450), (350, 470), (300, 560)]]
OLD = [[(480, 150), (390, 180), (440, 270), (500, 370), (455, 430), (420, 500), (500, 480), (470, 540), (530, 570), (480, 620), (430, 680), (520, 760)], [(90, 470), (180, 560), (240, 450), (350, 470), (380, 430), (455, 430), (500, 480), (560, 510), (610, 560), (660, 480), (720, 420), (820, 460), (900, 420)], [(300, 560), (350, 470), (380, 430), (410, 380), (455, 430), (500, 480), (540, 440), (640, 430), (620, 360), (560, 290), (700, 300)], [(520, 760), (560, 690), (620, 680), (660, 770), (700, 630), (740, 540), (850, 600), (880, 520), (930, 640)], [(150, 330), (280, 350), (410, 380), (455, 430)], [(200, 250), (340, 290), (440, 270), (560, 290), (620, 360)], [(760, 260), (700, 300), (620, 360)], [(380, 850), (450, 790), (430, 680), (480, 620), (530, 570), (540, 440)], [(880, 520), (740, 540), (610, 560), (560, 510), (540, 440)], [(200, 760), (230, 620), (180, 560), (240, 450)], [(590, 850), (660, 770), (560, 690)], [(620, 110), (560, 200), (560, 290), (620, 360)], [(470, 900), (450, 790), (520, 760), (560, 690)], [(300, 120), (200, 250), (340, 290), (410, 380), (500, 370), (455, 430), (500, 480)], [(830, 220), (760, 260), (790, 330), (720, 420), (660, 480), (640, 430), (620, 360), (540, 440), (500, 480)], [(300, 800), (200, 760), (230, 620), (300, 560), (380, 640), (430, 680), (480, 620), (470, 540), (500, 480)], [(780, 800), (950, 740), (930, 640), (850, 600), (700, 630), (620, 680), (530, 570), (500, 480)], [(780, 100), (700, 160), (620, 110), (560, 200), (480, 150)], [(950, 740), (930, 640), (850, 600), (740, 540)], [(230, 620), (180, 560), (240, 450), (350, 470), (300, 560)], [(480, 150), (440, 270), (500, 370), (455, 430), (500, 480)], [(240, 450), (350, 470), (455, 430), (500, 480), (540, 440), (640, 430), (720, 420)], [(300, 560), (420, 500), (500, 480), (540, 440), (620, 360)], [(520, 760), (560, 690), (620, 680), (700, 630)]]
for r in OLD:                                # 개편 전 24개는 어두운 줄로 뒤에 깐다
    d.poly(smooth([(150 + x * 1.3 - 5, 268 + y * .6 - 5) for x, y in r]), line='#A33A26', lw=1.1, close=False, name='옛 노선')
for j, r in enumerate(ROUTES):
    k = (j % 5 - 2) * 2.4                    # 같은 길을 지나는 선이 겹쳐 뭉치지 않게 조금씩 비킨다
    d.poly(smooth([(150 + x * 1.3 + k, 268 + y * .6 + k) for x, y in r]), line=WH, lw=1.5, close=False, name='노선')
foot(OR, '노선 24개에서 20개로', '한빛시 버스 개편안 (지어낸 예)', '붉은 선이 지금, 흰 선이 개편 뒤. 가로로 늘린 약도')

# 3 주황 바탕: 검정 큰 제목, 한 점에서 커지는 윤곽선
d.page(OR)
d.text(40, 26, 1520, 300, '매출은 네 배,\n영업이익은 일곱 배', 104, K, font=BLK, al='c', lh=1.02, sp=-5, name='제목')
q = [('2025년 3분기', 24.45, 11.38), ('4분기', 32.83, 19.17), ('2026년 1분기', 52.58, 37.61), ('2분기', 79.32, 60.54), ('3분기', 104.62, 83.33)]
by, mx = 826, 470
for cx, idx, name in ((480, 1, '매출'), (1120, 2, '영업이익')):
    for t in q:
        D_ = mx * math.sqrt(t[idx] / 104.62); r = D_ / 2
        for g in (0, 5):                     # 두 줄로 겹쳐 그린다
            rr = r - g; d.poly([(cx + rr * math.cos(a / 60 * math.pi), by - r + rr * math.sin(a / 60 * math.pi)) for a in range(120)], line=K, lw=1.4 if t[0] != '3분기' else 2, name=t[0])
    a, b = q[0][idx], q[-1][idx]
    d.text(cx - 150, by - mx * math.sqrt(a / 104.62) / 2 - 24, 300, 48, f'{a:.1f}조', 19, K, bold=True, al='c', v='m')
    top = by - mx * math.sqrt(b / 104.62)
    d.text(cx - 150, top + 22, 300, 36, f'{name} {b:.1f}조', 17, K, bold=True, al='c', v='m')
foot(K, 'SK하이닉스 분기 실적(잠정)', '원의 넓이가 금액', '2025년 3분기 ~ 2026년 3분기')
d.save('demo.pptx')
