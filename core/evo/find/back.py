#!/usr/bin/env python3
"""후보의 과거 시험. 시험은 두 번이다(규칙은 README.md).
  first  1차 시험. 앞 시기만 본다. 매주 새 후보에게.
  final  마지막 시험. 아껴 둔 뒤 시기를 후보마다 딱 한 번 연다. 매달, 1차를 넘은 후보에게만.

  python3 core/evo/find/back.py first --cache <폴더> [--fetch] [--only id ...]
점수의 뜻은 어느 갈래나 같다: 이미 쓰는 재료들을 다 본 뒤에도 이 후보가 더해 주는 것(add). 0보다 크면 보탬이 된다."""
import argparse
import datetime as dt
import hashlib
import json
import zipfile
import time
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as DATA  # noqa: E402
import expr as X  # noqa: E402

BOOK = os.path.join(HERE, 'book.json')
CUT = {'stock': '2018-12-31', 'move': '2018-12-31', 'market': '2014-12-31', 'regime': '2007-12-31'}      # 이날까지가 1차, 뒤는 아껴 둔 자료
START = {'stock': '2005-01-01', 'move': '2005-01-01', 'market': '1996-01-01', 'regime': '1927-01-01'}
BASE = {                                                    # 이미 쓰는 재료. 후보는 이것들이 못 보는 것을 보태야 한다
    'stock': ['ret(c,250)-ret(c,20)', '-ret(c,20)', 'last(c,0)/ma(c,200)-1', 'last(c,0)/hi(c,252)', '-sd(c,60)'],
    'move': ['sd(c,20)/sd(c,250)', 'abs(ret(c,5))/sd(c,60)', '-last(c,0)/hi(c,252)', 'sd(c,60)'],
    'market': ['last(spy,0)/ma(spy,200)-1', 'ret(spy,20)', '-sd(spy,20)', '-last(vix,0)'],
}
STEP, SAME, FEW = {'stock': 20, 'move': 20, 'market': 10}, .9, {'stock': 40, 'move': 40, 'market': 100}


def rank(v):
    """0~1 자리. 같은 값은 가운데, 모르는 값은 그대로 모름"""
    out, ok = np.full(len(v), np.nan), ~np.isnan(v)
    if ok.sum() < 2:
        return out
    _, inv, n = np.unique(v[ok], return_inverse=True, return_counts=True)
    out[ok] = ((np.cumsum(n) - n / 2) / ok.sum())[inv]
    return out


def extra(y, B, x):
    """y를 재료 B와 후보 x로 함께 설명할 때 x의 몫(표준화한 기울기). 견줄 줄이 모자라면 nan"""
    ok = ~(np.isnan(y) | np.isnan(x))
    if ok.sum() < 40:
        return np.nan
    B = np.where(np.isnan(B[ok]), .5, B[ok])
    A = np.column_stack([np.ones(ok.sum()), B, x[ok]])
    if x[ok].std() < 1e-9:
        return np.nan
    x_only = x[ok] - A[:, :-1] @ np.linalg.lstsq(A[:, :-1], x[ok], rcond=None)[0]        # 재료들로 설명되지 않는 부분
    if x_only.std() < .05 * x[ok].std():
        return np.nan                                                                   # 재료를 다시 적은 것
    yy = y[ok] - y[ok].mean()
    return float(x_only @ yy / (np.linalg.norm(x_only) * np.linalg.norm(yy) + 1e-12))


def brief(v):
    """날마다의 몫 → 평균, 앞뒤 반, t"""
    v = v[~np.isnan(v)]
    if len(v) < 8:
        return None
    h = len(v) // 2
    return {'n': len(v), 'add': round(float(v.mean()), 5), 'half': [round(float(v[:h].mean()), 5), round(float(v[h:].mean()), 5)], 't': round(float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v)) + 1e-12)), 2)}


class Later(Exception):
    """한 번에 쓸 시간이 다 됨. 여기까지 적어 두었으니 다음 회차가 이어서 한다"""


