# 문장 하나를 크게 놓고 낱말마다 줄을 내려 뜻을 단다. 낱말 폭은 글꼴을 재서 정한다(어림하지 않는다).
from bones import *
from PIL import ImageFont
F = ImageFont.truetype('/root/.fonts/Pretendard-Bold.otf', 200)
D = Deck({'dk1': '20222B', 'lt1': 'FFFFFF', 'dk2': '7B7F8C', 'lt2': 'E6E7EC', 'accent1': '7A1FA2', 'accent2': '00796B', 'accent3': 'C43E00', 'accent4': '1257C0'},
 {'문장 풀이': [('제목', 'title', 0, 48, 36, 700, 28, 18, False, '무엇에 대한 문장인가', 'tx2'), ('출처', 'body', 13, 48, 508, 800, 16, 11, False, '출처', 'tx2')]})
SRC = '내용: Rasch·Born 2013 초록. 깊은 잠의 때와 빠르기: USC 오스트로 위키, Purcell 2017(0.5~4Hz). 되감기: Lee·Wilson 2002, 컬럼비아 SHP 11주차'
WORDS = [('깊은 잠', 'a4', 'slow-wave sleep', '초저녁 잠에 가장 많다.\n1초에 0.5~4번 출렁이는\n느린 뇌파가 나온다.'),
         ('해마', 'a3', 'hippocampus', '귀 안쪽 깊은 곳에 있다.\n새 일을 빨리 적지만\n오래 두지는 못한다.'),
         ('되감아', 'a1', 'replay', '낮에 켜졌던 세포가\n같은 차례로 다시,\n훨씬 빠르게 켜진다.'),
         ('겉질', 'a2', 'neocortex', '뇌의 바깥쪽 껍질.\n천천히 배우는 대신\n오래 간직한다.')]
def w(t, s): return F.getlength(t) * s / 200
SZ = 66      # 가장 넓은 본고딕·명조로 바뀌어도(폭 +12%) 한 줄에 남는 크기
def row(z, nm, y, parts, on):              # 한 줄 = 글상자 하나. 낱말은 색만 다르다(글꼴이 바뀌어도 겹치지 않는다)
    x, pos, runs = 48, {}, []
    for t, col in parts:
        runs.append((t, {'color': col if (col == 'ink' or on is None or t in on) else 'soft'})); pos[t] = (x, w(t, SZ)); x += w(t, SZ)
    text(z, nm, 48, y, 900, 92, [runs], SZ, 'ink', True, sp=1.0); return pos
def build(on, title, note):
    z = D.slide('문장 풀이', {0: title, 13: SRC}, note)
    p = row(z, '!!문장 첫 줄', 188, [('깊은 잠', 'a4'), (' 동안 ', 'ink'), ('해마', 'a3'), ('가 낮의 일을', 'ink')], on)
    p |= row(z, '!!문장 둘째 줄', 280, [('되감아', 'a1'), (' ', 'ink'), ('겉질', 'a2'), ('에 옮겨 적는다', 'ink')], on)
    up = {'깊은 잠', '해마'}
    for t, col, en, d in WORDS:
        if on is not None and t not in on: continue
        x, ww = p[t]; dr = 'up' if t in up else 'dn'
        if dr == 'up':
            line(z, f'{t} 밑줄', x, 184, x + ww, 184, col, 3); line(z, f'{t} 이음', x + 1.5, 184, x + 1.5, 82, col, 1.5)
            text(z, f'{t} 풀이', x + 12, 80, 250, 100, [[(en, {'size': 13, 'color': col, 'bold': True})], [(d, {})]], 16, 'ink', sp=1.25)
        else:
            line(z, f'{t} 밑줄', x, 378, x + ww, 378, col, 3); line(z, f'{t} 이음', x + 1.5, 378, x + 1.5, 484, col, 1.5)
            text(z, f'{t} 풀이', x + 12, 388, 250, 100, [[(en, {'size': 13, 'color': col, 'bold': True})], [(d, {})]], 16, 'ink', sp=1.25)
    morph(z, 500)
build([], '잠이 기억을 굳히는 과정을 한 문장으로', '문장을 한 번 읽는다. 모르는 낱말이 몇 개인지 묻는다.')
build(['해마', '겉질'], '먼저 두 곳의 이름', '장소 둘만 켠다. 나머지 글은 자리를 지킨다.')
build(None, '이제 문장이 읽힌다', '처음 문장을 다시 읽는다.')
D.save('demo.pptx')
