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


def test_framed():
    N = lambda i, k: dict(id=i, kind=k)   # noqa: E731
    m = dict(nodes=[N('px', 'mat'), N('old', 'mat'), N('news', 'app'), N('etf', 'app')],
             edges=[dict(f='px', t='news', r='답', st='ok', w='종가'), dict(f='px', t='etf', r='답', st='ok'), dict(f='old', t='news', r='답', st='ok')])
    assert b.framed(m) == (None, None)   # 새 틀이 없으면 옛 화면 그대로
    m['frame'] = dict(on=True, apps=[dict(id='news', name='신문', step=1), dict(id='acct2', name='자산관리', step=4, new=True)], mats=['px'])
    f, bad = b.framed(m)
    assert bad is None and [(w['f'], w['t']) for w in f['ways']] == [('px', 'news')] and f['fold'] == ['old', 'etf']
    m['edges'][0]['aside'] = 1; assert b.framed(m)[0]['ways'] == []; del m['edges'][0]['aside']   # 지난 호에만 남은 연결은 길로 그리지 않는다
    assert len(m['nodes']) == 4   # 접을 뿐 지우지 않는다
    for k, v in (('mats', ['news']), ('mats', []), ('apps', [dict(id='없음', name='이름', step=1)])):
        got, bad = b.framed(dict(m, frame=dict(m['frame'], **{k: v}))); assert got is None and bad
    m['frame']['on'] = False
    assert b.framed(m) == (None, None) and not any('fold' in n for n in m['nodes'])   # 끄면 접힘도 풀린다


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


def test_floormove():
    with tempfile.TemporaryDirectory() as H, tempfile.TemporaryDirectory() as L:
        os.makedirs(H + '/core/thesis/changes'); os.makedirs(L + '/frames')
        put = lambda p, x: json.dump(x, open(p, 'w'))   # noqa: E731
        assert b.floormove(H, L) is None   # 원본이 없으면 지어내지 않는다
        put(L + '/frames/%s.json' % b.FLOOR, dict(name='물음', scenarios=[dict(s='기본', looks_like='느려짐'), dict(s='강세', looks_like='빨라짐')]))
        st = H + '/core/thesis/lines_status.json'
        put(st, dict(frames={b.FLOOR: dict(lean='기본')}))
        assert b.floormove(H, L)['move'] is None
        tilt = lambda x, y, **k: dict(frame=b.FLOOR, kind='기울기', before=x, after=y, **k)   # noqa: E731
        line = {'line': 'L', 'frame': b.FLOOR, 'from': 'twse:매출', 'after': '켜짐', 'dir': '내림', 'first_data': '처음'}
        put(H + '/core/thesis/changes/2026-01-02.json', dict(changes=[tilt(None, '강세', first_data='처음'), line, tilt('강세', '기본', first_data='처음'), dict(tilt('강세', '깨짐'), frame='F-other')]))
        put(H + '/core/thesis/changes/2026-01-03.json', dict(changes=[dict(line, frame='F-other')]))
        m = b.floormove(H, L)['move']
        assert (m['day'], m['from'], m['to'], m['was'], m['fresh']) == ('2026-01-02', '강세', '기본', '빨라짐', True) and m['by'] == [dict(what='매출', dir='내림', on=True, fresh=True)]
        put(H + '/core/thesis/changes/2026-01-02.json', dict(changes=[tilt('강세', '기본')]))
        assert b.floormove(H, L)['move']['fresh'] is False
        put(st, dict(frames={b.FLOOR: dict(lean='강세')}))
        assert b.floormove(H, L)['move'] is None   # 지금 답과 어긋나는 기록은 싣지 않는다


def test_line():
    import feed as F
    long = '아주 긴 글을 화면이 자르지 않게 쓰는 쪽에서 짧은 한 줄을 따로 적어야 합니다. 둘째 문장입니다.'
    assert F.line(dict(kind='화면', what=long), '첫 화면을 바꿈') == '첫 화면을 바꿈'
    assert F.line(dict(kind='화면', what=long)) == F.line(dict(kind='화면', what=long), '가' * 40) == F.PLAIN['화면']   # 자르지 않는다
    assert F.line(dict(kind='고침', what='짧게 고쳤습니다. 둘째 문장입니다.')) == '짧게 고쳤습니다.'
    assert all(len(t) <= F.LINE for t in F.PLAIN.values()) and set(F.KINDS) - set(F.PLAIN) == {'보고', '점검'}
    with tempfile.TemporaryDirectory() as d:
        put = lambda n, **k: json.dump(dict(k, what=long), open(os.path.join(d, n), 'w'))   # noqa: E731
        put('20261228-0100-옛.json'); put('20270101-0100-좋음.json', short='짧은 한 줄'); put('20270101-0200-점검.json', kind='점검')
        assert F.toolong(d) == []
        put('20270101-0300-없음.json'); put('20270101-0400-김.json', short='가' * 37)
        assert len(F.toolong(d)) == 2
    assert F.toolong(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'inbox')) == []   # 지금 올라와 있는 알림


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f(); print('통과', k)
