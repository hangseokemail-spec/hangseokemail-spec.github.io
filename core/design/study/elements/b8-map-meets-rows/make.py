# 지도의 세로 자리를 표의 줄로 그대로 잇는다. 북에서 남으로 가는 100번. 자리와 노선은 facts/버스.json(지어낸 예). 960x540pt.
import json, os, math
from bones import *
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../facts/버스.json'))); ST = {s['이름']: (s['x'], s['y']) for s in J['정류장']}; R = {r['번호']: r for r in J['노선']}
NEW, OLD = R['100']['개편 뒤']['길'], R['100']['개편 전']['길']; GONE = [s for s in OLD if s not in NEW]; KEEPY = [ST[s][1] for s in NEW]; assert KEEPY == sorted(KEEPY)
km = lambda a, b: math.dist(ST[a], ST[b]) * .02            # 1칸 = 20m, 곧은 거리
at = lambda s: [n for n, r in R.items() if n != '100' and r['개편 뒤'] and s in r['개편 뒤']['길']]
D = Deck({'dk1': '1D2326', 'lt1': 'FFFFFF', 'dk2': '626B70', 'lt2': 'D9DDDF', 'accent1': '0F5E7A', 'accent2': 'B8461B'},
 {'지도와 표': [('제목', 'title', 0, 48, 32, 864, 40, 28, True, '읽고 나서 남을 문장', 'tx1'), ('밝힘', 'body', 11, 48, 508, 864, 18, 12, False, '자료와 셈', 'tx2')]}, num=None)
Y = lambda s: 128 + (ST[s][1] - 150) * .575; XX = lambda s: 158 + (ST[s][0] - 380) * .575
TX = 360                                                    # 표가 시작하는 자리
def base(z, faint):
    for s in ST:                                            # 다른 정류장은 옅은 점. 지도의 가로세로 비율은 그대로
        if s not in OLD and 48 < XX(s) < 338 and 100 < ST[s][1] < 790: shape(z, f'{s} 자리', S.OVAL, XX(s) - 2, Y(s) - 2, 4, 4, 'pale')
    for a, b in zip(NEW, NEW[1:]): line(z, f'{a}-{b}', XX(a), Y(a), XX(b), Y(b), 'pale' if faint else 'a1', 6)
def row(z, s, cells, col, bold=True, dim=False):
    y = Y(s); line(z, f'{s} 이음줄', XX(s) + 6, y, 912, y, 'pale', .75); shape(z, f'{s} 점', S.OVAL, XX(s) - 6, y - 6, 12, 12, 'bg', 'soft' if dim else col, 2.5)
    for (x, w, t, al), i in zip(cells, range(9)):
        b = text(z, f'{s} {i+1}칸', x, y - 21, w, 20, t, 15, 'soft' if dim else ('ink' if i else col), bold and i == 0, al, AN.BOTTOM, 1.0)
def head(z, hs):
    for x, w, t, al in hs: text(z, t, x, 80, w, 18, t, 13, 'soft', align=al)
L, RR = AL.LEFT, AL.RIGHT
z = D.slide('지도와 표', {0: '100번은 여덟 곳에만 서고, 그 가운데 일곱 곳에서 갈아탄다', 11: '거리는 앞 정류장까지의 곧은 거리(지도 1칸 20m). 개편 뒤 노선 기준. 지어낸 예(한빛시)'}, '혼자 읽는 자료. 지도의 점에서 오른쪽으로 곧장 읽으면 그 정류장의 줄이다.')
head(z, [(TX, 140, '정류장', L), (500, 90, '앞 정류장에서', RR), (640, 272, '갈아탈 노선', L)]); base(z, False); n = 0
for i, s in enumerate(NEW):
    o = at(s); n += bool(o); row(z, s, [(TX, 140, s, L), (500, 90, '출발' if not i else f'{km(NEW[i-1], s):.1f}km', RR), (640, 272, ', '.join(o) + ('번' if o else '갈아탈 노선 없음'), L)], 'a1')
print('갈아타는 곳', n, 'GONE', GONE)
z = D.slide('지도와 표', {0: '100번이 서지 않게 된 네 곳에는 다른 노선이 선다', 11: '가까운 100번 정류장까지는 곧은 거리(지도 1칸 20m). 개편 뒤 노선 기준. 지어낸 예(한빛시)'}, '앞 쪽과 지도의 자리가 같다. 빠진 곳만 색을 준다.')
head(z, [(TX, 140, '빠진 정류장', L), (500, 190, '가까운 100번 정류장', L), (720, 192, '대신 서는 노선', L)]); base(z, True)
for s in NEW: shape(z, f'{s} 점', S.OVAL, XX(s) - 4, Y(s) - 4, 8, 8, 'bg', 'soft', 1.5)
for s in GONE:
    near = min(NEW, key=lambda t: km(s, t)); assert at(s)
    row(z, s, [(TX, 140, s, L), (500, 200, f'{near}까지 {km(s, near):.1f}km', L), (720, 192, ', '.join(at(s)) + '번', L)], 'a2')
D.save('demo.pptx')
