#!/usr/bin/env python3
"""t9 (c) 사람이 고른 자르기: 같은 그림 안에서 주인공 자리, 여백, 남긴 넓이, 가로세로비를 견준다.
CPC와 GAICD는 틀마다 점수, XP는 후보 틀 가운데 미술 전공 대학원생이 고른 것(1)과 아닌 것(0),
CUHK는 사진가 셋이 그린 틀(크기가 같은 아무 틀과 견줌).
t9-crop.py <잰 값 폴더> <meta 폴더> <raw 폴더> <나갈 json>"""
import sys, os, json, glob, numpy as np, pandas as pd, importlib.util
sp = importlib.util.spec_from_file_location('c', os.path.join(os.path.dirname(os.path.abspath(__file__)), 't9-common.py')); c = importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
FD, META, RAW, OUT = sys.argv[1:]; o = {}; rng = np.random.default_rng(1)
def load(ds):
    fs = sorted(glob.glob(f'{FD}/{ds}-*.parquet')); d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True); m = np.concatenate([np.load(f[:-8] + '.npy') for f in fs]); assert len(d) == len(m)
    d['m'] = list(m); return d[(d.frame < .001) & (d.smax > .5) & (d.nobj >= 1) & (d.sarea > .01) & (d.sarea < .6)].reset_index(drop=True)
def boxes_cpc(i):
    s = json.load(open(f'{RAW}/cpc/CPCDataset/CollectedAnnotationsRaw/{i}.txt')); s = json.loads(s) if isinstance(s, str) else s; return np.array(s['bboxes'], float), np.array(s['scores'], float).mean(0)
def boxes_gaic(i):
    a = np.loadtxt(f'{META}/gaic/GAIC/annotations/{os.path.splitext(os.path.basename(i))[0]}.txt'); a = a[a[:, 4] > -1.5]; return a[:, [1, 0, 3, 2]], a[:, 4]  # 파일은 y1 x1 y2 x2
def boxes_xp(i):
    a = np.loadtxt(f'{RAW}/xp/XPDataset/annotations_strict/{i}.txt', delimiter=',', ndmin=2); return a[:, :4], a[:, 4]
def row(r, b):
    """틀 안에서 본 주인공: 네모 가운데와 무게중심, 네 여백, 온전히 들었나."""
    b = b / [r.w, r.h, r.w, r.h]; w, h = b[2] - b[0], b[3] - b[1]; X = lambda v: (v - b[0]) / w; Y = lambda v: (v - b[1]) / h
    return dict(x=X(r.sx), y=Y(r.sy), l=X(r.x0), r=1 - X(r.x1), t=Y(r.y0), b=1 - Y(r.y1), keep=w * h, asp=w * r.w / (h * r.h), area=r.sarea / (w * h), bw=(r.x1 - r.x0) / w, bh=(r.y1 - r.y0) / h)
