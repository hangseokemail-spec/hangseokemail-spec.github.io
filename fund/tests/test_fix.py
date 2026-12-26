#!/usr/bin/env python3
"""바로잡은 칸(fix.json), 인수한 회사(acquired.json), 멈춘 회사(hold.json)가 틀린 답을 조용히 내보내지 않는지. 네트워크를 쓰지 않는다: python3 fund/tests/test_fix.py"""
import copy, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'))
import engine, pool


def main():
    n = 0; L = engine.library()
    def ok(c, m):
        nonlocal n
        assert c, m
        n += 1
    a = lambda t: engine.analyze(t, lib=L)
    # 다시 공시하면 옛 값으로 덮지 않고 멈춘다
    t = 'CMI'; e = '2025-12-31'; ok(a(t).get('entry'), 'CMI는 지금 답이 있다')
    same = pool._same
    def restate(x, R, asof):
        same(x, R, asof)
        for r in R:
            if x == t and r.get('rev') and r['end'] >= '2024': r['rev'] *= .7
    pool._same = restate; o = a(t); pool._same = same; ok(not o.get('entry') and '기준' in o['reason'], '매출을 통째로 다시 공시하면 보류')
    # 총매출을 확인한 분기 뒤에 새 분기가 오면 멈춘다
    rows = pool.rows
    def later(x, *k, **w):
        R = rows(x, *k, **w)
        if x == 'WMB': R = R + [dict(copy.deepcopy(R[-1]), end='2026-12-31', filed='2026-12-20')]
        return R
    ok(a('WMB').get('entry'), 'WMB는 지금 답이 있다'); pool.rows = later; o = a('WMB'); pool.rows = rows; ok(not o.get('entry') and '총매출' in o['reason'], '새 분기는 확인할 때까지 보류')
    # 같은 분기를 두 날짜로 적은 줄
    R = pool._twins([dict(end='2024-09-28', rev=None), dict(end='2024-09-30', rev=5), dict(end='2024-12-31', rev=6)]); ok([r['rev'] for r in R] == [5, 6], '같은 분기가 두 줄이면 하나만')
    ok(all(pool._gap(p['end'], q['end']) > 20 for x in ('WAT', 'AMCR') for p, q in zip(pool.rows(x), pool.rows(x)[1:])), '워터스와 앰코')
    # 인수
    raw = engine._analyze('OMC', None, None, L); o = a('OMC'); ok(o['g5'] < raw['g5'] and '인터퍼블릭' in next(c['text'] for c in o['checks'] if c['id'] == 'growth'), '산 매출을 성장으로 세지 않고 화면에 적는다')
    x = engine.ACQ['OMC']; engine.ACQ['OMC'] = {k: v for k, v in x.items() if k != 'organic'}; z = a('OMC'); engine.ACQ['OMC'] = x; ok(z.get('entry') == raw['entry'] or z['kind'] == 'hold', '유기 성장률을 모르면 답이 같을 때만')
    x = engine.ACQ['PH']; engine.ACQ['PH'] = dict(x, end='2026-06-30'); z = a('PH'); engine.ACQ['PH'] = x; ok(z['kind'] == 'hold' and '인수' in z['reason'], '묵은 유기 성장률은 쓰지 않는다')
    for x in engine.STOPPED: ok(not a(x).get('entry'), x + ' 보류')
    # 묵은 종가로는 시가총액 검사를 통과시키지 않는다
    px = pool.px; pr = pool.profile()['FIS']; was = engine.STOPPED.pop('FIS', None)
    pool.px = lambda x: dict(px(x), ref=['2026-09-30', pr['mcap'] * 1e6 / 515470244]) if x == 'FIS' else px(x); o = a('FIS'); pool.px = px
    if was: engine.STOPPED['FIS'] = was
    ok(not o.get('entry'), '두 달 묵은 종가는 쓰지 않는다')
    # 공시로 확인한 손실만 되돌리고, 어림에 기댄 '사세요'는 내지 않는다
    r = next(r for r in pool.rows('FISV') if r['end'] == '2026-09-30'); ok(abs(r['oi_a'] - r['oi'] - 6452e6) < 1e6 and r['oi_a'] / r['rev'] < .2, '피서브: 손상만 되돌리고 줄어든 이익은 그대로 보인다')
    ok(all('imp' not in r for r in pool.rows('MRK') if r['end'] in ('2026-03-31', '2023-12-31')), '인수한 연구개발비는 되돌리지 않는다')
    ok(not any('imp' in r for r in pool.rows('TPR', '2025-08-01')), '공시 전 날짜에는 쓰지 않는다')
    ok(all(r['capex'] is not None and not r['capex_est'] for r in pool.rows('NEE')[-4:]) and 'fcf' in a('NEE')['bad'], '넥스트에라: 설비투자를 넣으면 남는 현금에서 걸린다')
    ok('oneoff' in a('SJM')['bad'], '지난 네 분기에 되돌린 몫이 크면 걸린다')
    x = pool.IMPAIR.pop('TPR'); z = a('TPR'); pool.IMPAIR['TPR'] = x; ok(z.get('entry') != 'buy', '금액을 확인하지 못한 채로는 사세요를 내지 않는다')
    print(n, '가지 모두 맞음')


if __name__ == '__main__': main()

# 손상이 여섯 분기 이상 되풀이된 회사는 되돌리지 않는다. 인수한 연구개발비(rd)가 섞인 분기도 셀 때는 넣는다(화이자, 2026-12-26)
import pool as _P
_R = [dict(end=q, rev=1.5e10) for q in sorted(_P.IMPAIR['PFE'])]
_P._impair('PFE', _R)
assert not any('imp' in r for r in _R)
_K = [dict(end=q, rev=3e8) for q in sorted(_P.IMPAIR['KR'])]
_P._impair('KR', _K)
assert any('imp' in r for r in _K)
print('되풀이 손상 시험 통과')

# 새 규칙을 받지 못하면 조용히 넘어가지 않고 멈춘다(2026-12-27)
import importlib.util as _u, subprocess as _s, types as _t
_a = _u.module_from_spec(_x := _u.spec_from_file_location('fund_app', os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app.py'))); _x.loader.exec_module(_a)
_a.subprocess = _t.SimpleNamespace(run=lambda *a, **k: _t.SimpleNamespace(returncode=1, stdout='')); _a.time = _t.SimpleNamespace(sleep=lambda n: None)
try: _a.renew('/tmp'); raise AssertionError('받지 못했는데 넘어감')
except SystemExit: print('새 규칙 확인 실패 시험 통과')
