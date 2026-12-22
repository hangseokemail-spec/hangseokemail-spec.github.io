# -*- coding: utf-8 -*-
# python-pptx로 편집되는 demo.pptx를 만든다. 글은 모두 글상자, 차트는 진짜 차트 개체.
# 실행: python3 make.py  →  demo.pptx (그림은 soffice --headless --convert-to pdf 뒤 pdftoppm -r 60 -jpeg)
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.dml import MSO_LINE
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_MARKER_STYLE
from pptx.oxml.ns import qn
from lxml import etree

SANS = 'Pretendard'          # 없으면 Noto Sans KR로 바뀐다
SERIF = 'Noto Serif KR'
W, H = 13.333, 7.5           # 16:9, 인치
AL = {'l': PP_ALIGN.LEFT, 'c': PP_ALIGN.CENTER, 'r': PP_ALIGN.RIGHT}
AN = {'t': MSO_ANCHOR.TOP, 'm': MSO_ANCHOR.MIDDLE, 'b': MSO_ANCHOR.BOTTOM}

def rgb(h): return RGBColor.from_string(h.lstrip('#').upper())

def deck():
    p = Presentation(); p.slide_width = Inches(W); p.slide_height = Inches(H); return p

def slide(p, bg):
    s = p.slides.add_slide(p.slide_layouts[6])
    f = s.background.fill; f.solid(); f.fore_color.rgb = rgb(bg); return s

def _font(r, name, size, color, bold, italic, hl):
    r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
    r.font.color.rgb = rgb(color); r.font.name = name
    rPr = r._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        e = etree.SubElement(rPr, qn(tag)); e.set('typeface', name)
    if hl:                                   # 형광펜: 글자 뒤 배경색
        h = etree.Element(qn('a:highlight')); c = etree.SubElement(h, qn('a:srgbClr')); c.set('val', hl.lstrip('#').upper())
        rPr.find(qn('a:latin')).addprevious(h)

