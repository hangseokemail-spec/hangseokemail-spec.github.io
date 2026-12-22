#!/usr/bin/env python3
"""f-porsche-se-pitch: 옅은 풀빛 바탕 + 민트 한 색. 같은 틀로 내용이 다른 석 장. python3 make.py"""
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
BG, INK, MINT, TEAL, GREY, CARD, TEALTXT = 'F0F7F0', '141414', '00FFD7', '405960', 'A6A6A6', 'FFFFFF', '10787A'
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

def blob(s):
    """왼쪽 위 민트 번짐: 화면 밖에 반쯤 걸친 타원, 가장자리 흐림"""
    b = box(s, -14, -22, 38, 62, fill=MINT, shape=MSO_SHAPE.OVAL)
    b.fill.gradient(); b.fill.gradient_angle = 315
    st = b.fill.gradient_stops; st[0].color.rgb = rgb('1CFED8'); st[0].position = 0; st[1].color.rgb = rgb(BG); st[1].position = 1
    sp = b._element.spPr; ef = etree.SubElement(sp, qn('a:effectLst')); etree.SubElement(ef, qn('a:softEdge')).set('rad', str(Inches(0.9)))

def frame(n, title, mark=('가람', '지주'), foot=('2026년 12월', '가람 지주', '지어낸 예'), with_blob=False, note=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    box(s, 0, 0, 100, 100, fill=BG)
    if with_blob: blob(s)
    text(s, 4.8, 8.2, 82, 13, title, size=30, face='Pretendard Light', sp=0.95)
    text(s, 80, 3.3, 17.6, 3.4, [[(mark[0], 15, INK, 'Pretendard ExtraBold'), (' ' + mark[1], 15, GREY, 'Pretendard ExtraBold')]], align=PP_ALIGN.RIGHT)
    for t, x in zip(foot, (5.0, 15.4, 23.3)): text(s, x, 94.4, 12, 2.4, t, size=8)
    text(s, 92, 94.4, 5.7, 2.4, str(n), size=8, align=PP_ALIGN.RIGHT)
    if note: text(s, 4.8, 87.4, 86, 4, note, size=7, sp=1.1)
    return s

def figure(s, cx, y, pre, num, unit, label, under=False, w=26):
    """큰 숫자 하나: 앞 단위 22pt, 숫자 54pt 가는 글씨, 뒤 단위 22pt. under면 숫자 아래 민트 줄"""
    text(s, cx - w / 2, y, w, 12.4, [[(pre, 22), (num, 54, INK, 'Pretendard Light'), (unit, 22)]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM)
    if under:
        uw = 2.2 + 2.25 * len(num) + 1.7 * (len(pre) + len(unit))
        box(s, cx - uw / 2, y + 10.55, uw, 0.62, fill=MINT)
    text(s, cx - w / 2, y + 13.6, w, 8, label, size=15, align=PP_ALIGN.CENTER, sp=1.0)

def chart_style(ch, size=10):
    ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(size); ch.font.name = 'Pretendard'; ch.font.color.rgb = rgb(INK)
    va, ca = ch.value_axis, ch.category_axis
    va.visible = False; va.has_major_gridlines = False
    ca.format.line.color.rgb = rgb(INK); ca.format.line.width = Pt(1); ca.has_major_gridlines = False
    from pptx.enum.chart import XL_TICK_MARK
    ca.major_tick_mark = XL_TICK_MARK.NONE
    return ch

# ───────── 1장 실적: 숫자 일곱 (왼쪽 셋은 밑줄, 세로줄, 오른쪽 넷)
s = frame(1, '2026년 3분기 핵심 숫자', note='¹ 지어낸 회사의 지어낸 숫자다. 틀을 보이려는 예이며 실제 회사의 실적이 아니다. 괄호 안은 한 해 전 같은 분기의 값.')
for (pre, num, unit, lab), y in zip([('', '4.2', '조 원', ['영업이익¹', '(2025년 3분기 2.9조 원)']), ('', '-0.6', '조 원', ['환율 손익', '(2025년 3분기 0.3조 원)']), ('', '7.8', '조 원', ['순차입금', '(2025년 말 9.1조 원)'])], (16.0, 39.5, 63.0)):
    figure(s, 19.6, y, pre, num, unit, lab, under=True)
rule(s, 34.8, 23, 34.8, 79, lw=1.5)
for (num, unit, lab), (cx, y) in zip([('18.6', '조 원', ['매출', '(2025년 3분기 14.1조 원)']), ('1,200', '원', ['한 주에 주는 배당', '(2025년 1,000원)']), ('37', '%', ['서버용 제품 비중', '(2025년 31%)']), ('22.6', '%', ['영업이익률', '(2025년 3분기 20.6%)'])], [(48, 23.5), (76.5, 23.5), (48, 56.5), (76.5, 56.5)]):
    figure(s, cx, y, '', num, unit, lab)

# ───────── 2장 제안: 폭포 차트(진짜 차트 개체) + 오른쪽 위 결론 숫자
s = frame(2, ['노선을 고치면 하루 이용객 42만 명 가운데', '9만 명이 갈아타지 않고 간다'], foot=('2026년 12월', '새벌시 교통과', '지어낸 예'), note='¹ 새벌시는 지어낸 도시이고 숫자도 지어낸 것이다. 받침 줄은 투명한 계열로 띄웠다. 차트를 눌러 값을 고칠 수 있다.')
text(s, 5.2, 24.4, 40, 3.4, '(만 명, 하루, 지어낸 예)', size=14)
cats = ['지금\n갈아타는 사람', '간선 3개\n곧게 펴기', '순환선\n새로 놓기', '겹치는 노선\n7개 합치기', '배차 간격\n늘어난 곳', '개편 뒤\n갈아타는 사람']
base = [0, 13.5, 9.9, 6.8, 6.8, 0]; tot = [18.0, 0, 0, 0, 0, 9.0]; down = [0, 4.5, 3.6, 3.1, 0, 0]; up = [0, 0, 0, 0, 2.2, 0]
cd = CategoryChartData(); cd.categories = cats
for nm, v in (('받침', base), ('합계', tot), ('줄어듦', down), ('늘어남', up)): cd.add_series(nm, v)
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, X(8), Y(29), X(72), Y(56), cd); ch = chart_style(gf.chart, 11)
pl = ch.plots[0]; pl.gap_width = 150; pl.overlap = 100
for ser, col in zip(pl.series, (None, MINT, TEAL, GREY)):
    if col is None: ser.format.fill.background(); ser.format.line.fill.background()
    else: ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(col); ser.format.line.color.rgb = rgb(INK); ser.format.line.width = Pt(0.75)
for ser, fmt, col in zip(list(pl.series)[1:], ('0;;', '"-"0.0;;', '"+"0.0;;'), (INK, 'FFFFFF', INK)):
    dl = ser.data_labels; dl.show_value = True; dl.number_format = fmt; dl.number_format_is_linked = False   # 0은 안 보이게
    dl.font.size = Pt(15); dl.font.color.rgb = rgb(col); dl.font.name = 'Pretendard'; dl.position = XL_LABEL_POSITION.CENTER
text(s, 80.5, 27.5, 16, 7, [[('절반', 30, INK, 'Pretendard Light')]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM)
box(s, 83.4, 34.3, 10.2, 0.62, fill=MINT)
text(s, 80.5, 36.2, 16, 8, ['갈아타는 사람이', '18만에서 9만으로'], size=15, align=PP_ALIGN.CENTER)
rule(s, 88.5, 45, 88.5, 60, lw=0.75, dash=True)

# ───────── 3장 설명: 흰 카드 셋이 서로 물린 고리 (왼쪽 위 민트 번짐)
s = frame(3, ['잠든 사이 기억은', '세 곳을 돌며 굳는다'], foot=('2026년 12월', '수면과 기억', '교과서 어림값'), with_blob=True)
cards = [(39.2, 7.0, 32, 34.6), (7.4, 48.4, 33, 33.8), (61, 57.4, 34, 33.6)]
for x, y, w, h in cards: box(s, x, y, w, h, fill=CARD)
def card_head(x, y, a, b): text(s, x + 1.6, y + 2.4, 29, 7, [[(a, 15, TEALTXT)], [(b, 14, INK)]], sp=1.0)
def mini(x, y, w, h, cats, vals, hot, bar=True):
    cd = CategoryChartData(); cd.categories = cats; cd.add_series('값', vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, X(x), Y(y), X(w), Y(h), cd); ch = chart_style(gf.chart, 9); pl = ch.plots[0]; pl.gap_width = 140 if bar else 500
    ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(CARD if bar else INK); ser.format.line.color.rgb = rgb(INK); ser.format.line.width = Pt(0.75)
    for i in hot:
        pt = ser.points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(MINT)
        if not bar: pt.format.line.color.rgb = rgb(MINT)
    pl.has_data_labels = bar
    if bar: pl.data_labels.font.size = Pt(9); pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END; pl.data_labels.number_format = '0'; pl.data_labels.number_format_is_linked = False
x, y, w, h = cards[0]; card_head(x, y, '깊은 잠은 밤의 앞쪽에 몰린다', '(주기마다 깊은 잠의 분, 어림값)')
mini(x + 2, y + 11.5, 26, 22, ['1주기', '2주기', '3주기', '4주기', '5주기'], [40, 30, 15, 5, 0], [0, 1], bar=False)
x, y, w, h = cards[1]; card_head(x, y, '해마가 낮의 일을 되풀이한다', '(하룻밤 잠의 단계별 비중 %, 어른)')
mini(x + 3, y + 11, 26, 22, ['얕은 잠 1', '얕은 잠 2', '깊은 잠', '렘수면'], [5, 50, 20, 25], [2])
x, y, w, h = cards[2]; card_head(x, y, '대뇌피질에 옮겨져 오래 남는다', '(느린 뇌파 · 수면 방추 · 해마 물결이 겹칠 때)')
text(s, x + 1.6, y + 12.5, 31, 19, ['→ 느린 뇌파: 1초에 한 번쯤, 대뇌피질이 만든다', '→ 수면 방추: 1초에 12~15번, 시상이 만든다', '→ 해마 물결: 낮의 활동을 빠르게 다시 튼다', '→ 셋의 때가 맞으면 기억이 옮겨 간다'], size=12, sp=1.25)
# 고리 화살표 셋 (양쪽 화살촉)
for (x1, y1, x2, y2) in [(41, 34, 34, 60), (61, 37, 65.5, 58.5), (40, 79, 60, 79)]:
    c = s.shapes.add_connector(MSO_CONNECTOR.CURVE, X(x1), Y(y1), X(x2), Y(y2)); c.line.color.rgb = rgb(INK); c.line.width = Pt(1.25)
    ln = c.line._get_or_add_ln()
    for tag in ('a:headEnd', 'a:tailEnd'): etree.SubElement(ln, qn(tag)).set('type', 'arrow')
prs.save('demo.pptx')
