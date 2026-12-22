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
BG, W, Y1, MU = "10231F", "F3F6F4", "F2C14E", "A9BDB6"
s = slide(BG, "노선을 그대로 두면 2032년 적자는 650억 원,\n개편하면 320억 원에서 멈춘다", y=.45, h=1.1, size=30, color=W, w=11)
text(s, "단위", .6, 1.68, 8, .35, [[("한빛시 시내버스 한 해 운영 적자, 억 원", 16, MU, False)]])
YR = list(range(2022, 2033)); past = [210, 240, 265, 300, 340]
keep = past + [385, 430, 480, 535, 590, 650]; new = past + [365, 370, 360, 345, 330, 320]
gap = sum(keep) - sum(new); assert gap == 980
x0, y0, w, h, lo = 1.3, 2.4, 8.3, 3.75, -700
c = chart(s, "적자 전망 차트", X.AREA_STACKED, [str(v) for v in YR],
  [("개편(받침)", [-v for v in new]), ("줄어드는 적자", [b - a for a, b in zip(keep, new)]), ("그대로 둘 때", [-v for v in keep]), ("개편할 때", [-v for v in new])], x0, y0, w, h, lo, 0)
ar = c._chartSpace.chart.plotArea.find(qn("c:areaChart")); sers = ar.findall(qn("c:ser"))
c.plots[0].series[0].format.fill.background(); paint(c.plots[0].series[1], "2F6B5C")
# 뒤의 두 계열은 같은 축을 쓰는 꺾은선으로 옮긴다(자료 시트는 하나로 남는다)
lc = etree.Element(qn("c:lineChart")); etree.SubElement(lc, qn("c:grouping")).set("val", "standard"); etree.SubElement(lc, qn("c:varyColors")).set("val", "0")
for q, col in zip(sers[2:], [W, Y1]):
    ar.remove(q)
    for e in q.findall(qn("c:spPr")): q.remove(e)
    sp = etree.fromstring(f'<c:spPr xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:ln w="38100" cap="rnd"><a:solidFill><a:srgbClr val="{col}"/></a:solidFill><a:round/></a:ln></c:spPr>')
    q.find(qn("c:tx")).addnext(sp); mk = etree.Element(qn("c:marker")); etree.SubElement(mk, qn("c:symbol")).set("val", "none"); sp.addnext(mk); [q.remove(e) for e in q.findall(qn("c:smooth"))]; etree.SubElement(q, qn("c:smooth")).set("val", "0"); lc.append(q)
etree.SubElement(lc, qn("c:marker")).set("val", "1")
for a in ar.findall(qn("c:axId")): lc.append(copy.deepcopy(a))
ar.addnext(lc)
va = c._chartSpace.chart.plotArea.find(qn("c:valAx")); cb = va.find(qn("c:crossBetween")); cb.set("val", "midCat")
X_ = lambda yr: x0 + w * (yr - 2022) / 10; Y = lambda v: y0 + h * v / 700
for v in (0, 200, 400, 600):
    text(s, f"눈금 {v}", .5, Y(v) - .15, .65, .3, [[(f"-{v}" if v else "0", 14, MU, False)]], al=A.RIGHT, ls=1.0)
    line(s, f"눈금선 {v}", x0, Y(v), x0 + w, Y(v), "F3F6F4" if v == 0 else "2C4640", 1 if v == 0 else .75)
line(s, "지금 선", X_(2026), y0 - .28, X_(2026), y0 + h, Y1, 1.75, MSO_LINE.ROUND_DOT)
text(s, "실적", X_(2026) - 1.6, y0 - .37, 1.5, .3, [[("실적", 14, W, True)]], al=A.RIGHT)
text(s, "전망", X_(2026) + .1, y0 - .37, 1.5, .3, [[("전망", 14, W, True)]])
for yr in (2022, 2026, 2032): text(s, f"해 {yr}", X_(yr) - .5, y0 + h + .08, 1, .3, [[(str(yr), 14, W, False)]], al=A.CENTER)
text(s, "쐐기 안 글", X_(2029.35), Y(395), 2.3, .7, [[("여섯 해 합계", 14, W, False)], [(f"{gap}억 원 차이", 18, W, True)]], ls=1.05)
text(s, "끝 이름 개편", x0 + w + .2, Y(320) - .2, 2.9, .8, [[("-320 개편할 때", 20, Y1, True)], [("2028년부터 줄어든다", 14, MU, False)]], ls=1.1)
text(s, "끝 이름 그대로", x0 + w + .2, Y(650) - .5, 2.9, .8, [[("-650 그대로 둘 때", 20, W, True)], [("해마다 45억~60억 원 커진다", 14, MU, False)]], ls=1.1)
text(s, "출처", .6, 6.9, 12, .3, [[("지어낸 예: 한빛시와 모든 숫자는 보기로 만든 것이다. 요금과 기름값은 2026년 수준으로 두었다고 가정.", 10, MU, False)]])
save()
