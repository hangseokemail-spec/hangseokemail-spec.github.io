# -*- coding: utf-8 -*-
# 혼자 돌아가는 make.py: python3 make.py → demo.pptx (16:9, 13.333×7.5인치)
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree
import os
F = "Pretendard"
AL = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
AN = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}
def rgb(h): return RGBColor.from_string(h.replace("#", ""))
def new():
    p = Presentation(); p.slide_width = Inches(13.333); p.slide_height = Inches(7.5); return p
def fill_tf(tf, paras, size, color="15171A", bold=False, align="l", anchor="t", line=None, font=F):
    """paras: 문단 목록. 문단은 글자열이거나 [(글, 색 또는 None, 굵게 또는 None, 크기 또는 None), ...]"""
    tf.word_wrap = True; tf.vertical_anchor = AN[anchor]
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = AL[align]
        if line: p.line_spacing = line
        runs = [(para, None, None, None)] if isinstance(para, str) else para
        for t, c, b, s in runs:
            r = p.add_run(); r.text = t; f = r.font; f.name = font; f.size = Pt(s or size)
            f.bold = bold if b is None else b; f.color.rgb = rgb(c or color)
            rPr = r._r.get_or_add_rPr()
            for tag in ("a:ea", "a:cs"):  # 한글도 같은 글꼴 이름으로
                e = rPr.find(qn(tag)); e = e if e is not None else etree.SubElement(rPr, qn(tag)); e.set("typeface", font)
def T(sl, x, y, w, h, paras, size, name=None, **k):
    s = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); fill_tf(s.text_frame, paras if isinstance(paras, list) else [paras], size, **k)
    if name: s.name = name
    return s
def title(sl, x, y, w, h, paras, size, **k):
    """레이아웃의 제목 틀을 그대로 쓴다(개요 보기와 읽기 순서에 잡힌다)."""
    s = sl.shapes.title; s.left, s.top, s.width, s.height = Inches(x), Inches(y), Inches(w), Inches(h)
    s.text_frame.clear(); fill_tf(s.text_frame, paras if isinstance(paras, list) else [paras], size, **k); s.name = "제목"; return s
def R(sl, x, y, w, h, fill=None, line=None, lw=0.75, name=None, shape=MSO_SHAPE.RECTANGLE):
    s = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h)); s.shadow.inherit = False
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = rgb(line); s.line.width = Pt(lw)
    else: s.line.fill.background()
    if name: s.name = name
    return s
def L(sl, x1, y1, x2, y2, color="15171A", lw=1.0, name=None):
    s = sl.shapes.add_connector(1, Inches(x1), Inches(y1), Inches(x2), Inches(y2)); s.line.color.rgb = rgb(color); s.line.width = Pt(lw)
    if name: s.name = name
    return s
def bg(sl, color):
    sl.background.fill.solid(); sl.background.fill.fore_color.rgb = rgb(color)
def plot_layout(chart, x, y, w, h):
    """그림 영역을 차트 틀 안의 비율로 못박는다(막대 아래에 글을 줄 맞추려고)."""
    pa = chart._chartSpace.find(qn("c:chart")).find(qn("c:plotArea"))
    old = pa.find(qn("c:layout"))
    if old is not None: pa.remove(old)
    lay = etree.SubElement(pa, qn("c:layout")); pa.remove(lay); pa.insert(0, lay)
    ml = etree.SubElement(lay, qn("c:manualLayout"))
    for tag, v in (("layoutTarget", "inner"), ("xMode", "edge"), ("yMode", "edge"), ("x", x), ("y", y), ("w", w), ("h", h)):
        etree.SubElement(ml, qn("c:" + tag)).set("val", str(v))
def chart_font(chart, size, color="15171A"):
    chart.font.name = F; chart.font.size = Pt(size); chart.font.color.rgb = rgb(color)
def save(p):
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo.pptx"); p.save(out); print(out)

# 장부 표와 어두운 옆 칸: 왼쪽 64%는 진짜 표(굵은 합계 줄, 증감 칸의 화살표만 색), 오른쪽 끝까지 닿는 남색 칸에 읽는 법 두 가지.
INK, NAVY, UP, DOWN, DIM, BAND = "15171A", "0B1F4D", "0E9F6E", "C8321F", "7C828A", "F1F2F4"
p = new(); sl = p.slides.add_slide(p.slide_layouts[5])
R(sl, 0, 0, 8.75, 1.55, fill=BAND, name="머리 띠")
R(sl, 8.75, 0, 4.583, 7.5, fill=NAVY, name="옆 칸 바탕")
tree = sl.shapes._spTree
for nm in ("옆 칸 바탕", "머리 띠"):   # 바탕 둘을 제목 틀보다 뒤로
    el = [x for x in sl.shapes if x.name == nm][0]._element; tree.remove(el); tree.insert(2, el)
