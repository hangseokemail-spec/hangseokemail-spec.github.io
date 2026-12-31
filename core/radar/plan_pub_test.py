"""python3 -B core/radar/plan_pub_test.py [자료 폴더]  내보내는 칸이 적어 둔 것뿐인지, 화면이 읽는 칸이 모두 있는지"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import plan_pub as P
with tempfile.TemporaryDirectory() as d:
    assert P.get(d) == b'{"ok": true}'
    r = dict(state='wait', line=1, cases=[], last=[1], secret=1)
    json.dump(dict(asof='a', live=1, fear=2, list=[dict(t='A', ko='가', state='wait', qty=3, outer=['up'])]), open(d + '/plan-list.json', 'w'))
    json.dump(dict(co={'BRK-B': dict(t='BRK-B', rules={'R': r}, outer=[dict(cond='EWT 20일 8%', easy='대만 증시가 크게 내림', n=9, d=['2020'], z=2), dict(cond='q', easy='20일에 8% 넘게')], fear=1, weight=.3, lit=[dict(what='RSI 10', easy='빠졌다', n=1)])}), open(d + '/plan-firm.json', 'w'))
    s = P.get(d).decode() + P.get(d, 'brk.a').decode()
    assert not [w for w in ('live', 'fear', 'qty', 'cond', 'EWT', '8%', '"d"', '"z"', 'weight', 'secret', 'last', 'what', 'RSI 10') if f'{w}' in s], s
    assert '빠졌다' not in s and '대만 증시가 크게 내림' in s and 'outer' not in P.get(d).decode() and json.loads(P.get(d, 'zz'))['firm'] is None
if len(sys.argv) > 1:
    L = json.loads(P.get(sys.argv[1])); print(len(L['list']), '곳', len(P.get(sys.argv[1])), '바이트'); print(sorted(L['list'][0])); print(sorted(json.loads(P.get(sys.argv[1], 'MSFT'))['firm']))
print('통과')
