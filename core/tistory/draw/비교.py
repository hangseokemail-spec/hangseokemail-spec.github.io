"""연재 「회사는 어떻게 돈을 벌까」의 그림 틀: 막대 두셋을 같은 자로 견준다.
  python3 비교.py <그림도구 폴더> <값.json> <만들 폴더>      (준비: pip install fonttools brotli)
값.json: {"이름","종이","제목":[[글,색]..두 줄],"작은말","사진","사진자리":[x,y,너비],"왼쪽","막대":[{"밑","칸":[[값,말,색]..0에서 가까운 것부터],"합","합색","동그라미"}]}
색은 빨강 파랑 먹 보라 연보라 주황. 막대 높이는 값에서 셈하고, 손실(음수)은 0 아래로 그린다.
글자가 들어가지 않거나 이 틀로 그리면 안 되는 값이면 그리지 않고 까닭과 고칠 길을 알린다."""
import json, re, sys
from pathlib import Path
from fontTools.ttLib import TTFont
sys.path.insert(0, sys.argv[1])
from kit import *
v = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
C = dict(빨강=RED, 파랑=BLU, 먹=INK, 보라='#4b3fa0', 연보라='#8a7bd8', 주황='#e8641b')

def stop(why): print('고칠 것', v.get('이름', ''), '\n  -', why); raise SystemExit(1)
def known(d, keys, where):
    for q in set(d) - set(keys.split()): stop(f'{where}에 모르는 이름이 있다: {q}')
known(v, '이름 종이 제목 작은말 사진 사진자리 왼쪽 막대', '값.json')

# ---- 글자 폭. 그리기 전에 글꼴에서 잰다 ----
_f = {}
def _font(kind):
    if kind not in _f:
        D = HERE / '글꼴'; files = [D / 'heejoy.woff2'] if kind == 'h' else sorted((D / 'blackhansans').rglob('*.woff2'))
        w = {}
        for p in files:
            t = TTFont(p); u = t['head'].unitsPerEm; m = t['hmtx']
            for ch, g in t.getBestCmap().items(): w.setdefault(ch, m[g][0] / u)
        _f[kind] = w
    return _f[kind]
def width(s, size, kind='h'): return sum(_font(kind).get(ord(ch), 1) for ch in s) * size

def check(t, n, where):
    """말에 적은 숫자가 값과 같은지. 조와 억이 있으면 값은 억으로 적은 것으로 본다."""
    q = t.replace(',', '').replace('−', '-'); d = r'(\d+(?:\.(\d+))?)'
    m = re.search(d + r'\s*조(?:\s*' + d + r'\s*억)?', q)
    if m: got = float(m[1]) * 1e4 + float(m[3] or 0); near = .5 if m[3] else .5e4 / 10 ** len(m[2] or '')
    else:
        m = re.search(d, q)
        if not m: return
        got = float(m[1]); near = .5 / 10 ** len(m[2] or '')
    if '-' in q[:m.start() + 1] or re.search('손실|적자', q): got = -got
    if abs(got - n) > near + 1e-6: stop(f'{where}: 적은 말 「{t}」과 값 {n}이 다르다. 같은 단위로 맞춘다')

bars = v['막대']
if not 2 <= len(bars) <= 3: stop(f'막대는 둘이나 셋이어야 한다. 지금 {len(bars)}개')
if sum(bool(b.get('동그라미')) for b in bars) > 1: stop('빨간 동그라미는 한 그림에 하나만')
for b in bars:
    known(b, '밑 칸 합 합색 동그라미', f'막대 「{b.get("밑")}」')
    s = [c[0] for c in b['칸']]
    if min(s) < 0 < max(s): stop(f'「{b["밑"]}」 막대 하나에 이익과 손실이 섞였다. 막대를 따로 나눈다')
    for c in b['칸']:
        if c[2] not in C: stop(f'없는 색: {c[2]}. {", ".join(C)} 가운데 고른다')
