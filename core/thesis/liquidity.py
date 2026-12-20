#!/usr/bin/env python3
"""유동성 국면·한 달 예측 장부 (석스님 12/20 19:27 "주식은 결국 유동성의 함수 — 꾸준히 추적하고 예측해보는 시스템").

감각은 석코노미(살갗 — 풍향계 유동성 2판)가 맡고, 이 파일은 뇌 쪽 몫: 허브에 이미 있는 자료로 하루 한 번
① 유동성 지수 L(돈이 풀리는 쪽 +)과 국면(풀림·중립·조임) ② 국면이 바뀌면 사건 창고에서 닮은 국면 꺼낼 낱말
③ 한 달(20거래일) 뒤 L 방향 예측 한 줄(코드 기준선)을 장부에 적고, 한 달 뒤 코드가 채점한다. 규칙 LIQUIDITY.md.

자료(새로 모으지 않음): core/series/us_liq.json(지준 WRESBAL·역레포·세계 중앙은행, 서버가 매일 갱신),
core/series/tga_daily.json(재무부 DTS 일별), 시세 풀 HYG·IEF·UUP·SHY·SPY(core/data/prices).
알려진 날(known) 지연: 주간 지준·세계 중앙은행은 기준일 +2일, TGA +1일 — 그날 아침 몰랐던 값은 안 씀.

    python3 core/thesis/liquidity.py today [--date YYYY-MM-DD] [--log brief:<판>]   # 오늘 국면 + 예측 줄(--log면 장부에)
    python3 core/thesis/liquidity.py backtest      # 2024-09~: L이 한 달 뒤 L·SPY를 맞히나(참고)
    python3 core/thesis/liquidity.py score         # 장부 채점(한 달 지난 줄)
    python3 core/thesis/liquidity.py selftest
"""
import argparse
import bisect
import datetime as dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
D = os.path.join(HERE, 'liquidity')
LEDGER = os.path.join(D, 'ledger.jsonl')
HZ = 20            # 한 달
ZWIN = 252         # 변화량을 1년 창으로 표준화
TH = 0.5           # 국면 문턱
LAG = {'reserves': 2, 'global_cb': 2, 'rrp': 1, 'tga': 1}
# (이름, 자료, 방식, 부호: 돈 풀리는 쪽 +)
COMP = [('지준 13주', 'reserves', ('pct', 65), +1),
        ('재무부 현금+역레포 20일', 'tga+rrp', ('diff', 20), -1),   # 역레포가 0 근처라 따로 z를 내면 잡음이 커짐 — 합쳐서 '연준 밖으로 빠진 돈'
        ('세계 중앙은행 13주', 'global_cb', ('pct', 65), +1),
        ('신용(HYG/IEF) 20일', 'HYG/IEF', ('lr', 20), +1),
        ('달러(UUP) 20일', 'UUP', ('lr', 20), -1),
        ('단기채(SHY) 20일 — 2년물 금리 하락 +', 'SHY', ('lr', 20), +1)]
TICK = ['HYG', 'IEF', 'UUP', 'SHY', 'SPY']


def _d(s):
    return dt.date.fromisoformat(s[:10])


def load_series():
    u = json.load(open(os.path.join(HUB, 'core', 'series', 'us_liq.json'), encoding='utf-8'))['hist']
    t = json.load(open(os.path.join(HUB, 'core', 'series', 'tga_daily.json'), encoding='utf-8'))['rows']
    S = {k: [(d, float(v)) for d, v in u[k] if v is not None] for k in ('reserves', 'rrp', 'global_cb')}
    S['tga'] = [(d, float(v)) for d, v in t if v is not None]
    return S


def load_px(cache=None):
    sys.path.insert(0, HERE)
    import analog as AN
    px = AN.load_px(TICK, cache, since='2022-06-01')
    cal = AN.calendar(px)
    return cal, AN.aligned(px, cal)


