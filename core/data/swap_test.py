#!/usr/bin/env python3
"""예비 시세로 바꿔도 앱의 답이 같은가. 미국 일봉(야후)이 막히는 날을 달마다 한 번 미리 겪어 본다(노선도 점검, 2026-12-25).

  python3 core/data/swap_test.py run --hub . --src alpaca     # 서버: 받아 둔 예비 시세로. 결과 core/data/swap/<원천>.json, 한 줄은 log.jsonl
  python3 core/data/swap_test.py run --hub . --demo alpaca    # 서버 밖: 지어낸 예비 시세로 프로그램만 확인(결과에 demo가 붙고 log에는 안 남음)
    --demo alpaca = 종가가 야후와 같음(배당 보정만 다름) · --demo kiwoom = 키움이 실제로 어긋난 만큼(us.json) 흔듦

최근 20거래일의 종가를 예비 원천 값으로 갈아 끼우고, 앱이 쓰는 판정 함수를 그대로 불러 날마다 답을 견준다.
  시장국면 core/regime/engine.py · 판단 기준 core/criteria/engine/judge.py · 타점 ta/rules.py · 차트 chart/tools(모델) · 저울 fund/engine/engine.py
두 가지로 갈아 끼운다. raw = 받은 체결가를 그대로 이어 붙임(그 20일의 배당과 분할을 모르는 판), fixed = 배당과 분할을 야후처럼 맞춘 판.
raw만 답이 다르면 보정 탓이고, fixed도 다르면 종가 탓이다.
원천은 부르지 않는다. 서버가 이미 받아 둔 파일(<원천 자리>/<날짜>/us_daily.json)만 읽고, 야후로 나가는 길도 막는다. 앱의 파일은 쓰지 않는다.
"""
import argparse
import collections
import contextlib
import datetime as dt
import functools
import glob
import json
import math
import os
import random
import statistics
import struct
import sys
import tempfile
import time
import traceback
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import prices as P  # noqa: E402

N = 20                       # 견주는 거래일
SAME = 1e-5                  # 이보다 작은 종가 차이는 까닭을 가를 때 반올림으로 본다(답은 작은 차이도 다시 셈한다)
BASIS = {'alpaca': 'raw', 'kiwoom': None}   # 원천이 종가를 적는 방식. raw 그날 체결가(core/data/alpaca.py adjustment=raw), split 받은 날까지의 분할을 반영, None 모름(키움 usa06012 규격에 보정 칸 설명이 없음)
BIG = 0.2                    # 종가가 20% 넘게 다르면 값이 아니라 자료 잘못(분할·엉뚱한 종목) — 갈아 끼우되 따로 적는다
APPS = {'regime': '시장국면', 'criteria': '판단 기준', 'ta': '타점', 'chart': '차트', 'fund': '저울'}
MODES = ('base', 'raw', 'fixed')


def _no_fetch(*a, **k):
    raise RuntimeError('이 시험은 원천을 부르지 않습니다')


@contextlib.contextmanager
def offline():
    """이 안에서만 원천으로 나가는 길을 막고, 풀의 빠짐 기록을 늘리지 않는다. 나가면 되돌린다."""
    new = {'yahoo_daily': _no_fetch, 'yahoo_spark': _no_fetch, 'http_json': _no_fetch, '_miss_log': lambda *a, **k: None}
    old = {k: getattr(P, k) for k in new}
    try:
        for k, f in new.items():
            setattr(P, k, f)
        yield
    finally:
        for k, f in old.items():
            setattr(P, k, f)


