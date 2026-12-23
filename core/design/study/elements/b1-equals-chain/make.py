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

# ── 등식 제목을 말줄임표로 잇고, 갈피 장으로 끊는다 (BOND 'Trends – AI' 2025, 10~15쪽의 짜임) ──
# 내용: 메모리 반도체 회사의 분기 실적 꼴. 숫자는 자리만 잡은 지어낸 예다(공시 숫자로 바꿔 넣을 것).
BAND, INK, MUTE, NOTE, BAR, RED = '#005179', '#595959', '#696969', '#B5B5B5', '#375F93', '#C0504D'
SECTION = '메모리 가격 = 실적을 끌어올린 힘'

def frame(p, title, page, foot=True):
    s = slide(p, '#FFFFFF')
    box(s, 0, 0, W, 0.94, fill=BAND, name='머리띠(높이는 쪽의 12.5%)')
    if title: text(s, 0.33, 0, W - 0.66, 0.94, title, size=22, color='#FFFFFF', anchor='m', line=1.08, name='등식 제목')
    rule(s, 0, 7.2, W, 7.2, '#8C8C8C', 0.75, name='바닥선')
    text(s, 0.36, 7.24, 2.5, 0.22, '지어낸 예', size=10, color=INK, bold=True, font=SERIF, name='왼쪽 아래 표지')
    if foot: text(s, 3.5, 7.26, W - 7, 0.2, SECTION, size=7.5, color=INK, bold=True, align='c', name='지금 있는 갈피')
    text(s, W - 1.2, 7.26, 0.8, 0.2, str(page), size=9, color='#8C8C8C', align='r', name='쪽')
    return s

def chart(s, kind, cats, vals, fmt, top):
    cd = CategoryChartData(); cd.categories = cats; cd.add_series('값', vals)
    gf = s.shapes.add_chart(kind, Inches(1.4), Inches(1.75), Inches(10.5), Inches(4.65), cd); gf.name = '차트'
    ch = gf.chart; ch.has_legend = False; ch.has_title = False
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False
    ch.value_axis.minimum_scale = 0; ch.value_axis.maximum_scale = top
    ca = ch.category_axis; ca.tick_labels.font.size = Pt(11); ca.tick_labels.font.color.rgb = rgb(INK)
    ca.format.line.color.rgb = rgb('#8C8C8C'); ca.has_major_gridlines = False
    pl = ch.plots[0]; pl.has_data_labels = True
    dl = pl.data_labels; dl.font.size = Pt(11); dl.font.color.rgb = rgb(INK); dl.number_format = fmt; dl.number_format_is_linked = False
    return ch, pl

p = deck()
# 1) 갈피 장: 머리띠는 비우고, 가운데 두 줄. 윗줄은 '=' 로 끝난다
s = frame(p, None, 1, foot=False)
text(s, 0, 2.55, W, 2.4, ['메모리 가격 =', '', '실적을 끌어올린 힘'], size=28, color=MUTE, align='c', anchor='m', name='갈피 두 줄')

# 2) 앞 장: 제목 끝이 말줄임표
cats = ["'24 4분기", "'25 1분기", "'25 2분기", "'25 3분기", "'25 4분기", "'26 1분기", "'26 2분기", "'26 3분기"]
s = frame(p, ['서버용 D램 값이 여덟 분기 내리 오른 덕에', '매출이 2.3배가 되었고…'], 2)
text(s, 0, 1.2, W, 0.4, '분기 매출(조 원) – 지어낸 숫자', size=15, color=INK, bold=True, align='c', name='차트 이름')
ch, pl = chart(s, XL_CHART_TYPE.COLUMN_CLUSTERED, cats, [14, 15, 17, 19, 22, 25, 29, 32], '0', 38)
pl.gap_width = 90; ser = pl.series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = rgb(BAR)
dl = pl.data_labels; dl.position = XL_LABEL_POSITION.OUTSIDE_END
text(s, 8.2, 1.62, 1.9, 0.4, '2.3배', size=20, color=BAR, bold=True, align='r', name='한 가지 주석')
rule(s, 10.2, 1.9, 10.82, 2.2, BAR, 1.25, arrow=True, name='주석 화살표')
text(s, 0.36, 6.62, W - 0.72, 0.5, ['주: 숫자는 꼴을 보이려고 꾸민 것이다. 실제 자료를 만들 때는 회사 공시의 값과 날짜를 이 줄에 적는다.'],
     size=8, color=NOTE, italic=True, name='주와 출처')

# 3) 뒤 장: 제목 처음이 말줄임표. 앞 장의 문장을 받아 끝낸다
s = frame(p, ['…영업이익률은 같은 동안 21%에서 47%로', '두 배를 넘겼다'], 3)
text(s, 0, 1.2, W, 0.4, '분기 영업이익률(%) – 지어낸 숫자', size=15, color=INK, bold=True, align='c', name='차트 이름')
ch, pl = chart(s, XL_CHART_TYPE.LINE_MARKERS, cats, [21, 24, 29, 33, 38, 41, 45, 47], '0"%"', 58)
ser = pl.series[0]; ser.smooth = False; ser.format.line.color.rgb = rgb(RED); ser.format.line.width = Pt(2.5)
ser.marker.style = XL_MARKER_STYLE.CIRCLE; ser.marker.size = 8
ser.marker.format.fill.solid(); ser.marker.format.fill.fore_color.rgb = rgb('#FFFFFF'); ser.marker.format.line.color.rgb = rgb(RED)
pl.data_labels.position = XL_LABEL_POSITION.ABOVE
text(s, 0.36, 6.62, W - 0.72, 0.5, ['주: 숫자는 꼴을 보이려고 꾸민 것이다. 실제 자료를 만들 때는 회사 공시의 값과 날짜를 이 줄에 적는다.'],
     size=8, color=NOTE, italic=True, name='주와 출처')
p.save(os.path.join(HERE, 'demo.pptx'))
