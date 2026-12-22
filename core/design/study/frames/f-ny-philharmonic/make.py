"""뉴욕 필하모닉 틀: 폭을 꽉 채운 두꺼운 글 두 줄. 윗줄의 두 낱말이 벌어지고, 그 틈에 이야기의 물건 하나가 선다.
큰 글은 글자 모양을 상자에 맞춰 늘이는 진짜 글(WordArt, textPlain)이라 파워포인트에서 고쳐 쓸 수 있다."""
import math
from pptx import Presentation
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE as M
from pptx.enum.text import PP_ALIGN
from pptx.oxml import parse_xml
from pptx.util import Inches, Pt

W, H, L, R = 13.333, 7.5, .5, 12.833
Y1, Y2, LH = 1.78, 4.42, 2.5        # 두 줄의 위 자리와 높이. 줄 사이 0.14
A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
C = lambda h: RGBColor.from_string(h.lstrip('#').upper())
P = Presentation(); P.slide_width, P.slide_height = Inches(W), Inches(H)


def text(s, x, y, w, h, lines, size, color, face, bold=False, align='l', gap=1.2, spc=-.01):
    b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); f = b.text_frame; f.word_wrap = True
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    for i, t in enumerate(lines if isinstance(lines, list) else [lines]):
        p = f.paragraphs[0] if i == 0 else f.add_paragraph(); p.alignment = PP_ALIGN.RIGHT if align == 'r' else PP_ALIGN.LEFT; p.line_spacing = gap
        r = p.add_run(); r.text = t; r.font.size = Pt(size); r.font.color.rgb = C(color); r.font.name = face; r.font.bold = bold
        rp = r._r.get_or_add_rPr(); rp.set('spc', str(int(size * spc * 100))); rp.append(parse_xml(f'<a:ea {A} typeface="{face}"/>'))
    return b


def big(s, x, y, w, h, t, color):
    """상자에 꽉 차게 늘어나는 글. 상자의 폭과 높이가 곧 글자의 폭과 높이"""
    b = text(s, x, y, w, h, t, 96, color, 'Pretendard Black', gap=1.0, spc=-.04); b.text_frame.word_wrap = False; b.name = '늘인 글 ' + t
    bp = b._element.find('.//{*}bodyPr')
    for e in list(bp): bp.remove(e)
    bp.append(parse_xml(f'<a:prstTxWarp {A} prst="textPlain"><a:avLst><a:gd name="adj" fmla="val 50000"/></a:avLst></a:prstTxWarp>'))


def box(s, kind, x, y, w, h, fill, line=None, lw=0, adj=None):
    o = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h)); o._element.remove(o._element.find('{*}style'))
    if fill: o.fill.solid(); o.fill.fore_color.rgb = C(fill)
    else: o.fill.background()
    if line: o.line.color.rgb = C(line); o.line.width = Pt(lw)
    else: o.line.fill.background()
    if adj is not None: o.adjustments[0] = adj
    return o


