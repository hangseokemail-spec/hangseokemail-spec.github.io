#!/usr/bin/env python3
"""자산관리사 성적표 (2판 ②, JUDGE.md 7절 — 설득의 근거는 감이 아니라 숫자. 서버 코드, 매일 07:40, 토큰 0).

  python3 core/wealth/scoreboard.py run --ledger <seoks-ledger> [--hub <허브>] [--dry]
    채점(시세는 공동 시세 풀만 — 새로 받지 않음):
      시장 신호(장부 wealth/turn/log.jsonl 바닥·꼭지, 그림자 포함): 20·60거래일 뒤 — 바닥은 SPY가 올랐나, 꼭지는 그 사이 5% 넘게 흔들렸나
      종목 알림(내 종목·약정·표결 '보유 안 함'): 1·3개월(21·63거래일) 뒤 — 따랐다면(SPY로 옮김) vs 그대로(그 종목)
      판단(wealth/judgments/**): 종목 '나라면' 뺀다·줄인다 → 그 종목이 SPY보다 못했나 / 더 산다 → 나았나 (1·3개월)
      대안(판단의 alternatives[] out·in): 3·6·12개월(63·126·252거래일) 뒤 넣은 것 평균 − 뺀 것 평균
    → 장부 wealth/scoreboard.json {made, n, ref(30건 전이면 '참고'), groups, line(첫 화면 한 줄), month(월간 요약 한 줄), recent}
공개 허브에는 아무것도 쓰지 않는다. 출력에 종목 이름을 찍지 않는다.
"""
import argparse, datetime as dt, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402

H_SIG, H_STOCK, H_ALT = (20, 60), (21, 63), (63, 126, 252)
GROUP_KO = {'market_bottom': '바닥 신호', 'market_top': '꼭지 신호', 'stock_alert': '종목 알림', 'judgment': '판단', 'alternative': '대안'}


def _idx(bars, day):
    for i, b in enumerate(bars):
        if b['date'] >= day:
            return i
    return None


def ret(bars, day, h):
    """day(그날 또는 다음 거래일) 종가 → h거래일 뒤 종가 수익률 %. 아직 안 됐으면 None."""
    i = _idx(bars or [], day)
    if i is None or i + h >= len(bars):
        return None
    a, b = bars[i].get('adjclose') or bars[i]['close'], bars[i + h].get('adjclose') or bars[i + h]['close']
    return (b / a - 1) * 100 if a else None


def maxdd(bars, day, h):
    i = _idx(bars or [], day)
    if i is None or i + h >= len(bars):
        return None
    c = [x.get('adjclose') or x['close'] for x in bars[i:i + h + 1]]
    hi, m = c[0], 0.0
    for x in c:
        hi = max(hi, x)
        m = min(m, (x / hi - 1) * 100)
    return m


def items_from(L):
    """장부 → 채점할 항목 [{group, day, ticker?, dir?, out?, in?, ref}]."""
    it = []
    for r in B.read_jsonl(os.path.join(L, 'wealth', 'turn', 'log.jsonl')):
        day = str(r.get('at') or '')[:10]
        if r.get('kind') == 'bottom':
            it.append({'group': 'market_bottom', 'day': day, 'ref': r.get('id'), 'level': r.get('level'), 'shadow': r.get('shadow')})
        elif r.get('kind') == 'top':
            it.append({'group': 'market_top', 'day': day, 'ref': r.get('id'), 'level': r.get('level'), 'shadow': r.get('shadow')})
        elif r.get('kind') == 'stock' and r.get('sent'):
            tk = str(r.get('target') or '').split(':', 1)[-1]
            it.append({'group': 'stock_alert', 'day': day, 'ticker': tk, 'dir': 'sell', 'ref': r.get('id')})
    for a in B.read_jsonl(os.path.join(L, 'wealth', 'alerts.jsonl')):
        if a.get('kind') in ('pledge', 'vote'):
            tk = str(a.get('target') or '').split(':', 1)[-1]
            it.append({'group': 'stock_alert', 'day': str(a.get('at') or '')[:10], 'ticker': tk, 'dir': 'sell', 'ref': a.get('id')})
    for p in sorted(glob.glob(os.path.join(L, 'wealth', 'judgments', '*', '*.json'))):
        j = B.load(p, {}) or {}
        name = os.path.basename(p)
        day = f'{name[:4]}-{name[4:6]}-{name[6:8]}' if name[:8].isdigit() else str(j.get('at') or '')[:10]
        ref = os.path.relpath(p, L)
        for s in j.get('stocks') or []:
            me = str(s.get('me') or s.get('나라면') or s.get('verdict') or '')
            d = 'sell' if any(x in me for x in ('뺀다', '줄인다', 'sell', 'trim')) else 'buy' if any(x in me for x in ('더 산다', 'add', 'buy')) else None
            if d and s.get('ticker'):
                it.append({'group': 'judgment', 'day': day, 'ticker': s['ticker'], 'dir': d, 'ref': ref})
        for k, a in enumerate(j.get('alternatives') or []):
            o, n = a.get('out') or [], a.get('in') or []
            if o or n:
                it.append({'group': 'alternative', 'day': day, 'out': o, 'in': n, 'ref': f'{ref}#{k}', 'name': a.get('name') or a.get('kind')})
    return it


