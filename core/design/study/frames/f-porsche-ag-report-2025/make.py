#!/usr/bin/env python3
"""f-porsche-ag-report-2025: 흰 세로 쪽, 검은 글, 빨강은 줄에만. 같은 틀로 내용이 다른 석 장. python3 make.py"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree

W, H = 7.78, 10.0   # 원본과 같은 세로 판형 (595×765pt)
WHT, INK, RED, CELL, MID = 'FFFFFF', '000000', 'D5001C', 'F1F1F1', '6E6E6D'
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


def page(n, crumb):
    s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill=WHT)
    text(s, 3.8, 95.6, 10, 2.4, str(n), size=11, color=INK)
    text(s, 46, 96.2, 50, 2, [[('지어낸 보고서  ', 6.5, INK, 'Pretendard ExtraBold'), (crumb, 6.5, INK, 'Pretendard')]])
    return s
def title(s, lines):
    """굵은 제목, 줄마다 글자 폭만큼 빨간 밑줄"""
    for i, t in enumerate(lines):
        text(s, 3.8, 2.6 + i * 4.0, 92, 3.6, t, size=17, face='Pretendard ExtraBold', anchor=MSO_ANCHOR.MIDDLE)
        box(s, 3.8, 6.1 + i * 4.0, 2.72 * len(t), 0.2, fill=RED)
def sub(s, x, y, t): text(s, x, y, 40, 2.2, t, size=9.5, face='Pretendard ExtraBold')
def para(s, x, y, w, t, h=20): text(s, x, y, w, h, t, size=8, sp=1.42)
def cap(s, x, y, w, t):
    text(s, x, y, w, 1.8, t, size=7.5, face='Pretendard ExtraBold'); box(s, x, y + 2.0, w, 0.09, fill=INK)
def rows(s, x, y, w, items, vmax):
    """줄 길이가 값이다. 올해만 빨강"""
    for i, (lab, v, txt, hot) in enumerate(items):
        yy = y + i * 3.3
        text(s, x, yy, 6, 2, lab, size=8, face='Pretendard ExtraBold', anchor=MSO_ANCHOR.MIDDLE)
        box(s, x + 6.5, yy + 0.92, (w - 27) * v / vmax, 0.16 if hot else 0.1, fill=RED if hot else INK)
        text(s, x + w - 20, yy, 20, 2, txt, size=8, face='Pretendard ExtraBold', align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    box(s, x, y + len(items) * 3.3 + 0.6, w, 0.07, fill=INK)
def table(s, x, y, w, heads, data, total=None, hot=1):
    r = [heads] + data + ([total] if total else [])
    gt = s.shapes.add_table(len(r), len(heads), X(x), Y(y), X(w), Y(1.75 * len(r))); tb = gt.table
    tp = gt._element.graphic.graphicData.tbl.tblPr; tp.set('firstRow', '0'); tp.set('bandRow', '0'); sid = tp.find(qn('a:tableStyleId'))
    if sid is not None: sid.text = '{2D5ABB26-0587-4C30-8999-92F81FD0307C}'
    tb.columns[0].width = X(w * 0.5)
    for j in range(1, len(heads)): tb.columns[j].width = X(w * 0.5 / (len(heads) - 1))
    for i, row in enumerate(r):
        tb.rows[i].height = Y(1.75)
        for j, v in enumerate(row):
            c = tb.cell(i, j); c.margin_top = c.margin_bottom = 0; c.margin_left = c.margin_right = Inches(0.03)
            c.fill.solid(); c.fill.fore_color.rgb = rgb(CELL if (j == hot and 0 < i) else WHT)
            tf = c.text_frame; tf.text = v; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT; c.vertical_anchor = MSO_ANCHOR.MIDDLE
            last = total and i == len(r) - 1
            font(p.runs[0], 6.5 if i == 0 else 8, INK, 'Pretendard ExtraBold' if (last or (i == 0 and j > 0)) else 'Pretendard')
            tcPr = c._tc.get_or_add_tcPr()
            for side in ('a:lnL', 'a:lnR', 'a:lnT'):
                ln = etree.SubElement(tcPr, qn(side)); ln.set('w', '0'); etree.SubElement(ln, qn('a:noFill'))
            ln = etree.SubElement(tcPr, qn('a:lnB')); ln.set('w', str(Pt(1.5 if last else (1.0 if i == 0 and j == hot else 0.5)))); sf = etree.SubElement(ln, qn('a:solidFill'))
            etree.SubElement(sf, qn('a:srgbClr')).set('val', RED if (i == 0 and j == hot) else INK)
            for e in list(tcPr):
                if e.tag == qn('a:solidFill'): tcPr.remove(e); tcPr.append(e)
def ring(s, x, y, d, parts, mid):
    """가는 고리 그래프(진짜 차트). 조각 사이는 흰 틈, 이름표는 바깥 글상자"""
    cd = CategoryChartData(); cd.categories = [p[0] for p in parts]; cd.add_series('몫', [p[1] for p in parts])
    gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, X(x), Y(y), X(d), Y(d * W / H), cd); ch = gf.chart; ch.has_legend = False; ch.has_title = False
    pl = ch.plots[0]; pl.has_data_labels = False
    dn = ch._chartSpace.xpath('.//c:doughnutChart')[0]
    hs = dn.find(qn('c:holeSize'))
    if hs is None: hs = etree.SubElement(dn, qn('c:holeSize'))
    hs.set('val', '88')
    for i in range(len(parts)):
        pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(RED); pt.format.line.color.rgb = rgb(WHT); pt.format.line.width = Pt(3)
    text(s, x, y, d, d * W / H, mid, size=9, face='Pretendard ExtraBold', align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
def tag(s, x, y, big, small, right=False):
    text(s, x, y, 14, 4.6, [[(big, 9, INK, 'Pretendard ExtraBold')], [(small, 6.5, INK, 'Pretendard')]], align=PP_ALIGN.RIGHT if right else PP_ALIGN.LEFT, sp=1.1)

# ───────── 1장 장 여는 쪽: 가득 찬 그림 자리 위에 비치는 칸 셋 (실적, 지어낸 예)
s = prs.slides.add_slide(prs.slide_layouts[6])
b = box(s, 0, 0, 100, 100, fill='013C66'); b.fill.gradient(); b.fill.gradient_angle = 270; st = b.fill.gradient_stops
st[0].color.rgb = rgb('013C66'); st[0].position = 0; st[1].color.rgb = rgb('9FC0DA'); st[1].position = 1
b = box(s, 0, 66, 100, 34, fill='7A1A22'); b.fill.gradient(); b.fill.gradient_angle = 270; st = b.fill.gradient_stops
st[0].color.rgb = rgb('B8B0A8'); st[0].position = 0; st[1].color.rgb = rgb('5A0E18'); st[1].position = 1
text(s, 3.8, 6.6, 60, 2, '2 0 2 6 년   3 분 기', size=8, color=WHT, face='Pretendard ExtraBold')
for i, (num, unit, capt) in enumerate([('18.6', ' 조 원', ['매 출', '지 어 낸   예']), ('4.2', ' 조 원', ['영 업 이 익']), ('22.6', ' %', ['영 업 이 익 률'])]):
    x = 3.8 + i * 30.2
    t = box(s, x, 9.3, 28.3, 17.2, fill=WHT, line='FFFFFF', lw=0.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE); t.adjustments[0] = 0.07
    c = t._element.spPr.find(qn('a:solidFill')).find(qn('a:srgbClr')); etree.SubElement(c, qn('a:alpha')).set('val', '16000')
    text(s, x + 2.6, 11, 25, 7, [[(num, 30, WHT, 'Pretendard Light'), (unit, 15, WHT, 'Pretendard Light')]], anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 2.6, 21.6, 25, 4, capt, size=6.5, color=WHT, face='Pretendard ExtraBold', sp=1.2)
text(s, 6.4, 27.6, 40, 3, '¹  지어낸 회사의 지어낸 숫자다', size=6, color=WHT)
text(s, 3.8, 95.6, 10, 2.4, '88', size=11, color=WHT)
text(s, 8.4, 96.1, 80, 2, '사진 자리: 원본은 화면을 가득 채운 사진이고 여기서는 하늘과 땅 두 그라데이션으로 대신했다', size=6, color=WHT)

# ───────── 2장 본문 쪽: 고리 그래프, 줄 길이 견주기, 표 (제안: 버스 노선, 지어낸 예)
s = page(104, '새벌시 버스 노선 개편안')
title(s, ['노선 개편안과 예상되는', '이용의 변화'])
sub(s, 10.6, 24.6, '지금의 이용')
para(s, 10.6, 27.8, 37, '새벌시는 지어낸 도시다. 하루 42만 명이 버스를 타고 그 가운데 18만 명이 한 번 넘게 갈아탄다. 갈아타는 사람의 절반은 구도심과 항구 사이를 오간다. 아래 숫자는 모두 지어낸 예다.')
cap(s, 10.6, 41, 38.5, '갈아타는 사람이 가는 곳¹')
ring(s, 21.5, 45.4, 16.6, [('구도심과 항구', 50), ('대학과 역', 22), ('강변', 16), ('그 밖', 12)], '2026')
tag(s, 39.5, 47.5, '50%', '구도심과 항구'); tag(s, 39.5, 57, '22%', '대학과 역'); tag(s, 6.5, 57, '16%', '강변', right=True); tag(s, 6.5, 47.5, '12%', '그 밖', right=True)
text(s, 10.6, 64.4, 38, 2, '¹  하루 18만 명 기준, 지어낸 예', size=6)
cap(s, 10.6, 70.5, 38.5, '하루에 갈아타는 사람')
rows(s, 10.6, 74.6, 38.5, [('개편 뒤', 9, '9만 명', True), ('2026', 18, '18만 명', False), ('2025', 17.6, '17.6만 명', False)], 18)
para(s, 51, 24.6, 42, '간선 셋을 곧게 펴고 순환선 하나를 새로 놓으면 한 번에 가는 사람이 9만 명 늘어난다. 겹치는 노선 일곱은 셋으로 합친다.\n\n손해를 보는 곳도 있다. 강변 3동과 산마루 1동은 배차 간격이 8분에서 12분으로 늘어난다. 두 곳에는 순환선 정류장을 하나씩 더 둔다.', h=24)
sub(s, 51, 51.2, '노선별 하루 이용객')
table(s, 51, 55, 38.5, ['천 명', '개편 뒤', '2026'], [['1번 시청~항구', '64', '52'], ['4번 대학~역', '48', '41'], ['7번 순환선', '37', '0'], ['9번 강변', '29', '33'], ['합친 세 노선', '71', '86']], total=['모두', '249', '212'])
para(s, 51, 71, 42, '7번 순환선은 새로 놓는 노선이라 2026년 값이 없다. 합친 세 노선은 일곱 노선의 이용객을 더한 값과 견주었다.', h=10)

# ───────── 3장 차례를 닮은 쪽: 큰 숫자 목록과 줄 길이 견주기 (설명: 잠과 기억)
s = page(98, '잠과 기억')
title(s, ['잠과 기억'])
for i, (n, a, bs) in enumerate([('1', '깨어 있을 때', ['해마가 하루의 일을 임시로 적는다']), ('2', '얕은 잠', ['수면 방추가 1초에 12~15번 나타난다', '해마와 대뇌피질이 때를 맞춘다']), ('3', '깊은 잠', ['느린 뇌파에 맞춰 해마가 낮의 일을 다시 튼다', '밤의 앞쪽 두 주기에 몰린다']), ('4', '렘수면', ['밤의 뒤쪽으로 갈수록 길어진다']), ('5', '다음 날', ['대뇌피질에 옮겨진 기억이 오래 남는다'])]):
    y = 14 + i * 9.4
    text(s, 10.6, y, 8, 4, n, size=20, face='Pretendard Light', anchor=MSO_ANCHOR.MIDDLE)
    text(s, 18.6, y + 0.9, 30, 2.4, a, size=8.5, face='Pretendard ExtraBold', anchor=MSO_ANCHOR.MIDDLE)
    text(s, 18.6, y + 3.6, 30, 5, bs, size=7, sp=1.35)
sub(s, 51, 14.9, '하룻밤의 짜임')
para(s, 51, 18.2, 42, '어른의 잠은 90분쯤 되는 주기가 네다섯 번 되풀이된다. 깊은 잠은 앞의 두 주기에 많고 렘수면은 새벽으로 갈수록 길어진다. 아래 값은 교과서의 어림값이고 사람과 나이에 따라 다르다.', h=14)
cap(s, 51, 33, 42, '단계별 비중 (하룻밤, 어림값)')
rows(s, 51, 37, 42, [('깊은 잠', 20, '20%쯤', True), ('얕은 잠 2', 50, '50%쯤', False), ('렘수면', 25, '25%쯤', False), ('얕은 잠 1', 5, '5%쯤', False)], 50)
sub(s, 51, 56.5, '주기마다 달라지는 것')
table(s, 51, 60.3, 42, ['분, 어림값', '깊은 잠', '렘수면'], [['1주기', '40', '5'], ['2주기', '30', '15'], ['3주기', '15', '25'], ['4주기', '5', '30'], ['5주기', '0', '35']])
prs.save('demo.pptx')
