# 시민 설명회 무대용. 960x540pt. 가장 작은 글자 22pt(쪽 높이의 4.1%). 숫자는 facts/버스.json에서만 읽는다.
import json, os
from bones import *
H = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(os.path.join(H, '../../../facts/버스.json')))
ST = {s['이름']: (s['x'], s['y']) for s in J['정류장']}; R = {r['번호']: r for r in J['노선']}; G = J['한눈에']
r4 = R['400']; b4, a4 = r4['개편 전'], r4['개편 뒤']
assert (b4['배차(분)'], a4['배차(분)'], b4['차량(대)'], a4['차량(대)'], b4['길이(km)'], a4['길이(km)']) == (13, 7, 14, 14, 20.6, 11.6)
assert G['차량(대)'] == [180, 180] and G['승객으로 무게를 준 평균 배차(분)'] == [16.3, 10.5] and G['한 나들이에 기다리는 시간 합(분)'] == [10.6, 7.9]
D = Deck({'dk1': '14233B', 'lt1': 'FFFFFF', 'dk2': '5B6880', 'lt2': 'DDE5EA', 'accent1': 'FFC52E', 'accent2': 'E2503A', 'accent3': '0A7C78', 'accent4': 'A9DDF0'},
 {'거리 장면': [('제목', 'title', 0, 56, 38, 560, 150, 60, True, '장면을 여는 말', 'tx1'), ('곁말', 'body', 11, 56, 198, 420, 70, 26, False, '어디서, 무엇을')],
  '지도': [('제목', 'title', 0, 48, 36, 864, 50, 38, True, '지도가 말하는 것'), ('왼쪽 풀이', 'body', 11, 48, 262, 250, 180, 26, False, '풀이')],
  '한마디': [('제목', 'title', 0, 90, 110, 780, 190, 70, True, '한 문장', 'tx1', 'b'), ('받치는 줄', 'body', 11, 90, 326, 780, 80, 28, False, '받치는 줄')],
  '차트 하나': [('제목', 'title', 0, 48, 42, 864, 60, 40, True, '차트가 말하는 것')],
  '글과 차트': [('제목', 'title', 0, 48, 64, 420, 240, 56, True, '차트가 말하는 것'), ('풀이', 'body', 11, 48, 316, 370, 120, 26, False, '풀이')],
  '글자 크기로': [('제목', 'title', 0, 48, 452, 864, 50, 36, True, '아래에 놓는 결론', 'tx1', 'b')],
  '번호판': [('제목', 'title', 0, 48, 40, 864, 56, 40, True, '남는 것')]}, num=None)
MADE = '지어낸 예'
def made(z, x=790, y=498, c='soft', al=AL.RIGHT): text(z, '지어낸 예 표시', x, y, 122, 28, MADE, 22, c, align=al)

# ── 거리 장면(1장과 마지막 장이 같은 자리) ──
def scene(z, day):
    gy = 430
    road, side, shel = ('dk', 'dk', 'dk') if 0 else (('7C8CA0', 'C9D6DC', '14233B') if day else ('0B1526', '223552', '8294AF'))
    shape(z, '보도', S.RECTANGLE, 0, gy, 960, 22, side); shape(z, '찻길', S.RECTANGLE, 0, gy + 22, 960, 88, road)
    for i in range(1, 7): shape(z, f'차선 {i+1}', S.RECTANGLE, 20 + i * 145, gy + 74, 70, 4, 'FFFFFF' if day else '3A4C68')
    # 정류장 지붕과 기둥
    shape(z, '정류장 뒤판', S.RECTANGLE, 716, 286, 150, 144, 'E6F3F7' if day else '1E3252')
    shape(z, '정류장 지붕', S.RECTANGLE, 700, 274, 182, 12, shel)
    for x in (716, 860): shape(z, '정류장 기둥', S.RECTANGLE, x, 286, 6, 144, shel)
    shape(z, '긴 의자', S.RECTANGLE, 790, 396, 62, 7, shel); 
    for x in (796, 842): shape(z, '의자 다리', S.RECTANGLE, x, 403, 4, 27, shel)
    shape(z, '표지판 기둥', S.RECTANGLE, 676, 250, 5, 180, shel)
    shape(z, '표지판', S.RECTANGLE, 642, 208, 73, 44, 'a1', label='400', size=22, color='14233B', bold=True)
