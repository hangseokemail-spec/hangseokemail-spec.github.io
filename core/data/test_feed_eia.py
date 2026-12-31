#!/usr/bin/env python3
"""feed_eia.py 시험(네트워크 없음) — python3 core/data/test_feed_eia.py"""
import json, os, sys, tempfile, io, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feed_eia as E

PAGE = """<table><tr><td class='B6'>&nbsp;&nbsp;2026-Nov</td><td class='B5'>11/27&nbsp;</td><td class='B3'>422,194&nbsp;</td>
<td class='B5'>&nbsp;</td><td class='B3'>&nbsp;</td></tr>
<tr><td class='B6'>&nbsp;&nbsp;2026-Dec</td><td class='B5'>12/04&nbsp;</td><td class='B3'>424,555&nbsp;</td><td class='B5'>12/11&nbsp;</td><td class='B3'>422,481&nbsp;</td>
<td class='B5'>12/18&nbsp;</td><td class='B3'>423,309&nbsp;</td><td class='B5'>&nbsp;</td><td class='B3'>&nbsp;</td></tr>
<tr><td>12/25</td><td>NA</td></tr></table>"""
got = E.parse_leaf(PAGE)
assert got == {'2026-11-27': 422194.0, '2026-12-04': 424555.0, '2026-12-11': 422481.0, '2026-12-18': 423309.0}, got
old = {'2026-12-04': 424555, '2026-12-11': 422481}
assert E.join_public(got, old, 'x')[-1] == ('2026-12-18', 423309.0)
for bad in ({}, {'2026-12-04': 1.0, '2026-12-11': 422481.0}, {'2026-11-27': 1.0}):
    try:
        E.join_public(bad, old, 'x'); raise SystemExit('막아야 함')
    except RuntimeError:
        pass

# 키 없는 자리·API 403 자리에서 공개 화면으로 끝까지 도는지
HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = json.load(open(os.path.join(HUB, 'core', 'series', 'us_eia.json'), encoding='utf-8'))
src['series'] = {k: {**v, 'last_week': '2026-12-11', 'rows': [r for r in v['rows'] if r[0] <= '2026-12-11']} for k, v in src['series'].items()}
vals = {k: v['rows'][-1][1] for k, v in src['series'].items()}
E.time.sleep = lambda s: None
_cur, E.current = E.current, (lambda *a, **k: False)   # 아래 시험은 받기 결과만 봄


_hub = E.hub_rows


def run(env, get=None, leaf_fail=(), hub=None):
    for n in E.NAMES:
        os.environ.pop(n, None)
    os.environ.update(env)
    E.CALLS.clear(); E.CALLS['eia'] = 0
    def leaf(sid, old):
        if sid in leaf_fail:
            raise TimeoutError()
        return E.join_public({'2026-12-11': vals[sid], '2026-12-18': vals[sid]}, old, 'EIA 화면')
    def blocked(sid, old):
        raise RuntimeError('HTTP Error 404')
    E.leaf_rows, E.hub_rows = leaf, hub or blocked   # hub를 안 주면 막힌 것으로 보고 다음 예비를 시험
    if get:
        E.get = get
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, 'core', 'series'))
        p = os.path.join(d, 'core', 'series', 'us_eia.json')
        json.dump(src, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
        sys.argv = ['x', '--hub', d]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                E.main(); rc = 0
            except SystemExit as e:
                rc = e.code
        return rc, json.load(open(p, encoding='utf-8')), out.getvalue()


rc, r, _ = run({})
assert rc == 0 and r['last_week'] == '2026-12-18' and len(r['status']['leaf']) == 6, r['status']
rc, r, _ = run({}, hub=lambda sid, old: E.join_public({'2026-12-11': vals[sid], '2026-12-18': vals[sid]}, old, 'Agent Data Hub'))
assert rc == 0 and len(r['status']['hub']) == 6 and 'leaf' not in r['status'], r['status']   # 첫 예비가 되면 막힌 EIA 화면은 두드리지 않음
class _Page(io.BytesIO):
    pass
_open, body = E.urllib.request.urlopen, ['t,value\n2026-12-11,100\n2026-12-18,101\n']
E.urllib.request.urlopen = lambda *a, **k: _Page(body[0].encode())
assert _hub('WCESTUS1', {'2026-12-11': 100.0})[-1] == ('2026-12-18', 101.0)
for bad, old in (('date,v\n2026-12-18,101\n', {'2026-12-11': 100.0}), (body[0], {'2026-12-11': 150.0})):   # 칸이 바뀌거나 지난 값과 다르면 쓰지 않음
    body[0] = bad
    try:
        _hub('WCESTUS1', old)
        raise SystemExit('막아야 할 값을 받음')
    except RuntimeError:
        pass
E.urllib.request.urlopen = _open
n = [0]
def denied(*a, **k):
    n[0] += 1
    raise RuntimeError('HTTP 403 Access Denied 비밀열쇠123')
rc, r, out = run({'EIA_API_KEY': '비밀열쇠123'}, denied)
assert rc == 0 and n[0] == 1 and '비밀열쇠123' not in json.dumps(r, ensure_ascii=False) + out, (rc, n)   # 403이면 한 번만 부르고 공개 화면으로
rc, r, _ = run({}, leaf_fail=('WPULEUS3',))
assert rc == 1 and 'WPULEUS3' in r['status']['fail'] and r['series']['WPULEUS3']['last_week'] == '2026-12-11', r['status']
rc, r, _ = run({}, leaf_fail=[s[0] for s in E.SERIES])
assert rc == 1 and r['made'] == src['made'] and not r['status']['ok']
E.leaf_rows = None
with tempfile.TemporaryDirectory() as d:   # --add: 맞는 값은 붙이고, 지난 주가 다르면 막음
    os.makedirs(os.path.join(d, 'core', 'series')); p = os.path.join(d, 'core', 'series', 'us_eia.json')
    json.dump(src, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    rows = {k: {'2026-12-11': v, '2026-12-18': v} for k, v in vals.items()}
    rows['WGTSTUS1']['2026-12-11'] *= 2
    f = os.path.join(d, 'a.json'); json.dump({'by': 't', 'rows': rows}, open(f, 'w'))
    sys.argv = ['x', '--hub', d, '--add', f]
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            E.main()
        except SystemExit as e:
            assert e.code == 1
    r = json.load(open(p, encoding='utf-8'))
    assert r['last_week'] == '2026-12-18' and list(r['status']['fail']) == ['WGTSTUS1'], r['status']
E.current = _cur
S = {s[0]: {'last_week': '2026-12-18'} for s in E.SERIES}
at = lambda s: E.dt.datetime.fromisoformat(s)
assert E.current(S, at('2026-12-26T11:27+09:00')) and E.current(S, at('2026-12-31T00:20+09:00'))
assert not E.current(S, at('2026-12-31T06:05+09:00'))                       # 새 주가 나온 뒤에는 실패로 셈
assert not E.current({**S, 'WPULEUS3': {'last_week': '2026-12-11'}}, at('2026-12-26T11:27+09:00'))
assert not E.current({}, at('2026-12-26T11:27+09:00'))
print('feed_eia 시험 통과')