def asof_val(rows, day, lag):
    """day 아침에 알 수 있던 마지막 값(기준일 + lag일 ≤ day)."""
    lim = (_d(day) - dt.timedelta(days=lag)).isoformat()
    ds = [r[0] for r in rows]
    i = bisect.bisect_right(ds, lim) - 1
    return rows[i][1] if i >= 0 else None


def build(S, cal, A):
    """거래일마다 성분 원값(변화량) → 1년 창 z → L."""
    raw = {c[0]: [None] * len(cal) for c in COMP}
    lvl = {}
    for k in ('reserves', 'rrp', 'global_cb', 'tga'):
        lvl[k] = [asof_val(S[k], d, LAG[k]) for d in cal]
    for k in ('HYG', 'IEF', 'UUP', 'SHY'):
        lvl[k] = A.get(k) or [None] * len(cal)
    lvl['tga+rrp'] = [(t + (r or 0) if t is not None else None) for t, r in zip(lvl['tga'], lvl['rrp'])]
    lvl['HYG/IEF'] = [(h / i if h and i else None) for h, i in zip(lvl['HYG'], lvl['IEF'])]
    for name, src, (how, n), sg in COMP:
        x = lvl[src]
        for i in range(n, len(cal)):
            a, b = x[i - n], x[i]
            if a is None or b is None:
                continue
            if how == 'pct':
                v = (b / a - 1) * 100 if a else None
            elif how == 'diff':
                v = b - a
            else:
                v = math.log(b / a) if a > 0 and b > 0 else None
            raw[name][i] = None if v is None else sg * v
    z = {c[0]: [None] * len(cal) for c in COMP}
    for name in raw:
        r = raw[name]
        for i in range(len(cal)):
            if r[i] is None:
                continue
            w = [v for v in r[max(0, i - ZWIN):i] if v is not None]
            if len(w) < 120:
                continue
            m = sum(w) / len(w)
            sd = math.sqrt(sum((v - m) ** 2 for v in w) / len(w)) or 1e-9
            z[name][i] = max(-3, min(3, (r[i] - m) / sd))
    L = []
    for i in range(len(cal)):
        vs = [z[n][i] for n in z if z[n][i] is not None]
        L.append(round(sum(vs) / len(vs), 3) if len(vs) >= 5 else None)
    return raw, z, L


def regime(v):
    if v is None:
        return None
    return '풀림' if v >= TH else '조임' if v <= -TH else '중립'


def forecast(L, i):
    """코드 기준선: 한 달 뒤 L이 오늘보다 오를 확률. L은 평균으로 되돌아가는 성질(20일 변화 성분) → 높으면 내려갈 쪽.
    p = 0.5 − 0.15·L(0.2~0.8로 자름). 이 규칙은 backtest 결과로 다시 등록해 고친다."""
    if L[i] is None:
        return None
    p = max(0.2, min(0.8, 0.5 - 0.15 * L[i]))
    return round(p, 3)


