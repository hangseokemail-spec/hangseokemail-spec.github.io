#!/usr/bin/env python3
"""f-openai-devday-2025: 검은 바탕, 네 가지 글자색, 들여쓰기와 대괄호. 같은 틀로 내용이 다른 석 장. python3 make.py"""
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
BLK, WHT, BLU, GRN, ORG, INK = '000000', 'FFFFFF', '2D80EA', '56D535', 'F06000', 'FFFFFF'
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


MONO = 'Noto Sans Mono CJK KR'
LV = (WHT, BLU, GRN, ORG)          # 들여쓰기 한 칸마다 색이 바뀐다: 흰색, 파랑, 초록, 주황
def page(tag):
    s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill=BLK)
    text(s, 2.7, 91.5, 60, 5, [[('모임', 14, WHT), (' 이름', 14, BLU), ('[', 14, WHT), (tag, 14, GRN), (']', 14, WHT)]])
    return s
def code(s, x, y, rows, size=40, step=8.0, lead=8.1):
    """rows: [(들여쓰기 칸 수, 글)] 한 줄씩. 색은 칸 수로 정해진다"""
    for i, (lv, t) in enumerate(rows):
        text(s, x + lv * step, y + i * lead, 95 - x - lv * step, lead, t, size=size, color=LV[lv % 4], face='Pretendard', anchor=MSO_ANCHOR.MIDDLE)
def mark(s, x, y, w, t, size=40, fill=BLU):
    box(s, x - 0.5, y, w, 7.6, fill=fill); text(s, x, y, w, 7.6, t, size=size, color=WHT, face='Pretendard', anchor=MSO_ANCHOR.MIDDLE)
def glyph(s, x, y, w, h, rows, size=30):
    """글자로 그린 그림. rows: [[(글, 색)…]…] 고정폭 글꼴"""
    tb = text(s, x, y, w, h, [[(t, size, c, MONO) for t, c in r] for r in rows], align=PP_ALIGN.CENTER, sp=0.95)

# ───────── 1장 제안: 들여쓰기가 곧 계층 (버스 노선 개편, 지어낸 예)
s = page('지어낸 예')
code(s, 2.7, 9, [(0, '새벌시 버스'), (1, '곧게 펴는 간선'), (2, '1번  시청 → 항구'), (2, '4번  대학 → 역'), (1, '새로 놓는 순환선'), (2, '7번  구도심 한 바퀴'), (1, '합치는 노선  7개 → 3개'), (0, '갈아타는 사람 18만 → 9만')], size=36, lead=9.2)
glyph(s, 64, 32, 33, 40, [[(' .-----------.  ', WHT)], [(' | ', WHT), ('7 ', ORG), ('[] [] []', BLU), (' |> ', WHT)], [(" '-", WHT), ('(o)', GRN), ('-----', WHT), ('(o)', GRN), ("-'  ", WHT)], [('= = = = = = = = ', ORG)]], size=26)

# ───────── 2장 실적: 대괄호 안의 숫자 하나 + 색이 계층을 따르는 막대 차트 (지어낸 예)
s = page('지어낸 예')
code(s, 2.7, 9, [(0, '2026년 3분기'), (1, '매출'), (2, '한 해 전보다 32% 늘었다')], size=36, lead=9.2)
text(s, 2.7, 42, 50, 30, [[('[', 120, WHT), ('18.6', 120, ORG), (']', 120, WHT)]], face='Pretendard Light', anchor=MSO_ANCHOR.MIDDLE)
text(s, 3.2, 73, 50, 6, '조 원, 지어낸 회사의 지어낸 숫자', size=18, color=BLU)
cd = CategoryChartData(); cd.categories = ['25.3분기', '25.4분기', '26.1분기', '26.2분기', '26.3분기']; cd.add_series('매출', [14.1, 15.0, 16.2, 17.4, 18.6])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, X(56), Y(12), X(41), Y(72), cd); ch = chart_style(gf.chart, 14); pl = ch.plots[0]; pl.gap_width = 260
ch.font.color.rgb = rgb(WHT); ch.category_axis.format.line.color.rgb = rgb(WHT)
ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(BLU)
pt = ser.points[4]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(ORG)
pl.has_data_labels = True; pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END; pl.data_labels.font.size = Pt(16); pl.data_labels.font.color.rgb = rgb(WHT); pl.data_labels.number_format = '0.0'; pl.data_labels.number_format_is_linked = False

# ───────── 3장 설명: 줄마다 색이 다른 큰 글 + 마지막 줄만 색 바탕 + 글자로 그린 그림 (잠과 기억)
s = page('잠과 기억')
for i, (t, c) in enumerate([('잠든 사이', WHT), ('해마가', BLU), ('낮의 일을 다시 틀고', GRN), ('대뇌피질이', GRN), ('받아 적는다', ORG)]):
    text(s, 2.7, 6 + i * 10.2, 60, 10.2, t, size=44, color=c, anchor=MSO_ANCHOR.MIDDLE)
mark(s, 2.7, 72, 20.5, '깊은 잠에서', size=40)
glyph(s, 62, 22, 35, 50, [[('  z ', BLU), ('z ', GRN), ('z', ORG)], [(' ( ', WHT), ('-', GRN), (' . ', WHT), ('-', GRN), (' )', WHT)], [('/|', WHT), ('~~~~~', BLU), ('|\\', WHT)], [('[', ORG), ('_______', WHT), (']', ORG)]], size=40)
prs.save('demo.pptx')
