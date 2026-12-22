#!/usr/bin/env python3
"""파랑 하나를 네 밝기로: 같은 틀로 석 장. python3 make.py → demo.pptx (좌표는 1920×1080)"""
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


def box(s, x, y, w, h, fill, shape=SH.RECTANGLE, r=0, line=None, lw=2):
    b = s.shapes.add_shape(SH.ROUNDED_RECTANGLE if r else shape, E(x), E(y), E(w), E(h))
    if r: b.adjustments[0] = min(.5, r / min(w, h))
    if fill: b.fill.solid(); b.fill.fore_color.rgb = C(fill)
    else: b.fill.background()
    if line: b.line.color.rgb, b.line.width = C(line), Pt(lw / 2)
    else: b.line.fill.background()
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
from pptx.enum.chart import XL_CHART_TYPE
import math
PALE, SKY, BLUE, NAVY, GRAY = '#d1e0ff', '#b1caff', '#0052ff', '#021f63', '#dbe0e8'
TINT = {PALE: '#e0eaff', SKY: '#c4d6ff', BLUE: '#3076ff', NAVY: '#263e7a', GRAY: '#e7eaef'}   # 판 위에 한 단계 밝은 칸
P = Presentation(); P.slide_width, P.slide_height = E(1920), E(1080)


def dots(s, x, y, nx, ny, d, on, col, name='점 그림'):
    """점을 찍은 그림 하나. on(i, j)가 0~1이면 점 크기"""
    b = s.shapes.build_freeform(0, 0, scale=U / 10); first = True
    for i in range(nx):
        for j in range(ny):
            k = on(i, j)
            if k <= .05: continue
            r = d * .42 * min(1, k); a, c = (x + i * d) * 10, (y + j * d) * 10; r *= 10
            pts = [(a - r, c), (a - r * .7, c + r * .7), (a, c + r), (a + r * .7, c + r * .7), (a + r, c), (a + r * .7, c - r * .7), (a, c - r), (a - r * .7, c - r * .7)]
            if first: b = s.shapes.build_freeform(int(pts[0][0]), int(pts[0][1]), scale=U / 10); first = False
            else: b.move_to(int(pts[0][0]), int(pts[0][1]))
            b.add_line_segments([(int(p), int(q)) for p, q in pts[1:]], close=True)
    f = b.convert_to_shape(); f.name = name
    f.fill.solid(); f.fill.fore_color.rgb = C(col); f.line.fill.background(); f._element.remove(f._element.find(qn('p:style')))


def page(no, tag, title, notes, bg='#ffffff'):
    s = P.slides.add_slide(P.slide_layouts[6]); dark = bg != '#ffffff'
    s.background.fill.solid(); s.background.fill.fore_color.rgb = C(bg)
    text(s, 48, 56, 1500, 170, title, px=74, col='#ffffff' if dark else BLUE, lh=.98, sp=-.035, name='제목')
    text(s, 1400, 46, 430, 24, tag, px=16, col='#ffffff' if dark else INK, al='r', sp=0, name='자료 이름')
    box(s, 1853, 48, 16, 16, None, SH.OVAL, line='#ffffff' if dark else BLUE, lw=5)
    text(s, 48, 1008, 1700, 44, notes, px=15, col='#ffffff' if dark else INK, lh=1.12, sp=0, name='주석')
    text(s, 1770, 1034, 100, 20, str(no), px=15, col='#ffffff' if dark else INK, al='r')
    return s


INK = '#0a0b0d'
# 1 실적: 색으로 꽉 채운 장, 같은 칸 여섯, 위에 점 그림
s = page(1, '2026년 3분기 실적', ['SK하이닉스', '3분기 한눈에'], ['조 원. 회사가 발표한 잠정 값(K-IFRS)이고 외부 감사인의 회계검토 전이다.', '출처: SK하이닉스 뉴스룸 2026년 10월 28일 실적 보도자료'], BLUE)
hs = [24.4, 32.8, 52.6, 79.3, 104.6]


