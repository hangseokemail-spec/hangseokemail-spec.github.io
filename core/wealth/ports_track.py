#!/usr/bin/env python3
"""추천 포트 넷 운용 기록 — 매일 수익률·낙폭·변동성·베타 등 (석스님 2026-12-11 20:38, 서버 코드, 토큰 0).

"한달 정도 잘 운용해봐.. 지켜보고.. 괜찮고 목적에 잘 맞으면.. 내가 가진 계좌 목적에 따라 어떤 추천을 따라가면 될지 정할 수 있을듯..
여러가지 지표들 다 기록해 놓고.. 매일매일 수익률, mdd등 계좌 포트로 정리할 수 있는 것들 기록해놓고.. 어디 그래프를 그리자."

  python3 core/wealth/ports_track.py run --ledger <seoks-ledger> --hub <허브> [--out core/wealth/ports/track.json]
  python3 core/wealth/ports_track.py selftest

- 포트 구성은 비공개 장부의 모아보기 판단(wealth/judgments/all/*.json)의 model_ports(공격·방어·노후·올라운드)를 시간순으로 —
  체결 = fill_at(없으면 판단 시각) 뒤 처음 끝나는 미국장 종가(perf.py trade_day와 같은 규칙). 바뀌는 날 종가에 새 비중으로 갈아탐,
  그 사이는 산 비중 그대로 들고 감. 시세는 허브 stock/data/px 조정 종가(배당 재투자).
- 비중 되돌리기(12/16 석스님 01:44 — 오른 종목 쏠림 막기): 분기 첫 거래일(1·4·7·10월) 종가에 어느 종목이든 목표 비중에서 ±5%p 넘게
  벗어났으면 그날 종가로 목표 비중 복귀. track.json changes에 kind 'rebalance'(이유 한 줄), 장부 최신 모아보기 판단 port_changes에도 한 줄.
- 비교선 QQQ·SPY를 같은 날부터. 공개 파일(모델 포트는 석스님 보유가 아님 — 명세도 공개 허브 core/wealth/ports/)이라 브리프 Port 탭이 잠금 없이 바로 그림.
- 날마다: nav(시작=100)·하루 수익·누적·고점 대비 낙폭. 지표: 누적·연환산(20일 넘으면)·최대 낙폭·변동성(20일, 연환산)·베타(SPY, 20일 넘으면)·
  샤프(무위험 0, 20일 넘으면)·QQQ·SPY 대비 누적 차이·오른 날 비율·가장 좋은/나쁜 날·교체 횟수·지금 종목 수.
"""
import datetime as dt
import glob
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import perf as PF  # noqa: E402

PORTS = ('공격', '방어', '노후', '올라운드')
BENCH = ('QQQ', 'SPY')


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else default


def events(L, us_days):
    """포트 → [(체결 미국 날짜, {티커: 비중}, 판단 파일)] — 같은 비중이 이어지면 한 번만."""
    ev = {p: [] for p in PORTS}
    for f in sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', 'all', '*.json'))):
        j = B.load(f, {}) or {}
        at = PF._at_of(j, f)
        for m in j.get('model_ports') or []:
            p = m.get('direction')
            if p not in ev:
                continue
            w = PF._norm_w({h.get('ticker'): h.get('weight') for h in m.get('holdings') or []})
            if not w:
                continue
            d = PF.trade_day(str(m.get('fill_at') or at), us_days)
            if not d:
                continue
            if ev[p] and ev[p][-1][1] == w:
                continue
            if ev[p] and d <= ev[p][-1][0]:
                ev[p][-1] = (ev[p][-1][0], w, os.path.basename(f))   # 같은 날 다시 바뀌면 마지막 것으로
                continue
            ev[p].append((d, w, os.path.basename(f)))
    return ev


REBAL_BAND = 0.05   # 목표 비중 ±5%p


def quarter_first(days):
    """미국 거래일 목록 → 분기 첫 거래일 집합(1·4·7·10월의 첫 거래일)."""
    out, prev = set(), None
    for d in days:
        if d[5:7] in ('01', '04', '07', '10') and prev is not None and prev[:7] != d[:7]:
            out.add(d)
        prev = d
    return out


def base_px(s, d):
    """기준가 하나 — 시세 {날짜: 종가} s에서 d 날 종가, 없으면 그 앞 마지막 종가(미래값은 쓰지 않음). 아예 없으면 None(그때는 첫 시세가 기준).
    운용 기록(simulate)과 감시(ports_watch.port_nav)가 같이 쓴다(12/21 아스트라 재검토 — 둘이 달라 감시가 낙폭을 놓침)."""
    s = s or {}
    if s.get(d):
        return s[d]
    k = max((k for k in s if k < d and s[k]), default=None)
    return s[k] if k else None


def _px_at(px, t, d):
    return base_px(px.get(t), d)


