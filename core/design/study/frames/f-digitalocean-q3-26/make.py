#!/usr/bin/env python3
"""어두운 바탕에 위에서 오는 빛, 칸마다 색 하나: 같은 틀로 석 장. python3 make.py → demo.pptx (좌표는 1920×1080)"""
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
from pptx.enum.dml import MSO_LINE
BG, PANEL, WARM, WHITE, DIM, LINE = '#011617', '#12241f', '#191411', '#f2fcfa', '#8d9c9b', '#2b4f4a'
ICE, OLIVE, SALMON, MAUVE, AMBER, TEAL, CYAN = '#b1d3d9', '#889b42', '#d6907f', '#b27ea4', '#dba548', '#61a5b2', '#2dccd9'
MONO = 'JetBrains Mono'
P = Presentation(); P.slide_width, P.slide_height = E(1920), E(1080)


def glow(s):
    """위 가장자리 한가운데에서 내려오는 빛. 청록에서 올리브를 지나 바탕색으로"""
    stops = [(0, '#38808f'), (.2, '#2a6470'), (.42, '#35473a'), (.66, '#1a3027'), (.86, '#07201d'), (1, BG)]
    mix = lambda t: next('#%02x%02x%02x' % tuple(round(int(c0[i:i+2], 16) + (int(c1[i:i+2], 16) - int(c0[i:i+2], 16)) * (t - p0) / (p1 - p0)) for i in (1, 3, 5)) for (p0, c0), (p1, c1) in zip(stops, stops[1:]) if t <= p1)
    n, made = 56, []
    for i in range(n, 0, -1):
        t = i / n; made.append(box(s, 960 - 800 * t, -20 - 262 * t, 1600 * t, 524 * t, mix(t), SH.OVAL))
    s.shapes.add_group_shape(made).name = '위에서 오는 빛'


def num(v):
    """너비가 같은 글꼴은 소수점 둘레가 벌어져 앞뒤를 당긴다"""
    if '.' not in v: return [(v, {})]
    p, q = v.split('.'); return [(p[:-1], {}), (p[-1], {'sp': -.22}), ('.', {'sp': -.22}), (q, {})]


