"""설명 맞추기 시험. python3 core/map/test_daily.py (지어낸 글로만 본다)"""
import copy, datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as B
import daily as D

N = dict(id='a', name='가', q='무엇', one='기준은 5%', calc=[['추정', ['기준선은 연 5%', '코드가 매일 계산']]], weak=[['약한 곳', '고치는 중', 3]], code=['x.py'])
F = {'x.py': 'LIMIT = 9 # 기준선은 연 9%로 올림 def f(): pass'}
E0 = dict(path='calc.0.1.0', old='기준선은 연 5%', new='기준선은 연 9%', file='x.py', quote='기준선은 연 9%로 올림')
A = lambda **k: dict(dict(edits=[], adds=[], flag=[], unsure=[]), **k)
ok = lambda s: False


def test_apply():
    n, got, no = D.apply(N, A(edits=[E0], adds=[dict(E0, path='calc.0.1', new='새 줄을 더함')]), F, ok)
    assert (got, no) == (2, []) and n['calc'][0][1] == ['기준선은 연 9%', '코드가 매일 계산', '새 줄을 더함'] and N['calc'][0][1][0] == '기준선은 연 5%'


def test_refuse():
    for e in (dict(quote='코드에 없는 근거 한 줄입니다'), dict(quote='LIMIT'), dict(old='다른 글'), dict(path='code.0'), dict(path='calc.9.1.0'), dict(path='calc.0'), dict(file='y.py'), dict(new=''), dict(new='보유 종목 다섯'), dict(new=None)):
        n, got, no = D.apply(N, A(edits=[dict(E0, **e)]), F, ok)
        assert got == 0 and no and n == N, e
    assert D.apply(N, A(adds=[dict(E0, path='weak.0')]), F, ok)[1] == 0
    assert D.apply(N, A(edits=[E0]), F, lambda s: True)[1] == 0
    assert D.apply(N, ['글'], F, ok)[2] and D.apply(N, {}, F, ok)[2]


def world(ans, code='LIMIT = 9 # 기준선은 연 9%로 올림'):
    d = tempfile.mkdtemp()
    hub, L = os.path.join(d, 'hub'), os.path.join(d, 'led')
    os.makedirs(hub); os.makedirs(L + '/finance-map')
    open(hub + '/x.py', 'w').write(code)
    B.save(L + '/finance-map/map.json', dict(nodes=[copy.deepcopy(N), dict(copy.deepcopy(N), id='b')]))
    B.save(L + '/finance-map/state.json', dict(pending=dict(a=dict(at='2026-12-25T10:00+09:00', files={'x.py': 'h'})), asks=[dict(id='없는앱', at='2026-12-25T09:00+09:00')]))
    def ask(rid, text, minutes):
        assert '기준선은 연 9%로 올림' in text and '(바뀜)' in text
        if isinstance(ans, Exception):
            raise ans
        return ans
    rows = D.run(hub, L, {}, ask=ask, now=dt.datetime(2026, 12, 26, 10, 30, tzinfo=B.KST))
    return rows, B.load(L + '/finance-map/map.json')['nodes'], L


def test_run():
    rows, n, L = world(A(edits=[E0]))
    assert [r['id'] for r in rows] == ['a'] and n[0]['checked'] == '2026-12-26T10:30+09:00' and n[0]['read']['p']['x.py'] and 'checked' not in n[1]
    assert len(os.listdir(L + '/finance-map/inbox')) == 1


def test_keep_open():
    for ans in (A(unsure=['못 봄']), A(edits=[dict(E0, quote='지어낸 근거 한 줄을 댔습니다')]), RuntimeError('한도')):
        rows, n, L = world(ans)
        assert 'checked' not in n[0], ans   # 확인하지 못한 칸은 '확인 중'으로 남는다


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f(); print('통과', k)
