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
row = lambda d, c, dv=0.0, sp=0.0: (d, c, dv, sp, c)
G = '2026-12-25'                                  # 받은 날(한국 날짜)
got = lambda m, g=G: {d: [(g, c)] for d, c in m.items()}
base = [row('2026-12-18', 100.0)] + [row(d, 100.0) for d in W]
same = got({d: 100.0 for d in W})

# ① 같은 종가면 비율이 모두 1
assert all(x == (1, 1, 1) for x in S.patch_of(base, same, W).values())
# ② 배당: 배당락 앞은 그대로, 뒤는 조정가만 배당만큼 낮아진다
p = S.patch_of([base[0], base[1], row(W[1], 100.0, 2.0), base[3], base[4]], same, W)
assert p[W[0]] == (1, 1, 1) and near(p[W[1]][2], .98) and near(p[W[3]][2], .98) and p[W[3]][1] == 1, p
# ③ 2대1 분할: 야후는 지난 값을 반으로 고쳐 준다. 분할 전 체결가(200)를 지금 기준으로 읽고, 보정을 모르는 판은 분할 날부터 반 토막
sp = [row('2026-12-18', 100.0), row(W[0], 100.0), row(W[1], 100.0, 0.0, 2.0), row(W[2], 100.0), row(W[3], 100.0)]
p = S.patch_of(sp, same | got({W[0]: 200.0}), W, 'raw')          # 원천이 체결가로 적는다고 알 때
assert near(p[W[0]][0], 1) and p[W[0]][1] == 1 and near(p[W[1]][1], .5) and near(p[W[3]][2], .5), p
p = S.patch_of(sp, same, W, 'split')                              # 이미 반영해 적는 원천: 다시 나누지 않는다. 구간 앞만 옛 기준이라 첫날부터 반
assert all(near(x[0], 1) and near(x[1], .5) for x in p.values()), p
p = S.patch_of(sp, same | got({W[0]: 150.0}), W, 'split')
assert near(p[W[0]][0], 1.5), p                                   # F3: 야후 값에 가깝다고 75로 읽지 않는다
p = S.patch_of(sp, same | got({W[0]: 200.0}, W[1]), W, 'split')
assert near(p[W[0]][0], 1) and p[W[0]][1] == 1, p                 # 반영해 적는 원천도 분할 전에 받아 둔 값은 체결가
no = []
p = S.patch_of(sp, same, W, None, no)                             # 방식을 모르면 분할보다 뒤에 받은 값은 못 쓴다
assert sorted(p) == W[1:] and no == [W[0]], (p, no)
no = []
p = S.patch_of(sp, same | {W[0]: [(W[1], 200.0), (G, 100.0)]}, W, None, no)
assert sorted(p) == W and near(p[W[0]][0], 1) and not no, p       # 분할 전에 받은 값이 있으면 그것으로
# ④ 가운데 하루가 비면 그 뒤부터만, 마지막 날이 비면 바꾸지 않는다
assert sorted(S.patch_of(base, {k: v for k, v in same.items() if k != W[1]}, W)) == W[2:]
assert S.patch_of(base, {k: v for k, v in same.items() if k != W[3]}, W) == {}
# ⑤ 판마다 곱하는 값
q = S.patch_of([base[0], base[1], row(W[1], 100.0, 2.0), base[3], base[4]], same | got({W[3]: 101.0}), W)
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
    assert a == {'A': {W[0]: [('2026-12-23', 10.0)], W[1]: [('2026-12-23', 11.0), ('2026-12-24', 12.0)]}} and files == ['2026-12-23', '2026-12-24'], (a, files)
# ⑦ 까닭 가르기: 배당 탓, 종가 탓, 함께 재는 종목 탓
ev = {'A': [(W[1], '배당 2')], 'SPY': [(W[1], '배당 1')]}
pt = {'A': q, 'B': S.patch_of(base, same, W), 'SPY': q}
assert S.why('ta', 'A', W[2], pt, ev, True, [])[0] == 'adjust' and '12-22 배당 2' in S.why('ta', 'A', W[2], pt, ev, True, [])[1]
assert S.why('chart', 'B', W[2], pt, ev, True, ['SPY']) == ('adjust_peers', '함께 재는 종목이나 시장 값에서 배당·분할이 빠짐: SPY 12-22 배당 1')
assert S.why('chart', 'A', W[3], pt, ev, False, [])[0] == 'close' and S.why('chart', 'B', W[3], pt, ev, False, [])[0] == 'peers'
# ⑧ 시험 안에서는 원천으로 나가는 길이 막혀 있고, 끝나거나 죽으면 되돌아온다(F7)
names = ('yahoo_daily', 'yahoo_spark', 'http_json', '_miss_log')
was = [getattr(P, k) for k in names]
assert S._no_fetch not in was
try:
    with S.offline():
        for k in names[:3]:
            try:
                getattr(P, k)('SPY')
                raise SystemExit('야후를 부를 수 있음')
            except RuntimeError as e:
                assert '원천을 부르지' in str(e)
        raise KeyError
