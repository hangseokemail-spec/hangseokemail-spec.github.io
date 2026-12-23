#!/usr/bin/env python3
"""그림에서 큰 덩이의 도형과, 여러 장에서 같은 자리에 되풀이되는 덩이를 화소로 잰다. frame_measure.py(색)의 짝.
  frame_shapes.py a.jpg b.jpg … [--crop x,y,w,h] [--min 1.5] [--w 480] [--test]
나오는 것  장마다: 꼴(네모|둥근 네모|원|타원|다각형|자유꼴), 상자 %[왼쪽, 위, 폭, 높이], 넓이 %, 색, 둥글기(짧은 변의 %와 화면 폭의 %),
           잘림(닿은 변. 원은 화면 밖까지 이어 본 중심과 지름), 맞음(그 꼴로 다시 그려 겹친 비율). '사진'은 고른 색이 아닌 덩이.
           끝에 되풀이: 60% 넘는 장에서 꼴이 같고 상자가 85% 넘게 겹치는 덩이
못 재는 것 ① 색이 같은 두 덩이가 붙으면 하나로 센다 ② 바탕과 색 차이가 24가 안 되는 덩이, 1.5%보다 작은 덩이, 가는 선(폭 0.6% 아래)
           ③ 기울여 찍은 물건 사진 안의 도형(먼저 펴거나 --crop으로 평평한 데만) ④ 사진의 가장자리가 바탕색과 비슷하면 상자가 줄어든다
           ⑤ 글자가 도형의 가장자리에 걸치면 자유꼴이 된다(속에 든 글자는 메운다) ⑥ 그라데이션은 사진으로 센다 ⑦ 뜻(묶기, 가리키기)은 눈으로 적는다
           ⑧ 둥글기는 화소 두셋만큼 흔들린다. 1%가 안 되면 0으로 적는다 ⑨ 뾰족한 끝은 1%쯤 짧게 잰다 ⑩ 많이 잘려 호가 짧게 남은 원은 자유꼴이나 다각형으로 나올 수 있다
"""
import argparse, json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.spatial import ConvexHull

iou = lambda a, b: (a & b).sum() / max(1, (a | b).sum())


def draw(shape, fn):
    im = Image.new('1', (shape[1], shape[0])); fn(ImageDraw.Draw(im)); return np.asarray(im)


def simple(p, tol):  # 껍질 꼭짓점을 더글러스-포이커로 줄인다
    def dp(q):
        if len(q) < 3: return q
        a, b = q[0], q[-1]; d = b - a; n = np.hypot(*d) or 1
        e = np.abs(d[0] * (q[:, 1] - a[1]) - d[1] * (q[:, 0] - a[0])) / n; i = e.argmax()
        return np.vstack([dp(q[:i + 1])[:-1], dp(q[i:])]) if e[i] > tol else np.array([a, b])
    k = np.hypot(*(p - p[0]).T).argmax()
    return np.vstack([dp(p[:k + 1])[:-1], dp(np.vstack([p[k:], p[:1]]))[:-1]])


