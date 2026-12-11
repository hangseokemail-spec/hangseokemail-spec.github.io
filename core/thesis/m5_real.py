"""M5 다시(동결 전 검수 13 — API 실행기, 2026-12-12): 실제 풀 계열로 빠른 트랙 새 문의 거짓 통과율을 잰다.

- 무관 쌍: 풀의 실제 계열 A·B를 고르고, B를 서로 다른 해(2~8년 전) 구간에서 떼어 와 날짜를 그만큼 앞으로 밀어 A 구간(2년)에 붙인다.
  두 계열은 실제 시간에서 겹치지 않으므로 참 관계가 없다 — 두꺼운 꼬리·변동성 군집·계절성은 실제 자료 그대로.
- 문: gate.py와 같은 가족 p(대리 = gate.Model AR(1) 가우스, **쌍마다 새로 n_surr개 — cache 없음**) + 최대 조합의 앞·뒤 절반 부호 일치.
  다만 변환·시차를 **날짜 기준**으로: 일 계열 변화 28·91일 / 시차 7·28·56일, 어느 한쪽이 월 계열이면 변화 1·3개월(x가 월) / 시차 1·2·3개월.
  수준 변환은 gate와 같이 수준 AR φ≤0.9인 x만.
- 살아 있는 문(gate.py)은 고치지 않는다(동결) — 이 파일은 재기만 한다.

    python3 core/thesis/m5_real.py run [--runs 1000] [--surr 500] [--procs 2] [--out core/thesis/memory/m5.json]
    python3 core/thesis/m5_real.py retest     # gex·mpi 새 문(날짜 기준) 재시험만
"""
import argparse
import datetime as dt
import json
import multiprocessing as mp
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate as G  # noqa: E402
import lines as L  # noqa: E402

ASOF = '2026-12-11'
WIN_D = 730
DAILY_CHG, DAILY_LAG = (28, 91), (7, 28, 56)
MON_CHG, MON_LAG = (30, 91), (30, 61, 91)
CANDS = ['px:MU', 'px:NVDA', 'px:QQQ', 'px:SMH', 'px:TSM', 'px:SPY', 'px:INTC', 'px:AMD', 'px:AVGO', 'px:MSFT', 'px:AAPL',
         'px:GOOGL', 'px:AMZN', 'px:META', 'px:SOXX', 'px:TLT', 'px:GLD', 'px:XLE', 'kospi', 'sqz:gex', 'sqz:dix',
         'fred:DGS10', 'fred:DGS2', 'fred:T10Y2Y', 'fred:BAMLH0A0HYM2', 'fred:VIXCLS', 'fred:DTWEXBGS', 'fred:DCOILWTICO',
         'twse:rev_6223', 'twse:rev_2330', 'twse:rev_2408', 'twse:rev_2382', 'twse:rev_2317', 'twse:rev_2344',
         'customs:8542:ALL', 'customs10:semi:M', 'fred:INDPRO', 'fred:CPIAUCSL', 'fred:UNRATE', 'fred:PAYEMS']


def _d(s):
    return dt.date.fromisoformat(s[:10])


def _iso(d):
    return d.isoformat()