except KeyError:
    pass
assert [getattr(P, k) for k in names] == was
# ⑨ 풀 CSV의 끝만 읽어도 통째로 읽은 것과 같다
with tempfile.TemporaryDirectory() as t:
    import datetime as dt
    d0 = dt.date(2020, 1, 1)
    rows = [dict(date=(d0 + dt.timedelta(days=i)).isoformat(), open=1.0, high=1.0, low=1.0, close=100 + i / 7, adjclose=99 + i / 7, volume=123456789.0, div=.5 if i % 63 == 0 else 0, split=2.0 if i == 1990 else 0) for i in range(2000)]
    f = os.path.join(t, 'A.csv')
    P.write_bars(f, rows)
    full = [(r['date'], r['close'], r['div'], r['split'], r['adjclose']) for r in P.read_bars(f)][-60:]
    assert S.tail_bars(f, 60) == full and S.tail_bars(f, 5) == full[-5:] and S.tail_bars(f, 9999)[-60:] == full and S.tail_bars(f + 'x') == []
    P.write_bars(f, rows[:21])                    # R2: 21줄뿐이어도 첫 줄을 잃지 않는다
    assert len(S.tail_bars(f, 60)) == 21 and S.tail_bars(f, 60)[0][0] == '2020-01-01'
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
# ⑬ F1: 앱이 읽은 종가가 기준과 다르면 바꾸지 않고 '비교 못 함'. 반올림해 적은 것은 같은 값이다
B = {'_base': {'A': base}, 'A': S.patch_of(base, got({d: 101.0 for d in W}), W)}
sw = S.Swap(B, 'fixed')
sw.check('A', {d: 100.004 for d in W} | {W[0]: 98.0})
assert sw.close('A', W[3]) == 1 and sw.off['A']['bad'][W[0]] == -2 and 'A' in B
sw = S.Swap(B, 'fixed')
sw.check('A', {d: 100.0 for d in W})
assert near(sw.close('A', W[3]), 1.01) and not sw.off
fine = {'_base': {'A': [row(d, 100.004321) for d in W]}, 'A': B['A']}
sw = S.Swap(fine, 'fixed'); sw.check('A', {d: 100.0 for d in W}); assert not sw.off
sw = S.Swap(fine, 'fixed'); sw.check('A', {d: 100.0 for d in W} | {W[2]: 100.02}); assert sw.off
sw = S.Swap(B, 'fixed'); sw.check('A', {d: 50.0 for d in W}, adj=True); assert not sw.off      # 조정가는 전체 배수만 다르면 같은 자료
sw = S.Swap(B, 'fixed'); sw.check('A', {d: 50.0 for d in W} | {W[1]: 49.0}, adj=True); assert sw.off
k = ('A', W[2])
v = S.compare('ta', {'base': {k: '매수'}, 'raw': {k: '매수'}, 'fixed': {k: '매수'}}, {}, {}, W, '/없는곳', [], {'A': {}})
assert (v['nocmp'], v['checked']) == (1, 0)
assert S.verdict(x(), {'ta': c(100)['ta'] | {'feed_off': ['SPY']}}, {})[0] == 'partial'
# ⑭ F4: 아주 작은 차이도 1이 아니다(답을 다시 셈한다). 야후의 32비트 실수 꼬리만 같은 값으로 본다
p = S.patch_of([row(d, 2000.0) for d in W], got({d: 2000.01 for d in W}), W)
assert all(x[0] != 1 and near(x[0], 1.000005) for x in p.values())
assert S.patch_of([row(d, 354.070007) for d in W], got({d: 354.07 for d in W}), W)[W[0]][0] == 1
assert S.patch_of([row(d, 200000.0) for d in W], got({d: 200000.01 for d in W}), W)[W[0]][0] != 1      # 큰 값도 32비트로 갈리면 다른 값
# 기준 2,000에 앱 1,999.98은 반올림으로 설명되지 않는다. 설명되는 차이면 앱이 읽은 값에 곱해 예비 종가가 정확히 나온다
B = {'_base': {'A': [row(d, 2000.0) for d in W]}, 'A': S.patch_of([row(d, 2000.0) for d in W], got({d: 2000.01 for d in W}), W)}
sw = S.Swap(B, 'fixed'); sw.check('A', {d: 1999.98 for d in W}); assert sw.off
B = {'_base': {'A': [row(d, 2000.004321) for d in W]}, 'A': S.patch_of([row(d, 2000.004321) for d in W], got({d: 2000.01 for d in W}), W)}
sw = S.Swap(B, 'fixed')
for _ in 'ab':                                    # 두 번 확인해도 두 번 곱하지 않는다
    sw.check('A', {d: 2000.0 for d in W})
