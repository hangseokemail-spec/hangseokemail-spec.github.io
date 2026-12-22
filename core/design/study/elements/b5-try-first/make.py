# 먼저 시키고 나중에 설명한다. 1 숫자를 보여 줌(6초 뒤 저절로 넘어감) 2 빈 칸 3 같은 숫자를 묶음 4 이름을 붙임
from bones import *
D = Deck({'dk1': '141414', 'lt1': 'FFD400', 'dk2': '5C4D00', 'lt2': 'F2C200', 'accent1': 'FFFFFF', 'accent2': 'D11A2A'},
 {'한 줄': [('제목', 'title', 0, 48, 34, 640, 44, 28, True, '시키는 말 한 줄'), ('덧말', 'body', 11, 48, 470, 864, 30, 18, False, '덧말', 'tx1', 'b')]})
N = '0301062508151003'
CW = 54
def digits(z, groups, y, col='ink', gap=0, hide=False):
    total = len(N) * CW + gap * (len(groups) - 1); x = 48 + (864 - total) / 2; k = 0; spans = []
    for g in groups:
        x0 = x
        for ch in g:
            text(z, f'!!숫자 {k+1}', x, y, CW, 150, ch, 82, col, True, AL.CENTER, AN.MIDDLE, 1.0) if not hide else shape(z, f'!!숫자 {k+1} 빈칸', S.RECTANGLE, x + 10, y + 118, CW - 20, 5, 'ink'); x += CW; k += 1
        spans.append((x0, x)); x += gap
    return spans
z = D.slide('한 줄', {0: '6초 동안 외우세요.', 11: '소리 내지 말고, 적지도 말고.'}, '6초 뒤 저절로 넘어간다. 읽어 주지 않는다.'); digits(z, [N], 190)
morph(z, 300, 6000)
z = D.slide('한 줄', {0: '몇 개 적을 수 있나요?', 11: '처음 몇 개는 떠오르는데 가운데가 비지 않나요.'}, '15초 기다린다. 다 맞힌 사람에게 어떻게 외웠는지 묻는다. '); digits(z, [N], 190, hide=True); morph(z, 300)
z = D.slide('한 줄', {0: '넷씩 끊어 보세요', 11: '열여섯 개가 네 개로 줄었다. 이미 아는 날은 새로 외울 것이 없다.'}, '숫자가 앞 장의 자리에서 그대로 벌어지는 것을 보여 준다. 청중이 먼저 웃을 때까지 기다린다.')
CW = 48
for (a, b), lab in zip(digits(z, ['0301', '0625', '0815', '1003'], 178, gap=32), ('삼일절', '육이오', '광복절', '개천절')):
    line(z, f'{lab} 밑줄', a + 4, 312, b - 4, 312, 'a2', 6); text(z, f'{lab} 이름', a, 324, b - a, 40, lab, 28, 'a2', True, AL.CENTER)
morph(z, 900)
z = D.slide('한 줄', {0: '이것을 덩이 짓기라고 부른다', 11: '단기 기억에는 일곱 덩이 안팎이 들어간다(MIT 9.00SC 10강 16쪽)'}, '이름은 겪은 다음에 준다.')
text(z, '열여섯', 48, 128, 360, 250, '16', 240, 'ink', True, AL.LEFT, AN.MIDDLE, .9); text(z, '넷', 660, 128, 252, 250, '4', 240, 'a2', True, AL.LEFT, AN.MIDDLE, .9)
line(z, '열여섯에서 넷으로', 420, 258, 624, 258, 'ink', 8, True)
text(z, '열여섯 설명', 60, 384, 360, 32, '낱개로 외울 때', 22, 'ink', True); text(z, '넷 설명', 668, 384, 244, 32, '아는 날로 묶었을 때', 22, 'a2', True)
morph(z, 500)
D.save('demo.pptx')
