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
BG = "E9EDEF"
s = slide(BG, "빚을 줄이면서도 현금이 26조 5,000억 원 늘어,\n순현금은 98조 7,000억 원이 됐다", y=.45, h=1.1, size=30, w=10.6)
text(s, "단위", .6, 1.72, 6, .35, [[("순현금(현금성 자산에서 차입금을 뺀 금액), 조 원", 16, "4A5359", False)]])
N = ["6월 말 순현금", "현금성 자산 증가", "차입금 감소", "9월 말 순현금"]
base, val = [0, 69.4, 95.9, 0], [69.4, 26.5, 2.8, 98.7]
assert abs(base[2] + val[2] - val[3]) < .01
x0, y0, w, h, top = .6, 2.45, 12.1, 3.35, 105
c = chart(s, "순현금 다리 차트", X.COLUMN_STACKED, N, [("받침(안 보임)", base), ("조 원", val)], x0, y0, w, h, 0, top, gap=55)
c.plots[0].overlap = 100
c.plots[0].series[0].format.fill.background(); c.plots[0].series[0].format.line.fill.background()
v = c.plots[0].series[1]; paint(v, "2B3A42")
for i, col in enumerate(["8E9BA2", "D9541E", "D9541E", "2B3A42"]): paint(v.points[i], col)
cw = w / 4; bw = cw / 1.55; Y = lambda q: y0 + h * (1 - q / top)
for i in range(4):
    x, t = x0 + cw * i, base[i] + val[i]
    text(s, f"값 {N[i]}", x, Y(t) - .48, cw, .42, [[(("+" if i in (1, 2) else "") + f"{val[i]}", 24, "D9541E" if i in (1, 2) else "15171A", True)]], al=A.CENTER, ls=1.0)
    text(s, f"이름 {N[i]}", x, y0 + h + .12, cw, .35, [[(N[i], 16, "15171A", True)]], al=A.CENTER)
    if i < 3: line(s, f"이음선 {i+1}", x + (cw + bw) / 2, Y(t), x + cw + (cw - bw) / 2, Y(t), "4A5359", 1, MSO_LINE.DASH)
sub = ["현금 88.0, 차입금 18.6", "88.0에서 114.5로", "18.6에서 15.8로", "현금 114.5, 차입금 15.8"]
for i, q in enumerate(sub): text(s, f"풀이 {i+1}", x0 + cw * i, y0 + h + .48, cw, .32, [[(q, 14, "4A5359", False)]], al=A.CENTER)
line(s, "바닥선", x0, y0 + h, x0 + w, y0 + h, "15171A", 1)
text(s, "출처", .6, 6.9, 12.1, .3, [[("자료: SK하이닉스 뉴스룸, 2026년 3분기 경영실적 발표(10월 28일). 6월 말 숫자(현금 88조, 차입금 18.6조, 순현금 69.4조)는 2분기 경영실적 발표(news.skhynix.co.kr/q2-2026-business-results)에 그대로 있다.", 10, "4A5359", False)]])
save()
