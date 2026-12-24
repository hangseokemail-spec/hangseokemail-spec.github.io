#!/usr/bin/env python3
"""여러 사람 평균이 한 사람의 고르기를 얼마나 맞히나.
쓰기: python3 -I t7-agree.py <london.csv> <piaa.csv> <나갈 json>
자료: 얼굴 = Face Research Lab London Set(figshare 5047666), 그림 = LAPIS(Hugging Face asmaerten/LAPIS, piaa/piaa.csv)
두 장을 놓고 그 사람이 점수를 더 준 쪽을 평균도 더 높게 쳤는지 센다. 같은 점수를 준 짝은 뺀다."""
import json, sys
import numpy as np, pandas as pd

rng = np.random.default_rng(7)
PAIRS = 1500
r3 = lambda x: round(float(x), 3)


def z(M):
    return (M - np.nanmean(M, 1, keepdims=True)) / np.nanstd(M, 1, keepdims=True)


def boot(v, n=1000):
    v = np.asarray(v)[~np.isnan(v)]
    b = [rng.choice(v, len(v)).mean() for _ in range(n)]
    return [r3(np.quantile(b, .025)), r3(np.quantile(b, .975))]


def hits(M, pred, collect=None):
    """사람마다 맞힌 비율. pred(p) -> 그 사람을 뺀 예측 점수(그림 수만큼)."""
    out = np.full(len(M), np.nan)
    for p in range(len(M)):
        q = pred(p)
        ok = np.where(~np.isnan(M[p]) & ~np.isnan(q))[0]
        if len(ok) < 20:
            continue
        a, b = rng.choice(ok, PAIRS), rng.choice(ok, PAIRS)
        d, e = M[p, a] - M[p, b], q[a] - q[b]
        k = (d != 0) & (e != 0)
        if k.sum() < 100:
            continue
        h = np.sign(d[k]) == np.sign(e[k])
        out[p] = h.mean()
        if collect is not None:
            collect.append((np.abs(e[k]), h))
    return out


def loo(Z):
    s, n = np.nansum(Z, 0), (~np.isnan(Z)).sum(0)
    def f(p):
        m = ~np.isnan(Z[p])
        c = n - m
        with np.errstate(all='ignore'):
            return np.where(c >= 5, (s - np.where(m, Z[p], 0)) / c, np.nan)
    return f


def sub(Z, k, pool=None, minimum=None):
    """그림마다 다른 사람 k명만 뽑은 평균"""
    who = [np.where(~np.isnan(Z[:, i]))[0] for i in range(Z.shape[1])]
    def f(p):
        q = np.full(Z.shape[1], np.nan)
        for i in np.where(~np.isnan(Z[p]))[0]:
            w = who[i]
            w = w[w != p]
            if pool is not None:
                w = w[pool(p)[w]]
            if len(w) >= k:
                q[i] = Z[rng.choice(w, k, replace=False), i].mean()
        return q
    return f


def boot2(M, pred, reps=100, pairs=200):
    """사람과 그림을 함께 다시 뽑은 구간. 새 사람이 새 그림을 고를 때의 흔들림까지 담는다."""
    Q = [pred(p) for p in range(len(M))]
    cand = [np.where(~np.isnan(M[p]) & ~np.isnan(Q[p]))[0] for p in range(len(M))]
    use = np.array([p for p in range(len(M)) if len(cand[p]) >= 20])
    o = []
    for _ in range(reps):
        w = rng.multinomial(M.shape[1], np.ones(M.shape[1]) / M.shape[1])
        v = []
        for p in rng.choice(use, len(use)):
            c = np.repeat(cand[p], w[cand[p]])
            if len(c) < 10:
                continue
            a, b = rng.choice(c, pairs), rng.choice(c, pairs)
            d, e = M[p, a] - M[p, b], Q[p][a] - Q[p][b]
            k = (d != 0) & (e != 0)
            if k.any():
                v.append((np.sign(d[k]) == np.sign(e[k])).mean())
        o.append(np.mean(v))
    return [r3(np.quantile(o, .025)), r3(np.quantile(o, .975))]


