#!/usr/bin/env python3
"""검은 무대, 바닥의 빛, 금색은 몇 배에만: 같은 틀로 석 장. python3 make.py → demo.pptx (좌표는 1920×1080)"""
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


def face(run, px, col, w, sp, fn=None):
    f, fam = run.font, fn or FACE[w]
    f.size, f.color.rgb, f.bold, f.name = Pt(px / 2), C(col), w == 700, fam
    rp = run._r.get_or_add_rPr()
    rp.set('spc', str(int(sp * px * 50)))
    for t in ('a:ea', 'a:cs'):
        e = etree.SubElement(rp, qn(t)); e.set('typeface', fam if t == 'a:cs' or not fn else FACE[w])


def text(s, x, y, w, h, lines, px=24, col='#000000', wt=400, al='l', lh=1.15, sp=-.02, an='t', name=None, f=None):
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
            face(r, o.get('px', px), o.get('col', col), o.get('wt', wt), o.get('sp', sp), o.get('f', f))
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
import math, random
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR
WHITE, DIM, AXIS, JADE, LIME, GOLD = '#ffffff', '#8a8d92', '#55585e', '#0d8a66', '#7ab800', '#c8b98a'
P = Presentation(); P.slide_width, P.slide_height = E(1920), E(1080)


def alpha(b, a):
    c = b._element.spPr.find(qn('a:solidFill'))[0]; etree.SubElement(c, qn('a:alpha')).set('val', str(int(a * 1000)))


def aurora(s):
    """바닥에서만 올라오는 보라와 파랑 빛. 옅은 타원을 겹친다"""
    made = []
    for cx, cy, rx, ry, col, n, a in ((430, 1130, 820, 330, '#3a1c46', 22, 5), (1560, 1140, 860, 420, '#0f3a78', 24, 5.5), (1450, 1110, 300, 110, '#3a86a8', 12, 5), (640, 1120, 330, 80, '#4a6a86', 10, 4.5)):
        for i in range(n, 0, -1):
            t = i / n; b = box(s, cx - rx * t, cy - ry * t, 2 * rx * t, 2 * ry * t, col, SH.OVAL); alpha(b, a); made.append(b)
    s.shapes.add_group_shape(made).name = '바닥의 빛'


def line(s, x1, y1, x2, y2, col, w=3, dash=None, head=False, tail=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, E(x1), E(y1), E(x2), E(y2)); c.line.color.rgb, c.line.width = C(col), Pt(w / 2)
    if dash: c.line.dash_style = dash
    ln = c.line._get_or_add_ln()
    for k, on in (('a:headEnd', tail), ('a:tailEnd', head)):
        if on: e = etree.SubElement(ln, qn(k)); e.set('type', 'triangle'); e.set('w', 'med'); e.set('len', 'med')
    st = c._element.find(qn('p:style'))
    if st is not None: c._element.remove(st)
    return c


def chalk(s, pts, col, w=3, close=False, fill=None, seed=1, wob=3):
    """손으로 그은 선. 점을 조금씩 흔든다"""
    r = random.Random(seed); q = [(x + r.uniform(-wob, wob), y + r.uniform(-wob, wob)) for x, y in pts]
    b = s.shapes.build_freeform(int(q[0][0] * 10), int(q[0][1] * 10), scale=U / 10); b.add_line_segments([(int(x * 10), int(y * 10)) for x, y in q[1:]], close=close)
    f = b.convert_to_shape(); f._element.remove(f._element.find(qn('p:style')))
    if fill: f.fill.solid(); f.fill.fore_color.rgb = C(fill)
    else: f.fill.background()
    f.line.color.rgb, f.line.width = C(col), Pt(w / 2)
    return f


