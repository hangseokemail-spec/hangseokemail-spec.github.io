"""가운데 거래일이 빠진 일봉을 허브 일봉으로 메우고, 못 메우면 답에 밝히는지 본다. python3 ta/tests/test_gaps.py"""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import data as D, engine as E

T = 'NVDA'
D.prices.pool_dir = lambda: '/'                  # 풀이 있는 서버처럼
hub = D._from_hub(T, None)
day = hub['date'][-2]


def broken(t, asof):                             # 배당 조정이 1% 다르고 어제 봉이 빠진 풀
    b = copy.deepcopy(hub)
    for c in ('open', 'high', 'low', 'close'):
        b[c] = [v * 0.99 for v in b[c]]
    for c in ('date', 'open', 'high', 'low', 'close', 'volume'):
        del b[c][-2]
    return dict(b, src='pool:us_daily', stale=False)


D._from_pool = broken
b = D._bars(T)
assert b['date'] == hub['date'] and not b['gaps'], b['date'][-4:]
assert abs(b['close'][-2] / hub['close'][-2] - 0.99) < 1e-9 and len({len(b[c]) for c in ('date', 'open', 'close', 'volume')}) == 1
D._from_hub = lambda t, asof: None               # 메울 곳이 없으면 반쪽 답
o = E.signal(T, with_bars=True)
assert o['status'] == 'partial' and E.day_ko(day) in o['reason'], (o.get('status'), o.get('reason'))
print('빠진 거래일 메움 통과:', o['reason'])
