"""노선도의 매크로 뷰 자료 시험. python3 core/map/test_build.py (비공개 글은 쓰지 않고 지어낸 글로만 본다)"""
import copy, datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '../future')]
import build as b
import view as V

G = [dict(id=i, h='제목 ' + i, items=[dict(t='규칙', s='지금 씀'), dict(t='빈 조건', s='정하지 않음', propose='제안')]) for i in b.HOW]


def test_how():
    got, bad = b.howto(dict(how=G))
    assert bad is None and got == G
    assert b.howto({}) == ([], None)   # 아직 안 적은 것은 고장이 아니다


def test_how_bad():
    def broke(f):
        g = copy.deepcopy(G); f(g); return b.howto(dict(how=g))
    for f in (lambda g: g.pop(), lambda g: g[0].update(h=''), lambda g: g[1].update(items=[]), lambda g: g[2]['items'][0].update(s='씀'),
              lambda g: g[3]['items'][1].pop('propose'), lambda g: g[4]['items'][0].update(t=None), lambda g: g.__setitem__(0, '글')):
        got, bad = broke(f)
        assert got == [] and bad, bad
    assert b.howto(dict(how='글'))[0] == [] and b.howto(dict(how='글'))[1]


def test_lastruns():
    with tempfile.TemporaryDirectory() as L:
        os.makedirs(os.path.join(V.base(L), 'look'))
        now = dt.datetime.combine(V.START + dt.timedelta(days=2), dt.time(12), b.KST)
        assert b.lastruns(V, L, now) == dict(runs={}, end=None)   # 첫 실행 전
        for i, r, by in ((0, 'am', '담당'), (1, 'am', '계정 B'), (0, 'pm', '계정 B')):
            d = (V.START + dt.timedelta(days=i)).isoformat()
            with open(os.path.join(V.base(L), 'look', f'{d}-{r}.json'), 'w') as f:
                json.dump(dict(day=d, round=r, by=by, at=d + 'T10:00+09:00'), f)
        with open(os.path.join(V.base(L), 'day.jsonl'), 'w') as f:
            for i in (0, 1):
                d = (V.START + dt.timedelta(days=i)).isoformat()
                f.write(json.dumps(dict(day=d, at=d + 'T22:24+09:00', by='담당')) + '\n')
        got = b.lastruns(V, L, now)
        d1 = (V.START + dt.timedelta(days=1)).isoformat()
        assert got['runs']['아침']['day'] == d1 and got['runs']['아침']['by'] == '계정 B' and got['runs']['저녁']['day'] == V.START.isoformat()
        assert got['end']['day'] == d1


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f(); print('통과', k)