def jload(p, default=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


# ───────────── 지금 쓰는 시세(야후) ─────────────
def tail_bars(path, n=60):
    """풀 CSV의 끝 n줄. 40년치를 다 읽지 않는다."""
    try:
        with open(path, 'rb') as f:
            head = f.readline().decode().strip().split(',')
            top, at = f.tell(), f.seek(0, 2) - 160 * n
            f.seek(max(top, at - 1))
            if at > top:
                f.readline()                     # 줄 가운데로 왔을 때만 잘린 앞 조각을 버린다
            lines = f.read().decode().splitlines()
    except OSError:
        return []
    out = []
    for x in lines[-n:]:
        r = dict(zip(head, x.split(',')))
        num = lambda k: float(r[k]) if r.get(k) else 0.0
        if r.get('close'):
            out.append((r['date'], num('close'), num('div'), num('split'), num('adjclose') or num('close')))
    return out


def px_series(path):
    """stock/data/px 한 파일 → [(날짜, 종가, 배당, 분할)]. 분할은 이미 반영돼 있고 따로 적혀 있지 않다."""
    j = jload(path)
    if not j:
        return []
    iso = lambda a: dt.date(int(str(a)[:4]), int(str(a)[4:6]), int(str(a)[6:]))
    d, ds = iso(j['d0']), []
    ds.append(d)
    for k in j['dd']:
        d += dt.timedelta(days=k)
        ds.append(d)
    dv = collections.defaultdict(float)
    for a, v in j.get('dv') or []:
        dv[iso(a)] += v
    return [(x.isoformat(), c, dv.get(x, 0.0), 0.0) for x, c in zip(ds, j['c']) if c]


def with_adj(rows):
    """배당으로 조정가를 만들어 붙인다. 야후와 같은 식: 배당락 앞의 값에 (1 - 배당 ÷ 전날 종가)를 곱한다."""
    out, k = [], 1.0
    for i in range(len(rows) - 1, -1, -1):
        d, c, dv, sp = rows[i][:4]
        out.append((d, c, dv, sp, c * k))
        if dv and i:
            k *= 1 - dv / rows[i - 1][1]
    return out[::-1]


def base_rows(hub, sym, pool):
    """갈아 끼울 구간의 기준값 [(날짜, 종가, 배당, 분할, 조정가)]. 풀이 없으면(서버 밖) 허브에 올라온 종가. 돌려줌 (줄, 배당을 아는가)"""
    if pool:
        return tail_bars(os.path.join(pool, 'bars', P.fname(sym) + '.csv')), True
    name = 'IDX_' + sym[1:] if sym.startswith('^') else sym
    r = px_series(os.path.join(hub, 'stock', 'data', 'px', name + '.json'))[-60:]
    if r:
        return with_adj(r), True
    c = (jload(os.path.join(hub, 'chart', 'data', 't', sym.replace('^', '') + '.json')) or {}).get('chart')
    return ([(d, v, 0.0, 0.0, v) for d, v in zip(c['t'], c['c']) if v][-60:] if c else []), False


# ───────────── 예비 시세 ─────────────
def alt_closes(root, since):
    """받아 둔 날짜 폴더를 옛것부터 읽어 {종목: {날짜: [(받은 날, 종가), …]}}. 받은 날(한국 날짜 폴더)은 분할과 배당이 이미 반영됐을 수 있는지 가르는 데 쓴다."""
    out, files = {}, []
    for p in sorted(glob.glob(os.path.join(root, '20??-??-??', 'us_daily.json'))):
        if os.path.basename(os.path.dirname(p)) < since:
            continue
        j = jload(p)
        if not j or not j.get('syms'):
            continue
        files.append(os.path.basename(os.path.dirname(p)))
        for s, rows in j['syms'].items():
            for r in rows or []:
                if r and len(r) > 4 and isinstance(r[4], (int, float)) and math.isfinite(r[4]) and r[4] > 0:
                    out.setdefault(s, {}).setdefault(r[0], []).append((files[-1], float(r[4])))
    return out, files


def on_basis(recs, d, ev, basis):
    """받은 종가를 지금 기준(뒤에 일어난 분할을 모두 반영)으로. 돌려줌 (종가, 그 값에 아직 반영되지 않은 분할의 곱). 보정 방식을 몰라 가를 수 없으면 None.
    ev = 그날 뒤의 [(날짜, 분할)] — 배당만 있는 날은 분할 1. 폴더 날짜는 한국 날짜라, x일에 받은 값은 미국 x일 장이 열리기 전 것이다."""
    if not recs:
        return None
    if basis is None:                            # 방식을 모르면 다음 배당·분할보다 먼저 받은 값만 쓴다. 그때 값은 어느 방식이든 체결가다
        recs = [x for x in recs if not ev or x[0] <= ev[0][0]]
        if not recs:
            return None
    got, c = recs[-1]
    late = math.prod(sp for x, sp in ev if basis != 'split' or got <= x)
    return c / late, late


def basis_of(src, demo=False):
    """원천이 종가를 적는 방식. 지어낸 시세는 기준 종가를 그대로 옮겨 split. BASIS에 적지 않은 원천은 모름(None) — 짐작하지 않고, 분할·배당 뒤에 받은 값은 바꾸지 않는다"""
    return 'split' if demo else BASIS.get(src)


def same_px(a, c):
    """야후는 종가를 32비트 실수로 주고 풀은 소수 여섯째 자리까지 적는다(354.07 → 354.070007). 그렇게 적으면 똑같아지는 두 값인가"""
    return abs(a - c) < 5e-7 or round(struct.unpack('f', struct.pack('f', a))[0], 6) == round(c, 6)


def patch_of(rows, alt, window, basis='raw', unknown=None):
    """한 종목의 갈아 끼울 값. {날짜: (e, pc, pa)} — e 종가 비율(예비÷야후), pc 분할을 모를 때 종가에 더 곱할 값, pa 배당까지 모를 때 조정가에 더 곱할 값.
    구간 앞 마지막 날의 보정을 그대로 끌고 가는 것이 '보정을 모르는 판'이다. 보정 방식을 몰라 못 쓴 날은 unknown에 적는다."""
    out, div, prev = {}, 1.0, None
    ev = [(r[0], r[3] or 1.0) for r in rows if r[2] or r[3]]     # 구간 뒤의 분할도 기준 종가에는 이미 들어 있다
    rows = [r for r in rows if r[0] <= window[-1]]
    have, run, val = {r[0] for r in rows}, [], {}
    for d in reversed(window):                   # 중간에 빈 날이 있으면 그 뒤부터만 — 두 원천이 하루씩 섞인 판은 만들지 않는다
        if d not in have or not alt.get(d):
            break
        val[d] = on_basis(alt[d], d, [x for x in ev if x[0] > d], basis)
        if val[d] is None:
            if unknown is not None:
                unknown.append(d)
            break
        run.append(d)
    if not run:
        return {}
    window = run[::-1]
    whole = math.prod(sp for d, sp in ev if d >= window[0])      # 구간 앞의 값이 아직 모르는 분할
    for d, c, dv in (r[:3] for r in rows):
        if d >= window[0]:
            if dv and prev:
                div *= 1 - dv / prev
            if d in val:
                a, late = val[d]
                pc = late / whole
                out[d] = (1.0 if same_px(a, c) else a / c, pc, div * pc)
        prev = c
    return out


def demo_root(kind, base, window, hub, tmp):
    """지어낸 예비 시세. 진짜와 같은 모양의 폴더를 만들어 같은 길로 읽힌다."""
    syms, rnd, sd = {}, random.Random(20261225), 0.0
    names = [s for s in base if not s.startswith('^')]
    if kind == 'kiwoom':
        k = ((jload(os.path.join(hub, 'core', 'data', 'kiwoom', 'us.json')) or {}).get('summary') or {}).get('us_daily') or {}
        miss = 1 - (k.get('match_rate') or 0.608)                                 # 0.2% 넘게 어긋난 비율이 이만큼 되는 정규분포
        sd = 0.002 / statistics.NormalDist().inv_cdf(1 - miss / 2)
        t100 = jload(os.path.join(hub, 'chart', 'db', 'universe.json'), {}).get('list', [])
        keep = {x['t'] for x in t100 if x.get('top100')} | {'SPY', 'QQQ', 'SMH'}
        names = [s for s in names if s in keep]
    for s in names:
        syms[s] = [[r[0], None, None, None, round(r[1] * math.exp(rnd.gauss(0, sd)) if sd else r[1], 4), None] for r in base[s] if r[0] in window]
    d = os.path.join(tmp, (dt.date.fromisoformat(window[-1]) + dt.timedelta(days=1)).isoformat())
    os.makedirs(d)
    with open(os.path.join(d, 'us_daily.json'), 'w', encoding='utf-8') as f:
        json.dump({'feed': 'demo', 'rows': 'd,o,h,l,c,v', 'syms': syms}, f)
    return tmp, round(sd * 100, 3)


# ───────────── 앱마다 답 내기 ─────────────
def _half(v):
    """적힌 값들의 반올림 오차(소수 둘째 자리까지면 0.005). 넷째 자리가 넘으면 반올림하지 않은 값"""
    n = max(len(repr(round(float(x), 9)).partition('.')[2]) for x in v)
    return .5 * 10 ** -max(2, n) if n <= 4 else 0.0


class Swap:
    """한 판(base·raw·fixed)의 곱할 값"""

    def __init__(self, patch, mode):
        self.p, self.mode, self.off, self.fit = dict(patch), mode, {}, set()

    def check(self, s, app, adj=False):
        """앱이 읽은 종가 {날짜: 값}가 갈아 끼울 때 기준으로 삼은 종가와 같은가. 하루라도 다르면 그 종목은 바꾸지 않고 '비교 못 함'에 적는다.
        adj = 배당까지 반영한 값을 읽는 앱. 마지막 봉을 1로 맞추는지는 앱마다 달라 전체 배수는 빼고 본다."""
        ref = {r[0]: r[4 if adj else 1] for r in self.p.get('_base', {}).get(s, ())}
        days = [d for d in self.p.get(s, {}) if app.get(d) and ref.get(d)]
        if not days:
            return
        k = statistics.median(app[d] / ref[d] for d in days) if adj else 1.0
        slack = max(_half([app[d] for d in days]), _half([ref[d] for d in days])) * (3 if adj else 1)      # 조정가는 배당 비율과 배수도 반올림한 값에서 나온다
        bad = {d: round((app[d] / ref[d] / k - 1) * 100, 3) for d in days if abs(app[d] - ref[d] * k) > slack + 5.1e-6 * app[d]}       # 뒤의 값은 여섯 자리 숫자로 줄여 적는 파일(stock/data/px)의 반올림
        if bad:
            self.off[s] = {'days': sorted(self.p[s]), 'bad': bad}
            del self.p[s]
        elif s not in self.fit:                  # 앱이 읽은 값에 곱해서 예비 종가가 정확히 나오게 비율을 앱의 값 기준으로 옮긴다
            self.fit.add(s)
            self.p[s] = {d: x if x[0] == 1 or d not in days else (x[0] * ref[d] * k / app[d], *x[1:]) for d, x in self.p[s].items()}

    def close(self, s, d):                        # 배당을 넣지 않은 종가
        x = self.p.get(s, {}).get(d) if self.mode != 'base' else None
        return 1.0 if x is None else x[0] * (x[1] if self.mode == 'raw' else 1)

    def adj(self, s, d):                          # (종가 비율, 시고저까지 함께 옮길 보정 비율)
        x = self.p.get(s, {}).get(d) if self.mode != 'base' else None
        return (1.0, 1.0) if x is None else (x[0], x[2] if self.mode == 'raw' else 1.0)

    def knows_div(self, s, d):
        return self.mode != 'raw' or d not in self.p.get(s, {})


def ans_regime(hub, sw, days, pool, patch):
    sys.path.insert(0, os.path.join(hub, 'core', 'regime'))
    import engine as E
    if pool:
        spx, data, _ = E.from_pool(hub)
    else:                                         # 서버 밖: 허브 종가와 배당으로 총수익 값을 만든다. 금리차와 실업수당은 공동 지표 장부가 없어 비어 있다
        def tr(s):
            out, k, prev = [], 1.0, None
            for d, c, dv, _ in px_series(os.path.join(hub, 'stock', 'data', 'px', s + '.json')):
                k /= 1 - dv / prev if prev else 1       # 야후 조정가와 같은 식이라야 patch_of가 배당을 뺄 때 딱 맞는다
                out.append((d, c * k))
                prev = c
            return out
        spx = [(r[0], r[1]) for r in px_series(os.path.join(hub, 'stock', 'data', 'px', 'IDX_GSPC.json'))]
        data = dict(HYG=tr('HYG'), IEF=tr('IEF'), T10Y3M=[], ICSA=[])
    sw.check('^GSPC', dict(spx))
    for s in ('HYG', 'IEF'):
        sw.check(s, dict(data[s]), adj=True)
    spx = E.clean([(d, c * sw.close('^GSPC', d)) for d, c in spx])
    for s in ('HYG', 'IEF'):
        data[s] = [(d, c * math.prod(sw.adj(s, d))) for d, c in data[s]]
    data = {k: E.clean(v, k != 'T10Y3M') for k, v in data.items()}
    out = {}
    for d in days:
        x = [r for r in spx if r[0] <= d]
        bad = E.check_bars(x)
        if bad or not x or x[-1][0] != d:
            out['S&P 500', d] = f'판정 안 함: {bad or "종가 없음"}'
            continue
        now = dt.datetime.fromisoformat(d + 'T07:00:00+09:00') + dt.timedelta(days=1)
        o = E.build([r[0] for r in x], [r[1] for r in x], E.known(data, d), None, now)
        out['S&P 500', d] = f"{o['label']} · 새 돈 {o['stance']['entry']} · 가진 것 {o['stance']['holder']} · 경보 {o['n_alarm']}"
    return out


def ans_criteria(hub, sw, days, pool, patch):
    sys.path.insert(0, os.path.join(hub, 'core', 'criteria', 'engine'))
    import judge as J
    import port_v2 as V
    j0, v0 = J.load_px, V.load
    ysym = lambda t: '^' + t[4:] if t.startswith('IDX_') else t

    def load_px(t, px=J.PX):
        m = j0(t, px)
        sw.check(ysym(t), {d.isoformat(): c for d, c in (m or {}).items()})
        return m and {d: c * sw.close(ysym(t), d.isoformat()) for d, c in m.items()}

    def load(t, px=V.PX):
        m, dv = v0(t, px)
        sw.check(ysym(t), {d.isoformat(): c for d, c in (m or {}).items()})
        return m and {d: c * sw.close(ysym(t), d.isoformat()) for d, c in m.items()}, {d: v for d, v in dv.items() if sw.knows_div(ysym(t), d.isoformat())}
    J.load_px, V.load = functools.lru_cache(None)(load_px), functools.lru_cache(None)(load)
    out = {}
    for d in days:
        o = J.judge(d)
        if o['asof'] != d:
            continue
        v = o['v2']
        out['포트 축', d] = ' · '.join(f"{k} {x['단계']}" for k, x in v['축'].items())
        out['회전 자리', d] = ' '.join(sorted(v['판']['held']))
        out['주문', d] = ' / '.join(f"{x['asset']} {x['act']}" for x in o['주문'] if x['kind'] != '맞춤') or '없음'
        out['분위기·국면', d] = f"{o['mood']} · 대세 하락 {o['국면']['B2 대세 하락']} · 위기 {o['국면']['C1 위기']} · 1단 {o['QQQ 3단']['1단 경계(전체)']}"
        out['테마 울림', d] = ' '.join(sorted(x['테마'].replace(' ', '') for x in o['테마'] if x['반등 울림(오늘)'] or x['돌파(오늘)'])) or '없음'
    return out


def ans_ta(hub, sw, days, pool, patch):
    os.environ['RUNNER_HUB'] = hub
    sys.path.insert(0, os.path.join(hub, 'ta'))
    import data as D
    import engine as E
    import rules as R
    D.POOL_ONLY = True
    out = {}
    for t in E.universe():
        try:
            b = D.bars(t)
        except RuntimeError:                      # 풀에 없어 야후로 나가려던 종목
            b = None
        if not b:
            continue
        sw.check(t, dict(zip(b['date'], b['close'])), adj=True)
        c = [v * math.prod(sw.adj(t, d)) for d, v in zip(b['date'], b['close'])]
        if len(c) < R.MIN_BARS:
            continue
        st, at = R.states(c), {d: i for i, d in enumerate(b['date'])}
        for d in days:
            i = at.get(d)
            if i is None or st[i] is None:
                continue
            w = c[:i + 1]
            out[t, d] = '판정 안 함' if len(set(w[-60:])) < 10 or R.vol60(w) < 0.003 else st[i]
    return out


def ans_chart(hub, sw, days, pool, patch):
    sys.path.insert(0, os.path.join(hub, 'chart', 'tools'))
    import numpy as np
    import pandas as pd
    import engine as E
    import features as F
    import model as M
    px, f0 = os.path.join(os.environ.get('RUNNER_CACHE') or '/srv/seoks/cache', 'chart_px'), F.load_px

    def read(t):
        if os.path.exists(os.path.join(px, t.replace('^', '') + '.csv')):
            df = f0(px, t)
            return df if df is None else df[df.index <= days[-1]]
        if t == '^VIX':
            r = px_series(os.path.join(hub, 'stock', 'data', 'px', 'IDX_VIX.json'))[-420:]
            c = pd.Series([x[1] for x in r], index=pd.DatetimeIndex([x[0] for x in r], name='date'))
            return pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=0.0)) if len(c) else None
        c = (jload(os.path.join(hub, 'chart', 'data', 't', t + '.json')) or {}).get('chart')
        return c and pd.DataFrame(dict(open=c['o'], high=c['h'], low=c['l'], close=c['c'], volume=c['v']), index=pd.DatetimeIndex(c['t'], name='date')).astype(float)

    @functools.lru_cache(None)
    def one(t):
        df = read(t)
        if df is None or t not in patch:
            return df
        sw.check(t, {d.date().isoformat(): float(c) for d, c in df.close.iloc[-N - 5:].items()}, adj=True)
        if sw.mode == 'base':
            return df
        for d in df.index[-N - 5:]:
            e, q = sw.adj(t, d.date().isoformat())
            if e == q == 1:
                continue
            df.loc[d, ['open', 'high', 'low', 'close']] *= q
            c = df.loc[d, 'close'] = df.loc[d, 'close'] * e
            df.loc[d, 'high'], df.loc[d, 'low'] = max(df.loc[d, 'high'], c), min(df.loc[d, 'low'], c)
        return df

    def load_px(px_dir, t, raw=False):
        df = one(t)
        return None if df is None else df.copy()
    F.load_px = load_px
    uni = jload(os.path.join(hub, 'chart', 'db', 'universe.json'))['list']
    d, _ = F.build('', uni, dates=f'last:{len(days)}', min_bars=60)
    models, meta = M.load()
    d['dec'] = np.searchsorted(meta['calibration']['up20']['cuts'], models['up20'].predict(d[M.FEATS]), side='right') + 1
    out = {}
    for t, g in d.groupby('t', sort=False):
        c = one(t).close
        r12, r1 = c / c.shift(252) - 1, c / c.shift(21) - 1
        for day, dec in zip(g.date, g.dec):
            a, b = r12.get(day), r1.get(day)
            down = E.phase_of(E.state4(None if a is None or a != a else a, None if b is None or b != b else b), None)[0] == '하락 추세'
            if day.date().isoformat() in days:
                out[t, day.date().isoformat()] = str(M.verdict_from(np.array([dec]), np.array([down]))[0])
    return out


