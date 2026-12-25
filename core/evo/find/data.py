#!/usr/bin/env python3
"""후보 식이 읽을 자료. 날마다의 기록(값 하나)과 과거 시험(긴 줄)이 같은 읽기를 쓴다. 표준 라이브러리만.
날마다: 서버 공동 시세 풀, 없으면 허브 stock/data/px. 새로 받지 않는다.
과거 시험: --fetch면 야후에서 긴 줄을 받아 캐시에 둔다(core/data/prices.py의 함수만 쓴다)."""
import bisect
import csv
import datetime as dt
import glob
import json
import os
import sys
from array import array
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import expr as X  # noqa: E402

YAHOO = {'vix': '^VIX', 'irx': '^IRX', 'usdkrw': 'KRW=X', 'sox': '^SOX', 'ndx': '^NDX', 'ks11': '^KS11'}
LOCAL = {'vix': 'IDX_VIX', 'irx': 'RATE_IRX', 'usdkrw': 'FX_USDKRW', 'sox': 'IDX_SOX', 'ndx': 'IDX_NDX', 'ks11': 'IDX_KS11'}


def local(name, hub=HUB):
    """허브 stock/data/px 한 장 → (날들, 배당 반영 종가, 거래량 없음)"""
    try:
        with open(os.path.join(hub, 'stock/data/px', name + '.json'), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    day, days, c = dt.datetime.strptime(str(d['d0']), '%Y%m%d').date(), [], array('d')
    for i, x in enumerate(d['c']):
        if i:
            day += dt.timedelta(days=d['dd'][i - 1])
        if x:
            days.append(day.isoformat())
            c.append(x)
    for when, v in sorted(d.get('dv') or []):
        k = bisect.bisect_left(days, f'{str(when)[:4]}-{str(when)[4:6]}-{str(when)[6:]}')
        if 0 < k < len(days):
            g = 1 - v / c[k - 1]
            for j in range(k):
                c[j] *= g
    return days, c, None


class Data:
    def __init__(self, hub=HUB, since='2021-06-01', cache=None, fetch=False):
        self.hub, self.since, self.cache, self.fetch, self.got, self.fin = hub, since, cache, fetch, {}, None
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices
        self.P, self.pool = prices, bool(prices.pool_dir())

    def long(self, sym, start):
        """야후 긴 줄. 스무 날 안에 받은 캐시가 있으면 그것"""
        p = os.path.join(self.cache, sym.replace('^', '_').replace('=', '_') + '.csv')
        if not os.path.exists(p) or dt.datetime.now().timestamp() - os.path.getmtime(p) > 20 * 86400:
            rows, _ = self.P.yahoo_daily(sym, dt.date.fromisoformat(start))
            with open(p + '.tmp', 'w', newline='') as f:
                csv.writer(f).writerows([r['date'], repr(r['adjclose']), int(r['volume'] or 0)] for r in rows if r['adjclose'] and r['adjclose'] > 0)
            os.replace(p + '.tmp', p)
        with open(p, newline='') as f:
            R = list(csv.reader(f))
        return [r[0] for r in R], array('d', (float(r[1]) for r in R)), array('d', (float(r[2]) for r in R))

    def warm(self, syms, start):
        """여럿을 함께 받아 캐시에 둔다 → 못 받은 것"""
        os.makedirs(self.cache, exist_ok=True)

        def one(s):
            try:
                self.long(s, start)
            except Exception as e:                       # 한 곳이 막혀도 나머지는 받는다
                return f'{s}: {type(e).__name__}'
        with ThreadPoolExecutor(6) as ex:
            return [x for x in ex.map(one, syms) if x]

    def bars(self, name):
        """name = 식에 쓰는 줄 이름이나 회사 티커 → (날들, 종가, 거래량 또는 None) 또는 None"""
        if name in self.got:
            return self.got[name]
        low = name in X.MARKET
        sym, out = YAHOO.get(name, name.upper()) if low else name, None
        if self.fetch:
            try:
                out = self.long(sym, self.since)
            except Exception:
                out = None
        elif self.pool:
            r = self.P.get_daily([sym], since=self.since, app='evo', allow_fetch=False).get(sym) or []
            r = [x for x in r if x.get('adjclose')]
            if len(r) > 300:
                out = [x['date'] for x in r], array('d', (float(x['adjclose']) for x in r)), array('d', (float(x.get('volume') or 0) for x in r))
        out = out or local(LOCAL.get(name, name.upper()) if low else name, self.hub)
        self.got[name] = out
        return out

    def fund(self, t):
        """공시된 날이 붙은 분기 실적. 공동 풀에 없으면 펀더멘털 저울이 모은 것"""
        if self.fin is None:
            try:
                with open(os.path.join(self.hub, 'stock/data/fund/US_STOCK.json'), encoding='utf-8') as f:
                    self.fin = json.load(f)
            except (OSError, ValueError):
                self.fin = {'t': {}, 'fields': []}
        iso = lambda n: f'{str(n)[:4]}-{str(n)[4:6]}-{str(n)[6:8]}' if n else None  # noqa: E731
        r = self.fin['t'].get(t)
        if r:
            c = self.fin['fields']
            return X.Fund([(iso(q[0]), iso(q[1]), dict(zip(c[2:], q[2:]))) for q in r['q'] if q[1]])
        p = os.path.join(self.hub, 'fund/extra', t + '.json')
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                d = json.load(f)
            c = d['cols']
            return X.Fund([(q[0], q[1], dict(zip(c[4:], q[4:]))) for q in d['rows'] if q[1]])
        return None

    def day_maker(self, t, used, stock=True):
        """한 회사(또는 시장) → 날짜를 주면 그날의 Day를 주는 함수. 시세가 없으면 None"""
        b = self.bars(t)
        if not b:
            return None
        days, c, v = b
        S = {'c': c, 'v': v}
        for s in used:
            if s in X.MARKET:
                o = self.bars(s)
                S[s] = X.align(days, o[0], o[1]) if o else None
        fund = self.fund(t) if stock and set(used) & set(X.ITEMS) else None

        def at(day):
            i = bisect.bisect_right(days, day) - 1
            return X.Day(S, i, fund=fund, today=day) if i >= 0 and X._gap(days[i], day) <= 7 else None
        return at


def members(hub=HUB):
    """과거 시험에 쓰는 회사: 지금 S&P 500과 나스닥100. 지금까지 살아남아 커진 회사들이라 성적이 실제보다 좋게 나온다(back.py가 따로 살핀다)"""
    try:
        with open(os.path.join(hub, 'core/data/index_members.json'), encoding='utf-8') as f:
            d = json.load(f)
        return sorted({t.replace('.', '-') for t in d['sp500'] + d['ndx100']} - {'GOOG', 'FOX', 'NWS'})
    except (OSError, ValueError, KeyError):
        return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(hub, 'fund/extra/*.json')))


