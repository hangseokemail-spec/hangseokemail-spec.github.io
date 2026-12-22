# 문장의 빈칸 너비가 곧 기다림의 범위다. 1분 = 36pt. 400번의 배차 13분과 7분은 facts/버스.json(지어낸 예). 960x540pt.
import json, os
from bones import *
J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../facts/버스.json'))); r = next(q for q in J['노선'] if q['번호'] == '400'); A, B = r['개편 전'], r['개편 뒤']
K, X0 = 36, 278; m0, m1 = A['배차(분)'], B['배차(분)']; assert (m0, m1, A['길이(km)'], B['길이(km)'], A['차량(대)'], B['차량(대)']) == (13, 7, 20.6, 11.6, 14, 14)
D = Deck({'dk1': '1A1D22', 'lt1': 'F5F1E9', 'dk2': '6A665E', 'lt2': 'DDD6C8', 'accent1': 'D2401A', 'accent2': '22577A'},
 {'빈칸 문장': [('제목', 'title', 0, 56, 40, 848, 40, 26, True, '어느 노선, 언제', 'tx2'), ('밝힘', 'body', 11, 56, 500, 848, 20, 13, False, '밝힘', 'tx2')]}, num=None)
def sent(z, y, m, size=76, col='a1', tail='온다', ruler=True, quiet=False):
    c = 'soft' if quiet else 'ink'; x1 = X0 + m * K
    text(z, f'{m}분 문장 앞', 56, y, X0 - 56 + 20, 96, '버스는', size, c, True, AL.LEFT, AN.MIDDLE, 1.0)
    b = shape(z, f'빈칸 {m}분', S.RECTANGLE, X0, y + 4, m * K, 88, col if not quiet else 'pale', alt=f'0분에서 {m}분 사이. 어느 때나 올 가능성이 같다')
    for i in range(1, m): line(z, f'{i}분 눈금', X0 + i * K, y + 74, X0 + i * K, y + 92, 'bg' if not quiet else 'soft', 1.25)
    text(z, f'빈칸 안 {m}분', X0, y + 8, m * K, 62, f'0~{m}분 뒤에' if m > 4 else '', 44 if m > 9 else 38, 'bg' if not quiet else 'ink', True, AL.CENTER, AN.MIDDLE, 1.0)
    text(z, f'{m}분 문장 뒤', x1 + 16, y, 180, 96, tail, size, c, True, AL.LEFT, AN.MIDDLE, 1.0)
note0 = '정류장에 아무 때나 나갔을 때 기다리는 시간. 눈금 하나가 1분이다. 지어낸 예(한빛시)'
z = D.slide('빈칸 문장', {0: '산업단지 정류장, 400번. 지금', 11: note0}, '문장을 소리 내어 읽되 빈칸에서 말을 멈춘다. 길게 멈출수록 객석이 지금의 기다림을 안다.'); sent(z, 200, m0); morph(z)
z = D.slide('빈칸 문장', {0: '산업단지 정류장, 400번. 노선을 곧게 편 뒤', 11: note0}, '똑같이 읽는데 이번에는 금방 이어진다. 문장이 짧아진 것이 제안의 전부다.'); sent(z, 200, m1); morph(z)
z = D.slide('빈칸 문장', {0: '줄어든 여섯 칸은 길에서 나왔다. 차는 14대 그대로다', 11: '길이는 한 바퀴 기준 20.6km에서 11.6km로. 눈금 하나가 1분. 지어낸 예(한빛시)'}, '위 줄은 물러나고 아래 줄이 남는다. 가장 나쁜 경우가 13분에서 7분이 된다고 끝을 짚는다.')
sent(z, 124, m0, quiet=True); sent(z, 252, m1)
xa, xb = X0 + m1 * K, X0 + m0 * K
for x in (xa, xb): line(z, '줄어든 칸 끝선', x, 220 if x == xb else 348, x, 392, 'a2', 1.5, dash='dash')
line(z, '줄어든 칸', xa, 392, xb, 392, 'a2', 3); text(z, '줄어든 칸 말', xa - 40, 402, xb - xa + 80, 60, [[('굽은 길 9km를 폈다', {'bold': True})]], 24, 'a2', align=AL.CENTER); morph(z)
D.save('demo.pptx')