def ans_fund(hub, sw, days, pool, patch):
    """값만 바꾼다. 재무는 오늘 것이라 지난날의 답 그대로는 아니다. 종가가 똑같은 칸은 답도 같으므로 셈하지 않는다. 아주 작은 차이는 셈한다."""
    os.environ.setdefault('HUB', hub)
    sys.path.insert(0, os.path.join(hub, 'fund', 'engine'))
    import engine as E
    import pool as FP
    L, out = E.library(), {}
    for t in FP.screen()[0]:
        base = dict((r[0], r[1]) for r in patch.get('_base', {}).get(t, ()))
        for d in days:
            x = patch.get(t, {}).get(d)
            if d not in base or (x is None or x[0] == 1) and d != days[-1]:
                continue
            o = E.analyze(t, price=base[d] * (x[0] if x and sw.mode != 'base' else 1), lib=L)
            if o.get('status') != 'unsupported':
                out[t, d] = f"{o.get('entry') or '판정 안 함'} · {o.get('holder') or '-'}"
    return out


def work(a):
    app, mode, hub, patch, days, pool = a
    t0 = time.time()
    sw = Swap(patch, mode)
    try:
        with offline():
            r = globals()['ans_' + app](hub, sw, days, pool, patch)
        return app, mode, r, round(time.time() - t0), None, sw.off
    except Exception as e:  # noqa: BLE001 — 한 앱이 죽어도 나머지는 견준다. 결과에 남긴다
        traceback.print_exc()
        return app, mode, {}, round(time.time() - t0), type(e).__name__, sw.off   # 결과는 공개 폴더에 남는다. 오류의 글은 화면(실행 기록)에만


