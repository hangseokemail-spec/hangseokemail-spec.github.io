# 시의회 의안 설명 자료. A4 가로(842x595pt), 인쇄해서 읽는다. 제목은 명조, 본문은 고딕. 숫자는 facts/버스.json과 그 가정으로 한 계산만.
import json, os
from bones import *
H = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(os.path.join(H, '../../../facts/버스.json')))
R = J['노선']; B = J['예산(억 원)']; Y = B['해마다']; G = J['한눈에']; M = 48; W = 746
D = Deck({'dk1': '1C1C1A', 'lt1': 'FFFFFF', 'dk2': '66655F', 'lt2': 'CFCEC8', 'accent1': '1D3F8F', 'accent2': '9B2226', 'accent3': 'C9D3EA', 'accent4': 'EFEEEA'},
 {'의안': [('제목', 'title', 0, M, 62, W, 116, 38, True, '의회에 청하는 것 한 가지'), ('머리', 'body', 11, M, 34, W, 18, 12, False, '의안 이름', 'tx2')],
  '차트와 표': [('제목', 'title', 0, M, 36, W, 64, 25, True, '차트가 말하는 것'), ('풀이', 'body', 11, M, 492, W, 56, 12.5, False, '풀이')],
  '두 갈래': [('제목', 'title', 0, M, 36, W, 36, 25, True, '돈이 말하는 것'), ('왼쪽 머리', 'body', 11, M, 92, 430, 20, 13, True, '쓰는 곳'), ('오른쪽 머리', 'body', 12, 540, 92, 254, 20, 13, True, '내는 곳'), ('풀이', 'body', 13, M, 456, W, 90, 12.5, False, '풀이')],
  '긴 표 옆 제목': [('제목', 'title', 0, M, 36, 216, 110, 24, True, '표가 말하는 것'), ('풀이', 'body', 11, M, 164, 200, 330, 14, False, '풀이')],
  '문답 표': [('제목', 'title', 0, M, 36, W, 64, 25, True, '반대가 말하는 것')],
  '차트와 곁글': [('제목', 'title', 0, M, 36, W, 64, 25, True, '틀릴 때'), ('곁글', 'body', 11, 552, 128, 244, 410, 13, False, '곁글')],
  '의결': [('제목', 'title', 0, M, 36, W, 36, 25, True, '고르면 생기는 일'), ('의결 문안', 'body', 11, M, 366, W, 110, 20, False, '의결 문안')]},
 num=(770, 562), size=(842, 595), head='Noto Serif KR', fixed=[('출처', M, 561, 690, 14, 10, '지어낸 예: 한빛시와 모든 이름, 숫자, 의견은 지어낸 것이다. 개편 뒤의 값은 예상이고 2027년이 첫해다.', 'tx2')])
bd = lambda t, c=None: (t, {'bold': True, **({'color': c} if c else {})}); sf = lambda t: (t, {'color': 'soft'})

# 1 ── 정할 것
assert (B['합계'], [r['값'] for r in B['재원']]) == (180, [72, 36, 72])
z = D.slide('의안', {0: '시내버스 노선 개편에\n시비 72억 원을 쓰도록 승인을 청합니다', 11: '한빛시의회 의안 설명 자료, 버스 노선 개편 예산'},
 '정할 것은 하나, 시비 72억 원의 승인 여부다. 이 쪽만 읽어도 정할 수 있게 비용과 위험을 함께 적었다. 뒤의 다섯 쪽은 줄마다의 근거이고 마지막 쪽이 의결 문안이다.')
