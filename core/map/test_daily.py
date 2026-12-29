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
    n, got, no, pr = D.apply(N, A(edits=[E0], adds=[dict(E0, path='calc.0.1', new='새 줄을 더함')]), F, ok)
    assert (got, no) == (2, []) and n['calc'][0][1] == ['기준선은 연 9%', '코드가 매일 계산', '새 줄을 더함'] and N['calc'][0][1][0] == '기준선은 연 5%'


def test_refuse():
    for e in (dict(quote='코드에 없는 근거 한 줄입니다'), dict(quote='LIMIT'), dict(old='다른 글'), dict(path='code.0'), dict(path='calc.9.1.0'), dict(path='calc.0'), dict(file='y.py'), dict(new=''), dict(new='보유 종목 다섯'), dict(new=None)):
        n, got, no, _ = D.apply(N, A(edits=[dict(E0, **e)]), F, ok)
        assert got == 0 and no and n == N, e
    assert D.apply(N, A(adds=[dict(E0, path='weak.0')]), F, ok)[1] == 0
    assert D.apply(N, A(edits=[E0]), F, lambda s: True)[1] == 0
    assert D.apply(N, ['글'], F, ok)[2] and D.apply(N, {}, F, ok)[2]


def world(ans, code='LIMIT = 9 # 기준선은 연 9%로 올림', proof=None, daily=None, frame=None):
    d = tempfile.mkdtemp()
    hub, L = os.path.join(d, 'hub'), os.path.join(d, 'led')
    os.makedirs(hub); os.makedirs(L + '/finance-map')
    open(hub + '/x.py', 'w').write(code)
    B.save(L + '/finance-map/map.json', dict(nodes=[copy.deepcopy(N), dict(copy.deepcopy(N), id='b')], frame=frame))
    B.save(L + '/finance-map/state.json', dict(pending=dict(a=dict(at='2026-12-25T10:00+09:00', files={'x.py': 'h'})), asks=[dict(id='없는앱', at='2026-12-25T09:00+09:00')]))
    B.save(L + '/finance-map/proof.json', proof or {})
    left = list(ans) if isinstance(ans, list) else None
    def ask(rid, text, minutes):
        assert '기준선은 연 9%로 올림' in text and '(바뀜)' in text
        if left is not None:
            return left.pop(0)
        if isinstance(ans, Exception):
            raise ans
        return ans
    B.save(L + '/finance-map/daily.json', daily or {})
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


def test_again():
    """막히면 그 자리에서 이유를 듣고 다시 고쳐 끝낸다"""
    rows, n, L = world([A(edits=[dict(E0, quote='지어낸 근거 한 줄을 댔습니다')]), A(edits=[E0])])
    assert n[0]['checked'] and rows[0]['bad'] == [] and rows[0]['n'] == 1
    assert B.load(L + '/finance-map/proof.json')['a']['기준선은 연 9%']['p'] == 'x.py'


def test_old_question():
    """바뀐 코드와 상관없는 모름은 칸을 붙잡지 않고 남는다"""
    rows, n, _ = world(A(unsure=[dict(what='옛 물음', now=False)]))
    assert n[0]['checked'] and rows[0]['open'] == ['옛 물음'] and rows[0]['unsure'] == []
    rows, n, _ = world(A(unsure=[dict(what='바뀐 줄', now=True)]))
    assert 'checked' not in n[0] and rows[0]['tries'] == 1


def test_lost_proof():
    """근거가 코드에서 사라진 줄은 답이 있을 때까지 끝나지 않는다"""
    pr = dict(a={'기준선은 연 5%': dict(p='x.py', q='기준선은 연 5%로 둔다')})
    rows, n, _ = world(A(), proof=pr)
    assert 'checked' not in n[0] and '근거가 사라졌는데' in rows[0]['bad'][0]
    rows, n, _ = world(A(edits=[E0]), proof=pr)
    assert n[0]['checked']
    rows, n, _ = world(A(proof=[dict(E0, path='calc.0.1.1', old='코드가 매일 계산')]), proof=dict(b={'기준선은 연 5%': dict(p='x.py', q='없는 글 열두 글자가 넘음')}))
    assert [r['id'] for r in rows] == ['a', 'b']   # 알림이 없어도 근거가 사라지면 본다


def test_drop():
    n, got, no, _ = D.apply(N, A(drops=[dict(E0, path='calc.0.1.0')]), F, ok)
    assert (got, no) == (1, []) and n['calc'][0][1] == ['코드가 매일 계산']
    for e in (dict(path='calc.0.0', old='추정'), dict(path='one', old='기준은 5%'), dict(path='weak.0.0', old='약한 곳'), dict(path='calc.0.1.0', old='다른 글')):
        n, got, no, _ = D.apply(N, A(drops=[dict(E0, **e)]), F, ok); assert got == 0 and no and n == N, e
    n, got, no, _ = D.apply(N, A(drops=[dict(E0, path='calc.0.1.0'), dict(E0, path='calc.0.1.1', old='코드가 매일 계산')]), F, ok)
    assert no and len(n['calc'][0][1]) == 1   # 묶음을 통째로 비우지 않는다


def test_folded_and_stuck():
    rows, n, _ = world(A(edits=[E0]), frame=dict(on=True, apps=[dict(id='b')], mats=[]))
    assert rows == []   # 접어 둔 칸은 보지 않는다
    rows, n, L = world(A(unsure=['못 봄']), daily=dict(rows=[dict(id='a', tries=2)]))
    assert rows[0]['tries'] == 3 and any('사흘째' in f for f in os.listdir(L + '/finance-map/inbox'))


def test_build_hook():
    """만들기가 근거 사라짐을 일감으로 올리고, 켜짐은 작업표에서 읽는다"""
    import proof as P
    src = B.Src(dict(hub=tempfile.mkdtemp()))
    open(src.roots['hub'] + '/x.py', 'w').write('LIMIT = 9')
    n = dict(N, run=[['j1', '시세'], ['j2', '리포트', True], ['j3', '옛 일'], ['없음', '없는 작업']])
    assert len(P.gone(n, dict(a={'기준선은 연 5%': dict(p='x.py', q='LIMIT = 5')}), src)) == 1 and P.gone(n, dict(a={'기준선은 연 5%': dict(p='x.py', q='LIMIT   = 9'.replace('   ', ' '))}), src) == []
    assert len(P.gone(n, dict(a={'기준선은 연 5%': dict(p='gone.py', q='LIMIT = 5')}), src)) == 1 and P.gone(n, dict(a={'기준선은 연 5%': dict(p='top100:x.py', q='LIMIT = 5')}), src) == []
    assert [x['st'] for x in P.runs(n, [dict(name='j1'), dict(name='j2', enabled=False), dict(name='j3', enabled=False)])] == ['켜짐', '준비됨', '쉼']


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f(); print('통과', k)