# ───────────── 견주기 ─────────────
MARKET = ['SPY', 'XLK', 'XLF', 'XLV', 'XLY', 'XLP', 'XLE', 'XLI', 'XLB', 'XLU', 'XLRE', 'XLC', '^VIX', 'HYG', 'IEF', 'RSP', 'IWM', 'QQQ']   # chart/tools/fetch.py MARKET과 같게


def live_answers(hub, app):
    """지금 화면에 나가 있는 답 — 기준 판이 진짜 앱과 같은지 확인하는 데만 쓴다. (기준일, {이름: 답})"""
    if app == 'ta':
        j = jload(os.path.join(hub, 'ta', 'data', 'index.json')) or {}
        i = {c: n for n, c in enumerate(j.get('cols') or [])}
        return j.get('asof'), {r[i['t']]: r[i['state']] for r in j.get('rows') or []}
    if app == 'chart':
        j = jload(os.path.join(hub, 'chart', 'data', 'index.json')) or {}
        return j.get('asof'), {r['t']: r.get('mv') for r in j.get('list') or [] if not r.get('old')}
    if app == 'fund':
        j = jload(os.path.join(hub, 'fund', 'list.json')) or {}
        return (jload(os.path.join(hub, 'fund', 'index.json')) or {}).get('price_d'), {r['ticker']: f"{r['entry']} · {r['holder']}" for r in j.get('rows') or [] if r.get('entry')}
    if app == 'regime':
        j = jload(os.path.join(hub, 'regime', 'verdict.json')) or {}
        return j.get('asof'), {'S&P 500': f"{j.get('label')} · 새 돈 {(j.get('stance') or {}).get('entry')} · 가진 것 {(j.get('stance') or {}).get('holder')} · 경보 {j.get('n_alarm')}"}
    j = jload(os.path.join(hub, 'core', 'criteria', 'state.json')) or {}
    v = j.get('v2') or {}
    return j.get('asof'), {'포트 축': ' · '.join(f"{k} {x['단계']}" for k, x in (v.get('축') or {}).items()), '회전 자리': ' '.join(sorted((v.get('판') or {}).get('held') or []))}