def simulate(evs, px, days, reb=None):
    """[(날짜, nav)] — 첫 체결일 종가 = 100. reb(list)를 주면 비중 되돌림을 {d, drift, why}로 담는다."""
    if not evs:
        return []
    qf = quarter_first(days)
    start = evs[0][0]
    out, hold, nav = [], {}, 100.0
    k = 0
    prev = None
    for d in [x for x in days if x >= start]:
        if prev is not None and hold:
            nh = {}
            for t, (amt, p0) in hold.items():
                p1 = px.get(t, {}).get(d)
                nh[t] = (amt * p1 / p0, p1) if (p1 and p0) else (amt, p1 or p0)   # 시세 빈 날은 제자리, 기준값이 없던 종목은 첫 시세를 기준으로
            hold = nh
            nav = sum(a for a, _ in nh.values())
        if k < len(evs) and evs[k][0] == d:   # 이 날 종가에 갈아탐
            # 12/20 점검 2차: 체결일 시세가 빈 종목의 기준값을 1.0으로 두면 다음 날 그 종목 값이 '시세 배'로 뛰었다(시험: 2550) — 그 앞 마지막 종가(없으면 None, 첫 시세가 기준)
            hold = {t: (nav * w, _px_at(px, t, d)) for t, w in evs[k][1].items()}
            k += 1
        elif d in qf and hold and k:   # 분기 첫 거래일 — 목표 비중 ±5%p 벗어나면 되돌림
            tgt = evs[k - 1][1]
            tot = sum(a for a, _ in hold.values()) or 1
            drift = {t: hold.get(t, (0, 0))[0] / tot - w for t, w in tgt.items()}
            far = {t: x for t, x in drift.items() if abs(x) > REBAL_BAND}
            if far:
                hold = {t: (tot * w, hold[t][1] if t in hold else _px_at(px, t, d)) for t, w in tgt.items()}
                if reb is not None:
                    top = sorted(far.items(), key=lambda x: -abs(x[1]))[:3]
                    reb.append({'d': d, 'drift': {t: round(x * 100, 1) for t, x in far.items()},
                                'why': '분기 첫 거래일 — ' + ', '.join(f'{t} {x * 100:+.1f}%p' for t, x in top) + ' 벗어나 그날 종가로 목표 비중 복귀'})
        out.append((d, nav))
        prev = d
    return out


def metrics(rows, bench=None, spy=None, n_changes=0, n_hold=0):
    if not rows:
        return {}
    navs = [v for _, v in rows]
    rets = [navs[i] / navs[i - 1] - 1 for i in range(1, len(navs))]
    peak, mdd, dds = navs[0], 0.0, []
    for v in navs:
        peak = max(peak, v)
        dd = v / peak - 1
        dds.append(dd)
        mdd = min(mdd, dd)
    n = len(rets)
    m = {'days': n, 'cum': round((navs[-1] / navs[0] - 1) * 100, 2), 'dd': round(dds[-1] * 100, 2), 'mdd': round(mdd * 100, 2),
         'changes': n_changes, 'holdings': n_hold}
    if n:
        m['up_ratio'] = round(sum(1 for r in rets if r > 0) / n * 100, 1)
        m['best'] = round(max(rets) * 100, 2)
        m['worst'] = round(min(rets) * 100, 2)
    if n >= 2:
        r20 = rets[-20:]
        mu = sum(r20) / len(r20)
        sd = math.sqrt(sum((r - mu) ** 2 for r in r20) / max(1, len(r20) - 1))
        m['vol20'] = round(sd * math.sqrt(252) * 100, 1)
    if n >= 20:
        m['cagr'] = round(((navs[-1] / navs[0]) ** (252 / n) - 1) * 100, 1)
        mu = sum(rets) / n
        sd = math.sqrt(sum((r - mu) ** 2 for r in rets) / (n - 1))
        m['sharpe'] = round(mu / sd * math.sqrt(252), 2) if sd else None
        if spy and len(spy) == len(rows):
            sr = [spy[i][1] / spy[i - 1][1] - 1 for i in range(1, len(spy))]
            ms, mp = sum(sr) / n, mu
            cov = sum((a - mp) * (b - ms) for a, b in zip(rets, sr)) / (n - 1)
            var = sum((b - ms) ** 2 for b in sr) / (n - 1)
            m['beta'] = round(cov / var, 2) if var else None
    for nm, b in (('vs_qqq', bench), ('vs_spy', spy)):
        if b and len(b) == len(rows):
            m[nm] = round((navs[-1] / navs[0] - b[-1][1] / b[0][1]) * 100, 2)
    return m