def pct_now(value, at, days, today, look=756, step=5):
    """시장 갈래: 오늘 값이 지난 3년 가운데 어디쯤인가(0~1). 닷새마다의 값과 견준다"""
    i = bisect.bisect_right(days, today) - 1
    x = value(at(days[i])) if i >= 0 else None
    old = [value(at(days[j])) for j in range(i - step, max(i - look, -1), -step)]
    old = [y for y in old if y is not None]
    return round((sum(y < x for y in old) + sum(y == x for y in old) / 2) / len(old), 3) if x is not None and len(old) >= 60 else None


def ingredient(D, cand, value, rows, asof):
    """앱이 그날 적은 줄마다 후보의 값 → [값 또는 None]"""
    if cand['track'] == 'record':
        return [value(X.Day({}, 0, field=r)) for r in rows]
    if cand['track'] == 'market':
        at = D.day_maker('spy', value.used, stock=False)
        x = pct_now(value, at, D.bars('spy')[0], asof) if at else None
        return [x] * len(rows)
    memo = {}

    def one(t):
        if t not in memo:
            at = D.day_maker(t, value.used)
            d = at(asof) if at else None
            memo[t] = value(d) if d else None
        return memo[t]
    out = []
    for r in rows:
        v = [x for x in (one(t) for t in r['t']) if x is not None]
        out.append(round(sum(v) / len(v), 6) if v else None)
    return out