def page(note):
    s = P.slides.add_slide(P.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb = C('#000000'); aurora(s)
    text(s, 60, 1032, 1800, 24, note, px=16, col=DIM, sp=0, name='출처')
    return s


def bars(s, x, y, w, h, cats, ser, top, gap, over=-45, lab=26):
    d = CategoryChartData(number_format='0.0'); d.categories = cats
    for n, v in ser: d.add_series(n, v)
    c = s.shapes.add_chart(CT.COLUMN_CLUSTERED, E(x), E(y), E(w), E(h), d).chart
    c.has_legend = c.has_title = False; v, a = c.value_axis, c.category_axis
    v.visible = a.visible = v.has_major_gridlines = False; v.minimum_scale, v.maximum_scale, v.major_unit = 0, top, top
    p = c.plots[0]; p.gap_width, p.overlap = gap, over
    for q, col in zip(p.series, (JADE, LIME)):
        q.format.fill.solid(); q.format.fill.fore_color.rgb = C(col); l = q.data_labels
        l.show_value, l.position, l.number_format, l.number_format_is_linked = True, LP.OUTSIDE_END, '0.0', False
        l.font.size, l.font.color.rgb, l.font.name = Pt(lab / 2), C(WHITE), 'Pretendard'; l._element.find(qn('c:txPr')).find(qn('a:bodyPr')).set('wrap', 'none')
    full(c); return c


def full(c):
    pa = c._chartSpace.find('.//' + qn('c:plotArea')); o = pa.find(qn('c:layout'))
    if o is not None: pa.remove(o)
    pa.insert(0, etree.fromstring('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))


# 1 실적: 왼쪽은 분기마다, 오른쪽은 한 쌍만 크게. 금색 점선이 몇 배인지 말한다
s = page('조 원. 회사가 발표한 잠정 값(K-IFRS)이고 회계검토 전이다. 출처: SK하이닉스 뉴스룸 분기 실적 보도자료, 2025년 10월~2026년 10월')
B, T, top = 846, 236, 110; Y = lambda v: B - (B - T) * v / top
for v in (0, 25, 50, 75, 100): text(s, 90, Y(v) - 18, 90, 36, str(v), px=22, col='#c9ccd1', al='r', an='m')
text(s, 60, Y(50) - 74, 90, 30, '조 원', px=22, col=WHITE)
for x, c, t in ((560, JADE, '매출'), (730, LIME, '영업이익')): box(s, x, 180, 18, 18, c); text(s, x + 30, 169, 200, 40, t, px=26, col=WHITE, an='m')
q = ['25년 3분기', '25년 4분기', '26년 1분기', '26년 2분기', '26년 3분기']
bars(s, 210, T, 1120, B - T, q, [('매출', [24.4, 32.8, 52.6, 79.3, 104.6]), ('영업이익', [11.4, 19.2, 37.6, 60.5, 83.3])], top, 75, -25, 24)
line(s, 200, B, 1340, B, AXIS, 2)
for i, (a, m) in enumerate(zip(q, ['47%', '58%', '72%', '76%', '80%'])):
    text(s, 210 + 224 * i, B + 18, 224, 36, a, px=26, col=WHITE, al='c'); text(s, 210 + 224 * i, B + 56, 224, 30, '영업이익률', px=20, col=DIM, al='c'); text(s, 210 + 224 * i, B + 88, 224, 40, m, px=30, col=GOLD, al='c')
text(s, 1400, 72, 480, 130, ['한 해 만에', '영업이익이 7.3배가 됐다'], px=42, col=WHITE, al='c', lh=1.12, name='제목')
for x, v, c in ((1512, 11.4, LIME), (1672, 83.3, LIME)): box(s, x, Y(v), 96, B - Y(v), c); text(s, x - 30, Y(v) - 44, 156, 40, str(v), px=30, col=WHITE, al='c')
line(s, 1450, B, 1830, B, AXIS, 2)
line(s, 1560, Y(11.4) - 56, 1560, Y(83.3) + 10, GOLD, 4, MSO_LINE.DASH, head=True); line(s, 1504, Y(83.3), 1616, Y(83.3), GOLD, 3)
box(s, 1484, Y(50) - 40, 152, 80, '#000000'); text(s, 1470, Y(50) - 40, 180, 80, '7.3배', px=52, col=GOLD, al='c', an='m')
text(s, 1480, B + 18, 160, 36, '지난해', px=26, col=WHITE, al='c'); text(s, 1640, B + 18, 160, 36, '올해', px=26, col=WHITE, al='c'); text(s, 1480, B + 56, 320, 30, '3분기 영업이익', px=20, col=DIM, al='c')

# 2 수면: 손으로 그린 선. 설명하는 장은 자를 대지 않은 목소리로
s = page('근거: Feld·Diekelmann 2015(두 곳 저장), Lee·Wilson 2002(쥐, 약 20배), Staresina 외 2015(사람, 세 물결의 겹침). 겉질로 옮겨 간다는 것은 가장 널리 쓰이는 설명이다.')
text(s, 260, 116, 1400, 120, ['낮의 일은 밤에 다시 켜진다', '그때 오래가는 기억이 된다'], px=44, col=WHITE, al='c', lh=1.14, name='제목')
cy = 566
for a, b, sd in ((250, 1670, 3), (300, 1640, 8)): chalk(s, [(a + (b - a) * i / 60, cy + 5 * math.sin(i / 7 + sd)) for i in range(61)], LIME, 4, seed=sd, wob=1.6)
cir = lambda x, y, r, k=0: [(x + (r + 3 * math.sin(3 * t + k)) * math.cos(t + k), y + (r + 3 * math.cos(2 * t + k)) * math.sin(t + k)) for t in [math.tau * i / 44 for i in range(48)]]
for i, (x, top_, big_, c, name, sub) in enumerate([(480, ['겪은 일이 여기에', '빨리, 잠깐 적힌다'], ['해마'], GOLD, '낮', '사람과 동물'), (960, ['낮과 같은 차례로', '훨씬 빠르게 되풀이된다'], ['20배'], LIME, '깊은 잠', '쥐에서 잰 값'), (1440, ['천천히 적히고', '오래 남는다'], ['겉질'], GOLD, '그 뒤', '사람과 동물')]):
    chalk(s, cir(x, cy, 128, i), WHITE, 4, True, '#000000', seed=i + 20, wob=1.5); chalk(s, cir(x, cy, 132, i + 2), '#c9ccd1', 2, seed=i + 40, wob=2.5)
    text(s, x - 130, cy - 60, 260, 120, big_, px=78, col=c, wt=500, al='c', an='m', sp=-.04)
    text(s, x - 240, cy - 262, 480, 90, top_, px=31, col='#d9dbdf', al='c', lh=1.2)
    text(s, x - 200, cy + 158, 400, 44, name, px=34, col=WHITE, al='c'); text(s, x - 200, cy + 206, 400, 34, sub, px=23, col=DIM, al='c')
text(s, 460, 868, 1000, 44, [[('느린 물결 · 방추파 · 잔물결', {'col': GOLD}), ('이 겹치는 순간에 되풀이가 일어난다고 본다', {})]], px=29, col='#d9dbdf', al='c')

# 3 버스: 왼쪽 큰 축에 두 줄, 오른쪽에 제목. 축 밑은 구간과 금색 값
s = page('지어낸 예. 도시와 숫자 모두 지어낸 것이다. 개편 뒤는 첫해 예상이고, 승객은 버스에 탄 횟수로 셌다. 5시는 5시부터 6시 전까지다.')
pre = [828, 3104, 8071, 9519, 6001, 4553, 4449, 4760, 4760, 4966, 5794, 7036, 9105, 9519, 6415, 4553, 3725, 2794, 1448]
post = [1383, 4024, 9557, 11192, 7293, 5785, 5659, 6036, 6036, 6287, 7168, 8551, 10814, 11317, 7796, 5910, 5030, 3898, 2264]
B, T, X, WW = 790, 210, 236, 1150; Y = lambda v: B - (B - T) * v / 12000; k = WW / 19; XX = lambda h: X + k * (h - 5 + .5)
for v in range(0, 13, 2): text(s, 110, Y(v * 1000) - 18, 96, 36, '0' if not v else f'{v}천', px=22, col='#c9ccd1', al='r', an='m')
line(s, X, T, X, B, AXIS, 2); line(s, X, B, X + WW, B, AXIS, 2); text(s, 60, 150, 240, 34, '한 시간 승객, 번', px=22, col=WHITE)
d = CategoryChartData(number_format='0'); d.categories = [f'{h}시' for h in range(5, 24)]; d.add_series('지금', pre); d.add_series('개편 뒤', post)
c = s.shapes.add_chart(CT.LINE, E(X), E(T), E(WW), E(B - T), d).chart; c.has_legend = c.has_title = False; v, a = c.value_axis, c.category_axis
v.visible = a.visible = v.has_major_gridlines = False; v.minimum_scale, v.maximum_scale, v.major_unit = 0, 12000, 12000
for q, col, w in zip(c.plots[0].series, (JADE, LIME), (2, 2.75)): q.smooth = False; q.format.line.color.rgb, q.format.line.width = C(col), Pt(w); q.marker.style = MK.NONE
full(c)
for h in (8, 13, 18, 22):
    a, b = pre[h - 5], post[h - 5]; box(s, XX(h) - 9, Y(b) - 9, 18, 18, GOLD, SH.OVAL)
    y1 = Y(a) + (96 if h != 22 else 70); line(s, XX(h), y1, XX(h), Y(a) + 12, GOLD, 3, MSO_LINE.DASH, head=True)
    text(s, XX(h) - 70, y1 + 4, 140, 44, f'{b/a:.2f}배', px=27, col=GOLD, wt=600, al='c')
text(s, XX(8) + 40, Y(11192) - 34, 160, 40, '개편 뒤', px=28, col=LIME); text(s, XX(6) - 96, Y(6900), 90, 40, '지금', px=28, col='#19b387', al='r')
for h in range(6, 24, 3): text(s, XX(h) - 40, B + 10, 80, 32, f'{h}시', px=22, col='#c9ccd1', al='c')
for n, a, b in (('출근', 6, 9), ('한낮', 10, 15), ('퇴근', 16, 19), ('밤', 20, 23)):
    x1, x2 = XX(a) - k * .4, XX(b) + k * .4; line(s, x1, B + 64, x2, B + 64, GOLD, 2.5, MSO_LINE.DASH, head=True, tail=True)
    add = sum(post[a-5:b-4]) - sum(pre[a-5:b-4]); m = (x1 + x2) / 2
    text(s, m - 130, B + 80, 260, 40, n, px=28, col=WHITE, al='c'); text(s, m - 130, B + 118, 260, 28, f'{a}시부터 {b}시대까지', px=18, col=DIM, al='c'); text(s, m - 130, B + 148, 260, 40, f'+{add:,}', px=30, col=GOLD, al='c')
text(s, 1440, 330, 420, 200, ['붐빌 때보다', '한가할 때 더 는다'], px=44, col=WHITE, al='c', lh=1.14, name='제목')
text(s, 1440, 450, 420, 110, ['한빛시 노선 개편', '하루 10만 1천 번에서 12만 6천 번'], px=25, col=DIM, al='c', lh=1.35)
P.save(__file__.replace('make.py', 'demo.pptx'))
