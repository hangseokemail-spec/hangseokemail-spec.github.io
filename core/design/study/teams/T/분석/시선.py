#!/usr/bin/env python3
"""실제 눈 움직임 기록으로, 눈이 어디에 머무는지 센다. 화면 가운데를 보는 버릇은 '같은 갈래 다른 그림의 고정점'과 견줘 덜어 낸다.
  U2NETP=… YUNET=… python3 시선.py ueyes폴더 쇼핑폴더 --out 결과.json
ueyes폴더: u/(그림) UEyes_dataset/  ·  쇼핑폴더: ALLSTIMULI/ ALLFIXATIONMAPS/"""
import argparse, csv, glob, importlib.util, json, os, pickle, sys
from multiprocessing import Pool

os.environ.setdefault('OMP_NUM_THREADS', '1')
import cv2, numpy as np

_s = importlib.util.spec_from_file_location('jae', os.path.join(os.path.dirname(os.path.abspath(__file__)), '재기.py')); J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)
K = 360  # 지도 긴 변
SCREEN, DY = 16 / 10, .04  # UEyes를 잰 화면의 가로세로비와, 기록이 위로 밀린 만큼(화면 높이의 4%). 일곱 장에 한 장으로 맞췄고(네 갈래 모두 같은 값) 그 장들은 셈에서 뺀다
YN = ['글자', '큰 글자', '작은 글자', '얼굴', '주인공', '빈 곳']
GO = ['테두리 많음', '색 진함', '둘레와 색 다름', '둘레와 밝기 다름', '밝음', '따뜻한 색']


def maps(path):
    im = cv2.imread(path); h, w = im.shape[:2]; k = 960 / max(h, w); im = J.fit(im, k) if k < 1 else im; h, w = im.shape[:2]
    s = J.fit(im, K / max(h, w)); H, W = s.shape[:2]; k = K / max(h, w); lab = J.oklab(s[:, :, ::-1]); lab = np.asarray(lab, np.float32).reshape(H, W, 3)
    T = np.zeros((H, W), np.uint8); B = T.copy(); S = T.copy(); F = T.copy(); bx = [b * k for b in J.text_boxes(im)]
    hs = [min(np.linalg.norm(b[0] - b[3]), np.linalg.norm(b[0] - b[1])) for b in bx]; big = max(hs) if hs else 0
    for b, x in zip(bx, hs):
        for m in (T, B if x >= .6 * big else S): cv2.fillPoly(m, [b.round().astype(int)], 1)
    if 'face' not in J._net: J._net['face'] = cv2.FaceDetectorYN.create(os.environ['YUNET'], '', (w, h), .8)
    d = J._net['face']; d.setInputSize((w, h)); _, f = d.detect(im)
    for x, y, a, b in ([] if f is None else f[:, :4] * k): cv2.rectangle(F, (int(x), int(y)), (int(x + a), int(y + b)), 1, -1)
    m = cv2.resize(J.subject(im), (W, H)) > .5
    g = cv2.GaussianBlur; e = cv2.Canny(cv2.cvtColor(s, cv2.COLOR_BGR2GRAY), 60, 140) > 0; ed = g(e.astype(np.float32), (0, 0), 6)
    C = np.hypot(lab[..., 1], lab[..., 2]); near, far = g(lab, (0, 0), 4), g(lab, (0, 0), 40); q = near - far
    return {'글자': T > 0, '큰 글자': B > 0, '작은 글자': S > 0, '얼굴': F > 0, '주인공': m, '빈 곳': ed < .01, '테두리 많음': ed, '색 진함': g(C, (0, 0), 4), '둘레와 색 다름': np.hypot(q[..., 1], q[..., 2]),
            '둘레와 밝기 다름': np.abs(q[..., 0]), '밝음': near[..., 0], '따뜻한 색': near[..., 1] + near[..., 2]}


def at(M, xy):
    H, W = M['글자'].shape; x = np.clip((xy[:, 0] * W).astype(int), 0, W - 1); y = np.clip((xy[:, 1] * H).astype(int), 0, H - 1); return np.stack([M[k][y, x].astype(np.float32) for k in YN + GO])


def auc(a, b):
    b = np.sort(b); return float((np.searchsorted(b, a, 'left') + np.searchsorted(b, a, 'right')).mean() / 2 / len(b))


