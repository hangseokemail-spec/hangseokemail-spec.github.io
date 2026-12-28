#!/usr/bin/env python3
"""시장 폭의 S&P 500 명단을 실제 명단으로 바꿨을 때 지난 값과 문턱을 넘는 날이 얼마나 달라지는지 센다. 앱이 읽는 파일은 건드리지 않는다.

  python3 core/data/spx_breadth_cmp.py            결과 core/data/audit/spx_breadth_cmp.json (시세 풀이 없으면 야후에서 바로 받는다)
"""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro_more as M  # noqa: E402
import prices as P  # noqa: E402

# 이 값을 읽는 코드의 문턱: 대세 무효 조건과 걸어 둔 조건 50, 바닥 신호 켜짐 20·꺼짐 30(turn_alert.py), 그림자 채점의 폭 60(shadow.py cell)
LINES = [('a50', 50), ('a50', 20), ('a50', 30), ('a200', 60), ('m10', 0)]


def compare(old, new):
    """두 시계열({날짜: 값 묶음})의 차이와, 문턱의 다른 쪽에 놓이는 날"""
    out, ds = {}, sorted(set(old) & set(new))
    for k, line in LINES:
        xs = [(d, old[d].get(k), new[d].get(k)) for d in ds]
        xs = [(d, a, b) for d, a, b in xs if a is not None and b is not None]
        flip = [[d, a, b] for d, a, b in xs if (a > line) != (b > line)]
        gap = [b - a for _, a, b in xs]
        out[f'{k}>{line}'] = {'days': len(xs), 'flip_n': len(flip), 'flip_2026': sum(d >= '2026' for d, *_ in flip), 'flip': flip, 'mean_gap': round(sum(gap) / len(gap), 2) if gap else None, 'max_gap': max(gap, key=abs, default=None)}
    return out


def main():
    uni = M.jload(os.path.join(M.HUB, 'chart', 'db', 'universe.json'), {}) or {}
    was = [x['t'].replace('.', '-') for x in uni.get('list', []) if x.get('t') and not x.get('auto')]      # 12/26까지 쓰던 명단
    now = [t.replace('.', '-') for t in (M.jload(os.path.join(HERE, 'index_members.json'), {}) or {}).get('sp500') or []]
    since = (dt.date.fromisoformat(M.KEEP_FROM) - dt.timedelta(days=420)).isoformat()
    res = P.get_daily(sorted(set(was) | set(now)), since=since, app='wind')
    bars = {s: [(r['date'], r['close'], None) for r in b if r.get('close')] for s, b in res.items()}
    kept = {d: v['spx'] for d, v in ((M.jload(M.series_path(M.HUB, 'us_breadth.json'), {}) or {}).get('data') or {}).items() if v.get('spx')}
    a, b = (M._breadth_of({s: bars[s] for s in v if s in bars}) for v in (was, now))
    out = {'at': M.now_kst().isoformat(timespec='minutes'), 'was': len(was), 'now': len(now), 'in': sorted(set(now) - set(was)), 'out': sorted(set(was) - set(now)),
           'no_bars': sorted((set(was) | set(now)) - set(bars)), 'stale': sorted(res.meta['stale']), 'direct': len(res.meta['direct']), 'last': [max(a, default=None), max(b, default=None)],
           'check_old': compare(kept, a), 'change': compare(a, b), 'last_row': [a[max(a)], b[max(b)]] if a and b else None, 'new': b}
    M.jsave(os.path.join(M.HUB, 'core', 'data', 'audit', 'spx_breadth_cmp.json'), out)
    print(json.dumps({k: {x: y for x, y in v.items() if x != 'flip'} for k, v in out['change'].items()}, ensure_ascii=False)[:900])
    return 0 if len(now) >= 495 and len(bars) >= 500 else 1


if __name__ == '__main__':
    sys.exit(main())