def fit(m, W, H):
    """덩이 m(전체 화면 크기의 참거짓)을 네모, 둥근 네모, 원·타원, 다각형으로 다시 그려 가장 잘 맞는 것을 고른다"""
    ys, xs = np.where(m); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max(); w, h = x1 - x0 + 1, y1 - y0 + 1
    cut = [n for n, t in (('왼쪽', x0 <= 1), ('위', y0 <= 1), ('오른쪽', x1 >= W - 2), ('아래', y1 >= H - 2)) if t]
    out = {'상자': [round(float(v), 1) for v in (x0 / W * 100, y0 / H * 100, w / W * 100, h / H * 100)], '넓이': round(float(m.mean() * 100), 1), '잘림': cut}
    area = m.sum(); c = []
    r = max(0, (1 - area / (w * h)) * w * h / .8584) ** .5
    rect = draw(m.shape, lambda d: d.rectangle([x0, y0, x1, y1], fill=1)); c.append((iou(m, rect) + .004, '네모', {}))
    if 2 < r < min(w, h) * .5 and not cut:
        rr = draw(m.shape, lambda d: d.rounded_rectangle([x0, y0, x1, y1], r, fill=1))
        c.append((iou(m, rr), '둥근 네모', {'둥글기': f'짧은 변의 {r / min(w, h) * 100:.0f}%, 화면 폭의 {r / W * 100:.1f}%'}))
    if not cut:
        e = draw(m.shape, lambda d: d.ellipse([x0, y0, x1, y1], fill=1))
        c.append((iou(m, e) + .002, '원' if abs(w / h - 1) < .04 else '타원', {}))
    else:  # 화면 변에 닿지 않은 가장자리 점만으로 원을 맞춘다
        b = m & ~nd.binary_erosion(m); by, bx = np.where(b); k = (bx > 2) & (bx < W - 3) & (by > 2) & (by < H - 3); bx, by = bx[k].astype(float), by[k].astype(float)
        if len(bx) > 20:
            s = np.linalg.lstsq(np.c_[bx, by, np.ones(len(bx))], bx ** 2 + by ** 2, rcond=None)[0]; cx, cy = s[0] / 2, s[1] / 2; q = max(0, s[2] + cx * cx + cy * cy) ** .5
            if q < 2 * W:
                e = draw(m.shape, lambda d: d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=1))
                c.append((iou(m, e), '원', {'중심': [round(float(cx / W * 100), 1), round(float(cy / H * 100), 1)], '지름(폭의 %)': round(float(2 * q / W * 100), 1)}))
    p = np.c_[xs, ys].astype(float); p = simple(p[ConvexHull(p).vertices], max(1.5, W * .006))
    poly = draw(m.shape, lambda d: d.polygon([tuple(v) for v in p], fill=1))
    if len(p) <= 8: c.append((iou(m, poly) - .006, '다각형', {'꼭짓점': [[round(x / W * 100), round(y / H * 100)] for x, y in p]}))
    s, kind, more = max(c, key=lambda t: t[0])
    if s < .95:
        kind, more = '자유꼴', {'껍질 채움': round(float(min(1, area / max(1, poly.sum()))), 2)}
        if not cut: more['원과 겹침'] = round(float(iou(m, e)), 2)  # 잎이나 톱니가 있는 도장은 .9 위
    return {'꼴': kind, **out, **more, '맞음': round(float(min(1, s)), 3)}