def corr(M, pred):
    o = []
    for p in range(len(M)):
        q = pred(p)
        k = ~np.isnan(M[p]) & ~np.isnan(q)
        if k.sum() >= 20 and np.std(M[p, k]) > 0:
            o.append(np.corrcoef(M[p, k], q[k])[0, 1])
    return np.array(o)


def best_of(M, pred, m, reps=200):
    o = []
    for p in range(len(M)):
        q = pred(p)
        ok = np.where(~np.isnan(M[p]) & ~np.isnan(q))[0]
        if len(ok) < 30:
            continue
        h = []
        for _ in range(reps):
            c = rng.choice(ok, m, replace=False)
            top = np.where(M[p, c] == M[p, c].max())[0]
            h.append((np.argmax(q[c]) in top) / len(top))
        o.append(np.mean(h))
    return r3(np.mean(o))


def block(M, name):
    Z = z(M)
    f = loo(Z)
    col = []
    h = hits(M, f, col)
    r = corr(M, f)
    gap = np.concatenate([c[0] for c in col]); hit = np.concatenate([c[1] for c in col])
    v = h[~np.isnan(h)]
    out = {'사람': int(len(v)), '그림': int(M.shape[1]),
           '평균이 한 사람을 맞힌 비율': r3(v.mean()), '95% 구간(사람만 다시 뽑음)': boot(v), '95% 구간(사람과 그림)': boot2(M, f),
           '사람마다의 퍼짐(10,50,90째)': [r3(x) for x in np.quantile(v, [.1, .5, .9])],
           '반반(0.5) 아래인 사람': r3((v < .5).mean()), '0.6 아래인 사람': r3((v < .6).mean()),
           '한 사람과 나머지 평균의 상관': r3(r.mean()),
           '평균 차이 크기별 맞힌 비율(표준편차 단위)': {
               f'{a}~{b}': [r3(hit[(gap >= a) & (gap < b)].mean()), int(((gap >= a) & (gap < b)).sum())]
               for a, b in ((0, .25), (.25, .5), (.5, 1), (1, 1.5), (1.5, 9)) if ((gap >= a) & (gap < b)).sum() > 500},
           '네 장 가운데 그 사람의 첫째를 맞힌 비율(그냥 찍으면 0.25)': best_of(M, f, 4)}
    out['몇 명에게 물었나별 맞힌 비율'] = {}
    idx = rng.permutation(len(M))[:300]
    full = (~np.isnan(M)).sum(0) >= 21  # 견주는 그림을 k마다 같게
    for k in (1, 3, 5, 10, 20):
        g = sub(Z[:, full], k)
        hh = hits(M[idx][:, full], lambda i: g(idx[i]))
        out['몇 명에게 물었나별 맞힌 비율'][k] = r3(np.nanmean(hh))
    print(name, json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    return out, Z


def groups(M, Z, lab, k, keep=None):
    """같은 무리 k명의 평균과 다른 무리 k명의 평균 가운데 어느 쪽이 그 사람을 잘 맞히나"""
    lab = np.asarray(lab, object)
    res = {}
    for g in sorted({x for x in lab if isinstance(x, str)}):
        same = lambda p: lab == lab[p]
        diff = lambda p: np.array([isinstance(x, str) and x != lab[p] for x in lab])
        P = np.where(lab == g)[0]
        if len(P) > 200:
            P = rng.choice(P, 200, replace=False)
        cs, cd = diff(P[0]), same(P[0])
        # 두 무리 모두 k명이 넘게 본 그림만 쓴다(그림이 달라 생기는 차이를 없앰)
        have = ~np.isnan(Z)
        im = (have[cd].sum(0) >= k + 1) & (have[cs].sum(0) >= k + 1)
        a = hits(M[P][:, im], lambda i, s=sub(Z[:, im], k, lambda p: cd): s(P[i]))
        b = hits(M[P][:, im], lambda i, s=sub(Z[:, im], k, lambda p: cs): s(P[i]))
        ok = ~np.isnan(a) & ~np.isnan(b)
        res[g] = {'사람': int(ok.sum()), '견준 그림': int(im.sum()), '같은 무리 평균': r3(a[ok].mean()), '다른 무리 평균': r3(b[ok].mean()),
                  '차이': r3((a - b)[ok].mean()), '차이 95%': boot((a - b)[ok])}
    print(json.dumps(res, ensure_ascii=False), flush=True)
    return res


def again(d, W, f_all):
    """같은 그림을 두 번 매긴 짝만. 첫 답이 둘째 답의 앞뒤를 맞힌 비율과, 같은 짝을 남들 평균이 맞힌 비율"""
    D = d[d.duplicated(['participant_id', 'image_id'], keep=False)].groupby(['participant_id', 'image_id']).rating.agg(['first', 'last']).reset_index()
    col = {c: i for i, c in enumerate(W.columns)}; row = {c: i for i, c in enumerate(W.index)}
    me, av, n = [], [], 0
    for p, g in D.groupby('participant_id'):
        if len(g) < 5:
            continue
        a, b, q = g['first'].to_numpy(float), g['last'].to_numpy(float), f_all(row[p])[[col[i] for i in g.image_id]]
        i, j = np.triu_indices(len(g), 1)
        k = (a[i] != a[j]) & (b[i] != b[j]) & (q[i] != q[j]) & ~np.isnan(q[i] - q[j])
        if k.sum() < 5:
            continue
        n += len(g)
        me.append((np.sign(a[i] - a[j]) == np.sign(b[i] - b[j]))[k].mean())
        av.append((np.sign(q[i] - q[j]) == np.sign(b[i] - b[j]))[k].mean())
    return {'두 번 매긴 답': len(D), '두 점수의 상관(모아서)': r3(D['first'].corr(D['last'])), '바뀐 점수의 가운데값(0~100)': r3((D['first'] - D['last']).abs().median()),
            '사람(다섯 장 넘게 다시 매김)': len(me), '그 사람들이 다시 매긴 답': n,
            '제 첫 답이 제 둘째 답의 앞뒤를 맞힌 비율': r3(np.mean(me)), '구간': boot(me),
            '같은 짝을 남들 평균이 맞힌 비율': r3(np.mean(av)), '구간2': boot(av)}


def main(lon, lap, outp):
    out = {}
    L = pd.read_csv(lon)
    M = L.iloc[:, 3:].to_numpy(float)
    ok = np.nanstd(M, 1) > 0
    L, M = L[ok].reset_index(drop=True), M[ok]
    out['얼굴'], Z = block(M, '얼굴')
    out['얼굴 나이(17~20 대 40+), 30명씩'] = groups(M, Z, np.where(L.rater_age <= 20, '17~20', np.where(L.rater_age >= 40, '40+', None)), 30)
    out['얼굴 성별, 30명씩'] = groups(M, Z, L.rater_sex.where(L.rater_sex.isin(['male', 'female']), None).tolist(), 30)

    d = pd.read_csv(lap, keep_default_na=False, na_values=[''])
    dup = int(d.duplicated(['participant_id', 'image_id']).sum())
    W = d.pivot_table(index='participant_id', columns='image_id', values='rating', aggfunc='mean')
    u = d.drop_duplicates('participant_id').set_index('participant_id').loc[W.index]
    img = d.drop_duplicates('image_id').set_index('image_id').loc[W.columns]
    ab = (img['2_styles'] == 'ABSTRACT').to_numpy()
    M = W.to_numpy(float)
    ok = ((~np.isnan(M)).sum(1) >= 50) & (np.nanstd(M, 1) > 0)
    M, u = M[ok], u[ok]
    out['그림(전체)'], Z = block(M, '그림'); out['그림(전체)']['되풀이 잰 줄'] = dup
    for nm, s in (('추상', ab), ('구상', ~ab)):
        out[f'그림({nm}끼리)'], _ = block(M[:, s], nm)
    # 추상을 더 좋아하는 사람
    diff = np.nanmean(Z[:, ab], 1) - np.nanmean(Z[:, ~ab], 1)
    v = u['Art Interest VAIAK'].to_numpy(float)
    q = np.nanquantile(v, [1/3, 2/3])
    out['추상을 구상보다 높게 준 사람'] = {'모두': r3((diff > 0).mean()), 'n': len(diff),
        '미술 관심 낮음': r3((diff[v <= q[0]] > 0).mean()), '중간': r3((diff[(v > q[0]) & (v <= q[1])] > 0).mean()),
        '높음': r3((diff[v > q[1]] > 0).mean()), '관심과의 상관': r3(pd.Series(diff).corr(pd.Series(v))),
        '나이와의 상관': r3(pd.Series(diff).corr(pd.Series(u.age.to_numpy(float)))),
        '남': r3((diff[u.demo_gender == 'male'] > 0).mean()), '여': r3((diff[u.demo_gender == 'female'] > 0).mean())}
    print(out['추상을 구상보다 높게 준 사람'], flush=True)
    out['그림 나이(29 아래 대 40 위), 4명씩'] = groups(M, Z, np.where(u.age < 30, '29 아래', np.where(u.age >= 40, '40 위', None)), 4)
    out['그림 성별, 4명씩'] = groups(M, Z, u.demo_gender.where(u.demo_gender.isin(['male', 'female']), None).tolist(), 4)
    out['그림 미술 관심, 4명씩'] = groups(M, Z, np.where(v <= q[0], '낮음', np.where(v > q[1], '높음', None)), 4)
    nat = u.nationality.map(lambda x: '영국' if x in ('british', 'scottish', 'welsh', 'northern irish') else '폴란드' if x == 'polish' else '남아공' if x == 'south african' else None)
    out['그림 나라, 영국 대 남아공, 2명씩'] = groups(M, Z, nat.where(nat.isin(['영국', '남아공']), None).tolist(), 2)
    # 제 답을 몇 장 알 때: 평균 + 제 갈래 버릇(작은 표본은 평균 쪽으로 당김)
    f, st = loo(Z), pd.factorize(img['style'])[0]
    own = {}
    for n in (0, 10, 20, 50, 100, 200):
        o = []
        for p in range(len(M)):
            q_ = f(p); idx = rng.permutation(np.where(~np.isnan(M[p]) & ~np.isnan(q_))[0])
            if len(idx) < 300:
                continue
            tr, te = idx[:n], idx[200:]
            x = M[p, tr] if n else M[p]  # 배울 때 쓴 답으로만 자를 맞춘다(시험 답이 새지 않게)
            res = (M[p] - x.mean() if n else M[p] * 0) / (max(np.nanstd(x), 5) if n else 1) - q_ + (q_[tr].mean() if n else 0)
            pr = q_[te].copy()
            if n:
                base = {}
                for t in (0, 1):
                    x = res[tr][ab[tr] == bool(t)]; base[t] = x.sum() / (len(x) + 3)
                sty = {}
                for s in set(st[tr]):
                    x = res[tr][st[tr] == s] - np.array([base[int(a)] for a in ab[tr][st[tr] == s]])
                    sty[s] = x.sum() / (len(x) + 6)
                pr += np.array([base[int(ab[i])] + sty.get(st[i], 0) for i in te])
            a, b = rng.integers(0, len(te), 2000), rng.integers(0, len(te), 2000)
            dd, ee = M[p, te[a]] - M[p, te[b]], pr[a] - pr[b]
            k = (dd != 0) & (ee != 0)
            o.append((np.sign(dd[k]) == np.sign(ee[k])).mean())
        own[n] = [r3(np.mean(o)), len(o)]
    out['그림: 그 사람 답을 n장 알 때 맞힌 비율'] = own
    print(own)
    out['같은 사람이 다시 매기면'] = again(d, W, f_all=loo(z(W.to_numpy(float))))
    print(out['같은 사람이 다시 매기면'], flush=True)
    json.dump(out, open(outp, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:4])
