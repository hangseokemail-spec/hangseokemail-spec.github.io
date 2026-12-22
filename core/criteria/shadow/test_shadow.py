#!/usr/bin/env python3
"""그림자 장부 시험 — python3 core/criteria/shadow/test_shadow.py (임시 폴더에만 씀, 1분 안쪽).
최근 60거래일을 하루씩 등록·채점해 등록 규칙 events()와 사건이 똑같은지, 다시 걸기·분할·자료 정정·크기를 본다."""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shadow as S  # noqa: E402

W = 60
D = S.Data()
EV = S.events(D)
S.events = lambda d: EV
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
    assert c['자료 정정 의심 보류'] == 0 and c['쉼으로 뺀 닿음'] > 0 and sum(m['건수'] for m in c['months']) == c['scored10']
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
    # 분할(4:1)·자료 정정(3%)·옛 줄(종가 칸 없음)
    r = {'level': 95.0, 'level_raw': 95.004, 'close': 100.0, 'dist%': -5.0}
    lv, adj = S.eff_level(r, 25.0, 24.0); assert abs(lv - 95.004 / 4) < 1e-9 and adj == 0.25
    assert S.eff_level(r, 100.0, 94.0) == (95.004, None) and S.eff_level(r, 103.0, 94.0) == (None, None)
    old = {'level': 95.0, 'dist%': -5.0}
    assert S.eff_level(old, 100.0, 94.0) == (95.0, None) and abs(S.eff_level(old, 25.0, 23.0)[0] - 23.75) < 1e-9 and S.eff_level(old, 25.0, 23.75) == (None, None)
    print('통과 분할·정정')
finally:
    shutil.rmtree(tmp)