def _extend(series, t, hub):
    """12/12 석스님 "운용기록은 10, 11일 이렇게 기록되어야 하는데 왜 기록이 없지": stock/data/px는 Stock 앱 갱신 때만 늘어나
    (12/12 아침에도 12/10까지) 운용 기록이 하루 이틀 멈췄다. 그 뒤 날짜는 공동 시세 풀(core/data/prices.py, 조정 종가)로 이어 붙인다 —
    마지막 겹친 날의 조정 종가 비율로 잇는다(배당 재투자 지수와 같은 뜻). 풀이 없거나 실패하면 그대로."""
    if not series:
        return series
    try:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as PR  # noqa: E402
        last = max(series)
        since = (dt.date.fromisoformat(last) - dt.timedelta(days=10)).isoformat()
        got = PR.get_daily([t], since=since, app='wealth-ports-track')
        rows = got.get(t) or []
        adj = {}
        for r in rows:
            d = str(r.get('date'))[:10]
            v = r.get('adjclose') or r.get('close')
            if d and v not in (None, ''):
                adj[d] = float(v)
        if last not in adj:
            return series
        out = dict(series)
        for d in sorted(adj):
            if d > last:
                out[d] = series[last] * adj[d] / adj[last]
        return out
    except Exception as e:  # noqa: BLE001
        print(f'풀 잇기 실패 {t}: {e}', file=sys.stderr)
        return series


def _clean(s):
    """공개 화면에 실을 글 — 석스님 계좌·보유 이야기가 섞인 글은 통째로 뺀다."""
    s = str(s or '').strip()
    return '' if any(w in s for w in PRIVATE_WORDS) else s


def change_records(L, port, evs):
    """포트가 바뀐 기록 — 언제 무엇이 몇 %에서 몇 %로, 왜(석스님 2026-12-22 19:58 "언제 뭐가 뭐로 바뀌었는지 확인하게").
    숫자는 앞뒤 구성(evs)을 견줘 내고, 까닭은 그 판단 파일의 port_changes에서 가져온다. 까닭이 없으면 비워 둔다."""
    out, prev = [], None
    for d, w, f in evs:
        now = {t: round(v * 100, 1) for t, v in w.items()}
        r = {'d': d, 'n': len(w), 'from': f}
        if prev is None:
            r.update(kind='start', w=now)
        else:
            j = B.load(os.path.join(L, 'wealth', 'judgments', 'all', f), {}) or {}
            at = PF._at_of(j, f)
            rec = next((c for c in reversed(j.get('port_changes') or [])
                        if c.get('port') == port and c.get('kind') != 'rebalance' and str(c.get('at'))[:10] == str(at)[:10]), {})
            why = {x.get('ticker'): _clean(x.get('why')) for k in ('out', 'in') for x in rec.get(k) or [] if isinstance(x, dict)}
            mv = [{'t': t, 'a': prev.get(t, 0), 'b': now.get(t, 0)} for t in set(prev) | set(now) if abs(prev.get(t, 0) - now.get(t, 0)) >= .05]
            for m in mv:
                if why.get(m['t']):
                    m['why'] = why[m['t']]
            r.update(kind='change', moves=sorted(mv, key=lambda m: (m['b'] - m['a'], m['t'])), at=str(at)[:16])
            if _clean(rec.get('summary')):
                r['why'] = _clean(rec['summary'])
        out.append(r)
        prev = now
    return out


def build(L, hub):
    spy_s = _extend(PF._px_series(hub, 'SPY'), 'SPY', hub)
    us_days = sorted(spy_s)
    ev = events(L, us_days)
    tick = {t for p in ev for _, w, _ in ev[p] for t in w} | set(BENCH)
    px = {t: _extend(PF._px_series(hub, t) or {}, t, hub) for t in tick}
    starts = [ev[p][0][0] for p in PORTS if ev[p]]
    if not starts:
        return None
    s0 = min(starts)
    days = [d for d in us_days if d >= s0]
    bench = {b: [(d, px[b][d] / px[b][s0] * 100) for d in days if d in px[b] and s0 in px[b]] for b in BENCH}
    out = {'v': 1, 'made': B.stamp(), 'start': s0, 'asof': days[-1] if days else s0, 'ports': {}, 'bench': {}}
    for p in PORTS:
        reb = []
        rows = simulate(ev[p], px, days, reb)
        if not rows:
            continue
        st = rows[0][0]
        q = [x for x in bench['QQQ'] if x[0] >= st]
        s = [x for x in bench['SPY'] if x[0] >= st]
        recs = change_records(L, p, ev[p])
        out['ports'][p] = {'series': [[d, round(v, 3)] for d, v in rows], 'm': metrics(rows, q, s, max(0, len(ev[p]) - 1), len(ev[p][-1][1])),
                           'changes': sorted(recs + [{'d': r['d'], 'kind': 'rebalance', 'why': r['why']} for r in reb], key=lambda x: x['d'])}
        if reb:
            out.setdefault('_rebal', {})[p] = reb
    for b in BENCH:
        out['bench'][b] = {'series': [[d, round(v, 3)] for d, v in bench[b]], 'm': metrics(bench[b])}
    return out


