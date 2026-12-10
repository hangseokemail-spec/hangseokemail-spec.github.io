#!/usr/bin/env python3
"""자산관리사 꼭지·바닥 신호 되짚기 (2000~ SPY·QQQ·VIX, 공동 시세 풀만) → 장부 wealth/turn/thresholds.json.

  python3 core/wealth/turn_backtest.py run --ledger <seoks-ledger> [--hub <허브>]

- 바닥 공포: VIX가 30을 새로 넘은 날(앞 20거래일 안 넘음) → SPY 20·60거래일 뒤 오른 비율·평균
- 바닥 돌아섬: 공포 뒤 15거래일 안에 turn_alert의 돌아섬 조건 need개(2·3 둘 다 재서 60일 평균이 나은 쪽, 건수 8 이상일 때만 바꿈)
- 꼭지 흔들림: QQQ·SPY 200일선 이격이 문턱을 새로 넘은 날 → 20거래일 안 5% 넘게 흔들린 비율(평소와 비교)
시장 폭(50일선 위 비율)은 2023년부터만 있어 되짚기에는 VIX만 쓴다(한계는 파일 note에). 문턱 기본값은 turn_alert.TH.
과거 재생은 그날까지 알던 값만 쓴다(앞날 값 안 봄).
"""
import argparse, datetime as dt, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wbase as B  # noqa: E402
import turn_alert as T  # noqa: E402


def fwd(c, i, h):
    return (c[i + h] / c[i] - 1) * 100 if i + h < len(c) else None


def dd_within(c, i, h):
    if i + h >= len(c):
        return None
    hi, m = c[i], 0.0
    for x in c[i:i + h + 1]:
        hi = max(hi, x)
        m = min(m, (x / hi - 1) * 100)
    return m


def stat(vals, cond=lambda v: v > 0):
    v = [x for x in vals if x is not None]
    if not v:
        return {'n': 0}
    return {'n': len(v), 'hit': round(sum(1 for x in v if cond(x)) / len(v) * 100), 'avg': round(sum(v) / len(v), 2)}


def replay(spy, vix, th, need):
    """spy·vix: 날짜가 맞춰진 일봉 목록. → (공포 날 인덱스, 돌아섬 날 인덱스)."""
    c = [b['close'] for b in spy]
    v = [b['close'] for b in vix]
    fear, turn, last_fear, armed = [], [], None, True
    for i in range(60, len(c)):
        if v[i] >= th['fear_vix_on'] and max(v[i - 20:i]) < th['fear_vix_on']:
            fear.append(i)
        if v[i] >= th['fear_vix_on']:
            last_fear = i
        if last_fear is None or i - last_fear > th['turn_window']:
            armed = True
            continue
        if not armed:
            continue
        sub = spy[max(0, i - 80):i + 1]
        inp = {'vix': v[i], 'vix_hist': v[i - 19:i + 1], 'spy_bars': sub}
        M = T.market_state(inp, th)
        if M['turn_n'] >= need:
            turn.append(i)
            armed = False
    return fear, turn


def run(L, hub, bars=None, dry=False):
    th = T.thresholds(L)
    if bars is None:
        sys.path.insert(0, os.path.join(hub, 'core', 'data'))
        import prices as P
        r = P.get_daily(['SPY', 'QQQ', '^VIX'], since='1999-01-01', app='wealth', allow_fetch=False)
        bars = {k: list(v) for k, v in r.items()}
    days = sorted(set(b['date'] for b in bars.get('SPY', [])) & set(b['date'] for b in bars.get('^VIX', [])))
    if len(days) < 500:
        print('되짚기: 시세가 모자람 — 문턱 그대로')
        return None
    dset = set(days)
    pick = lambda s: [b for b in bars[s] if b['date'] in dset]  # noqa: E731
    spy, vix = pick('SPY'), pick('^VIX')
    c = [b['close'] for b in spy]
    best, res = None, {}
    for need in (2, 3):
        f, t = replay(spy, vix, th, need)
        res[need] = (f, t, stat([fwd(c, i, 60) for i in t]))
        s = res[need][2]
        if s.get('n', 0) >= 8 and (best is None or s['avg'] > res[best][2]['avg']):
            best = need
    need = best or th['turn_need']
    f, t, _ = res.get(need, res[3])
    S = {}
    sf20, sf60 = stat([fwd(c, i, 20) for i in f]), stat([fwd(c, i, 60) for i in f])
    S['bottom_fear'] = {'n': sf60.get('n'), 'up20': sf20.get('hit'), 'up60': sf60.get('hit'), 'avg60': sf60.get('avg'),
                        'line': f'2000년 뒤 VIX 30 첫 돌파 {sf60.get("n")}번, 60일 뒤 SPY 오른 때 {sf60.get("hit")}%·평균 {sf60.get("avg"):+.1f}%' if sf60.get('n') else ''}
    st20, st60 = stat([fwd(c, i, 20) for i in t]), stat([fwd(c, i, 60) for i in t])
    S['bottom_turn'] = {'n': st60.get('n'), 'up20': st20.get('hit'), 'up60': st60.get('hit'), 'avg60': st60.get('avg'), 'need': need,
                        'line': f'2000년 뒤 공포 뒤 돌아섬 {st60.get("n")}번, 60일 뒤 SPY 오른 때 {st60.get("hit")}%·평균 {st60.get("avg"):+.1f}%' if st60.get('n') else ''}
    base = stat([dd_within(c, i, 20) for i in range(200, len(c))], lambda v: v <= -5)
    for sym, lim in (('QQQ', th['gap200']['ai']), ('SPY', 12.0)):
        cc = [b['close'] for b in pick(sym)] if sym in bars else []
        ev = []
        for i in range(201, len(cc)):
            g = cc[i] / (sum(cc[i - 199:i + 1]) / 200) - 1
            gp = cc[i - 1] / (sum(cc[i - 200:i]) / 200) - 1
            if g * 100 >= lim > gp * 100 and (not ev or i - ev[-1] > 20):
                ev.append(i)
        s = stat([dd_within(cc, i, 20) for i in ev], lambda v: v <= -5)
        S[f'top_gap_{sym}'] = {'n': s.get('n'), 'shake20': s.get('hit'), 'base_shake20': base.get('hit'), 'lim': lim,
                               'line': f'{sym} 200일선 +{lim:g}% 넘은 {s.get("n")}번, 20일 안 5% 넘게 흔들린 때 {s.get("hit")}%(평소 {base.get("hit")}%)' if s.get('n') else ''}
    doc = {'made': B.stamp(), 'from': days[0], 'to': days[-1], 'th': {'turn_need': need}, 'stats': S,
           'note': '시장 폭은 2023년부터만 있어 되짚기는 VIX·SPY·QQQ만. 꼭지 강 문턱은 1월 과거 재생으로 확정(그때까지 그림자). core/wealth/turn_backtest.py'}
    if not dry:
        B.write(os.path.join(L, 'wealth', 'turn', 'thresholds.json'), doc, mode=0o644)
    print(f'되짚기 {days[0]}~{days[-1]}: 공포 {S["bottom_fear"]["n"]}번 · 돌아섬 {S["bottom_turn"]["n"]}번(need {need})')
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['run'])
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--hub', default=B.HUB)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    run(os.path.abspath(a.ledger), os.path.abspath(a.hub), dry=a.dry)


if __name__ == '__main__':
    main()