def person(z, x, col):
    shape(z, '기다리는 사람 머리', S.OVAL, x + 6, 326, 20, 20, col)
    b = shape(z, '기다리는 사람 몸', S.ROUND_2_SAME_RECTANGLE, x, 349, 32, 46, col); b.adjustments[0] = .5
    shape(z, '기다리는 사람 다리', S.RECTANGLE, x + 6, 394, 8, 36, col); shape(z, '기다리는 사람 다리', S.RECTANGLE, x + 18, 394, 8, 36, col)

z = D.slide('거리 장면', {0: [[('방금 놓쳤습니다.\n', {'color': 'bg'}), ('다음 버스는 13분 뒤', {'color': 'a1'})]], 11: [[('산업단지 정류장, 400번', {'color': 'A9B8CF'})]]},
 '여기는 산업단지 정류장입니다. 뛰어왔는데 400번이 막 떠났습니다. 지금 이 버스는 13분마다 옵니다. 놓치면 13분을 서 있어야 합니다. 여기서 잠깐 멈추고, 놓쳐 본 적 있는 분이 있는지 묻는다. 한빛시와 오늘 나오는 숫자는 모두 지어낸 예다.', 'ink')
poly(z, '가로등 불빛', [(610, 180), (520, 430), (700, 430), (616, 180)], '2B3D57')
scene(z, False); shape(z, '가로등 기둥', S.RECTANGLE, 560, 172, 5, 258, '8294AF'); shape(z, '가로등 팔', S.RECTANGLE, 560, 172, 60, 5, '8294AF'); shape(z, '가로등 전구', S.OVAL, 602, 172, 22, 14, 'a1')
person(z, 594, 'F2F5F9')
# 떠나는 버스: 오른쪽이 아니라 왼쪽 끝으로 잘려 나간다
shape(z, '떠나는 버스', S.RECTANGLE, 0, 330, 118, 112, '31486B'); shape(z, '떠나는 버스 창', S.RECTANGLE, 0, 346, 92, 40, 'E9C765')
shape(z, '떠나는 버스 뒷등', S.RECTANGLE, 110, 404, 8, 16, 'a2'); shape(z, '떠나는 버스 바퀴', S.OVAL, 52, 426, 32, 32, '05090F')
made(z, 56, 500, '8294AF', AL.LEFT)

# ── 지도 석 장: 밑그림과 자리는 그대로, 한 장에 하나만 바뀐다 ──
K = 1.38; mx = lambda x: 318 + (x - 508) * K; my = lambda y: 122 + (y - 515) * K
P4 = lambda ns: [(mx(ST[n][0]), my(ST[n][1])) for n in ns]
OUT = {'남부환승센터': (-8, 14, 140, 'l'), '산업단지': (-150, 12, 150, 'r')}
def ground(z):
    inn = lambda n: 505 <= ST[n][0] <= 960 and 505 <= ST[n][1] <= 800
    k = 0; seen = set()
    for r in J['노선']:
        q = r.get('개편 뒤')
        if not q or r['번호'] == '400': continue
        for a, b in zip(q['길'], q['길'][1:]):
            if inn(a) and inn(b) and (a, b) not in seen and (b, a) not in seen:
                seen.add((a, b)); k += 1; (x1, y1), (x2, y2) = P4([a, b]); line(z, f'다른 노선 길 {k}', x1, y1, x2, y2, 'pale', 5)