def one(j):
    p, fx, ctl = j; M = maps(p); a, b = at(M, fx[:, :2]), at(M, ctl); o = {'n': len(fx), 'area': {k: float(M[k].mean()) for k in YN}}
    o['hit'] = {k: float(a[i].mean()) for i, k in enumerate(YN)}; o['ctl'] = {k: float(b[i].mean()) for i, k in enumerate(YN)}; o['auc'] = {k: auc(a[len(YN) + i], b[len(YN) + i]) for i, k in enumerate(GO)}
    if fx.shape[1] > 2:  # 본 지 1초 안과 그 뒤
        for nm, w in (('first', fx[:, 2] < 1), ('later', fx[:, 2] >= 1)): o[nm] = {k: float(a[i][w].mean()) if w.any() else None for i, k in enumerate(YN)}
    return o


def ueyes(root):
    cat = {r['Image Name']: r['Category'] for r in csv.DictReader(open(f'{root}/UEyes_dataset/image_types.csv', encoding='utf-8-sig'), delimiter=';')}; F = {}
    for f in glob.glob(f'{root}/UEyes_dataset/eyetracker_logs/*.csv'):
        seen = {}
        for r in csv.reader(open(f, encoding='utf-8', errors='replace')):
            if len(r) < 12 or r[1] not in cat or r[10] != '1': continue
            seen[r[1], r[9]] = (float(r[5]), float(r[6]), float(r[7]), float(r[8]))
        for (n, _), v in seen.items(): F.setdefault(n, []).append(v)
    I = {}; fit = set(sorted(n for n in F if os.path.exists(f'{root}/u/{n}.jpg'))[::7])
    for n, v in F.items():
        p = f'{root}/u/{n}.jpg'
        if n in fit or not os.path.exists(p): continue
        h, w = cv2.imread(p, cv2.IMREAD_REDUCED_GRAYSCALE_4).shape; v = np.array(v); r = w / h / SCREEN; sx, sy = (1, 1 / r) if r > 1 else (r, 1)
        x, y = (v[:, 0] - .5) / sx + .5, (v[:, 1] + DY - .5) / sy + .5; ok = (x >= 0) & (x <= 1) & (y >= 0) & (y <= 1) & (v[:, 2] > .15)
        I[n] = (cat[n], p, np.stack([x, y, v[:, 2]], 1)[ok], float(1 - ((x < 0) | (x > 1) | (y < 0) | (y > 1)).mean()))
    return I


def shop(root):
    I = {}
    for f in glob.glob(f'{root}/ALLFIXATIONMAPS/*_fixPts.jpg'):
        n = os.path.basename(f)[:-11]; m = cv2.imread(f, 0); p = f'{root}/ALLSTIMULI/{n}.jpg'
        if m is None or not os.path.exists(p): continue
        c = cv2.connectedComponentsWithStats((m > 127).astype(np.uint8))[3][1:]; I[n] = ('shop', p, c / np.array([m.shape[1], m.shape[0]]), 1.)
    return I


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('ueyes'); p.add_argument('shop'); p.add_argument('--out', required=True); p.add_argument('--n', type=int, default=0); p.add_argument('--procs', type=int, default=os.cpu_count()); a = p.parse_args()
    I = ueyes(a.ueyes) | shop(a.shop); r = np.random.default_rng(5); R = {}; J2 = []; ks = []
    for c in sorted({v[0] for v in I.values()}):
        g = sorted(k for k in I if I[k][0] == c and len(I[k][2]) >= 20); print(c, len(g), '그림 안에 든 고정점', round(float(np.mean([I[k][3] for k in g])), 3), flush=True)
        for k in g[:a.n or None]:
            oth = [g[i] for i in r.choice(len(g), 25, replace=False) if g[i] != k]; J2.append((I[k][1], I[k][2], np.concatenate([I[q][2][:, :2] for q in oth]))); ks.append((c, k))
    with Pool(a.procs) as pool:
        for (c, k), o in zip(ks, pool.imap(one, J2, chunksize=4)): R[k] = {'cat': c, **o}
    X = {c: np.concatenate([I[k][2] for k in I if I[k][0] == c]) for c in {v[0] for v in I.values()}}
    grid = {c: np.histogram2d(x[:, 1], x[:, 0], bins=(12, 12), range=((0, 1), (0, 1)))[0].tolist() for c, x in X.items()}
    json.dump({'images': R, 'grid': grid}, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__': main()