def selftest():
    import tempfile
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, 'wealth', 'judgments', 'all'))
    json.dump({'at': '2026-12-11T20:17+09:00', 'model_ports': [{'direction': '공격', 'holdings': [{'ticker': 'AAA', 'weight': 50}, {'ticker': 'BBB', 'weight': 50}], 'fill_at': '2026-12-11T05:00+09:00'}]},
              open(os.path.join(d, 'wealth', 'judgments', 'all', '20261211-2017.json'), 'w'))
    days = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']
    px = {'AAA': dict(zip(days, [10, 10, 11, 12])), 'BBB': dict(zip(days, [20, 20, 20, 18]))}
    rows = simulate([('2026-12-10', {'AAA': .5, 'BBB': .5}, 'x')], px, days)
    assert [round(v, 2) for _, v in rows] == [100.0, 105.0, 105.0], rows   # 12/11 AAA+10%·BBB 0 → 105, 12/14 AAA 60·BBB 45 → 105
    m = metrics(rows)
    assert m['cum'] == 5.0 and m['mdd'] == 0.0, m
    # 비중 되돌리기 — 분기 첫 거래일에 ±5%p 넘게 벗어나면 목표로
    d2 = ['2026-12-30', '2026-12-31', '2027-01-04', '2027-01-05']
    px2 = {'AAA': dict(zip(d2, [10, 20, 20, 10])), 'BBB': dict(zip(d2, [10, 10, 10, 10]))}
    reb = []
    r2 = simulate([('2026-12-30', {'AAA': .5, 'BBB': .5}, 'x')], px2, d2, reb)
    assert len(reb) == 1 and reb[0]['d'] == '2027-01-04' and 'AAA' in reb[0]['drift'], reb
    # 12/31 AAA 2배 → 150, 1/4 되돌림(75·75), 1/5 AAA 반토막 → 37.5+75 = 112.5 (안 되돌렸으면 100+50 = 150→... AAA 100→50 = 100)
    assert round(r2[-1][1], 2) == 112.5, r2
    reb = []
    simulate([('2026-12-30', {'AAA': .5, 'BBB': .5}, 'x')], {'AAA': dict(zip(d2, [10, 10.5, 10.5, 10])), 'BBB': dict(zip(d2, [10] * 4))}, d2, reb)
    assert reb == [], reb   # 띠 안이면 그대로
    # 12/20 점검 2차: 체결일 시세 빈 종목 — 그 앞 종가 기준(전: 2550으로 튐)
    d3 = ['2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14']
    r3 = simulate([('2026-12-10', {'AAA': .5, 'BBB': .5}, 'x')], {'AAA': {'2026-12-09': 50, '2026-12-11': 40, '2026-12-14': 55}, 'BBB': dict(zip(d3, [20] * 4))}, d3)
    assert [round(v, 2) for _, v in r3] == [100.0, 90.0, 105.0], r3   # 12/21 아스트라: 앞 종가(50)와 복귀 시세(40)를 달리 둬 첫 시세 기준 구현은 실패하게
    # 바뀐 기록 — 숫자는 앞뒤 구성에서, 까닭은 판단 파일에서. 석스님 보유 이야기는 싣지 않음
    json.dump({'at': '2026-12-20T14:28+09:00', 'port_changes': [{'port': '공격', 'at': '2026-12-20T14:28+09:00', 'summary': 'AAA를 줄였다.',
               'out': [{'ticker': 'AAA', 'why': '내 포트에도 많다'}], 'in': [{'ticker': 'CCC', 'why': '이익 전망이 오른다'}]}]},
              open(os.path.join(d, 'wealth', 'judgments', 'all', '20261220-1428.json'), 'w'))
    c = change_records(d, '공격', [('2026-12-10', {'AAA': .5, 'BBB': .5}, '20261211-2017.json'), ('2026-12-21', {'AAA': .3, 'BBB': .5, 'CCC': .2}, '20261220-1428.json')])
    assert c[0]['w'] == {'AAA': 50.0, 'BBB': 50.0} and c[1]['why'] == 'AAA를 줄였다.', c
    assert c[1]['moves'] == [{'t': 'AAA', 'a': 50.0, 'b': 30.0}, {'t': 'CCC', 'a': 0, 'b': 20.0, 'why': '이익 전망이 오른다'}], c
    selftest_bt()
    print('selftest ok')


