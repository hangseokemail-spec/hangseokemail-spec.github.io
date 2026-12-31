"""연재 그림의 둘째 틀: 한 회사의 숫자 하나가 여러 해 동안 오르내린 모습을 종이 산으로 보인다.
  python3 흐름.py <그림도구 폴더> <값.json> <만들 폴더>      (준비: pip install fonttools brotli)
값.json: {"이름","종이","산":색,"제목":[[글,색]..두 줄],"작은말","사진","점":[[해,값]..해 차례],"표시":[{"해","말","색","동그라미"}]}
표시는 셋까지, 말이 그 해의 점 위(손실은 아래)에 붙고 해는 바닥에 적힌다. 첫해와 마지막 해도 자리가 있으면 적는다.
0에서 시작하므로 오르내림이 부풀지 않는다. 손실은 0 아래에 파랑으로 그린다. 사진은 제목 오른쪽에 저절로 맞춰 놓는다.
비교.py를 쓴 다음 날에 번갈아 쓴다. 해가 빠졌거나, 글자가 겹치거나, 말의 숫자가 값과 다르면 그리지 않고 까닭을 알린다."""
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
known(v, '이름 종이 산 제목 작은말 사진 점 표시', '값.json')
_f = {}
def width(s, size, kind='h'):
    if kind not in _f:
        D = HERE / '글꼴'; w = {}
        for p in [D / 'heejoy.woff2'] if kind == 'h' else sorted((D / 'blackhansans').rglob('*.woff2')):
            t = TTFont(p); u = t['head'].unitsPerEm; m = t['hmtx']
            for ch, g in t.getBestCmap().items(): w.setdefault(ch, m[g][0] / u)
        _f[kind] = w
    return sum(_f[kind].get(ord(ch), 1) for ch in s) * size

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

pts = v['점']; yrs = [p[0] for p in pts]; val = dict(map(tuple, pts))
if len(pts) < 5: stop('해가 다섯은 되어야 흐름이 보인다. 두셋이면 비교.py를 쓴다')
if yrs != list(range(yrs[0], yrs[-1] + 1)): stop(f'해가 빠졌거나 차례가 틀렸다: {yrs}')
if not any(val.values()): stop('값이 모두 0이다')
if not 1 <= len(v['표시']) <= 3: stop('표시는 하나에서 셋까지')
if sum(bool(m.get('동그라미')) for m in v['표시']) > 1: stop('빨간 동그라미는 한 그림에 하나만')
if len(v['제목']) != 2: stop('제목은 두 줄이다')
for t, c in v['제목']:
    if width(t, 132, 'k') > 1250: stop(f'제목 줄이 길다: {t}')
art = v.get('사진')
if art:
    if max(width(t, 132, 'k') for t, c in v['제목']) > 860: stop('제목이 길어 사진과 겹친다. 제목을 줄이거나 사진을 뺀다')
if width(v['작은말'], 58) > (840 if art else 1250): stop(f'작은말이 길다: {v["작은말"]}')
old = None
for m in sorted(v['표시'], key=lambda m: m['해']):
    known(m, '해 말 색 동그라미', '표시')
    if m['해'] not in val: stop(f'점에 없는 해: {m["해"]}')
    n = val[m['해']]; check(m['말'], n, f'{m["해"]}년')
    if old is not None and (m['색'] == '빨강' and n < old or m['색'] == '파랑' and n > old): stop(f'{m["해"]}년 「{m["말"]}」의 색이 거꾸로다. 앞 표시보다 오르면 빨강, 내리면 파랑이다')
    old = n

# ---- 자리. 산은 그림 폭을 다 쓰고, 해는 맨 아래 한 줄에 적는다 ----
hi, lo, foot = max(0, *val.values()), min(0, *val.values()), 1116
left, right, top, floor = 300 if lo else 260, 1480, 640, 930 if lo else 1090
for m in v['표시']:                                  # 마지막 해의 말이 산 바깥쪽에 놓이게 자리를 남긴다
    if m['해'] == yrs[-1]: right = 1490 - width(m['말'], 68, 'k') / 2 / (.74 if m.get('동그라미') else 1) - 8