rows = [['드는 돈', '처음 한 번 180억 원이 든다. 나랏돈 72억, 도비 36억, 시비 72억 원이다. 버스는 180대 그대로여서 개편 때문에 더 드는 한 해 운영비는 없다.', '3쪽'],
 ['얻는 것', '승객이 겪는 평균 배차가 16.3분에서 10.5분으로 짧아진다. 2032년 운영 적자는 500.1억 원이 아니라 419.3억 원으로 예상한다.', '2, 4쪽'],
 ['시민이 치르는 것', '한 번 나갈 때 타는 횟수가 1.3번에서 1.5번으로 늘고, 정류장까지 평균 38m를 더 걷는다.', '5쪽'],
 ['틀릴 수 있는 곳', '승객이 예상만큼 늘어야 2030년에 180억 원을 되찾는다. 한 명도 늘지 않으면 2032년까지 되찾지 못한다.', '6쪽'],
 ['줄이는 방법', '간선 네 노선을 석 달 먼저 시범으로 돌리고, 나머지 노선은 그 결과를 보고 바꾼다.', '7쪽']]
table(z, '한 쪽 요약', M, 204, [142, 548, 56], [66, 66, 66, 66, 66], [[[[bd(a)]], b, [[sf(c)]]] for a, b, c in rows], 14.5, aligns=[AL.LEFT, AL.LEFT, AL.RIGHT], words='드는 돈, 얻는 것, 치르는 것, 위험, 줄이는 방법')

# 2 ── 그대로 둘 때
ys = [y['해'] for y in Y]; old = [y['그대로']['적자'] for y in Y]; new = [y['개편']['적자'] for y in Y]; dif = [y['적자 차이'] for y in Y]
assert round(sum(dif), 1) == 349.3 and old[-1] == 500.1 and new[-1] == 419.3
z = D.slide('차트와 표', {0: '그대로 두면 2032년 적자가 500.1억 원에 이르고,\n개편하면 그보다 81억 원 적다', 11: '두 경우 모두 적자는 커진다. 운영비가 해마다 3%씩 오르기 때문이다. 개편이 바꾸는 것은 요금 수입 쪽이다. 그대로 두면 나들이가 해마다 2%씩 줄고, 개편하면 하루 78,000명에서 첫해 84,000명, 2032년 89,500명으로 는다고 보았다. 이 예상이 빗나갈 때는 6쪽에 적었다.'},
 '개편해도 적자가 사라지지 않는다는 점을 먼저 밝힌다. 2027년에는 개편 쪽 적자가 334.8억 원으로 한 번 줄고 그 뒤 다시 는다. 여섯 해 차이를 더하면 349.3억 원이다.')
lab = 88; cw = (W - lab) / 7; text(z, '단위', M, 112, 400, 18, '한 해 운영 적자, 억 원. 세로축은 300부터', 12, 'soft')
c = chart(z, '운영 적자 전망', X.LINE_MARKERS, [str(v) for v in ys], [('그대로 둘 때', old), ('개편할 때', new)], M + lab, 132, W - lab, 226, 300, 520, inner=(0, 0, 1, 1), cat=False, words='그대로 두면 339.1억에서 500.1억 원, 개편하면 339.1억에서 419.3억 원')
for s, col in zip(c.plots[0].series, ('a2', 'a1')):
    s.smooth = False; s.format.line.width = Pt(3); paint(s.format.line.color, col); s.marker.style = 8; s.marker.size = 8; fillc(s.marker, col); s.marker.format.line.fill.background()
lc = c._chartSpace.chart.plotArea.find(qn('c:lineChart')); lc.find(qn('c:marker')).addprevious(parse_xml(f'<c:hiLowLines {CN} {NS}><c:spPr><a:ln w="12700"><a:solidFill><a:schemeClr val="bg2"/></a:solidFill></a:ln></c:spPr></c:hiLowLines>'))
yy = lambda v: 132 + 226 * (520 - v) / 220
text(z, '그대로 이름', 560, yy(472) - 38, 110, 20, '그대로 둘 때', 14, 'a2', True, AL.RIGHT); text(z, '개편 이름', 640, yy(398.8) + 16, 110, 20, '개편할 때', 14, 'a1', True)
f1 = lambda v: f'{v:.1f}'
table(z, '해마다 적자', M, 370, [lab] + [cw] * 7, [24, 26, 26, 26], [[''] + [[[sf(f'{v}년')]] for v in ys], [[[bd('그대로', 'a2')]]] + [f1(v) for v in old], [[[bd('개편', 'a1')]]] + [f1(v) for v in new], [[[bd('차이')]]] + [[[bd(f1(v))]] for v in dif]], 12.5, aligns=[AL.LEFT] + [AL.CENTER] * 7, words='해마다 적자와 차이')

