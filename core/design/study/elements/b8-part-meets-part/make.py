# 두 물건을 같은 선으로 그려 나란히 놓고, 맞물리는 부분 둘을 타원 하나로 묶는다. 눈과 사진기의 단면(교과서 수준의 모식도). 960x540pt.
import math
from bones import *
D = Deck({'dk1': '0B0C0E', 'lt1': 'F4F4F2', 'dk2': '9A9DA3', 'lt2': '3B3E44', 'accent1': 'FFB454', 'accent2': '7FC8D8'},
 {'두 그림': [('제목', 'title', 0, 48, 34, 864, 48, 34, True, '물음이나 답', 'bg1'), ('밝힘', 'body', 11, 48, 508, 600, 18, 12, False, '밝힘', 'tx2')]}, num=None)
arc = lambda cx, cy, r, a0, a1, n=60, ry=None: [(cx + r*math.cos(math.radians(a0 + (a1-a0)*i/n)), cy + (ry or r)*math.sin(math.radians(a0 + (a1-a0)*i/n))) for i in range(n+1)]
CY = 292
# 두 단면은 빛이 들어오는 앞쪽을 가운데로 마주 둔다: 눈은 오른쪽을, 사진기는 왼쪽을 본다
def eye(z, hot):
    cx, r = 250, 132; c = lambda k: 'a1' if k == hot else 'bg'; w = lambda k: 4 if k == hot else 1.75
    poly(z, '눈 흰자막', arc(cx, CY, r, 36, 324), None, 'bg', 1.75, False)
    poly(z, '눈 각막', arc(cx + 88, CY, 80, -73, 73), None, 'bg', 1.75, False)
    poly(z, '눈 그물막', arc(cx, CY, r - 11, 62, 298), None, c('판'), w('판'), False)
    poly(z, '눈 수정체', arc(cx + 78, CY, 21, 0, 360, ry=43), None, c('렌즈'), w('렌즈'))
    for s in (-1, 1): line(z, f'눈 홍채 {"위" if s < 0 else "아래"}', cx + 108, CY + s*20, cx + 108, CY + s*74, c('구멍'), 5 if hot == '구멍' else 3)
    for s in (-1, 1): poly(z, f'눈 신경 {"위" if s < 0 else "아래"}', [(cx - 129, CY + 28 + s*11), (cx - 152, CY + 36 + s*11), (cx - 186, CY + 50 + s*11)], None, 'soft', 1.5, False)
def cam(z, hot):
    x0, x1 = 604, 850; c = lambda k: 'a1' if k == hot else 'bg'; w = lambda k: 4 if k == hot else 1.75
    b = shape(z, '사진기 몸통', S.ROUNDED_RECTANGLE, x0 + 76, CY - 116, x1 - x0 - 46, 232, None, 'bg', 1.75); b.adjustments[0] = .08
    shape(z, '사진기 단추', S.RECTANGLE, x0 + 118, CY - 128, 40, 12, None, 'soft', 1.5)
    poly(z, '사진기 앞통', [(x0 + 76, CY - 84), (x0 - 20, CY - 84), (x0 - 20, CY + 84), (x0 + 76, CY + 84)], None, 'bg', 1.75, False)
    poly(z, '사진기 렌즈', arc(x0 + 42, CY, 19, 0, 360, ry=62), None, c('렌즈'), w('렌즈'))
    for s in (-1, 1): line(z, f'사진기 조리개 {"위" if s < 0 else "아래"}', x0 + 6, CY + s*20, x0 + 6, CY + s*80, c('구멍'), 5 if hot == '구멍' else 3)
    line(z, '사진기 받는 판', x1 - 14, CY - 76, x1 - 14, CY + 76, c('판'), 5 if hot == '판' else 3)
def tie(z, x, y, w, h, words, wy, wx=None):
    shape(z, '묶는 타원', S.OVAL, x, y, w, h, None, 'a1', 2.25)
    text(z, '짝 이름', wx if wx is not None else x, wy, w if wx is None else 480, 34, [words], 24, 'a1', True, AL.CENTER)
SRC = '빛이 지나는 순서만 보이는 모식도. 크기의 비율은 실제와 다르다'
def names(z):
    text(z, '눈 이름', 100, 446, 300, 28, '눈', 20, 'soft', align=AL.CENTER); text(z, '사진기 이름', 640, 446, 250, 28, '사진기', 20, 'soft', align=AL.CENTER)
z = D.slide('두 그림', {0: '눈과 사진기, 어디가 닮았을까요?', 11: SRC}, '두 단면을 같은 굵기의 흰 선으로만 보여 준다. 객석이 짝을 먼저 찾는다.', 'ink'); eye(z, ''); cam(z, ''); names(z); morph(z)
z = D.slide('두 그림', {0: '밝으면 좁아지는 구멍이 둘 다 있다', 11: SRC}, '타원 하나가 두 그림을 함께 감싼다. 이름은 타원 아래에 한 번만 적는다.', 'ink'); eye(z, '구멍'); cam(z, '구멍'); names(z)
tie(z, 318, CY - 108, 332, 216, [('홍채', {}), ('  =  ', {'color': 'soft'}), ('조리개', {})], CY + 116); morph(z)
z = D.slide('두 그림', {0: '맨 안쪽에는 빛을 받는 판이 있다', 11: SRC}, '짝이 양 끝에 있으면 타원 대신 두 끝을 잇는 줄을 쓴다. 다음 장에서 뇌로 이어 간다.', 'ink'); eye(z, '판'); cam(z, '판'); names(z)
line(z, '왼쪽 짝 줄', 190, CY - 124, 190, 122, 'a1', 1.75); line(z, '이음 줄', 190, 122, 836, 122, 'a1', 1.75); line(z, '오른쪽 짝 줄', 836, 122, 836, CY - 82, 'a1', 1.75)
b = text(z, '짝 이름', 372, 104, 260, 36, [[('그물막', {}), ('  =  ', {'color': 'soft'}), ('센서', {})]], 24, 'a1', True, AL.CENTER, AN.MIDDLE); b.fill.solid(); paint(b.fill.fore_color, 'ink'); morph(z)
D.save('demo.pptx')