def page(no, tag, title, note, sub=None):
    s = P.slides.add_slide(P.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb = C(BG)
    glow(s)
    text(s, 72, 52, 1700, 74, title, px=59, col=WHITE, wt=600, sp=-.025, lh=1.05, name='제목')
    if sub: text(s, 72, 132, 1600, 44, sub, px=32, col=WHITE, name='제목 아래 한 줄')
    box(s, 72, 1000, 30, 30, WHITE, SH.OVAL); box(s, 82, 1010, 10, 10, BG, SH.OVAL)
    text(s, 114, 996, 300, 40, '한눈 자료', px=29, col=WHITE, wt=600, sp=-.02, an='m')
    text(s, 430, 992, 1010, 50, note, px=17, col=DIM, lh=1.15, sp=0, an='m', name='주석')
    text(s, 1440, 996, 340, 40, tag, px=17, col=WHITE, al='r', an='m', sp=0); text(s, 1790, 996, 62, 40, str(no), px=17, col=WHITE, al='r', an='m')
    return s


# 1 실적: 색 하나에 칸 하나. 윗줄은 숫자를 색으로 채우고, 아랫줄은 이름을 색으로 채운다
s = page(1, 'SK하이닉스 2026년 3분기', '매출 100조를 넘기고 80%를 남겼다', ['조 원. 회사가 발표한 잠정 값(K-IFRS)이고 회계검토 전이다.', '출처: SK하이닉스 뉴스룸 2026년 10월 28일 보도자료'])
cw, g, x0 = 566, 33, 78
for k, (c, a, v, u, n) in enumerate([(ICE, '매출', '104.6', '조', '+328%'), (OLIVE, '영업이익', '83.3', '조', '+632%'), (SALMON, '순이익', '39.8', '조', '+216%')]):
    x = x0 + k * (cw + g); box(s, x, 178, cw, 372, BG, r=4, line=c, lw=3)
    box(s, x + 18, 194, cw - 36, 60, None, r=3, line=c, lw=2); text(s, x + 18, 194, cw - 36, 60, a, px=33, col=c, al='c', an='m')
    box(s, x + 18, 270, cw - 36, 164, c, r=5)
    text(s, x + 18, 276, cw - 36, 164, [[*num(v), (u, {'px': 76, 'f': 'Pretendard', 'sp': 0})]], px=138, col=BG, wt=700, al='c', an='m', sp=-.07, lh=.9, f=MONO)
    text(s, x + 18, 446, cw - 36, 92, [[(n, {'px': 70, 'f': MONO, 'sp': -.05}), ('  지난해보다', {'px': 30})]], col=c, wt=700, al='c', an='m', lh=.9)
for k, (c, v, u, a) in enumerate([(MAUVE, '80', '%', '영업이익률. 지난해 47%'), (AMBER, '98.7', '조', '순현금. 석 달 전 69.4조'), (TEAL, '15.8', '조', '차입금. 석 달 전 18.6조')]):
    x = x0 + k * (cw + g); box(s, x, 580, cw, 372, BG, r=4, line=c, lw=3)
    text(s, x + 18, 604, cw - 36, 200, [[*num(v), (u, {'px': 84, 'f': MONO if u == '%' else 'Pretendard', 'sp': 0})]], px=156, col=c, wt=700, al='c', an='m', sp=-.07, lh=.9, f=MONO)
    box(s, x + 18, 824, cw - 36, 110, c, r=5); text(s, x + 18, 824, cw - 36, 110, a, px=34, col=BG, wt=500, al='c', an='m')

# 2 수면: 흔한 말, 잰 값, 뜻을 한 줄에
s = page(2, '잠과 기억', '잠에 대한 네 가지 말을 잰 값으로 본다', ['근거: Cajochen 2024(369명, 6,064주기), Kishi 2017과 Garg 2026(단계의 몫), Lee·Wilson 2002(쥐), USC 치대 위키(렘수면 횟수, 2차 자료)'], sub='흔히 하는 말과 실제로 잰 값은 조금씩 다르다')
box(s, 622, 208, 612, 744, PANEL, r=20, line='#3f7263', lw=3)
text(s, 102, 236, 460, 40, '흔히 하는 말', px=31, col=DIM, wt=700); text(s, 672, 236, 500, 40, '잰 값', px=31, col=WHITE, wt=700); text(s, 1316, 236, 500, 40, '그래서', px=31, col=CYAN, wt=700)
rows = [('한 주기는 90분이다', ['잠은 90분씩 끊긴다고', '알려져 있다'], '96분', ['가운데값.', '첫 주기는 더 짧다'], '90분은 어림값이다', ['하룻밤 안에서도', '주기마다 길이가 다르다']),
        ('밤새 깊이 잔다', ['오래 자면 깊은 잠도', '그만큼 는다고 여긴다'], '13~28%', ['하룻밤에서', '깊은 잠의 몫'], '깊은 잠은 앞쪽에 몰린다', ['첫 두 주기에 많고', '새벽으로 갈수록 준다']),
        ('자는 뇌는 쉰다', ['불을 끈 방처럼', '멈춘다고 여긴다'], '약 20배', ['낮의 차례를 되풀이하는', '빠르기(쥐)'], '낮의 일을 다시 돌린다', ['깊은 잠에서 해마 세포가', '같은 차례로 켜진다']),
        ('꿈은 새벽에 한 번 꾼다', ['아침에 떠오르는 꿈은', '하나뿐일 때가 많다'], '4~6번', ['하룻밤에', '렘수면이 오는 횟수'], '밤새 여러 번 온다', ['꿈이 잦은 렘수면은', '밤 뒤쪽에 많다'])]
for i, (a, al_, v, vl, b, bl) in enumerate(rows):
    y = 306 + i * 160
    if i:
        for x, w in ((102, 464), (664, 528), (1316, 530)): box(s, x, y - 14, w, 2, LINE)
    text(s, 102, y + 6, 480, 40, a, px=31, col='#c9d4d3', wt=700); text(s, 102, y + 52, 480, 70, al_, px=24, col=DIM, lh=1.18)
    text(s, 672, y + 14, 300, 100, v, px=60, col=CYAN, wt=700, an='m', lh=1, sp=-.045); text(s, 944, y + 14, 280, 100, vl, px=25, col='#d5dedd', an='m', lh=1.18)
    text(s, 1262, y + 20, 30, 80, '›', px=48, col=CYAN, an='m'); text(s, 1316, y + 6, 540, 40, b, px=31, col=CYAN, wt=700); text(s, 1316, y + 52, 540, 70, bl, px=24, col='#d5dedd', lh=1.18)

# 3 버스: 해마다 벌어지는 두 점선. 마지막 칸만 밝힌다
s = page(3, '지어낸 예: 한빛시 노선 개편', '노선을 고치면 적자가 덜 는다', ['지어낸 예. 도시와 숫자 모두 지어낸 것이다. 운영비는 해마다 3% 오른다고 보았다.', '세로 눈금은 300억에서 시작하는 곧은 자라 기울기를 견줄 수 있다.'], sub='그대로 둘 때와 고쳤을 때의 한 해 적자, 억 원')
box(s, 78, 208, 1764, 744, WARM, line='#26493f', lw=2)
yr, a, b = ['2027년', '2028년', '2029년', '2030년'], [364.7, 390.9, 417.4, 444.4], [334.8, 346.9, 361.6, 378.8]
for x, c, t in ((190, AMBER, '그대로 둘 때'), (420, CYAN, '고쳤을 때')): box(s, x, 243, 20, 20, c, SH.OVAL); text(s, x + 32, 230, 220, 44, t, px=27, col=c, wt=600, an='m')
X, WW, T0, T1 = 170, 1290, 296, 846; k = WW / 4
for i in range(4): box(s, X + k * i + 13, 284, k - 26, 640, '#17303a' if i == 3 else '#16201d')
d = CategoryChartData(number_format='0'); d.categories = yr; d.add_series('그대로 둘 때', a); d.add_series('고쳤을 때', b)
c = s.shapes.add_chart(CT.LINE_MARKERS, E(X), E(T0), E(WW), E(T1 - T0), d).chart
c.has_legend = c.has_title = False; v, ax = c.value_axis, c.category_axis
v.visible = ax.visible = v.has_major_gridlines = False; v.minimum_scale, v.maximum_scale, v.major_unit = 300, 465, 165
for q, col, pos in zip(c.plots[0].series, (AMBER, CYAN), (LP.ABOVE, LP.BELOW)):
    q.smooth = False; q.format.line.color.rgb, q.format.line.width, q.format.line.dash_style = C(col), Pt(1.75), MSO_LINE.ROUND_DOT
    m = q.marker; m.style, m.size = MK.CIRCLE, 13; m.format.fill.solid(); m.format.fill.fore_color.rgb = C(col); m.format.line.fill.background()
    l = q.data_labels; l.show_value, l.position, l.number_format, l.number_format_is_linked = True, pos, '0', False
    l.font.size, l.font.bold, l.font.color.rgb, l.font.name = Pt(16), True, C(WHITE), 'Pretendard'
pa = c._chartSpace.find('.//' + qn('c:plotArea')); o = pa.find(qn('c:layout'))
if o is not None: pa.remove(o)
pa.insert(0, etree.fromstring('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))
Y = lambda q: T1 - (T1 - T0) * (q - 300) / 165
for i in range(4):
    mid, last = (Y(a[i]) + Y(b[i])) / 2, i == 3; cx = X + k * (i + .5)
    box(s, cx - 60, mid - 25, 120, 50, AMBER if last else '#000000', r=8, line=AMBER, lw=3)
    text(s, cx - 60, mid - 25, 120, 50, f'{a[i]-b[i]:.0f}억', px=26, col=BG if last else AMBER, wt=700, al='c', an='m', f=MONO)
    if last: box(s, cx - 118, 866, 236, 46, '#000000', r=8, line=MAUVE, lw=3)
    text(s, cx - 118, 866, 236, 46, yr[i], px=27, col=MAUVE if last else '#aab6b4', wt=700 if last else 400, al='c', an='m')
for y, c_, t, l, h in ((330, AMBER, '195억', ['네 해 동안 덜 나는', '적자를 모두 더한 값'], 230), (640, CYAN, '180억', ['고치는 데 처음', '한 번 드는 돈'], 212)):
    box(s, 1500, y + 10, 22, h, c_)
    box(s, 1552, y + 10, 262, 100, '#000000', r=10, line=c_, lw=4); text(s, 1552, y + 10, 262, 100, t, px=54, col=c_, wt=700, al='c', an='m', f=MONO, sp=-.05)
    text(s, 1554, y + 126, 270, 80, l, px=26, col='#d5dedd', lh=1.2)
P.save(__file__.replace('make.py', 'demo.pptx'))
