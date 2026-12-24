#!/usr/bin/env python3
"""재기.py가 재지 않는 요소를 더 잰다: 자세한 곳이 모이는 정도, 멀리서 본 명암, 색상 갈래, 진한 색이 놓인 곳, 획 굵기, 줄 사이, 글자와 주인공의 겹침, 결.
  U2NETP=… python3 더재기.py --list 목록.jsonl --out 더값.jsonl [--first]      쓰는 법과 이어 재기는 재기.py와 같다"""
import argparse, importlib.util, json, os
from multiprocessing import Pool

os.environ.setdefault('OMP_NUM_THREADS', '1')
import cv2, numpy as np

_p = os.path.dirname(os.path.abspath(__file__)); _s = importlib.util.spec_from_file_location('jae', os.path.join(_p, '재기.py')); J = importlib.util.module_from_spec(_s); _s.loader.exec_module(J)
cv2.setNumThreads(1); r = J.r


def weight(p):
    """글자 상자 하나의 획 굵기(글자 높이에 대한 비)"""
    g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY)
    if g.shape[0] < 14 or g.shape[1] < 14: return None
    k = 64 / g.shape[0]; g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC) if g.shape[1] * k < 4000 else g
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_OTSU); ed = np.concatenate([b[0], b[-1], b[:, 0], b[:, -1]]); ink = ((b > 0) if (ed > 0).mean() < .5 else (b == 0)).astype(np.uint8)
    d = cv2.distanceTransform(ink, cv2.DIST_L2, 3); top = d >= cv2.dilate(d, np.ones((3, 3))) - 1e-6; v = d[top & (ink > 0) & (d > 1)]
    ys = np.where(ink.any(1))[0]
    return 2 * float(np.median(v)) / (ys[-1] - ys[0] + 1) if len(v) > 5 else None