def selftest_bt():
    """합성 시세로 backtest_calc 검산 + (허브 px와 공개 picks.json 이 있으면) 새 값 ↔ 기존 값(%p) 표."""
    import tempfile
    cal = [(dt.date(2021, 1, 4) + dt.timedelta(days=i)).isoformat() for i in range(0, 2200)]
    cal = [c for c in cal if dt.date.fromisoformat(c).weekday() < 5]
    I = {'A': [100 * 1.0005 ** i * (1 + 0.01 * ((i * 7) % 5 - 2) / 2) for i in range(len(cal))]}
    cache = {'A': (I['A'], cal[-1]), 'SPY': (I['A'], cal[-1])}
    r, bad = backtest_calc({'A': 100}, '/nonexistent', cal, cache)
    assert r['3y']['mdd'] < 0 and r['1y']['cagr'] > 0 and abs(r['beta'] - 1) < 0.01, (r, bad)
    r2, bad2 = backtest_calc({'ZZZ': 100}, '/nonexistent', cal, {})
    assert not r2 and 'ZZZ' in bad2['3y'], (r2, bad2)   # 시세 없으면 계산 안 함(원래 값 유지)
    c3 = cal[:600]   # 12/20 점검 2차: 756일 못 미치는 달력 — 베타 안 냄(전: 음수 첨자로 엉뚱한 값·IndexError)
    r3, bad3 = backtest_calc({'A': 100}, '/nonexistent', c3, {'A': (I['A'][:600], c3[-1]), 'SPY': (I['A'][:600], c3[-1])})
    assert 'beta' not in r3 and 'beta' in bad3, (r3, bad3)
    hub = os.path.abspath(os.path.join(HERE, '..', '..'))
    pp = os.path.join(hub, 'core', 'wealth', 'ports', 'picks.json')
    if not (os.path.exists(pp) and os.path.exists(os.path.join(hub, 'stock', 'data', 'px', 'SPY.json'))):
        print('picks.json·px 없음 — 비교표 생략'); return
    pj = json.load(open(pp, encoding='utf-8'))['j']
    old = json.loads(json.dumps(pj))
    info = refresh_backtests(pj, hub)
    print('기준일', info['asof'], '| 새 값 − 기존 값(%p) (연 수익률 / 최대 낙폭)')
    print(f"{'':8}{'1y':>14}{'3y':>14}{'5y':>14}{'2022낙폭':>10}{'베타':>7}")
    rows = [(f"{p.get('title')}", o.get('backtest'), p.get('backtest')) for o, p in zip(old['picks'], pj['picks'])]
    rows += [(t, old['benchmarks'][t], pj['benchmarks'][t]) for t in (pj.get('benchmarks') or {})]
    for nm, o, n in rows:
        cells = []
        for k in ('1y', '3y', '5y'):
            a, b = (o or {}).get(k) or {}, (n or {}).get(k) or {}
            cells.append(f"{b.get('cagr', 0) - a.get('cagr', 0):+.1f}/{b.get('mdd', 0) - a.get('mdd', 0):+.1f}" if a and b else '–')
        d22 = f"{(n.get('2022_mdd') or 0) - (o.get('2022_mdd') or 0):+.1f}" if o.get('2022_mdd') is not None and n.get('2022_mdd') is not None else '–'
        db = f"{(n.get('beta') or 0) - (o.get('beta') or 0):+.2f}" if o.get('beta') is not None and n.get('beta') is not None else '–'
        print(f'{nm:8}' + ''.join(f'{c:>14}' for c in cells) + f'{d22:>10}{db:>7}')
    print('how:', pj['picks'][0]['backtest'].get('how'))


# 12/12 15:55 석스님 "모델 포트 비공개 아니니까 그냥 자물쇠 모양 지워주고 … 추천 4(공격·방어·노후·올라운드)의 목적은 클릭하면 보여주자 —
# 사람들이 자기에 맞는 포트를 따라가면서 보니까": 브리프 Port 탭이 잠금 없이 읽는 공개 판. 모델 포트 명세만 — 석스님 계좌·보유와 견준 칸
# (port_changes·port_checks — '뺀다·넣는다'는 내 포트 기준 말)은 넣지 않고, 글 칸에 계좌·석스님 보유 이야기가 섞이면 그 칸을 뺀다.
PUB_KEYS = ('at', 'picks', 'alternatives', 'paths', 'benchmarks', 'model_ports')
PRIVATE_WORDS = ('석스님', '계좌', '내 포트', '보유 중', '보유하신', '내 보유')
PRIVATE_RX = re.compile(r'개인\s*비중|이미\s*(들고|갖고|가지고)\s*(있|계)|내가\s*(산|들고|가진|보유)|본인\s*(비중|보유)|평단|평균\s*매수가|(?<![가-힣])(배우자|아내|남편)|(?<![가-힣])(제|내|나의|저의)\s*(연금|IRP|ISA|통장|노후\s*자금)|(아들|딸|아이들?)의?\s*(몫|비중|보유)')


def private(s):
    """공개 글에 석스님의 계좌·보유 이야기가 섞였나 — 낱말 목록과 돌려 쓴 표현(12/25 아스트라 지적)."""
    return any(w in s for w in PRIVATE_WORDS) or bool(PRIVATE_RX.search(s))


def _scrub(x, dropped, path=''):
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            if k in ('port_changes', 'port_checks', 'mine', 'my', 'account', 'accounts', 'vs_mine', 'holding_now'):
                dropped.append(path + '.' + k); continue
            if isinstance(v, str) and any(w in v for w in PRIVATE_WORDS):
                dropped.append(path + '.' + k); continue
            out[k] = _scrub(v, dropped, path + '.' + k)
        return out
    if isinstance(x, list):
        return [_scrub(v, dropped, f'{path}[{i}]') for i, v in enumerate(x) if not (isinstance(v, str) and any(w in v for w in PRIVATE_WORDS))]
    return x

