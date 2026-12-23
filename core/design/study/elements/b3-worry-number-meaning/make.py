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
D = [("정류장이 멀어진다", "정류장 112곳을 합치면 더 걸어야 한다", "38m", "정류장까지 평균 거리가\n늘어나는 만큼", "걸어서 30초쯤 더 걸린다", "대신 기다리는 시간은 평균 4분 준다"),
     ("더 자주 갈아탄다", "긴 노선을 자르면 한 번에 못 간다", "1.5회", "한 번 나갈 때 타는 횟수\n지금은 1.3회", "다섯 번에 한 번꼴로 더 탄다", "30분 안에 갈아타면 요금은 그대로다"),
     ("어르신이 불편하다", "익숙한 번호가 사라진다", "9개", "번호와 길을 그대로 두는\n병원과 시장 노선", "자주 가는 곳은 바뀌지 않는다", "나머지 노선은 석 달 동안 옛 번호를 함께 적는다"),
     ("돈이 더 든다", "차와 차고지를 새로 사야 한다", "180억 원", "첫해에\n한 번 드는 돈", "세 해 안에 되찾는다", "한 해 적자가 65억 원씩 준다고 볼 때")]
s = slide("FFFFFF", "반대하는 이유 네 가지에 숫자로 답한다", y=.45, h=.65, size=32)
x1, x2, x3, y0, rh = .6, 4.55, 9.0, 2.0, 1.13; H = rh * 4
rect(s, "가운데 판", x2, 1.4, 4.1, H + .75, "17324D")
text(s, "머리 우려", x1, 1.52, 3.6, .35, [[("걱정하는 것", 16, "6A727A", True)]])
text(s, "머리 숫자", x2 + .3, 1.52, 3.5, .35, [[("개편안의 숫자", 16, "FFFFFF", True)]])
text(s, "머리 뜻", x3, 1.52, 3.7, .35, [[("그래서", 16, "17324D", True)]])
for i, (a, b, n, m, c, d) in enumerate(D):
    y = y0 + rh * i
    text(s, f"우려 {i+1}", x1, y, 3.65, rh, [[(a, 20, "3C444B", True)], [(b, 14, "6A727A", False)]], anchor=V.MIDDLE)
    text(s, f"숫자 {i+1}", x2 + .3, y, 1.8, rh, [[(n, 28, "FFD166", True)]], anchor=V.MIDDLE, ls=1.0)
    text(s, f"숫자의 뜻 {i+1}", x2 + 2.1, y, 1.95, rh, [[(q, 13, "FFFFFF", False)] for q in m.split("\n")], anchor=V.MIDDLE)
    text(s, f"답 {i+1}", x3, y, 3.75, rh, [[(c, 20, "17324D", True)], [(d, 14, "3C444B", False)]], anchor=V.MIDDLE)
    if i:
        line(s, f"줄 왼 {i}", x1, y, x2 - .3, y, "C9CED3"); line(s, f"줄 가운데 {i}", x2 + .3, y, x2 + 3.8, y, "4C6680"); line(s, f"줄 오른 {i}", x3, y, 12.73, y, "C9CED3")
text(s, "출처", .6, 6.9, 12.1, .3, [[("지어낸 예: 한빛시와 모든 숫자는 보기로 만든 것이다.", 10, "6A727A", False)]])
save()
