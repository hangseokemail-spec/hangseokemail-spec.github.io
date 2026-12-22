#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국면 규칙 겨루기 — 지금 규칙(챔피언)과 자연선택에서 살아남은 규칙들이 같은 날 같은 반등을 뒤에서 함께 판정한다.
표준 라이브러리만. 규칙은 rivals.json에 태어난 날과 함께 얼려 두고, 그 뒤 날짜로만 채점한다(evo/README.md).
  python3 core/regime/arena.py run --hub . --out regime     → regime/arena.json (주 1회)
today()는 엔진이 날마다 부른다. 이름과 행동은 바꾸지 않는다."""
import argparse, datetime as dt, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engine as E

WORLD = {'^GSPC': '미국', '^N225': '일본', '^GDAXI': '독일', '^FTSE': '영국', '^FCHI': '프랑스', '^HSI': '홍콩', '^KS11': '한국', '^TWII': '대만',
         '^AORD': '호주', '^GSPTSE': '캐나다', '^BSESN': '인도', '^BVSP': '브라질', '^MXX': '멕시코', '^STI': '싱가포르', '^AEX': '네덜란드',
         '^SSMI': '스위스', '^IBEX': '스페인', '^BFX': '벨기에', '^ATX': '오스트리아', '^OMX': '스웨덴', '^KLSE': '말레이시아',
         '^JKSE': '인도네시아', '^NZ50': '뉴질랜드', 'FTSEMIB.MI': '이탈리아', '000001.SS': '중국', 'PSI20.LS': '포르투갈'}
NEED = 10       # 새로 끝난 반등이 이만큼 모이기 전에는 실전 순위를 매기지 않는다


def features(px, ma, st, i, fails):
    """반등 중인 날 i의 지표 22개. i까지의 종가만 본다. 차례는 evo/evo.py의 FE와 같다(세계·미국 지표는 빠짐)."""
    m, P, T, Pi, Ti, a = st[i]; x, k = px[i], i - Ti
    lr = [math.log(px[j] / px[j - 1]) for j in range(i - 249, i + 1)]
    mean = lambda v: sum(v) / len(v)
    sd = lambda v: math.sqrt(max(mean([r * r for r in v]) - mean(v) ** 2, 1e-12))
    avg = lambda n, j: mean(px[j - n + 1:j + 1])
    v, v20, v20b = sd(lr), sd(lr[-20:]), sd(lr[-40:-20])
    s = [math.log(px[j] / px[j - 1]) for j in range(Ti + 1, i + 1)]
    big = [r > 1.25 * v for r in s]
    up, dn = sum(max(r, 0) for r in lr[-14:]) / 14, sum(max(-r, 0) for r in lr[-14:]) / 14
    z = lambda j: math.log(x / px[i - j]) / (v * math.sqrt(j))
    m200 = avg(200, i)
    return [math.log1p(k), math.log1p(i - Pi), 1 - T / P, math.log(x / T) / (v * math.sqrt(max(k, 1))), z(5), z(10), z(20),
            x / avg(50, i) - 1, x / avg(100, i) - 1, x / m200 - 1, avg(50, i) / avg(50, i - 20) - 1, m200 / avg(200, i - 40) - 1,
            math.log(v20 / v), math.log(v20 / v20b), sum(r > 0 for r in s) / len(s), float(sum(big)), float(k > 3 and any(big[3:])),
            min(px[max(Ti + 1, i - 20):i + 1]) / T - 1 if k > 5 else x / T - 1, x / max(px[Ti:i + 1]) - 1, up / (up + dn + 1e-12),
            float(fails), 1 - E.position_prob(x, P, T, ma[i])]


def failures(st, i):
    """이번 하락 국면에서 켜졌다가 저점이 깨진 반등 수"""
    n = 0
    while i > 0 and st[i][0] == 1 and st[i - 1][0] == 1:
        n += st[i][4] == i and st[i - 1][5]
        i -= 1
    return n


def prob(r, f, G, over, frac):
    """규칙 하나가 말하는 '회복선에 먼저 닿을 확률'"""
    if r['kind'] == 'ma200':
        return .8 if over else .4
    if r['kind'] == 'half':
        return .7 if frac > .5 else .3
    b = min(max(f[21], .02), .98); z = r['k'] * math.log(b / (1 - b)) + r['c']
    for j, sh, t, w in r['t']:
        v = min(max((f[j] - G['mu'][j]) / G['sd'][j], -3), 3)
        z += w * (v if sh == 0 else (v > t) - .5 if sh == 1 else (v < t) - .5)
    return 1 / (1 + math.exp(-min(max(z, -30), 30)))


def votes(px, ma, st, i, G):
    f = features(px, ma, st, i, failures(st, i)); _, P, T, *_ = st[i]
    p = {r['id']: prob(r, f, G, px[i] > ma[i], (px[i] - T) / (P - T)) for r in G['rules'] if r['kind'] != 'mean'}
    own = [p[r['id']] for r in G['rules'] if r['kind'] == 'bred']
    for r in G['rules']:
        if r['kind'] == 'mean':
            p[r['id']] = sum(own) / len(own)
    return p


def rules():
    with open(os.path.join(HERE, 'rivals.json'), encoding='utf-8') as f:
        return json.load(f)


def today(px, ma=None, st=None):
    """오늘 규칙마다 바닥 확률(%). 반등 중이 아니면 겨룰 것이 없어 None."""
    ma = ma or E.sma(px, 200); st = st or E.machine(px, ma); i = len(px) - 1
    if i < 260 or st[i][0] == 0 or not st[i][5]:
        return None
    G = rules(); p = votes(px, ma, st, i, G)
    return sorted((dict(id=r['id'], name=r['name'], p=round(100 * p[r['id']])) for r in G['rules']), key=lambda x: -x['p'])


def ends(st):
    """날마다 (결과: 1=회복이 먼저, 0=저점이 먼저, None=아직)"""
    y, nx = [None] * len(st), None
    for i in range(len(st) - 2, -1, -1):
        nx = None if st[i][0] == 0 else 1 if st[i + 1][0] == 0 else 0 if st[i + 1][4] == i + 1 else nx
        y[i] = nx if st[i][0] == 1 else None
    return y


def score(dates, px, G, born):
    """born 뒤의 날만. 반등이 켜진 뒤 n번째 날의 무게 = 1/n(결과를 알아야 정해지는 무게는 쓰지 않는다)."""
    ma = E.sma(px, 200); st = E.machine(px, ma); y = ends(st); acc, n, key, done, live = {}, 0, None, set(), None
    for i in range(260, len(px)):
        if st[i][0] == 0 or not st[i][5]:
            continue
        n = n + 1 if key == st[i][4] else 1; key = st[i][4]
        if dates[i] < born:
            continue
        if y[i] is None:
            live = key; continue
        done.add(key)
        for k, p in votes(px, ma, st, i, G).items():
            a = acc.setdefault(k, [0.0, 0.0]); a[0] += (p - y[i]) ** 2 / n; a[1] += 1 / n
    return acc, len(done), live is not None


def compute(series):
    """series = {티커: (날짜들, 종가들)} → 화면이 읽는 겨루기 표"""
    G = rules(); acc, n, live, seen = {}, 0, [], []
    for t, (d, px) in series.items():
        a, k, on = score(d, px, G, G['born']); n += k; seen.append(WORLD[t])
        if on:
            live.append(WORLD[t])
        for q, (e, w) in a.items():
            b = acc.setdefault(q, [0.0, 0.0]); b[0] += e; b[1] += w
    R = [dict(id=r['id'], name=r['name'], how=r['how'], exam=r['exam'], real=round(100 * (1 - acc[r['id']][0] / acc[r['id']][1]), 1) if n and r['id'] in acc else None) for r in G['rules']]
    R.sort(key=lambda r: -(r['real'] if n >= NEED else r['exam']['score']))
    return dict(born=G['born'], made=dt.datetime.now(E.KST).strftime('%Y-%m-%d %H:%M'), by='real' if n >= NEED else 'exam', need=NEED, done=n, live=live, seen=len(seen),
                missing=[v for k, v in WORLD.items() if v not in seen], tried=G['tried'], study=G['study'], rows=R)


def pull(hub, since='2014-01-01'):
    sys.path.insert(0, os.path.join(hub, 'core', 'data'))
    import prices  # noqa: E402
    out = {}
    for t in WORLD:                                          # 한 나라씩 읽고 종가만 남긴다(메모리)
        b = prices.get_daily([t], since=since, app='regime', allow_fetch=True).get(t) or []
        rows = [(r['date'], float(r['close'])) for r in b if r.get('close')]
        if len(rows) > 700 and (dt.date.today() - dt.date.fromisoformat(rows[-1][0])).days < 15:
            out[t] = ([d for d, _ in rows], [c for _, c in rows])
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument('cmd', choices=['run']); a.add_argument('--hub', default='.'); a.add_argument('--out', default='regime')
    a = a.parse_args(); s = pull(a.hub)
    if len(s) < 15:
        sys.exit(f'겨루기를 채점하지 않음(앞 결과를 그대로 둠): 읽은 나라 {len(s)}곳')
    o = compute(s); p = os.path.join(a.out, 'arena.json')
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(p + '.tmp', p); print('나라', o['seen'], '끝난 반등', o['done'], '진행 중', o['live'], '빠짐', o['missing'])


if __name__ == '__main__':
    main()
