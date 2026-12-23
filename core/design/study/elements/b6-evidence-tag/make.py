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

# ── 근거의 세기를 제목 바로 아래 한 줄로 (2회차 시안 specimens/ppt/수면-read 2~6쪽) ──
# 내용과 숫자: facts/수면.json (Berres·Erdfelder 2021: g = 0.44, 치우침을 바로잡으면 0.28. Lee·Wilson 2002: 약 20배, 쥐)
INK, GREEN, SOFT = '#1B1D1C', '#0A6A4C', '#666C69'
p = deck(); p.slide_width = Inches(7.5); p.slide_height = Inches(10)      # 세로 3:4, 혼자 읽는 자료
def page(title, tag, body, src, n):
    s = slide(p, '#FFFFFF')
    text(s, 0.56, 0.56, 6.38, 1.4, title, size=30, color=INK, bold=True, line=1.2, name='제목(주장)')
    y = 0.56 + 0.62 * len(title) + 0.12
    text(s, 0.56, y, 6.38, 0.25, tag, size=13, color=GREEN, bold=True, name='근거의 세기(늘 제목 바로 아래)')
    text(s, 0.56, y + 0.48, 4.3, 3.0, body, size=15.5, color=INK, line=1.5, after=8, name='본문')
    text(s, 0.56, 9.4, 5.9, 0.4, src, size=10, color=SOFT, line=1.3, name='출처')
    text(s, 6.4, 9.45, 0.54, 0.25, str(n), size=10, color=SOFT, align='r', name='쪽')
    return s, y
s, y = page(['자고 나면 덜 잊는다.', '다만 차이는 보통이거나 작다'], '사람에게서 되풀이해 확인됐다',
     ['같은 시간을 깨어서 보낸 사람보다 자고 난 사람이 덜 잊는다. 논문 177편을 모은 분석에서 그 차이는 0.44였다.', '좋은 결과가 더 잘 발표되는 치우침을 바로잡자 0.28로 줄었다.'],
     'Berres·Erdfelder 2021, Psychological Bulletin. 숫자는 효과 크기(g)', 2)
cd = CategoryChartData(); cd.categories = ['잠의 이득', '치우침을 바로잡은 값']; cd.add_series('효과 크기', [0.44, 0.28])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.56), Inches(5.6), Inches(6.38), Inches(2.4), cd); gf.name = '차트'
ch = gf.chart; ch.has_legend = False; ch.has_title = False; ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False
ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = 0.7; ch.category_axis.reverse_order = True
ch.category_axis.tick_labels.font.size = Pt(13); ch.category_axis.format.line.fill.background()
pl = ch.plots[0]; pl.gap_width = 60; pl.series[0].format.fill.solid(); pl.series[0].format.fill.fore_color.rgb = rgb(GREEN)
pl.has_data_labels = True; pl.data_labels.font.size = Pt(16); pl.data_labels.font.bold = True; pl.data_labels.number_format = '0.00'; pl.data_labels.number_format_is_linked = False
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
text(s, 0.56, 5.2, 4, 0.3, '기억에 미친 효과 크기', size=12, color=INK, bold=True, name='차트 이름')
page(['낮에 켜진 순서가', '깊은 잠에서 약 20배', '빠르게 다시 켜진다'], '쥐에서 확인됐다. 사람의 값이 아니다',
     ['쥐가 길을 달리면 자리마다 다른 해마 세포가 차례로 켜진다. 뒤이은 깊은 잠에서 같은 순서가 다시 켜졌다.', '한 번의 되풀이는 약 0.1초다.'],
     'Lee·Wilson 2002, Neuron', 4)
s, y = page(['세 물결이 겹칠 때', '굳는다고 본다'], '겹침은 사람의 뇌 안에서 쟀다. 기억이 옮겨 간다는 것은 가설이다',
     ['느린 물결의 오르막에 방추파가 올라타고, 방추파의 골마다 해마의 잔물결이 들어간다.', '이때 기억이 겉질에 자리 잡는다고 본다.'],
     'Staresina 외 2015, Nature Neuroscience(뇌전증 환자 12명)', 5)
text(s, 0.56, 6.6, 6.38, 1.6, ['이 줄에 쓰는 말은 넷뿐이다', '사람에게서 되풀이해 확인됐다 / 사람에게서 쟀다 / 동물에서 확인됐다 / 가설이다'], size=12, color=SOFT, line=1.5, name='쓰는 말의 목록')
p.save(os.path.join(HERE, 'demo.pptx'))