def track(z, name, ns, col, lw):
    pts = P4(ns); p = poly(z, name, pts, None, col, lw, close=False, alt=name + ': ' + ', '.join(ns)); ln = p.line._get_or_add_ln(); ln.set('cap', 'rnd'); ln.append(parse_xml(f'<a:round {NS}/>')); return p
def dots(z, ns, col, r=8):
    for n in ns: (x, y), = P4([n]); shape(z, f'{n} 정류장', S.OVAL, x - r, y - r, 2 * r, 2 * r, 'bg', col, 4)
def tag(z, n, dx, dy, w, al='l', s=None, c='ink', b=True, size=22):
    (x, y), = P4([n]); text(z, f'{n} 이름', x + dx, y + dy, w, 30, s or n, size, c, b, {'l': AL.LEFT, 'r': AL.RIGHT, 'c': AL.CENTER}[al])
def ends(z): tag(z, '남부환승센터', -20, 14, 150); tag(z, '산업단지', -104, 14, 108, 'r')
def big(z, n, col): text(z, '배차', 48, 120, 260, 130, [[(str(n), {'size': 120, 'color': col, 'bold': True}), ('분마다', {'size': 34, 'color': col, 'bold': True})]], sp=.95)

z = D.slide('지도', {0: '길이 굽어서 늦게 옵니다', 11: ['버스 14대가', '20.6km를 돕니다']},
 '400번이 지금 다니는 길입니다. 남부환승센터에서 산업단지까지 아홉 정류장을 이리저리 들릅니다. 14대가 달려도 한 바퀴가 177분이라 13분에 한 대밖에 못 옵니다. 손가락으로 길을 따라 그려 보인다.')
ground(z); track(z, '지금 400번 길', b4['길'], 'a2', 9); dots(z, b4['길'], 'a2'); ends(z); big(z, 13, 'a2'); made(z)

z = D.slide('지도', {0: '길을 펴면 같은 14대로 자주 옵니다', 11: ['여전히 14대,', '길은 11.6km']},
 '버스를 더 사지 않았습니다. 14대 그대로입니다. 길만 폈더니 20.6km가 11.6km로 줄고, 한 바퀴가 177분에서 94분이 됩니다. 그래서 13분이 7분이 됩니다. 배차 계산에는 길이 곧아지면 버스가 시속 15km에서 17km로 조금 빨라진다는 가정이 들어 있다.')
ground(z); track(z, '지금 400번 길', b4['길'], 'F3B9AE', 5); track(z, '새 400번 길', a4['길'], 'a3', 11); dots(z, a4['길'], 'a3'); ends(z); big(z, 7, 'a3'); made(z); morph(z)

skip = [n for n in b4['길'] if n not in a4['길']]; other = {n: [r['번호'] for r in J['노선'] if r.get('개편 뒤') and n in r['개편 뒤']['길']] for n in skip}
assert other == {'남부시장': ['17', '19'], '청소년센터': ['17', '24'], '동부시장': ['15', '32'], '햇살마을': ['15']}, other
z = D.slide('지도', {0: '대신 네 곳은 다른 버스가 섭니다', 11: ['400번이', '비껴가는 네 곳']},
 '좋은 말만 하지 않겠습니다. 400번은 이제 남부시장, 청소년센터, 동부시장, 햇살마을에 서지 않습니다. 그 자리에는 화면에 적힌 버스가 섭니다. 햇살마을은 15번 하나뿐이고 19분마다 옵니다. 햇살마을에서 오신 분이 있으면 여기서 먼저 질문을 받는다.')