UNTIL = [None]          # 이 시각(time.monotonic)이 지나면 적어 두고 물러난다. 서버의 큰 자리는 하나라 오래 쥐면 다른 작업이 모두 기다린다


def late():
    return UNTIL[0] is not None and time.monotonic() > UNTIL[0]


class Mark:
    """값을 채우다 끊겨도 이어서 한다(12/27: 하루짜리 갈래가 75분을 두 번 넘겨 처음부터 되풀이됨). 식 하나가 파일 하나, 회사 스물다섯마다 적는다.
    회사 명단이나 날들이 달라지면 이름이 달라져 새로 셈한다"""
    def __init__(self, cache, track, days, names, tags):
        self.dir = os.path.join(cache, 'mark') if cache else None
        if self.dir:
            os.makedirs(self.dir, exist_ok=True)
            for x in os.listdir(self.dir):                    # 스무 날 지난 것은 치운다
                if time.time() - os.path.getmtime(os.path.join(self.dir, x)) > 20 * 86400:
                    os.remove(os.path.join(self.dir, x))
            h = lambda s: hashlib.sha1(s.encode()).hexdigest()  # noqa: E731
            with open(X.__file__, encoding='utf-8') as f:
                head = h(track + '|'.join(days) + '#' + '|'.join(names) + h(f.read()))
            self.p = [os.path.join(self.dir, h(head + g)[:20] + '.npz') for g in tags]

    def load(self, rows):
        """→ 식마다 이미 끝난 회사 수"""
        n = [0] * len(rows)
        for j in range(len(rows) if self.dir else 0):
            try:
                with np.load(self.p[j]) as z:
                    rows[j][:], n[j] = z['v'], int(z['n'])
            except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
                rows[j][:], n[j] = np.nan, 0
        return n

    def save(self, rows, n, was):
        for j in range(len(rows) if self.dir else 0):
            if n > was[j]:
                with open(self.p[j] + '.tmp', 'wb') as f:
                    np.savez(f, v=rows[j], n=n)
                os.replace(self.p[j] + '.tmp', self.p[j])


def panel(D, track, cands, names):
    """회사를 하나씩만 읽어 값을 채운다(메모리). → 날들, 값[후보+재료][날][회사], 결과{며칠: [날][회사]}"""
    spy = D.bars('spy')
    days = [d for d in spy[0] if d >= START[track]]
    days = days[260::STEP[track]]
    S = np.asarray(spy[1])
    at = {d: i for i, d in enumerate(spy[0])}
    f = [X.compile_(c['expr'], track) for c in cands] + [X.compile_(e, track) for e in BASE[track]]
    used, spans = sorted({u for g in f for u in g.used}), (5,) if track == 'move' else (20, 60)
    V, Y = np.full((len(f), len(days), len(names)), np.nan, 'f4'), {s: np.full((len(days), len(names)), np.nan, 'f4') for s in spans}
    rows = list(V) + [Y[s] for s in spans]
    mark = Mark(getattr(D, 'cache', None), track, days, names, [c['expr'] for c in cands] + BASE[track] + [f'#{s}' for s in spans])
    was = mark.load(rows)
    if any(was):
        print(track, f'이어서 셈함: 식 {sum(x > 0 for x in was)}개, 회사 {min(was)}~{max(was)}곳까지 되어 있음', flush=True)
    for n, t in enumerate(names):
        if n and n % 25 == 0:
            mark.save(rows, n, was)
            if late() and n > min(was):                       # 한 걸음은 나아간 뒤에만 물러난다
                raise Later(f'{track} 회사 {n}/{len(names)}')
        if n < min(was):
            continue
        todo = [(j, g) for j, g in enumerate(f) if n >= was[j]]
        b = D.bars(t)
        if not b or len(b[0]) < 300:
            continue
        make, c, ix = D.day_maker(t, used), b[1], {d: i for i, d in enumerate(b[0])}
        for k, d in enumerate(days):
            i = ix.get(d)
            if i is None or i < 252 or i + 1 >= len(c):
                continue
            day = make(d)
            for j, g in todo:
                x = g(day)
                if x is not None:
                    V[j, k, n] = x
            for s in spans:                                  # 그날 종가까지 보고 다음 날 종가에 산다
                if i + 1 + s < len(c) and at[d] + 1 + s < len(S):
                    r, m = c[i + 1 + s] / c[i + 1] - 1, S[at[d] + 1 + s] / S[at[d] + 1] - 1
                    if track == 'move':
                        u = np.std(np.diff(np.log(c[i - 60:i + 1])))
                        r, m = min(6, abs(r - m) / (u * math.sqrt(s) + 1e-9)), 0
                    Y[s][k, n] = r - m
        D.got.pop(t, None)
    mark.save(rows, len(names), was)
    return days, V, Y


