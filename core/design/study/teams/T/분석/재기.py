#!/usr/bin/env python3
"""실제 디자인 그림 한 장에서 구도, 비율, 색 조합, 도형 조합을 잰다. 항목의 뜻과 한계는 잴것.md.
  python3 재기.py 그림.jpg …                      화면에 json
  python3 재기.py --list 목록.jsonl --out 값.jsonl   목록의 files를 모두(목록과 같은 폴더에서 찾음). 이미 잰 그림은 건너뜀
필요한 것: pip install opencv-python-headless onnxruntime rapidocr-onnxruntime==1.2.3
주인공 모형: https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx 를 환경 변수 U2NETP 자리에. 없으면 주인공 값은 비운다.
못 잰 값은 null이다. 0으로 채우지 않는다."""
import argparse, json, os
from multiprocessing import Pool

os.environ.setdefault('OMP_NUM_THREADS', '1')
import cv2, numpy as np

cv2.setNumThreads(1)
VER = 2
SIDE = 900      # 긴 변을 이 크기로 맞춰 잰다. 그림마다 해상도가 달라도 값이 흔들리지 않게
AREA = 76800    # 색과 복잡도는 넓이를 이만큼으로 맞춰 잰다
MEAN, SD = np.array([.485, .456, .406], np.float32), np.array([.229, .224, .225], np.float32)
_net = {}


def oklab(rgb):
    a = rgb.astype(np.float64) / 255
    a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    m1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
    m2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])
    return np.cbrt(a @ m1.T) @ m2.T


def lum(c):
    a = np.asarray(c, float) / 255
    a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
    return float(a @ [.2126, .7152, .0722])


def r(v, n=3):
    return None if v is None or not np.isfinite(v) else round(float(v), n)


