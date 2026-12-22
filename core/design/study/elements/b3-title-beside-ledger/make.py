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
REV = [244489, 328267, 525763, 793187, 1046155]; OP = [113834, 191696, 376103, 605426, 833338]; NI = [125975, 152460, 403459, 939226, 397756]
n = lambda v: f"({abs(v):,})" if v < 0 else f"{v:,}"
pc = lambda a, b: [f"{x/y*100:.0f}%" for x, y in zip(a, b)]
gr = lambda a, p: [f"{x/y*100-100:+.0f}%" for x, y in zip(a, [p] + a[:-1])]
ROWS = [("매출액", [n(v) for v in REV], "b"), ("전 분기 대비", gr(REV, 222320), "in"),
 ("영업비용", [n(a - b) for a, b in zip(REV, OP)], ""),
 ("영업이익", [n(v) for v in OP], "key"), ("전 분기 대비", gr(OP, 92129), "in"), ("영업이익률", pc(OP, REV), "in"),
 ("영업외손익과 법인세", [n(a - b) for a, b in zip(NI, OP)], ""),
 ("당기순이익", [n(v) for v in NI], "KEY"), ("전 분기 대비", gr(NI, 69962), "in"), ("순이익률", pc(NI, REV), "in")]
s = slide("FFFFFF", "영업이익은\n38% 늘었는데\n순이익은 58%\n줄었다", x=.55, y=.5, w=3.6, h=2.5, size=32, ls=1.1)
text(s, "제목 밑 설명", .55, 3.2, 3.3, 2.2, [[("두 숫자가 갈라진 곳은 영업이익 아래 한 줄, 영업외손익과 법인세다.", 16, "3A4048", False)], [("2분기에는 33조 원이 더해졌다.", 16, "3A4048", False)], [("3분기에는 44조 원이 빠졌다.", 16, "3A4048", False)]], ls=1.3)
x, y, w = 4.55, .5, 8.25; hh, rh = .42, .55
g = s.shapes.add_table(len(ROWS) + 1, 6, I(x), I(y), I(w), I(hh + rh * len(ROWS))); g.name = "손익 다섯 분기 표"; t = g.table
tp = t._tbl.tblPr
for k in ("bandRow", "firstRow"): tp.set(k, "0")
tp.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # 꾸밈 없는 표
for j, cw in enumerate([2.35] + [1.18] * 5): t.columns[j].width = I(cw)
def cell(i, j, v, size, color, bold, bg, al, ind=0):
    c = t.cell(i, j); fill(c.text_frame, [[(v, size, color, bold)]], al=al, ls=1.0); c.vertical_anchor = V.MIDDLE
    c.margin_left, c.margin_right, c.margin_top, c.margin_bottom = I(.1 + ind), I(.1), 0, 0
    if bg: c.fill.solid(); c.fill.fore_color.rgb = C(bg)
    pr = c._tc.get_or_add_tcPr()
    ln = etree.fromstring('<a:lnB xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="6350"><a:solidFill><a:srgbClr val="D5D9DE"/></a:solidFill></a:lnB>'); pr.insert(0, ln)
t.rows[0].height = I(hh)
for j, v in enumerate(["억 원"] + Q): cell(0, j, v, 12, "FFFFFF", True, "15171A", A.LEFT if j == 0 else A.RIGHT)
for i, (name, vals, k) in enumerate(ROWS, 1):
    t.rows[i].height = I(rh)
    bg = {"key": "D3DEF6", "KEY": "1D3F94"}.get(k); col = "FFFFFF" if k == "KEY" else "5B6168" if k == "in" else "15171A"; b = k in ("b", "key", "KEY")
    for j, v in enumerate([name] + vals): cell(i, j, v, 14, col, b, bg, A.LEFT if j == 0 else A.RIGHT, .18 if k == "in" and j == 0 else 0)
text(s, "출처", .55, 6.78, 12.25, .4, [[(SRC + "영업비용, 영업외손익과 법인세, 비율은 표의 숫자로 계산. 괄호는 빼는 금액.", 10, "5B6168", False)]])
save()