ground(z); track(z, '새 400번 길', a4['길'], 'a3', 11); dots(z, a4['길'], 'a3', 7)
for n in skip: (x, y), = P4([n]); shape(z, f'{n} 비껴감', S.OVAL, x - 13, y - 13, 26, 26, 'a1', 'ink', 3)
T = lambda n: [[(n + ' ', {}), ('·'.join(other[n]) + '번', {'color': 'a3'})]]
tag(z, '남부시장', -122, -46, 170, s=T('남부시장')); tag(z, '청소년센터', 20, -34, 240, s=T('청소년센터')); tag(z, '동부시장', -60, -46, 220, s=T('동부시장')); tag(z, '햇살마을', -72, -46, 170, s=T('햇살마을'))
text(z, '네 곳', 48, 120, 260, 130, [[('4', {'size': 120, 'bold': True}), ('곳', {'size': 34, 'bold': True})]], sp=.95); made(z); morph(z)

# ── 숨 고르기 ──
z = D.slide('한마디', {0: '버스는 한 대도\n늘리지 않습니다', 11: '시 전체 180대 그대로, 평균 16.3분마다 오던 버스가 10.5분마다 옵니다'},
 '400번 이야기를 시 전체로 넓힙니다. 지금도 180대, 바뀐 뒤에도 180대입니다. 사람이 많이 타는 노선에 무게를 두고 평균을 내면 16.3분마다 오던 버스가 10.5분마다 옵니다. 말하고 나서 두 숨 쉰다.', 'a1'); made(z, c='ink')

# ── 걱정에 답하기 ──
O = J['반대 이유와 답']['목록']; assert [o['의견'] for o in O] == [392, 318, 241, 173, 116]
z = D.slide('차트 하나', {0: '갈아타는 게 가장 걱정이라고 하셨습니다'},
 '의견 1,240건을 모두 읽었습니다. 갈아타기가 392건으로 가장 많고, 정류장이 멀어진다가 318건, 번호가 사라진다가 241건입니다. 지금부터 위의 세 가지에 차례로 답하겠습니다. 돈과 공사 걱정은 질문 시간에 받는다. 답: 처음 한 번 180억 원, 간선 네 노선부터 석 달 시범.')
c = chart(z, '걱정별 의견 수', X.BAR_CLUSTERED, ['자주 갈아탄다', '정류장이 멀다', '번호가 사라진다', '돈이 많이 든다', '바뀔 때 헷갈린다'], [('의견(건)', [o['의견'] for o in O])], 48, 122, 864, 370, 0, 430, 38, (.25, 0, .75, 1), '갈아타기 392건, 정류장 318건, 번호 241건, 돈 173건, 헷갈림 116건', 24)
c.category_axis.reverse_order = True; s = c.plots[0].series[0]; fillc(s, 'C3CED8'); fillc(s.points[0], 'a2'); labels(s, '0"건"', 26, 'ink', LP.OUTSIDE_END); made(z)

z = D.slide('글과 차트', {0: '더 갈아타도\n기다림은\n줄어듭니다', 11: ['타는 횟수는 1.3번에서', '1.5번으로 늘어납니다']},
 '맞습니다, 더 갈아타게 됩니다. 한 번 나갈 때 1.3번 타던 것이 1.5번이 됩니다. 그래도 정류장에서 기다리는 시간을 다 더하면 10.6분에서 7.9분으로 줄어듭니다. 30분 안에 갈아타면 요금은 한 번만 냅니다.')
c = chart(z, '기다리는 시간 합', X.COLUMN_CLUSTERED, ['지금', '바뀐 뒤'], [('한 번 나갈 때 기다리는 시간(분)', [10.6, 7.9])], 490, 40, 420, 440, 0, 12, 28, (0, 0, 1, .9), '지금 10.6분, 바뀐 뒤 7.9분', 26)
s = c.plots[0].series[0]; fillc(s, 'C3CED8'); fillc(s.points[1], 'a3'); labels(s, '0.0"분"', 44, 'ink', LP.OUTSIDE_END); made(z)