assert not sw.off and near(2000.0 * sw.close('A', W[1]), 2000.01)
# 구간 뒤에 온 분할: 기준 종가는 이미 반으로 고쳐졌고, 받은 체결가 200은 100으로 읽는다
z = [row(d, 100.0) for d in W[:3]] + [row(W[3], 100.0, 0.0, 2.0)]
assert S.patch_of(z, got({d: 200.0 for d in W}), W[:3])[W[0]] == (1, 1, 1) and near(S.patch_of(z, got({d: 100.0 for d in W}), W[:3])[W[2]][0], .5)
# 바꾸자 답이 없어지면 한 개라도 '같음'이 아니다. 처음부터 없던 답과는 가른다
g = {('A', W[2]): '매수'} | {(f'T{i}', W[2]): '매수' for i in range(99)}
v = S.compare('ta', {'base': g, 'raw': g, 'fixed': {a: b for a, b in g.items() if a[0] != 'A'}}, {}, {}, W, '/없는곳', [])
assert v['gone'] == {'raw': 0, 'fixed': 1} and S.verdict({'ta': v | {'live_check': {'n': 9, 'same': 9}}}, c(100), {})[0] == 'partial'
# ⑮ F2: 야후 조정가에서 배당을 빼면 받은 종가 그대로(상수배)가 된다 — 시장국면이 서버에서 쓰는 길
rows = S.with_adj([row('2026-12-18', 98.0), row(W[0], 100.0), row(W[1], 100.0, 2.0), row(W[2], 101.0, 1.0), row(W[3], 102.0)])
p = S.patch_of(rows, got({r[0]: r[1] for r in rows[1:]}), W)
z = [r[4] * p[r[0]][0] * p[r[0]][2] / r[1] for r in rows[1:]]
assert max(z) - min(z) < 1e-12, z
# ⑯ F3: 보정 방식을 적어 두지 않은 원천은 짐작하지 않고 '모름'(분할·배당 뒤에 받은 값은 바꾸지 않음)
assert S.basis_of('alpaca') == 'raw' and S.basis_of('kiwoom') is None and S.basis_of('새원천') is None and S.basis_of('kiwoom', True) == 'split'
assert all(s in S.BASIS for s in P.ALT_SRCS), '새 예비 원천은 BASIS에 보정 방식을 적는다'
# ⑰ F2: 서버 길(시장국면 from_pool)은 시험 안에서 원천으로 나가지 않는다. 풀이 새것이면 기준과 같은 수정종가, 묵었으면 비어서 답을 못 냄(같음이 아니라 partial)
sys.path.insert(0, os.path.join(HUB, 'core', 'regime'))
import engine as RE  # noqa: E402
with tempfile.TemporaryDirectory() as t:
    import datetime as dt
    os.makedirs(os.path.join(t, 'bars'))
    ds, d = [], P.expected_date('HYG', P.now_kst())
    while len(ds) < 30:
        if P.market_open(d.isoformat(), 'us'):
            ds.append(d.isoformat())
        d -= dt.timedelta(days=1)
    ds = ds[::-1]
    put = lambda n: [P.write_bars(os.path.join(t, 'bars', P.fname(s) + '.csv'), [dict(date=x, open=1.0, high=1.0, low=1.0, close=100.0 + i, adjclose=99.0 + i * .9, volume=1.0, div=0, split=0) for i, x in enumerate(ds[:n])]) for s in ('^GSPC', 'HYG', 'IEF')]
    old = os.environ.get('PRICE_POOL_DIR')
    os.environ['PRICE_POOL_DIR'] = t
    try:
        put(30)
        with S.offline():
            spx, data, _ = RE.from_pool(HUB)
        assert len(spx) == 30 and [c for _, c in data['HYG']] == [r[4] for r in S.tail_bars(os.path.join(t, 'bars', 'HYG.csv'))], data['HYG'][-3:]
        put(27)                                   # 사흘 묵은 풀: 야후로 나가 메우지 않고 빈다
        with S.offline():
            spx, data, _ = RE.from_pool(HUB)
        assert spx == [] and data['HYG'] == [] and not os.path.exists(os.path.join(t, 'misses'))
    finally:
        os.environ.pop('PRICE_POOL_DIR') if old is None else os.environ.update(PRICE_POOL_DIR=old)
print('예비 시세 시험: 17가지 통과')
