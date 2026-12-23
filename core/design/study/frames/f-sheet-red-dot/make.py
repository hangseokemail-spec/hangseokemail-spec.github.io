# 거친 회색 바탕 위 흰 종이 한 장, 왼쪽 위 붉은 점, 맨 아래 결론 한 줄. 색은 검정·회색·빨강 셋뿐. 960x540pt.
# 숫자는 facts/버스.json(지어낸 예), 수면은 facts/수면.json.
import numpy as np, io
from PIL import Image, ImageFilter
from bones import *
from pptx.enum.shapes import MSO_SHAPE as S
rng = np.random.default_rng(3)                  # 종이결: 어두운 얼룩 둘과 잔 알갱이. 우리가 셈으로 만든 무늬
y, x = np.mgrid[0:540, 0:960]; a = 221 - 20 * np.exp(-(((x - 760) / 260) ** 2 + ((y - 120) / 200) ** 2)) - 17 * np.exp(-(((x - 150) / 240) ** 2 + ((y - 430) / 170) ** 2))
a = a + rng.normal(0, 5, a.shape); im = Image.fromarray(np.clip(np.stack([a, a, a + 3], -1), 0, 255).astype('uint8')); buf = io.BytesIO(); im.save(buf, 'JPEG', quality=72)
D = Deck({'dk1': '121212', 'lt1': 'FBFBFB', 'dk2': '6B6B70', 'lt2': 'F2F2F5', 'accent1': 'E2041B', 'accent2': 'D0CFD4'},
 {'바탕만': [('제목', 'title', 0, 80, 150, 800, 190, 48, True, '오늘의 한마디', 'tx1', 'ctr', 'ctr')],
  '종이 한 장': [('제목', 'title', 0, 66, 60, 640, 48, 34, True, '물음이나 이름', 'tx1', 'ctr'), ('곁말', 'body', 11, 700, 74, 194, 22, 14, False, '갈래', 'tx2', 't', 'r'),
            ('결론', 'body', 12, 80, 434, 800, 40, 26, True, '결론 한 줄', 'tx1', 'ctr', 'ctr')]}, num=None)
