#!/usr/bin/env python3
"""아워 월드 인 데이터 「올해의 차트」 넘김 글의 틀로 만든 석 장. 실행하면 demo.pptx가 나온다. 차트는 모두 고칠 수 있는 진짜 차트다"""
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


BG, NAVY, INK, SUB, LINE = '#F9F8F4', '#1D3D63', '#2B2B2B', '#5B5B5B', '#D6D5D2'
RED, TAUPE, TEAL, ROSE, BLUE, TAN = '#A14641', '#A38E89', '#00857E', '#C96277', '#6680AD', '#C8A36F'
SF, SS = 'Noto Serif CJK KR', 'Pretendard'
W, H, L, R = 900, 1200, 82, 818
d = Deck(W, H)


def frame(n, title, sub, src, badge, nxt=None):
    """장마다 그대로인 것: 위 띠(순번, 묶음 이름, 다음 장), 가는 줄, 제목과 딱지, 맨 아래 출처"""
    d.page(BG)
    d.text(50, 24, 120, 96, [[('#', {'size': 40, 'bold': False}), (str(n), {'size': 58, 'bold': True})]], 58, NAVY, font=SF, lh=1.1, v='m', name='순번')
    d.text(172, 38, 420, 26, '2026년 12월 모음', 13.5, '#6B7A90', bold=True, sp=1, v='m')
    d.text(172, 64, 480, 44, '그림 하나로 보는 이야기', 21, NAVY, bold=True, font=SF, v='m')
    if nxt:
        d.text(600, 52, 218, 40, f'{nxt}번으로 넘기기', 13.5, '#6B7A90', bold=True, al='r', v='m', sp=.5)
        d.line(828, 72, 856, 72, '#6B7A90', 2, 'r')
    d.line(0, 140, W, 140, LINE, 1)
    d.text(L, 170, 600, 112, title, 29, INK, bold=True, font=SF, lh=1.34, name='제목')
    d.text(724, 184, 94, 50, badge, 13, '#FFFFFF', bold=True, al='c', v='m', fill='#0A2247', lh=1.15); d.shape(724, 234, 94, 4, '#C0392B')
    d.text(L, 288, 736, 60, sub, 17, SUB, lh=1.4)
    d.text(L, 1132, 736, 44, src, 13, '#7A7A7A', lh=1.4, name='출처')


def dress(ch, size=15, grid=True, fmt='General', vmax=None, vmin=0, unit=None, val=True):
    ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(size); ch.font.name = SS; ch.font.color.rgb = C(SUB)
    v, c = ch.value_axis, ch.category_axis
    v.minimum_scale = vmin; v.has_major_gridlines = grid; v.format.line.fill.background(); v.major_tick_mark = TM.NONE; v.tick_labels.number_format = fmt; v.tick_labels.number_format_is_linked = False
    if vmax: v.maximum_scale = vmax
    if unit: v.major_unit = unit
    if grid: v.major_gridlines.format.line.color.rgb = C('#D9D8D5'); v.major_gridlines.format.line.width = Pt(.75); etree.SubElement(v.major_gridlines.format.line._get_or_add_ln(), qn('a:prstDash')).set('val', 'dash')
    v.visible = val; c.major_tick_mark = TM.NONE; c.format.line.color.rgb = C('#8A8A8A')


def fill(o, c): o.format.fill.solid(); o.format.fill.fore_color.rgb = C(c)


# 3번. 쌓은 넓이 차트. 색 글자가 범례를 대신한다
frame(3, [[('영업이익', {'col': RED}), ('이 매출의', {})], '10분의 8을 차지했다'], 'SK하이닉스 분기 매출을 영업이익과 나머지로 나눈 것. 단위는 조 원이다.',
      ['자료: SK하이닉스 분기 실적 발표(2025년 10월 ~ 2026년 10월, 잠정)', '나머지는 매출에서 영업이익을 뺀 값'], '회사\n발표', 2)
rev, op = [24.45, 32.83, 52.58, 79.32, 104.62], [11.38, 19.17, 37.61, 60.54, 83.33]
cd = CategoryChartData(); cd.categories = ['25년 3분기', '4분기', '26년 1분기', '2분기', '3분기']
cd.add_series('나머지', [round(a - b, 2) for a, b in zip(rev, op)]); cd.add_series('영업이익', op)
ch = d.s.shapes.add_chart(X.AREA_STACKED, U(66), U(350), U(770), U(770), cd).chart
dress(ch, fmt='0"조"', vmax=110, unit=20)
for s, c in zip(ch.plots[0].series, (TAUPE, RED)): fill(s, c)
d.text(560, 640, 220, 40, '영업이익 83.3조', 17, '#FFFFFF', bold=True, al='r'); d.text(560, 976, 220, 40, '나머지 21.3조', 17, '#FFFFFF', bold=True, al='r')
d.text(150, 734, 210, 64, '한 해 전 영업이익\n11.4조', 16, RED, bold=True, lh=1.35)

