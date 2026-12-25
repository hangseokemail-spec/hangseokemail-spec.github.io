"""python3 core/share/test_radar_ref.py — 실적 참고 칸은 사실만, 발표일과 함께, 앞날의 콜 없이."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import radar_ref as R  # noqa: E402


def item(t, d, **k):
    return {'t': t, 'ko': t, 'call_date': d, 'period': '3분기', 'verdict': {'line': '판정줄'}, 'left': ['해석줄'], 'warnings': ['경고줄'],
            'changed': [{'kind': 'down', 'text': '재고가 줄었다'}], 'said_vs_done': [{'item': 'EPS', 'verdict': 'beat'}],
            'guide': [{'item': '매출', 'value': '10억 달러', 'vs_prev': '올림'}], 'numbers': {'revenue': 1234.5, 'rev_yoy': -3.2, 'gm': None, 'eps': True}, **k}


with tempfile.TemporaryDirectory() as h:
    os.makedirs(os.path.join(h, 'radar'))
    p = os.path.join(h, 'radar/latest.json')
    items = [item('A', '2026-09-26'), item('B', '2026-09-25'), item('C', '2026-12-26'), item('D', '2026-12-24'),
             item('E', None), item('F', '2026-12-01', changed=[], guide=[], numbers={}), 'x']
    json.dump({'items': items}, open(p, 'w'))
    rs = R.rows(h, '2026-12-25')
    assert [(r['t'], r['때']) for r in rs] == [('D', '최근 분기'), ('A', '최근 분기'), ('B', '지난 분기')], rs      # 90일은 최근, 91일은 지난 분기
    s = json.dumps(rs, ensure_ascii=False) + ''.join(map(R.line, rs))
    assert not any(w in s for w in ('판정줄', '해석줄', '경고줄', 'beat', 'down', '올림')), s
    assert rs[0]['숫자'] == {'매출': 1234.5, '매출 성장': -3.2} and all(r['발표일'] in R.line(r) and r['때'] in R.line(r) for r in rs)
    assert [r['t'] for r in R.rows(h, '2026-12-25', {('D', '2026-12-24')})] == ['A', 'B']
    b = R.block(h, '2026-12-25')
    assert b['회사 수'] == 3 and b['지난 분기 회사 수'] == 1
    json.dump({'items': [item('TSM', '2026-10-15', numbers={'revenue': 1, 'eps': 29.43}), item('RY', '2026-12-03', numbers={'eps': 4.08}), item('US', '2026-12-03', numbers={'revenue': 5, 'eps': 1.5})]}, open(p, 'w'))
    s = {r['t']: R.line(r) for r in R.rows(h, '2026-12-25')}
    assert 'EPS 1.5 달러' in s['US'] and all('EPS(보고 통화, 달러 아님)' in s[t] and 'EPS 2' not in s[t] and 'EPS 4' not in s[t] for t in ('TSM', 'RY')), s
    open(p, 'w').write('{')
    assert R.rows(h, '2026-12-25') is None and '없음' in R.block(h, '2026-12-25')
print('test_radar_ref ok')
