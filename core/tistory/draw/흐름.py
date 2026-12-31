"""연재 그림의 둘째 틀: 한 회사의 숫자 하나가 여러 해 동안 오르내린 모습을 종이 산으로 보인다.
  python3 흐름.py <그림도구 폴더> <값.json> <만들 폴더>      (준비: pip install fonttools brotli)
값.json: {"이름","종이","산":색,"제목":[[글,색]..두 줄],"작은말","사진","사진자리":[x,y,너비],"왼쪽","점":[[해,값]..해 차례],"표시":[{"해","말","색","동그라미"}]}
표시는 셋까지, 말이 그 해의 점 위에 붙고 해는 바닥에 적힌다. 바닥은 늘 0이라 오르내림이 부풀지 않는다.
비교.py를 쓴 다음 날에 번갈아 쓴다. 해가 빠졌거나 글자가 겹치거나 숫자가 음수면 그리지 않고 까닭을 알린다."""
import json, sys
from pathlib import Path
from fontTools.ttLib import TTFont
sys.path.insert(0, sys.argv[1])
from kit import *
v = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
C = dict(빨강=RED, 파랑=BLU, 먹=INK, 보라='#4b3fa0', 연보라='#8a7bd8', 주황='#e8641b')

def stop(why): print('고칠 것', v.get('이름', ''), '\n  -', why); raise SystemExit(1)
def known(d, keys, where):
    for q in set(d) - set(keys.split()): stop(f'{where}에 모르는 이름이 있다: {q}')
known(v, '이름 종이 산 제목 작은말 사진 사진자리 왼쪽 점 표시', '값.json')
_f = {}
def width(s, size, kind='h'):
    if kind not in _f:
        D = HERE / '글꼴'; w = {}
        for p in [D / 'heejoy.woff2'] if kind == 'h' else sorted((D / 'blackhansans').rglob('*.woff2')):
            t = TTFont(p); u = t['head'].unitsPerEm; m = t['hmtx']
            for ch, g in t.getBestCmap().items(): w.setdefault(ch, m[g][0] / u)
        _f[kind] = w
    return sum(_f[kind].get(ord(ch), 1) for ch in s) * size

pts = v['점']; yrs = [p[0] for p in pts]; val = dict(map(tuple, pts))
if len(pts) < 5: stop('해가 다섯은 되어야 흐름이 보인다. 두셋이면 비교.py를 쓴다')
if yrs != list(range(yrs[0], yrs[-1] + 1)): stop(f'해가 빠졌거나 차례가 틀렸다: {yrs}')
if min(val.values()) < 0: stop('손실인 해가 있다. 이 틀은 0 위만 그린다')
if not 1 <= len(v['표시']) <= 3: stop('표시는 하나에서 셋까지')
if sum(bool(m.get('동그라미')) for m in v['표시']) > 1: stop('빨간 동그라미는 한 그림에 하나만')
if len(v['제목']) != 2: stop('제목은 두 줄이다')
for t, c in v['제목']:
    if width(t, 132, 'k') > 1250: stop(f'제목 줄이 길다: {t}')
low = 232 + width(v['제목'][1][0], 132, 'k') + 40 > 1490 - width(v['작은말'], 58)

left, right, top, zero = v.get('왼쪽', 600 if v.get('사진') else 260), 1480, 640 if low else 590, 1090
for m in v['표시']:                                  # 마지막 해의 말이 산 바깥쪽에 놓이게 자리를 남긴다
    if m['해'] == yrs[-1]: right = 1490 - width(m['말'], 68, 'k') / 2 / (.74 if m.get('동그라미') else 1) - 8
big = max(val.values()); X = lambda y: left + (right - left) * (y - yrs[0]) / (yrs[-1] - yrs[0]); Y = lambda n: zero - (zero - top) * n / big
top_line = [(X(y), Y(n)) for y, n in pts]
start(sys.argv[3])
s = bg(v['종이'])
for i, (t, c) in enumerate(v['제목']): s += title(t, 232, 92 + i * 142, 132, C[c], -1)
s += hand(v['작은말'], 236, 392, 58) if low else hand(v['작은말'], 1488, 300, 58, at='r')
s += cut(C[v['산']], [(left, zero)] + top_line + [(right, zero)]) + line(top_line, INK, 10)
last = ''; seen = []; feet = []
def touch(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
for m in v['표시']:
    known(m, '해 말 색 동그라미', '표시')
    if m['해'] not in val: stop(f'점에 없는 해: {m["해"]}')
    x, y = X(m['해']), Y(val[m['해']]); w = width(m['말'], 68, 'k'); round_ = m.get('동그라미')
    half = w / 2 / .74 if round_ else w / 2
    cx = min(max(x, left - 20 + half), 1490 - half); cy = y - (92 if round_ else 68)
    tall = 60 if round_ else 36
    # 비스듬한 산에 말이 걸리면 닿지 않을 때까지 조금 올리고, 그래도 걸리면 멈춘다
    under = [y0 + (y1 - y0) * q / 10 for (x0, y0), (x1, y1) in zip(top_line, top_line[1:]) for q in range(11) if cx - half - 8 < x0 + (x1 - x0) * q / 10 < cx + half + 8]
    lift = max(0, cy + tall - min(under + [y]) + 22)
    if lift > 140: stop(f'말이 산과 겹친다: {m["해"]}년 「{m["말"]}」. 다른 해를 고르거나 말을 짧게')
    cy -= lift; b = (cx - half - 8, cy - tall, cx + half + 8, cy + tall)
    if any(touch(b, q) for q in seen): stop(f'말이 서로 겹친다: {m["말"]}. 표시를 줄이거나 말을 짧게')
    seen.append(b)
    if lift > 30: s += line([(x, y - 34), (x, b[3] + 8)], INK, 6, "2 16")
    s += line([(x, y), (x, zero)], '#ffffff', 5, '4 16') + dot(x, y, C[m['색']], 24) + dot(x, y, '#ffffff', 9)
    s += num(m['말'], cx, cy - 34, 68, C[m['색']], at='c')
    if round_: last += pen(cx, cy, half, 60, 12)
    t = f'{m["해"]}년'; f = width(t, 62) / 2; fx = min(max(x, left - 20 + f), 1490 - f)
    if any(abs(fx - q) < f * 2 + 16 for q in feet): stop(f'바닥의 해가 서로 닿는다: {t}')
    feet.append(fx); s += hand(t, fx, zero + 26, 62, at='c')
s += line([(left - 20, zero), (right + 20, zero)])
if v.get('사진'): s += photo(v['사진'], *v['사진자리'])
save('1-' + v['이름'], s + last)
finish()