# 12/12 19:32 석스님 "서버 백테스트를 시세 갱신과 같은 날로": 브리프 Model Port 카드의 과거 1/3/5년·최대 MDD(= picks.json 의 backtest·benchmarks)가
# 판단 낸 날(12/10)에 굳어 있어 화면이 stock/data/px로 계산하는 1일·1주·1개월·YTD·베타(12/11)와 기준일이 둘이었다. 공개 판을 쓸 때마다 같은 px로 다시 계산해 덮어쓴다.
# 방법은 기존 how 와 같다: 월초(달 첫 거래일 종가) 재조정·배당 재투자(PF._px_series), 기준일 = SPY 거래일 달력 마지막 날, N년 창 = 기준일의 N년 전 달력 날짜 이하 마지막 거래일부터.
# 1y 는 1년 수익률(= 연 수익률), 3y·5y 는 CAGR, mdd = 그 창 안 최대 낙폭, 2022_mdd = 2022 달력연도(직전 거래일 종가 시작) 안 최대 낙폭, beta = 최근 756거래일(3년) 일간 수익률의 SPY 회귀(기존 값과 같은 방법).
# 시세가 모자란(파일 없음·기준일까지 안 옴·창 시작에 자료 없음) 종목·기간은 원래 값을 남기고 how 에 적는다 — 숫자를 지어내지 않는다.
CASH_RE = ('CASH', '현금', 'USD', '원화', 'KRW')
BT_YEARS = (('1y', 1), ('3y', 3), ('5y', 5))


def _bt_idx(hub, t, cal, cache):
    """티커 → (시장 달력 위 배당 재투자 지수 list(쉬는 날은 앞 값, 시작 전은 None), 마지막 시세 날짜) 또는 None."""
    if t in cache:
        return cache[t]
    if str(t).upper() in CASH_RE:
        cache[t] = ([1.0] * len(cal), cal[-1])
        return cache[t]
    s = PF._px_series(hub, str(t).upper().replace('.', '-'))
    if not s:
        cache[t] = None
        return None
    out, lv = [], None
    for d in cal:
        if d in s:
            lv = s[d]
        out.append(lv)
    cache[t] = (out, max(s))
    return cache[t]


def _bt_port(W, I, cal, i0, i1):
    """i0 날 종가에 비중대로 사고, 달이 바뀐 첫 거래일 종가에 다시 맞춤(port.js pIdx 와 같은 방식) → 지수 list(i0~i1)."""
    ks = list(W)
    tot = sum(W.values())
    v, h, mon, out = 1.0, None, '', []
    for i in range(i0, i1 + 1):
        if h:
            v = sum(h[k] * I[k][i] for k in ks)
        if h is None or cal[i][:7] != mon:
            h = {k: v * W[k] / tot / I[k][i] for k in ks}
            mon = cal[i][:7]
        out.append(v)
    return out


def _bt_mdd(P):
    pk, m = P[0], 0.0
    for v in P:
        pk = max(pk, v)
        m = min(m, v / pk - 1)
    return m * 100


def _bt_start(cal, years):
    d = dt.date.fromisoformat(cal[-1])
    try:
        t = d.replace(year=d.year - years).isoformat()
    except ValueError:   # 2/29
        t = d.replace(year=d.year - years, day=28).isoformat()
    ok = [i for i, c in enumerate(cal) if c <= t]
    return ok[-1] if ok else None


def backtest_calc(W, hub, cal, cache, want_beta=True):
    """{'1y':{cagr,mdd},'3y':..,'5y':..,'2022_mdd':x,'beta':x} 중 계산된 칸만 + 'bad':{칸: 이유}. W = {티커: 비중}."""
    res, bad = {}, {}
    ks = [k for k, v in W.items() if v and v > 0]
    got = {k: _bt_idx(hub, k, cal, cache) for k in ks}
    nofile = [k for k in ks if not got[k]]
    stale = [k for k in ks if got[k] and got[k][1] < cal[-1]]
    if not ks or nofile or stale:
        why = '·'.join(nofile + stale) + (' 시세 없음' if nofile else ' 기준일까지 시세 없음')
        return {}, {c: why for c in ('1y', '3y', '5y', '2022_mdd', 'beta')}
    I = {k: got[k][0] for k in ks}
    Wk = {k: float(W[k]) for k in ks}
    n = len(cal) - 1

    def ok_at(i0):
        return i0 is not None and all(I[k][i0] is not None and I[k][n] is not None for k in ks)
    for key, y in BT_YEARS:
        i0 = _bt_start(cal, y)
        if not ok_at(i0):
            bad[key] = f'{y}년 자료 없음'
            continue
        P = _bt_port(Wk, I, cal, i0, n)
        res[key] = {'cagr': round(((P[-1] / P[0]) ** (1 / y) - 1) * 100, 1), 'mdd': round(_bt_mdd(P), 1)}
    i22 = [i for i, c in enumerate(cal) if c.startswith('2022')]
    if i22 and i22[0] >= 1 and ok_at(i22[0] - 1):
        res['2022_mdd'] = round(_bt_mdd(_bt_port(Wk, I, cal, i22[0] - 1, i22[-1])), 1)
    else:
        bad['2022_mdd'] = '2022 자료 없음'
    if want_beta:
        i0 = n - 756 if n >= 756 else None   # 12/20 점검 2차: 달력이 756일보다 짧으면 음수 첨자가 뒤에서 세어 엉뚱한 창(또는 IndexError) — 베타 안 냄. 기존 backtest.beta 와 같은 3년 일간 회귀(12/12 확인: 12/10 기준 1.92·0.64 재현). 화면 베타(252일)는 port.js 가 따로 계산
        sp = _bt_idx(hub, 'SPY', cal, cache)
        if ok_at(i0) and sp:
            P = _bt_port(Wk, I, cal, i0, n)
            S = sp[0][i0:]
            rp = [P[i] / P[i - 1] - 1 for i in range(1, len(P))]
            rm = [S[i] / S[i - 1] - 1 for i in range(1, len(S))]
            mp, mm = sum(rp) / len(rp), sum(rm) / len(rm)
            cv = sum((a - mp) * (b - mm) for a, b in zip(rp, rm))
            vr = sum((b - mm) ** 2 for b in rm)
            if vr > 0:
                res['beta'] = round(cv / vr, 2)
        if 'beta' not in res:
            bad['beta'] = '베타 자료 없음'
    return res, bad


