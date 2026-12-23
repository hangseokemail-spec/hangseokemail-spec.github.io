#!/usr/bin/env python3
"""색 재는 도구. 모든 자리가 같은 식으로 센다.
  color.py contrast '#111' '#fff'          글자 대비(WCAG 2)
  color.py oklch '#c8321f' […]             밝기 L, 채도 C, 색상 h
  color.py hex 0.62 0.17 30                oklch를 화면 색으로. 넘치면 채도만 줄이고 알린다
  color.py area 그림.jpg [그림2 …] [-n 8] [--box x,y,w,h]   화소를 세어 색마다 넓이(%). box는 %
  color.py eyes '#c8321f' '#2f7d4f'        빨강·초록·파랑을 가려 보기 어려운 눈에서 두 색의 차이
  color.py check [id …]                    colors/*.json 카드 점검
"""
import glob, json, math, os, re, sys

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORDS = {
    'env': '밝은 방|어두운 화면|큰 무대|햇빛 아래|종이'.split('|'),
    'image': '사진|삽화|차트|글자만|캐릭터|물건'.split('|'),
    'context': '경고|축하|차분한 보고|설득|설명|놀이|추모와 기억|고급|계절'.split('|'),
    'sit': 'glance decide explore read report teach persuade stage play'.split(),
    'con': 'one compare trend rank part process relation place range list text image'.split(),
}
NEED = 'id name date made field env image context sit con says why roles pairs mix dark clash avoid from seen sample by'.split()
# Machado·Oliveira·Fernandes 2009, 세기 1.0. 선형 RGB에 곱한다
EYES = {
    '빨강 약함': ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)),
    '초록 약함': ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.011820, .042940, .968881)),
    '파랑 약함': ((1.255528, -.076749, -.178779), (-.078411, .930809, .147602), (.004733, .691367, .303900)),
}


def rgb(h):
    h = h.strip().lstrip('#')
    h = ''.join(c * 2 for c in h) if len(h) == 3 else h
    if not re.fullmatch(r'[0-9a-fA-F]{6}', h):
        raise ValueError('색 값이 아님: ' + h)
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def hexa(c):
    return '#' + ''.join(f'{round(min(max(x, 0), 1) * 255):02x}' for x in c)


def lin(c):
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def gam(c):
    return [12.92 * x if x <= .0031308 else 1.055 * max(x, 0) ** (1 / 2.4) - .055 for x in c]


def lum(h):
    r, g, b = lin(rgb(h))
    return .2126 * r + .7152 * g + .0722 * b


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def lab_lin(c):
    r, g, b = c
    l = (.4122214708 * r + .5363325363 * g + .0514459929 * b)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b)
    l, m, s = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    return (.2104542553 * l + .7936177850 * m - .0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + .4505937099 * s,
            .0259040371 * l + .7827717662 * m - .8086757660 * s)


def oklab(h):
    return lab_lin(lin(rgb(h)))


def oklch(h):
    L, a, b = oklab(h)
    return L, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def _back(L, C, h):
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l = (L + .3963377774 * a + .2158037573 * b) ** 3
    m = (L - .1055613458 * a - .0638541728 * b) ** 3
    s = (L - .0894841775 * a - 1.2914855480 * b) ** 3
    return (4.0767416621 * l - 3.3077115913 * m + .2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
            -.0041960863 * l - .7034186147 * m + 1.7076147010 * s)


def from_oklch(L, C, h):
    """(색 값, 실제로 쓴 채도). 화면이 못 내는 색이면 밝기와 색상은 두고 채도만 줄인다."""
    ok = lambda c: all(-.0005 <= x <= 1.0005 for x in _back(L, c, h))
    if not ok(C):
        lo, hi = 0, C
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if ok(mid) else (lo, mid)
        C = lo
    return hexa(gam(_back(L, C, h))), C


def eye(h, who):
    c = lin(rgb(h))
    return hexa(gam([min(max(sum(k * x for k, x in zip(row, c)), 0), 1) for row in EYES[who]]))


def gap(a, b):
    """oklab 거리 ×100. 2쯤이면 겨우 다르고, 10 아래는 작은 조각에서 헷갈린다(우리가 정한 문턱)."""
    return 100 * math.dist(oklab(a), oklab(b))


