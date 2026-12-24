#!/usr/bin/env python3
"""한 호를 표지부터 뒤표지까지 재기.
  flow.py get <자리폴더> <이름> issuu <문서id> <쪽수> | archive <id> <쪽수> [첫 n] | pdf <파일> | list <주소틀 {n}> <쪽수>
  flow.py train <폴더> <pdf이름,…>     글자층이 있는 PDF로 칸 가르기를 배우고, 한 권씩 빼고 맞힌 몫을 낸다
  flow.py measure <폴더> <이름>         쪽마다 글·그림·빈자리·진한색·밝기 → 이름.json
  flow.py board <나갈.jpg> <폴더> <이름> [열=20]   온 호를 한 판에
쪽 그림은 폭 800으로 줄여 <폴더>/<이름>/0001.jpg에 둔다(저장소 밖)."""
import glob, io, json, os, pickle, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw

T = 20                                                     # 폭 800에서 20화소 칸 = 폭의 2.5%


def fetch(u):
    for _ in range(4):
        r = subprocess.run(['curl', '-sfL', '-m', '90', '-A', 'Mozilla/5.0', u], capture_output=True)
        if r.returncode == 0 and len(r.stdout) > 500: return r.stdout
    return None


def get(d, name, kind, *a):
    o = f'{d}/{name}'; os.makedirs(o, exist_ok=True)
    if kind == 'pdf':
        subprocess.run(['pdftoppm', '-jpeg', '-scale-to-x', '800', '-scale-to-y', '-1', a[0], f'{o}/p'], check=True, stderr=subprocess.DEVNULL)
        for i, p in enumerate(sorted(glob.glob(f'{o}/p-*.jpg')), 1): os.rename(p, f'{o}/{i:04d}.jpg')
        return
    n, k0 = int(a[1]), int(a[2]) if len(a) > 2 else 0
    url = {'issuu': lambda i: f'https://image.isu.pub/{a[0]}/jpg/page_{i}.jpg',
           'archive': lambda i: f'https://archive.org/download/{a[0]}/page/n{i - 1 + k0}_w800.jpg',
           'list': lambda i: a[0].replace('{n}', str(i))}[kind]

    def one(i):
        p = f'{o}/{i:04d}.jpg'
        if os.path.exists(p): return
        b = fetch(url(i))
        if not b: return i
        im = Image.open(io.BytesIO(b)); im.draft('RGB', (800, 1100)); im = im.convert('RGB')
        im.resize((800, round(im.height * 800 / im.width)), Image.LANCZOS).save(p, quality=86)
    with ThreadPoolExecutor(6) as ex: print(name, '못 받음', [x for x in ex.map(one, range(1, n + 1)) if x])


def feats(p):
    im = Image.open(p).convert('RGB')
    if im.width != 800: im = im.resize((800, round(im.height * 800 / im.width)))
    x = np.asarray(im).astype(np.int16); H, W = x.shape[0] // T, 800 // T
    x = x[:H * T, :W * T]; g = x @ np.array([.3, .59, .11]); s = x.max(2) - x.min(2)
    b = lambda m: m.reshape(H, T, W, T).swapaxes(1, 2).reshape(H, W, -1)
    G, S = b(g), b(s); q = np.sort(G, -1); st = G.std(-1)
    dx = b(np.pad(np.abs(np.diff(g, axis=1)), ((0, 0), (0, 1)))); dy = b(np.pad(np.abs(np.diff(g, axis=0)), ((0, 1), (0, 0))))
    hi, lo = q[..., 380], q[..., 20]
    f = [st, hi, lo, (np.abs(G - hi[..., None]) < 12).mean(-1), (np.abs(G - lo[..., None]) < 12).mean(-1),
         dx.mean(-1), dy.mean(-1), (dx > 40).mean(-1), (dy > 40).mean(-1), S.mean(-1), S.std(-1), q[..., 200]]
    F = np.stack(f, -1)
    P = np.pad(F, ((1, 1), (1, 1), (0, 0)), mode='edge')     # 이웃 3×3의 평균도 함께
    N = sum(P[i:i + H, j:j + W] for i in range(3) for j in range(3)) / 9
    return np.concatenate([F, N], -1), st, S.mean(-1), g, s