def cmd_today(a):
    S = load_series()
    cal, A = load_px(a.cache)
    day = a.date or dt.date.today().isoformat()
    k = [j for j, d in enumerate(cal) if d < day]
    if not k:
        sys.exit('시세 없음')
    i = k[-1]
    raw, z, L = build(S, cal, A)
    reg = regime(L[i])
    prev = next((regime(L[j]) for j in range(i - 5, -1, -1) if L[j] is not None), None) if i >= 5 else None
    turned = bool(reg and prev and reg != prev and all(regime(L[j]) == reg for j in range(i - 2, i + 1) if L[j] is not None))
    p = forecast(L, i)
    out = {'date': day, 'us_close': cal[i], 'L': L[i], 'regime': reg, 'regime_5d_ago': prev, 'turned': turned,
           'parts': {n: (round(z[n][i], 2) if z[n][i] is not None else None) for n in z},
           'forecast_1m': {'target': 'L 한 달(20거래일) 뒤 > 오늘', 'p_up': p, 'by': 'code-baseline-v1'},
           'recall_hint': ({'text': f"유동성 {reg} 전환 연준 지준 재무부 현금 신용 스프레드 달러", 'tags': '유동성,연준,금리'} if turned else None),
           'note': 'L = 6개 성분 z 평균(돈 풀리는 쪽 +). 국면 ±0.5. 참고 — 매매 신호 아님(LIQUIDITY.md).'}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if a.log and p is not None:
        rows = _rows()
        if not any(r['ed'] == day and r['by'] == 'code-baseline-v1' for r in rows):
            os.makedirs(D, exist_ok=True)
            with open(LEDGER, 'a', encoding='utf-8') as f:
                f.write(json.dumps({'id': f'LQ-{day}-code', 'ed': day, 'base_close': cal[i], 'L0': L[i], 'regime': reg,
                                    'p_up': p, 'hz': HZ, 'by': 'code-baseline-v1', 'where': a.log,
                                    'at': dt.datetime.now().isoformat(timespec='minutes')}, ensure_ascii=False) + '\n')
    return out


def _rows():
    if not os.path.exists(LEDGER):
        return []
    return [json.loads(l) for l in open(LEDGER, encoding='utf-8') if l.strip()]


def cmd_add(a):
    """편집장·모델의 판단 줄(이유 있는 날만): --p 한 달 뒤 L 오를 확률, --why 기전(TGA 세금일·국채 발행·QT·FOMC 등)."""
    if not (0.05 <= a.p <= 0.95):
        sys.exit('p는 0.05~0.95')
    rows = _rows()
    if any(r['ed'] == a.ed and r['by'] == a.by for r in rows):
        sys.exit('같은 판·같은 이가 이미 적음')
    os.makedirs(D, exist_ok=True)
    with open(LEDGER, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'id': f'LQ-{a.ed}-{a.by}', 'ed': a.ed, 'p_up': a.p, 'hz': HZ, 'by': a.by, 'why': a.why,
                            'model': a.model, 'at': dt.datetime.now().isoformat(timespec='minutes')}, ensure_ascii=False) + '\n')
    print('적음')


