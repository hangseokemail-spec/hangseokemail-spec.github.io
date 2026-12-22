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
Q = ["25년 3분기", "25년 4분기", "26년 1분기", "26년 2분기", "26년 3분기"]
REV = [244489, 328267, 525763, 793187, 1046155]; PREV = 222320          # 억 원, PREV = 25년 2분기
OP = [113834, 191696, 376103, 605426, 833338]
s = slide("FFFFFF", "3분기 매출은 104조 6,155억 원으로 한 분기 만에 32% 늘었다", y=.42, h=.6)
text(s, "단위", .6, 1.03, 8, .35, [[("분기 매출액, 조 원", 16, "5B6168", False)]])
x0, w, y0, h = .6, 7.9, 1.6, 3.55
c = chart(s, "분기 매출 막대", X.COLUMN_CLUSTERED, Q, [("매출액(조 원)", [round(v / 1e4, 1) for v in REV])], x0, y0, w, h, 0, 112, gap=22)
ser = c.plots[0].series[0]; paint(ser, "1E5B63")
labels(ser, "0.0", 18, "FFFFFF", LP.INSIDE_END)
line(s, "바닥선", x0 - .1, y0 + h, x0 + w + .1, y0 + h, "15171A", 1)
cw = w / 5
qoq = [REV[0] / PREV - 1] + [REV[i] / REV[i - 1] - 1 for i in range(1, 5)]
for i, q in enumerate(Q):
    x = x0 + cw * i
    text(s, f"분기 {q}", x, 5.27, cw, .3, [[(q, 14, "15171A", True)]], al=A.CENTER)
    text(s, f"전 분기 대비 {q}", x, 5.68, cw, .3, [[(f"{qoq[i]*100:+.0f}%", 16, "1E5B63", True)]], al=A.CENTER)
    text(s, f"영업이익률 {q}", x, 6.09, cw, .3, [[(f"{OP[i]/REV[i]*100:.0f}%", 16, "1E5B63", True)]], al=A.CENTER)
text(s, "행 이름 1", 8.65, 5.7, 2.4, .3, [[("전 분기 대비 매출", 13, "15171A", False)]])
text(s, "행 이름 2", 8.65, 6.11, 2.4, .3, [[("영업이익률", 13, "15171A", False)]])
text(s, "큰 숫자", 9.0, 2.2, 4, 1.15, [[("+328%", 66, "15171A", True)]], ls=1.0)
text(s, "큰 숫자의 뜻", 9.05, 3.35, 3.7, 1.0, [[("지난해 3분기 대비", 20, "15171A", False)], [("매출 증가율", 20, "15171A", False)]])
text(s, "출처", .6, 6.85, 12.1, .3, [[(SRC + "25년 3분기의 전 분기 대비는 2분기 매출 22조 2,320억 원으로 계산.", 10, "5B6168", False)]])
save()