# 3 ── 돈
I = B['한 번 드는 돈']; z = D.slide('두 갈래', {0: '180억 원 가운데 시가 내는 돈은 72억 원이다', 11: '쓰는 곳, 억 원', 12: '내는 곳, 억 원',
 13: ['환승 거점과 충전 시설 두 항목이 110억 원으로 전체의 61%다. 거점 세 곳은 한빛역, 남부환승센터, 대학병원이다. 갈아타는 일이 늘어나는 개편이라 갈아타는 자리에 돈이 가장 많이 든다.', '이 돈은 처음 한 번만 든다. 해마다 드는 운영비는 버스 한 대에 3.6억 원, 180대에 648억 원(2026년)이고 개편해도 대수는 그대로다.']},
 '두 갈래의 합은 모두 180이다. 시비 비중은 40%다. 시범 운영과 예비는 5억 원으로 작다. 시범만 따로 떼어 얼마가 드는지는 자료에 없으므로 물으면 없다고 답한다.')
nm = ['환승 거점 3곳', '차고지 충전 시설', '정류장 정비와 옮기기', '버스 우선 신호와 차로', '안내, 앱, 노선도', '시범 운영과 예비']; assert [i['값'] for i in I] == [62, 48, 34, 22, 9, 5]
c = chart(z, '쓰는 곳', X.BAR_CLUSTERED, nm, [('억 원', [i['값'] for i in I])], M, 118, 440, 316, 0, 70, 45, (.33, 0, .67, 1), '거점 62, 충전 48, 정류장 34, 신호 22, 안내 9, 시범과 예비 5', 13)
c.category_axis.reverse_order = True; s = c.plots[0].series[0]; fillc(s, '8B8A84'); [fillc(s.points[i], 'ink') for i in (0, 1)]; labels(s, '0', 15, 'ink', LP.OUTSIDE_END)
c = chart(z, '내는 곳', X.COLUMN_STACKED, ['재원'], [('시비', [72]), ('도비', [36]), ('나랏돈', [72])], 540, 118, 120, 316, 0, 180, 0, (0, 0, 1, 1), '시비 72, 도비 36, 나랏돈 72', 13, cat=False)
for s, col, lc_ in zip(c.plots[0].series, ('a1', 'D9D8D2', 'B9B8B1'), ('bg', 'ink', 'ink')): fillc(s, col); labels(s, '0', 20, lc_, LP.CENTER); s.format.line.width = Pt(1.5); paint(s.format.line.color, 'bg')
u = 316 / 180
for n, sub, v0, v, col in (('나랏돈', '', 0, 72, 'ink'), ('도비', '', 72, 36, 'ink'), ('시비', '이번에 승인을 청하는 돈', 108, 72, 'a1')): text(z, f'{n} 이름', 676, 118 + v0 * u, 120, v * u, [[bd(n, col)]] + ([[(sub, {'size': 12, 'bold': False})]] if sub else []), 16, col, anchor=AN.MIDDLE)