def _w_of(p):
    w = p.get('weights')
    if isinstance(w, dict) and w:
        return {k: v for k, v in w.items() if isinstance(v, (int, float))}
    return {h.get('ticker'): h.get('weight') for h in p.get('holdings') or [] if h.get('ticker') and isinstance(h.get('weight'), (int, float))}


def _merge_bt(old, W, hub, cal, cache, is_bench):
    """old backtest 칸에 새 계산을 덮어쓴 dict. 못 구한 칸은 old 그대로, how 에 표시(벤치마크는 how 칸 없음)."""
    new = json.loads(json.dumps(old)) if isinstance(old, dict) else {}
    res, bad = backtest_calc(W, hub, cal, cache, want_beta=not is_bench)
    for k, v in res.items():
        if k in ('1y', '3y', '5y'):
            cur = new.get(k) if isinstance(new.get(k), dict) else {}
            cur.update(v)
            new[k] = cur
        else:
            new[k] = v
    asof = cal[-1]
    if not is_bench:
        base = str(new.get('how') or '월초 재조정·배당 재투자')
        head = base.split(', 20')[0].split(' 종가까지')[0]
        head = head if '재조정' in head else '월초 재조정·배당 재투자'
        tail = ' — ' + base.split(' — ', 1)[1] if ' — ' in base and '시세 없음' not in base.split(' — ', 1)[1] else ''
        how = f'{head}, {asof} 종가까지, 매일 서버 갱신{tail}'
        miss = sorted({f'{k} {v}' for k, v in bad.items() if k != 'beta'})
        if miss:
            how += ' · 시세 없음 — 판단일 값(' + ', '.join(miss) + ')'
        new['how'] = how
    return new, res, bad


def refresh_backtests(pj, hub):
    """공개 판 dict(pj = {j}의 j)의 picks·model_ports 각 backtest 와 benchmarks 를 허브 px로 다시 계산해 덮어쓴다. → 요약 dict."""
    info = {'asof': None, 'ports': {}, 'bench': {}}
    cache = {}
    spy = PF._px_series(hub, 'SPY')
    if not spy:
        info['err'] = 'SPY 시세 없음 — 원래 값 그대로'
        return info
    cal = sorted(spy)
    info['asof'] = cal[-1]
    for key in ('picks', 'model_ports'):
        for p in pj.get(key) or []:
            if not isinstance(p, dict) or not p.get('backtest'):
                continue
            new, res, bad = _merge_bt(p['backtest'], _w_of(p), hub, cal, cache, False)
            info['ports'].setdefault(p.get('direction') or p.get('title'), {})[key] = (p['backtest'], new, bad)
            p['backtest'] = new
    bm = pj.get('benchmarks')
    if isinstance(bm, dict):
        for t, old in bm.items():
            if not isinstance(old, dict):
                continue
            new, res, bad = _merge_bt(old, {t: 100}, hub, cal, cache, True)
            info['bench'][t] = (old, new, bad)
            bm[t] = new
    return info


