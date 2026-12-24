#!/usr/bin/env python3
"""t9 그림에서 값을 잰다. 정의는 notes/t9.md '계산 전에 적어 둔 결정'.
쓰기: t9-feat.py <자료이름> <그림 폴더|parquet> <나갈 폴더> --models <모형 폴더> [--face] [--n 표본 장수] [--part i/k] [--procs 2]
모형 폴더(환경 변수 T9_MODELS로도 줌)에는 u2netp.onnx, unisal.onnx, yunet.onnx가 있어야 한다.
--n은 파일 이름을 해시한 순서로 앞에서 n장만 고른다. --part는 그 표본을 k조각으로 나눈 i번째(0부터)만 잰다.
한 그림에 한 줄(parquet)과 주인공·시선 지도 32x32(npy)를 남긴다. 원본 그림은 저장소에 넣지 않는다."""
import os, sys, time, hashlib, argparse
for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[k] = '1'
import cv2, numpy as np, pandas as pd
from multiprocessing import Pool
cv2.setNumThreads(1)
MEAN = np.array([.485, .456, .406], np.float32); SD = np.array([.229, .224, .225], np.float32)
AREA = 76800


def oklab(rgb):  # rgb 0..1
    a = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
    M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])
    return np.cbrt(a @ M1.T) @ M2.T


