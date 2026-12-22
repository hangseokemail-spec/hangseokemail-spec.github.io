#!/usr/bin/env python3
"""그림자 장부 시험 — python3 core/criteria/shadow/test_shadow.py (임시 폴더에만 씀, 1분 안쪽).
최근 60거래일을 하루씩 등록·채점해 등록 규칙 events()와 사건이 똑같은지, 다시 걸기·분할·자료 정정·크기를 본다."""
import json
import os
import shutil
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shadow as S  # noqa: E402

W = 60
D = S.Data()
EV = S.events(D)
TV = S.touches(D)
_touches = S.touches
S.events, S.touches = (lambda d: EV), (lambda d: TV)
LV, _lv = {}, S.levels
S.levels = lambda a: LV[id(a)] if id(a) in LV else LV.setdefault(id(a), _lv(a))   # 종목마다 한 번만(D가 배열을 들고 있어 id가 안 겹침)
S.result_out = lambda day: False
tmp = tempfile.mkdtemp()
S.HERE = tmp
led = lambda i: os.path.join(tmp, 'ledger', f'{D.dates[i].isoformat()}.jsonl')   # noqa: E731
rows = lambda p: [json.loads(x) for x in open(p, encoding='utf-8')]               # noqa: E731
try:
    for i in range(D.N - 1 - W, D.N - 1):
        S.arm(D, D.dates[i].isoformat())
    c = S.score(D)
    want = {(r['sym'], r['kind'], r['date']): r for r in EV if D.N - 1 - W <= r['i'] < D.N - 1}
    got = {(r['sym'], r['kind'], r['date']): r for r in rows(os.path.join(tmp, 'scores.jsonl'))}
    assert set(got) == set(want) and len(got) == c['touched'], (len(got), len(want), len(set(got) ^ set(want)))
    assert all(got[k].get('y10') == (int(want[k]['xs10'] > 0) if 'xs10' in want[k] else None) for k in got)
    assert c['보류'] == 0 and c['쉼으로 뺀 닿음'] > 0 and sum(m['건수'] for m in c['months']) == c['scored10']
    print(f"통과 등록 규칙과 사건 같음 {len(got)}건(쉼으로 뺌 {c['쉼으로 뺀 닿음']})")
    # 크기: 0.3~1.5 안, 베타 0 이하·모름은 빈칸
    R = rows(led(D.N - 2))
    assert all((r['size'] is None) == (r['beta'] is None or r['beta'] <= 0) and (r['size'] is None or 0.3 <= r['size'] <= 1.5) for r in R)
    print('통과 크기 칸')
    # 다시 걸기는 첫 등록부를 덮지 않음
    p0 = led(D.N - 10); before = open(p0, encoding='utf-8').read()
    p1, n = S.arm(D, D.dates[D.N - 10].isoformat(), force=True)
    assert n and 'forced' in p1 and open(p0, encoding='utf-8').read() == before and S.score(D)['touched'] == len(got)
    print('통과 다시 걸기')
    # 등록부가 듬성듬성 빠져도 남은 날의 사건은 등록 규칙과 똑같음(빠진 날의 닿음은 쉼 적용 전 것으로 이음)
    gone = {D.dates[i].isoformat() for i in range(D.N - 1 - W, D.N - 1) if i % 3 == 0 or i % 7 < 2}
    for d in gone:
        os.remove(os.path.join(tmp, 'ledger', d + '.jsonl'))
    c = S.score(D)
    got = {(r['sym'], r['kind'], r['date']) for r in rows(os.path.join(tmp, 'scores.jsonl'))}
    assert got == {k for k in want if k[2] not in gone} and c['보류'] == 0
    print(f'통과 등록부 {len(gone)}일 빠짐')
    # 같은 분에 두 번 손수 걸어도 앞 기록이 남음
    d0 = D.dates[D.N - 5].isoformat()
    S.arm(D, d0)
    ps = {S.arm(D, d0, force=True)[0] for _ in range(2)}
    assert len(ps) == 2 and all(rows(p) for p in ps), ps
    print('통과 강제 등록 이름')
    # 분할(4:1)·자료 정정(3%)·옛 줄(종가 칸 없음)·숫자 아닌 값
    r = {'level': 95.0, 'level_raw': 95.004, 'close': 100.0, 'dist%': -5.0}
    lv, adj, why = S.eff_level(r, 25.0, 24.0); assert abs(lv - 95.004 / 4) < 1e-9 and adj == 0.25 and not why
    assert S.eff_level(r, 100.0, 94.0) == (95.004, None, None) and '1.0300배' in S.eff_level(r, 103.0, 94.0)[2] and '0.8000배' in S.eff_level(r, 80.0, 76.0)[2]
    nan = float('nan')
    assert all(S.eff_level(*x)[2] == '숫자가 아닌 값' for x in ((r, nan, 94.0), (r, 0.0, 94.0), (r, 100.0, nan), ({**r, 'close': nan}, 100.0, 94.0), ({**r, 'level_raw': nan}, 100.0, 94.0)))
    old = {'level': 95.0, 'dist%': -5.0}
    assert S.eff_level(old, 100.0, 94.0) == (95.0, None, None) and abs(S.eff_level(old, 25.0, 23.0)[0] - 23.75) < 1e-9 and S.eff_level(old, 25.0, 23.75)[0] is None
    for bad in ({**r, 'level_raw': None}, {**r, 'level_raw': '95'}, {**r, 'close': '100'}, {**r, 'close': True}, {**old, 'dist%': -100.0}, {**old, 'dist%': None}, {'dist%': -5.0}, {**old, 'level': '95'}):
        assert S.eff_level(bad, 100.0, 94.0) == (None, None, '숫자가 아닌 값'), bad   # 12/22 가3 — 예외·0 나눗셈으로 채점 전체가 멈추던 것
    print('통과 분할·정정·숫자 아닌 값')

    # 가짜 종목 하나로 쉼 사슬: 1·6·11일째에 닿는 자료
    class F:
        N = 40
        dates = D.dates[-40:]
        px = {'T': np.full(40, 100.0)}
        spy = np.full(40, 100.0)
    key = {'sym': 'T', 'kind': 'ATR1'}
    raw = [{**key, 'i': i, 'date': F.dates[i].isoformat()} for i in (0, 5, 10)]

    def play(reg):
        """reg: {i: '닿음'|'안 닿음'|'모름'} 등록부 → 받은 날 i들, 보류 날 i들"""
        shutil.rmtree(os.path.join(tmp, 'ledger'))
        os.makedirs(os.path.join(tmp, 'ledger'))
        for i, k in reg.items():
            ln = {**key, 'date': F.dates[i].isoformat(), 'side': '아래' if k == '모르는 쪽' else '내려와 닿음', 'level': 100.0, 'level_raw': 100.0 if k in ('닿음', '모르는 쪽') else 99.0, 'close': 103.0 if k == '모름' else 100.0, 'dist%': 0.0, 'p10': .5}
            open(os.path.join(tmp, 'ledger', ln['date'] + '.jsonl'), 'w').write(json.dumps(ln) + '\n')
        S.touches = lambda d: raw
        c = S.score(F)
        ix = {d.isoformat(): j for j, d in enumerate(F.dates)}
        assert c['보류'] == len(c['보류 줄']) and c['보류 뒤 쉼만 이음'] == sum(x['쉼만 이음'] for x in c['보류 줄'])
        play.kept = c['보류 뒤 쉼만 이음']
        return [ix[r['date']] for r in rows(os.path.join(tmp, 'scores.jsonl'))], [ix[r['date']] for r in c['보류 줄']]
    assert play({0: '닿음', 5: '닿음', 10: '닿음'}) == ([0, 10], [])
    assert play({0: '안 닿음', 10: '닿음'}) == ([], []), '1일은 등록부상 안 닿음 → 등록부 없는 6일이 받고 11일은 쉼'
    assert play({0: '모름', 5: '닿음', 10: '닿음', 20: '닿음'}) == ([10, 20], [0]) and play.kept == 1, '모르는 줄은 채점 안 하고, 다시 재서 닿음이면 쉼만 이음'
    assert play({0: '안 닿음', 3: '모름', 5: '닿음', 10: '닿음'}) == ([5], [3]), '다시 재서 안 닿은 보류 줄은 쉼에 영향 없음'
    assert play({0: '닿음', 5: '모름', 10: '닿음'}) == ([0, 10], [5]) and play.kept == 0, '쉼 안의 모르는 줄은 영향도 집계도 없음(전엔 1건으로 셈)'
    assert play({0: '모르는 쪽', 10: '닿음'}) == ([10], [0]) and play.kept == 1, "모르는 side는 '위로 넘음'으로 채점하지 않고 보류"
    print('통과 쉼 사슬·보류')

    # 종가 0·무한대는 닿음이 아님(12/22 가3)
    class Z:
        N = 260
        dates = D.dates[-260:]
        spy = np.full(260, 100.0)
        breadth = np.full(260, 50.0)
    lv = {'ATR1': ('down', np.full(260, 90.0)), '돌파20': ('up', np.full(260, 110.0))}
    S.levels, keep = (lambda a: lv), S.levels
    for v, want in ((0.0, []), (float('inf'), []), (-5.0, []), (80.0, [('ATR1', 229)]), (120.0, [('돌파20', 229)])):
        a = np.full(260, 100.0)
        a[230] = v
        Z.px = {'T': a}
        assert [(x['kind'], x['i']) for x in _touches(Z)] == want, v
    lv['ATR1'][1][:] = 0.0
    lv['돌파20'][1][:] = np.inf
    assert _touches(Z) == []
    S.levels = keep
    print('통과 0·무한대 종가')
finally:
    shutil.rmtree(tmp)