def refresh_evidence(pj, hub, asof):
    """카드의 근거 9칸 가운데 코드가 쓴 칸을 오늘 자료로 다시 잰다. 처음 채운 날(12/10) 값이 그대로 남아
    '좋음·나쁨'이 열흘 넘게 묵던 것을 고침(2026-12-22). 판단 담당이 쓴 칸은 건드리지 않는다."""
    import port_evidence as PE
    PE.HUB = hub
    Y, yat, U = PE.load_pool()
    spy = PE.px('SPY')
    ts = {t for p in pj.get('picks') or [] for t in p.get('weights') or {}}
    techs = {t: x for t in ts for x in [PE.tech(t, spy)] if x}
    n = 0
    for p in pj.get('picks') or []:
        ev, w = p.get('evidence') or {}, p.get('weights') or {}
        eq = {t: float(v) for t, v in w.items() if t.upper() not in PE.CASH}
        if any(t not in techs for t in eq) or sum(v for t, v in eq.items() if t in Y) < .75 * sum(eq.values()):
            continue      # 시세가 하나라도 없거나 이익 추정이 주식 몫의 4분의 3에 못 미치면 앞의 값을 둔다(버크셔는 원래 추정이 없음)
        new = PE.cells(p, pj.get('benchmarks'), Y, yat, U, techs)
        if asof:
            new['fit']['asof'] = asof
        for k in PE.KEYS:
            if (ev.get(k) or {}).get('by') == 'code:port_evidence' and str(new[k].get('asof') or '') >= str(ev[k].get('asof') or ''):
                ev[k] = new[k]
                n += 1
    return n


def public_picks(L, hub=None):
    """모아보기 최신 판단에서 모델 포트 명세만 → {j, etf_look, dropped}(브리프 Port 탭 /api/wealth/pick과 같은 모양)."""
    fs = sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', 'all', '*.json')))
    for f in reversed(fs):
        j = B.load(f, {}) or {}
        if j.get('picks') or j.get('model_ports'):
            break
    else:
        return None
    dropped = []
    pj = {k: _scrub(j.get(k), dropped, k) for k in PUB_KEYS if j.get(k) is not None}
    ed = j.get('editor') or {}
    if isinstance(ed, dict) and ed.get('method') and not any(w in str(ed.get('method')) for w in PRIVATE_WORDS):
        pj['editor'] = {'method': ed['method']}
    look = B.load(os.path.join(L, 'wealth', 'etf_look.json'), None)
    if hub:   # 12/12 19:32 시세 갱신과 같은 날 백테스트 — 위 refresh_backtests
        rb = {}
        try:
            rb = refresh_backtests(pj, hub)
            print('백테스트 다시 계산', rb.get('asof') or rb.get('err'), '· 못 구한 칸', sum(len(v[2]) for d in rb['ports'].values() for v in d.values()))
        except Exception as e:  # noqa: BLE001 — 실패하면 판단일 값 그대로
            print(f'백테스트 다시 계산 실패 — 판단일 값 그대로: {type(e).__name__}: {e}', file=sys.stderr)
        try:
            print('근거 칸 다시 잼', refresh_evidence(pj, hub, rb.get('asof')))
        except Exception as e:  # noqa: BLE001 — 실패하면 앞의 근거 그대로
            print(f'근거 칸 다시 재기 실패 — 앞의 값 그대로: {type(e).__name__}: {e}', file=sys.stderr)
    return {'v': 1, 'made': B.stamp(), 'from': os.path.basename(f), 'j': pj, 'etf_look': look, 'dropped': dropped}


def record_rebal(L, rebal):
    """비중 되돌림을 장부 최신 모아보기 판단 port_changes에 kind 'rebalance'로(같은 포트·같은 날은 한 번)."""
    fs = sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', 'all', '*.json')))
    if not fs:
        return 0
    j = B.load(fs[-1], {}) or {}
    pc = j.setdefault('port_changes', [])
    have = {(c.get('port'), c.get('d')) for c in pc if c.get('kind') == 'rebalance'}
    n = 0
    for p, rs in rebal.items():
        for r in rs:
            if (p, r['d']) in have:
                continue
            pc.append({'kind': 'rebalance', 'at': B.stamp(), 'd': r['d'], 'port': p, 'trigger': ['분기 비중 되돌리기 ±5%p'],
                       'drift': r['drift'], 'summary': r['why'], 'out': [], 'in': [], 'by': 'code:ports_track'})
            n += 1
    if n:
        B.write(fs[-1], j, mode=0o644)
    return n


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'selftest':
        return selftest()
    if cmd != 'run':
        print(__doc__); return 2
    hub = arg('--hub', os.path.abspath(os.path.join(HERE, '..', '..')))
    out = build(arg('--ledger', '.'), hub)
    if not out:
        print('포트 기록 없음'); return 0
    p = arg('--out', os.path.join(hub, 'core', 'wealth', 'ports', 'track.json'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    rebal = out.pop('_rebal', {})
    print('포트 운용 기록', len(out['ports']), '개 ·', out['start'], '~', out['asof'], '· 비중 되돌림', sum(len(v) for v in rebal.values()))
    if rebal and '--dry' not in sys.argv:
        print('장부 port_changes', record_rebal(arg('--ledger', '.'), rebal), '줄 더함')
    pub = public_picks(arg('--ledger', '.'), hub)
    if pub:
        pp = os.path.join(os.path.dirname(p), 'picks.json')
        with open(pp, 'w', encoding='utf-8') as f:
            json.dump(pub, f, ensure_ascii=False, separators=(',', ':'))
        print('공개 추천 포트', len((pub['j'].get('picks') or pub['j'].get('model_ports') or [])), '개 · 뺀 칸', len(pub['dropped']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
