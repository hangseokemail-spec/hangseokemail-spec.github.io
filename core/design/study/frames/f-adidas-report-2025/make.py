#!/usr/bin/env python3
"""f-adidas-report-2025: 검은 판의 크기 다른 타일과 흰 읽는 쪽. 같은 틀로 내용이 다른 석 장. python3 make.py"""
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
BLK, WHT, BLUE, SKY, DARK, INK = '010101', 'FFFFFF', '3995FC', '71A8C7', '242424', '010101'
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


SERIF = 'Noto Serif CJK KR'
def topbar(s, label):
    box(s, 0, 0, 100, 7.2, fill=BLK)
    box(s, 0, 0, 5.4, 7.2, fill=SKY)
    for i in range(3): box(s, 1.9, 2.5 + i * 0.95, 1.6, 0.25, fill=BLK)
    text(s, 6.6, 1.6, 20, 4, '가람', size=17, color=WHT, face='Pretendard ExtraBold', anchor=MSO_ANCHOR.MIDDLE)
    text(s, 35, 1.6, 30, 4, label, size=11, color=WHT, face='Pretendard Medium', align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    box(s, 0, 7.2, 37, 0.5, fill=SKY)

def tile(s, x, y, w, h, tint, head=None, label=None, num=None, sub=None, plus=True):
    """사진 자리: 색이 도는 어두운 그라데이션 타일. 가운데 명조 제목, 왼쪽 아래 밑줄 이름표, 오른쪽 아래 더하기 동그라미"""
    b = box(s, x, y, w, h, fill=tint, shape=MSO_SHAPE.ROUNDED_RECTANGLE); b.adjustments[0] = 0.018 * 100 / max(w, h * H / W)
    b.fill.gradient(); b.fill.gradient_angle = 300; st = b.fill.gradient_stops
    st[0].color.rgb = rgb(tint); st[0].position = 0; st[1].color.rgb = rgb('0A0A0C'); st[1].position = 1
    if num:
        text(s, x + 2.2, y + 3, w - 4, 9, num, size=34, color=WHT, face='Pretendard ExtraBold')
        if sub: text(s, x + 2.2, y + 12.6, w - 4, 8, sub, size=13, color=WHT, face='Pretendard SemiBold', sp=1.25)
    if head: text(s, x + 2, y + (4 if not num else 20), w - 4, h - (16 if not num else 34), head, size=24, color=WHT, face=SERIF, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, sp=1.0)
    if label:
        lw = min(1.35 * len(label) + 0.6, w - 8)
        text(s, x + 2.2, y + h - 8.4, w - 8, 4, label, size=13, color=WHT, face='Pretendard Medium')
        box(s, x + 2.2, y + h - 4.3, lw, 0.22, fill=WHT)
    if plus:
        d = 2.4; c = box(s, x + w - 2.2 - d, y + h - 4.2 - d * W / H * 0.6, d, d * W / H, line=WHT, lw=1, shape=MSO_SHAPE.OVAL)
        text(s, x + w - 2.2 - d, y + h - 4.2 - d * W / H * 0.6, d, d * W / H, '+', size=14, color=WHT, face='Pretendard Light', align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

def bluetile(s, x, y, w, h, lines):
    b = box(s, x, y, w, h, fill=BLUE, shape=MSO_SHAPE.ROUNDED_RECTANGLE); b.adjustments[0] = 0.018 * 100 / max(w, h * H / W)
    text(s, x + 2, y, w - 4, h, lines, size=17, color=WHT, face='Pretendard Medium', align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, sp=1.25)

def chip(s, x, y, t):
    w = 1.25 * len(t) + 3.2; b = box(s, x, y, w, 3.6, fill=SKY, shape=MSO_SHAPE.PARALLELOGRAM); b.adjustments[0] = 0.28
    text(s, x, y, w, 3.6, '# ' + t, size=10, color=BLK, face='Pretendard ExtraBold', align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE); return x + w + 0.8

# ───────── 1장 실적 한눈판: 크기가 다른 타일 넷 + 파란 타일 하나 (지어낸 예)
s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill='15181C'); topbar(s, '2026년 3분기 한눈판 · 지어낸 예')
tile(s, 16, 10.5, 33.6, 41, '3A4658', num='18.6조 원', sub=['매출', '한 해 전보다 32% 늘었다'], label='손익 한눈에')
tile(s, 50.4, 10.5, 33.6, 41, '6A2A22', head=['서버용 제품이', '성장을 이끌었다'], label='사업별 매출', plus=False)
tile(s, 16, 53.5, 33.6, 44, '26404A', num='4.2조 원', sub=['영업이익', '이익률 22.6%'], label='분기별 흐름')
cd = CategoryChartData(); cd.categories = ['25.3', '25.4', '26.1', '26.2', '26.3']; cd.add_series('영업이익', [2.9, 3.1, 3.5, 3.9, 4.2])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, X(31.5), Y(57), X(17), Y(27), cd); ch = chart_style(gf.chart, 9); ch.font.color.rgb = rgb(WHT); ch.category_axis.format.line.color.rgb = rgb(WHT)
pl = ch.plots[0]; pl.gap_width = 120; ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(WHT)
pt = ser.points[4]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(BLUE)
bluetile(s, 50.4, 53.5, 16.3, 44, ['우리가 보는 것:', '재고가 매출보다', '빨리 줄었는가'])
tile(s, 67.7, 53.5, 16.3, 44, '4A4030', head=['다음', '분기', '전망'], label='전망')

