# 바탕색이 장의 일을 말한다: 이야기 제목·들은 말·증거·물음·결론이 저마다 한 바탕을 갖는다. 960x540pt.
# 잠의 숫자는 facts/수면.json(Berres·Erdfelder 2021), 버스는 facts/버스.json(지어낸 예).
from bones import *
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP
C = {'story': 'D6224A', 'ask': '0B6CB8', 'take': '0A7345', 'quiet': 'F8F8F8'}     # 흰 글자와 모두 4.8 이상
D = Deck({'dk1': '1B1B1D', 'lt1': 'FFFFFF', 'dk2': '66666B', 'lt2': 'CBCBCD', 'accent1': C['story'], 'accent2': C['ask'], 'accent3': C['take'], 'accent4': C['quiet']},
 {'이야기 제목': [('제목', 'title', 0, 50, 60, 860, 436, 116, True, '짧게 끊은 말', 'bg1', 'b')],
  '한마디': [('제목', 'title', 0, 90, 150, 780, 240, 46, True, '두 줄 안의 한마디', 'bg1', 'ctr', 'ctr'), ('딱지', 'body', 11, 280, 48, 400, 22, 15, False, '장의 일', 'bg1', 't', 'ctr')],
  '들은 말': [('제목', 'title', 0, 90, 150, 780, 220, 44, True, '들은 말 그대로', 'accent1', 'ctr', 'ctr'), ('누구', 'body', 11, 560, 466, 350, 26, 18, True, '누구', 'tx2', 't', 'r')],
  '증거': [('제목', 'title', 0, 90, 414, 780, 34, 24, True, '그림 아래 한 줄', 'accent1', 't', 'ctr'), ('출처', 'body', 11, 90, 494, 780, 20, 13, False, '출처', 'tx2', 't', 'ctr')]}, num=None)
def tight(z):                                   # 큰 제목은 줄을 바싹 붙인다(글자 크기의 0.9)
    for p in z.shapes.title.text_frame.paragraphs: p.line_spacing = .9
def serif(z):
    for p in z.shapes.title.text_frame.paragraphs:
        for r in p.runs:
            r.font.name = 'Noto Serif KR'; r._r.get_or_add_rPr().append(parse_xml(f'<a:ea {NS} typeface="Noto Serif KR"/>'))

z = D.slide('이야기 제목', {0: '잠은\n지우개가\n아니다'}, '이야기 하나를 여는 장. 세 낱말만 말하고 넘긴다.', 'a1'); tight(z)
z = D.slide('들은 말', {0: '“방금 떠났대요.\n또 13분이에요.”', 11: '산업단지 정류장, 지어낸 예'}, '들은 말은 본명조로, 말한 이는 오른쪽 아래에. 내 말과 남의 말이 글꼴로 갈린다.', 'a4'); serif(z)
z = D.slide('증거', {0: '차는 14대 그대로, 배차는 13분에서 7분으로', 11: '400번 노선. 지어낸 예(한빛시)'}, '증거 장은 작게 둔다. 말로 설명하는 동안 눈이 갈 곳이 하나면 된다.', 'a4')
cd = CategoryChartData(); cd.categories = ['지금', '개편 뒤']; cd.add_series('배차 간격(분)', (13, 7))
g = z.shapes.add_chart(X.COLUMN_CLUSTERED, E(330), E(84), E(300), E(300), cd); g.name = '배차 간격 막대'; alt(g, '400번 배차 간격. 지금 13분, 개편 뒤 7분'); c = g.chart
c.has_legend = False; c.has_title = False; c.font.size = Pt(18); c.value_axis.visible = False; c.value_axis.has_major_gridlines = False; c.value_axis.minimum_scale = 0; c.value_axis.maximum_scale = 15
c.category_axis.format.line.fill.background(); c.category_axis.has_major_gridlines = False
pl = c.plots[0]; pl.gap_width = 34; pl.has_data_labels = True; dl = pl.data_labels; dl.font.size = Pt(34); dl.font.bold = True; dl.position = LP.OUTSIDE_END; dl.show_value = True
for i, col in enumerate(('CBCBCD', 'a1')):
    f = pl.series[0].points[i].format.fill; f.solid(); paint(f.fore_color, col)
z = D.slide('한마디', {0: '같은 여덟 시간,\n깬 채로 보내면 어떻게 될까요?', 11: '생 각 해 보 기'}, '파란 바탕이 나오면 객석이 답할 차례다. 열까지 세고 넘긴다.', 'a2')
z = D.slide('한마디', {0: '자고 난 쪽이 덜 잊었다.\n논문 177편을 모은 결과다', 11: '남 길 말'}, '초록 바탕은 받아 적을 한마디다. Berres·Erdfelder 2021, g = 0.44. 보통 크기의 차이라고 말로 덧붙인다.', 'a3')
D.save('demo.pptx')