def score(items, bars):
    """→ 채점된 항목(채점할 수 있는 기간만 칸이 참)."""
    spy = bars.get('SPY') or []
    out = []
    for x in items:
        r = dict(x)
        g = x['group']
        if g == 'market_bottom':
            r['h'] = {h: (lambda v: None if v is None else v > 0)(ret(spy, x['day'], h)) for h in H_SIG}
        elif g == 'market_top':
            r['h'] = {h: (lambda v: None if v is None else v <= -5)(maxdd(spy, x['day'], h)) for h in H_SIG}
        elif g in ('stock_alert', 'judgment'):
            r['h'] = {}
            for h in H_STOCK:
                a, s = ret(bars.get(x['ticker']), x['day'], h), ret(spy, x['day'], h)
                if a is None or s is None:
                    r['h'][h] = None
                    continue
                r.setdefault('edge', {})[h] = round((s - a) if x['dir'] == 'sell' else (a - s), 2)   # 따랐다면 − 그대로
                r['h'][h] = r['edge'][h] > 0
        elif g == 'alternative':
            r['h'] = {}
            for h in H_ALT:
                rin = [ret(bars.get(t), x['day'], h) for t in x['in']]
                rout = [ret(bars.get(t), x['day'], h) for t in x['out']]
                if any(v is None for v in rin + rout) or not (rin or rout):
                    r['h'][h] = None
                    continue
                e = (sum(rin) / len(rin) if rin else 0) - (sum(rout) / len(rout) if rout else 0)
                r.setdefault('edge', {})[h] = round(e, 2)
                r['h'][h] = e > 0
        out.append(r)
    return out


def summarize(scored, t=None):
    t = t or B.now()
    groups = {}
    for r in scored:
        g = groups.setdefault(r['group'], {'n': 0, 'scored': {}, 'hit': {}})
        g['n'] += 1
        for h, v in (r.get('h') or {}).items():
            if v is None:
                continue
            g['scored'][str(h)] = g['scored'].get(str(h), 0) + 1
            g['hit'][str(h)] = g['hit'].get(str(h), 0) + (1 if v else 0)
    for g in groups.values():
        g['rate'] = {h: round(g['hit'][h] / g['scored'][h] * 100) for h in g['scored']}
    n = sum(max(g['scored'].values(), default=0) for g in groups.values())
    ref = n < 30
    parts = []
    for k in ('judgment', 'stock_alert', 'market_bottom', 'market_top', 'alternative'):
        g = groups.get(k)
        if g and g['scored']:
            h = max(g['scored'], key=lambda x: g['scored'][x])
            parts.append(f'{GROUP_KO[k]} {g["hit"][h]}/{g["scored"][h]} 맞음')
    line = ('성적표: ' + ' · '.join(parts) if parts else '성적표: 아직 채점할 만큼 지나지 않음') + (' (30건 전 — 참고)' if ref and parts else '')
    pm = (t.replace(day=1) - dt.timedelta(days=1)).strftime('%Y-%m')
    mon = [r for r in scored if r['day'][:7] == pm]
    mh = [v for r in mon for v in (r.get('h') or {}).values() if v is not None]
    month = f'{pm} 판단·알림 {len(mon)}건 — 채점된 {len(mh)}칸 중 맞음 {sum(mh)}' + (' (참고)' if ref else '') if mon else ''
    return {'n': n, 'ref': ref, 'groups': groups, 'line': line, 'month': month}


def run(L, hub, dry=False, t=None):
    t = t or B.now()
    items = items_from(L)
    syms = sorted({'SPY'} | {x['ticker'] for x in items if x.get('ticker')} | {s for x in items for s in (x.get('in') or []) + (x.get('out') or [])})
    bars = {}
    if items:
        try:
            sys.path.insert(0, os.path.join(hub, 'core', 'data'))
            import prices as P
            since = min(x['day'] for x in items if x.get('day')) or '2026-01-01'
            r = P.get_daily(syms, since=since, app='wealth', allow_fetch=False)
            bars = {k: list(v) for k, v in r.items()}
        except Exception as e:  # noqa: BLE001
            print(f'시세 풀 못 읽음: {type(e).__name__}')
    sc = score(items, bars)
    S = summarize(sc, t)
    doc = {'made': B.stamp(t), **S, 'recent': [{k: v for k, v in r.items() if k in ('group', 'day', 'ref', 'h', 'edge', 'name', 'shadow')}
                                               for r in sorted(sc, key=lambda r: r['day'])[-50:]],
           'how': 'core/wealth/scoreboard.py — 시장 신호 20·60거래일, 종목 알림·판단 21·63거래일(따랐다면 SPY vs 그대로), 대안 63·126·252거래일'}
    if not dry:
        B.write(os.path.join(L, 'wealth', 'scoreboard.json'), doc, mode=0o644)
    print(f'자산관리사 성적표: 항목 {len(items)} · 채점 {S["n"]}' + (' (참고)' if S['ref'] else ''))
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    run(os.path.abspath(a.ledger), os.path.abspath(a.hub), a.dry)


if __name__ == '__main__':
    main()
