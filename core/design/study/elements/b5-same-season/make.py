# 뼈대 견본: 차트도 풀이도 모두 배치의 틀에 들어간다. 한 해 전 같은 분기와 이번 분기만 진하게 칠한다.
from bones import *
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP
D = Deck({'dk1': '17212B', 'lt1': 'FFFFFF', 'dk2': '6C7680', 'lt2': 'EEF1F3', 'accent1': '0B6B50', 'accent2': '24856A', 'accent3': 'CFE3DB', 'accent4': 'E4EFEA'},
 {'차트와 풀이': [('제목', 'title', 0, 48, 34, 864, 48, 32, True, '차트가 말하는 것을 한 문장으로'), ('차트', 'chart', 14, 48, 124, 520, 370, 14, False, '차트를 넣는 자리'),
   ('단위', 'body', 12, 48, 98, 520, 20, 14, False, '단위', 'tx2'), ('풀이', 'body', 15, 616, 136, 296, 340, 20, False, '풀이'), ('출처', 'body', 13, 48, 508, 800, 16, 11, False, '출처', 'tx2')]})
SRC = '출처: 네이버 2026년 3분기 실적발표 자료(2026.11.12) 4쪽'
Q = ['25년 2분기', '3분기', '4분기', '26년 1분기', '2분기', '3분기 ']
TOT = [1693.1, 1816.6, 1850.3, 1839.8, 1902.2, 1948.4]; AD = [1346.6, 1398.1, 1415.3, 1394.5, 1447.2, 1474.8]; SV = [346.6, 418.6, 434.9, 445.3, 455.0, 473.6]
jo = lambda v: [round(a / 1000, 4) for a in v]
def put(z, series, pick, cols, desc):
    cd = CategoryChartData(number_format='0.00'); cd.categories = Q
    for n, v in series: cd.add_series(n, jo(v))
    ph = next(q for q in z.placeholders if q.placeholder_format.idx == 14)
    g = ph.insert_chart(X.COLUMN_STACKED if len(series) > 1 else X.COLUMN_CLUSTERED, cd); g.name = '분기 매출 차트'; alt(g, desc)
    c = g.chart; c.has_legend = False; c.has_title = False; c.font.size = Pt(13); c.value_axis.visible = False; c.value_axis.has_major_gridlines = False
    c.value_axis.minimum_scale = 0; c.value_axis.maximum_scale = 2.1; c.category_axis.format.line.color.theme_color = THEME['soft']
    c.category_axis.has_major_gridlines = False; c.category_axis.major_tick_mark = -4142; p = c.plots[0]; p.gap_width = 42
    if len(series) > 1: p.overlap = 100
    for s, (dark, light) in zip(p.series, cols):
        for i in range(6):
            pt = s.points[i]; pt.format.fill.solid(); paint(pt.format.fill.fore_color, dark if i in pick else light)
            f = pt.data_label.font; f.size = Pt(16 if i in pick else 12); f.bold = i in pick
            inside = len(series) > 1; paint(f.color, 'bg' if inside and i in pick else ('ink' if i in pick else 'soft'))
            dl = pt.data_label; dl.position = LP.CENTER if inside else LP.OUTSIDE_END
            e = dl._dLbl
            for tag, v in (('c:showLegendKey', 0), ('c:showVal', 1), ('c:showCatName', 0), ('c:showSerName', 0), ('c:showPercent', 0), ('c:showBubbleSize', 0)):
                q = e.find(qn(tag)); q.set('val', str(v)) if q is not None else None
    return g
big = lambda n, t, c='ink': [[(n, {'size': 44, 'bold': True, 'color': c})], [(t, {'size': 17})]]
z = D.slide('차트와 풀이', {0: '바로 앞 분기와 견주면 계절이 섞인다', 12: '네이버 플랫폼 분기 매출, 조 원', 14: None, 15: ['분기마다 연휴와 쇼핑 철이 다르다.', '앞 막대와 비교하면 장사가 나아진 것인지 철이 바뀐 것인지 알기 어렵다.'], 13: SRC}, '아직 아무 막대도 칠하지 않는다.')
put(z, [('매출', TOT)], (), [('a1', 'a3')], '2025년 2분기 1.69조에서 2026년 3분기 1.95조까지 여섯 분기 매출')
z = D.slide('차트와 풀이', {0: '그래서 한 해 전 같은 철과 견준다. 7.3% 늘었다', 12: '네이버 플랫폼 분기 매출, 조 원', 14: None, 15: big('+7.3%', '한 해 전 3분기 1조 8,166억 원에서\n1조 9,484억 원이 됐다.', 'a1'), 13: SRC}, '차트는 그대로 두고 막대 둘만 칠한다.')
put(z, [('매출', TOT)], (1, 5), [('a1', 'a3')], '2025년 3분기 1.82조와 2026년 3분기 1.95조를 진하게 표시'); morph(z)
z = D.slide('차트와 풀이', {0: '더 빨리 큰 쪽은 서비스, 더 많이 보탠 쪽은 광고다', 12: '네이버 플랫폼 분기 매출, 조 원. 위가 서비스, 아래가 광고', 14: None,
   15: big('+13.1%', '서비스. 한 해 전보다 550억 원 늘었다.', 'a2') + [[(' ', {'size': 14})]] + big('+5.5%', '광고. 비율은 낮아도 767억 원이 늘어\n보탠 돈은 더 크다.', 'a1'), 13: SRC}, '비율과 금액이 서로 다른 답을 준다는 것을 짚는다.')
put(z, [('광고', AD), ('서비스', SV)], (1, 5), [('a1', 'a4'), ('a2', 'a3')], '광고와 서비스로 나눈 여섯 분기 매출'); morph(z)
D.save('demo.pptx')