def area(files, n=8, box=None):
    import numpy as np
    from PIL import Image
    px = []
    for f in files:
        im = Image.open(f).convert('RGB')
        if box:
            x, y, w, h = (v / 100 for v in box)
            im = im.crop((int(x * im.width), int(y * im.height), int((x + w) * im.width), int((y + h) * im.height)))
        im.thumbnail((400, 400), Image.NEAREST)  # 섞인 가운데 색을 만들지 않게 가까운 화소로 줄인다
        px.append(np.asarray(im).reshape(-1, 3))  # 그림마다 화소 수가 비슷하게
    px = np.concatenate(px).astype(float)
    c = px / 255
    l = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    A = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
    B = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])
    lab = np.cbrt(l @ A.T) @ B.T
    # 씨앗: 가장 많은 칸부터 서로 0.06 넘게 떨어진 색. 작은 강조색도 남게 채도에 무게를 준다
    cell = np.round(lab / .03).astype(int)
    u, inv, cnt = np.unique(cell, axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    mid = np.stack([np.bincount(inv, lab[:, i]) for i in range(3)], 1) / cnt[:, None]
    w = cnt * (1 + 12 * np.hypot(mid[:, 1], mid[:, 2]))
    seeds = []
    for i in np.argsort(-w):
        if cnt[i] >= len(px) * .001 and all(np.linalg.norm(mid[i] - s) > .06 for s in seeds):
            seeds.append(mid[i])
        if len(seeds) == n:
            break
    S = np.array(seeds)
    for _ in range(8):
        k = np.argmin(((lab[:, None] - S[None]) ** 2).sum(2), 1)
        S = np.array([lab[k == i].mean(0) if (k == i).any() else S[i] for i in range(len(S))])
    out = []
    for i in range(len(S)):
        m = k == i
        if m.any():
            q = px[m]
            rep = q[np.argmin(((lab[m] - S[i]) ** 2).sum(1))]  # 실제로 있는 화소를 대표로
            out.append((hexa(rep / 255), round(100 * m.mean(), 1)))
    return sorted(out, key=lambda x: -x[1])


def check(ids):
    bad = n = 0
    names = {os.path.basename(os.path.dirname(p)) for p in glob.glob(H + '/elements/*/card.json') + glob.glob(H + '/frames/*/card.json')}
    pal = set()
    for p in ('sources/palettes.json', 'sources/palettes-art.json'):
        if os.path.exists(f'{H}/{p}'):
            pal |= {x['id'] for x in json.load(open(f'{H}/{p}', encoding='utf-8'))}
    for p in sorted(glob.glob(H + '/colors/*.json')):
        k = os.path.basename(p)[:-5]
        if ids and k not in ids:
            continue
        n += 1
        e = []
        try:
            c = json.load(open(p, encoding='utf-8'))
        except ValueError as x:
            print(k, '못 읽음', x); bad += 1; continue
        e += ['빈칸 ' + x for x in NEED if x not in c]
        if c.get('id') != k: e.append('id가 파일 이름과 다름')
        for w, ok in WORDS.items():
            e += [f'{w} 낱말 {x}' for x in c.get(w, []) if x not in ok]
        s = sum(r.get('area', 0) for r in c.get('roles', []))
        if not 97 <= s <= 103: e.append(f'넓이 합 {s}')
        for q in c.get('pairs', []):
            try:
                r = contrast(q['a'], q['b'])
            except (ValueError, KeyError) as x:
                e.append(f'짝 {x}'); continue
            if abs(r - q.get('contrast', 0)) > .1: e.append(f"대비 {q['a']} {q['b']} 적힘 {q.get('contrast')} 실제 {r:.2f}")
            if re.search('본문|작은 글', q.get('for', '')) and r < 4.5: e.append(f"본문 대비 모자람 {q['a']} {q['b']} {r:.2f}")
        for f in c.get('from', []):
            if not (f in names or f in pal or f.startswith(('http', 'k-', '견주기'))): e.append('없는 출처 ' + f)
        if c.get('sample') and not os.path.exists(f"{H}/{c['sample'].split('#')[0]}"): e.append('견본 없음 ' + c['sample'])
        if e: bad += 1; print(k, ' / '.join(e))
    print(f'색 카드 {n}장, 고칠 카드 {bad}장')
    return bad


def main(a):
    if not a or a[0] in ('-h', '--help'):
        return print(__doc__)
    cmd, a = a[0], a[1:]
    if cmd == 'contrast': print(f'{contrast(*a[:2]):.2f}')
    elif cmd == 'oklch':
        for h in a: print(h, 'L %.3f C %.3f h %.0f' % oklch(h))
    elif cmd == 'hex':
        L, C, h = map(float, a); x, c = from_oklch(L, C, h)
        print(x, '' if abs(c - C) < 1e-6 else f'(채도를 {C}에서 {c:.3f}로 줄임)')
    elif cmd == 'eyes':
        print(f'보통 눈 {gap(*a[:2]):.1f}')
        for w in EYES:
            p, q = eye(a[0], w), eye(a[1], w); print(f'{w} {p} {q} 차이 {gap(p, q):.1f}')
    elif cmd == 'area':
        n, box, fs = 8, None, []
        while a:
            x = a.pop(0)
            if x == '-n': n = int(a.pop(0))
            elif x == '--box': box = [float(v) for v in a.pop(0).split(',')]
            else: fs.append(x)
        for h, p in area(fs, n, box): print(f'{h} {p}%%  L %.2f C %.3f h %.0f' % oklch(h))
    elif cmd == 'check': sys.exit(1 if check(a) else 0)
    else: sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
