# 실적 무대(큰 화면, 말하는 사람이 있음). 막대가 화면 끝까지 닿고, 글자는 22pt(쪽 높이 4.1%) 아래로 내려가지 않는다.
import json, os
from bones import *
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X, XL_LABEL_POSITION as LP, XL_TICK_LABEL_POSITION as TL
os.chdir(os.path.dirname(os.path.abspath(__file__)))
F = json.load(open('../../../facts/실적.json')); Q = F['분기별']
REV, OP, NI = ([q[k]['값'] / 10000 for q in Q] for k in ('매출', '영업이익', '순이익'))
R3 = {r['항목']: r['값'] / 10000 for r in F['보도']['2026년 3분기']}
INV, FX = -R3['보유 투자자산 평가손실'], -R3['외환 관련 손실']; OUT = OP[4] - NI[4]; REST = OUT - INV - FX
assert round(REV[4] / REV[0], 1) == 4.3 and round(NI[3] - NI[4]) == 54 and round(OUT) == 44 and .5 < INV / OUT < .55 and NI[4] / NI[3] < .5
D = Deck({'dk1': 'FFFFFF', 'lt1': '10151C', 'dk2': 'A9B2BC', 'lt2': 'FFC81E', 'accent1': 'FFC81E', 'accent2': 'F0482E', 'accent3': '3C4754', 'accent4': 'A92A17'}, {
 '자라는 막대': [('차트', 'chart', 14, 0, 0, 960, 540, 40, False, '차트'), ('제목', 'title', 0, 44, 40, 560, 180, 66, True, '두 줄까지')],
 '수 하나': [('제목', 'title', 0, 44, 108, 872, 380, 330, True, '0배', 'bg1', 'ctr', 'ctr'), ('곁말', 'body', 15, 44, 44, 600, 60, 40, True, '언제', 'bg1')],
 '동전판': [('제목', 'title', 0, 44, 44, 400, 260, 64, True, '세 줄까지'), ('곁말', 'body', 15, 44, 452, 400, 44, 30, False, '곁말', 'tx2')],
 '문장': [('제목', 'title', 0, 44, 250, 872, 250, 92, True, '아래에 붙인 문장', 'tx1', 'b')],
 '떨어진 막대': [('차트', 'chart', 14, 0, 0, 960, 540, 40, False, '차트'), ('제목', 'title', 0, 508, 44, 430, 230, 62, True, '빈 자리에 앉는 제목')],
 '한 줄 띠': [('제목', 'title', 0, 44, 44, 872, 160, 66, True, '두 줄까지'), ('차트', 'chart', 14, 0, 262, 960, 278, 30, False, '차트'), ('근거', 'body', 13, 44, 212, 872, 34, 24, False, '근거', 'tx2')],
 '맺음': [('제목', 'title', 0, 44, 44, 872, 260, 96, True, '맺는 문장', 'bg1'), ('곁말', 'body', 15, 44, 440, 872, 60, 40, True, '근거 한 줄', 'bg1')]}, num=None)

def full(c):
    pa = c._chartSpace.chart.plotArea
    for l in pa.findall(qn('c:layout')): pa.remove(l)
    pa.insert(0, parse_xml('<c:layout xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:manualLayout><c:layoutTarget val="inner"/><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0"/><c:y val="0"/><c:w val="1"/><c:h val="1"/></c:manualLayout></c:layout>'))

def chart(z, kind, cats, series, hi, gap, desc, name, overlap=None):
    cd = CategoryChartData(number_format='0'); cd.categories = cats
    for n, v in series: cd.add_series(n, v)
    g = next(q for q in z.placeholders if q.placeholder_format.idx == 14).insert_chart(kind, cd); g.name = name; alt(g, desc)
    c = g.chart; c.has_legend = c.has_title = False; c.font.size = Pt(40)
    for a in (c.value_axis, c.category_axis): a.has_major_gridlines = False; a.major_tick_mark = -4142; a.tick_label_position = TL.NONE; a.format.line.fill.background()
    c.value_axis.minimum_scale, c.value_axis.maximum_scale = 0, hi; c.value_axis.visible = False
    p = c.plots[0]; p.gap_width = gap
    if overlap is not None: p.overlap = overlap
    full(c); return p

def fill(o, col): o.format.fill.solid(); paint(o.format.fill.fore_color, col)

def tag(o, size, col):                                    # 차트의 진짜 값을 라벨로. 숫자를 고치면 라벨도 바뀐다
    dl = o.data_label; dl.position = LP.INSIDE_END; dl.font.size = Pt(size); dl.font.bold = True; paint(dl.font.color, col)

# 1~3 ─ 같은 화면, 막대만 자란다
QN = [q['분기'] for q in Q]
def grow(n, title, note, desc):
    z = D.slide('자라는 막대', {0: title, 14: None}, note)
    p = chart(z, X.COLUMN_CLUSTERED, QN, [('매출', [round(v, 1) if i < n else None for i, v in enumerate(REV)])], 112, 5, desc, '매출 막대')
    s = p.series[0]; fill(s, 'a3')
    for i in range(n): fill(s.points[i], 'a1' if i == n-1 else 'a3'); tag(s.points[i], 60 if i == n-1 else 44, 'bg' if i == n-1 else 'ink')
    return z