# 4 ── 노선 표
v = lambda r, k, t: r[t][k] if r.get(t) else None
grp = [('곧게', '길을 곧게 편다'), ('더 자주', '더 자주 다닌다'), ('그대로', '번호, 길, 배차를 그대로 둔다')]
rows = [[[[sf(t)]] for t in ('번호', '구간', '배차(분)', '차량(대)', '하루 승객(번)')]]; hs = [20]
def ar(a, b, fm='{:,}'): return [[sf(fm.format(a) + ' → '), bd(fm.format(b), 'a1')]] if a != b else [[(fm.format(b), {})]]
for key, name in grp:
    q = [r for r in R if r['손보는 법'] == key]; rows.append([[[bd(name)]]] + [None] * 4); hs.append(21)
    for r in q:
        same = key == '그대로'; g = (lambda s: [[sf(str(s))]]) if same else (lambda s: s)   # 바뀌지 않는 아홉 노선은 옅게 눌러 바뀌는 열한 노선이 먼저 보이게
        rows.append([g(r['번호']), g(r['이름'].replace(' ↔ ', ' – ')), g(v(r, '배차(분)', '개편 뒤')) if same else ar(v(r, '배차(분)', '개편 전'), v(r, '배차(분)', '개편 뒤')), g(v(r, '차량(대)', '개편 뒤')) if same else ar(v(r, '차량(대)', '개편 전'), v(r, '차량(대)', '개편 뒤')), ar(v(r, '하루 승객(번)', '개편 전'), v(r, '하루 승객(번)', '개편 뒤'))]); hs.append(20.2)
mg = [r for r in R if r['손보는 법'] == '합침']; assert sum(r['개편 전']['차량(대)'] for r in mg) == 22
z = D.slide('긴 표 옆 제목', {0: '버스를 늘리지\n않고 11개 노선의\n배차가 짧아진다', 11: ['네 노선을 합쳐 나온 22대와 길을 펴서 아낀 시간을 배차에 쓴다.', [(' ', {'size': 7})], '101번은 100번에, 201번은\n200번에, 301번은 300번에,\n401번은 400번에 합친다.\n노선은 24개에서 20개가 되고 차량은 180대 그대로다.', [(' ', {'size': 7})], '11번부터 19번까지 아홉 노선은 바뀌지 않는다. 배차 15~25분도 그대로여서, 이 노선만 쓰는 주민이 얻는 것은 적다.']},
 '지역구 노선을 찾아보는 쪽이다. 11번부터 19번까지는 배차가 줄지 않는다는 점을 묻기 전에 말한다. 승객은 탄 횟수이고 개편 뒤는 첫해 예상이다.')
t = table(z, '노선별 배차, 차량, 승객', 276, 36, [44, 184, 82, 82, 126], hs, rows, 11.5, aligns=[AL.LEFT, AL.LEFT, AL.RIGHT, AL.RIGHT, AL.RIGHT], words='20개 노선의 개편 전과 뒤')
for i, r in enumerate(rows):
    if i and r[1] is None: t.cell(i, 0).merge(t.cell(i, 4)); t.cell(i, 0).fill.solid(); paint(t.cell(i, 0).fill.fore_color, 'a4')

# 5 ── 반대
O = J['반대 이유와 답']['목록']; assert O[0]['의견'] + O[1]['의견'] == 710
z = D.slide('문답 표', {0: '반대 의견 1,240건 가운데 710건은\n개편하면 실제로 생기는 불편을 짚었다'},
 '갈아타기 392건과 정류장 318건을 더하면 710건, 57%다. 이 둘은 오해가 아니라 사실이라고 인정하고, 대신 무엇이 줄어드는지로 답한다. 오른쪽 칸은 답을 하고도 남는 불편이다.')
T = [('자주 갈아타게 된다', '갈아타도 기다리는 시간의 합은 10.6분에서 7.9분으로 준다. 30분 안에 갈아타면 요금은 한 번만 낸다.', '타는 횟수가 1.3번에서 1.5번으로 는다'),
 ('정류장이 멀어진다', '한 번 기다리는 시간이 평균 2.9분 준다.\n정류장은 748곳에서 636곳으로 합친다.', '평균 38m, 34초쯤 더 걷는다'),
 ('익숙한 번호가 사라진다', '병원, 시장, 마을을 잇는 아홉 노선은 번호와 길을 그대로 둔다. 없어지는 번호는 석 달 동안 새 번호 옆에 적는다.', '101, 201, 301, 401번은 없어진다'),
 ('돈이 많이 든다', '차량이 그대로라 개편 때문에 더 드는 운영비는 없다. 줄어드는 적자를 쌓으면 2030년에 처음 든 돈을 넘는다.', '처음 한 번 180억 원이 든다'),
 ('바뀌는 동안 헷갈린다', '간선 네 노선부터 석 달 시범으로 돌린다. 첫 두 주에는 거점 세 곳에 안내하는 사람을 둔다.', '시범 석 달은 옛 노선과 새 노선이 섞인다')]