title(sl, 0.6, 0.38, 7.9, 0.9, "2026년 3분기 손익", 36, bold=True, color=NAVY, anchor="m")
T(sl, 0.6, 1.75, 7.9, 0.4, "이익률이 47%에서 80%로 올랐다", 18, bold=True, color=INK, name="한 줄 결론")
rows = [("", "2026 3분기", "2025 3분기", "증감"),
        ("매출", "104조 6,155억", "24조 4,489억", "+328%"),
        ("영업이익", "83조 3,338억", "11조 3,834억", "+632%"),
        ("영업이익률", "80%", "47%", "+33%p"),
        ("", "2026 3분기", "2026 2분기", "증감"),
        ("순이익", "39조 7,756억", "93조 9,226억", "−58%")]
tb = sl.shapes.add_table(len(rows), 5, Inches(0.6), Inches(2.35), Inches(7.75), Inches(3.6)); tb.name = "손익 표"
t = tb.table
tblPr = t._tbl.tblPr; tblPr.set("firstRow", "0"); tblPr.set("bandRow", "0")
sid = tblPr.find(qn("a:tableStyleId"))
if sid is not None: sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"   # 꾸밈 없는 표
for c, w in enumerate([1.9, 2.1, 2.1, 1.2, 0.45]): t.columns[c].width = Inches(w)
for r, row in enumerate(rows):
    head = r in (0, 4); strong = r in (2,)
    t.rows[r].height = Inches(0.5 if head else 0.65)
    cells = list(row) + [""]
    if not head: cells[4] = "↓" if row[3].startswith("−") else "↑"
    for c, txt in enumerate(cells):
        cell = t.cell(r, c); cell.margin_left = cell.margin_right = Inches(0.12); cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.fill.solid(); cell.fill.fore_color.rgb = rgb(NAVY if strong else ("FFFFFF"))
        col = "FFFFFF" if strong else (DIM if head else INK)
        if c == 4 and not head: col = DOWN if txt == "↓" else ("7FE3BF" if strong else UP)
        tf = cell.text_frame; tf.clear()
        fill_tf(tf, [txt], 14 if head else 18, color=col, bold=(strong or (c == 0 and not head)), align="l" if c == 0 else "r", anchor="m")
        cell.margin_left = cell.margin_right = Inches(0.12)
# 줄: 머리 줄 아래와 표 끝에만
for yy, col, lw in ((2.85, INK, 1.0), (4.8, "C9CCD1", 0.75), (5.3, INK, 1.0), (5.95, "C9CCD1", 0.75)):
    L(sl, 0.6, yy, 8.35, yy, color=col, lw=lw, name="표 줄")
T(sl, 9.3, 1.1, 3.5, 0.4, "이 표에서 볼 것", 16, bold=True, color="FFFFFF", name="옆 칸 머리")
T(sl, 9.3, 1.75, 3.5, 2.0, ["HBM4 출하가 본격화됐고 서버용 DDR5 판매가 크게 늘어 D램이 실적을 이끌었다."], 19, color="D7DEEE", line=1.3, name="볼 것 1")
L(sl, 9.3, 3.95, 12.75, 3.95, color="3A4F82", lw=0.75, name="옆 칸 가름줄")
T(sl, 9.3, 4.2, 3.5, 2.2, ["순이익이 준 것은 영업외손익이 32.6조 원 손실이었기 때문이다. 투자자산 평가손실 22.9조 원, 외환 손실 11.6조 원. 전분기에는 영업외이익 62.2조 원이 더해졌었다."], 19, color="D7DEEE", line=1.3, name="볼 것 2")
T(sl, 0.6, 6.4, 7.9, 0.8, ["K-IFRS 연결, 잠정. 출처: SK하이닉스 2026년 3분기 경영실적 보도자료와 잠정 실적 공시(2026.10.28).",
   "오른쪽 칸의 영업외손익과 그 속은 회사 보도자료에 없고 언론 보도에서 옮겼다: 비즈워치 2026.10.28(32조 6,250억, 11조 6,330억, 22조 9,200억), 연합인포맥스 2026.7.29(전분기 62조 1,700억).",
   "2025 3분기 영업이익률 47%와 +33%p는 회사 3분기 비교표의 값이다(news.skhynix.co.kr/q3-2026-business-results)."], 10, color=DIM, line=1.15, name="출처")
T(sl, 12.0, 6.9, 0.8, 0.3, "7", 10, color="8FA0C8", align="r", name="쪽")
save(p)
