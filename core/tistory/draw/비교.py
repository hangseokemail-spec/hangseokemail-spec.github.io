"""연재 「회사는 어떻게 돈을 벌까」의 그림 틀: 막대 두셋을 같은 자로 견준다.
  python3 비교.py <그림도구 폴더> <값.json> <만들 폴더>
값.json: {"이름","종이","제목":[[글,색]..두 줄],"작은말","사진","사진자리":[x,y,너비],"단위","막대":[{"밑","칸":[[값,말,색]..아래부터],"합","동그라미"}],"점선":값}
색은 빨강 파랑 먹 보라 연보라 초록 주황. 막대 높이는 값에서 셈한다."""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from kit import *
v = json.loads(Path(sys.argv[2]).read_text()); start(sys.argv[3])
C = dict(빨강=RED, 파랑=BLU, 먹=INK, 보라='#4b3fa0', 연보라='#8a7bd8', 초록='#0f6b4f', 주황='#e8641b')
bars, bot, top = v['막대'], 1090, 550
k = (bot - top) / max(sum(c[0] for c in b['칸']) for b in bars)
left, right = v.get('왼쪽', 560), 1490
gap = 60; w = (right - left - gap * (len(bars) - 1)) / len(bars)
s = bg(v['종이'])
for i, (t, c) in enumerate(v['제목']):
    s += title(t, 232, 92 + i * 142, 132, C[c], -1)
s += hand(v['작은말'], 1492, 300, 58, at='r'); last = ''
for i, b in enumerate(bars):
    x = left + i * (w + gap); y = bot
    for val, say, col in b['칸']:
        h = val * k; s += box(C[col], x, y - h, x + w, y, False, y == bot)
        lines = say.split('\n'); z = 62; room = len(lines) * 72
        for n, ln in enumerate(lines):
            s += (num if n else hand)(ln, x + w / 2, y - h / 2 - room / 2 + 6 + n * 72, z, '#fff', at='c')
        y -= h
    s += num(b['합'], x + w / 2, y - 106, 84, C[b.get('합색', '먹')], at='c')
    if b.get('동그라미'):
        last += pen(x + w / 2, y - 66, len(b['합']) * 38, 62, 12)
    s += hand(b['밑'], x + w / 2, bot + 26, 62, at='c')
s += line([(left - 20, bot), (right + 20, bot)])
if v.get('사진'):
    s += photo(v['사진'], *v['사진자리'])
save('1-' + v['이름'], s + last)
finish()