def cross(days, V, Y, j, base, keep, pick):
    """후보 j(또는 여러 후보를 고르게 섞은 것)의 날마다 몫"""
    out = {}
    for s, y in Y.items():
        v = []
        for k in pick[::max(1, -(-s // 20))]:               # 60일 결과는 서로 겹치지 않게 세 번에 한 번
            x = np.nanmean([rank(V[i, k, keep]) for i in j], 0) if len(j) > 1 else rank(V[j[0], k, keep])
            v.append(extra(rank(y[k, keep]), np.column_stack([rank(V[b, k, keep]) for b in base]), x))
        out[s] = brief(np.array(v))
    return out


def top_gain(V, Y, j, pick, keep):
    """위 20%로 고른 회사들이 전체 평균보다 한 달에 얼마나 더 올랐나(20일, %)"""
    y, v = Y[min(Y)], []
    for k in pick:
        x, r = V[j, k, keep], y[k, keep]
        ok = ~(np.isnan(x) | np.isnan(r))
        if ok.sum() >= 40:
            q = rank(x[ok]) > .8
            v += [r[ok][q].mean() - r[ok].mean()] if q.any() else []
    return round(100 * float(np.mean(v)), 3) if v else None


def like(V, a, b, pick, keep):
    """두 후보가 매긴 차례가 얼마나 닮았나"""
    v = []
    for k in pick[::4]:
        x, y = rank(V[a, k, keep]), rank(V[b, k, keep])
        ok = ~(np.isnan(x) | np.isnan(y))
        if ok.sum() > 40 and x[ok].std() > 0 and y[ok].std() > 0:
            v.append(np.corrcoef(x[ok], y[ok])[0, 1])
    return float(np.mean(v)) if v else 0.0


def verdict(parts, dup=None, thin=False):
    """부호는 미리 정한 대로. 아주 조금이라도 보태면 다음으로 간다. 대신 여러 자로 재서 모두 0보다 커야 한다"""
    if thin:
        return False, '값을 낼 수 있는 날이나 회사가 모자람'
    if dup:
        return False, f'이미 있는 것과 거의 같음({dup})'
    bad = [k for k, x in parts.items() if x is None or not x > 0]
    return (not bad), ('보탬이 됨' if not bad else '보태는 것이 없음: ' + ', '.join(bad))


def stock(D, track, cands, stage, names=None):
    names = names or DATA.members(D.hub)
    days, V, Y = panel(D, track, cands, names)
    T, n = np.array(days), len(cands)
    pick = np.flatnonzero(T <= CUT[track]) if stage == 'first' else np.flatnonzero(T > CUT[track])
    every = np.arange(len(names))
    have = np.array([(~np.isnan(Y[min(Y)][k])).sum() for k in range(len(days))])
    pick = pick[have[pick] >= 60]
    if len(pick) < 8:
        return {c['id']: {'ok': False, 'why': '시험할 날이 모자람'} for c in cands}
    total = np.nansum(np.nan_to_num(Y[min(Y)][pick]), 0)
    plain = every[total <= np.quantile(total, .9)]           # 지나고 보니 가장 많이 오른 열에 하나를 뺀 것. 지금 명단이라 생기는 덕을 살핀다
    base, out = list(range(n, len(V))), {}
    for a, c in enumerate(cands):
        cover = float(np.mean([(~np.isnan(V[a, k])).sum() / max(have[k], 1) for k in pick]))
        r, p = cross(days, V, Y, [a], base, every, pick), cross(days, V, Y, [a], base, plain, pick)
        near = max(((like(V, a, b, pick, every), b) for b in list(range(a)) + base), default=(0, 0))
        dup = (cands[near[1]]['name'] if near[1] < n else '이미 쓰는 재료') if near[0] > SAME else None
        parts = {f'{s}일 뒤': x and x['add'] for s, x in r.items()} | {f'{s}일 뒤(크게 오른 회사 빼고)': x and x['add'] for s, x in p.items()}
        if stage == 'first':
            parts['앞뒤 시기 모두'] = min(r[min(r)]['half']) if r[min(r)] else None
        ok, why = verdict(parts, dup, cover < .3)
        out[c['id']] = {'ok': ok, 'why': why, 'days': len(pick), 'cover': round(cover, 2), 'add': r[min(r)] and r[min(r)]['add'], 't': r[min(r)] and r[min(r)]['t'], 'by': r, 'plain': p, 'top': top_gain(V, Y, a, pick, every)}
    return out


def market(D, cands, stage):
    b = D.bars('spy')
    days, c = b[0], np.asarray(b[1])
    F = [X.compile_(x['expr'], 'market') for x in cands] + [X.compile_(e, 'market') for e in BASE['market']]
    make = D.day_maker('spy', sorted({u for g in F for u in g.used}), stock=False)
    grid = [i for i in range(260, len(days) - 11, 5)]
    raw = np.array([[(lambda x: np.nan if x is None else x)(g(make(days[i]))) for i in grid] for g in F])
    P = np.full(raw.shape, np.nan)
    for j in range(len(raw)):                                # 날마다의 기록(data.pct_now)과 같은 셈: 지난 3년 안에서의 자리
        for k in range(len(grid)):
            old = raw[j, max(0, k - 151):k]
            old = old[~np.isnan(old)]
            if len(old) >= 60 and not np.isnan(raw[j, k]):
                P[j, k] = ((old < raw[j, k]).sum() + (old == raw[j, k]).sum() / 2) / len(old)
    y = np.array([c[i + 11] / c[i + 1] - 1 for i in grid])
    T, n, out = np.array([days[i] for i in grid]), len(cands), {}
    use = (T <= CUT['market']) if stage == 'first' else (T > CUT['market'])
    use &= np.arange(len(T)) % 2 == 0                         # 열흘 결과가 겹치지 않게
    for a, cc in enumerate(cands):
        q = np.flatnonzero(use & ~np.isnan(P[a]))
        if len(q) < FEW['market']:
            out[cc['id']] = {'ok': False, 'why': '값을 낼 수 있는 날이 모자람', 'days': len(q)}
            continue
        B = lambda k: np.nan_to_num(P[n:, k].T, nan=.5)  # noqa: E731
        h = len(q) // 2
        x, lone = extra(y[q], B(q), P[a, q]), float(np.corrcoef(P[a, q], y[q])[0, 1])
        halves = [extra(y[k], B(k), P[a, k]) for k in (q[:h], q[h:])]
        with np.errstate(invalid='ignore'):
            near = max([(abs(np.corrcoef(P[a, q], np.nan_to_num(P[b, q], nan=.5))[0, 1]), b) for b in list(range(a)) + list(range(n, len(P)))])
        dup = (cands[near[1]]['name'] if near[1] < n else '이미 쓰는 재료') if near[0] > SAME else None
        # 지금처럼 늘 반을 드는 것보다 이 자리만큼 드는 것이 열흘에 얼마나 더 벌었나
        gain = float(((P[a, q] - P[a, q].mean()) * y[q]).mean())
        parts = {'열흘 뒤': x, '혼자서도': lone} | ({'앞 시기': halves[0], '뒤 시기': halves[1]} if stage == 'first' else {})
        parts = {k: None if v is None or np.isnan(v) else v for k, v in parts.items()}
        ok, why = verdict(parts, dup)
        out[cc['id']] = {'ok': ok, 'why': why, 'days': len(q), 'add': round(x, 4) if x == x else None, 't': round(x * math.sqrt(len(q) - 6), 2) if x == x else None, 'half': [round(z, 4) if z == z else None for z in halves], 'gain': round(100 * gain, 4)}
    return out


# ── 시장 국면: 하락 뒤의 반등이 진짜 바닥인가 ──
def logit(A, y, w, ridge=20.0, turns=25):
    b = np.zeros(A.shape[1])
    R = np.eye(A.shape[1]) * ridge * w.sum() / len(w)
    R[0, 0] = 0
    for _ in range(turns):
        p = 1 / (1 + np.exp(-np.clip(A @ b, -30, 30)))
        s = w * p * (1 - p) + 1e-9
        step = np.linalg.solve((A * s[:, None]).T @ A + R, A.T @ (w * (y - p)) - R @ b)
        b += step
        if abs(step).max() < 1e-6:
            break
    return b


def regime_arena(hub):
    """시장 국면의 겨루기 판(core/regime/arena.py). core/evo에도 같은 이름의 파일이 있어 자리로 부른다"""
    if 'regime_arena' not in sys.modules:
        import importlib.util
        d = os.path.join(hub, 'core', 'regime')
        sys.path.insert(0, d)
        m = importlib.util.spec_from_file_location('regime_arena', os.path.join(d, 'arena.py'))
        sys.modules['regime_arena'] = importlib.util.module_from_spec(m)
        m.loader.exec_module(sys.modules['regime_arena'])
    return sys.modules['regime_arena']


def rebounds(D, cands):
    G = regime_arena(D.hub)
    F, R = [X.compile_(c['expr'], 'regime') for c in cands], []
    for t in G.WORLD:
        b = D.bars(t)
        if not b or len(b[0]) < 1500:
            continue
        d, px = b[0], list(b[1])
        if t == '^BVSP':
            k = next(i for i, x in enumerate(d) if x >= '1995')
            d, px = d[k:], px[k:]
        ma, S = G.E.sma(px, 200), {'c': px}                                     # 줄 묶음은 나라마다 하나. 날마다 새로 만들면 rank(셈, n)이 적어 둔 값을 못 써 하루에 수백 번씩 다시 셈한다(12/26 75분 초과)
        st, n, key = G.E.machine(px, ma), 0, None
        y = G.ends(st)
        for i in range(260, len(px)):
            if st[i][0] == 0 or not st[i][5]:
                continue
            n, key = n + 1 if key == st[i][4] else 1, st[i][4]
            if y[i] is None or n > 60 or st[i][4] == i:                         # 무게가 1/n이라 예순 번째 날부터는 거의 안 쓰인다
                continue
            _, P, T, Pi, Ti, _ = st[i]
            day = X.Day(S, i, scalar={'depth': 1 - T / P, 'days_lo': i - Ti, 'days_hi': i - Pi, 'pos': (px[i] - T) / (P - T)}, today=d[i])
            R.append((d[i], d[Pi][:4], y[i], 1 / n, G.features(px, ma, st, i, G.failures(st, i)), [(lambda x: np.nan if x is None else x)(f(day)) for f in F]))
    return R


def G22(B):
    """'지표 22개 고루' 규칙이 내는 로짓"""
    A = regime_arena(DATA.HUB)
    G = A.rules()
    r = next(r for r in G['rules'] if r['id'] == 'all22')
    z = r['k'] * B[:, -1] + r['c']
    raw = B.copy()
    raw[:, -1] = 1 / (1 + np.exp(-B[:, -1]))
    for j, sh, t, w in r['t']:
        v = np.clip((raw[:, j] - G['mu'][j]) / G['sd'][j], -3, 3)
        z = z + w * (v if sh == 0 else (v > t) - .5 if sh == 1 else (v < t) - .5)
    return z


def fit_rule(z, x, y, w, q):
    mu, sd = float(x[q].mean()), float(x[q].std() + 1e-9)
    v, g = np.clip((x[q] - mu) / sd, -3, 3), 0.0
    for _ in range(30):
        p = 1 / (1 + np.exp(-np.clip(z[q] + g * v, -30, 30)))
        g += float((w[q] * (y[q] - p) * v).sum() / ((w[q] * p * (1 - p) * v * v).sum() + 1e-9))
    return {'mu': mu, 'sd': sd, 'w': round(g, 4)}


def regime(D, cands, stage):
    R = rebounds(D, cands)
    if len(R) < 300:
        return {c['id']: {'ok': False, 'why': '반등이 모자람'} for c in cands}
    day, yr, y, w = np.array([r[0] for r in R]), np.array([int(r[1]) for r in R]), np.array([r[2] for r in R], float), np.array([r[3] for r in R])
    B, C, out = np.array([r[4] for r in R], float), np.array([r[5] for r in R], float), {}
    # 지금 규칙(마지막 지표 = 자리)은 로짓으로
    B[:, -1] = np.log(np.clip(B[:, -1], .02, .98) / (1 - np.clip(B[:, -1], .02, .98)))
    old = day <= CUT['regime']
    folds = [(old & (yr // 10 != e), old & (yr // 10 == e)) for e in np.unique(yr[old] // 10)] if stage == 'first' else [(old, yr >= 2008)]
    rnd = np.random.default_rng(7)
    for a, c in enumerate(cands):
        x = C[:, a]
        have = ~np.isnan(x)
        if have.mean() < .5 or np.nanstd(x) == 0:
            out[c['id']] = {'ok': False, 'why': '값을 낼 수 있는 날이 모자람'}
            continue
        d, z = np.full(len(y), np.nan), None
        for tr, te in folds:
            if (te & have).sum() < 30 or (tr & have).sum() < 200:
                continue
            Z = []
            for M in (B, np.column_stack([B, np.where(have, x, np.nanmedian(x[tr]))])):
                m, s = M[tr].mean(0), M[tr].std(0) + 1e-9
                A = np.column_stack([np.ones(len(M)), np.clip((M - m) / s, -3, 3)])
                b = logit(A[tr], y[tr], w[tr])
                Z.append((1 / (1 + np.exp(-np.clip(A[te] @ b, -30, 30))) - y[te]) ** 2)
            d[te] = Z[0] - Z[1]                                # 후보를 넣어 줄어든 오차
            z = float(b[-1])
        q = ~np.isnan(d) & have
        if not q.any():
            out[c['id']] = {'ok': False, 'why': '시험할 날이 모자람'}
            continue
        Y, inv = np.unique(yr[q], return_inverse=True)
        u, v = np.bincount(inv, d[q] * w[q]), np.bincount(inv, w[q])
        k = rnd.integers(len(Y), size=(4000, len(Y)))
        ci = np.percentile(u[k].sum(1) / v[k].sum(1), [2.5, 97.5]) * 100
        add, near = 100 * u.sum() / v.sum(), [abs(np.corrcoef(x[q], B[q, j])[0, 1]) for j in range(B.shape[1])]
        near += [abs(np.corrcoef(x[q], np.nan_to_num(C[q, j], nan=np.nanmedian(C[:, j])))[0, 1]) for j in range(a)]
        j = int(np.nanargmax(near))
        dup = ('이미 쓰는 재료' if j < B.shape[1] else cands[j - B.shape[1]]['name']) if near[j] > SAME else None
        ok, why = verdict({'맞힌 정도': add, '미리 정한 방향': z}, dup)
        if stage == 'final' and ok:                          # 실전에서 겨룰 규칙: '지표 22개 고루'에 얹는 무게 하나만 앞 시기로 맞춘다
            rule = fit_rule(G22(B), x, y, w, old & have)
        out[c['id']] = {**({'rule': rule} if stage == 'final' and ok else {}), 'ok': ok, 'why': why, 'days': int(q.sum()), 'years': len(Y), 'add': round(float(add), 4), 'ci': [round(float(i), 3) for i in ci]}
    return out


def luck(t, tries):
    """이만큼 여러 개를 시험하면 우연으로도 이 t를 넘는 것이 하나는 나올 확률. 막는 조건이 아니라 함께 보는 값"""
    return None if t is None else round(1 - (1 - .5 * math.erfc(t / math.sqrt(2))) ** max(tries, 1), 3)


def exam(D, book, stage, only=None, names=None, keep=None):
    """차례가 된 후보들을 시험하고 장부에 적는다 → 시험한 것. 갈래 하나가 끝날 때마다 keep()으로 저장해, 도중에 끊겨도 끝난 갈래는 남는다"""
    done, C = [], book['cands']
    for track in ('market', 'regime', 'stock', 'move'):          # 금방 끝나는 갈래부터
        todo = [c for c in C.values() if c['track'] == track and stage not in c and (stage == 'first' or (c.get('first') or {}).get('ok')) and (not only or c['id'] in only)]
        if not todo:
            continue
        if late() and done:
            raise Later(f'{track} 갈래는 다음 회차에')
        # 앞서 통과한 것과 닮았는지 보려고 함께 셈한다. 결과를 다시 적지는 않는다
        old = [c for c in C.values() if c['track'] == track and (c.get('final') or {}).get('ok')]
        try:
            r = stock(D, track, old + todo, stage, names) if track in ('stock', 'move') else (market if track == 'market' else regime)(D, old + todo, stage)
        except (KeyError, TypeError, OSError, StopIteration) as e:
            print(track, '시험하지 못함', type(e).__name__, e)
            continue
        n = sum(1 for c in C.values() if c['track'] == track)
        for c in todo:
            c[stage] = {**r[c['id']], 'at': dt.date.today().isoformat(), 'tries': n, 'luck': luck(r[c['id']].get('t'), n)}
            c['say'] = ('1차 시험 ' if stage == 'first' else '마지막 시험 ') + ('넘음' if r[c['id']]['ok'] else '떨어짐: ' + r[c['id']]['why'])
            done.append(c)
            print(track, c['id'], c['name'], c['say'], r[c['id']].get('add'), r[c['id']].get('t', r[c['id']].get('ci')))
        if keep:
            keep()
    return done


def load(path=BOOK):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except OSError:
        return {'cands': {}}


def save(book, path=BOOK):
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(book, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


def fetch(D, tracks):
    """시험에 쓸 긴 줄을 미리 받아 둔다"""
    G = regime_arena(D.hub)
    want = {DATA.YAHOO.get(s, s.upper()) for s in X.MARKET} | (set(DATA.members(D.hub)) if {'stock', 'move'} & tracks else set())
    miss = D.warm(sorted(want), '1993-01-01') + (D.warm(list(G.WORLD), '1927-01-01') if 'regime' in tracks else [])
    print('받지 못한 것', len(miss), miss[:12])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('stage', choices=['first', 'final'])
    ap.add_argument('--hub', default=DATA.HUB)
    ap.add_argument('--cache')
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--only', nargs='*')
    ap.add_argument('--book', default=BOOK)
    o = ap.parse_args()
    book = load(o.book)
    D = DATA.Data(o.hub, since='1993-01-01', cache=o.cache, fetch=o.fetch)
    if o.fetch:
        fetch(D, {c['track'] for c in book['cands'].values() if o.stage not in c})
    exam(D, book, o.stage, o.only)
    save(book, o.book)


if __name__ == '__main__':
    main()