X = lambda y: left + (right - left) * (y - yrs[0]) / (yrs[-1] - yrs[0]); Y = lambda n: top + (floor - top) * (hi - n) / (hi - lo)
zero = Y(0); path = []
for (a, p), (b, q) in zip(pts, pts[1:]):
    path.append((X(a), Y(p)))
    if p * q < 0: path.append((X(a + p / (p - q)), zero))      # 0을 지나는 자리
path.append((X(yrs[-1]), Y(pts[-1][1])))
start(sys.argv[3])
s = bg(v['종이'])
for i, (t, c) in enumerate(v['제목']): s += title(t, 232, 92 + i * 142, 132, C[c], -1)
s += hand(v['작은말'], 236, 392, 58)
if art:                                              # 제목 오른쪽 빈자리(1120~1490, 90~450)에 맞춘다
    f = next((q for q in (Path(art), Path(sys.argv[3]) / art, HERE / '사진' / art) if q.exists()), None)
    if not f: stop(f'사진이 없다: {art}')
    a, b = Image.open(f).size; k = min(370 / a, 360 / b); s += photo(art, round(1490 - a * k), round(90 + (360 - b * k) / 2), round(a * k))
if hi: s += cut(C[v['산']], [(left, zero)] + [(x, min(y, zero)) for x, y in path] + [(right, zero)])
if lo: s += cut(BLU, [(left, zero)] + [(x, max(y, zero)) for x, y in path] + [(right, zero)]) + hand('0', left - 34, zero - 30, 58, at='r')
s += line(path, INK, 10)
last = ''; seen = []; feet = []
def touch(a, b): return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
def year(y, must):
    t = f'{y}년'; f = width(t, 62) / 2; x = min(max(X(y), left - 20 + f), 1490 - f)
    if any(abs(x - q) < f * 2 + 16 for q in feet):
        if must: stop(f'바닥의 해가 서로 닿는다: {t}')
        return ''
    feet.append(x); return hand(t, x, foot, 62, at='c')
for m in v['표시']:
    x, y = X(m['해']), Y(val[m['해']]); w = width(m['말'], 68, 'k'); round_ = m.get('동그라미')
    d = 1 if val[m['해']] < 0 else -1                # 말이 놓이는 쪽. 손실이면 점 아래
    half = w / 2 / .74 if round_ else w / 2
    cx = min(max(x, left - 20 + half), 1490 - half); cy = y + d * (92 if round_ else 68)
    tall = 60 if round_ else 36
    # 비스듬한 산에 말이 걸리면 닿지 않을 때까지 조금 떼고, 그래도 걸리면 멈춘다
    near = [y0 + (y1 - y0) * q / 10 for (x0, y0), (x1, y1) in zip(path, path[1:]) for q in range(11) if cx - half - 8 < x0 + (x1 - x0) * q / 10 < cx + half + 8] + [y, zero]
    lift = max(0, tall + 22 - min(d * (cy - q) for q in near))
    if lift > 140 or d > 0 and cy + lift + tall > foot - 8: stop(f'말이 산과 겹친다: {m["해"]}년 「{m["말"]}」. 다른 해를 고르거나 말을 짧게')
    cy += d * lift; b = (cx - half - 8, cy - tall, cx + half + 8, cy + tall)
    if any(touch(b, q) for q in seen): stop(f'말이 서로 겹친다: {m["말"]}. 표시를 줄이거나 말을 짧게')
    seen.append(b)
    if lift > 30: s += line([(x, y + d * 34), (x, cy - d * (tall + 8))], INK, 6, '2 16')
    s += line([(x, y), (x, zero)], '#ffffff', 5, '4 16') + dot(x, y, C[m['색']], 24) + dot(x, y, '#ffffff', 9)
    s += num(m['말'], cx, cy - 34, 68, C[m['색']], at='c')
    if round_: last += pen(cx, cy, half, 60, 12)
    s += year(m['해'], True)
s += year(yrs[0], False) + year(yrs[-1], False)
s += line([(left - 20, zero), (right + 20, zero)])
save('1-' + v['이름'], s + last)
finish()