for n, l in D.L.items():                         # 바탕 무늬와 종이는 배치에 깔아 장마다 되풀이하지 않는다
    pic = l.shapes._spTree; _, rid = l.part.get_or_add_image_part(io.BytesIO(buf.getvalue()))
    pic.insert(2, parse_xml(f'<p:pic {NS}><p:nvPicPr><p:cNvPr id="80" name="거친 바탕"/><p:cNvPicPr/><p:nvPr userDrawn="1"/></p:nvPicPr><p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{E(960)}" cy="{E(540)}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'))
    if n == '종이 한 장':
        def sp(i, nm, g, x, y, w, h, c, adj=''): return parse_xml(f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{i}" name="{nm}"/><p:cNvSpPr/><p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{E(x)}" y="{E(y)}"/><a:ext cx="{E(w)}" cy="{E(h)}"/></a:xfrm><a:prstGeom prst="{g}"><a:avLst>{adj}</a:avLst></a:prstGeom><a:solidFill><a:schemeClr val="{c}"/></a:solidFill><a:ln><a:noFill/></a:ln></p:spPr></p:sp>')
        pic.insert(3, sp(81, '흰 종이', 'roundRect', 24, 24, 912, 492, 'bg1', '<a:gd name="adj" fmla="val 4200"/>')); pic.insert(4, sp(82, '붉은 점', 'ellipse', 44, 45, 8, 8, 'accent1'))
def bar(z, nm, x, y, w, t, fill, col='bg', line=None, dash=False, h=44):
    b = shape(z, nm, S.ROUNDED_RECTANGLE, x, y, w, h, fill, line, 1.5, t, 17, col, True); b.adjustments[0] = .12
    if dash: b.line._get_or_add_ln().append(parse_xml(f'<a:prstDash {NS} val="dash"/>'))
    return b
def foot(z, t): text(z, '밝힘', 66, 488, 640, 18, t, 12, 'soft')

z = D.slide('바탕만', {0: '차를 더 사는 대신\n같은 차를 다시 놓는다'}, '종이가 없는 장은 갈래를 여닫는 한마디에만 쓴다.')
b = shape(z, '딱지', S.ROUNDED_RECTANGLE, 405, 78, 150, 28, None, 'a1', 1.25, '오늘의 한마디', 13, 'ink'); b.adjustments[0] = .5
text(z, '밝힘', 66, 488, 640, 18, '지어낸 예(한빛시)', 12, 'ink')
# 막대: 한 나들이에 기다리는 시간. 폭 = 분 x 72
z = D.slide('종이 한 장', {0: '기다림은 어디로 갔나?', 11: '한 나들이에 기다리는 시간', 12: '두 번 타는 사람이 늘어도 기다림은 줄어든다'}, '빨간 조각만 본다. 줄어든 2.7분이 오늘의 제안이다.')
k = 72
for i, (nm, parts) in enumerate([('지금', [(10.6, '기다림 10.6분', 'ink', 'bg', None)]), ('노선을 고친 뒤', [(7.9, '기다림 7.9분', 'ink', 'bg', None), (2.7, '덜 기다림 2.7분', 'a1', 'bg', None)])]):
    yy = 158 + i * 116; text(z, f'{nm} 이름', 66, yy, 400, 26, nm, 19, bold=True); x = 66
    for v, t, f, c, l in parts: bar(z, t, x, yy + 32, v * k - 4, t, f, c, l, h=58); x += v * k
foot(z, '지어낸 예(한빛시). 기다림은 배차 간격의 절반, 한 번 나갈 때 타는 횟수는 1.3번에서 1.5번으로 셈했다')
# 되돌아오는 순서도: 지금 자리만 검정, 묶음은 붉은 테두리
z = D.slide('종이 한 장', {0: '기억이 자리 잡는 순서', 11: '밤에 하는 일', 12: '지금 볼 곳은 가운데, 깊은 잠이다'}, '이 장은 갈래가 바뀔 때마다 다시 나온다. 검은 칸만 옮긴다.')
def card(nm, y, a, b, h=62): 
    s = shape(z, nm, S.ROUNDED_RECTANGLE, 66, y, 828, h, None, 'a2', 1.25, [[(a + '\n', {'size': 14, 'color': 'soft', 'bold': False}), (b, {})]], 20, bold=True); s.adjustments[0] = .16
card('낮', 124, '낮', '겪은 일이 해마와 겉질에 함께 적힌다')
s = shape(z, '밤 묶음', S.ROUNDED_RECTANGLE, 66, 204, 828, 138, None, 'a1', 2.25); s.adjustments[0] = .12
text(z, '밤 이름', 66, 214, 828, 52, [[('밤', {'size': 14, 'color': 'soft', 'bold': False})], '낮의 일이 되풀이해 켜진다'], 20, bold=True, align=AL.CENTER, sp=1.1)
for i, (a, b2, on) in enumerate([('얕은 잠', '방추파', 0), ('깊은 잠', '느린 물결', 1), ('꿈꾸는 잠', '빠른 물결', 0)]):
    s = shape(z, a, S.ROUNDED_RECTANGLE, 80 + i * 268, 272, 258, 58, 'ink' if on else 'pale', None, 1, [[(a, {'bold': True, 'size': 18}), ('  ' + b2, {'size': 15})]], 18, 'bg' if on else 'ink'); s.adjustments[0] = .16
card('뒷날', 356, '뒷날', '덜 잊는다')
foot(z, '겹침과 되풀이는 잰 것, 옮겨 간다는 것은 가장 널리 쓰이는 설명이다')
# 문턱: 진짜 꺾은선과 붉은 점선
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X
z = D.slide('종이 한 장', {0: '배차가 몇 분이면 시계를 안 보나?', 11: '노선 배차와 기준선', 12: '간선 네 노선이 모두 기준선 아래로 내려온다'}, '붉은 점선이 기준이다. 막대가 아니라 선 아래에 있는지만 본다.')
cd = CategoryChartData(); cd.categories = ['100번', '200번', '300번', '400번']; cd.add_series('지금', (11, 11, 12, 13)); cd.add_series('개편 뒤', (6, 6, 6, 7))
g = z.shapes.add_chart(X.COLUMN_CLUSTERED, E(66), E(118), E(828), E(306), cd); g.name = '간선 배차'; alt(g, '간선 네 노선의 배차. 지금 11~13분, 개편 뒤 6~7분'); c = g.chart
c.font.size = Pt(16); c.has_legend = False; va = c.value_axis; va.minimum_scale = 0; va.maximum_scale = 14; va.visible = False; va.has_major_gridlines = False; c.category_axis.format.line.color.rgb = RGBColor(0x12, 0x12, 0x12)
c._chartSpace.chart.plotArea.insert(0, parse_xml('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0.02"/><c:w val="1"/><c:h val="0.86"/></c:manualLayout></c:layout>'))
p = c.plots[0]; p.gap_width = 90; p.overlap = -6; p.has_data_labels = True; p.data_labels.font.size = Pt(20); p.data_labels.font.bold = True; p.data_labels.show_value = True
for sr, col in zip(p.series, ('a2', 'ink')): sr.format.fill.solid(); paint(sr.format.fill.fore_color, col)
ty = 118 + 306 * (.02 + .86 * (1 - 10 / 14)); line(z, '10분 기준', 66, ty, 894, ty, 'a1', 1.75, dash='dash'); text(z, '기준 이름', 245, ty - 23, 62, 20, '기준 10분', 14, 'a1', True)
for bx, t, col in ((98, '지금', 'ink'), (171, '개편 뒤', 'bg')): text(z, t + ' 이름', bx, 354, 68, 20, t, 15, col, True, AL.CENTER)
foot(z, '지어낸 예(한빛시). 회색은 지금, 검정은 개편 뒤. 기준 10분은 이 자료가 정한 값')
D.save('demo.pptx')