def cmd_score(a):
    S = load_series()
    cal, A = load_px(a.cache)
    _, _, L = build(S, cal, A)
    out = []
    for r in _rows():
        k = [j for j, d in enumerate(cal) if d < r['ed']]
        if not k or k[-1] + HZ >= len(cal) or L[k[-1]] is None or L[k[-1] + HZ] is None:
            out.append({'id': r['id'], 'state': '열림'})
            continue
        i = k[-1]
        up = L[i + HZ] > L[i]
        spy = math.log(A['SPY'][i + HZ] / A['SPY'][i])
        out.append({'id': r['id'], 'by': r['by'], 'state': '채점', 'up': up, 'brier': round((r['p_up'] - up) ** 2, 4),
                    'spy_1m': round(spy, 4), 'L0': L[i], 'L1': L[i + HZ]})
    sc = [x for x in out if x['state'] == '채점']
    by = {}
    for x in sc:
        by.setdefault(x['by'], []).append(x['brier'])
    res = {'asof': cal[-1], 'n': len(sc), 'open': len(out) - len(sc),
           'brier_by': {k: round(sum(v) / len(v), 4) for k, v in by.items()}, 'brier_coin': 0.25, 'rows': out}
    os.makedirs(D, exist_ok=True)
    json.dump(res, open(os.path.join(D, 'score.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ('asof', 'n', 'open', 'brier_by', 'brier_coin')}, ensure_ascii=False))


def _rank_corr(x, y):
    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0] * len(v)
        for n, i in enumerate(o):
            r[i] = n
        return r
    a, b = rk(x), rk(y)
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    return cov / math.sqrt(sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b))


def cmd_backtest(a):
    S = load_series()
    cal, A = load_px(a.cache)
    _, _, L = build(S, cal, A)
    idx = [i for i in range(len(cal) - HZ) if L[i] is not None and L[i + HZ] is not None]
    if len(idx) < 60:
        sys.exit(f'자료 모자람({len(idx)})')
    dL = [L[i + HZ] - L[i] for i in idx]
    lv = [L[i] for i in idx]
    spy = [math.log(A['SPY'][i + HZ] / A['SPY'][i]) for i in idx]
    br_code = sum((max(0.2, min(0.8, 0.5 - 0.15 * L[i])) - (L[i + HZ] > L[i])) ** 2 for i in idx) / len(idx)
    mom = [i for i in idx if i >= HZ and L[i - HZ] is not None]
    br_mom = sum(((0.6 if L[i] > L[i - HZ] else 0.4) - (L[i + HZ] > L[i])) ** 2 for i in mom) / len(mom)
    reg = {}
    for i, s in zip(idx, spy):
        reg.setdefault(regime(L[i]), []).append(s)
    res = {'from': cal[idx[0]], 'to': cal[idx[-1]], 'days': len(idx), 'independent_months': len(idx) // HZ,
           'corr_L_vs_next_dL': round(_rank_corr(lv, dL), 3),
           'corr_L_vs_SPY_1m': round(_rank_corr(lv, spy), 3),
           'brier_code_baseline': round(br_code, 4), 'brier_momentum': round(br_mom, 4), 'brier_coin': 0.25,
           'spy_1m_by_regime_pct': {k: {'n': len(v), 'mean': round(sum(v) / len(v) * 100, 2)} for k, v in reg.items()},
           'note': '겹치는 20일 창 — 독립 표본은 independent_months 정도. 참고만, 판정 기준 아님.'}
    os.makedirs(D, exist_ok=True)
    json.dump(res, open(os.path.join(D, 'backtest.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


def selftest():
    rows = [('2026-01-05', 1.0), ('2026-01-12', 2.0)]
    assert asof_val(rows, '2026-01-13', 2) == 1.0 and asof_val(rows, '2026-01-14', 2) == 2.0 and asof_val(rows, '2026-01-06', 2) is None
    assert regime(0.6) == '풀림' and regime(-0.5) == '조임' and regime(0.1) == '중립' and regime(None) is None
    assert forecast([2.0], 0) == 0.2 and forecast([0.0], 0) == 0.5
    # 미래 값이 오늘 L을 바꾸지 않는지: 자료 뒤를 잘라도 앞쪽 L이 같아야 함
    S = load_series()
    cal, A = load_px(None)
    _, _, L1 = build(S, cal, A)
    cut = len(cal) - 30
    S2 = {k: [r for r in v if r[0] <= cal[cut]] for k, v in S.items()}
    A2 = {k: (v[:cut + 1] if v else v) for k, v in A.items()}
    _, _, L2 = build(S2, cal[:cut + 1], A2)
    assert L1[:cut + 1] == L2, '앞보기 누설'
    print('liquidity selftest 통과 — 마지막', cal[-1], 'L', L1[-1], regime(L1[-1]))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd')
    t = sp.add_parser('today'); t.add_argument('--date'); t.add_argument('--log'); t.add_argument('--cache')
    q = sp.add_parser('add'); q.add_argument('--ed', required=True); q.add_argument('--p', type=float, required=True)
    q.add_argument('--why', required=True); q.add_argument('--by', required=True); q.add_argument('--model')
    s = sp.add_parser('score'); s.add_argument('--cache')
    b = sp.add_parser('backtest'); b.add_argument('--cache')
    sp.add_parser('selftest')
    x = ap.parse_args()
    if x.cmd == 'selftest':
        selftest()
    else:
        {'today': cmd_today, 'add': cmd_add, 'score': cmd_score, 'backtest': cmd_backtest}.get(x.cmd, lambda _: ap.print_help())(x)