def one(im, W, least):
    im = im.convert('RGB'); im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS); H = im.height
    a = nd.median_filter(np.asarray(im).astype(int), size=(3, 3, 1)); px = a.reshape(-1, 3)
    u, n = np.unique(px // 12, axis=0, return_counts=True); seeds = []
    for i in n.argsort()[::-1][:400]:
        c = u[i] * 12 + 6
        if n[i] / len(px) > .004 and all(np.linalg.norm(c - s) > 24 for s in seeds): seeds.append(c)
    S = np.array(seeds or [[0, 0, 0]]); d = np.stack([np.linalg.norm(a - s, axis=2) for s in S]); lab = d.argmin(0); lab[d.min(0) > 26] = -1
    g = a.mean(2); rough = nd.uniform_filter(g * g, 5) - nd.uniform_filter(g, 5) ** 2 > 2  # 칠한 면은 고르고 사진은 고르지 않다
    flat = np.zeros(lab.shape, bool); out = []
    masks = [(k, lab == k) for k in range(len(S))]
    for k, m0 in masks:
        L, n = nd.label(nd.binary_opening(m0, iterations=1))
        for i in np.flatnonzero(np.bincount(L.ravel(), minlength=n + 1)[1:] > .002 * W * H) + 1:
            m = nd.binary_dilation(L == i) & m0
            core = nd.binary_erosion(m, iterations=4)
            if core.sum() > .001 * W * H and rough[core].mean() > .2: continue  # 사진 조각
            if m.mean() * 100 >= least * .5: flat |= m
            sides = [m[:, :2].mean(), m[:, -2:].mean(), m[:2].mean(), m[-2:].mean()]
            if sum(v > .5 for v in sides) >= 3 and m.mean() > .12:
                out.append({'꼴': '바탕', '넓이': round(float(m.mean() * 100), 1), '색': '#%02x%02x%02x' % tuple(np.median(a[m], axis=0).astype(int))}); continue
            f = nd.binary_fill_holes(m)
            if f.mean() * 100 < least: continue
            out.append({**fit(f, W, H), '색': '#%02x%02x%02x' % tuple(np.median(a[m], axis=0).astype(int))})
    L, n = nd.label(nd.binary_opening(nd.binary_closing(~flat, iterations=3), iterations=4))
    for i in range(1, n + 1):
        m = nd.binary_fill_holes(L == i)
        if m.mean() * 100 >= least * 2: out.append({**fit(m, W, H), '색': '사진'})
    return sorted(out, key=lambda t: -t['넓이'])


def boxes(a, b):
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    return x * y / (a[2] * a[3] + b[2] * b[3] - x * y)


def keep(pages):
    out = []
    for i, p in enumerate(pages):
        for s in p:
            if '상자' not in s or any(t['꼴'] == s['꼴'] and boxes(t['상자'], s['상자']) > .85 for t in out): continue
            n = sum(any('상자' in t and t['꼴'] == s['꼴'] and boxes(t['상자'], s['상자']) > .85 for t in q) for q in pages)
            if n >= max(2, .6 * len(pages)): out.append({'꼴': s['꼴'], '상자': s['상자'], '장': f'{n}/{len(pages)}'})
    return out


def test():
    im = Image.new('RGB', (1600, 900), '#f4f0e6'); d = ImageDraw.Draw(im)
    d.rectangle([80, 90, 559, 359], fill='#1b3a8a'); d.ellipse([700, 90, 999, 389], fill='#e2402a'); d.rounded_rectangle([1100, 90, 1499, 289], 40, fill='#1f7a3d')
    d.ellipse([-200, 500, 300, 1000], fill='#f2b21b'); d.polygon([(600, 850), (1000, 850), (800, 480)], fill='#7a2a8c'); d.text((120, 200), 'text' * 5, fill='white', font_size=40)
    im.paste(Image.fromarray(np.random.default_rng(1).integers(0, 255, (300, 400, 3), 'uint8')).resize((400, 300), Image.BICUBIC), (1120, 520))
    want = {'#1b3a8a': ('네모', [5, 10, 30, 30]), '#e2402a': ('원', [43.8, 10, 18.8, 33.3]), '#1f7a3d': ('둥근 네모', [68.8, 10, 25, 22.2]),
            '#f2b21b': ('원', [0, 55.6, 18.8, 44.4]), '#7a2a8c': ('다각형', [37.5, 53.3, 25, 41.1]), '사진': ('네모', [70, 57.8, 25, 33.3])}
    got = one(im, 480, 1.5); ok = 0
    for h, (k, b) in want.items():
        g = min((t for t in got if '상자' in t), key=lambda t: np.abs(np.subtract(t['상자'], b)).sum()); e = float(np.abs(np.subtract(g['상자'], b)).max()); y = g['꼴'] == k and e < 1; ok += y
        print('맞음' if y else '틀림', h, k, '->', g['꼴'], g['상자'], '상자 어긋남 %.1f' % e, {q: g[q] for q in ('둥글기', '중심', '지름(폭의 %)', '꼭짓점', '잘림') if g.get(q)})
    print(f'{ok}/{len(want)}'); return ok == len(want)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('img', nargs='*'); p.add_argument('--crop', type=lambda s: [float(v) for v in s.split(',')]); p.add_argument('--min', type=float, default=1.5)
    p.add_argument('--w', type=int, default=480); p.add_argument('--test', action='store_true'); o = p.parse_args()
    if o.test: sys.exit(not test())
    pages = []
    for f in o.img:
        im = Image.open(f)
        if o.crop: x, y, w, h = o.crop; im = im.crop((int(im.width * x / 100), int(im.height * y / 100), int(im.width * (x + w) / 100), int(im.height * (y + h) / 100)))
        pages.append(one(im, o.w, o.min)); print('##', f)
        for s in pages[-1]: print(' ', json.dumps(s, ensure_ascii=False))
    print('## 되풀이'); [print(' ', json.dumps(k, ensure_ascii=False)) for k in keep(pages)]
