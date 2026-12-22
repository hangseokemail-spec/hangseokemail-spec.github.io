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
    lo, hi, adj, why = S.eff_level(r, 25.0); assert abs(lo - 95.004 / 4) < 1e-9 and lo == hi and adj == 0.25 and not why
    assert S.eff_level(r, 100.0) == (95.004, 95.004, None, None) and '1.0300배' in S.eff_level(r, 103.0)[3]
    assert all(S.eff_level(r, x)[3] == '값 없음' for x in (float('nan'), 0.0, None)) and S.eff_level({**r, 'close': float('nan')}, 100.0)[3] == '값 없음'
    old = {'level': 95.0, 'dist%': -5.0}
    lo, hi, adj, why = S.eff_level(old, 100.0); assert 94.99 < lo < 95.0 < hi < 95.01 and adj is None and not why
    lo, hi, adj, why = S.eff_level(old, 25.0); assert lo < 23.75 < hi and adj == 0.25
    x = [S.eff_level({'level': 10.0, 'dist%': round((v / 10.5 - 1) * 100, 2)}, 10.5) for v in (9.9999, 10.0001)]
    assert x[0] == x[1] and S.reached('내려와 닿음', 10.0, *x[0][:2]) is None, '저장값이 같은데 도달이 갈리는 옛 줄은 보류'
    assert S.reached('내려와 닿음', 9.9, *x[0][:2]) is True and S.reached('위로 넘음', 9.9, *x[0][:2]) is False
    print('통과 분할·정정·반올림 경계')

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
            ln = {**key, 'date': F.dates[i].isoformat(), 'side': '내려와 닿음', 'level': 100.0, 'level_raw': 100.0 if k == '닿음' else 99.0, 'close': 103.0 if k == '모름' else 100.0, 'dist%': 0.0, 'p10': .5}
            open(os.path.join(tmp, 'ledger', ln['date'] + '.jsonl'), 'w').write(json.dumps(ln) + '\n')
        S.touches = lambda d: raw
        c = S.score(F)
        ix = {d.isoformat(): j for j, d in enumerate(F.dates)}
        assert c['보류'] == len(c['보류 줄'])
        return [ix[r['date']] for r in rows(os.path.join(tmp, 'scores.jsonl'))], [ix[r['date']] for r in c['보류 줄']]
    assert play({0: '닿음', 5: '닿음', 10: '닿음'}) == ([0, 10], [])
    assert play({0: '안 닿음', 10: '닿음'}) == ([], []), '1일은 등록부상 안 닿음 → 등록부 없는 6일이 받고 11일은 쉼'
    assert play({0: '모름', 5: '닿음', 10: '닿음', 20: '닿음'}) == ([20], [0, 5, 10]), '첫 닿음을 모르면 10일 안 뒤 닿음도 보류, 사슬이 끝나면 다시 받음'
    assert play({0: '닿음', 5: '모름', 10: '닿음'}) == ([0, 10], []), '쉼 안의 모르는 줄은 영향 없음'
    print('통과 쉼 사슬·보류')
finally:
    shutil.rmtree(tmp)
