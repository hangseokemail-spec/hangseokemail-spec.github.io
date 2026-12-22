# 같은 눈금: 장마다 축과 자리가 똑같은 진짜 꺾은선 차트. 바뀌는 것은 파형뿐이다.
import math, random
from bones import *
from pptx.chart.data import XyChartData
from pptx.enum.chart import XL_CHART_TYPE as X
D = Deck({'dk1': '16181C', 'lt1': 'FFFFFF', 'dk2': '7A7F87', 'lt2': 'E9EBEE', 'accent1': '1F3FD0', 'accent2': 'D9480F'},
 {'파형 한 줄': [('제목', 'title', 0, 48, 36, 864, 48, 36, True, '한 문장으로'), ('곁말', 'body', 11, 48, 90, 864, 30, 18, False, '재는 법', 'tx2'), ('출처', 'body', 13, 48, 506, 800, 18, 11, False, '출처', 'tx2')]})
SRC = '파형은 표의 주파수와 크기로 그린 모식도. 수치: 컬럼비아 대학 SHP 신경과학 11주차 강의(수면) 20쪽'
def wave(kind, n=700, T=6.0):
    random.seed(7); out = []
    comps = {'깸': [(random.uniform(15, 45), random.uniform(1.5, 4.5), random.uniform(0, 6.3)) for _ in range(9)],
             '깊': [(.8, 72, .4), (1.25, 26, 2.1), (2.0, 9, 1), (14, 3, 0)],
             '꿈': [(random.uniform(13, 40), random.uniform(1.5, 4), random.uniform(0, 6.3)) for _ in range(8)] + [(2.4, 4, 1)]}[kind]
    for i in range(n):
        t = T * i / (n - 1); out.append((t, sum(a * math.sin(2 * math.pi * f * t + ph) for f, a, ph in comps)))
    return out
def chart(z, name, y, h, kind, col, desc, x=150, w=640):
    cd = XyChartData(); s = cd.add_series(name)
    for a, b in wave(kind): s.add_data_point(round(a, 4), round(b, 2))
    g = z.shapes.add_chart(X.XY_SCATTER_LINES_NO_MARKERS, E(x), E(y), E(w), E(h), cd); g.name = name; alt(g, desc); c = g.chart
    c.has_legend = False; c.has_title = False; c.font.size = Pt(12)
    for ax, lo, hi in ((c.value_axis, -120, 120), (c.category_axis, 0, 6)):
        ax.minimum_scale, ax.maximum_scale = lo, hi; ax.visible = False; ax.has_major_gridlines = False
    c._chartSpace.chart.plotArea.insert(0, parse_xml('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))
    l = c.plots[0].series[0]; l.smooth = False; l.format.line.width = Pt(1.75); paint(l.format.line.color, col)
def ruler(z, y, h):                     # 자: 100마이크로볼트와 1초. 차트 세로 폭 240이 h 이므로 100은 h*100/240
    u = h * 100 / 240; w = 640 / 6; x = 906
    line(z, '자 100마이크로볼트', x, y + h / 2 - u / 2, x, y + h / 2 + u / 2, 'ink', 2.5)
    line(z, '자 1초', x - w, y + h / 2 + u / 2, x, y + h / 2 + u / 2, 'ink', 2.5)
    text(z, '자 설명', x - w, y + h / 2 + u / 2 + 6, w, 18, '1초, 100㎶', 12, 'soft', align=AL.RIGHT)
for t, sub, nm, col, fq, amp, note in [
  ('깨어 있는 뇌는 잘고 빠르게 떨린다', '1초에 15~60번, 높이는 30㎶ 남짓', '깸', 'ink', '깨어 있음', '15~60번', '여기서는 설명을 길게 하지 않는다. 다음 장에서 자가 그대로라는 것만 미리 말해 둔다.'),
  ('깊이 잠들면 느리고 크게 출렁인다', '1초에 0.5~2번, 높이는 100~200㎶(옛 4단계 기준). 자는 앞 장과 같다', '깊', 'a1', '깊은 잠', '0.5~2번', '앞 장과 번갈아 넘겨 보인다. 축을 바꾸지 않았기 때문에 차이가 곧 크기다.')]:
    z = D.slide('파형 한 줄', {0: t, 11: sub, 13: SRC}, note)
    chart(z, f'{fq} 파형', 150, 320, nm, col, f'{fq} 때의 뇌파 모식도. 1초에 {amp}')
    text(z, '상태 이름', 48, 296, 100, 28, fq, 20, col, True); ruler(z, 150, 320); morph(z)
z = D.slide('파형 한 줄', {0: '꿈꾸는 잠은 자고 있는데도 깬 뇌를 닮았다', 11: '셋을 한 자로 쟀다. 가운데만 크기가 다르다', 13: SRC}, '맨 위와 맨 아래를 손으로 짚어 견준다.')
for i, (nm, k, col, d) in enumerate([('깨어 있음', '깸', 'ink', '빠르고 잘다'), ('깊은 잠', '깊', 'a1', '느리고 크다'), ('꿈꾸는 잠', '꿈', 'a2', '빠르고 잘다')]):
    y = 140 + i * 116; chart(z, f'{nm} 파형', y, 116, k, col, f'{nm} 뇌파 모식도, {d}')
    text(z, f'{nm} 이름', 48, y + 36, 110, 46, [nm, [(d, {'size': 13, 'color': 'soft', 'bold': False})]], 18, col, True)
ruler(z, 372, 116); morph(z)
D.save('demo.pptx')
