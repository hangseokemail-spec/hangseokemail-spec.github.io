# 온 밤을 위에 두고, 고른 90분을 사다리꼴로 끌어내려 크게 본다. 위 띠와 아래 띠는 같은 자료에서 같은 비율로 그린다.
from bones import *
D = Deck({'dk1': '1D2140', 'lt1': 'FFFFFF', 'dk2': '6B7090', 'lt2': 'E4E6F3', 'accent1': '2B3A8F', 'accent2': 'A9B5EA', 'accent3': 'F0703C', 'accent4': 'D7DCF5'},
 {'전체와 확대': [('제목', 'title', 0, 48, 34, 864, 46, 32, True, '확대한 곳에서 알게 된 것'), ('출처', 'body', 13, 48, 508, 840, 16, 11, False, '출처', 'tx2')]})
# 모양을 보이려고 짠 본보기다. 잰 값이 아니다. 하룻밤 450분의 합계를 facts/수면.json '그림에 쓸 범위'에 맞췄다.
# 깊은 잠 45+25+13+10+9 = 102분(22.7%, 범위 13~28), 꿈꾸는 잠 10+17+22+27+34 = 110분(24.4%, 범위 19~25), 얕은 잠 나머지 238분(52.9%, N1+N2 범위 45~60).
SRC = '모양을 보이려고 짠 본보기, 합계는 Kishi 2017, Garg 2026, USC 치대 위키의 범위에 맞춤(깊은 잠 13~28%, 렘 19~25%). 실제 주기 가운데값은 96분(Cajochen 2024)'
K = {'얕은 잠': ('a2', 'ink'), '깊은 잠': ('a1', 'bg'), '꿈꾸는 잠': ('a3', 'ink')}
C = [[('얕은 잠', 35), ('깊은 잠', 45), ('꿈꾸는 잠', 10)], [('얕은 잠', 48), ('깊은 잠', 25), ('꿈꾸는 잠', 17)], [('얕은 잠', 55), ('깊은 잠', 13), ('꿈꾸는 잠', 22)],
     [('얕은 잠', 53), ('깊은 잠', 10), ('꿈꾸는 잠', 27)], [('얕은 잠', 47), ('깊은 잠', 9), ('꿈꾸는 잠', 34)]]
X0, W, GAP, Y, H = 48, 864, 6, 128, 58; CW = (W - GAP * 4) / 5
SAY = {'얕은 잠': '오가는 길', '깊은 잠': '해마가 되감고\n겉질이 받아\n적는다고 본다', '꿈꾸는 잠': '깬 뇌처럼\n빠르게 떨린다'}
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
for pick, t, note in ((0, '첫 토막은 절반이 깊은 잠이다', '앞 시간을 잘라 내면 무엇을 잃는지 묻는다.'), (4, '새벽 토막은 깊은 잠이 짧고 꿈이 길다', '위의 띠에서 쐐기만 오른쪽으로 옮겨 간다.')):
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