def fit(im, k):
    h, w = im.shape[:2]
    return cv2.resize(im, (max(16, round(w * k)), max(16, round(h * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)


def subject(bgr):
    """두드러진 물체 지도(모형의 어림). 320x320"""
    p = os.environ.get('U2NETP')
    if not p:
        return None
    if 'u' not in _net:
        import onnxruntime as ort
        s = ort.SessionOptions(); s.intra_op_num_threads = 1
        _net['u'] = ort.InferenceSession(p, s, providers=['CPUExecutionProvider'])
    x = cv2.resize(bgr[:, :, ::-1], (320, 320), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    n = _net['u']
    return np.clip(n.run(None, {n.get_inputs()[0].name: ((x - MEAN) / SD).transpose(2, 0, 1)[None]})[0][0, 0], 0, 1)


def text_boxes(bgr):
    """글자 줄마다 네 꼭짓점. 읽지는 않고 자리만 찾는다"""
    if 't' not in _net:
        from rapidocr_onnxruntime import RapidOCR
        from rapidocr_onnxruntime import utils as ru  # 일꾼마다 실 하나. 여럿이 한꺼번에 돌 때 서로 막지 않는다
        make = ru.SessionOptions

        def one():
            o = make(); o.intra_op_num_threads = 1; return o
        ru.SessionOptions = one
        _net['t'] = RapidOCR()
    b, _ = _net['t'].text_detector(bgr)
    return [np.array(x, float) for x in b] if b is not None and len(b) else []


def colors(im):
    o = {}
    lab = oklab(im[:, :, ::-1]); flat = lab.reshape(-1, 3).astype(np.float32)
    L, C = flat[:, 0], np.hypot(flat[:, 1], flat[:, 2])
    cv2.setRNGSeed(1)
    _, lb, cen = cv2.kmeans(flat, 12, None, (3, 40, .001), 2, cv2.KMEANS_PP_CENTERS)
    n = np.bincount(lb.ravel(), minlength=12) / len(flat)
    # 눈으로 가까운 색(0.07 안)은 하나로 합친다
    g = []
    for i in n.argsort()[::-1]:
        for q in g:
            if np.linalg.norm(q[0] - cen[i]) < .07:
                q[0] = (q[0] * q[1] + cen[i] * n[i]) / (q[1] + n[i]); q[1] += n[i]; q[2].append(i); break
        else:
            g.append([cen[i].astype(float), float(n[i]), [i]])
    g.sort(key=lambda q: -q[1])
    rgb, pal, idx = im[:, :, ::-1].reshape(-1, 3), [], []
    for c, a, ids in g:
        if a >= .01:
            hx = np.median(rgb[np.isin(lb.ravel(), ids)], axis=0).astype(int); idx.append(ids)
            ch = float(np.hypot(c[1], c[2]))
            pal.append({'hex': '#%02x%02x%02x' % tuple(hx), 'area': r(a), 'L': r(c[0]), 'C': r(ch), 'H': r(np.degrees(np.arctan2(c[2], c[1])) % 360, 0) if ch > .03 else None})
    o['palette'] = pal
    o['color_n'] = len(pal)
    o['color_1'], o['color_2'], o['color_3'] = [pal[i]['area'] if len(pal) > i else 0 for i in range(3)]
    o['L_mean'], o['L_sd'], o['C_mean'], o['C_p95'] = r(L.mean()), r(L.std()), r(C.mean()), r(np.quantile(C, .95))
    o['vivid'], o['gray'] = r((C > .1).mean()), r((C < .03).mean())
    o['dark'], o['light'] = r((L < .25).mean()), r((L > .95).mean())
    hue = np.degrees(np.arctan2(flat[:, 2], flat[:, 1])) % 360; col = C > .04
    o['warm'], o['cool'] = r((col & ((hue < 110) | (hue >= 330))).mean()), r((col & (hue >= 170) & (hue < 300)).mean())
    o['hue_gap'] = o['accent'] = o['accent_dC'] = o['accent_cluster'] = None
    hs = [p for p in pal if p['H'] is not None]
    if len(hs) > 1:  # 넓은 두 유채색의 색상각 차이. 같은 색상의 밝기만 다른 것은 0 가까이
        d = abs(hs[0]['H'] - hs[1]['H']); o['hue_gap'] = min(d, 360 - d)
    small = [p for p in pal if p['area'] <= .1]  # 강조색: 넓이 10% 아래에서 가장 진한 색
    if small:
        a = max(small, key=lambda p: p['C']); base = sum(p['C'] * p['area'] for p in pal) / sum(p['area'] for p in pal)
        if a['C'] - base > .05:
            o['accent'], o['accent_dC'] = a['area'], r(a['C'] - base)
            m = np.isin(lb.ravel(), idx[pal.index(a)]).reshape(im.shape[:2]).astype(np.uint8)  # 글자처럼 잘게 나뉜 것도 가까우면 한 덩어리로 본다
            st = cv2.connectedComponentsWithStats(cv2.dilate(m, np.ones((7, 7), np.uint8)) , connectivity=8)[1]
            n2 = np.bincount(st[m > 0]); o['accent_cluster'] = r(n2.max() / m.sum())
    return o, lab


def layout(lab):
    o = {}
    L = lab[..., 0].astype(np.float32); h, w = L.shape
    gx, gy = cv2.Sobel(L, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(L, cv2.CV_32F, 0, 1, scale=.125)
    e = np.hypot(gx, gy)
    o['edge'] = r((e > .04).mean())
    o['bytes'] = r(len(cv2.imencode('.jpg', np.clip(L * 255, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 75])[1]) / (h * w))
    t = L[:h // 16 * 16, :w // 16 * 16].reshape(h // 16, 16, w // 16, 16).std(axis=(1, 3))
    q = t < .015  # 무늬가 거의 없는 칸
    o['empty'] = r(q.mean())
    n, _, st, _ = cv2.connectedComponentsWithStats(q.astype(np.uint8), connectivity=4)
    o['empty_big'] = r(st[1:, 4].max() / q.size if n > 1 else 0)
    ys, xs = np.where(~q)
    o['m_left'], o['m_right'], o['m_top'], o['m_bottom'] = (None,) * 4
    if len(xs):
        o['m_left'], o['m_right'] = r(xs.min() / q.shape[1]), r(1 - (xs.max() + 1) / q.shape[1])
        o['m_top'], o['m_bottom'] = r(ys.min() / q.shape[0]), r(1 - (ys.max() + 1) / q.shape[0])
    s = cv2.GaussianBlur(cv2.resize(L, (64, 64), interpolation=cv2.INTER_AREA), (0, 0), 1.5)
    def cr(a, b):
        a, b = a - a.mean(), b - b.mean(); d = np.sqrt((a * a).sum() * (b * b).sum())
        return r((a * b).sum() / d) if d > 1e-2 else None
    o['sym_lr'], o['sym_ud'] = cr(s, s[:, ::-1]), cr(s, s[::-1])
    m = np.abs(s - np.median(s)); k = (np.arange(64) + .5) / 64
    o['weight_x'], o['weight_y'] = (r((m.sum(0) * k).sum() / m.sum()), r((m.sum(1) * k).sum() / m.sum())) if m.sum() > 1 else (None, None)
    return o


def shapes(im):
    """선의 방향과, 한 색으로 채워진 덩어리의 모양. 납작한 그림에 맞고 사진에서는 덩어리가 잘게 갈린다"""
    o = {}; h, w = im.shape[:2]; diag = np.hypot(h, w); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    ed = cv2.Canny(g, 60, 150); tot = int((ed > 0).sum())
    o['line_h'] = o['line_v'] = o['line_diag'] = o['line_other'] = None
    if tot > 500:
        s = cv2.createLineSegmentDetector().detect(g)[0]; s = np.zeros((0, 4)) if s is None else s.reshape(-1, 4)
        d = s[:, 2:] - s[:, :2]; ln = np.hypot(*d.T); a = np.degrees(np.arctan2(np.abs(d[:, 1]), np.abs(d[:, 0])))
        k = ln > diag * np.where((a < 5) | (a > 85), .025, .06); s, a = s[k], a[k]  # 비스듬한 선은 길어야 센다. 짧은 것은 곡선의 토막이다
        M = [np.zeros((h, w), np.uint8) for _ in range(3)]
        for (x1, y1, x2, y2), t in zip(s, a):
            cv2.line(M[0 if t < 5 else 1 if t > 85 else 2], (round(x1), round(y1)), (round(x2), round(y2)), 255, 4)
        E = ed > 0; H, V, D = [m > 0 for m in M]
        o['line_h'], o['line_v'] = r((E & H).sum() / tot), r((E & V & ~H).sum() / tot)
        o['line_diag'], o['line_other'] = r((E & D & ~H & ~V).sum() / tot), r((E & ~H & ~V & ~D).sum() / tot)
    sm = cv2.bilateralFilter(im, 7, 30, 5); q = cv2.cvtColor(sm, cv2.COLOR_BGR2Lab).astype(np.int32) // 12
    key = q[..., 0] * 10000 + q[..., 1] * 100 + q[..., 2]; _, key = np.unique(key, return_inverse=True); key = key.reshape(h, w)
    top = np.bincount(key.ravel()).argsort()[::-1][:24]; el, cover = [], 0
    for k in top:
        n, lb, st, _ = cv2.connectedComponentsWithStats((key == k).astype(np.uint8), connectivity=4)
        for i in np.where((st[:, 4] > h * w * .0015))[0]:
            if i == 0: continue
            x, y, ww, hh, a = st[i]; cover += a
            if ww * hh > .6 * h * w or min(ww, hh) < 8: continue
            c = max(cv2.findContours((lb[y:y + hh, x:x + ww] == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
            A = cv2.contourArea(c); P = cv2.arcLength(cv2.convexHull(c), True); hull = cv2.contourArea(cv2.convexHull(c))
            if hull < 1 or A / hull < .85: kind = '그 밖'
            else:
                ext = hull / max(1, (ww - 1) * (hh - 1)); round_ = 4 * np.pi * hull / P ** 2
                kind = '네모' if ext > .975 else '둥근 네모' if ext > .86 else '원' if round_ > .9 and .7 < ww / hh < 1.43 else '그 밖'
            el.append((x, y, ww, hh, kind))
    # 같은 물건의 테두리와 속이 따로 잡힌 것은 하나로 본다
    keep = []
    for b in sorted(el, key=lambda b: -b[2] * b[3]):
        if not any(abs(b[0] - c[0]) < 8 and abs(b[1] - c[1]) < 8 and abs(b[2] - c[2]) < 14 and abs(b[3] - c[3]) < 14 for c in keep): keep.append(b)
    o['flat'] = r(cover / (h * w)); o['el_n'] = len(keep)
    for k, name in (('el_rect', '네모'), ('el_round', '둥근 네모'), ('el_circle', '원'), ('el_free', '그 밖')):
        o[k] = r(sum(b[4] == name for b in keep) / len(keep)) if len(keep) >= 5 else None
    o['el_repeat'] = o['el_ratio'] = None
    if len(keep) >= 5:
        S = np.array([b[2:4] for b in keep], float)  # 가로세로가 모두 6% 안에서 같은 짝이 있는 덩어리의 몫
        same = (np.abs(np.log(S[:, None] / S[None])).max(2) < .06).sum(1) > 1
        o['el_repeat'] = r(same.mean()); a = np.sort(S.prod(1)); o['el_ratio'] = r(a[-1] / np.median(a), 1)
    return o


def text(im, boxes):
    o = {k: None for k in ('text_max', 'text_ratio', 'text_sizes', 'text_x', 'text_y', 'text_align', 'text_contrast', 'text_contrast_min', 'title_clutter', 'title_small')}
    h, w = im.shape[:2]; o['text_n'] = len(boxes); m = np.zeros((h, w), np.uint8)
    for b in boxes: cv2.fillPoly(m, [b.astype(np.int32)], 1)
    o['text_area'] = r(m.mean())
    if not boxes: return o, m
    H = np.array([min(np.linalg.norm(b[1] - b[0]), np.linalg.norm(b[2] - b[1])) for b in boxes]); W = np.array([np.linalg.norm(b[1] - b[0]) for b in boxes])
    i = int(H.argmax()); o['text_max'] = r(H[i] / h); o['text_ratio'] = r(H[i] / np.median(H), 2) if len(H) > 2 else None
    k, last = 0, 0
    for v in np.sort(H):  # 25% 넘게 커질 때마다 한 단계
        if v > last * 1.25: k, last = k + 1, v
    o['text_sizes'] = k; o['text_x'], o['text_y'] = r(boxes[i][:, 0].mean() / w), r(boxes[i][:, 1].mean() / h)
    b = boxes[i]; x0, y0 = np.maximum(b.min(0).astype(int), 0); x1, y1 = b.max(0).astype(int) + 1; p = im[y0:y1, x0:x1]
    g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY)
    if g.size > 400:
        t, bw = cv2.threshold(g, 0, 255, cv2.THRESH_OTSU); ed = np.concatenate([bw[0], bw[-1], bw[:, 0], bw[:, -1]])
        ink = (bw > 0) if (ed > 0).mean() < .5 else (bw == 0)  # 상자 가장자리에 많은 쪽을 바탕으로 본다
        bg = cv2.dilate(ink.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0
        if bg.sum() > 100: o['title_clutter'] = r(oklab(p[:, :, ::-1][bg])[:, 0].std())
    # 가로 160으로 줄인 뒤 다시 키워 글자를 찾는다. 가장 큰 글자 상자가 그대로 잡히는 몫
    k = np.zeros((h, w), np.uint8)
    for q in text_boxes(cv2.resize(fit(im, 160 / w), (w, h), interpolation=cv2.INTER_CUBIC)): cv2.fillPoly(k, [q.astype(np.int32)], 1)
    t = np.zeros((h, w), np.uint8); cv2.fillPoly(t, [b.astype(np.int32)], 1); o['title_small'] = r(k[t > 0].mean())
    if len(boxes) >= 4:
        x0, x1 = np.array([b[:, 0].min() for b in boxes]), np.array([b[:, 0].max() for b in boxes]); tol = w * .012
        n = {k: (np.abs(v[:, None] - v[None]) < tol).sum(1).max() / len(v) for k, v in (('왼쪽', x0), ('가운데', (x0 + x1) / 2), ('오른쪽', x1))}
        o['text_align'] = {k: r(v, 2) for k, v in n.items()}
    cs = []
    for b, a in zip(boxes, H * W):
        x0, y0 = np.maximum(b.min(0).astype(int), 0); x1, y1 = b.max(0).astype(int) + 1; p = im[y0:y1, x0:x1, ::-1].reshape(-1, 3)
        if len(p) < 60: continue
        g = p @ [.299, .587, .114]; t, _ = cv2.threshold(g.astype(np.uint8), 0, 255, cv2.THRESH_OTSU); u, v = p[g > t], p[g <= t]
        if min(len(u), len(v)) < 10: continue
        # 획의 흐린 테두리를 피해 양 끝의 가운데 값을 쓴다
        gu, gv = g[g > t], g[g <= t]; q = lum(np.median(u[gu >= np.median(gu)], 0)), lum(np.median(v[gv <= np.median(gv)], 0)); cs.append(((max(q) + .05) / (min(q) + .05), a))
    if cs:
        c, a = np.array(cs).T; j = c.argsort(); o['text_contrast'] = r(c[j][np.searchsorted(a[j].cumsum(), a.sum() / 2)], 1); o['text_contrast_min'] = r(np.quantile(c, .1), 1)
    return o, m


def main_subject(im, lab, tm):
    o = {k: None for k in ('subj_area', 'subj_x', 'subj_y', 'subj_third', 'subj_n', 'subj_dL', 'subj_dE', 'subj_clear')}; m = subject(im)
    if m is None or m.max() < .5: return o
    k = m > .5; o['subj_area'] = r(k.mean())
    if k.mean() < .002: return o
    ys, xs = np.where(k); x, y = (xs.mean() + .5) / 320, (ys.mean() + .5) / 320
    o['subj_x'], o['subj_y'] = r(x), r(y); o['subj_third'] = r(min(np.hypot(x - a, y - b) for a in (1 / 3, 2 / 3) for b in (1 / 3, 2 / 3)))
    st = cv2.connectedComponentsWithStats(k.astype(np.uint8))[2]; o['subj_n'] = int((st[1:, 4] > 512).sum())
    f = cv2.resize(m, lab.shape[1::-1]) > .5
    if 50 < f.sum() < f.size - 50:
        a, b = lab[f].mean(0), lab[~f].mean(0); o['subj_dL'], o['subj_dE'] = r(a[0] - b[0]), r(np.linalg.norm(a - b))
        d = max(3, round(min(f.shape) * .03)); F = f.astype(np.uint8); K = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1,) * 2)
        ring = (cv2.dilate(F, K(d + 2)) > 0) & (cv2.dilate(F, K(2)) == 0); L = lab[..., 0].astype(np.float32)
        e = np.hypot(cv2.Sobel(L, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(L, cv2.CV_32F, 0, 1, scale=.125)) > .04
        if ring.sum() > 50: o['subj_clear'] = r(1 - e[ring].mean())  # 둘레 띠에서 테두리가 없는 몫. 1이면 비어 있음
    return o


def measure(path):
    im = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    if im is None or min(im.shape[:2]) < 100: return None
    h, w = im.shape[:2]; o = {'w': w, 'h': h, 'aspect': r(w / h)}; big = fit(im, SIDE / max(h, w)); small = fit(im, (AREA / (h * w)) ** .5)
    c, lab = colors(small); t, tm = text(big, text_boxes(big))
    o |= layout(lab) | main_subject(im, lab, tm) | t | shapes(big) | c
    return o


def job(j):
    try: v = measure(j[2]) if os.path.exists(j[2]) else None
    except Exception as e: v = {'error': repr(e)[:120]}
    return {'id': j[0], 'file': j[1], 'ver': VER} | (v or {'error': '못 읽음'})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('img', nargs='*'); p.add_argument('--list'); p.add_argument('--out'); p.add_argument('--procs', type=int, default=os.cpu_count()); a = p.parse_args()
    for f in a.img: print(json.dumps({'file': os.path.basename(f), 'ver': VER} | (measure(f) or {'error': '못 읽음'}), ensure_ascii=False))
    if a.list:
        if not a.out: p.error('--out이 있어야 합니다')
        done = {(q['file'], q['ver']) for q in map(json.loads, open(a.out, encoding='utf-8'))} if os.path.exists(a.out) else set()
        with open(a.out, 'a', encoding='utf-8') as out:
            rows = map(json.loads, filter(str.strip, open(a.list, encoding='utf-8')))
            jobs = [(row['id'], f, os.path.join(os.path.dirname(a.list), f)) for row in rows for f in row.get('files', []) if (f, VER) not in done]
            with Pool(a.procs) as pool:
                for v in pool.imap(job, jobs, chunksize=4): print(json.dumps(v, ensure_ascii=False), file=out, flush=True)


if __name__ == '__main__':
    main()
