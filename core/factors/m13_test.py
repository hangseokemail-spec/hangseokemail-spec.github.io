#!/usr/bin/env python3
"""후보 M13 시험 — 외국인 코스피 20영업일 누적 순매수(+) vs KOSPI 20·60거래일 뒤 (O-hq-핵심매크로-보탬, 2026-12-03).

사전등록: core/factors/macro_trial_2026-12-03_사전등록_보탬.md 2절. 풍향계 채택 판단이 아니다(별도 표, 결과만).
자료: core/series/kr_flow_daily.json(키움 ka10051 종합 줄 — kiwoom.py kr-flow-hist로 과거, kr로 매일) + 공동 시세 풀 ^KS11.
방식: 20영업일 누적 → 최근 3년(756, 최소 252) 백분위 → 스피어만 순위상관. 구간 장기(자료 처음~)·현행(2023-09-21~)·최근 26주.
표준 라이브러리만(서버 작은 자리).

    python3 core/factors/m13_test.py --hub .
"""
import argparse, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def rank(xs):
    o = sorted(range(len(xs)), key=lambda i: xs[i]); r = [0.0] * len(xs); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and xs[o[j + 1]] == xs[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(a, b):
    if len(a) < 30:
        return None
    ra, rb = rank(a), rank(b); n = len(a); ma = sum(ra) / n; mb = sum(rb) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra) ** .5; vb = sum((y - mb) ** 2 for y in rb) ** .5
    return round(cov / (va * vb), 4) if va and vb else None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--hub', default=os.path.abspath(os.path.join(HERE, '..', '..'))); a = ap.parse_args()
    sys.path.insert(0, os.path.join(a.hub, 'core', 'data'))
    import prices as P
    fl = json.load(open(os.path.join(a.hub, 'core', 'series', 'kr_flow_daily.json'), encoding='utf-8'))['data']
    bars = P.get_daily(['^KS11'], since='2015-01-01', app='factors', allow_fetch=True).get('^KS11') or []
    px = {r['date']: r['close'] for r in bars if r.get('close')}
    ds = [d for d in sorted(fl) if d in px and (fl[d].get('코스피') or {}).get('외국인') is not None]
    out = {'made': dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec='minutes'), 'id': 'M13',
           'what': '외국인 코스피 20영업일 누적 순매수(+, 억원) 3년 백분위 vs KOSPI 20·60거래일 뒤 수익률 순위상관',
           'days': len(ds), 'first': ds[0] if ds else None, 'last': ds[-1] if ds else None}
    if len(ds) < 300:
        out['verdict'] = f'판단 보류(자료 부족 — {len(ds)}일, 3년 백분위에 최소 272일 필요)'
    else:
        f = [fl[d]['코스피']['외국인'] for d in ds]
        cum = [sum(f[i - 19:i + 1]) if i >= 19 else None for i in range(len(f))]
        pct = []
        for i in range(len(cum)):
            w = [x for x in cum[max(0, i - 755):i + 1] if x is not None]
            pct.append(100 * sum(1 for x in w if x <= cum[i]) / len(w) if cum[i] is not None and len(w) >= 252 else None)
        allk = sorted(px); pos = {d: i for i, d in enumerate(allk)}
        def fwd(d, h):
            i = pos[d]; return px[allk[i + h]] / px[d] - 1 if i + h < len(allk) else None
        res = {}
        for h in (20, 60):
            pairs = [(pct[i], fwd(d, h), d) for i, d in enumerate(ds) if pct[i] is not None and fwd(d, h) is not None]
            res[f'kospi{h}_장기'] = spearman([p for p, _, _ in pairs], [r for _, r, _ in pairs])
            cur = [(p, r) for p, r, d in pairs if d >= '2023-09-21']
            res[f'kospi{h}_현행'] = spearman([p for p, _ in cur], [r for _, r in cur])
            last = pairs[-130:]
            res[f'kospi{h}_최근26주'] = spearman([p for p, _, _ in last], [r for _, r, _ in last])
        out['result'] = res
        vals = [res[k] for k in res if not k.endswith('최근26주')]
        out['verdict'] = '방향 맞음(4개 모두 0 이상)' if all(v is not None and v >= 0 for v in vals) else '방향 안 맞음 — 표시 전용'
        out['now'] = {'date': ds[-1], 'cum20': cum[-1], 'pct3y': round(pct[-1], 1) if pct[-1] is not None else None}
    p = os.path.join(a.hub, 'core', 'factors', 'macro_trial_2026-12-03_M13.json')
    json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False)[:600])
    return 0


if __name__ == '__main__':
    sys.exit(main())
