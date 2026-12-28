#!/usr/bin/env python3
"""상황실 노선도의 길이 노선도 앱(/map/)의 길과 같은지 본다. python3 core/workroom/test_map_state.py [out.json]
map.js의 ways4를 그대로 떼어 돌려 견준다. 한쪽의 셈만 바뀌면 여기서 걸린다. out.json을 주면 진짜 길 목록으로 한다."""
import json, os, random, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import map_state as M
FR = json.load(open(sys.argv[1], encoding='utf-8'))['frame'] if len(sys.argv) > 1 else dict(
    on=True, apps=[dict(id=i) for i in ('brief', 'radar', 'top100')] + [dict(id='wealth', new=True)], next=[list(x) for x in M.NEXT], ways=[dict(f=i, t=a) for a, v in M.USES.items() for i in v])
MATS = ['s_text', 's_rep', 's_earn', 's_px', 's_mac', 's_big']
ON = {i: '정상' for i in MATS + ['brief', 'radar', 'top100']}
way = lambda **k: {b: s for a, b, s in M.links(dict(ON, **k), FR) if a == 'data'}   # noqa: E731
assert way() == dict(brief='on', radar='on', top100='on')
assert way(s_earn='고장') == dict(brief='on', radar='bad', top100='bad')     # 받는 앱의 길만 빨강
assert way(s_px='고장') == dict(brief='bad', radar='on', top100='bad')
assert way(s_big='고장') == way()                                            # 받는 앱이 없는 재료
assert way(s_earn='고장', radar='쉼', top100='쉼') == dict(brief='on', radar='no', top100='no')
assert way(s_earn='모름')['radar'] == 'no'
assert M.links(ON, FR) == M.links(ON) and all(s == 'no' for a, b, s in M.links(ON, FR) if a != 'data')
cut = dict(FR, ways=[w for w in FR['ways'] if (w['f'], w['t']) != ('s_px', 'brief')])
assert dict((b, s) for a, b, s in M.links(dict(ON, s_px='고장'), cut) if a == 'data')['brief'] == 'on'   # 원본에서 길을 빼면 따라 빠진다

line = next(x for x in open(os.path.join(H, '../../map/map.js'), encoding='utf-8') if x.startswith('const ways4 = '))
random.seed(7)
cases = [ON] + [{i: random.choice(['정상', '정상', '늦음', '고장', '쉼', '모름']) for i in ON} for _ in range(400)]
js = 'const D=JSON.parse(require("fs").readFileSync(0)); let FR,S; const nn=Object.fromEntries(D.ids.map(i=>[i,{}])), stOf=i=>S[i]||"모름";\n' + line + \
     '\nconsole.log(JSON.stringify(D.cases.map(c=>{S=c;return D.FR.apps.map(a=>{FR={...D.FR,apps:[a]};return ways4()})})))'
r = subprocess.run(['node', '-e', js], input=json.dumps(dict(FR=FR, cases=cases, ids=list(ON))), capture_output=True, text=True)
assert r.returncode == 0, r.stderr[-600:]
for c, per in zip(cases, json.loads(r.stdout)):
    want = {}
    for a, ws in zip(FR['apps'], per):
        for w in ws:
            k = ('data' if w['f'] in MATS else w['f'], w['t'])
            want.setdefault(k, set()).add(w['c'])
    want = {k: next(x for x in ('bad', 'late', 'on', 'no') if x in v) for k, v in want.items()}
    got = {(a, b): s for a, b, s in M.links(c, FR)}
    assert got == want, (c, got, want)
print('통과: 길 %d개, 경우 %d가지에서 노선도 앱과 같음' % (len(got), len(cases)))