for ds, fn in (('cpc', boxes_cpc), ('gaic', boxes_gaic), ('xp', boxes_xp)):
    if not glob.glob(f'{FD}/{ds}-*.parquet'): continue
    d = load(ds); R = []
    for r in d.itertuples():
        try: B, S = fn(r.id)
        except FileNotFoundError: continue
        R += [dict(row(r, b), id=r.id, s=s, x_full=None) for b, s in zip(B, S)]
    q = pd.DataFrame(R).drop(columns='x_full'); q['z'] = q.s - q.groupby('id').s.transform('mean'); q['z'] /= q.z.std(); q['h'] = c.half(q.id); q['full'] = (q[['l', 'r', 't', 'b']].min(axis=1) > -.01)
    e = {'그림': int(q.id.nunique()), '틀': len(q), '주인공이 온전히 든 틀의 평균과 아닌 틀(표준편차 단위)': [round(q[q.full].z.mean(), 3), round(q[~q.full].z.mean(), 3)]}
    f = q[q.full].copy(); f = f[f.groupby('id').z.transform('size') >= 4]; dm = lambda v: v - v.groupby(f.id).transform('mean')
    f['zz'] = dm(f.z); f['zz'] /= f.zz.std(); e['온전히 든 틀'] = len(f); e['그 그림'] = int(f.id.nunique())
    for k in ('keep', 'asp'): f['L' + k] = np.log(f[k])
    f['wide'] = f.Lasp.abs(); f['side'] = f[['l', 'r', 't', 'b']].min(axis=1); f['off'] = np.hypot(f.x - .5, f.y - .5)
    ctrl = [dm(f.Lkeep).to_numpy(), dm(f.Lkeep ** 2).to_numpy(), dm(f.Lasp).to_numpy(), dm(f.Lasp ** 2).to_numpy()]; zr = c.z(c.resid(f.zz.to_numpy(), ctrl)); H = f.h.to_numpy()
    ids = f.id.astype('category').cat.codes.to_numpy(); nI = ids.max() + 1
    def boot(x, y):  # 그림을 묶음으로 다시 뽑아 상관의 구간
        k = np.isfinite(x) & np.isfinite(y); x, y = x[k] - x[k].mean(), y[k] - y[k].mean(); S = np.array([np.bincount(ids[k], v, nI) for v in (x * y, x * x, y * y)]); b = []
        for _ in range(400): w = np.bincount(rng.integers(0, nI, nI), minlength=nI); a = S @ w; b.append(a[0] / np.sqrt(a[1] * a[2]))
        a = S.sum(1); return [round(float(v), 3) for v in (a[0] / np.sqrt(a[1] * a[2]), *np.quantile(b, [.025, .975]))]
    def both(x, y): x = np.asarray(x, float); return {'모두': boot(x, y), 'A': boot(np.where(H == 0, x, np.nan), y), 'B': boot(np.where(H == 1, x, np.nan), y)}
    e['남긴 넓이(로그)와 점수'] = both(dm(f.Lkeep), f.zz.to_numpy())
    e['점까지 가까움과 점수(넓이와 가로세로비 맞춤)'] = {nm: both(c.resid(dm(pd.Series(-c.dist(f.x, f.y, nm), index=f.index)).to_numpy(), ctrl), zr) for nm in c.PTS}
    e['점에서 반지름 0.05 안'] = {nm: c.disc(f.x.to_numpy(), f.y.to_numpy(), zr, nm) for nm in c.PTS}; e['대각선 곡선'] = c.diag(f.x.to_numpy(), f.y.to_numpy(), zr)
    e['가로로 치우친 정도와 점수'] = both(c.resid(dm((f.x - .5).abs()).to_numpy(), ctrl), zr); e['세로로 치우친 정도와 점수'] = both(c.resid(dm((f.y - .5).abs()).to_numpy(), ctrl), zr)
    e['세로 자리별(가로는 가운데 0.4~0.6)'] = [[round(a, 2), round(float(zr[k].mean()), 3), round(float(1.96 * zr[k].std() / k.sum() ** .5), 3), int(k.sum())] for a in np.arange(.3, .81, .05) for k in [(f.x.between(.4, .6) & f.y.between(a - .025, a + .025)).to_numpy()] if k.sum() > 40]
    e['가장 좁은 여백별(맞춘 점수)'] = [[f'{g.side.min():.2f}~{g.side.max():.2f}', round(float(g.zr.mean()), 3), round(float(1.96 * g.zr.std() / len(g) ** .5), 3), len(g)] for _, g in f.assign(zr=zr).groupby(pd.cut(f.side, [-.02, .01, .03, .06, .1, .15, .2, .3, .5]), observed=True)]
    # 같은 그림 안에서만 견준 자리: 칸 표시와 맞출 값을 모두 그림 평균에서 뺀 다음 함께 넣는다(원 안 평균은 그림 사이 차이가 섞일 수 있음)
    sd_ = [dm(np.minimum(f.side, v)).to_numpy() for v in (.03, .08, .15, .25, .5)]
    def inner(D):  # D: 칸 표시 여러 줄. 그림 묶음으로 다시 뽑은 구간
        X = np.column_stack([dm(pd.Series(v.astype(float), index=f.index)).to_numpy() for v in D] + ctrl + sd_); Y = f.zz.to_numpy(); g = np.argsort(ids, kind='stable'); cut = np.flatnonzero(np.diff(ids[g])) + 1
        XX = np.array([X[k].T @ X[k] for k in np.split(g, cut)]); XY = np.array([X[k].T @ Y[k] for k in np.split(g, cut)]); sol = lambda w: np.linalg.pinv(np.tensordot(w, XX, 1)) @ (w @ XY); hh = np.array([H[k[0]] for k in np.split(g, cut)])
        b = np.array([sol(np.bincount(rng.integers(0, nI, nI), minlength=nI).astype(float)) for _ in range(200)]); m = sol(np.ones(nI)); q_ = np.quantile(b, [.025, .975], axis=0)
        return [[round(float(v), 3) for v in (m[i], q_[0][i], q_[1][i], sol((hh == 0).astype(float))[i], sol((hh == 1).astype(float))[i])] for i in range(len(D))]
    ed = [(.05, .1), (.1, .14), (.14, .19), (.19, .25), (.25, .5)]
    lab = [f'{a}~{b}' for a, b in ed]; v = (f.x - .5).abs(); gx_ = dict(zip(lab, inner([((v >= a) & (v < b)).to_numpy() for a, b in ed])))
    U = [((f.y <= .5 - a) & (f.y > .5 - b)).to_numpy() for a, b in ed] + [((f.y >= .5 + a) & (f.y < .5 + b)).to_numpy() for a, b in ed]; t = inner(U); e['같은 그림 안: 가운데 0.05 안과 견준 치우침(값, 구간, A, B)'] = {'가로': gx_, '세로 위쪽': dict(zip(lab, t[:5])), '세로 아래쪽': dict(zip(lab, t[5:]))}
    e['같은 그림 안: 그 점 0.05 안에 든 이득(값, 구간, A, B)'] = {nm: inner([c.dist(f.x, f.y, nm) < .05])[0] for nm in c.PTS}
    od = f.id.map(d.set_index('id').eval('((sx-.5)**2+(sy-.5)**2)**.5')).to_numpy(); DX = {nm: c.resid(dm(pd.Series(-c.dist(f.x, f.y, nm), index=f.index)).to_numpy(), ctrl + sd_) for nm in ('가운데', '삼분할점', '황금비점', '이름 없는 점 0.42')}; zs = c.z(c.resid(f.zz.to_numpy(), ctrl + sd_))
    e['원본에서 주인공이 있던 자리별, 가까움과 점수(여백까지 맞춤)'] = {lab: {'그림': int(f.id[k].nunique()), **{nm: boot(np.where(k, v, np.nan), zs) for nm, v in DX.items()}} for lab, k in (('모두', od >= 0), ('가운데 가까이(0.1 안)', od < .1), ('0.1~0.2', (od >= .1) & (od < .2)), ('0.2 밖', od >= .2)) if f.id[k].nunique() > 30}
    # 주인공이 틀에서 차지하는 큰 변의 몫: 그림 안에서 가장 높은 점수의 틀
    f['big'] = f[['bw', 'bh']].max(axis=1); e['주인공의 큰 변이 틀에서 차지하는 몫별(그림 안 점수)'] = [[str(i), round(float(g.zz.mean()), 3), round(float(1.96 * g.zz.std() / len(g) ** .5), 3), len(g)] for i, g in f.groupby(pd.cut(f.big, [0, .2, .3, .4, .5, .6, .7, .8, .9, 1.02]), observed=True)]
    cc = c.z(c.resid(c.z(q.z), [np.log(q.keep), np.log(q.keep) ** 2, q.full.astype(float)])); ab = q.asp.round(2)
    e['가로세로비별(온 틀, 넓이와 온전함 맞춤)'] = {}
    for lab, m in (('가로 원본', q.id.isin(d[d.aspect > 1.05].id)), ('세로 원본', q.id.isin(d[d.aspect < .95].id))):
        e['가로세로비별(온 틀, 넓이와 온전함 맞춤)'][lab] = [[f'{lo}~{hi}', round(float(cc[k].mean()), 3), round(float(1.96 * cc[k].std() / k.sum() ** .5), 3), int(k.sum())] for lo, hi in ((.5, .6), (.6, .7), (.7, .8), (.8, .95), (.95, 1.05), (1.05, 1.28), (1.28, 1.38), (1.38, 1.55), (1.55, 1.7), (1.7, 1.85), (1.85, 2.4)) for k in [(m & q.asp.between(lo, hi)).to_numpy()] if k.sum() > 60]
    b = q.loc[q.groupby('id').s.idxmax()]; e['그림마다 으뜸 틀'] = {'주인공이 온전히 든 몫': round(float(b.full.mean()), 3), '남긴 넓이 중앙값': round(float(b.keep.median()), 3), '주인공 무게중심 중앙값과 사분위': {k: b[b.full][k].quantile([.25, .5, .75]).round(3).tolist() for k in 'xy'}, '주인공 넓이 몫 사분위': b[b.full].area.quantile([.25, .5, .75]).round(3).tolist(), '여백 중앙값(왼 오 위 아래)': [round(float(b[b.full][k].median()), 3) for k in ('l', 'r', 't', 'b')]}
    o[ds] = e