tot = [sum(c[0] for c in b['칸']) for b in bars]
big = max(map(abs, tot))
if not big: stop('값이 모두 0이다')
for b, t in zip(bars, tot):
    check(b['합'], t, b['밑'])
    if abs(t) < big * .04: stop(f'「{b["밑"]}」이 가장 큰 막대의 {abs(t) / big:.1%}뿐이라 보이지 않는다. 작은 쪽을 확대하는 그림(코스트코 글)으로 그린다')

left, right, gap = v.get('왼쪽', 560 if v.get('사진') else 260), 1500, 60
w = (right - left - gap * (len(bars) - 1)) / len(bars)

# ---- 제목과 작은말. 제목이 길면 작은말을 아랫줄로 내린다 ----
if len(v['제목']) != 2: stop('제목은 두 줄이다')
for t, c in v['제목']:
    if width(t, 132, 'k') > 1250: stop(f'제목 줄이 길다: {t}')
low = 232 + width(v['제목'][1][0], 132, 'k') + 40 > 1490 - width(v['작은말'], 58)
if width(v['작은말'], 58) > 1250: stop(f'작은말이 길다: {v["작은말"]}')
top, bot = (650 if low else 570), 1090
up, down = max(0, *tot), -min(0, *tot)
if down: bot -= 20                                   # 손실 막대 아래에는 숫자까지 들어간다
under = 110 if down else 0
if not up: top -= 40
k = (bot - under - top) / (up + down); zero = top + up * k

start(sys.argv[3])
s = bg(v['종이'])
for i, (t, c) in enumerate(v['제목']): s += title(t, 232, 92 + i * 142, 132, C[c], -1)
s += hand(v['작은말'], 236, 392, 58) if low else hand(v['작은말'], 1488, 300, 58, at='r')
last = ''
for i, (b, t) in enumerate(zip(bars, tot)):
    x, mid, d = left + i * (w + gap), left + i * (w + gap) + w / 2, -1 if t >= 0 else 1   # d: 막대가 뻗는 쪽
    y = zero
    for val, say, col in b['칸']:
        h = abs(val) * k; y2 = y + d * h
        s += box(C[col], x, min(y, y2), x + w, max(y, y2), False, y == zero)
        lines = say.split('\n') if say else []; room = len(lines) * 72
        if lines and h < room + 14: stop(f'「{b["밑"]}」의 칸 「{lines[0]}」이 낮아({h:.0f}픽셀) 글자가 안 들어간다. 말을 비우거나("") 줄을 줄이거나 옆 칸과 합친다')
        for n, ln in enumerate(lines):
            if width(ln, 62, 'k' if n else 'h') > w - 20: stop(f'「{b["밑"]}」 칸의 글자가 막대보다 길다: {ln}. 줄이거나 \\n으로 나눈다')
            s += (num if n else hand)(ln, mid, (y + y2) / 2 - room / 2 + 6 + n * 72, 62, '#fff', at='c')
        y = y2
    # 합. 막대와 동그라미 자리에 맞춰 글자를 줄인다
    limit = (w + gap) * .62 if b.get('동그라미') else w + gap - 30
    size = min(84, 84 * limit / width(b['합'], 84, 'k'))
    if size < 56: stop(f'합의 숫자가 길어 너무 작아진다: {b["합"]}. 소수점을 줄이거나 사진을 빼서 막대를 넓힌다')
    cy = y + d * (92 if b.get('동그라미') else 62)
    s += num(b['합'], mid, cy - size / 2, round(size), C[b.get('합색', '먹')], at='c')
    if b.get('동그라미'): last += pen(mid, cy, width(b['합'], size, 'k') / 2 / .74, 72, 12)
    if width(b['밑'], 62) > w + gap - 24: stop(f'막대 이름이 길다: {b["밑"]}. 줄인다')
    s += hand(b['밑'], mid, zero + 26 if d < 0 else zero - 84, 62, at='c')   # 손실 막대의 이름은 0 위에
s += line([(left - 20, zero), (right + 20, zero)])
if v.get('사진'): s += photo(v['사진'], *v['사진자리'])
save('1-' + v['이름'], s + last)
finish()