# 글자 높이가 시간에 비례한다: 34초 = 0.567분, 2.9분은 5.1배
k = 2.9 * 60 / 34; L = 228; sm = round(L / k, 1); assert 44 < sm < 45
z = D.slide('글자 크기로', {0: '조금 더 걷고, 훨씬 덜 기다립니다'},
 '정류장이 평균 38m 멀어집니다. 걸어서 34초쯤입니다. 대신 한 번 기다리는 시간은 평균 2.9분 줄어듭니다. 화면의 글자 크기는 꾸민 것이 아니라 두 시간의 길이에 맞춘 것입니다. 걷기 힘든 분에게는 38m도 멀다는 것을 먼저 인정하고 말한다.', 'bg')
text(z, '더 걷는 시간', 48, 294, 170, 60, '34초', sm, 'a2', True, sp=1.0); text(z, '더 걷는 시간 설명', 48, 354, 180, 34, '더 걷는 시간', 24, 'soft')
text(z, '덜 기다리는 시간', 268, 92, 660, 270, [[('2.9분', {})]], L, 'a3', True, sp=1.0); text(z, '덜 기다리는 시간 설명', 284, 354, 400, 34, '덜 기다리는 시간', 24, 'soft'); made(z, y=40)

keep = [r for r in J['노선'] if r['손보는 법'] == '그대로']; assert [r['번호'] for r in keep] == [str(i) for i in range(11, 20)]
z = D.slide('번호판', {0: '아홉 노선은 번호도 길도 그대로입니다'},
 '병원과 시장, 마을을 잇는 11번부터 19번까지 아홉 개는 번호도 길도 그대로입니다. 여러분 동네 번호를 찾아보세요. 사라지는 번호는 101, 201, 301, 401 네 개이고 석 달 동안 새 번호 옆에 함께 적어 둡니다. 다 읽지 않고 청중이 찾을 시간을 준다.', 'a4')
for i, r in enumerate(keep):
    x, y = 48 + (i % 3) * 296, 126 + (i // 3) * 122; a, b = r['개편 뒤']['길'][0], r['개편 뒤']['길'][-1]
    text(z, f"{r['번호']}번", x, y, 104, 96, r['번호'], 76, 'ink', True, sp=1.0); text(z, f"{r['번호']}번 구간", x + 108, y + 20, 160, 64, [a, b], 22, 'ink', sp=1.15)
made(z, c='ink')

z = D.slide('거리 장면', {0: '석 달만 먼저\n타 보세요', 11: ['100, 200, 300, 400번부터', '시범으로 바꿉니다']},
 '처음 그 정류장입니다. 이번에는 놓쳐도 7분 뒤에 다음 버스가 옵니다. 한꺼번에 다 바꾸지 않습니다. 간선 네 노선을 석 달 먼저 돌려 보고, 나머지는 그 결과를 보고 바꿉니다. 첫 두 주에는 한빛역, 남부환승센터, 대학병원에 안내하는 사람이 서 있습니다. 타 보시고 말씀해 주세요.', 'a4')
scene(z, True); person(z, 594, 'ink')
b = shape(z, '들어오는 버스', S.ROUNDED_RECTANGLE, 232, 304, 318, 132, 'a3'); b.adjustments[0] = .09
for i in range(4): shape(z, f'버스 창 {i+1}', S.RECTANGLE, 250 + i * 57, 324, 49, 44, 'EAF7FA')
shape(z, '버스 앞문', S.RECTANGLE, 484, 324, 46, 104, 'EAF7FA'); shape(z, '버스 노선 번호', S.RECTANGLE, 250, 378, 100, 34, 'a1', label='400', size=24, bold=True)
for x in (276, 424): shape(z, '버스 바퀴', S.OVAL, x, 414, 44, 44, 'ink'); shape(z, '바퀴 가운데', S.OVAL, x + 14, 428, 16, 16, 'pale')
text(z, '다음 버스', 650, 160, 262, 40, '놓쳐도 7분 뒤', 32, 'ink', True, align=AL.RIGHT); made(z, 56, 500, 'bg', AL.LEFT)
D.save(os.path.join(H, 'deck.pptx'))
