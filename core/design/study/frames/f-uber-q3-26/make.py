#!/usr/bin/env python3
"""흰 바탕에 초록 하나: 같은 틀로 석 장. python3 make.py → demo.pptx (좌표는 1920×1080)"""
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE as CT, XL_LABEL_POSITION as LP, XL_MARKER_STYLE as MK
from pptx.enum.shapes import MSO_SHAPE as SH
from pptx.enum.text import PP_ALIGN as AL, MSO_ANCHOR as AN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from lxml import etree

U = 6350
E = lambda v: Emu(int(v * U))
C = lambda h: RGBColor.from_string(h.lstrip('#'))
FACE = {300: 'Pretendard Light', 400: 'Pretendard', 500: 'Pretendard Medium', 600: 'Pretendard SemiBold', 700: 'Pretendard'}


def face(run, px, col, w, sp):
    f = run.font
    f.size, f.color.rgb, f.bold, f.name = Pt(px / 2), C(col), w == 700, FACE[w]
    rp = run._r.get_or_add_rPr()
    rp.set('spc', str(int(sp * px * 50)))
    for t in ('a:ea', 'a:cs'):
        e = etree.SubElement(rp, qn(t)); e.set('typeface', FACE[w])


def text(s, x, y, w, h, lines, px=24, col='#000000', wt=400, al='l', lh=1.15, sp=-.02, an='t', name=None):
    """lines: 글, 또는 줄의 목록. 줄은 글이거나 [(글, {px, col, wt}) …]"""
    b = s.shapes.add_textbox(E(x), E(y), E(w), E(h)); t = b.text_frame
    if name: b.name = name
    t.margin_left = t.margin_right = t.margin_top = t.margin_bottom = 0
    t.word_wrap, t.vertical_anchor = True, {'t': AN.TOP, 'm': AN.MIDDLE, 'b': AN.BOTTOM}[an]
    for i, l in enumerate(lines if isinstance(lines, list) else [lines]):
        p = t.paragraphs[0] if i == 0 else t.add_paragraph()
        p.alignment, p.line_spacing = {'l': AL.LEFT, 'c': AL.CENTER, 'r': AL.RIGHT}[al], lh
        for g, o in ([(l, {})] if isinstance(l, str) else l):
            r = p.add_run(); r.text = g
            face(r, o.get('px', px), o.get('col', col), o.get('wt', wt), sp)
    return b


def box(s, x, y, w, h, fill, shape=SH.RECTANGLE):
    b = s.shapes.add_shape(shape, E(x), E(y), E(w), E(h))
    b.fill.solid(); b.fill.fore_color.rgb = C(fill); b.line.fill.background()
    b._element.remove(b._element.find(qn('p:style')))
    return b