def why(app, key, day, patch, events, raw_only, feed):
    """답이 달라진 까닭 한 줄"""
    if raw_only:
        ev = lambda S: [f'{x} {d[5:]} {k}' for x in S if x in patch for d, k in events.get(x, []) if d in patch[x] and d <= day]
        own, mk = ev([key]), sorted(ev(feed), key=lambda x: x.split()[1], reverse=True)     # 가까운 날부터
        if own:
            return 'adjust', '이 종목의 배당·분할이 빠짐: ' + ', '.join(own)
        return 'adjust_peers', '함께 재는 종목이나 시장 값에서 배당·분할이 빠짐' + (f": {', '.join(mk[:5])}" + (f' 등 {len(mk)}건' if len(mk) > 5 else '') if mk else '')
    m = {d: x[0] - 1 for d, x in patch.get(key, {}).items() if d <= day}
    if m and max(map(abs, m.values())) >= (SAME if feed else 1e-12):      # 함께 재는 것이 없는 앱(타점·저울)은 아주 작은 차이도 제 종가 탓이다
        d = max(m, key=lambda k: abs(m[k]))
        return 'close', f'종가가 다름: 그날 {m.get(day, 0) * 100:+.2f}%, 가장 크게 {d} {m[d] * 100:+.2f}%' + ('(반올림보다 작음)' if abs(m[d]) < SAME else '')
    return 'peers', '이 종목의 종가는 같고, 함께 재는 종목이나 시장 값이 다름'


