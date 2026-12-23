#!/usr/bin/env python3
"""f-puma-report-2025: 검정·흰색·남색 위에 연보라와 분홍. 같은 틀로 내용이 다른 석 장. python3 make.py"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree

W, H = 13.333, 7.5
BLK, WHT, IND, LIL, PINK, GREY, INK = '010101', 'FFFFFF', '1E1777', 'C59FFF', 'FF007B', 'EAEAEA', '010101'
rgb = lambda h: RGBColor.from_string(h)
X = lambda p: Inches(W * p / 100)
Y = lambda p: Inches(H * p / 100)

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(W), Inches(H)

def font(run, size, color=INK, face='Pretendard Light', bold=False):
    f = run.font; f.size = Pt(size); f.bold = bold; f.color.rgb = rgb(color); f.name = face
    rp = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        e = rp.find(qn(tag))
        if e is None: e = etree.SubElement(rp, qn(tag))
        e.set('typeface', face)

def text(s, x, y, w, h, lines, size=15, color=INK, face='Pretendard', align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, sp=1.0):
    """lines: 글줄 목록. 한 줄은 문자열이거나 [(글, 크기, 색, 글꼴)…]"""
    tb = s.shapes.add_textbox(X(x), Y(y), X(w), Y(h)); tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = anchor
    for i, ln in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align; p.line_spacing = sp
        for part in ([(ln, size, color, face)] if isinstance(ln, str) else ln):
            t, sz, c, fc = (list(part) + [None] * 3)[:4]
            r = p.add_run(); r.text = t; font(r, sz or size, c or color, fc or face)
    return tb

def box(s, x, y, w, h, fill=None, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE):
    b = s.shapes.add_shape(shape, X(x), Y(y), X(w), Y(h))
    st = b._element.find(qn('p:style'))
    if st is not None: b._element.remove(st)   # 테마 그림자와 테두리를 뗀다
    if fill: b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
    else: b.fill.background()
    if line: b.line.color.rgb = rgb(line); b.line.width = Pt(lw)
    else: b.line.fill.background()
    return b

def rule(s, x1, y1, x2, y2, color=INK, lw=1.0, arrow=False, dash=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, X(x1), Y(y1), X(x2), Y(y2)); c.line.color.rgb = rgb(color); c.line.width = Pt(lw)
    ln = c.line._get_or_add_ln()
    if dash: etree.SubElement(ln, qn('a:prstDash')).set('val', 'sysDot')
    if arrow:
        for tag in ('a:headEnd', 'a:tailEnd'): etree.SubElement(ln, qn(tag)).set('type', 'arrow')
    return c

def chart_style(ch, size=10):
    ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(size); ch.font.name = 'Pretendard'; ch.font.color.rgb = rgb(INK)
    va, ca = ch.value_axis, ch.category_axis
    va.visible = False; va.has_major_gridlines = False
    ca.format.line.color.rgb = rgb(INK); ca.format.line.width = Pt(1); ca.has_major_gridlines = False
    from pptx.enum.chart import XL_TICK_MARK
    ca.major_tick_mark = XL_TICK_MARK.NONE
    return ch


def grad(shape, stops, angle=0):
    """여러 색 그라데이션(왼쪽에서 오른쪽). stops: [(위치 0~100, 색)]"""
    shape.fill.gradient(); shape.fill.gradient_angle = angle
    gs = shape.fill._fill._gradFill if hasattr(shape.fill._fill, '_gradFill') else shape._element.spPr.find(qn('a:gradFill'))
    lst = gs.find(qn('a:gsLst'))
    for g in list(lst): lst.remove(g)
    for pos, col in stops:
        g = etree.SubElement(lst, qn('a:gs')); g.set('pos', str(int(pos * 1000))); etree.SubElement(g, qn('a:srgbClr')).set('val', col)

def soft(shape, inch):
    ef = etree.SubElement(shape._element.spPr, qn('a:effectLst')); etree.SubElement(ef, qn('a:softEdge')).set('rad', str(Inches(inch)))

def alpha(shape, pct):
    c = shape._element.spPr.find(qn('a:solidFill')).find(qn('a:srgbClr')); etree.SubElement(c, qn('a:alpha')).set('val', str(pct * 1000))

def topbar(s, label, dark=True):
    box(s, 0, 0, 100, 8.7, fill=BLK)
    for i in range(3): box(s, 2.6, 3.4 + i * 0.75 if i < 2 else 3.4 + 0.75, 1.9, 0.22, fill=WHT)
    text(s, 30, 2.4, 40, 4, label, size=13, color=WHT, face='Pretendard ExtraBold', align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 78, 2.4, 19.4, 4, '지어낸 예  ·  2026', size=11, color=WHT, face='Pretendard SemiBold', align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

def duotone(s, x, y, w, h, seed=1):
    """사진 대신: 남색 바탕에 분홍과 연보라 덩어리를 겹쳐 적외선 사진의 두 색 느낌만 낸다"""
    import random; r = random.Random(seed)
    box(s, x, y, w, h, fill=IND)
    cx = x
    while cx < x + w - 0.04 * w:   # 기운 띠를 왼쪽부터 채운다. 폭과 색과 짙기가 띠마다 다르다
        bw = min(r.choice([.05, .09, .14, .2]) * w, x + w - cx)
        col, al = r.choice([(PINK, 85), (PINK, 55), (LIL, 60), (IND, 0), (PINK, 30), (LIL, 30)])
        if al:
            b = box(s, cx, y, bw, h, fill=col, shape=MSO_SHAPE.PARALLELOGRAM); alpha(b, al)
        cx += bw * 0.82

# ───────── 1장 큰 무대: 검은 띠의 연보라 제목 + 두 색 그림 위로 걸친 큰 숫자 (실적)
s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill=BLK); topbar(s, '연차 보고 2026')
duotone(s, 0, 50, 100, 50, seed=4)
text(s, 2.6, 15, 70, 30, ['한 해의 숫자', '네 가지'], size=66, color=LIL, face='Pretendard Black', sp=0.92)
text(s, 62, 17.5, 35, 24, ['매출은 줄었고 재고는 더 빨리 줄었다.', '숫자는 모두 지어낸 예다.'], size=16, color=WHT, face='Pretendard SemiBold', sp=1.25)
for i, (num, lab) in enumerate([('7.3조', '매출'), ('-13%', '한 해 전보다'), ('48.5%', '판관비 비율'), ('-0.6조', '순손익')]):
    text(s, 2.6 + i * 24.2, 56, 23, 20, num, size=54, color=WHT, face='Pretendard Black', anchor=MSO_ANCHOR.BOTTOM)
    text(s, 2.9 + i * 24.2, 77.5, 23, 5, lab, size=18, color=WHT, face='Pretendard ExtraBold')
    if i: box(s, 2.6 + i * 24.2 - 1.3, 60, 0.12, 22, fill=WHT)

# ───────── 2장 읽는 쪽: 흰 바탕, 그라데이션 띠, 굵은 검은 줄 아래 차트(마지막 막대만 분홍) (제안)
s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill=WHT); topbar(s, '새벌시 버스 노선 개편안')
g = box(s, 0, 8.7, 100, 9.6, fill=IND); grad(g, [(0, IND), (22, LIL), (48, LIL), (72, IND), (100, PINK)])
box(s, 0, 18.3, 17, 0.9, fill=LIL)
text(s, 2.6, 22.5, 60, 4, [[('처음', 10, INK, 'Pretendard ExtraBold'), ('   ›   제안   ›   ', 10, INK, 'Pretendard SemiBold'), ('갈아타는 사람', 10, PINK, 'Pretendard ExtraBold')]])
text(s, 2.6, 27.5, 60, 8, '갈아타는 사람이 절반으로 준다', size=30, face='Pretendard ExtraBold')
text(s, 2.6, 38.5, 33, 44, ['새벌시는 지어낸 도시다. 지금은 하루 42만 명이 버스를 타고 그 가운데 18만 명이 한 번 넘게 갈아탄다.', '', '간선 셋을 곧게 펴고 순환선을 하나 놓으면 갈아타는 사람은 9만 명으로 준다. 배차 간격이 늘어나는 곳은 두 곳이다.'], size=13, face='Pretendard Medium', sp=1.35)
box(s, 40, 39.2, 57.4, 0.45, fill=BLK)
text(s, 40, 41, 57, 4, '↗ 그림 1  갈아타는 사람 (만 명, 하루, 지어낸 예)', size=13, face='Pretendard ExtraBold')
cd = CategoryChartData(); cd.categories = ['2023', '2024', '2025', '2026', '개편 뒤']; cd.add_series('갈아타는 사람', [16.2, 17.1, 17.6, 18.0, 9.0])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, X(44), Y(47), X(48), Y(37), cd); ch = chart_style(gf.chart, 10); pl = ch.plots[0]; pl.gap_width = 400
ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(GREY)
pt = ser.points[4]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(PINK)
pl.has_data_labels = True; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END; pl.data_labels.font.size = Pt(10); pl.data_labels.number_format = '0.0'; pl.data_labels.number_format_is_linked = False
ch.category_axis.tick_labels.font.bold = True
text(s, 40, 86, 57, 6, '* 2023~2026년 값과 개편 뒤 값은 틀을 보이려고 지어냈다. 차트를 눌러 값을 고칠 수 있다.', size=10, face='Pretendard Medium')

# ───────── 3장 고르는 쪽: 검은 바탕, 굵은 줄글 목록과 동그란 화살표, 오른쪽 두 색 그림 (설명)
s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill=BLK); topbar(s, '잠과 기억')
g = box(s, 0, 8.7, 100, 0.9, fill=IND); grad(g, [(0, IND), (45, LIL), (75, IND), (100, PINK)])
rows = [('깨어 있을 때', '해마가 하루의 일을 임시로 적어 둔다'), ('얕은 잠', '수면 방추가 1초에 12~15번 나타난다'), ('깊은 잠', '느린 뇌파에 맞춰 해마가 낮의 일을 다시 튼다'), ('렘수면', '밤의 뒤쪽에 길어진다'), ('다음 날', '대뇌피질에 옮겨진 기억이 오래 남는다')]
for i, (a, b) in enumerate(rows):
    y = 14.5 + i * 15.2
    tb = text(s, 2.6, y, 26, 11, a, size=30, color=LIL if i == 2 else WHT, face='Pretendard ExtraBold', anchor=MSO_ANCHOR.MIDDLE)
    c = box(s, 29.5, y + 2.9, 3.0, 3.0 * W / H, fill=WHT, shape=MSO_SHAPE.OVAL)
    text(s, 29.5, y + 2.9, 3.0, 3.0 * W / H, '→', size=14, color=BLK, face='Pretendard ExtraBold', align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 35, y, 27, 11, b, size=13, color=WHT, face='Pretendard SemiBold', anchor=MSO_ANCHOR.MIDDLE, sp=1.2)
    box(s, 2.6, y + 12.6, 59.4, 0.3, fill=WHT)
duotone(s, 66, 14.5, 31.4, 46, seed=11)
text(s, 66, 64, 31.4, 8, ['깊은 잠은 밤의', '앞쪽에 몰린다'], size=22, color=WHT, face='Pretendard ExtraBold', sp=1.05)
text(s, 66, 78, 31.4, 14, '어른의 하룻밤에서 깊은 잠은 다섯 주기 가운데 앞의 두 주기에 대부분 나온다. 교과서의 어림값이다.', size=13, color=WHT, face='Pretendard SemiBold', sp=1.3)
prs.save('demo.pptx')
