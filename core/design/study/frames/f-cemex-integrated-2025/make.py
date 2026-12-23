#!/usr/bin/env python3
"""f-cemex-integrated-2025: 가로 쪽, 왼쪽 차례 기둥, 남색 제목과 색 머리 넷. 같은 틀로 내용이 다른 석 장. python3 make.py"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree

W, H = 12.8, 8.0   # 원본과 같은 가로 16:10 (1280×800pt)
WHT, INK, NAVY, BLUE, GREEN, PURP, PANEL, PALE = 'FFFFFF', '1A1A1A', '0000B2', '388EF3', '53CC7F', '9B4DF5', 'F3F3F6', 'E6ECFB'
rgb = lambda h: RGBColor.from_string(h)
X = lambda p: Inches(W * p / 100)
Y = lambda p: Inches(H * p / 100)

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(W), Inches(H)

def font(run, size, color=INK, face='Pretendard Light', bold=False):
    f = run.font; f.size = Pt(size); f.bold = bold; f.color.rgb = rgb(color); f.name = face
    rp = run._r.get_or_add_rPr()
    for tag in ('a:ea', 'a:cs'):
        e = rp.find(qn(tag))
        if e is None: e = etree.SubElement(rp, qn(tag))
        e.set('typeface', face)

def text(s, x, y, w, h, lines, size=15, color=INK, face='Pretendard', align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, sp=1.0):
    """lines: 글줄 목록. 한 줄은 문자열이거나 [(글, 크기, 색, 글꼴)…]"""
    tb = s.shapes.add_textbox(X(x), Y(y), X(w), Y(h)); tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0; tf.vertical_anchor = anchor
    for i, ln in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align; p.line_spacing = sp
        for part in ([(ln, size, color, face)] if isinstance(ln, str) else ln):
            t, sz, c, fc = (list(part) + [None] * 3)[:4]
            r = p.add_run(); r.text = t; font(r, sz or size, c or color, fc or face)
    return tb

def box(s, x, y, w, h, fill=None, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE):
    b = s.shapes.add_shape(shape, X(x), Y(y), X(w), Y(h))
    st = b._element.find(qn('p:style'))
    if st is not None: b._element.remove(st)   # 테마 그림자와 테두리를 뗀다
    if fill: b.fill.solid(); b.fill.fore_color.rgb = rgb(fill)
    else: b.fill.background()
    if line: b.line.color.rgb = rgb(line); b.line.width = Pt(lw)
    else: b.line.fill.background()
    return b

def rule(s, x1, y1, x2, y2, color=INK, lw=1.0, arrow=False, dash=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, X(x1), Y(y1), X(x2), Y(y2)); c.line.color.rgb = rgb(color); c.line.width = Pt(lw)
    ln = c.line._get_or_add_ln()
    if dash: etree.SubElement(ln, qn('a:prstDash')).set('val', 'sysDot')
    if arrow:
        for tag in ('a:headEnd', 'a:tailEnd'): etree.SubElement(ln, qn(tag)).set('type', 'arrow')
    return c

def chart_style(ch, size=10):
    ch.has_legend = False; ch.has_title = False; ch.font.size = Pt(size); ch.font.name = 'Pretendard'; ch.font.color.rgb = rgb(INK)
    va, ca = ch.value_axis, ch.category_axis
    va.visible = False; va.has_major_gridlines = False
    ca.format.line.color.rgb = rgb(INK); ca.format.line.width = Pt(1); ca.has_major_gridlines = False
    from pptx.enum.chart import XL_TICK_MARK
    ca.major_tick_mark = XL_TICK_MARK.NONE
    return ch


SECTIONS = ['회사', '전략', '실적', '제안', '설명', '붙임']
def page(n, sec, subs, cur, t1, t2):
    """왼쪽 차례 기둥(폭 15.7%)과 세로줄, 파란 제목 두 줄"""
    s = prs.slides.add_slide(prs.slide_layouts[6]); box(s, 0, 0, 100, 100, fill=WHT)
    box(s, 15.7, 0, 0.08, 100, fill=INK)
    box(s, 1.7, 7.6, 12, 2.1, fill=NAVY); text(s, 2.1, 7.6, 11, 2.1, '차 례', size=8, color=WHT, face='Pretendard Medium', anchor=MSO_ANCHOR.MIDDLE)
    y = 11.6
    for name in SECTIONS:
        on = name == sec
        text(s, 1.7, y, 13, 2.4, name, size=9, color=NAVY if on else INK, face='Pretendard SemiBold' if on else 'Pretendard'); y += 3.0
        if on:
            for sb in subs:
                text(s, 1.7, y, 13.5, 2, [[('·  ' if sb == cur else '    ', 7.5, NAVY), (sb, 7.5, NAVY if sb == cur else INK, 'Pretendard SemiBold' if sb == cur else 'Pretendard')]]); y += 2.55
            y += 0.4
    text(s, 1.7, 95.8, 14, 2, [[(str(n), 6.5, NAVY), ('      지어낸 보고서 2026', 6.5, NAVY)]])
    text(s, 18.7, 6.2, 70, 5.4, t1, size=24, color=NAVY, face='Pretendard Medium', anchor=MSO_ANCHOR.MIDDLE)
    text(s, 18.7, 11.6, 78, 3.6, t2, size=15, color=NAVY, face='Pretendard Light', anchor=MSO_ANCHOR.MIDDLE)
    return s
def para(s, x, y, w, h, t, color=INK, size=8.5): text(s, x, y, w, h, t, size=size, color=color, face='Pretendard Light', sp=1.38)
def head3(s, x, y, w, t): text(s, x, y, w, 3, t, size=10, color=NAVY, face='Pretendard Medium')
def mini(s, x, y, w, h, ttl, cats, vals, fmt='0.0'):
    text(s, x, y, w, 5, ttl, size=7.5, color=NAVY, face='Pretendard SemiBold', sp=1.2)
    cd = CategoryChartData(); cd.categories = cats; cd.add_series('값', vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, X(x - 0.6), Y(y + 5.5), X(w), Y(h), cd); ch = chart_style(gf.chart, 8); pl = ch.plots[0]; pl.gap_width = 110; ch.value_axis.minimum_scale = 0   # 막대는 0에서 시작한다
    ch.category_axis.format.line.fill.background()
    for i, col in enumerate((NAVY, '0A27C8', BLUE)):
        pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(col)
    pl.has_data_labels = True; dl = pl.data_labels; dl.position = XL_LABEL_POSITION.INSIDE_END; dl.font.size = Pt(8); dl.font.color.rgb = rgb(WHT); dl.number_format = fmt; dl.number_format_is_linked = False
    tx = dl._element.get_or_add_txPr(); tx.find(qn('a:bodyPr')).set('rot', '-5400000'); tx.find(qn('a:bodyPr')).set('vert', 'horz')

# ───────── 1장 실적 쪽: 글 두 단 + 회색 판의 작은 차트 셋 + 표 (지어낸 예)
s = page(26, '실적', ['한눈에 보기', '부문별 결과'], '한눈에 보기', '실적 한눈에 보기', '체질을 바꾼 한 해, 2026년 3분기까지')
para(s, 18.7, 19.5, 18.3, 30, '지어낸 회사의 지어낸 숫자다. 틀을 보이려는 예이며 실제 회사의 실적이 아니다.\n\n올해는 두 구간으로 갈렸다. 상반기는 환율과 수요가 발목을 잡았고 하반기에는 비용을 줄인 효과가 숫자로 나타났다.')
head3(s, 18.7, 40, 18, '현금이 더 많이 남았다'); para(s, 18.7, 44, 18.3, 30, '영업에서 번 현금은 1.2조 원으로 한 해 전보다 15% 늘었다. 세금과 이자가 줄었고 설비 투자를 가려서 했기 때문이다.')
para(s, 38.7, 19.5, 18.3, 12, '하반기의 영업이익률은 17%로, 상반기보다 3%포인트 높다.')
head3(s, 38.7, 27.5, 18, '이익이 돌아왔다'); para(s, 38.7, 31.5, 18.3, 30, '영업이익은 한 해 전보다 1% 늘었다. 비용 절감으로 아낀 돈이 대부분이고, 주요 시장의 가격도 조금 나아졌다.')
head3(s, 38.7, 44.5, 18, '사업을 정리했다'); para(s, 38.7, 48.5, 18.3, 26, '두 나라의 사업을 팔고 받은 돈으로 골재 사업의 지분을 늘렸다.')
box(s, 58.6, 16.8, 38, 28, fill=PANEL)
mini(s, 62.8, 19.6, 10, 18, ['영업이익', '(조 원)'], ['2024', '2025', '2026'], [3.1, 3.0, 3.1])
mini(s, 74.4, 19.6, 10, 18, ['영업 현금', '(조 원)'], ['2024', '2025', '2026'], [1.2, 1.1, 1.2])
mini(s, 86, 19.6, 10, 18, ['빚의 배수', '(배)'], ['2024', '2025', '2026'], [2.06, 1.81, 1.63], fmt='0.00"배"')
rows = [('(조 원, 지어낸 예)', '2026', '2025', '바뀐 폭'), ('매출', '16.1', '16.0', '0.4%'), ('영업이익', '3.1', '3.0', '0.8%'), ('순이익', '0.96', '0.94', '2.2%'), ('영업 현금', '1.2', '1.1', '14.8%'), ('자산', '28.9', '27.3', '6.0%'), ('빚', '6.8', '6.7', '1.2%'), ('자본', '13.6', '12.5', '9.3%')]
gt = s.shapes.add_table(len(rows), 4, X(58.6), Y(48.3), X(38), Y(2.9 * len(rows))); tb = gt.table
tp = gt._element.graphic.graphicData.tbl.tblPr; tp.set('firstRow', '0'); tp.set('bandRow', '0'); sid = tp.find(qn('a:tableStyleId'))
if sid is not None: sid.text = '{2D5ABB26-0587-4C30-8999-92F81FD0307C}'
for j, wd in enumerate((21.5, 5.5, 5.5, 5.5)): tb.columns[j].width = X(wd)
for i, r in enumerate(rows):
    tb.rows[i].height = Y(2.9)
    for j, v in enumerate(r):
        c = tb.cell(i, j); c.margin_top = c.margin_bottom = 0; c.fill.solid(); c.fill.fore_color.rgb = rgb(PALE if j == 1 else WHT)
        tf = c.text_frame; tf.text = v; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT; c.vertical_anchor = MSO_ANCHOR.MIDDLE
        font(p.runs[0], 8.5, NAVY if (i == 0 and j) else INK, 'Pretendard SemiBold' if (i == 0 and j) else 'Pretendard Light')
        tcPr = c._tc.get_or_add_tcPr()
        for side in ('a:lnL', 'a:lnR', 'a:lnT'):
            ln = etree.SubElement(tcPr, qn(side)); ln.set('w', '0'); etree.SubElement(ln, qn('a:noFill'))
        ln = etree.SubElement(tcPr, qn('a:lnB')); ln.set('w', str(Pt(0.75))); sf = etree.SubElement(ln, qn('a:solidFill')); etree.SubElement(sf, qn('a:srgbClr')).set('val', NAVY)
        for e in list(tcPr):
            if e.tag == qn('a:solidFill'): tcPr.remove(e); tcPr.append(e)
text(s, 58.6, 73.5, 38, 4, '1   모든 값은 지어낸 예다. 차트와 표는 눌러서 고칠 수 있다.', size=6, color=INK, face='Pretendard Light')

# ───────── 2장 묶어 보이는 쪽: 색 머리 넷 아래 목록, 아래는 그림 띠 (제안: 버스 노선, 지어낸 예)
s = page(11, '제안', ['왜 고치나', '무엇을 바꾸나', '손해 보는 곳'], '무엇을 바꾸나', '무엇을 바꾸나', '새벌시 버스 노선 개편안, 지어낸 예')
b = box(s, 15.78, 62, 84.22, 38, fill='BFD9EE'); b.fill.gradient(); b.fill.gradient_angle = 270; st = b.fill.gradient_stops
st[0].color.rgb = rgb(WHT); st[0].position = 0; st[1].color.rgb = rgb('6FA6C9'); st[1].position = 1
b = box(s, 15.78, 84, 84.22, 16, fill='3E6B3A'); b.fill.gradient(); b.fill.gradient_angle = 270; st = b.fill.gradient_stops
st[0].color.rgb = rgb('7FA36A'); st[0].position = 0; st[1].color.rgb = rgb('2F5230'); st[1].position = 1
text(s, 18.7, 16, 40, 3.2, '2027년에 바뀌는 것', size=12, color=NAVY, face='Pretendard Medium'); box(s, 18.7, 19.4, 78, 0.12, fill=NAVY)
cols = [(BLUE, '곧게 펴는 간선', '돌아가던 간선 셋을 곧게 편다.', ['1번 시청에서 항구까지 9분 단축', '4번 대학에서 역까지 6분 단축', '9번은 강변로로 옮긴다', '세 노선의 배차 간격 6분']),
        (GREEN, '새로 놓는 순환선', '구도심을 한 바퀴 도는 7번을 놓는다.', ['한 바퀴 38분', '간선 셋과 다섯 곳에서 만난다', '하루 3만 7천 명이 탈 것으로 본다', '전기 버스 12대']),
        (PURP, '합치는 노선', '겹치는 일곱 노선을 셋으로 합친다.', ['겹치는 구간 41km가 12km로', '빈 차로 다니는 거리 22% 감소', '기사 근무표는 그대로']),
        (NAVY, '손해 보는 곳', '숨기지 않고 적는다.', ['강변 3동 배차 8분에서 12분', '산마루 1동 배차 8분에서 12분', '두 곳에 순환선 정류장을 더 둔다'])]
for i, (col, hd, lead, bl) in enumerate(cols):
    x = 18.7 + i * 19.9
    box(s, x, 21, 18.3, 3.1, fill=col); text(s, x + 0.6, 21, 17.5, 3.1, hd, size=10, color=WHT, face='Pretendard Medium', anchor=MSO_ANCHOR.MIDDLE)
    para(s, x, 25.6, 18.3, 5, lead)
    for k, t in enumerate(bl):
        box(s, x + 0.15, 31.9 + k * 3.6, 0.32, 0.5, fill=NAVY); para(s, x + 1.2, 30.8 + k * 3.6, 17, 3.4, t)
text(s, 18.7, 94.6, 60, 2.4, '그림 자리: 원본은 풍경 사진이 아래 40%를 채운다. 여기서는 그라데이션으로 대신했다.', size=6.5, color=WHT, face='Pretendard Light')

# ───────── 3장 한눈에 보는 쪽: 파란 글 판 하나와 숫자가 든 그림 기둥 셋 (설명: 잠과 기억)
s = page(8, '설명', ['잠과 기억', '단계별 비중', '참고한 글'], '잠과 기억', '잠과 기억', '잠든 사이 기억이 굳는 차례, 교과서 어림값')
def panel(x, w, c1, c2):
    b = box(s, x, 18, w, 77, fill=c1); b.fill.gradient(); b.fill.gradient_angle = 270; st = b.fill.gradient_stops
    st[0].color.rgb = rgb(c1); st[0].position = 0; st[1].color.rgb = rgb(c2); st[1].position = 1
panel(15.78, 29, '1A3BD6', '0A1FA8'); panel(44.78, 17.2, '2D63C8', '6FA6DD'); panel(61.98, 17.3, '14309E', '3B6FD0'); panel(79.28, 17.5, '2F7BDE', '1B2F8A')
text(s, 18.7, 20, 24, 12, '잠은 쉬는 시간이 아니라 낮에 겪은 일을 골라 오래 남기는 시간이다.', size=11.5, color=WHT, face='Pretendard Medium', sp=1.25)
text(s, 18.7, 32.5, 24, 3, '어떻게 굳는가', size=8.5, color=WHT, face='Pretendard SemiBold')
para(s, 18.7, 35.4, 24.5, 40, '낮에는 해마가 겪은 일을 임시로 적어 둔다. 깊은 잠에 들면 대뇌피질의 느린 뇌파, 시상의 수면 방추, 해마의 빠른 물결이 때를 맞추고, 그때 해마가 낮의 일을 다시 틀어 대뇌피질로 옮긴다. 깊은 잠은 밤의 앞쪽에 몰려 있다. 아래 숫자는 어른의 하룻밤을 어림한 값이다.', color=WHT)
def stat(x, y, big, small):
    text(s, x, y, 16, 5.2, big, size=22, color=WHT, face='Pretendard Light', anchor=MSO_ANCHOR.MIDDLE); text(s, x, y + 5.3, 15, 6, small, size=8.5, color=WHT, face='Pretendard', sp=1.2)
text(s, 46.2, 20, 15, 3, '하룻밤 한눈에', size=8.5, color=WHT, face='Pretendard SemiBold')
stat(46.2, 23.6, '90분쯤', ['한 주기의 길이']); stat(46.2, 35.6, '4~5번', ['하룻밤에 되풀이되는 주기']); stat(46.2, 47.6, '20%쯤', ['깊은 잠의 비중'])
stat(63.4, 23.6, '1Hz 안팎', ['느린 뇌파', '대뇌피질']); stat(63.4, 37.6, '12~15Hz', ['수면 방추', '시상'])
stat(80.7, 23.6, '50%쯤', ['얕은 잠 2단계']); stat(80.7, 35.6, '25%쯤', ['렘수면']); stat(80.7, 47.6, '5%쯤', ['얕은 잠 1단계'])
prs.save('demo.pptx')