def text(s, x, y, w, h, paras, size=18, color='#000000', bold=False, italic=False,
         align='l', anchor='t', font=SANS, name=None, line=1.15, after=0):
    """paras: 문자열, 또는 문단 목록. 문단은 문자열이거나 (글, {size,color,bold,italic,hl,font}) 조각 목록."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name: tb.name = name
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = AN[anchor]
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    if isinstance(paras, str): paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = AL[align]; p.line_spacing = line; p.space_after = Pt(after)
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            r = p.add_run(); r.text = t
            _font(r, o.get('font', font), o.get('size', size), o.get('color', color),
                  o.get('bold', bold), o.get('italic', italic), o.get('hl'))
    return tb

def box(s, x, y, w, h, fill=None, line=None, lw=0.75, name=None, shape=MSO_SHAPE.RECTANGLE):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name: b.name = name
    b.shadow.inherit = False
    if fill: b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
    else: b.fill.background()
    if line: b.line.color.rgb = rgb(line); b.line.width = Pt(lw)
    else: b.line.fill.background()
    return b

def rule(s, x1, y1, x2, y2, color, lw=1.0, dash=False, arrow=False, name=None):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    if name: c.name = name
    st = c._element.find(qn('p:style'))          # 테마가 몰래 붙이는 그림자를 없앤다
    if st is not None: c._element.remove(st)
    c.line.color.rgb = rgb(color); c.line.width = Pt(lw)
    if dash: c.line.dash_style = MSO_LINE.DASH
    if arrow:
        e = etree.SubElement(c.line._get_or_add_ln(), qn('a:tailEnd')); e.set('type', 'triangle')
    return c

def clear_chart_bg(chart):
    """차트 바탕과 그림 영역을 투명하게(어두운 바탕 위에서 흰 판이 뜨지 않게)."""
    cs = chart._chartSpace
    sp = etree.Element(qn('c:spPr')); etree.SubElement(sp, qn('a:noFill'))
    ln = etree.SubElement(sp, qn('a:ln')); etree.SubElement(ln, qn('a:noFill'))
    cs.find(qn('c:chart')).addnext(sp)
    pa = cs.find(qn('c:chart')).find(qn('c:plotArea'))
    sp2 = etree.SubElement(pa, qn('c:spPr')); etree.SubElement(sp2, qn('a:noFill'))

def axis(ax, lo, hi, unit, color, size=11, line='#666666', fmt=None, grid=False):
    ax.minimum_scale = lo; ax.maximum_scale = hi; ax.major_unit = unit
    ax.has_major_gridlines = grid
    ax.tick_labels.font.size = Pt(size); ax.tick_labels.font.color.rgb = rgb(color); ax.tick_labels.font.name = SANS
    ax.format.line.color.rgb = rgb(line); ax.format.line.width = Pt(0.75)
    if fmt: ax.tick_labels.number_format = fmt; ax.tick_labels.number_format_is_linked = False

HERE = os.path.dirname(os.path.abspath(__file__))

# ── 정할 것 한 쪽과 의결 문안 (2회차 시안 specimens/ppt/버스-decide 1쪽과 7쪽) ──
# 지어낸 예: facts/버스.json. A4 가로로 인쇄해 읽는다. 말하는 사람이 없다.
INK, BLUE, RED, SOFT, RULE = '#161616', '#1F3F8F', '#9B2226', '#6B6B6B', '#C9C9C9'
PW, PH, M = 11.69, 8.27, 0.67
p = deck(); p.slide_width = Inches(PW); p.slide_height = Inches(PH)
def foot(s, n):
    text(s, M, PH - 0.55, 8, 0.25, '지어낸 예: 한빛시와 모든 이름, 숫자, 의견은 지어낸 것이다.', size=9.5, color=SOFT, name='알림')
    text(s, PW - M - 0.5, PH - 0.55, 0.5, 0.25, str(n), size=9.5, color=SOFT, align='r', name='쪽')
# 1) 첫 쪽: 정할 것 하나를 제목으로, 그 아래 다섯 줄. 줄마다 근거가 있는 쪽 번호
s = slide(p, '#FFFFFF')
text(s, M, 0.55, 9, 0.25, '한빛시의회 의안 설명 자료, 버스 노선 개편 예산', size=10.5, color=SOFT, name='문서 이름')
text(s, M, 0.9, PW - 2 * M, 1.6, ['시내버스 노선 개편에', '시비 72억 원을 쓰도록 승인을 청합니다'], size=36, color=INK, font=SERIF, bold=True, line=1.25, name='정할 것(제목)')
R = [('드는 돈', '처음 한 번 180억 원이 든다. 나랏돈 72억, 도비 36억, 시비 72억 원이다. 버스는 180대 그대로여서 개편 때문에 더 드는 한 해 운영비는 없다.', '3쪽'),
     ('얻는 것', '승객이 겪는 평균 배차가 16.3분에서 10.5분으로 짧아진다. 2032년 운영 적자는 500.1억 원이 아니라 419.3억 원으로 예상한다.', '2, 4쪽'),
     ('시민이 치르는 것', '한 번 나갈 때 타는 횟수가 1.3번에서 1.5번으로 늘고, 정류장까지 평균 38m를 더 걷는다.', '5쪽'),
     ('틀릴 수 있는 곳', '승객이 예상만큼 늘어야 2030년에 180억 원을 되찾는다.', '6쪽'),
     ('줄이는 방법', '간선 네 노선을 석 달 먼저 시범으로 돌리고, 나머지 노선은 그 결과를 보고 바꾼다.', '7쪽')]
y = 2.85; rule(s, M, y, PW - M, y, INK, 1.0, name='윗줄')
for a, b, c in R:
    text(s, M, y, 1.9, 0.9, a, size=13.5, color=INK, bold=True, anchor='m', name='줄 이름')
    text(s, M + 2.05, y, 7.3, 0.9, b, size=13.5, color=INK, line=1.4, anchor='m', name='한두 문장')
    text(s, PW - M - 1.0, y, 0.95, 0.9, c, size=12.5, color=SOFT, align='r', anchor='m', name='근거 쪽')
    y += 0.9; rule(s, M, y, PW - M, y, RULE, 0.75, name='줄 사이')
foot(s, 1)
# 2) 끝 쪽: 두 길을 나란히, 그 아래 의결 문안과 표시할 칸
s = slide(p, '#FFFFFF')
text(s, M, 0.5, PW - 2 * M, 0.5, '승인하면 간선 네 노선의 석 달 시범부터 시작한다', size=25, color=INK, font=SERIF, bold=True, name='제목')
T = [('', '승인하면', '보류하고 그대로 두면'), ('처음 드는 돈', '180억 원, 이 가운데 시비 72억 원', '없음'), ('2027년 운영 적자', '334.8억 원', '364.7억 원'),
     ('2032년 운영 적자', '419.3억 원', '500.1억 원'), ('승객이 겪는 평균 배차', '10.5분', '16.3분'), ('한 번 나갈 때 타는 횟수', '1.5번', '1.3번')]
y = 1.2; rule(s, M, y, PW - M, y, INK, 1.0, name='윗줄')
for i, (a, b, c) in enumerate(T):
    text(s, M, y, 2.6, 0.47, a, size=14, color=SOFT, anchor='m', name='견줄 것')
    text(s, M + 2.75, y, 3.9, 0.47, b, size=14, color=BLUE if i == 0 else INK, bold=i == 0, anchor='m', name='승인')
    text(s, M + 6.8, y, 3.5, 0.47, c, size=14, color=RED if i == 0 else INK, bold=i == 0, anchor='m', name='보류')
    y += 0.47; rule(s, M, y, PW - M, y, RULE, 0.75, name='줄 사이')
text(s, M, 4.45, 3, 0.25, '의결 문안', size=12, color=SOFT, bold=True, name='문안 머리')
text(s, M, 4.8, PW - 2 * M, 1.6, ['한빛시 시내버스 노선 개편 예산 180억 원 가운데 시비 72억 원을 승인한다.', '간선 100, 200, 300, 400번을 석 달 시범으로 먼저 운영하고, 나머지 노선은 그 결과를 보고 바꾼다.'],
     size=19, color=INK, font=SERIF, line=1.5, name='의결 문안')
for i, n in enumerate(('승인', '보류')):
    box(s, M + i * 1.8, 6.85, 0.3, 0.3, line=INK, lw=1.5, name=f'{n} 칸'); text(s, M + 0.45 + i * 1.8, 6.83, 1.0, 0.34, n, size=16, color=INK, bold=True, anchor='m', name=f'{n} 글')
foot(s, 7)
p.save(os.path.join(HERE, 'demo.pptx'))