grow(1, '지난해 3분기\n매출 24조 원', '(막대 하나만 두고 잠깐 기다린다) SK하이닉스가 지난해 3분기 석 달 동안 판 금액입니다. 24조 4천억 원. 오른쪽이 왜 비어 있는지는 곧 아시게 됩니다.', '2025년 3분기 매출 막대 하나. 24조 원')
morph(grow(3, '반년 뒤\n53조 원', '반년이 지났습니다. 올해 1분기, 53조. 두 배가 넘습니다.', '막대 셋. 24, 33, 53조 원'))
morph(grow(5, '또 반년 뒤\n105조 원', '(막대가 천장에 닿을 때까지 말하지 않는다) 그리고 올해 3분기, 104조 6천억 원입니다. 화면이 모자랍니다.', '막대 다섯. 24, 33, 53, 79, 105조 원'))
# 4
D.slide('수 하나', {0: '4.3배', 15: '한 해 만에'}, '한 해 만에 4.3배입니다. (3초 쉰다)', bg='a1')
# 5 ─ 동전 백 개
z = D.slide('동전판', {0: [[('100원 팔아\n', {}), ('80원', {'color': 'a1'}), (' 벌었다', {})]], 15: '영업이익률 80%'}, '많이 팔기만 한 것이 아닙니다. 100원어치를 팔면 80원이 영업이익으로 남았습니다. 한 해 전에는 47원이었습니다. 동전 백 개 가운데 노란 것이 여든 개입니다.')
d, st, x0, y0 = 40, 47, 453, 38
co = [shape(z, f'동전 {r*10+k+1}', S.OVAL, x0 + k*st, y0 + r*st, d, d, 'a1' if r >= 2 else None, None if r >= 2 else 'a3', 2) for r in range(10) for k in range(10)]
g = z.shapes.add_group_shape(co); g.name = '동전 백 개'; alt(g, '동전 100개 가운데 80개가 노랗다. 영업이익률 80%')
# 6
D.slide('문장', {0: [[('그런데 순이익은\n', {}), ('반 넘게 줄었다', {'color': 'a2'})]]}, '여기까지 들으면 축하할 일만 있는 것 같습니다. 그런데 같은 날 나온 순이익은, 지난 분기보다 58% 줄었습니다. (객석을 본다)')
# 7
z = D.slide('떨어진 막대', {0: '석 달 만에\n54조 원이\n줄었다', 14: None}, '지난 분기 순이익이 94조, 이번 분기가 40조입니다. 석 달 만에 54조가 줄었습니다. 매출은 더 늘었는데 말입니다.')
p = chart(z, X.COLUMN_CLUSTERED, QN[3:], [('순이익', [round(v, 1) for v in NI[3:]])], 100, 3, '순이익이 94조에서 40조 원으로 줄었다', '순이익 막대')
s = p.series[0]
for i, (bg, fg) in enumerate((('a3', 'ink'), ('a2', 'ink'))): fill(s.points[i], bg); tag(s.points[i], 120, fg)
# 8~9 ─ 같은 띠, 빨간 토막만 갈라진다
def band(title, split, note, src, desc):
    z = D.slide('한 줄 띠', {0: title, 14: None, **({13: src} if src else {})}, note)
    p = chart(z, X.BAR_STACKED, ['영업이익'], [('순이익으로 남은 것', [NI[4]]), ('투자자산 평가손실', [INV]), ('외환 손실', [FX]), ('세금 등 나머지', [REST])], OP[4], 0, desc, '영업이익 띠', overlap=100)
    for s, col in zip(p.series, ('a1', 'a2', 'a2' if not split else 'a4', 'a2' if not split else 'a3')): fill(s, col)
    k = 960 / OP[4]; text(z, '순이익 이름', 0, 372, NI[4]*k, 58, '순이익', 44, 'bg', True, AL.CENTER, AN.MIDDLE); x = NI[4]*k
    if split:
        for v, w, q in ((INV, '투자자산\n23조', 44), (FX, '환율\n12조', 36), (REST, '세금 등\n9조', 28)): text(z, w.split('\n')[0], x, 336, v*k, 130, w, q, 'ink', True, AL.CENTER, AN.MIDDLE); x += v*k
    return z
band([[('영업이익 83조에서\n', {}), ('44조가 빠졌다', {'color': 'a2'})]], False, '이 띠 전체가 영업이익 83조입니다. 공장이 번 돈입니다. 여기서 빨간 만큼, 44조가 빠지고 남은 것이 순이익입니다. 누가 가져갔을까요.', None, '영업이익 83조 원 띠에서 44조 원이 빨갛다')
morph(band([[('절반 남짓은\n', {}), ('투자자산 평가손실', {'color': 'a2'})]], True, '절반이 조금 넘는 23조는 들고 있던 투자자산의 값이 떨어져 장부에 적은 손실입니다. 12조는 환율입니다. 이 두 값은 회사 보도자료가 아니라 비즈워치 보도에 나온 것이고, 나머지 9조는 세금 등을 거꾸로 계산한 값입니다.', '비즈워치 보도, 나머지는 계산', '빠진 44조 가운데 투자자산 23조, 환율 12조, 세금 등 9조 원'))
# 10
D.slide('맺음', {0: '줄어든 것은\n장사가 아니다', 15: '영업이익 +38%'}, '순이익이 반 넘게 준 분기에 영업이익은 38% 늘었습니다. 줄어든 것은 장사가 아니라 영업 바깥에서 난 손익이었습니다. 다음에 순이익이 줄었다는 제목을 보시면, 영업이익부터 찾아보시기 바랍니다. (자료: SK하이닉스 뉴스룸 2026.10.28, 잠정치이며 회계검토 전)', bg='a1')
D.save('deck.pptx')