def compare(app, A, patch, events, days, hub, feed, off=()):
    B, out = A['base'], []
    n = len(B)
    lost = {m: sorted({k[0] for k in B if k not in A[m]}) for m in ('raw', 'fixed')}
    last, void, nocmp, checked, gone = days[-1], 0, 0, 0, collections.Counter()
    dead = lambda v: v == '답 없음' or str(v).startswith('판정 안 함')
    for k in sorted(set(B) | set(A['raw']) | set(A['fixed']), key=lambda k: (k[1], k[0])):
        b, r, f = (A[m].get(k, '답 없음') for m in MODES)
        if any(map(dead, (b, r, f))) and not (app == 'fund' and b == r == f):   # 못 낸 답은 같은 것도 달라진 것도 아니다. 저울은 '판정 안 함'도 답이다
            void += 1
            if not dead(b):                      # 기준 판은 답을 냈는데 바꾸니 답이 없어진 것
                gone['raw'] += dead(r)
                gone['fixed'] += dead(f)
            continue
        if k[0] in off:                          # 앱이 읽은 종가가 기준과 달라 바꾸지 않은 종목. 같다고 세지 않는다
            nocmp += 1
            continue
        own = app in ('regime', 'criteria') or k[1] in patch.get(k[0], ())
        checked += own
        if b == r == f:
            continue
        kind, text = why(app, k[0], k[1], patch, events, b == f, feed)
        out.append({'on': k[0], 'day': k[1], 'base': b, 'raw': r, 'fixed': f, 'kind': kind, 'why': text})
    ld, L = live_answers(hub, app)
    mine = {k[0]: v for k, v in B.items() if k[1] == ld}
    both = [t for t in mine if L.get(t) is not None]
    cnt = lambda m, d=None: sum(1 for x in out if x[m] != x['base'] and (d is None or x['day'] == d))
    return {'name': APPS[app], 'answers': n, 'checked': checked, 'void': void, 'gone': dict(gone), 'nocmp': nocmp, 'answers_last': sum(k[1] == last for k in B), 'diff_raw': cnt('raw'), 'diff_fixed': cnt('fixed'),
            'diff_raw_last': cnt('raw', last), 'diff_fixed_last': cnt('fixed', last), 'who': len({x['on'] for x in out}),
            'kinds': dict(collections.Counter(x['kind'] for x in out)), 'lost': {m: v[:20] for m, v in lost.items() if v},
            'live_check': {'day': ld, 'n': len(both), 'same': sum(mine[t] == L[t] for t in both), 'diff': [[t, mine[t], L[t]] for t in both if mine[t] != L[t]][:10]},
            'changes': out}


