# 지도를 그리지 않고 이름만 제자리에 세운다. 글자 높이 = 한 시간에 오는 버스 수. 자리와 배차는 facts/버스.json(지어낸 예). 960x540pt.
import json, os
from bones import *
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../facts/버스.json'))); ST = {s['이름']: (s['x'], s['y']) for s in J['정류장']}
def perhour(k): 
    c = dict.fromkeys(ST, 0)
    for r in J['노선']:
        if r[k]:
            for s in set(r[k]['길']): c[s] += 60 / r[k]['배차(분)']
    return c
N0, N1 = perhour('개편 전'), perhour('개편 뒤')
PICK = ['한빛역', '대학병원', '남부환승센터', '북부터미널', '강변역', '산업단지', '한빛대', '서부차고지', '천문대']
P = 2.2                                                      # 한 시간에 한 대 = 2.2pt. 두 장이 같은 자를 쓴다
D = Deck({'dk1': '0E1A24', 'lt1': 'F2F5F3', 'dk2': '7F93A0', 'lt2': '23384A', 'accent1': 'F2A65A', 'accent2': '8FD3C8'},
 {'이름 지도': [('제목', 'title', 0, 40, 30, 330, 70, 25, True, '이 도시의 지금', 'bg1'), ('밝힘', 'body', 11, 40, 511, 600, 20, 13, False, '읽는 법', 'tx2')]}, num=None)
def pos(s): x, y = ST[s]; return 36 + x * .87, 50 + (y - 100) * .63
def page(t, N, hot, note):
    z = D.slide('이름 지도', {0: t, 11: '글자가 클수록 한 시간에 오는 버스가 많다. 자리는 실제 자리. 지어낸 예(한빛시)'}, note, 'ink')
    for s in ST:
        if s not in PICK: x, y = pos(s); shape(z, f'{s} 자리', S.OVAL, x - 2, y - 2, 4, 4, 'pale')
    for s in PICK:
        x, y = pos(s); h = max(N[s] * P, 13.5); w = len(s) * h * 1.02 + 10; x0 = min(max(x - w / 2, 34), 926 - w); x0 = {'강변역': x - w, '한빛대': x + 4}.get(s, x0)
        b = text(z, f'{s} {N[s]:.0f}대', x0, y - h * .62, w, h * 1.24, s, round(h, 1), hot if s == '한빛역' else 'bg', True, AL.CENTER, AN.MIDDLE, 1.0); b.text_frame.word_wrap = False
    text(z, '한빛역 수', 716, 436, 204, 84, [[(f'{N["한빛역"]:.0f}대', {'size': 40, 'bold': True, 'color': hot})], [('한빛역에 한 시간 동안', {'color': 'bg'})]], 16, align=AL.RIGHT, sp=1.05)
    morph(z)
print({s: (round(N0[s], 1), round(N1[s], 1)) for s in PICK})
page('한 시간에 오는\n버스만큼 크다', N0, 'a2', '지도가 없다고 먼저 말한다. 가운데가 한빛역이고 오른쪽 아래가 산업단지다. 작은 이름을 찾게 한다.')
page('노선을 고치면\n가운데가 커진다', N1, 'a1', '같은 자리, 같은 자. 커진 이름과 함께, 조금 작아진 대학병원도 숨기지 않고 짚는다.')
D.save('demo.pptx')