def frame(im):
    """사방이 같은 색으로 둘린 액자 테두리의 안쪽 네모. 안쪽 첫 줄의 60% 넘게 한꺼번에 색이 바뀌어야 테두리로 본다."""
    h, w = im.shape[:2]; t, b, l, r = 0, h, 0, w
    f = im.astype(np.int16)
    for _ in range(4):
        sub = f[t:b, l:r]
        sides = [sub[0], sub[-1], sub[:, 0], sub[:, -1]]
        if any(s.std(0).max() > 5 for s in sides): break
        mu = np.array([s.mean(0) for s in sides])
        if (mu.max(0) - mu.min(0)).max() > 14: break
        c = mu.mean(0); d = (np.abs(sub - c).max(2) > 14)
        rows, cols = d.mean(1), d.mean(0)
        H, W = d.shape
        def first(v, lim):
            k = 0
            while k < lim and v[k] < .02: k += 1
            return k
        a = [first(rows, H // 3), first(rows[::-1], H // 3), first(cols, W // 3), first(cols[::-1], W // 3)]
        if min(a) < 1 or a[0] >= H // 3 or a[1] >= H // 3 or a[2] >= W // 3 or a[3] >= W // 3: break
        ins = d[a[0]:H - a[1], a[2]:W - a[3]]
        if ins.shape[0] < 40 or ins.shape[1] < 40: break
        k = 2
        if min(ins[k].mean(), ins[-1 - k].mean(), ins[:, k].mean(), ins[:, -1 - k].mean()) < .6: break
        t, b, l, r = t + a[0], b - a[1], l + a[2], r - a[3]
    return t, b, l, r


NET = {}
def nets():
    if NET: return NET
    import openvino as ov
    c = ov.Core(); MD = os.environ['T9_MODELS']
    for n, s in (('u2netp', 320), ('unisal', 256)):
        m = c.read_model(f'{MD}/{n}.onnx'); m.reshape({m.inputs[0].any_name: [1, 3, s, s]})
        NET[n] = c.compile_model(m, 'CPU', {'INFERENCE_NUM_THREADS': 1, 'NUM_STREAMS': 1})
    NET['face'] = cv2.FaceDetectorYN.create(f'{MD}/yunet.onnx', '', (320, 320), .8)
    return NET


def maps(rgb):
    n = nets(); out = []
    for k, s in (('u2netp', 320), ('unisal', 256)):
        x = ((cv2.resize(rgb, (s, s), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 - MEAN) / SD).transpose(2, 0, 1)[None]
        r = np.asarray(n[k](x)[0])[0, 0]
        out.append(np.exp(r - r.max()) if k == 'unisal' else np.clip(r, 0, 1))
    return out


def cen(m):
    s = m.sum()
    if s <= 0: return np.nan, np.nan
    gx = (np.arange(m.shape[1]) + .5) / m.shape[1]; gy = (np.arange(m.shape[0]) + .5) / m.shape[0]
    return float((m.sum(0) * gx).sum() / s), float((m.sum(1) * gy).sum() / s)


def measure(bgr, face=False):
    o = {}
    H, W = bgr.shape[:2]; o['w'], o['h'] = W, H
    k = min(1, 900 / max(H, W))
    if k < 1: bgr = cv2.resize(bgr, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    t, b, l, r = frame(bgr); hh, ww = bgr.shape[:2]
    o['frame'] = 1 - (b - t) * (r - l) / (hh * ww)
    im = bgr[t:b, l:r]; hh, ww = im.shape[:2]
    o['aspect'] = ww / hh
    s = (AREA / (hh * ww)) ** .5
    im = cv2.resize(im, (max(16, round(ww * s)), max(16, round(hh * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    rgb = im[:, :, ::-1]; h, w = im.shape[:2]
    lab = oklab(rgb.astype(np.float64) / 255); L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(A, B); hue = np.degrees(np.arctan2(B, A)) % 360
    o['L'] = L.mean(); o['Lsd'] = L.std(); o['C'] = C.mean(); o['Csd'] = C.std()
    o['Cp95'] = np.quantile(C, .95)
    o['vivid'] = (C > .1).mean(); o['bw'] = float(np.quantile(C, .99) < .02)
    o['dark'] = (L < .25).mean(); o['light'] = (L > .95).mean()
    o['Lp5'], o['Lp95'] = np.quantile(L, [.05, .95])
    R, G, Bl = [rgb[..., i].astype(np.float64) for i in range(3)]
    rg = R - G; yb = (R + G) / 2 - Bl
    o['colorful'] = np.hypot(rg.std(), yb.std()) + .3 * np.hypot(rg.mean(), yb.mean())
    q = np.floor(lab / .08).astype(int); key = q[..., 0] * 10000 + q[..., 1] * 100 + q[..., 2]
    _, n = np.unique(key, return_counts=True); p = n / n.sum()
    o['ncol'] = int((p > .01).sum()); o['colent'] = float(-(p * np.log2(p)).sum())
    wgt = np.where(C > .02, C, 0); tot = wgt.sum()
    if tot / C.size > .005:
        z = (wgt * np.exp(1j * np.radians(hue))).sum() / tot
        o['hueR'] = abs(z)
        hb = np.bincount((hue // 10).astype(int).ravel() % 36, wgt.ravel(), 36) / tot
        win = np.array([hb[np.arange(i - 3, i + 3) % 36].sum() for i in range(36)])
        i = int(win.argmax()); o['h1'] = i * 10 % 360; o['s1'] = win[i]
        hb2 = hb.copy(); hb2[np.arange(i - 5, i + 5) % 36] = 0
        w2 = np.array([hb2[np.arange(j - 3, j + 3) % 36].sum() for j in range(36)]); j = int(w2.argmax())
        o['s2'] = w2[j]; d = abs(i - j) * 10; o['dh'] = min(d, 360 - d)
    col = C > .04
    for i, v in enumerate(np.bincount((hue[col] // 30).astype(int) % 12, minlength=12) / C.size): o[f'hue{i*30}'] = v
    o['warm'] = (col & (hue >= 20) & (hue < 110)).mean(); o['green'] = (col & (hue >= 110) & (hue < 170)).mean()
    o['blue'] = (col & (hue >= 200) & (hue < 290)).mean(); o['pink'] = (col & ((hue >= 300) | (hue < 20))).mean()
    Lf = L.astype(np.float32)
    g = np.hypot(cv2.Sobel(Lf, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(Lf, cv2.CV_32F, 0, 1, scale=.125))
    o['edge'] = float((g > .04).mean()); o['grad'] = float(g.mean())
    o['bytes'] = len(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 75])[1]) / (h * w)
    e = np.bincount(np.clip(L * 64, 0, 63).astype(int).ravel(), minlength=64) / L.size; e = e[e > 0]
    o['Lent'] = float(-(e * np.log2(e)).sum())
    th, tw = h // 16, w // 16
    tl = Lf[:th * 16, :tw * 16].reshape(th, 16, tw, 16).transpose(0, 2, 1, 3).reshape(th * tw, -1).std(1)
    o['empty'] = float((tl < .015).mean())
    s6 = cv2.GaussianBlur(cv2.resize(Lf, (64, 64), interpolation=cv2.INTER_AREA), (0, 0), 1.5)
    def cr(a, b2):
        a = a - a.mean(); b2 = b2 - b2.mean(); return float((a * b2).sum() / (np.sqrt((a * a).sum() * (b2 * b2).sum()) + 1e-3))
    o['symLR'] = cr(s6, s6[:, ::-1]); o['symUD'] = cr(s6, s6[::-1])
    o['balx'], o['baly'] = cen(np.abs(s6 - np.median(s6)))
    lapl = np.abs(cv2.Laplacian(Lf, cv2.CV_32F)); o['sharp'] = float(np.quantile(lapl, .95))
    o['Ltop'] = L[:h // 3].mean(); o['Lbot'] = L[-(h // 3):].mean(); o['Lleft'] = L[:, :w // 3].mean(); o['Lright'] = L[:, -(w // 3):].mean()
    m, u = maps(rgb)
    o['smax'] = float(m.max()); mk = m > .5; o['sarea'] = float(mk.mean())
    if mk.sum() > 100:
        o['sx'], o['sy'] = cen(m * mk)
        xs, ys = np.where(mk.any(0))[0], np.where(mk.any(1))[0]
        o['x0'], o['x1'], o['y0'], o['y1'] = xs[0] / 320, (xs[-1] + 1) / 320, ys[0] / 320, (ys[-1] + 1) / 320
        fg = cv2.resize(m, (w, h)) > .5
        if 50 < fg.sum() < fg.size - 50:
            o['dL'] = L[fg].mean() - L[~fg].mean(); o['dC'] = C[fg].mean() - C[~fg].mean()
            o['dE'] = float(np.linalg.norm(lab[fg].mean(0) - lab[~fg].mean(0)))
            o['focus'] = float(np.log((lapl[fg].mean() + 1e-4) / (lapl[~fg].mean() + 1e-4)))
            o['bgtex'] = float(g[~fg].mean())
        nc, _, st, _ = cv2.connectedComponentsWithStats(mk.astype(np.uint8)); o['nobj'] = int((st[1:, 4] > 512).sum())
    o['gx'], o['gy'] = cen(u); pk = np.unravel_index(u.argmax(), u.shape); o['px'], o['py'] = (pk[1] + .5) / 256, (pk[0] + .5) / 256
    pu = u / u.sum(); o['gent'] = float(-(pu * np.log2(pu + 1e-12)).sum())
    if face:
        fd = NET['face']; fd.setInputSize((w, h)); _, fs = fd.detect(im)
        o['nface'] = 0 if fs is None else len(fs)
        if fs is not None:
            f = fs[np.argmax(fs[:, 2] * fs[:, 3])]
            o['fx'], o['fy'] = (f[0] + f[2] / 2) / w, (f[1] + f[3] / 2) / h; o['fh'] = f[3] / h
            o['ex'], o['ey'] = (f[4] + f[6]) / 2 / w, (f[5] + f[7]) / 2 / h; o['turn'] = ((f[8] - (f[4] + f[6]) / 2) / max(1, abs(f[6] - f[4])))
    mm = np.stack([cv2.resize(m, (32, 32), interpolation=cv2.INTER_AREA), cv2.resize((u).astype(np.float32), (32, 32), interpolation=cv2.INTER_AREA)])
    return o, (mm * 255).round().astype(np.uint8)


def job(a):
    i, data, face = a
    try:
        buf = np.fromfile(data, np.uint8) if isinstance(data, str) else np.frombuffer(data, np.uint8)
        im = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        if im is None or min(im.shape[:2]) < 40: return None
        o, m = measure(im, face); o['id'] = i; return o, m
    except Exception as e:
        return ('ERR', i, repr(e)[:120])


def items(src, n=None, part=(0, 1)):
    if src.endswith('.parquet'):
        import pyarrow.parquet as pq
        k = 0
        for bt in pq.ParquetFile(src).iter_batches(64, columns=['image_id', 'image']):
            for r in bt.to_pylist():
                k += 1
                if n and k > n: return
                if (k - 1) % part[1] == part[0]: yield r['image_id'], r['image']['bytes']
    else:
        fs = []
        for d, _, f in os.walk(src, followlinks=True): fs += [os.path.join(d, x) for x in f if x.lower().endswith(('.jpg', '.jpeg', '.png'))]
        fs.sort(key=lambda f: hashlib.md5(os.path.relpath(f, src).encode()).hexdigest())
        for f in (fs[:n] if n else fs)[part[0]::part[1]]: yield os.path.relpath(f, src), f


def run(name, src, out, face=False, procs=2, n=None, part=(0, 1)):
    os.makedirs(out, exist_ok=True); fn = f'{out}/{name}.parquet'
    if os.path.exists(fn): return print(name, '있음')
    t = time.time(); rows, ms, bad = [], [], []
    with Pool(procs) as p:
        for r in p.imap(job, ((i, d, face) for i, d in items(src, n, part)), chunksize=4):
            if r is None: continue
            if r[0] == 'ERR': bad.append(r); continue
            rows.append(r[0]); ms.append(r[1])
    d = pd.DataFrame(rows); np.save(f'{out}/{name}.npy', np.array(ms)); d.astype({'id': str}).to_parquet(fn)
    print(name, len(d), '장', round(time.time() - t), '초, 못 읽음', len(bad), bad[:2], flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(x) for x in ('name', 'src', 'out')]
    p.add_argument('--models', default=os.environ.get('T9_MODELS')); p.add_argument('--face', action='store_true')
    p.add_argument('--n', type=int); p.add_argument('--procs', type=int, default=2); p.add_argument('--part', default='0/1')
    a = p.parse_args()
    if not a.models: p.error('--models나 환경 변수 T9_MODELS로 모형 폴더를 알려 주세요')
    os.environ['T9_MODELS'] = a.models
    run(a.name, a.src, a.out, a.face, a.procs, a.n, tuple(int(v) for v in a.part.split('/')))
