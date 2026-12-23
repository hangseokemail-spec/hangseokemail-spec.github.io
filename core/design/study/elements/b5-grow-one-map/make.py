# 지도 하나가 네 장 동안 자란다. 개체 이름과 자리가 장마다 같아서 모핑이 짝을 찾는다.
from bones import *
D = Deck({'dk1': '1B2A2F', 'lt1': 'F3F5F1', 'dk2': '6E7B7C', 'lt2': 'D7DED8', 'accent1': 'C2410C', 'accent2': '0F6E6E', 'accent3': 'F2C14E'},
 {'그림이 주인': [('제목', 'title', 0, 48, 440, 700, 62, 25, True, '이번 장에서 더해지는 한 가지', 'tx1', 'b'), ('출처', 'body', 13, 48, 512, 800, 16, 10.5, False, '출처', 'tx2')]}, num=None)
SRC = '옮겨 적는다는 설명: Rasch·Born 2013 초록. 물결의 오르막과 방추파: Mölle 2011, Staresina 2015. 방추파 0.5~2초: Purcell 2017. 위치와 크기는 뜻만 나타낸 약도'
T = [('낮에 겪은 일은 먼저 해마에 적힌다.', '해마 하나만 켠다. 겉질은 자리만 보여 준다.'),
     ('깊은 잠이 들면 겉질 전체가 느린 물결로 오르내린다.', '1초에 한 번이 채 안 되는 물결이라고 말로 보탠다.'),
     ('물결이 오를 때에 맞춰 시상이 짧은 떨림(방추파)을 보낸다.', '방추파라는 이름은 여기서 처음 말한다.'),
     ('그때 해마가 낮의 일을 되감고, 겉질로 옮겨 적는다고 본다.', '첫 장의 해마로 돌아온다. 같은 자리, 같은 모양.')]
def node(z, nm, x, y, w, h, on, col, lab, lc='bg'):
    b = shape(z, '!!' + nm, S.OVAL, x, y, w, h, col if on else 'pale', None, label=lab, size=19, color=lc if on else 'soft', bold=True, alt=f'{nm}{" (이번 장의 주인공)" if on else ""}'); return b
import math
for n, (t, note) in enumerate(T, 1):
    z = D.slide('그림이 주인', {0: t, 13: SRC}, note)
    # 겉질: 위쪽 큰 활. 자리는 네 장 내내 같다
    arc = [(120 + 720 * i / 60, 210 - 150 * math.sin(math.pi * i / 60)) for i in range(61)]
    band = arc + [(120 + 720 * i / 60, 262 - 128 * math.sin(math.pi * i / 60)) for i in range(60, -1, -1)]
    poly(z, '!!겉질', band, 'a2' if n in (2, 4) else 'pale', None, alt='대뇌 겉질')
    text(z, '!!겉질 이름', 380, 78, 200, 28, '대뇌 겉질', 19, 'bg' if n in (2, 4) else 'soft', True, AL.CENTER, AN.MIDDLE)
    if n >= 2:
        w = [(150 + 660 * i / 90, 42 - 15 * math.sin(2 * math.pi * 4 * i / 90) - 0 + 160 * (1 - math.sin(math.pi * (150 + 660 * i / 90 - 120) / 720))) for i in range(91)]
        poly(z, '!!느린 물결', w, None, 'a2' if n == 2 else 'soft', 3.5 if n == 2 else 1.75, close=False, alt='겉질 위를 지나는 느린 물결')
        text(z, '!!느린 물결 이름', 796, 74, 130, 40, ['느린 물결', [('1초에 한 번이 안 된다', {'size': 12, 'bold': False})]], 16, 'a2' if n == 2 else 'soft', True)
    si = node(z, '시상', 420, 236, 120, 76, n == 3, 'a3', '시상', 'ink')
    he = node(z, '해마', 236, 318, 170, 84, n in (1, 4), 'a1', '해마')
    if n >= 3:
        for k, tx in enumerate((400, 480, 560)):
            line(z, f'!!방추파 길 {k+1}', 480, 236, tx, 136 + abs(k - 1) * 9, 'ink' if n == 3 else 'soft', 3 if n == 3 else 1.5, True)
        text(z, '!!방추파 이름', 566, 232, 210, 44, ['방추파', [('시상에서 오는 0.5~2초짜리 떨림', {'size': 12, 'bold': False})]], 16, 'ink' if n == 3 else 'soft', True)
    if n == 1:
        line(z, '낮의 경험', 90, 360, 232, 360, 'a1', 4, True); text(z, '낮의 경험 이름', 48, 366, 150, 24, '낮의 경험', 16, 'a1', True)
    if n == 4:
        for k, (tx, ty) in enumerate(((210, 178), (262, 148), (318, 126))):
            line(z, f'되감기 길 {k+1}', 300 + k * 14, 320, tx, ty + 10, 'a1', 4, True)
        text(z, '되감기 이름', 48, 270, 176, 44, ['되감기', [('낮의 순서가 짧게 되풀이된다', {'size': 12, 'bold': False})]], 16, 'a1', True)
    # 오른쪽 아래 작은 셈: 몇 번째 조각인가
    text(z, '조각 번호', 800, 452, 112, 48, [[(str(n), {'size': 40, 'bold': True}), (' / 4', {'size': 16, 'color': 'soft'})]], 40, 'ink', align=AL.RIGHT, anchor=AN.BOTTOM, sp=1)
    morph(z, 900)
D.save('demo.pptx')