def symbols(hub):
    """다섯 앱이 읽는 미국 종목. (모두, 앱마다, 앱마다 답 전체를 움직이는 묶음)"""
    uni = [x['t'] for x in (jload(os.path.join(hub, 'chart', 'db', 'universe.json')) or {}).get('list', [])]
    sys.path.insert(0, os.path.join(hub, 'core', 'criteria', 'engine'))
    import judge as J
    import port_v2 as V
    cur = jload(J.CUR) or {}
    port = set(V.Model(cur['portfolio_v2'], None, J.PX, set()).P)          # 축·회전 자리를 정하는 ETF
    crit = port | {'SPY', 'IEF', '^VIX', J.BOND} | set(J.ASSETS + J.DEF_BASKET + J.SECT) | set(J.HIGHVOL) | {x for v in J.THEMES.values() for x in v}
    mem = (jload(os.path.join(hub, 'ta', 'data', 'members.json')) or {}).get('sp500') or []
    by = {'regime': ['^GSPC', 'HYG', 'IEF'], 'criteria': sorted(crit), 'ta': sorted(set(uni) | set(mem)), 'chart': sorted(set(uni) | set(MARKET)), 'fund': sorted(mem)}
    return sorted(set().union(*by.values())), by, {'regime': ['HYG', 'IEF'], 'criteria': sorted(port), 'chart': MARKET, 'ta': [], 'fund': []}


ENOUGH, MATCH = .8, .9   # 앱마다 예비 시세로 바꾼 칸의 하한, 기준 판이 화면의 답과 같아야 하는 비율


def verdict(apps, cover, errors):
    """(상태, 모자란 이유들). 거의 바꿔 보지 못했거나 기준 판이 진짜 앱과 다르면 '같음'이라고 하지 않는다"""
    weak = []
    for k, x in apps.items():
        c, v = cover[k], x['live_check']
        if c.get('feed_off'):
            weak.append(f"{x['name']} 답 전체에 닿는 {', '.join(c['feed_off'][:5])}의 저장본이 기준 종가와 달라 비교 못 함")
        n = sum(1 for s in c['none'] if s.startswith('^')) * N          # 예비 원천이 주지 않는 지수는 빼고 센다
        share = c['swapped'] / max(1, c['cells'] - n)
        if share < ENOUGH:
            weak.append(f"{x['name']} 시세를 {share * 100:.0f}%만 바꿔 봄")
        if any(x.get('gone', {}).values()):
            weak.append(f"{x['name']} 시세를 바꾸자 없어진 답이 있음(맞춰 넣음 {x['gone'].get('fixed', 0)}개, 그대로 {x['gone'].get('raw', 0)}개)")
        if x.get('void', 0) > .1 * max(1, x.get('answers', 0)):
            weak.append(f"{x['name']} 답을 못 낸 칸 {x['void']}개")
        if not v['n']:
            weak.append(f"{x['name']} 화면의 답과 견주지 못함")
        elif v['same'] / v['n'] < MATCH:
            weak.append(f"{x['name']} 기준 답이 화면과 {v['n']}개 중 {v['same']}개만 같음")
    return ('error' if errors or not apps else 'partial' if weak else 'diff' if any(x['changes'] for x in apps.values()) else 'same'), weak