def truth(pdf, n, H, W):
    """글자층에서 낱말 상자를 읽어 칸마다 글이 있는지."""
    t = subprocess.run(['pdftotext', '-bbox', pdf, '-'], capture_output=True, text=True).stdout
    out = []
    for pg in t.split('<page ')[1:]:
        w, h = map(float, re.match(r'width="([\d.]+)" height="([\d.]+)"', pg).groups()); m = np.zeros((H, W), bool); k = 800 / w / T
        for a in re.findall(r'xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)"', pg):
            x0, y0, x1, y1 = (float(v) * k for v in a)
            m[max(0, int(y0)):max(0, int(np.ceil(y1))), max(0, int(x0)):max(0, int(np.ceil(x1)))] = True
        out.append(m)
    return out


def train(d, names):
    from sklearn.ensemble import HistGradientBoostingClassifier as C
    X, Y, K = [], [], []
    for z, n in enumerate(names):
        ps = sorted(glob.glob(f'{d}/{n}/*.jpg')); f0 = feats(ps[1])[0]; tr = truth(f'{d}/{n}.pdf', len(ps), *f0.shape[:2])
        for p, m in zip(ps, tr):
            F, st, *_ = feats(p); h = min(F.shape[0], m.shape[0]); ok = st[:h] >= 4
            X.append(F[:h][ok]); Y.append(m[:h][ok]); K.append(np.full(ok.sum(), z))
    X, Y, K = map(np.concatenate, (X, Y, K)); r = np.random.default_rng(0).permutation(len(Y))[:120000]; X, Y, K = X[r], Y[r], K[r]
    for z, n in enumerate(names):
        c = C(max_iter=100).fit(X[K != z], Y[K != z]); r = c.predict(X[K == z]); y = Y[K == z]
        print(n, '뺀 채 맞힌 칸 %.3f · 글로 본 몫 %.3f(실제 %.3f)' % ((r == y).mean(), r.mean(), y.mean()))
    pickle.dump(C(max_iter=100).fit(X, Y), open(f'{d}/tile.pkl', 'wb'))


def measure(d, name):
    c = pickle.load(open(f'{d}/tile.pkl', 'rb')); R = []
    for i, p in enumerate(sorted(glob.glob(f'{d}/{name}/*.jpg')), 1):
        F, st, sa, g, s = feats(p); e = st < 4; t = np.zeros_like(e); t[~e] = c.predict(F[~e]); im = ~e & ~t
        # 그림 속에 갇힌 매끈한 칸(하늘·벽)은 그림으로: 둘레 다섯 칸 안의 그림 몫이 절반을 넘고 종이색이 아니면
        from scipy.ndimage import uniform_filter, label
        near = uniform_filter(im.astype(float), 7); far = e & (near > .35); im |= far; e &= ~far
        lab, k = label(im); big = max(np.bincount(lab.ravel())[1:], default=0) / im.size
        paper = np.asarray(F[..., 11])[e]; col = F[..., 9][e]
        R.append({'p': i, '글': round(100 * float(t.mean()), 1), '그림': round(100 * float(im.mean()), 1), '빈': round(100 * float(e.mean()), 1),
                  '큰그림': round(100 * float(big), 1), '진한색': round(100 * float((s > 115).mean()), 1), '밝기': round(float(g.mean()) / 255, 3),
                  '색종이': round(100 * float((e & ((F[..., 9] > 40) | (F[..., 11] < 90))).mean()), 1)})
    json.dump(R, open(f'{d}/{name}.json', 'w'), ensure_ascii=False); print(name, len(R)); return R


def board(out, d, name, cols=20, cw=100):
    ps = sorted(glob.glob(f'{d}/{name}/*.jpg')); ims = []
    for p in ps:
        im = Image.open(p); im.draft('RGB', (cw, cw)); ims.append(im.convert('RGB').resize((cw, round(im.height * cw / im.width))))
    h = max(i.height for i in ims) + 14; s = Image.new('RGB', (cols * (cw + 4), h * -(-len(ims) // cols)), 'white'); dr = ImageDraw.Draw(s)
    for k, i in enumerate(ims):
        s.paste(i, (k % cols * (cw + 4), k // cols * h + 12)); dr.text((k % cols * (cw + 4) + 2, k // cols * h), str(k + 1), 'black')
    s.save(out, quality=85)


if __name__ == '__main__':
    c, *a = sys.argv[1:] or ['']
    if c == 'get': get(*a)
    elif c == 'train': train(a[0], a[1].split(','))
    elif c == 'measure': measure(*a)
    elif c == 'board': board(a[0], a[1], a[2], int(a[3]) if len(a) > 3 else 20)
    else: print(__doc__)
