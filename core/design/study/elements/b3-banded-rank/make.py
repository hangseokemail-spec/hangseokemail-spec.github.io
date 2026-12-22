# 만드는 법: python3 make.py  → demo.pptx (글은 개체 틀·글상자, 차트와 표는 편집되는 진짜 개체)
import os, copy
from pptx import Presentation
from pptx.util import Inches as I, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN as A, MSO_ANCHOR as V
from pptx.enum.shapes import MSO_SHAPE as S, MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP, XL_TICK_LABEL_POSITION as TL, XL_TICK_MARK as TM
from pptx.oxml.ns import qn
from lxml import etree
F = "Pretendard"
P = Presentation(); P.slide_width, P.slide_height = I(13.333), I(7.5)
C = lambda h: RGBColor.from_string(h)
def font(r, size, color, bold=False):
    r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(size), bold, F, C(color)
    rp = r._r.get_or_add_rPr(); rp.set("lang", "ko-KR")
    ea = rp.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rp, qn("a:ea"))
    ea.set("typeface", F)
def fill(tf, lines, al=A.LEFT, anchor=V.TOP, ls=1.15):
    """lines = [[(글, 크기, 색, 굵게), …], …]  한 줄에 여러 조각"""
    tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.line_spacing = al, ls
        for t in ln:
            r = p.add_run(); r.text = t[0]; font(r, *t[1:])
def slide(bg, title, x=.6, y=.45, w=12.1, h=.9, size=28, color="15171A", ls=1.15):
    s = P.slides.add_slide(P.slide_layouts[5])
    s.background.fill.solid(); s.background.fill.fore_color.rgb = C(bg)
    t = s.shapes.title; t.left, t.top, t.width, t.height = I(x), I(y), I(w), I(h); t.name = "제목"
    fill(t.text_frame, [[(l, size, color, True)] for l in title.split("\n")], ls=ls)
    return s
def text(s, name, x, y, w, h, lines, **k):
    b = s.shapes.add_textbox(I(x), I(y), I(w), I(h)); b.name = name; fill(b.text_frame, lines, **k); return b
def nostyle(b):                                       # 테마가 몰래 붙이는 그림자와 테두리를 없앤다
    st = b._element.find(qn("p:style"))
    if st is not None: b._element.remove(st)
def rect(s, name, x, y, w, h, color):
    b = s.shapes.add_shape(S.RECTANGLE, I(x), I(y), I(w), I(h)); b.name = name
    b.fill.solid(); b.fill.fore_color.rgb = C(color); b.line.fill.background(); nostyle(b); return b
def line(s, name, x1, y1, x2, y2, color, w=.75, dash=None):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, I(x1), I(y1), I(x2), I(y2)); c.name = name
    nostyle(c); c.line.color.rgb, c.line.width = C(color), Pt(w)
    if dash: c.line.dash_style = dash
    return c
def chart(s, name, kind, cats, series, x, y, w, h, lo, hi, gap=30, inner=(0, 0, 1, 1)):
    """그림 영역을 틀에 딱 맞춰(inner) 막대 자리와 바깥 글상자의 자리를 계산으로 맞춘다"""
    d = CategoryChartData(); d.categories = cats
    for n, v in series: d.add_series(n, v)
    g = s.shapes.add_chart(kind, I(x), I(y), I(w), I(h), d); g.name = name; c = g.chart
    c.has_legend = c.has_title = False; c.font.name, c.font.size = F, Pt(12)
    v, k = c.value_axis, c.category_axis
    v.minimum_scale, v.maximum_scale, v.visible, v.has_major_gridlines = lo, hi, False, False
    k.tick_label_position, k.major_tick_mark, k.has_major_gridlines = TL.NONE, TM.NONE, False
    k.format.line.fill.background()
    if hasattr(c.plots[0], "gap_width"): c.plots[0].gap_width = gap
    pa = c._chartSpace.chart.plotArea
    old = pa.find(qn("c:layout"))
    if old is not None: pa.remove(old)
    xs = "".join(f'<c:{t} val="{q}"/>' for t, q in zip("xywh", inner))
    pa.insert(0, etree.fromstring('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/>' + xs + '</c:manualLayout></c:layout>'))
    return c
