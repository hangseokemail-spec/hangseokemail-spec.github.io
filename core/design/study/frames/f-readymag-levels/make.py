#!/usr/bin/env python3
"""리디맥 넘김 글의 틀로 만든 석 장. 실행하면 같은 폴더에 demo.pptx가 나온다"""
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


Y, O, K = '#FDCA01', '#FD5800', '#000000'
W, H, M = 900, 1200, 18                      # 3:4. 가장자리 2%
d = Deck(W, H)
T = dict(lh=1.13, sp=-2, font='Pretendard Medium')


def tag(txt, y, col, w):                     # 이름표: 본문 상자 밑변에 붙는 띠
    d.text((W - w) / 2, y, w, 40, txt, 15, K, bold=True, al='c', v='m', fill=col, lh=1.1, name='이름표')


# 1 주황 바탕: 노란 제목, 검정 상자에 노란 본문, 아래에 두 끝이 있는 눈금 둘
d.page(O)
d.text(M, 14, 864, 430, '1년 전엔\n100원 팔아 47원,\n지금은 80원을\n남긴다', 66, Y, **T, name='제목')
d.text(M, 566, W - 2 * M, 316, ['SK하이닉스의 2026년 3분기 매출은 104조 6,155억 원,', '영업이익은 83조 3,338억 원이다. 매출이 한 해 전의', '네 배로 느는 동안 영업이익은 일곱 배가 됐다.', '순이익은 39조 7,756억 원으로 전 분기의 절반에 못 미친다.', '비즈워치는 투자자산 평가손실 22조 9,200억 원과', '외환 손실 11조 6,330억 원이 겹쳤다고 전했다.'], 26, Y, fill=K, pad=(17, 16), lh=1.36, sp=-.7, v='m', name='본문')
q = [('25년 3분기', 47), ('4분기', 58), ('26년 1분기', 72), ('2분기', 76), ('3분기', 80)]
d.text(M, 908, 500, 24, '영업이익률 0%', 14, K, bold=True); d.text(W - M - 500, 908, 500, 24, '100%', 14, K, bold=True, al='r')
d.line(M, 944, W - M, 944, K, 2, 'lr')
X0 = lambda v: M + (W - 2 * M) * v / 100
for n, v in q:
    r = 9 if v in (47, 80) else 5
    d.shape(X0(v) - r, 944 - r, 2 * r, 2 * r, K, kind='OVAL')
d.text(X0(47) - 90, 962, 180, 50, '47%\n지난해 3분기', 14, K, bold=True, al='c', lh=1.2)
d.text(X0(80) - 90, 962, 180, 50, '80%\n올해 3분기', 14, K, bold=True, al='c', lh=1.2)
d.text(M, 1058, 500, 24, '매출 0원', 14, K, bold=True); d.text(W - M - 500, 1058, 500, 24, '105조 원', 14, K, bold=True, al='r')
d.line(M, 1094, W - M, 1094, K, 2, 'lr')
R = lambda v: M + (W - 2 * M) * v / 105
for v in (24.4, 32.8, 52.6, 79.3, 104.6):
    r = 9 if v in (24.4, 104.6) else 5
    d.shape(min(R(v), W - M - 14) - r, 1094 - r, 2 * r, 2 * r, K, kind='OVAL')
d.text(R(24.4) - 90, 1112, 180, 24, '24.4조', 14, K, bold=True, al='c'); d.text(W - M - 180, 1112, 180, 24, '104.6조', 14, K, bold=True, al='r')
d.text(M, 1160, 860, 22, '자료: SK하이닉스 2026년 3분기 실적 발표(10월 28일, 잠정). 영업외손익은 비즈워치 10월 28일', 11.5, K)

# 2 노란 바탕: 주황 제목, 주황 상자와 검정 상자를 틈 없이 쌓고 이름표와 동그라미
d.page(Y)
d.text(M, 14, 864, 260, '낮에 켜진 세포가\n밤에 다시 켜진다', 66, O, **T, name='제목')
d.text(M, 500, W - 2 * M, 184, ['쥐가 어떤 자리를 지날 때 함께 켜진 해마 세포들은', '뒤이은 깊은 잠에서도 함께 켜졌다. 순서도 낮과 같았고', '속도는 약 20배 빨랐다. 한 번에 0.1초쯤 걸린다.'], 26, K, fill=O, pad=(17, 16), lh=1.36, sp=-.7, v='m', name='본문 1')
d.text(M, 684, W - 2 * M, 224, ['사람에게서는 느린 물결의 오르막에 방추파가, 방추파의', '골에 해마 잔물결이 겹치는 것까지 쟀다. 그 순간 기억이', '겉질로 옮겨 간다는 설명은 아직 가설이다. 논문을 쓴', '사람들도 그렇게 적었다.'], 26, O, fill=K, pad=(17, 16), lh=1.36, sp=-.7, v='m', name='본문 2')
tag('뇌전증 환자 12명의 뇌 안에서 잰 결과, 2015년', 908, O, 560)
cx, cy, r = W / 2, 1050, 98
d.shape(cx - r, cy - r, 2 * r, 2 * r, '#FFFFFF', O, 5, kind='OVAL', name='동그라미')
import math
w = lambda t: cy - 34 * math.sin(t * 2 * math.pi - .5)
d.poly([(cx - 88 + 176 * t / 80, w(t / 80)) for t in range(81)], line=K, lw=3.5, close=False, name='느린 물결')
d.poly([(cx - 62 + 66 * t / 120, w((26 + 66 * t / 120) / 176) - 0 - 20 * math.sin(math.pi * t / 120) * math.sin(t / 120 * 18 * math.pi)) for t in range(121)], line=O, lw=2.5, close=False, name='방추파')
d.text(M, 1160, 860, 22, '자료: Wilson·McNaughton 1994, Lee·Wilson 2002(쥐), Staresina 외 2015(사람). 물결은 모양만 그린 것', 11.5, K)

# 3 검정 바탕: 가운데 맞춘 굵은 한 문장, 이름표와 동그라미. 앞뒤 장의 속도를 끊는 자리
d.page(K)
d.text(M, 220, W - 2 * M, 600, ['정류장까지', '38미터 더 걷는 대신', '기다리는 시간은', '2.9분 줄어든다.', '차는 180대 그대로,', '노선만 24개에서', '20개로 바꾼다.'], 56, O, bold=True, al='c', lh=1.14, sp=-1.5, v='m', name='한 문장')
r = 98
d.shape(cx - r, 956 - r, 2 * r, 2 * r, '#FFFFFF', O, 5, kind='OVAL', name='동그라미')
for dy in (-34, 0, 34):
    d.line(cx - 66, 956 + dy, cx + 66, 956 + dy, K, 5)
for a, b in ((-40, -34), (22, 0), (-10, 34)):
    d.shape(cx + a - 12, 956 + b - 12, 24, 24, O, K, 4, kind='OVAL')
tag('한빛시 버스 노선 개편안 (지어낸 예)', 1062, O, 470)
d.text(M, 1160, 864, 22, '한 번 기다리는 평균 시간 8.2분에서 5.3분. 도시와 숫자 모두 지어낸 예', 11.5, O, al='c')
d.save('demo.pptx')
