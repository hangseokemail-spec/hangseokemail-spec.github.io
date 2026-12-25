#!/usr/bin/env python3
"""예비 시세 시험(swap_test.py)의 시험 — 네트워크 없이, 임시 폴더에서만. python3 core/data/test_swap.py"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import prices as P  # noqa: E402
import swap_test as S  # noqa: E402

W = ['2026-12-21', '2026-12-22', '2026-12-23', '2026-12-24']
near = lambda a, b: abs(a - b) < 1e-9
row = lambda d, c, dv=0.0, sp=0.0: (d, c, dv, sp)
base = [row('2026-12-18', 100.0)] + [row(d, 100.0) for d in W]
same = {d: 100.0 for d in W}

# ① 같은 종가면 비율이 모두 1
assert all(x == (1, 1, 1) for x in S.patch_of(base, same, W).values())
# ② 배당: 배당락 앞은 그대로, 뒤는 조정가만 배당만큼 낮아진다
p = S.patch_of([base[0], base[1], row(W[1], 100.0, 2.0), base[3], base[4]], same, W)
assert p[W[0]] == (1, 1, 1) and near(p[W[1]][2], .98) and near(p[W[3]][2], .98) and p[W[3]][1] == 1, p
# ③ 2대1 분할: 야후는 지난 값을 반으로 고쳐 준다. 분할 전 체결가(200)를 지금 기준으로 읽고, 보정을 모르는 판은 분할 날부터 반 토막
sp = [row('2026-12-18', 100.0), row(W[0], 100.0), row(W[1], 100.0, 0.0, 2.0), row(W[2], 100.0), row(W[3], 100.0)]
for first in (200.0, 100.0):                      # 원천이 체결가로 주든, 이미 고친 값으로 주든
    p = S.patch_of(sp, {**same, W[0]: first}, W)
    assert near(p[W[0]][0], 1) and p[W[0]][1] == 1 and near(p[W[1]][1], .5) and near(p[W[3]][2], .5), (first, p)
# ④ 가운데 하루가 비면 그 뒤부터만, 마지막 날이 비면 바꾸지 않는다
assert sorted(S.patch_of(base, {k: v for k, v in same.items() if k != W[1]}, W)) == W[2:]
assert S.patch_of(base, {k: v for k, v in same.items() if k != W[3]}, W) == {}
# ⑤ 판마다 곱하는 값
q = S.patch_of([base[0], base[1], row(W[1], 100.0, 2.0), base[3], base[4]], {**same, W[3]: 101.0}, W)
B, R, F = (S.Swap({'A': q}, m) for m in S.MODES)
assert B.close('A', W[3]) == 1 and near(R.close('A', W[3]), 1.01) and near(F.adj('A', W[3])[0], 1.01) and F.adj('A', W[3])[1] == 1 and near(R.adj('A', W[3])[1], .98)
assert F.knows_div('A', W[1]) and not R.knows_div('A', W[1]) and R.knows_div('A', '2026-09-01') and R.knows_div('B', W[1])
# ⑥ 같은 날을 여러 번 받았으면 나중 것. 깨진 파일과 0원은 버린다
with tempfile.TemporaryDirectory() as t:
    def put(day, syms, raw=None):
        os.makedirs(os.path.join(t, day))
        with open(os.path.join(t, day, 'us_daily.json'), 'w') as f:
            f.write(raw or json.dumps({'syms': syms}))
    put('2026-12-23', {'A': [[W[0], 1, 1, 1, 10.0, 5], [W[1], 1, 1, 1, 11.0, 5]]})
    put('2026-12-24', {'A': [[W[1], 1, 1, 1, 12.0, 5], [W[2], 1, 1, 1, 0, 5]]})
    put('2026-12-25', None, '{깨짐')
    a, files = S.alt_closes(t, W[0])
    assert a == {'A': {W[0]: 10.0, W[1]: 12.0}} and files == ['2026-12-23', '2026-12-24'], (a, files)
# ⑦ 까닭 가르기: 배당 탓, 종가 탓, 함께 재는 종목 탓
ev = {'A': [(W[1], '배당 2')], 'SPY': [(W[1], '배당 1')]}
pt = {'A': q, 'B': S.patch_of(base, same, W), 'SPY': q}
assert S.why('ta', 'A', W[2], pt, ev, True, [])[0] == 'adjust' and '12-22 배당 2' in S.why('ta', 'A', W[2], pt, ev, True, [])[1]
assert S.why('chart', 'B', W[2], pt, ev, True, ['SPY']) == ('adjust_peers', '함께 재는 종목이나 시장 값에서 배당·분할이 빠짐: SPY 12-22 배당 1')
assert S.why('chart', 'A', W[3], pt, ev, False, [])[0] == 'close' and S.why('chart', 'B', W[3], pt, ev, False, [])[0] == 'peers'
# ⑧ 원천으로 나가는 길이 막혀 있다
for f in (P.yahoo_daily, P.yahoo_spark, P.http_json):
    try:
        f('SPY')
        raise SystemExit('야후를 부를 수 있음')
    except RuntimeError as e:
        assert '원천을 부르지' in str(e)
# ⑨ 풀 CSV의 끝만 읽어도 통째로 읽은 것과 같다
with tempfile.TemporaryDirectory() as t:
    import datetime as dt
    d0 = dt.date(2020, 1, 1)
    rows = [dict(date=(d0 + dt.timedelta(days=i)).isoformat(), open=1.0, high=1.0, low=1.0, close=100 + i / 7, adjclose=99 + i / 7, volume=123456789.0, div=.5 if i % 63 == 0 else 0, split=2.0 if i == 1990 else 0) for i in range(2000)]
    f = os.path.join(t, 'A.csv')
    P.write_bars(f, rows)
    full = [(r['date'], r['close'], r['div'], r['split']) for r in P.read_bars(f)][-60:]
    assert S.tail_bars(f, 60) == full and S.tail_bars(f, 5) == full[-5:] and S.tail_bars(f, 9999)[-60:] == full and S.tail_bars(f + 'x') == []
# ⑩ 예비 시세가 없으면 '같다'고 하지 않고 실패로 끝난다
with tempfile.TemporaryDirectory() as t:
    o = os.path.join(t, 'o.json')
    e = {k: v for k, v in os.environ.items() if k not in ('KIWOOM_DATA', 'PRICE_POOL_DIR')} | {'RUNNER_ROOT': t}
    if not os.path.isdir('/srv/seoks/data/alpaca'):
        r = subprocess.run([sys.executable, os.path.join(HERE, 'swap_test.py'), 'run', '--hub', HUB, '--src', 'alpaca', '--out', o], env=e, capture_output=True, text=True)
        assert r.returncode == 1 and json.load(open(o))['state'] == 'no_data', r.stderr[-400:]
# ⑪ 거의 바꿔 보지 못했거나 기준 판이 화면과 다르면 '같음'이 아니다
x = lambda n=100, same=100, ch=(): {'ta': {'name': '타점', 'changes': list(ch), 'live_check': {'n': n, 'same': same}}}
c = lambda k, none=(): {'ta': {'cells': 100 * S.N, 'swapped': k * S.N, 'none': list(none)}}
assert S.verdict(x(), c(100), {}) == ('same', []) and S.verdict(x(ch=[1]), c(100), {})[0] == 'diff'
assert S.verdict(x(), c(1), {})[0] == 'partial' and S.verdict(x(n=0, same=0), c(100), {})[0] == 'partial' and S.verdict(x(same=50), c(100), {})[0] == 'partial'
assert S.verdict(x(), c(79, ['^VIX']), {})[0] == 'partial' and S.verdict(x(), c(80, ['^VIX']), {})[0] == 'same'
assert S.verdict(x(), c(100), {'ta': '실패'})[0] == 'error' and S.verdict({}, {}, {})[0] == 'error'
# ⑫ 못 낸 답은 같은 것으로도 달라진 것으로도 세지 않는다
k = ('A', W[2])
z = lambda b, r, f: S.compare('ta', {'base': b, 'raw': r, 'fixed': f}, {}, {}, W, '/없는곳', [])
assert (z({k: '매수'}, {}, {k: '매수'})['diff_raw'], z({k: '매수'}, {}, {k: '매수'})['void']) == (0, 1)
v = z({k: '판정 안 함: 종가 없음'}, {k: '판정 안 함: 종가 없음'}, {k: '판정 안 함: 종가 없음'})
assert v['void'] == 1 and S.verdict({'ta': v}, c(100), {})[0] == 'partial'
print('예비 시세 시험: 12가지 통과')