def box_lists(ds, r):
    return [(b[[2, 0, 3, 1]] - [1, 1, 0, 0], p) for p, b in enumerate(CU.get(os.path.basename(r.id), []))]  # 파일은 y1 y2 x1 x2
CU, k = {}, None
for l in open(f'{META}/cuhk/Cropping parameters.txt', encoding='utf-8', errors='replace'):
    l = l.strip().lstrip('﻿')
    if '\\' in l: k = l.split('\\')[-1]; CU[k] = []
    elif l: CU[k].append(np.array(l.split(), float))
for ds in ('cuhk',):
    if not glob.glob(f'{FD}/{ds}-*.parquet'): continue
    d = load(ds); R, Z, base, per = [], [], [], []
    for r in d.itertuples():
        bl = box_lists(ds, r)
        if bl: base.append((r.sx, r.sy))
        for b, p in bl:
            w, h = b[2] - b[0], b[3] - b[1]
            if w < 20 or h < 20 or b[2] > r.w + 2 or b[3] > r.h + 2: continue
            a = row(r, b); a['id'] = r.id; a['p'] = p; a['oasp'] = r.w / r.h; ok = min(a['l'], a['r'], a['t'], a['b']) > -.01; a['full'] = ok; R.append(a)
            if ok and w * h < .95 * r.w * r.h:  # 같은 크기의 틀을 주인공이 온전히 드는 자리에 아무렇게나
                lo, hi = max(0, r.x1 - w / r.w), min(1 - w / r.w, r.x0); lo2, hi2 = max(0, r.y1 - h / r.h), min(1 - h / r.h, r.y0)
                if hi < lo or hi2 < lo2: continue
                X, Y = rng.uniform(lo, hi, 60), rng.uniform(lo2, hi2, 60); Z.append((r.id, a['x'], a['y'], (r.sx - X) * r.w / w, (r.sy - Y) * r.h / h))
    q = pd.DataFrame(R); g = q[q.full]; x, y = np.array([v[1] for v in Z]), np.array([v[2] for v in Z]); X, Y = np.array([v[3] for v in Z]), np.array([v[4] for v in Z]); I = pd.factorize(np.array([v[0] for v in Z]))[0]; HH = c.half([v[0] for v in Z])
    e = {'그림': int(q.id.nunique()), '틀': len(q), '주인공이 온전히 든 몫': round(float(q.full.mean()), 3), '견준 틀(원본의 95% 아래로 자른 것)': len(x), '남긴 넓이 사분위': q.keep.quantile([.25, .5, .75]).round(3).tolist(), '가로세로비가 원본과 5% 안인 몫': round(float((np.abs(np.log(q.asp / q.oasp)) < .05).mean()), 3), '가로세로비 분포(가로 원본)': {f'{lo}~{hi}': round(float(q[q.oasp > 1.05].asp.between(lo, hi).mean()), 3) for lo, hi in ((0, .95), (.95, 1.05), (1.05, 1.28), (1.28, 1.38), (1.38, 1.55), (1.55, 1.7), (1.7, 1.85), (1.85, 9))}, '주인공 넓이 몫 사분위': g.area.quantile([.25, .5, .75]).round(3).tolist(), '무게중심 사분위 x,y': [g[k].quantile([.25, .5, .75]).round(3).tolist() for k in 'xy'], '여백 중앙값(왼 오 위 아래)': [round(float(g[k].median()), 3) for k in ('l', 'r', 't', 'b')], '주인공의 큰 변 몫 사분위': g[['bw', 'bh']].max(axis=1).quantile([.25, .5, .75]).round(3).tolist()}
    P = {}
    for nm in c.PTS:
        a, b = (c.dist(x, y, nm) < .05).astype(float), (np.min([np.hypot(X - u, Y - v) for u, v in c.pts(c.PTS[nm])], 0) < .05).mean(1); n = I.max() + 1; A, B = np.bincount(I, a, n), np.bincount(I, b, n)
        bs = [A[i].sum() / B[i].sum() for i in rng.integers(0, n, (500, n))]; P[nm] = {'사람이 고른 틀': round(float(a.mean()), 4), '아무 틀': round(float(b.mean()), 4), '배수': [round(float(v), 2) for v in (a.sum() / b.sum(), *np.quantile(bs, [.025, .975]))], '배수 A,B': [round(float(a[HH == i].sum() / b[HH == i].sum()), 2) for i in (0, 1)]}
    e['그 점 0.05 안에 주인공이 온 몫'] = P; dd = np.hypot(x - .5, y - .5) - np.hypot(X - .5, Y - .5).mean(1); e['가운데까지 거리: 사람, 아무 틀'] = [round(float(np.hypot(x - .5, y - .5).mean()), 3), round(float(np.hypot(X - .5, Y - .5).mean()), 3)]; e['사람이 더 가운데로 둔 몫'] = round(float((dd < 0).mean()), 3)
    e['대각선 자리별 배수'] = [[round(.5 - t, 2), round(float(a.mean() / b.mean()), 2), int(a.sum())] for t in np.arange(0, .29, .04) for a, b in [((np.hypot(np.abs(x - .5) - t, np.abs(y - .5) - t) < .05), (np.hypot(np.abs(X - .5) - t, np.abs(Y - .5) - t) < .05))] if a.sum() >= 8]
    if ds == 'cuhk':
        W = q.pivot_table(index='id', columns='p', values=['x', 'y', 'keep']); e['세 사진가끼리 상관'] = {k: round(float(W[k].corr().to_numpy()[np.triu_indices(3, 1)].mean()), 3) for k in ('x', 'y', 'keep')}; e['사진가별 남긴 넓이 중앙값'] = q.groupby('p').keep.median().round(3).tolist()
    o[ds] = e
json.dump(o, open(OUT, 'w'), ensure_ascii=False, indent=1, default=float); print(json.dumps(o, ensure_ascii=False, default=float))