def rise(i, j):
    k, r = divmod(i, 13)
    if r > 8 or k > 4: return 0
    n = 33 * hs[k] / 105
    return 0 if 33 - j > n else (.45 + .55 * min(1, (33 - j) / 20))


dots(s, 960, 14, 65, 33, 11, rise, '#ffffff')
cw, ch, x0, y0, g = 590, 292, 48, 382, 26
for k, (a, v, u, n) in enumerate([('매출', '104.6', '조', '2분기보다 32% 늘었다'), ('영업이익', '83.3', '조', '2분기보다 38% 늘었다'), ('영업이익률', '80', '%', '지난해 같은 분기 47%'),
                                  ('순이익', '39.8', '조', '2분기보다 58% 줄었다'), ('현금성 자산', '114.5', '조', '석 달 사이 26.5조 늘었다'), ('순현금', '98.7', '조', '차입금은 15.8조')]):
    x, y = x0 + (k % 3) * (cw + g), y0 + (k // 3) * (ch + g)
    box(s, x, y, cw, ch, '#1c65ff', r=26)
    text(s, x + 30, y + 30, cw - 60, 44, a, px=35, col='#ffffff')
    text(s, x + 28, y + 150, cw - 40, 116, [[(v, {}), (u, {'px': 56})]], px=100, col='#ffffff', lh=1, sp=-.045)
    text(s, x + 280, y + 36, cw - 310, 34, n, px=25, col='#ffffff', al='r')

# 2 수면: 단계 넷이 옅은 파랑, 파랑, 남색, 회색 기둥으로
s = page(2, '잠과 기억', ['낮에 적힌 기억은', '잠든 사이 다시 켜지며 굳는다'], ['근거: Feld 2015, Lee 2002(쥐), Staresina 2015(사람), Ngo 2013과 Henin 2019(사람). 느린 물결과 방추파의 빠르기는 여러 논문에서 쓰는 범위다.', '해마에서 겉질로 옮겨 간다는 것은 가장 널리 쓰이는 설명이고, 되풀이와 겹침은 실제로 잰 것이다.'])
cols = [(SKY, BLUE, ['낮에', '적힌다'], [('해마', ['빨리 적히고', '잠깐 남는다']), ('겉질', ['천천히 적히고', '오래 남는다'])]),
        (BLUE, '#ffffff', ['깊은 잠에', '되풀이된다'], [('약 20배', ['낮과 같은 차례로 빠르게', '다시 켜진다(쥐)']), ('0.75Hz', ['느린 물결이', '박자를 잡는다'])]),
        (NAVY, '#ffffff', ['세 물결이', '겹친다'], [('11~15Hz', ['방추파는 느린 물결의', '오르막에 선다']), ('80~100Hz', ['해마 잔물결은', '방추파의 골에 든다'])]),
        (GRAY, BLUE, ['아직', '다툰다'], [('좋아졌다', ['소리로 느린 물결을 키운', '2013년 실험']), ('그대로다', ['물결은 커졌으나 기억은', '같았던 2019년 실험'])])]
cw, g = 436, 27
for k, (f, c, t, cards) in enumerate(cols):
    x = 45 + k * (cw + g); box(s, x, 246, cw, 716, f, r=26)
    text(s, x + 30, 268, 300, 124, t, px=52, col=c, lh=1.02, sp=-.03)
    box(s, x + cw - 94, 272, 60, 60, None, SH.OVAL, line=c, lw=2.5)
    text(s, x + cw - 94, 272, 60, 60, str(k + 1), px=33, col=c, al='c', an='m', sp=0)
    for i, (n, l) in enumerate(cards):
        y = 456 + i * 254; box(s, x + 28, y, cw - 56, 224, TINT[f], r=30)
        text(s, x + 58, y + 26, cw - 80, 84, n, px=70, col=c, lh=1, sp=-.045)
        text(s, x + 58, y + 122, cw - 80, 80, l, px=28, col=c, wt=500, lh=1.12)

# 3 버스: 넓은 차트 판과 좁은 글 판, 쌓은 막대로 늘어난 몫
s = page(3, '지어낸 예: 한빛시 노선 개편', ['차를 늘리지 않고도', '하루 승객이 24% 는다'], ['지어낸 예. 도시와 숫자 모두 지어낸 것이다. 개편 뒤는 첫해 예상이고, 승객은 버스에 탄 횟수로 셌다.'])
pre = [828, 3104, 8071, 9519, 6001, 4553, 4449, 4760, 4760, 4966, 5794, 7036, 9105, 9519, 6415, 4553, 3725, 2794, 1448]
post = [1383, 4024, 9557, 11192, 7293, 5785, 5659, 6036, 6036, 6287, 7168, 8551, 10814, 11317, 7796, 5910, 5030, 3898, 2264]
box(s, 48, 248, 1332, 722, None, r=30, line='#cfd3da'); box(s, 1407, 248, 465, 722, None, r=30, line='#cfd3da')
text(s, 80, 276, 700, 40, '시간대별 승객', px=31, col=INK, wt=700)
for y, c, t in ((330, SKY, '개편하면 늘어나는 승객'), (358, BLUE, '지금 승객')):
    box(s, 80, y + 3, 19, 19, c, SH.OVAL); text(s, 106, y, 400, 26, t, px=18, col='#3c4048')
d = CategoryChartData(number_format='0.0'); d.categories = [f'{h}시' for h in range(5, 24)]
d.add_series('지금', [v / 1000 for v in pre]); d.add_series('늘어나는 승객', [(b - a) / 1000 for a, b in zip(pre, post)])
X, WW, TOP, BOT = 84, 1262, 420, 888
c = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, E(X), E(TOP), E(WW), E(BOT - TOP), d).chart
c.has_legend = c.has_title = False; v, a = c.value_axis, c.category_axis
v.visible = a.visible = v.has_major_gridlines = False; v.minimum_scale, v.maximum_scale, v.major_unit = 0, 11.6, 11.6
c.plots[0].gap_width, c.plots[0].overlap = 24, 100
for q, f in zip(c.plots[0].series, (BLUE, SKY)): q.format.fill.solid(); q.format.fill.fore_color.rgb = C(f)
pa = c._chartSpace.find('.//' + qn('c:plotArea')); o = pa.find(qn('c:layout'))
if o is not None: pa.remove(o)
pa.insert(0, etree.fromstring('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))
k = WW / 19
for i, (h, t) in enumerate(zip(range(5, 24), post)):
    text(s, X + k * i - 6, BOT + 14, k + 12, 26, f'{h}시', px=19, col='#3c4048', al='c')
    text(s, X + k * i - 6, BOT - (BOT - TOP) * t / 11600 - 30, k + 12, 24, f'{t/1000:.1f}', px=18, col='#3c4048', wt=600, al='c')
text(s, 940, 276, 410, 80, ['지금보다 2만 5천 번 더', [('10만 1천 → 12만 6천 번', {'wt': 500})]], px=27, col=BLUE, wt=700, al='r', lh=1.12)
text(s, X, 936, 600, 22, '천 번, 5시는 5시부터 6시 전까지', px=15, col='#868c98')
y = 296
for l in (['차는 180대 그대로다.', '굽은 길을 펴서 한 바퀴를', '줄인 만큼 더 자주 온다'], ['평균 배차가 16.3분에서', '10.5분이 된다'], ['한 번 나갈 때 타는 횟수는', '1.3번에서 1.5번으로 는다.', '갈아타기가 늘어난다'], ['기다리는 시간은 모두 더해', '10.6분에서 7.9분으로 준다']):
    text(s, 1444, y, 24, 40, '•', px=30, col=INK); text(s, 1470, y, 390, 40 * len(l), l, px=30, col=INK, lh=1.16)
    y += 42 * len(l) + 28
P.save(__file__.replace('make.py', 'demo.pptx'))