# 2번. 누운 막대로 범위. 글은 막대 왼쪽에 오른쪽 맞춤
frame(2, '밤의 절반은 얕은 잠, 깊은 잠은\n길어도 4분의 1 남짓이다', '하룻밤 잠에서 단계마다 차지하는 비중. 연구마다 달라 범위로 그렸다.',
      ['자료: Kishi 외 2017, Garg 외 2026, USC 위키를 모두 덮는 범위. 재생은 Lee·Wilson 2002', '네 범위의 끝값을 더해도 100%가 되지 않는다'], '논문\n모음', 1)
nm = ['렘수면', '깊은 잠 (N3)', '얕은 잠 2 (N2)', '얕은 잠 1 (N1)']; lo, hi = [19, 13, 43, 2], [25, 28, 55, 5]; cs = [BLUE, TEAL, ROSE, TAN]
cd = CategoryChartData(); cd.categories = nm; cd.add_series('빈 자리', lo); cd.add_series('범위', [b - a for a, b in zip(lo, hi)]); cd.add_series('글자 자리', [12] * 4)
ch = d.s.shapes.add_chart(X.BAR_STACKED, U(66), U(400), U(770), U(560), cd).chart
dress(ch, 17, fmt='0"%"', vmax=70, unit=20); ch.plots[0].gap_width = 90; ch.plots[0].overlap = 100
a, b, e = ch.plots[0].series; a.format.fill.background(); e.format.fill.background()
for i, c in enumerate(cs):
    fill(b.points[i], c); p = e.points[i]; t = p.data_label.text_frame; t.text = f'{lo[i]}~{hi[i]}%'; q = t.paragraphs[0].runs[0].font; q.size = Pt(19); q.bold = True; q.color.rgb = C(INK)
    p.data_label.position = LP.INSIDE_BASE
d.text(L, 990, 736, 110, [[('깊은 잠', {'col': TEAL, 'bold': True}), ('은 짧아도 하는 일이 있다. 쥐의 해마 세포는 이때', {})], '낮에 켜진 순서 그대로, 약 20배 빠르게 다시 켜졌다.'], 17, SUB, lh=1.5)

# 1번. 작은 차트 넷. 눈금 없이 막대 끝에 값
frame(1, '노선 넷을 줄이면\n기다림도 줄까?', ['한빛시 버스 개편안의 앞뒤 비교. 도시와 숫자는 모두 지어낸 예다.', '버스는 앞뒤 모두 180대다.'], ['자료: 지어낸 예. 개편 뒤는 첫해(2027년) 예상', '기다리는 시간 합은 한 번 나갈 때 정류장에서 기다린 시간을 모두 더한 값'], '지어낸\n예')
P = [('노선 수', (24, 20), '0"개"'), ('버스 사이 간격', (16.3, 10.5), '0.0"분"'), ('기다리는 시간 합', (10.6, 7.9), '0.0"분"'), ('정류장', (748, 636), '0"곳"')]
for i, (t, v, f) in enumerate(P):
    x, y = 66 + (i % 2) * 385, 390 + (i // 2) * 360
    d.text(x + 16, y, 340, 36, t, 19, INK, bold=True)
    cd = CategoryChartData(); cd.categories = ['개편 뒤', '개편 전']; cd.add_series(t, v[::-1])
    ch = d.s.shapes.add_chart(X.BAR_CLUSTERED, U(x), U(y + 40), U(375), U(230), cd).chart
    dress(ch, 16, grid=False, vmax=max(v) * 1.35, val=False); pl = ch.plots[0]; pl.gap_width = 55; pl.vary_by_categories = False
    for k, c in enumerate((TEAL, BLUE)): fill(pl.series[0].points[k], c)
    pl.has_data_labels = True; q = pl.data_labels; q.number_format = f; q.number_format_is_linked = False; q.position = LP.OUTSIDE_END; q.font.size = Pt(17); q.font.color.rgb = C(INK); q.font.name = SS
d.save('demo.pptx')
