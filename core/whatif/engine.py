#!/usr/bin/env python3
"""만약에: 충격(금리·유가·환율·주가 급락·반도체 급락)이 한 달 동안 오면 종목마다 얼마나 흔들리나.

  python3 core/whatif/engine.py run --hub . --out whatif/data

방법과 시험 성적은 PROTOCOL.md와 test.json. 표준 라이브러리만 쓴다. 원천을 직접 부르지 않는다.
- 종목 시세: stock/data/px (분할 반영 종가와 배당). 거기 없는 S&P 500·나스닥100 종목은 서버 시세 풀에서.
- 충격 값: factors.csv에 쌓아 두고, 서버에서 돌 때 시세 풀로 뒤를 잇는다.
"""
import argparse
import bisect
import csv
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
H, LOOK, STEP, NEED = 21, 1250, 5, 200          # 충격 기간, 돌아보는 길이, 민감도를 재는 수익률 간격, 가장 적은 자료
KEYS = ['rate', 'oil', 'fx', 'spx', 'sox']
SYM = {'rate': '^TNX', 'oil': 'CL=F', 'fx': 'KRW=X', 'spx': '^GSPC', 'sox': '^SOX'}
LEAST = {'rate': .25, 'oil': .10, 'fx': .03, 'spx': .05, 'sox': .10}
WIDE, SINCE = 1.26, '2026-12-21'                # 시험에서 덜 들어온 만큼 넓힌 배수, 그 뒤 새로 쌓이는 사례의 시작(PROTOCOL.md)
SIDES = {'rate': ('up', 'dn'), 'oil': ('up', 'dn'), 'fx': ('up', 'dn'), 'spx': ('dn',), 'sox': ('dn',)}
# 회사 정보 표의 업종을 종목 명부의 갈래 이름으로
SECTOR = {'금융': '금융', '산업재': '산업재', '경기소비재': '소비재', '필수소비재': '소비재', '헬스케어': '헬스케어', '유틸리티': '유틸리티', '부동산': '리츠', '소재': '소재', '에너지': '에너지', '통신': '통신', '기술': '기술'}


def read(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return json.load(f)


def write(path, x):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, path)


