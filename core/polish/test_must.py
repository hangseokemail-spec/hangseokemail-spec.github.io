"""python3 core/polish/test_must.py"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import must
ids = [r['id'] for r in must.rows()]
assert len(ids) == len(set(ids)) and all(r['look'] and r['guard'] for r in must.rows())
full = {r['id']: '없음' for r in must.rows('글')}
assert must.missing(full, '글') == [] and must.missing({**full, 'M02': '확인함'}, '글') == ['M02'] and must.missing({**full, 'M02': '고침: 법이 될 → 확정될'}, '글') == [] and must.missing(None, '글')
must.SIGN = tempfile.mkdtemp()
assert must.errors('brief', '2026-12-25') == [] and len(must.errors('brief', '2026-12-29')) == 2
f = os.path.join(must.SIGN, 'a.json'); json.dump({'check': full}, open(f, 'w'))
for s in ('front', 'judge'):
    assert must.main(['sign', '--app', 'brief', '--stage', s, '--date', '2026-12-29', '--who', '시험', '--file', f]) == 0
assert must.errors('brief', '2026-12-29') == []
json.dump({'check': {**full, 'M01': ''}}, open(f, 'w')); assert must.main(['sign', '--app', 'week', '--stage', 'week', '--date', '2027-01-02', '--file', f]) == 1
print('필수 확인표 시험 통과')
