# 뜻이 다른 두 지도를 이름 없이 나란히 놓고 닮은 점을 먼저 묻는다. 동네 경계는 정류장 60곳의 가장 가까운 땅(보로노이). facts/버스.json(지어낸 예). 960x540pt.
import json, os, math
from bones import *
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../facts/버스.json'))); ST = {s['이름']: (s['x'], s['y']) for s in J['정류장']}; HUB = ['한빛역']
N = dict.fromkeys(ST, 0)
for r in J['노선']:
    for s in set(r['개편 전']['길']): N[s] += 60 / r['개편 전']['배차(분)']
RARE = {s for s in ST if N[s] < 4}; FAR = {s for s in ST if math.dist(ST[s], ST['한빛역']) * .02 > 6.5}
both = RARE & FAR; print(len(RARE), len(FAR), len(both), '뜸한 곳 가운데 먼 곳', round(len(both) / len(RARE), 2))
def cut(poly, a, b):                                        # a에 더 가까운 쪽만 남긴다
    mx, my, nx, ny = (a[0]+b[0])/2, (a[1]+b[1])/2, b[0]-a[0], b[1]-a[1]; f = lambda p: (p[0]-mx)*nx + (p[1]-my)*ny; out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        u, v = f(p), f(q)
        if u <= 0: out.append(p)
        if u * v < 0: t = u / (u - v); out.append((p[0] + t*(q[0]-p[0]), p[1] + t*(q[1]-p[1])))
    return out
EDGE = [(505 + (500 + 26*math.sin(3*a) + 18*math.cos(5*a)) * math.cos(a), 495 + (455 + 20*math.sin(4*a)) * math.sin(a)) for a in [2*math.pi*i/72 for i in range(72)]]
CELL = {}
for s, p in ST.items():
    c = EDGE
    for t, q in ST.items():
        if t != s and c: c = cut(c, p, q)
    CELL[s] = c
D = Deck({'dk1': '1C2126', 'lt1': 'FBFBFA', 'dk2': '666D73', 'lt2': 'D5D8D9', 'accent1': 'E08A2E', 'accent2': '3C4FB4', 'accent3': '1567B3'},
 {'지도 하나': [('제목', 'title', 0, 56, 150, 330, 150, 38, True, '지도가 말하는 것', 'tx1'), ('풀이', 'body', 11, 56, 316, 310, 90, 18, False, '풀이', 'tx2'), ('밝힘', 'body', 12, 56, 504, 500, 18, 12, False, '밝힘', 'tx2')],
  '지도 둘': [('제목', 'title', 0, 56, 34, 848, 50, 36, True, '묻거나 답하는 말', 'tx1', 'ctr', 'ctr'), ('밝힘', 'body', 12, 56, 504, 848, 18, 12, False, '밝힘', 'tx2', 't', 'ctr')]}, num=None)
def city(z, nm, x, y, k, on, col):
    for s, c in CELL.items(): poly(z, f'{nm} {s}', [(x + p*k, y + q*k) for p, q in c], col if s in on else 'pale', 'bg', 1.25)
    for h in HUB: shape(z, f'{nm} 거점 {h}', S.OVAL, x + ST[h][0]*k - 4, y + ST[h][1]*k - 4, 8, 8, 'ink')
MADE = '동네는 정류장 60곳에서 가장 가까운 땅으로 나눴다. 검은 점은 한빛역. 지어낸 예(한빛시), 개편 전'
z = D.slide('지도 하나', {0: '버스가 뜸한\n동네가 있다', 11: '칠한 곳은 한 시간에\n네 대도 서지 않는다', 12: MADE}, '지도 하나만 보며 어디가 칠해졌는지 말로 짚는다. 까닭은 아직 말하지 않는다.'); city(z, '뜸한 동네', 432, 32, .47, RARE, 'a1')
z = D.slide('지도 둘', {0: '두 지도는 무엇이 닮았을까요?', 12: MADE}, '오른쪽 지도가 무엇인지 일부러 말하지 않는다. 답이 나올 때까지 이 장에 머문다.'); city(z, '왼쪽', 56, 108, .385, RARE, 'a1'); city(z, '오른쪽', 520, 108, .385, FAR, 'a2')
z.background.fill.solid(); z.background.fill.fore_color.rgb = RGBColor(0xE4, 0xF0, 0xF8)
z = D.slide('지도 둘', {0: f'뜸한 동네 {len(RARE)}곳 가운데 {len(both)}곳이 한빛역에서 멀다', 12: MADE}, '이름표를 이제 붙인다. 닮았다는 것이 까닭이라는 뜻은 아니라고 말로 덧붙인다.')
for x, nm, on, col, tc in ((56, '한 시간에 네 대가 안 서는 곳', RARE, 'a1', '9A5208'), (520, '한빛역까지 6.5km가 넘는 곳', FAR, 'a2', 'a2')): city(z, nm, x, 90, .385, on, col); text(z, nm, x, 468, 385, 26, nm, 20, tc, True, AL.CENTER)
D.save('demo.pptx')