# ───────── 2장 제안 한눈판: 같은 타일, 다른 내용 (버스 노선, 지어낸 예)
s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill='15181C'); topbar(s, '새벌시 버스 노선 개편안 · 지어낸 예')
tile(s, 16, 10.5, 33.6, 41, '2E4A3A', num='18만 → 9만 명', sub=['하루에 갈아타는 사람', '지어낸 도시의 지어낸 숫자'], label='왜 고치나')
tile(s, 50.4, 10.5, 16.3, 41, '4A3A5A', head=['간선', '셋을', '곧게'], label='1 · 4 · 9번')
bluetile(s, 67.7, 10.5, 16.3, 41, ['원칙:', '한 번에 가는', '사람을 늘린다'])
tile(s, 16, 53.5, 16.3, 44, '5A3A2A', head=['순환선', '하나'], label='7번')
tile(s, 33.3, 53.5, 16.3, 44, '2A3A5A', head=['일곱을', '셋으로'], label='합치는 노선')
tile(s, 50.4, 53.5, 33.6, 44, '404040', num='두 곳', sub=['배차 간격이 늘어나는 곳', '강변 3동과 산마루 1동'], head=None, label='손해 보는 곳도 적는다', plus=False)

# ───────── 3장 읽는 쪽: 위는 어두운 그림 띠, 아래는 흰 바탕에 표 (잠과 기억)
s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill=WHT)
b = box(s, 0, 7.2, 100, 25, fill='39414D'); b.fill.gradient(); b.fill.gradient_angle = 0; st = b.fill.gradient_stops; st[0].color.rgb = rgb('2A3038'); st[0].position = 0; st[1].color.rgb = rgb('6A7078'); st[1].position = 1
topbar(s, '잠과 기억 · 교과서 어림값')
text(s, 16, 35.5, 60, 3, '처음 / 한눈에 / 잠의 단계', size=9, color=INK, face='Pretendard Medium')
text(s, 16, 40, 68, 8, '잠의 단계와 기억이 굳는 때', size=28, color=INK, face='Pretendard ExtraBold')
x = chip(s, 16, 50.2, '단계'); x = chip(s, x, 50.2, '기억'); chip(s, x, 50.2, '어림값')
rows = [('단계', '하룻밤 비중', '뇌파', '기억에 하는 일'), ('얕은 잠 1', '5%쯤', '빠르고 낮다', '잠으로 넘어가는 문턱'), ('얕은 잠 2', '50%쯤', '수면 방추 12~15Hz', '해마와 대뇌피질이 때를 맞춘다'), ('깊은 잠', '20%쯤', '느린 뇌파 1Hz 안팎', '낮의 일을 다시 틀어 옮긴다'), ('렘수면', '25%쯤', '깨어 있을 때와 비슷', '밤의 뒤쪽에 길어진다')]
gt = s.shapes.add_table(len(rows), 4, X(16), Y(58), X(68), Y(34)); tb = gt.table
tp = gt._element.graphic.graphicData.tbl.tblPr; tp.set('firstRow', '0'); tp.set('bandRow', '0')
sid = tp.find(qn('a:tableStyleId'))
if sid is not None: sid.text = '{2D5ABB26-0587-4C30-8999-92F81FD0307C}'   # 꾸밈 없는 표
for j, wd in enumerate((14, 12, 18, 24)): tb.columns[j].width = X(wd)
for i, r in enumerate(rows):
    for j, v in enumerate(r):
        c = tb.cell(i, j); c.fill.solid(); c.fill.fore_color.rgb = rgb('EFEFEF' if (i == 3) else WHT)
        tf = c.text_frame; tf.text = v; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT if j in (0, 3) else PP_ALIGN.RIGHT
        font(p.runs[0], 12, INK, 'Pretendard ExtraBold' if i == 0 or j == 0 and i == 3 else 'Pretendard'); c.vertical_anchor = MSO_ANCHOR.MIDDLE
        tcPr = c._tc.get_or_add_tcPr()
        for side in ('a:lnL', 'a:lnR', 'a:lnT'):
            ln = etree.SubElement(tcPr, qn(side)); ln.set('w', '0'); etree.SubElement(ln, qn('a:noFill'))
        ln = etree.SubElement(tcPr, qn('a:lnB')); ln.set('w', str(Pt(1.5 if i == 0 else 1))); sf = etree.SubElement(ln, qn('a:solidFill')); etree.SubElement(sf, qn('a:srgbClr')).set('val', INK if i == 0 else SKY)
        for e in list(tcPr):   # 채움이 줄보다 뒤에 와야 한다
            if e.tag in (qn('a:solidFill'),): tcPr.remove(e); tcPr.append(e)
text(s, 16, 93.5, 68, 3, '어른의 하룻밤을 어림한 값이다. 사람과 나이에 따라 다르다.', size=9, color=INK, face='Pretendard')
b = box(s, 93.5, 44, 4.2, 4.6, fill=SKY, shape=MSO_SHAPE.PARALLELOGRAM)
prs.save('demo.pptx')
