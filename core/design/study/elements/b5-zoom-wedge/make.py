# 온 밤을 위에 두고, 고른 90분을 사다리꼴로 끌어내려 크게 본다. 위 띠와 아래 띠는 같은 자료에서 같은 비율로 그린다.
from bones import *
D = Deck({'dk1': '1D2140', 'lt1': 'FFFFFF', 'dk2': '6B7090', 'lt2': 'E4E6F3', 'accent1': '2B3A8F', 'accent2': 'A9B5EA', 'accent3': 'F0703C', 'accent4': 'D7DCF5'},
 {'전체와 확대': [('제목', 'title', 0, 48, 34, 864, 46, 32, True, '확대한 곳에서 알게 된 것'), ('출처', 'body', 13, 48, 508, 800, 16, 11, False, '출처', 'tx2')]})
# 깊은 잠(옛 3, 4단계)의 몫은 facts/대조.md가 같은 그림에서 다시 잰 값: 주기마다 약 59, 57, 44, 32, 30% → 90분으로 53, 51, 40, 28, 27분(어림).
# 꿈꾸는 잠은 처음 어림 그대로(10, 15, 23, 30, 40분), 얕은 잠은 90분에서 둘을 뺀 나머지.
SRC = '모식도. 주기마다의 몫은 컬럼비아 대학 SHP 신경과학 11주차 22쪽 그림에서 어림한 값(깊은 잠은 옛 3, 4단계). 한 주기를 90분으로 고르게 그렸으나 잰 가운데값은 96분이고 첫 주기가 더 짧다(Cajochen 2024)'
K = {'얕은 잠': ('a2', 'ink'), '깊은 잠': ('a1', 'bg'), '꿈꾸는 잠': ('a3', 'ink')}
C = [[('얕은 잠', 27), ('깊은 잠', 53), ('꿈꾸는 잠', 10)], [('얕은 잠', 24), ('깊은 잠', 51), ('꿈꾸는 잠', 15)], [('얕은 잠', 27), ('깊은 잠', 40), ('꿈꾸는 잠', 23)],
     [('얕은 잠', 32), ('깊은 잠', 28), ('꿈꾸는 잠', 30)], [('얕은 잠', 23), ('깊은 잠', 27), ('꿈꾸는 잠', 40)]]
X0, W, GAP, Y, H = 48, 864, 6, 128, 58; CW = (W - GAP * 4) / 5
SAY = {'얕은 잠': '오가는 길', '깊은 잠': '해마가 되감고\n겉질이 받아 적는 때', '꿈꾸는 잠': '깬 뇌처럼\n빠르게 떨린다'}
def night(z, pick=None):
    for i, cyc in enumerate(C):
        x = X0 + i * (CW + GAP)
        for k, m in cyc:
            w = CW * m / 90; dim = pick is not None and i != pick
            shape(z, f'!!{i+1}주기 {k}', S.RECTANGLE, x, Y, w, H, 'a4' if dim else K[k][0], None, alt=f'{i+1}번째 주기의 {k} {m}분'); x += w
    for i, t in enumerate(['밤 11시', '0시 30분', '2시', '3시 30분', '5시', '6시 30분']):
        x = X0 + i * (CW + GAP) - (GAP if i == 5 else 0)
        text(z, f'!!시각 {t}', x - (60 if i == 5 else 0), 104, 60, 18, t, 13, 'soft', align=AL.RIGHT if i == 5 else AL.LEFT)
z = D.slide('전체와 확대', {0: '하룻밤은 약 90분짜리 네댓 토막이다', 13: SRC}, '색이 왼쪽에서 오른쪽으로 어떻게 옮겨 가는지 먼저 찾게 한다.'); night(z)
for (k, tot), y in zip([(k, sum(m for c in C for q, m in c if q == k)) for k in K], (246, 322, 398)):
    shape(z, f'{k} 합계 막대', S.RECTANGLE, 200, y, 712 * tot / 240, 46, K[k][0], None, alt=f'{k} 합계 {tot}분')
    text(z, f'{k} 이름', 48, y, 144, 46, k, 22, 'ink', True, anchor=AN.MIDDLE)
    text(z, f'{k} 시간', 212, y, 300, 46, f'{tot // 60}시간 {tot % 60}분', 20, K[k][1], True, anchor=AN.MIDDLE)
morph(z)
for pick, t, note in ((0, '첫 토막은 절반 넘게 깊은 잠이다', '앞 시간을 잘라 내면 무엇을 잃는지 묻는다.'), (4, '새벽 토막은 깊은 잠이 짧고 꿈이 길다', '위의 띠에서 쐐기만 오른쪽으로 옮겨 간다.')):
    z = D.slide('전체와 확대', {0: t, 13: SRC}, note); night(z, pick)
    a = X0 + pick * (CW + GAP)
    poly(z, '!!확대 쐐기', [(a, Y + H), (a + CW, Y + H), (X0 + W, 262), (X0, 262)], 'pale', None, alt='위의 한 토막을 아래로 확대한다는 표시')
    x = X0
    for k, m in C[pick]:
        w = W * m / 90
        shape(z, f'!!확대 {k}', S.RECTANGLE, x, 262, w, 132, K[k][0], None, alt=f'{k} {m}분')
        text(z, f'!!확대 {k} 분', x + 12, 272, max(w - 14, 74), 60, [[(str(m), {'size': 44 if w > 110 else 36, 'bold': True}), ('분', {'size': 18, 'bold': True})]], 44, K[k][1], True, sp=1)
        text(z, f'!!{k} 풀이', x + (12 if w > 110 else -34), 404, max(w - 12, 130), 80, [[(k, {'size': 18, 'bold': True})], [(SAY[k], {'size': 15})]], 15, 'ink', sp=1.25); x += w
    morph(z, 800)
D.save('demo.pptx')