# ── 충격 값 ──
def load_factors():
    with open(os.path.join(HERE, 'factors.csv'), encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    return [r['date'] for r in rows], {k: [float(r[k]) if r[k] else None for r in rows] for k in KEYS}


def extend(cal, F, prices):
    """시세 풀로 factors.csv의 뒤를 잇는다. 새 값이 하나라도 이상하면 아무것도 바꾸지 않고 멈춘다."""
    since = (dt.date.fromisoformat(cal[-1]) - dt.timedelta(days=15)).isoformat()
    got = prices.get_daily(list(SYM.values()), since=since, app='whatif')
    S = {k: {r['date']: r['close'] for r in got.get(SYM[k]) or [] if r.get('close')} for k in KEYS}
    new = [d for d in sorted(S['spx']) if d > cal[-1]]
    last = {k: next(v for v in reversed(F[k]) if v is not None) for k in KEYS}
    add = []
    for d in new:
        row = {}
        for k in KEYS:
            past = [x for x in S[k] if x <= d and x >= (dt.date.fromisoformat(d) - dt.timedelta(days=7)).isoformat()]
            if not past:
                raise SystemExit(f'{SYM[k]} {d} 값이 없습니다. 앞 결과를 그대로 둡니다.')
            v = S[k][max(past)]
            jump = abs(v - last[k]) if k == 'rate' else abs(v / last[k] - 1)
            if not v > 0 or jump > (1 if k == 'rate' else .5 if k == 'oil' else .25):
                raise SystemExit(f'{SYM[k]} {d} 값 {v}이(가) 앞 값 {last[k]}에서 너무 멉니다. 앞 결과를 그대로 둡니다.')
            row[k] = last[k] = v
        add.append((d, row))
    for d, row in add:
        cal.append(d)
        for k in KEYS:
            F[k].append(row[k])
    if add:
        with open(os.path.join(HERE, 'factors.csv'), 'a', encoding='utf-8') as f:
            f.writelines(d + ',' + ','.join('%.6g' % row[k] for k in KEYS) + '\n' for d, row in add)
    return len(add)


def change(a, h, diff):
    return [None if i < h or a[i] is None or a[i - h] is None else a[i] - a[i - h] if diff else a[i] / a[i - h] - 1 for i in range(len(a))]


def episodes(d, side, least):
    """가장 큰 변화부터 고르고, 고른 창과 하루라도 겹치면 버린다. 돌려주는 것은 창이 끝난 날의 번호."""
    s = 1 if side == 'up' else -1
    order = sorted((i for i, v in enumerate(d) if v is not None and v * s >= least), key=lambda i: (-d[i] * s, i))
    used, out = set(), []
    for e in order:
        if any(x in used for x in range(e - H + 1, e + 1)):
            continue
        used.update(range(e - H + 1, e + 1))
        out.append(e)
    return sorted(out)


# ── 종목 시세를 미국 거래일에 맞추기 ──
def from_hub(hub, k):
    x = read(hub, 'stock', 'data', 'px', k + '.json')
    s = str(x['d0'])
    d = dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    days = [d.isoformat()]
    for n in x['dd']:
        d += dt.timedelta(days=n)
        days.append(d.isoformat())
    div, adj, D, C, prev = {str(a): b for a, b in x.get('dv', [])}, 1.0, [], [], None
    for day, c in zip(days, x['c']):
        if not c:
            continue
        q = div.get(day.replace('-', ''))
        if q and prev and q / prev < .5:
            adj /= 1 - q / prev
        D.append(day)
        C.append(c * adj)
        prev = c
    return D, C, prev


def align(D, C, cal, us):
    """미국 종목은 그날 종가, 국내 종목은 그 미국 장이 끝난 다음 국내 장의 종가."""
    out = []
    for d in cal:
        j = bisect.bisect_right(D, d) - (1 if us else 0)
        out.append(None if d < D[0] or j < 0 or j >= len(C) or (us and d > D[-1]) else C[j])
    return out


def clip(v):
    return max(-.9, min(2.0, v))


def slope(p, X):
    """5일 수익률의 민감도, 그 오차의 제곱, 민감도로 설명되지 않는 21일 출렁임."""
    T = len(p)
    a = max(STEP, T - LOOK)
    n = sx = sy = sxx = sxy = syy = 0
    for i in range(a, T):
        if p[i] is None or p[i - STEP] is None or X[i] is None:
            continue
        x, y = X[i], clip(p[i] / p[i - STEP] - 1)
        n += 1; sx += x; sy += y; sxx += x * x; sxy += x * y; syy += y * y
    if n < NEED:
        return None
    sxx -= sx * sx / n; sxy -= sx * sy / n; syy -= sy * sy / n
    b = sxy / sxx
    rv = max(syy - b * sxy, 1e-12) / (n - 2)
    return b, rv / sxx * STEP, math.sqrt(rv * H / STEP)


def pull(B, groups):
    """갈래 평균 쪽으로 당기기. 오차가 큰 종목일수록 많이 당겨진다."""
    out = [b and b[0] for b in B]
    by = {}
    for i, g in enumerate(groups):
        if B[i]:
            by.setdefault(g, []).append(i)
    for ids in by.values():
        if len(ids) < 3:
            continue
        b, e = [B[i][0] for i in ids], [B[i][1] for i in ids]
        m = sum(b) / len(b)
        var = sum((x - m) ** 2 for x in b) / len(b)
        w = [1 / (x + var) for x in e]
        mu = sum(x * y for x, y in zip(w, b)) / sum(w)
        t2 = max(sum((x - mu) ** 2 for x in b) / len(b) - sum(e) / len(e), .05 * var + 1e-12)
        for i, x, s in zip(ids, b, e):
            out[i] = (t2 * x + s * mu) / (t2 + s)
    return out


def coming(cal, E, M, since):
    """넓힌 범위를 확인할 사례: since 뒤에 시작했고, 더 큰 창에 자리를 내줄 일이 없게 끝난 지 21거래일이 지난 것."""
    return [(k, e, M[k][e]) for (k, s), ends in E.items() for e in ends if cal[e - H] >= since and e + H < len(cal)]


def score(live, S, Y, G):
    """충격이 시작된 날까지의 자료만으로 셈한 범위에 실제 값이 들어온 비율과 순위 상관(사례마다 같은 무게)."""
    out = []
    for j, (k, e, f) in enumerate(live):
        b = pull(S[j], G)
        mul = 1 + .24 * (min(4, max(1, abs(f) / LEAST[k])) - 1)
        z = [(b[i] * f, Y[j][i], S[j][i][2] * mul * WIDE) for i in range(len(G)) if S[j][i] and Y[j][i] is not None]
        if len(z) >= 20:
            out.append(sum(abs(p - y) <= h for p, y, h in z) / len(z))
    return dict(since=SINCE, n=len(out), cov=sig(sum(out) / len(out), 3) if out else None)


def sig(x, n=4):
    return None if x is None else float(f'%.{n}g' % x)


def run(hub, out):
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    import prices
    cal, F = load_factors()
    pool = prices.pool_dir()
    if pool:
        print('새 거래일', extend(cal, F, prices))
    T = len(cal)
    X = {k: change(F[k], STEP, k == 'rate') for k in KEYS}
    M = {k: change(F[k], H, k == 'rate') for k in KEYS}
    E = {(k, s): episodes(M[k], s, LEAST[k]) for k in KEYS for s in SIDES[k]}

    live = coming(cal, E, M, SINCE)
    LS, LY = [[] for _ in live], [[] for _ in live]

    U = [dict(k=u['k'], n=u['n'], m=u['m'], t=u['t'], g=u.get('g') or '기타') for u in read(hub, 'stock', 'data', 'universe.json')['items'] if u['m'] in ('US', 'KR') and u['t'] in ('stock', 'etf')]
    have = {u['k'] for u in U}
    mem = read(hub, 'ta', 'data', 'members.json')
    sets = {s: mem.get(s) or [] for s in ('sp500', 'ndx100', 'top50')}
    prof = read(hub, 'core', 'data', 'companies', 'us_profile.json')
    P = {r[0]: dict(zip(prof['cols'], r)) for r in prof['rows']}
    for u in U:                                     # 명부에 영문 이름뿐이면 회사 정보 표의 한글 이름으로
        if u['n'].isascii() and u['m'] == 'US' and P.get(u['k'], {}).get('name_ko'):
            u['n'] = P[u['k']]['name_ko']
    if pool:
        names = {r['t']: r for r in read(hub, 'chart', 'db', 'universe.json')['list']}
        for t in sorted(set(sum(sets.values(), [])) - have):
            r, q = P.get(t, {}), names.get(t, {})
            ind = r.get('industry') or ''
            g = '반도체' if 'Semiconductor' in ind else '소프트웨어' if 'Software' in ind else SECTOR.get(r.get('sector') or q.get('sector_ko'), '기타')
            U.append(dict(k=t, n=r.get('name_ko') or r.get('name') or q.get('name') or t, m='US', t='stock', g=g, pool=1))

    rows, B, W, C, late = [], {k: [] for k in KEYS}, {k: [] for k in KEYS}, {x: [] for x in E}, 0
    for u in U:
        if u.get('pool'):
            b = prices.get_daily([u['k']], app='whatif', allow_fetch=False).get(u['k'])
            z = [(r['date'], r.get('adjclose') or r['close'], r['close']) for r in b or [] if r.get('close')]
            if not z:
                late += 1
                continue
            D, V, px = [r[0] for r in z], [r[1] for r in z], z[-1][2]
        else:
            D, V, px = from_hub(hub, u['k'])
        if len(V) < NEED or D[-1] < cal[-15]:
            late += 1
            continue
        us = u['m'] == 'US'
        p = align(D, V, cal, us)
        s = {k: slope(p, X[k]) for k in KEYS}
        if not s['spx']:
            late += 1
            continue
        w = [a * x if a and x else None for a, x in zip(p, F['fx'])] if us else None
        rows.append([u['k'], u['n'], u['m'], u['t'], u['g'], sig(px, 6), D[0][:4]])
        for k in KEYS:
            B[k].append(s[k])
            W[k].append(slope(w, X[k]) if us else None)
        for x, ends in E.items():
            v = [None if p[e] is None or p[e - H] is None else round((p[e] / p[e - H] - 1) * 1000) for e in ends]
            i = next((i for i, y in enumerate(v) if y is not None), len(v))
            C[x].append([i] + v[i:])
        for j, (k, e, _) in enumerate(live):
            a = e - H + 1
            LS[j].append(slope(p[:a], X[k][:a]))
            LY[j].append(None if p[e] is None or p[e - H] is None else p[e] / p[e - H] - 1)
    if len(rows) < 1200:
        raise SystemExit(f'셈한 종목이 {len(rows)}개뿐입니다. 앞 결과를 그대로 둡니다.')

    big = {}
    for r in rows:
        big[tuple(r[2:5])] = big.get(tuple(r[2:5]), 0) + 1
    G = [tuple(r[2:5]) if big[tuple(r[2:5])] >= 5 else (r[2], r[3], '*') for r in rows]
    os.makedirs(out, exist_ok=True)
    for k in KEYS:
        b, bw = pull(B[k], G), pull(W[k], G)
        write(os.path.join(out, k + '.json'), dict(b=[sig(x) for x in b], s=[sig(x and x[2], 3) for x in B[k]], bw=[sig(x) for x in bw], sw=[sig(x and x[2], 3) for x in W[k]]))
        for s in SIDES[k]:
            write(os.path.join(out, f'{k}_{s}.json'), C[k, s])
    now = lambda k: next(v for v in reversed(F[k]) if v is not None)
    eps = {k: {s: [[cal[e - H], cal[e], sig(M[k][e]), None if M['fx'][e] is None else round(M['fx'][e] * 1000), None if M['spx'][e] is None else round(M['spx'][e] * 1000)] for e in E[k, s]] for s in SIDES[k]} for k in KEYS}
    test = read(HERE, 'test.json')
    write(os.path.join(out, 'index.json'), dict(schema='whatif/1', asof=cal[-1], made=dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'), days=H, now={k: sig(now(k), 6) for k in KEYS}, least=LEAST, wide=WIDE, live=score(live, LS, LY, G), test=test, eps=eps, sets=sets, t=rows))
    print('기준', cal[-1], '종목', len(rows), '자료 모자람', late, '사례', {f'{k}_{s}': len(v) for (k, s), v in E.items()})


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('cmd', choices=['run'])
    a.add_argument('--hub', default='.')
    a.add_argument('--out', default='whatif/data')
    a = a.parse_args()
    run(os.path.abspath(a.hub), a.out)