rows = [[[[sf(t)]] for t in ('의견(건)', '걱정', '답', '답하고도 남는 것')]]
for o, (a, b, c_) in zip(O, T): hot = o['의견'] > 300; rows.append([[[(str(o['의견']), {'size': 28, 'bold': True, 'color': 'a2' if hot else 'ink'})]], [[bd(a)]], b, [[(c_, {'color': 'a2' if hot else 'ink'})]]])
table(z, '걱정과 답', M, 122, [82, 150, 324, 190], [24] + [79] * 5, rows, 13.5, words='걱정 다섯 가지와 답')

# 6 ── 빗나갈 때(가정으로 한 계산)
fare = 1200 * 330 / 1e8; assert abs(84000 * fare - 332.6) < .1
cum = [y['차이 누적'] for y in Y]; flat = [0.0]; 
for y in Y[1:]: flat.append(flat[-1] + (78000 - y['그대로']['하루 나들이']) * fare)
flat = [round(q, 1) for q in flat]; assert flat[-1] < 180 and flat[4] < 72 < flat[5] and cum[2] > 72 and cum[3] < 180 < cum[4]; print('안 늘 때', flat)
z = D.slide('차트와 곁글', {0: '승객이 늘지 않으면\n2032년까지 180억 원을 되찾지 못한다', 11: [
 [bd('예상대로 늘면', 'a1')], '쌓인 차이가 2030년에 195.3억 원이 되어\n처음 든 180억 원을 넘는다.', [(' ', {'size': 7})],
 [bd('한 명도 늘지 않으면', 'a2')], f'하루 78,000명에 머문다고 보고 계산하면 2032년까지 {flat[-1]}억 원이다. 시비 72억 원은 2031년에 넘지만 180억 원에는 못 미친다.', [(' ', {'size': 7})],
 [bd('시범 석 달에 볼 숫자')], '간선 네 노선과 여기에 합칠 네 노선의 승객은 지금 하루 53,960번이다. 개편 첫해 예상은 63,533번이다. 시범에서 이 사이 어디에 오는지가 나머지를 바꿀지 가르는 근거가 된다.']},
 '아래 선은 자료에 있는 값이 아니라 같은 가정(한 나들이 1,200원, 한 해 330일, 그대로 두면 해마다 2% 감소)으로 이 자료를 만들며 계산한 것이다. 운영비는 두 경우가 같다고 보았다. 63,533번은 개편 첫해 예상이라 시범 석 달에 다 오르지 않을 수 있다.')