def paint(obj, color):
    obj.format.fill.solid(); obj.format.fill.fore_color.rgb = C(color)
def labels(ser, fmt, size, color, pos):              # 값 라벨은 자료에 묶는다: 표를 고치면 따라 바뀐다
    d = ser.data_labels; d.show_value, d.number_format, d.number_format_is_linked, d.position = True, fmt, False, pos
    d.font.size, d.font.bold, d.font.name, d.font.color.rgb = Pt(size), True, F, C(color)
def save():
    P.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo.pptx"))
SRC = "자료: SK하이닉스 뉴스룸 경영실적 비교표(2026년 1·2·3분기), 한국채택국제회계기준 연결, 3분기는 회계검토 전. "
# ───────────────────────────────────────────────
s = slide("FFFFFF", "시민이 먼저 고쳐 달라는 것은 요금이 아니라 시간이다", y=.45, h=.6, size=30)
text(s, "물음과 단위", .6, 1.12, 12, .35, [[("버스에서 가장 먼저 바뀌어야 할 것(세 개까지 고름), 응답자 가운데 %", 16, "565E66", False)]])
D = [("배차 간격", 64, "t"), ("갈아탈 때 기다리는 시간", 58, "t"), ("첫차와 막차 시각", 51, "t"), ("출퇴근 때 혼잡", 44, "c"), ("정류장까지 걷는 시간", 41, "t"),
     ("정류장 지붕과 의자", 27, "c"), ("환승 할인", 22, "m"), ("기본요금", 17, "m"), ("정기권 가격", 12, "m")]
BAND = {"t": "D5E6EE", "c": "FFFFFF", "m": "F3DCCF"}
x0, y0, w, rh = 3.75, 1.75, 7.0, .53; h = rh * len(D)
i = 0
while i < len(D):                                   # 이어진 같은 묶음은 띠 하나로
    j = i
    while j + 1 < len(D) and D[j + 1][2] == D[i][2]: j += 1
    if D[i][2] != "c": rect(s, f"묶음 띠 {i+1}~{j+1}", .6, y0 + rh * i, 12.13, rh * (j - i + 1), BAND[D[i][2]])
    i = j + 1
c = chart(s, "바라는 것 순위 막대", X.BAR_CLUSTERED, [d[0] for d in D], [("응답 %", [d[1] for d in D])], x0, y0, w, h, 0, 70, gap=130)
c.category_axis.reverse_order = True
ser = c.plots[0].series[0]; paint(ser, "24384A"); labels(ser, "0", 16, "15171A", LP.OUTSIDE_END)
for i, d in enumerate(D):
    text(s, f"이름 {d[0]}", .75, y0 + rh * i, 2.85, rh, [[(d[0], 16, "15171A", False)]], al=A.RIGHT, anchor=V.MIDDLE, ls=1.0)
line(s, "0 선", x0, y0, x0, y0 + h, "24384A", 1)
text(s, "묶음 이름 시간", 10.9, y0 + .12, 1.7, 1.3, [[("시간", 24, "1C5570", True)], [("1, 2, 3, 5위", 14, "1C5570", False)]], ls=1.1)
text(s, "묶음 이름 요금", 10.9, y0 + rh * 6 + .12, 1.7, 1.3, [[("요금", 24, "9A3F16", True)], [("7, 8, 9위", 14, "9A3F16", False)]], ls=1.1)
text(s, "출처", .6, 6.85, 12.1, .3, [[("지어낸 예: 한빛시 시민 1,200명 설문이라는 설정. 묶음은 설문 문항이 아니라 만든 사람이 나눈 것. 흰 줄은 시설과 혼잡.", 10, "565E66", False)]])
save()