def run(a):
    hub, t0 = os.path.abspath(a.hub), time.time()
    pool = None if a.demo else P.pool_dir()
    allsym, by, feed = symbols(hub)
    base, nodiv = {}, []
    for s in allsym:
        r, known = base_rows(hub, s, pool)
        if r:
            base[s] = r
            if not known:
                nodiv.append(s)
    if len(base.get('SPY') or []) < N + 1:
        raise SystemExit('SPY 일봉이 없어 거래일을 셀 수 없습니다')
    days = [r[0] for r in base['SPY']][-N:]
    src, sd = a.demo or a.src, None
    with tempfile.TemporaryDirectory() as tmp:
        if a.demo:
            root, sd = demo_root(a.demo, base, days, hub, tmp)
        else:
            root = P.alt_root(src)
        alt, files = alt_closes(root, days[0]) if root else ({}, [])
    basis, patch, unknown = basis_of(src, a.demo), {}, {}
    for s in base:
        no = []
        if s in alt and (p := patch_of(base[s], alt[s], days, basis, no)):
            patch[s] = p
        if no:
            unknown[s] = no[0]
    events = {s: [(d, f'분할 {sp:g}' if sp else f'배당 {dv:g}') for d, _, dv, sp, _ in r if d in days and (dv or sp)] for s, r in base.items()}
    ratio = [(abs(x[0] - 1), s, d) for s, p in patch.items() for d, x in p.items()]
    cover = {}
    for app, L in by.items():
        cover[app] = {'cells': len(L) * N, 'swapped': sum(len(patch.get(s, {})) for s in L), 'none': [s for s in L if s not in patch], 'no_base': sum(s not in base for s in L)}
    out = {'v': 1, 'made': P.now_kst().isoformat(timespec='minutes'), 'src': src, 'demo': bool(a.demo), 'basis': basis or '모름', 'basis_unknown': [[s, d] for s, d in sorted(unknown.items())][:20], 'basis_unknown_n': len(unknown), 'days': days, 'files': files,
           'closes': {'cells': len(ratio), 'syms': len(patch), 'over_0.05%': sum(r[0] > .0005 for r in ratio), 'over_0.3%': sum(r[0] > .003 for r in ratio),
                      'max': [[s, d, round(r * 100, 3)] for r, s, d in sorted(ratio, reverse=True)[:10] if r >= SAME], 'odd_over_20%': [[s, d] for r, s, d in ratio if r > BIG][:20]},
           'no_div_info': len(nodiv), 'cover': {k: v | {'none_n': len(v['none']), 'none': v['none'][:15]} for k, v in cover.items()}, 'apps': {}, 'errors': {}}
    if sd is not None:
        out['demo_sd_pct'] = sd
    if not patch:
        out['state'] = 'no_data'
        out['say'] = '예비 시세를 한 칸도 읽지 못해 시험하지 못했습니다. 답이 같다는 뜻이 아닙니다'
        return save(hub, a, out)
    patch['_base'] = base
    off = collections.defaultdict(dict)
    res = collections.defaultdict(dict)
    apps = a.apps.split(',') if a.apps else list(APPS)
    jobs = [(app, m, hub, patch, days, pool) for app in sorted(apps, key=lambda x: x not in ('criteria', 'fund')) for m in MODES if not (app == 'fund' and m == 'raw')]
    with ProcessPoolExecutor(a.workers, max_tasks_per_child=1) as ex:
        for app, m, r, sec, err, bad in ex.map(work, jobs):
            res[app][m] = r
            off[app].update(bad)
            if err:
                out['errors'][f'{app}:{m}'] = err
            print(f'{APPS[app]} {m}: 답 {len(r)}개, {sec}초' + (f' · 실패 {err}' if err else ''), file=sys.stderr)
    for app in apps:
        A, c, bad = res[app], cover[app], off[app]
        c['swapped'] -= sum(len(x['days']) for s, x in bad.items() if s in by[app])
        c['off_n'], c['feed_off'] = len(bad), [s for s in (by if app in ('regime', 'criteria') else feed)[app] if s in bad]      # 두 앱은 답이 종목마다 나오지 않아, 하나만 어긋나도 어느 답에 닿는지 가를 수 없다
        out['cover'][app] |= {'swapped': c['swapped'], 'off_n': len(bad), 'feed_off': c['feed_off'],
                              'off': [[s, d, pct] for s, x in sorted(bad.items()) for d, pct in list(x['bad'].items())[:1]][:15]}      # 앱이 읽은 종가가 기준보다 몇 % 다른가
        if app == 'fund':
            A['raw'] = A['fixed']                 # 저울은 그날 값 하나만 읽어 배당·분할 보정과 상관이 없다
        if any(k.startswith(app + ':') for k in out['errors']) or not A['base']:
            out['errors'].setdefault(app, '답을 견주지 못함')
            continue
        out['apps'][app] = compare(app, A, patch, events, days, hub, feed[app], bad)
        out['apps'][app]['tested'] = c['swapped'] > 0
        out['apps'][app]['kept_index'] = [s for s in c['none'] if s.startswith('^')]     # 예비 원천이 주지 않아 야후 값 그대로 둔 지수
    X = out['apps'].values()
    out['state'], out['weak'] = verdict(out['apps'], cover, out['errors'])
    out['sec'] = round(time.time() - t0)
    out['say'] = ' · '.join(f"{x['name']} {x['checked']}개 중 맞춰 넣으면 {x['diff_fixed']}개, 그대로 넣으면 {x['diff_raw']}개 달라짐" + (f"(예비가 없어 야후 값 그대로 둔 지수: {', '.join(x['kept_index'])})" if x['kept_index'] else '') if x['tested'] else f"{x['name']} 바꿀 시세가 없어 시험 못 함" for x in X)
    if out['weak']:
        out['say'] = '시험이 모자라 같은지 말할 수 없음(' + ', '.join(out['weak']) + ') · ' + out['say']
    return save(hub, a, out)


def save(hub, a, out):
    d = os.path.join(hub, 'core', 'data', 'swap')
    if a.out and os.path.abspath(a.out).startswith(os.path.abspath(hub) + os.sep) and not os.path.abspath(a.out).startswith(d + os.sep):
        raise SystemExit('--out은 앱의 자료를 덮을 수 있는 자리를 받지 않습니다')
    p = a.out or os.path.join(d, out['src'] + ('-demo' if out['demo'] else '') + '.json')
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(p + '.tmp', p)
    if not out['demo'] and not a.out:
        row = {k: out.get(k) for k in ('made', 'src', 'state', 'say')} | {'last': out['days'][-1], 'cells': out['closes']['cells'], 'over_0.3%': out['closes']['over_0.3%']}
        lp = os.path.join(d, 'log.jsonl')
        old = [x for x in open(lp, encoding='utf-8').read().splitlines() if x] if os.path.exists(lp) else []
        with open(lp + '.tmp', 'w', encoding='utf-8') as f:
            f.write('\n'.join(old[-47:] + [json.dumps(row, ensure_ascii=False)]) + '\n')
        os.replace(lp + '.tmp', lp)
    print(f"{out['src']}{'(지어낸 시세)' if out['demo'] else ''} {out['days'][0]}~{out['days'][-1]} [{out['state']}] {out['say']}")
    return 1 if out['state'] in ('error', 'no_data', 'partial') else 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=['run'])
    p.add_argument('--hub', default=HUB)
    p.add_argument('--src', choices=P.ALT_SRCS, default='alpaca')
    p.add_argument('--demo', choices=P.ALT_SRCS)
    p.add_argument('--apps', help='쉼표로: ' + ','.join(APPS))
    p.add_argument('--workers', type=int, default=int(os.environ.get('SWAP_WORKERS') or 1))
    p.add_argument('--out')
    with offline():
        return run(p.parse_args())


if __name__ == '__main__':
    sys.exit(main())