F4 = [r for r in R if r['번호'] in ('100', '200', '300', '400')]; assert sum(r['개편 전']['하루 승객(번)'] for r in F4 + mg) == 53960 and sum(r['개편 뒤']['하루 승객(번)'] for r in F4) == 63533
text(z, '단위', M, 112, 480, 18, '그대로 둘 때보다 덜 나는 적자를 쌓은 값, 억 원', 12, 'soft')
cx, cy, cw_, ch, top = M, 136, 470, 340, 380; Yv = lambda q: cy + ch * (1 - q / top)
for q, n in ((180, '처음 드는 돈 180'), (72, '그중 시비 72')): line(z, n, cx, Yv(q), cx + cw_, Yv(q), 'ink', 1, dash='dash'); text(z, n + ' 이름', cx, Yv(q) - 19, 160, 17, n, 12.5, 'ink', True)
c = chart(z, '쌓인 차이', X.LINE_MARKERS, [str(q) for q in ys], [('예상대로', cum), ('늘지 않을 때', flat)], cx, cy, cw_, ch, 0, top, inner=(0, 0, 1, 1), cat=False, words='예상대로면 2032년 349.3억, 늘지 않으면 125.5억 원')
for s, col in zip(c.plots[0].series, ('a1', 'a2')):
    s.smooth = False; s.format.line.width = Pt(3); paint(s.format.line.color, col); s.marker.style = 8; s.marker.size = 7; fillc(s.marker, col); s.marker.format.line.fill.background()
    dl = s.points[6].data_label; dl.position = LP.ABOVE; dl.font.size = Pt(16); dl.font.bold = True; paint(dl.font.color, col); d = dl._dLbl
    for k_ in ('c:showVal',): d.find(qn(k_)).set('val', '1')
    for k_ in ('c:showSerName', 'c:showCatName', 'c:showLegendKey'):
        if d.find(qn(k_)) is not None: d.find(qn(k_)).set('val', '0')
line(z, '바닥 줄', cx, cy + ch, cx + cw_, cy + ch, 'ink', 1)
for i, q in enumerate(ys): text(z, f'{q}', cx + cw_ / 7 * i, cy + ch + 6, cw_ / 7, 18, f'{q}년', 12, 'soft', align=AL.CENTER)
text(z, '계산 표시', cx, 516, cw_, 30, '아래 선은 이 자료에서 계산했다. 한 나들이 1,200원, 한 해 330일, 운영비는 두 경우가 같다고 보았다.', 11, 'soft')

# 7 ── 의결
z = D.slide('의결', {0: '승인하면 간선 네 노선의 석 달 시범부터 시작한다', 11: [[('한빛시 시내버스 노선 개편 예산 180억 원 가운데 시비 72억 원을 승인한다.\n간선 100, 200, 300, 400번을 석 달 시범으로 먼저 운영하고, 나머지 노선은 그 결과를 보고 바꾼다.', {})]]},
 '두 칸을 가로로 견주고 아래 문안으로 정한다. 보류해도 적자는 는다. 다만 보류의 숫자는 개편 없이 그대로 갈 때의 예상이지, 나중에 더 나은 안이 나올 때의 값은 아니다.')
rows = [['', [[bd('승인하면', 'a1')]], [[bd('보류하고 그대로 두면', 'a2')]]], [[[sf('처음 드는 돈')]], '180억 원, 이 가운데 시비 72억 원', '없음'], [[[sf('2027년 운영 적자')]], '334.8억 원', '364.7억 원'], [[[sf('2032년 운영 적자')]], '419.3억 원', '500.1억 원'], [[[sf('승객이 겪는 평균 배차')]], '10.5분', '16.3분'], [[[sf('한 번 나갈 때 타는 횟수')]], '1.5번', '1.3번'], [[[sf('정류장까지 걷는 거리')]], '평균 38m 더 걷는다', '지금과 같다']]
table(z, '두 길 견주기', M, 88, [190, 290, 266], [32] + [34] * 6, rows, 15, words='승인과 보류의 비교')
text(z, '문안 머리', M, 340, 300, 18, '의결 문안', 13, 'soft', True)
for i, n in enumerate(('승인', '보류')): shape(z, f'{n} 칸', S.RECTANGLE, M + i * 130, 498, 22, 22, None, 'ink', 1.5); text(z, f'{n} 글', M + 32 + i * 130, 497, 80, 24, n, 17, 'ink', True, anchor=AN.MIDDLE)
for p in z.placeholders:
    if p.placeholder_format.idx == 11:
        for q in p.text_frame.paragraphs[0].runs:
            rp = q._r.get_or_add_rPr(); [rp.append(parse_xml(f'<a:{e} {NS} typeface="+mj-{e}"/>'.replace('+mj-latin', '+mj-lt'))) for e in ('latin', 'ea')]
D.save(os.path.join(H, 'deck.pptx'))
