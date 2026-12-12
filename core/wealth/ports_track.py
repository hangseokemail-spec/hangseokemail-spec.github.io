#!/usr/bin/env python3
"""추천 포트 넷 운용 기록 — 매일 수익률·낙폭·변동성·베타 등 (석스님 2026-12-11 20:38, 서버 코드, 토큰 0).

"한달 정도 잘 운용해봐.. 지켜보고.. 괜찮고 목적에 잘 맞으면.. 내가 가진 계좌 목적에 따라 어떤 추천을 따라가면 될지 정할 수 있을듯..
여러가지 지표들 다 기록해 놓고.. 매일매일 수익률, mdd등 계좌 포트로 정리할 수 있는 것들 기록해놓고.. 어디 그래프를 그리자."

  python3 core/wealth/ports_track.py run --ledger <seoks-ledger> --hub <허브> [--out core/wealth/ports/track.json]
  python3 core/wealth/ports_track.py selftest

- 포트 구성은 비공개 장부의 모아보기 판단(wealth/judgments/all/*.json)의 model_ports(공격·방어·노후·올라운드)를 시간순으로 —
  체결 = fill_at(없으면 판단 시각) 뒤 처음 끝나는 미국장 종가(perf.py trade_day와 같은 규칙). 바뀌는 날 종가에 새 비중으로 갈아탐,
  그 사이는 산 비중 그대로 들고 감(재조정 없음 — 실제 계좌와 같게). 시세는 허브 stock/data/px 조정 종가(배당 재투자).
- 비교선 QQQ·SPY를 같은 날부터. 공개 파일(모델 포트는 석스님 보유가 아님 — 명세도 공개 허브 core/wealth/ports/)이라 브리프 Port 탭이 잠금 없이 바로 그림.
- 날마다: nav(시작=100)·하루 수익·누적·고점 대비 낙폭. 지표: 누적·연환산(20일 넘으면)·최대 낙폭·변동성(20일, 연환산)·베타(SPY, 20일 넘으면)·
  샤프(무위험 0, 20일 넘으면)·QQQ·SPY 대비 누적 차이·오른 날 비율·가장 좋은/나쁜 날·교체 횟수·지금 종목 수.
"""
import datetime as dt
import glob
import json
import math
import os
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


def simulate(evs, px, days):
    """[(날짜, nav)] — 첫 체결일 종가 = 100."""
    if not evs:
        return []
    start = evs[0][0]
    out, hold, nav = [], {}, 100.0
    k = 0
    prev = None
    for d in [x for x in days if x >= start]:
        if prev is not None and hold:
            v = 0.0
            for t, (amt, p0) in hold.items():
                p1 = px.get(t, {}).get(d)
                v += amt * (p1 / p0) if (p1 and p0) else amt
            hold = {t: (amt * ((px.get(t, {}).get(d) or p0) / p0), px.get(t, {}).get(d) or p0) for t, (amt, p0) in hold.items()}
            nav = v
        if k < len(evs) and evs[k][0] == d:   # 이 날 종가에 갈아탐
            hold = {t: (nav * w, px.get(t, {}).get(d)) for t, w in evs[k][1].items()}
            hold = {t: (a, p0 if p0 else 1.0) for t, (a, p0) in hold.items()}
            k += 1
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
        rows = simulate(ev[p], px, days)
        if not rows:
            continue
        st = rows[0][0]
        q = [x for x in bench['QQQ'] if x[0] >= st]
        s = [x for x in bench['SPY'] if x[0] >= st]
        out['ports'][p] = {'series': [[d, round(v, 3)] for d, v in rows], 'm': metrics(rows, q, s, max(0, len(ev[p]) - 1), len(ev[p][-1][1])),
                           'changes': [{'d': d, 'n': len(w), 'from': f} for d, w, f in ev[p]]}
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
    print('selftest ok')


# 12/12 15:55 석스님 "모델 포트 비공개 아니니까 그냥 자물쇠 모양 지워주고 … 추천 4(공격·방어·노후·올라운드)의 목적은 클릭하면 보여주자 —
# 사람들이 자기에 맞는 포트를 따라가면서 보니까": 브리프 Port 탭이 잠금 없이 읽는 공개 판. 모델 포트 명세만 — 석스님 계좌·보유와 견준 칸
# (port_changes·port_checks — '뺀다·넣는다'는 내 포트 기준 말)은 넣지 않고, 글 칸에 계좌·석스님 보유 이야기가 섞이면 그 칸을 뺀다.
PUB_KEYS = ('at', 'picks', 'alternatives', 'paths', 'benchmarks', 'model_ports')
PRIVATE_WORDS = ('석스님', '계좌', '내 포트', '보유 중', '보유하신', '내 보유')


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


def public_picks(L):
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
    return {'v': 1, 'made': B.stamp(), 'from': os.path.basename(f), 'j': pj, 'etf_look': look, 'dropped': dropped}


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
    print('포트 운용 기록', len(out['ports']), '개 ·', out['start'], '~', out['asof'])
    pub = public_picks(arg('--ledger', '.'))
    if pub:
        pp = os.path.join(os.path.dirname(p), 'picks.json')
        with open(pp, 'w', encoding='utf-8') as f:
            json.dump(pub, f, ensure_ascii=False, separators=(',', ':'))
        print('공개 추천 포트', len((pub['j'].get('picks') or pub['j'].get('model_ports') or [])), '개 · 뺀 칸', len(pub['dropped']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