def page(bg):
    s = P.slides.add_slide(P.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb = C(bg); return s


def bare(c):  # 축과 눈금이 없는 차트
    c.has_legend = False; c.has_title = False; c.font.size = Pt(10)
    for ax in (c.value_axis, c.category_axis): ax.visible = False; ax.has_major_gridlines = False; ax.has_minor_gridlines = False
    pa = c._chartSpace.find('.//{*}plotArea'); [pa.remove(e) for e in pa.findall('{*}layout')]
    pa.insert(0, parse_xml('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))


BLACK, WHITE, YELLOW, RED, MINT, BLUE, PINK = '#000000', '#FFFFFF', '#F9E609', '#ED2E19', '#2EFBCB', '#12CEFA', '#EB01A0'
SERIF, SANS = 'Noto Serif CJK KR', 'Pretendard Black'

# 1. 실적: 틈에 다섯 분기 막대
s = page(YELLOW)
text(s, L, .42, 4, .9, ['SK하이닉스', '2026년 3분기'], 20, BLACK, SANS, gap=.98)
text(s, 6.2, .42, 6.63, .9, ['매출은 24조 4,489억 원에서 104조 6,155억 원으로 328% 늘었다.', '2025년 3분기부터 다섯 분기. 회사 보도자료의 잠정 값'], 13, BLACK, SERIF, align='r', gap=1.25)
big(s, L, Y1, 3.35, LH, '1년 새', BLACK); big(s, 9.1, Y1, R - 9.1, LH, '네 배', BLACK)
d = CategoryChartData(); d.categories = ['25년 3분기', '4분기', '26년 1분기', '2분기', '3분기']; d.add_series('매출(조 원)', (24.4, 32.8, 52.6, 79.3, 104.6))
c = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(4.1), Inches(.92), Inches(4.75), Inches(Y1 + LH - .92), d).chart; bare(c); c.plots[0].gap_width = 16
c.value_axis.minimum_scale = 0; c.value_axis.maximum_scale = 118
for i in range(5):
    f = c.plots[0].series[0].points[i].format.fill; f.solid(); f.fore_color.rgb = C(RED if i == 4 else BLACK)
big(s, L, Y2, R - L, LH, '매출 104.6조 원', BLACK)

# 2. 설명: 틈에 느린 뇌파 한 굽이와 그 위의 방추파
s = page(BLACK)
text(s, L, .42, 4, .9, ['잠과 기억', '깊은 잠'], 20, BLUE, SANS, gap=.98)
text(s, 6.2, .42, 6.63, .9, ['낮에 함께 켜진 해마 세포가 뒤이은 깊은 잠에서 다시 함께 켜졌다(쥐).', 'Wilson·McNaughton 1994. 물결은 모양만 보인 그림'], 13, WHITE, SERIF, align='r', gap=1.25)
big(s, L, Y1, 3.0, LH, '자는', BLUE); big(s, 9.75, Y1, R - 9.75, LH, '동안', BLUE)
x = XyChartData(); q = x.add_series('느린 물결과 방추파')
for i in range(521):
    t = i / 520; q.add_data_point(t, -math.cos(2 * math.pi * t * 1.5) + .42 * math.exp(-((t - .345) / .062) ** 2) * math.sin(2 * math.pi * t * 34))
c = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES_NO_MARKERS, Inches(3.62), Inches(Y1 - .12), Inches(6.0), Inches(LH + .24), x).chart; bare(c)
c.value_axis.minimum_scale, c.value_axis.maximum_scale, c.category_axis.minimum_scale, c.category_axis.maximum_scale = -1.12, 1.5, 0, 1
ln = c.plots[0].series[0].format.line; ln.color.rgb = C(YELLOW); ln.width = Pt(9); c.plots[0].series[0].smooth = False
big(s, L, Y2, R - L, LH, '낮일이 다시 켜진다', BLUE)

# 3. 제안: 틈에 버스 한 대. 글자를 조금 가리고 바퀴는 아랫줄에 닿는다
s = page(RED)
text(s, L, .42, 4, .9, ['한빛시', '버스 노선 개편안'], 20, BLACK, SANS, gap=.98)
text(s, 6.2, .42, 6.63, .9, ['한 번 나가서 기다리는 시간의 합이 10.6분에서 7.9분으로 준다.', '지어낸 예: 한빛시와 모든 숫자는 지어낸 것이다'], 13, BLACK, SERIF, align='r', gap=1.25)
big(s, L, Y1, 3.75, LH, '기다림', BLACK); big(s, 9.2, Y1, R - 9.2, LH, '−2.7분', BLACK)
bx, by = 4.12, Y1 - .1
box(s, M.ROUNDED_RECTANGLE, bx, by, 5.0, 2.12, WHITE, BLACK, 5, .13)
for i in range(4): box(s, M.ROUNDED_RECTANGLE, bx + .25 + i * .88, by + .3, .74, .82, MINT, BLACK, 4, .12)
box(s, M.RECTANGLE, bx + 3.84, by + .3, .72, 1.8, MINT, BLACK, 4); box(s, M.RECTANGLE, bx + 4.17, by + .3, .05, 1.8, BLACK)
box(s, M.RECTANGLE, bx + .05, by + 1.36, 3.75, .24, YELLOW)
for wx in (.65, 2.85):
    box(s, M.OVAL, bx + wx, by + 1.62, .98, .98, BLACK); box(s, M.OVAL, bx + wx + .29, by + 1.91, .4, .4, WHITE)
big(s, L, Y2, R - L, LH, '버스 180대 그대로', BLACK)

P.save('demo.pptx')