def chart(s, x, y, w, h, cats, vals, top, fmt='General', kind=CT.COLUMN_CLUSTERED, fill='#009746', gap=20, px=24, lab='#ffffff', pos=LP.INSIDE_END, low=0):
    """축과 격자 없는 진짜 차트. 그림 자리가 틀을 꽉 채워 칸 가운데가 x + w*(i+.5)/n 이 된다"""
    d = CategoryChartData(number_format=fmt); d.categories = cats; d.add_series('값', vals)
    c = s.shapes.add_chart(kind, E(x), E(y), E(w), E(h), d).chart
    c.has_legend = c.has_title = False
    c.font.name, c.font.size = 'Pretendard', Pt(px / 2)
    v, a = c.value_axis, c.category_axis
    v.visible = a.visible = v.has_major_gridlines = False
    v.minimum_scale, v.maximum_scale, v.major_unit = low, top, top - low
    pl = c.plots[0]
    if kind == CT.COLUMN_CLUSTERED:
        pl.gap_width = gap
        f = pl.series[0].format.fill; f.solid(); f.fore_color.rgb = C(fill)
    else:
        q = pl.series[0]; q.smooth = False
        q.format.line.color.rgb, q.format.line.width = C(fill), Pt(2.25)
        q.marker.style, q.marker.size = MK.CIRCLE, 8
        q.marker.format.fill.solid(); q.marker.format.fill.fore_color.rgb = C('#ffffff'); q.marker.format.line.color.rgb = C(fill)
    pl.has_data_labels = True; l = pl.data_labels
    l.number_format, l.number_format_is_linked, l.position = fmt, False, pos
    l.font.size, l.font.color.rgb, l.font.name = Pt(px / 2), C(lab), 'Pretendard'
    l._element.find(qn('c:txPr')).find(qn('a:bodyPr')).set('wrap', 'none')
    pa = c._chartSpace.find('.//' + qn('c:plotArea')); old = pa.find(qn('c:layout'))
    if old is not None: pa.remove(old)
    pa.insert(0, etree.fromstring('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))
    return c


# ---- 이 틀만의 것 ----
INK, GREEN, MINT, DEEP, HAIR = '#000000', '#009746', '#9fdfc7', '#1d4a34', '#e8e9e8'
P = Presentation(); P.slide_width, P.slide_height = E(1920), E(1080)
X0 = 70


def page(no, name, title, sub, notes, narrow=False):
    s = P.slides.add_slide(P.slide_layouts[6])
    n = len(title) if narrow else 1
    text(s, X0, 50, 560 if narrow else 1500, 80 * n, title, px=74, wt=500, lh=1.02, sp=-.03, name='제목')
    text(s, X0, 146 if not narrow else 76 + 92 * n, 540 if narrow else 1400, 50, sub, px=38, lh=1.2, name='단위')
    text(s, X0, 1032, 60, 20, '한눈', px=15, wt=700); text(s, 131, 1032, 150, 20, name, px=15)
    text(s, 274, 1032 - 17 * (len(notes) - 1), 1400, 20 * len(notes), notes, px=15, lh=1.1, name='주석')
    text(s, 1750, 1032, 100, 20, str(no), px=15, al='r')
    return s


def band(s, x, w, y, vals, px=30, col=INK, wt=600):
    """막대 바로 밑의 표 한 줄. 칸 가운데가 막대 가운데와 같다"""
    k = w / len(vals)
    for i, v in enumerate(vals):
        text(s, x + k * i, y, k, px * 1.3, str(v), px=px, col=col, wt=wt, al='c')


def big(s, x, y, num, cap, px=130):
    text(s, x, y, 640, px * 1.15, num, px=px, wt=500, lh=1, sp=-.05, name='큰 숫자')
    text(s, x + 3, y + px * 1.12, 620, 110, cap, px=39, lh=1.2, name='큰 숫자의 뜻')


# 1 실적: 막대 다섯 + 밑의 표 두 줄 + 오른쪽 큰 숫자
s = page(1, '2026년 3분기', 'SK하이닉스 매출', '조 원', ['주 1: 회사가 발표한 잠정 값(K-IFRS). 다섯 분기 모두 외부 감사인의 회계검토 전이다.', '주 2: 출처 SK하이닉스 뉴스룸 분기 실적 보도자료(2025년 10월 29일~2026년 10월 28일).'])
q = ['25년 3분기', '25년 4분기', '26년 1분기', '26년 2분기', '26년 3분기']
chart(s, X0 - 16, 214, 1080, 556, q, [24.4, 32.8, 52.6, 79.3, 104.6], 105, '0.0', px=27)
box(s, X0 - 16, 770, 1080, 2, '#666666')
band(s, X0 - 16, 1080, 788, q)
band(s, X0 - 16, 1080, 844, ['47%', '58%', '72%', '76%', '80%'], col=GREEN)
band(s, X0 - 16, 1080, 906, ['11.4', '19.2', '37.6', '60.5', '83.3'], col=GREEN)
text(s, 1140, 850, 400, 40, '영업이익률', px=24); text(s, 1140, 912, 400, 40, '영업이익, 조 원', px=24)
big(s, 1246, 430, '+328%', ['지난해 같은 분기보다', '늘어난 매출'])

# 2 수면: 제목을 왼쪽 기둥에, 오른쪽은 끝까지 서는 장부
s = page(2, '잠과 기억', ['잠든 사이', '기억이', '굳는 순서'], ['낮에 겪은 일이 오래가는', '기억이 되기까지, 확인된 것과', '아직 다투는 것'], ['주: 논문 초록과 전문을 직접 확인한 것만 적었다.'], narrow=True)
tx, tw, cols = 674, 1176, [0, 700, 930]
text(s, tx + 930, 44, 246, 26, '논문', px=20, wt=600, al='r')
box(s, tx, 76, tw, 46, INK)
for c, t in zip(cols, ['무슨 일이 일어나나', '누구에게서 보았나']): text(s, tx + 10 + c, 76, 400, 46, t, px=20, col='#ffffff', wt=600, an='m')
text(s, tx + 930, 76, 236, 46, '발표', px=20, col='#ffffff', wt=600, al='r', an='m')
rows = [('h', '낮에 적힌다'), ('', '새 기억은 해마에 빨리, 잠깐 적힌다', '사람과 동물', 'Feld 2015'), ('', '겉질에는 천천히, 오래 남는다', '사람과 동물', 'Feld 2015'),
        ('h', '깊은 잠에 되풀이된다'), ('', '함께 켜졌던 해마 세포가 다시 함께 켜진다', '쥐', 'Wilson 1994'), ('', '낮과 같은 차례로, 약 20배 빠르게 켜진다', '쥐', 'Lee 2002'),
        ('m', '느린 물결, 방추파, 잔물결이 한때에 겹친다', '사람', 'Staresina 2015'), ('g', '깨어 있던 쪽보다 자고 난 쪽이 덜 잊는다', '사람', 'Berres 2021'),
        ('h', '건드려 보면'), ('', '잔물결만 막으면 공간 기억이 나빠진다', '쥐', 'Girardeau 2009'), ('', '배울 때 맡은 냄새를 다시 맡으면 더 남는다', '사람', 'Rasch 2007'),
        ('h', '아직 다툰다'), ('', '느린 물결을 소리로 키우면 좋아진다', '사람', 'Ngo 2013'), ('', '물결은 커졌으나 기억은 그대로였다', '사람', 'Henin 2019'), ('m', '깊은 잠이 많으면 잘 기억한다? 큰 표본에선 안 나왔다', '사람', 'Ackermann 2015')]
y, rh = 122, 58
for r in rows:
    k = r[0]
    if k in 'mg' and k: box(s, tx, y, tw, rh, MINT if k == 'm' else GREEN)
    else: box(s, tx, y + rh - 1.5, tw, 1.5, HAIR)
    col, w = ('#ffffff' if k == 'g' else INK), (600 if k else 400)
    text(s, tx + 10, y, 700, rh, r[1], px=22, col=col, wt=w, an='m', sp=-.02)
    if len(r) > 2:
        text(s, tx + 10 + 700, y, 220, rh, r[2], px=22, col=col, wt=w, an='m'); text(s, tx + 930, y, 236, rh, r[3], px=22, col=col, wt=w, al='r', an='m')
    y += rh

# 3 버스: 작은 막대 세 줄 + 줄마다 큰 숫자
s = page(3, '노선 개편안', '한빛시 간선버스 개편', '지어낸 예. 도시와 숫자 모두 지어낸 것이다', ['주 1: 하루 승객은 개편 첫해 예상이다.', '주 2: 간선 네 노선만 셌다. 도시 전체의 하루 나들이는 7만 8천에서 8만 4천으로 는다고 보았다.'])
routes = ['100번', '200번', '300번', '400번']
rows = [('배차', '개편 뒤, 분', [6, 6, 6, 7], 7.2, '0', ['-45%', '-45%', '-50%', '-46%'], '-47%', '평균 11.8분에서 6.3분으로'),
        ('노선 길이', '개편 뒤, km', [17.4, 22.3, 12.2, 11.6], 23, '0.0', ['-27%', '-17%', '-40%', '-44%'], '-31%', '굽은 길을 곧게 폈다'),
        ('하루 승객', '개편 뒤, 천 번', [18.7, 18.0, 15.4, 11.4], 19.3, '0.0', ['+67%', '+67%', '+63%', '+63%'], '+65%', '3만 8천에서 6만 4천 번으로')]
for i, (nm, sb, v, top, f, pc, n, cap) in enumerate(rows):
    y = 224 + i * 262
    chart(s, 296, y, 870, 122, routes, v, top, f, px=25)
    box(s, 296, y + 122, 870, 2, '#666666'); band(s, 296, 870, y + 136, pc, px=25, col=GREEN)
    text(s, X0, y + 52, 220, 44, nm, px=35); text(s, X0, y + 98, 220, 30, sb, px=18)
    big(s, 1246, y - 34, n, cap, px=126)
band(s, 296, 870, 926, routes, px=25)
P.save(__file__.replace('make.py', 'demo.pptx'))