def load_pool(log=print):
    pool = {}
    for n in CANDS:
        try:
            r = L.rows_of(n, ASOF)
        except Exception as e:  # noqa: BLE001
            log(f'  {n}: 읽기 오류 {str(e)[:60]}')
            continue
        r = [(d[:10], float(v)) for d, v in r if v is not None]
        if len(r) < 20:
            continue
        span = (_d(r[-1][0]) - _d(r[0][0])).days
        gaps = sorted((_d(r[i][0]) - _d(r[i - 1][0])).days for i in range(1, len(r)))
        monthly = gaps[len(gaps) // 2] >= 20
        if span < WIN_D * 2 + 365 * 2:   # B를 2년 이상 밀어 붙이려면 최소 약 6년
            log(f'  {n}: 길이 부족({span}일) — 뺌')
            continue
        pool[n] = {'rows': r, 'monthly': monthly, 'diff': L.is_diff(n)}
    return pool


def _last_le(dates, d, lo=0):
    """오름차순 dates에서 d 이하 마지막 위치(없으면 -1)."""
    a, b = lo, len(dates)
    while a < b:
        m = (a + b) // 2
        if dates[m] <= d:
            a = m + 1
        else:
            b = m
    return a - 1


class DatePair:
    """gate.Pair의 날짜 기준판. specs = (방향, 변환, 시차 일, maps[(i, ib, j0, j1)])."""

    def __init__(self, ra, rb, diff_a, diff_b, mon_a, mon_b):
        self.da, self.db = diff_a, diff_b
        self.ma, self.mb = G.Model([v for _, v in ra], diff_a), G.Model([v for _, v in rb], diff_b)
        self.specs = []
        any_mon = mon_a or mon_b
        for x, (rx, ry, mx, monx) in (('a', (ra, rb, self.ma, mon_a)), ('b', (rb, ra, self.mb, mon_b))):
            dx = [_d(d) for d, _ in rx]
            dy = [_d(d) for d, _ in ry]
            chgs = MON_CHG if monx else DAILY_CHG
            lags = MON_LAG if any_mon else DAILY_LAG
            tfs = [('chg', c) for c in chgs] + ([('level', 0)] if mx.mode == 'level' else [])
            for lag in lags:
                step = max(1, lag // 2)
                for tf, c in tfs:
                    out, last_keep = [], None
                    for i, d in enumerate(dx):
                        if tf == 'chg':
                            ib = _last_le(dx, d - dt.timedelta(days=c))
                            if ib < 0 or (dx[ib] - (d - dt.timedelta(days=c))).days < -max(7, c // 3):
                                continue   # 기준 값이 너무 멀면 뺌
                        else:
                            ib = i
                        if last_keep is not None and (d - last_keep).days < step:
                            continue
                        t1 = d + dt.timedelta(days=lag)
                        if not dy or t1 > dy[-1]:
                            continue
                        j0 = _last_le(dy, d)
                        j1 = _last_le(dy, t1)
                        if j0 < 0 or j1 <= j0:
                            continue
                        out.append((i, ib, j0, j1))
                        last_keep = d
                    self.specs.append((x, f'{tf}{c}' if tf == 'chg' else 'level', lag, out))

    def combos(self, va, vb, full=False):
        best, out = 0.0, []
        for x, tf, lag, m in self.specs:
            vx, vy, dx, dy = (va, vb, self.da, self.db) if x == 'a' else (vb, va, self.db, self.da)
            xs, ys = [], []
            for i, ib, j0, j1 in m:
                if tf == 'level':
                    xv = vx[i]
                elif dx:
                    xv = vx[i] - vx[ib]
                else:
                    xv = (vx[i] / vx[ib] - 1) if vx[ib] else None
                yv = (vy[j1] - vy[j0]) if dy else ((vy[j1] / vy[j0] - 1) if vy[j0] else None)
                if xv is None or yv is None:
                    continue
                xs.append(xv)
                ys.append(yv)
            if len(xs) < G.MIN_N:
                continue
            r = G.spearman(xs, ys)
            if r is None:
                continue
            best = max(best, abs(r))
            if full:
                h = len(xs) // 2
                r1 = G.spearman(xs[:h], ys[:h]) if h >= 3 else None
                r2 = G.spearman(xs[h:], ys[h:]) if h >= 3 else None
                out.append({'dir': x, 'tf': tf, 'lag_d': lag, 'n': len(xs), 'rho': round(r, 4),
                            'half1': None if r1 is None else round(r1, 4), 'half2': None if r2 is None else round(r2, 4)})
        return best, out


def test_date(ra, rb, diff_a, diff_b, mon_a, mon_b, n_surr, seed):
    pair = DatePair(ra, rb, diff_a, diff_b, mon_a, mon_b)
    obs, cs = pair.combos([v for _, v in ra], [v for _, v in rb], full=True)
    if not cs:
        return None
    top = max(cs, key=lambda c: abs(c['rho']))
    rnd = random.Random(seed)
    null = []
    for _ in range(n_surr):
        m, _ = pair.combos(pair.ma.sample(rnd), pair.mb.sample(rnd))
        null.append(m)
    null.sort()
    p = G.family_p(obs, null)
    sg = 1 if top['rho'] > 0 else -1
    halves = top['half1'] is not None and top['half2'] is not None and top['half1'] * sg > 0 and top['half2'] * sg > 0
    return {'p': round(p, 4), 'halves': halves, 'max_rho': round(abs(top['rho']), 4), 'top': top, 'n_combos': len(cs),
            'models': [pair.ma.mode, pair.mb.mode]}


def _window(rows, end, days=WIN_D):
    s = _iso(end - dt.timedelta(days=days))
    e = _iso(end)
    return [r for r in rows if s <= r[0] <= e]


def _shift(rows, k_years):
    out = []
    for d, v in rows:
        x = _d(d)
        try:
            y = x.replace(year=x.year + k_years)
        except ValueError:   # 2월 29일
            y = x.replace(year=x.year + k_years, day=28)
        out.append((_iso(y), v))
    return out


def make_pair(pool, rnd):
    names = sorted(pool)
    for _ in range(200):
        a, b = rnd.choice(names), rnd.choice(names)
        A, B = pool[a], pool[b]
        a0, a1 = _d(A['rows'][0][0]), _d(A['rows'][-1][0])
        b0 = _d(B['rows'][0][0])
        k = rnd.randint(2, 8)
        lo = max(a0, b0 + dt.timedelta(days=365 * k)) + dt.timedelta(days=WIN_D + 120)
        hi = min(a1, _d(B['rows'][-1][0]) + dt.timedelta(days=365 * k))
        if lo >= hi:
            continue
        end = lo + dt.timedelta(days=rnd.randint(0, (hi - lo).days))
        ra = _window(A['rows'], end)
        rb = _shift(_window(B['rows'], end.replace(year=end.year - k) if not (end.month == 2 and end.day == 29) else end.replace(year=end.year - k, day=28)), k)
        if len(ra) < 20 or len(rb) < 20:
            continue
        return a, b, k, _iso(end), ra, rb
    return None


def _job(args):
    idx, seed, n_surr = args
    rnd = random.Random(seed * 100003 + idx)
    pr = make_pair(_POOL, rnd)
    if not pr:
        return None
    a, b, k, end, ra, rb = pr
    r = test_date(ra, rb, _POOL[a]['diff'], _POOL[b]['diff'], _POOL[a]['monthly'], _POOL[b]['monthly'], n_surr, seed * 7 + idx)
    if not r:
        return {'a': a, 'b': b, 'k': k, 'end': end, 'p': None}
    return {'a': a, 'b': b, 'k': k, 'end': end, 'p': r['p'], 'halves': r['halves'], 'max_rho': r['max_rho'],
            'tf': r['top']['tf'], 'lag_d': r['top']['lag_d'], 'mon': [_POOL[a]['monthly'], _POOL[b]['monthly']]}


_POOL = {}


def run(runs, n_surr, procs, seed, log):
    global _POOL
    _POOL = load_pool(log)
    log(f'풀 {len(_POOL)}계열: ' + ', '.join(f'{n}{"(월)" if v["monthly"] else ""}' for n, v in sorted(_POOL.items())))
    t0 = time.time()
    res = []
    with mp.Pool(procs) as pl:
        for i, r in enumerate(pl.imap_unordered(_job, [(i, seed, n_surr) for i in range(runs)], chunksize=4)):
            if r:
                res.append(r)
            if (i + 1) % 50 == 0:
                ok = [x for x in res if x.get('p') is not None]
                fp = sum(1 for x in ok if x['p'] <= G.P_SHADOW and x['halves'])
                log(f'  {i + 1}/{runs} — 그림자 통과 {fp}/{len(ok)}, {time.time() - t0:.0f}초')
    ok = [x for x in res if x.get('p') is not None]
    n = len(ok)

    def rate(th, need_halves=True, sub=None):
        s = [x for x in ok if sub is None or sub(x)]
        if not s:
            return None
        return round(sum(1 for x in s if x['p'] <= th and (x['halves'] or not need_halves)) / len(s), 4)
    out = {'runs': n, 'n_surr': n_surr, 'seed': seed, 'sec': round(time.time() - t0, 1), 'pool': sorted(_POOL),
           'shadow_pass_p0.09': rate(0.09), 'shadow_pass_p0.10': rate(0.10), 'shadow_pass_p0.07': rate(0.07),
           'formal_p0.05_halves': rate(0.05), 'p_le_0.09_only': rate(0.09, False),
           'by_kind': {'일×일': {'n': sum(1 for x in ok if not any(x['mon'])), 'pass_0.09': rate(0.09, sub=lambda x: not any(x['mon']))},
                       '월 낌': {'n': sum(1 for x in ok if any(x['mon'])), 'pass_0.09': rate(0.09, sub=lambda x: any(x['mon']))}},
           'passed': [x for x in ok if x['p'] <= 0.10 and x['halves']][:60]}
    return out


RETEST = [('sqz:gex', 'px:QQQ'), ('sqz:gex', 'px:SPY'), ('sqz:gex', 'px:NVDA'), ('sqz:gex', 'px:SMH'),
          ('twse:rev_6223', 'px:MU'), ('twse:rev_6223', 'px:SMH'), ('twse:rev_6223', 'px:INTC')]


def retest(n_surr, log):
    out = []
    for a, b in RETEST:
        ra, rb = L.rows_of(a, ASOF), L.rows_of(b, ASOF)
        if not ra or not rb:
            out.append({'a': a, 'b': b, 'verdict': '자료 없음'})
            continue
        end = min(_d(ra[-1][0]), _d(rb[-1][0]))
        ra, rb = _window([(d[:10], float(v)) for d, v in ra], end), _window([(d[:10], float(v)) for d, v in rb], end)

        def mon(r):
            g = sorted((_d(r[i][0]) - _d(r[i - 1][0])).days for i in range(1, len(r)))
            return g[len(g) // 2] >= 20
        r = test_date(ra, rb, L.is_diff(a), L.is_diff(b), mon(ra), mon(rb), n_surr, 20261212)
        if not r:
            out.append({'a': a, 'b': b, 'verdict': '표본 부족'})
            continue
        v = '통과' if (r['p'] <= G.P_SHADOW and r['halves']) else '탈락'
        x, y = (a, b) if r['top']['dir'] == 'a' else (b, a)
        out.append({'a': a, 'b': b, 'verdict': v, 'p': r['p'], 'halves': r['halves'], 'max_rho': r['max_rho'],
                    'top': f'{x}→{y} {r["top"]["tf"]} 시차 {r["top"]["lag_d"]}일 ρ={r["top"]["rho"]} (n={r["top"]["n"]})',
                    'p_le_0.07': r['p'] <= 0.07})
        log(f'  {a}~{b}: {out[-1]}')
    return out


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--runs', type=int, default=1000)
    r.add_argument('--surr', type=int, default=500)
    r.add_argument('--procs', type=int, default=2)
    r.add_argument('--seed', type=int, default=12)
    r.add_argument('--out')
    t = sub.add_parser('retest')
    t.add_argument('--surr', type=int, default=500)
    x = ap.parse_args()
    log = lambda s: print(s, file=sys.stderr, flush=True)  # noqa: E731
    if x.cmd == 'retest':
        print(json.dumps(retest(x.surr, log), ensure_ascii=False, indent=1))
        return
    res = run(x.runs, x.surr, x.procs, x.seed, log)
    print(json.dumps({k: v for k, v in res.items() if k != 'passed'}, ensure_ascii=False))
    if x.out:
        json.dump(res, open(x.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