def more(path):
    im = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    if im is None or min(im.shape[:2]) < 100: return None
    big = J.fit(im, 960 / max(im.shape[:2])); h, w = big.shape[:2]; s = J.fit(big, .5); H, W = s.shape[:2]; o = {}
    lab = np.asarray(J.oklab(s[:, :, ::-1]), np.float32).reshape(H, W, 3); L = lab[..., 0]; C = np.hypot(lab[..., 1], lab[..., 2]); hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
    e = np.hypot(cv2.Sobel(L, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(L, cv2.CV_32F, 0, 1, scale=.125)); E = (e > .04).astype(np.float32)
    q = np.sort(cv2.resize(E, (16, 16), interpolation=cv2.INTER_AREA).ravel())[::-1]; o['focus'] = r(q[:26].sum() / q.sum()) if q.sum() > 0 else None  # 가장 자세한 10%의 칸에 테두리가 모인 몫
    o['squint'] = r(cv2.GaussianBlur(L, (0, 0), max(H, W) / 24).std())  # 눈을 가늘게 뜨고 봐도 남는 명암
    lo = e < .012; g = np.abs(cv2.Laplacian(L, cv2.CV_32F)); o['grain'] = r(float(np.median(g[lo])) * 100, 3) if lo.sum() > 500 else None; o['soft'] = r(((e > .003) & (e < .02)).mean())  # 결, 부드럽게 바뀌는 자리
    pal = J.colors(J.fit(im, (J.AREA / (im.shape[0] * im.shape[1])) ** .5))[0]['palette']
    if pal: o['bg_L'], o['bg_C'] = pal[0]['L'], pal[0]['C']
    if len(pal) > 1: o['top2_dL'] = r(abs(pal[0]['L'] - pal[1]['L'])); o['top2_ratio'] = r(pal[0]['area'] / pal[1]['area'], 2)
    k = C > .05; hist = np.histogram(hue[k], bins=12, range=(0, 360))[0] / C.size; big_h = hist >= .03; o['hue_n'] = int(big_h.sum()); a = np.where(big_h)[0] * 30  # 3% 넘는 색상 갈래(30도 한 칸)
    o['hue_far'] = int(max(min(abs(x - y), 360 - abs(x - y)) for x in a for y in a)) if len(a) else 0
    m = J.subject(big); S = cv2.resize(m, (W, H)) > .5 if m is not None and m.max() >= .5 else np.zeros((H, W), bool)
    bx = J.text_boxes(big); T = np.zeros((H, W), np.uint8)
    for b in bx: cv2.fillPoly(T, [(b / 2).round().astype(np.int32)], 1)
    T = T > 0; hot = C > .1; on = S | T
    if hot.mean() > .002 and .01 < on.mean() < .99: o['vivid_on'] = r(np.log2((hot[on].mean() + 1e-3) / (hot[~on].mean() + 1e-3)), 2)  # 진한 색이 주인공과 글자에 몰린 정도(0이면 고름)
    if S.any(): o['subj_L_sd'] = r(L[S].std()); o['subj_C'] = r(C[S].mean() - C[~S].mean()) if (~S).any() else None
    if not bx: return o
    D = lambda b: (np.linalg.norm(b[1] - b[0]), np.linalg.norm(b[2] - b[1])); X = [(b[:, 0].min(), b[:, 1].min(), b[:, 0].max(), b[:, 1].max()) for b in bx]; hs = np.array([min(D(b)) for b in bx]); i = int(hs.argmax()); x0, y0, x1, y1 = np.maximum(np.array(X[i]).astype(int), 0)
    o['title_w'] = r((x1 - x0) / w); o['title_tall'] = int((y1 - y0) > 1.8 * (x1 - x0)); o['title_tilt'] = r(min(abs(np.degrees(np.arctan2(*(bx[i][1] - bx[i][0])[::-1]))), 45), 1)
    t = np.zeros((H, W), np.uint8); cv2.fillPoly(t, [(bx[i] / 2).round().astype(np.int32)], 1)
    if S.any() and t.any(): o['title_on_subj'] = r(S[t > 0].mean()); ys, xs = np.where(S); o['title_gap'] = r(np.hypot((x0 + x1) / 2 / w - xs.mean() / W, (y0 + y1) / 2 / h - ys.mean() / H))
    P = big[y0:y1, x0:x1]; P = np.rot90(P) if o['title_tall'] else P; v = weight(P.copy()); o['title_weight'] = r(v) if v else None
    ws = [weight(big[max(0, int(b[1])):int(b[3]) + 1, max(0, int(b[0])):int(b[2]) + 1]) for b, z in zip(X, hs) if z >= 14]; ws = [z for z in ws if z]; o['weight_range'] = r(max(ws) / min(ws), 2) if len(ws) > 2 else None
    gap = [(X[b][1] - X[a][1]) / hs[a] for a in range(len(X)) for b in range(len(X)) if a != b and .8 < hs[b] / hs[a] < 1.25 and min(X[a][2], X[b][2]) - max(X[a][0], X[b][0]) > .5 * min(X[a][2] - X[a][0], X[b][2] - X[b][0]) and .7 * hs[a] < X[b][1] - X[a][1] < 2.6 * hs[a]]
    o['line_gap'] = r(np.median(gap), 2) if gap else None  # 줄 윗선 사이 / 글자 상자 높이
    return o


def job(j):
    try: v = more(j[1])
    except Exception as e: v = {'error': repr(e)[:120]}
    return {'id': j[0], 'file': j[2]} | (v or {'error': '못 읽음'})


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('--list', required=True); p.add_argument('--out', required=True); p.add_argument('--first', action='store_true'); p.add_argument('--procs', type=int, default=os.cpu_count()); a = p.parse_args()
    done = {json.loads(x)['file'] for x in open(a.out, encoding='utf-8')} if os.path.exists(a.out) else set(); d = os.path.dirname(a.list)
    jobs = [(q['id'], os.path.join(d, f), f) for q in map(json.loads, filter(str.strip, open(a.list, encoding='utf-8'))) for f in (q['files'][:1] if a.first else q['files']) if f not in done]
    with open(a.out, 'a', encoding='utf-8') as out, Pool(a.procs) as pool:
        for v in pool.imap(job, jobs, chunksize=4): print(json.dumps(v, ensure_ascii=False), file=out, flush=True)
