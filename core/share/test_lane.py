#!/usr/bin/env python3
"""python3 core/share/test_lane.py — 지어낸 자료로 보내기, 받기, 답하기, 표를 확인한다"""
import os
import tempfile

import lane as N

NOW = '2026-12-25T11:00:00+09:00'
X = {'id': 'r:1', 'about': '회사', 'on': ['AAA'], 'kind': '리포트', 'line': '2027년 매출이 20% 늘어 120억 달러가 된다고 봤다.', 'why': '성장 추정과 견줄 것', 'dir': '좋음', 'sure': '의견', 'day': '2026-12-24', 'seen': '리포트 원문', 'part': '성장',
     'nums': [{'what': '매출', 'v': 120, 'u': '억 달러', 'period': 'FY2027'}], 'roots': 1, 'src': [{'name': '가 증권', 'ref': 'reports/cards/x.json'}]}
NEWS = {**X, 'id': 'n:1', 'kind': '소식', 'sure': '확인', 'seen': '공시', 'open': True}


def ledger():
    d = tempfile.mkdtemp()
    os.makedirs(f'{d}/wealth')
    return d


def test_shape():
    assert N.bad(X) == [] and N.bad(NEWS) == []
    for k, v in (('id', ''), ('on', []), ('on', 'AAA'), ('kind', '글'), ('sure', '소문'), ('line', '지금 사야 할 회사로 꼽혔다고 한다.'), ('nums', [{'what': '매출', 'v': '120', 'u': '%', 'period': '2027'}]), ('nums', [{'what': '매출', 'v': 1, 'u': '%'}]), ('nums', None),
                 ('roots', 0), ('src', []), ('src', [{'name': '가'}]), ('day', '어제'), ('open', True), ('to', ['없는앱']), ('seen', None), ('part', '값')):
        assert k in N.bad({**X, k: v}), k


def test_put():
    L = ledger()
    assert N.put(L, 'reports', [X], NOW) == (1, 0) and N.put(L, 'reports', [X], NOW) == (0, 0)
    try:
        N.put(L, 'reports', [{**X, 'id': 'r:2'}, {**X, 'id': 'r:3', 'line': ''}], NOW)
        raise AssertionError('틀린 것을 넣음')
    except ValueError:
        assert len(N.items(L)) == 1                       # 하나라도 틀리면 모두 넣지 않는다
    assert N.put(L, 'reports', [{**X, 'why': '다르게'}], NOW) == (0, 1) and N.items(L)[0]['rev'] == 2


def test_market_fields():
    L, m = ledger(), {**X, 'id': 'r:m', 'about': '시장', 'on': [], 'part': '시장', 'topic': '신용', 'house': '가 증권', 'due': '2027-03-31', 'measure': '하이일드 가산금리 4% 위'}
    assert N.bad(m) == [] and N.bad({**X, 'topic': '신용'}) == ['topic'] and N.bad({**m, 'topic': '환율'}) == ['topic'] and N.bad({**m, 'due': ''}) == ['due']
    N.put(L, 'reports', [m], NOW, {'ok': True, 'none_against': True})
    x = N.take(L, 'regime', NOW)[0]
    assert {k: x[k] for k in ('topic', 'house', 'due', 'measure')} == {k: m[k] for k in ('topic', 'house', 'due', 'measure')}
    N.put(L, 'reports', [], '2026-12-26T09:00:00+09:00', {'ok': False})
    d = N.load(N.home(L, 'out', 'reports.json'))
    assert d['today'] == {'ok': False} and len(d['items']) == 1


def test_take():
    L = ledger()
    N.put(L, 'reports', [X, {**X, 'id': 'r:m', 'about': '시장', 'on': [], 'part': '시장'}], NOW)
    N.put(L, 'news', [NEWS], NOW)
    assert [x['id'] for x in N.take(L, 'top100', NOW)] == ['r:1'] and [x['id'] for x in N.take(L, 'regime', NOW)] == ['r:m'] and [x['id'] for x in N.take(L, 'fund', NOW)] == ['n:1']
    assert N.take(L, 'fund', NOW, on=['BBB']) == [] and len(N.take(L, 'fund', NOW)) == 1      # 받기만 하고 답하지 않으면 다시 온다
    N.use(L, 'fund', 'n:1', 1, '반영', '추정', '매출 추정을 고침', NOW)
    assert N.take(L, 'fund', NOW) == [] and len(N.take(L, 'fund', NOW, every=True)) == 1
    N.put(L, 'news', [{**NEWS, 'line': '회사가 숫자를 80억 달러로 고쳐 다시 알렸다.'}], NOW)
    assert len(N.take(L, 'fund', NOW)) == 1               # 고쳐지면 다시 온다
    N.put(L, 'news', [{'id': 'n:1', 'off': True}], NOW)
    assert N.take(L, 'fund', NOW)[0]['off'] and N.take(L, 'pb', NOW) == []                      # 받은 앱에만 거둔 것을 알린다


def test_use_needs_why():
    L = ledger()
    N.put(L, 'news', [NEWS], NOW)
    N.take(L, 'fund', NOW)
    for a in (('fund', 'n:1', 1, '반영', '', '이유'), ('fund', 'n:1', 1, '참고', '', ''), ('regime', 'n:1', 1, '참고', '', '이유'), ('fund', '없음', 1, '참고', '', '이유'), ('fund', 'n:1', 2, '참고', '', '이유')):
        try:
            N.use(L, *a, NOW)
        except ValueError:
            continue
        raise AssertionError(a)


def test_versions():
    """받은 판에만 답한다. 거둔 것은 기한이 지났거나 받을 앱에서 빠져도 받았던 앱에 닿는다"""
    L = ledger()
    N.put(L, 'news', [{**NEWS, 'until': '2026-12-26'}], NOW)
    N.take(L, 'fund', NOW)
    N.put(L, 'news', [{**NEWS, 'why': '새 판', 'until': '2026-12-26'}], NOW)
    N.use(L, 'fund', 'n:1', 1, '참고', None, '첫 판만 봄', NOW)
    assert N.take(L, 'fund', NOW)[0]['rev'] == 2
    N.put(L, 'news', [{'id': 'n:1', 'off': True}], '2026-12-28T09:00:00+09:00')
    assert N.take(L, 'fund', '2026-12-28T09:00:00+09:00', on=['ZZZ'])[0]['off']
    L = ledger()
    N.put(L, 'news', [NEWS], NOW)
    N.take(L, 'fund', NOW)
    N.put(L, 'news', [{**NEWS, 'to': ['pb']}], NOW)
    assert N.take(L, 'fund', NOW)[0]['off'] and not N.take(L, 'pb', NOW)[0].get('off')
    late = '2027-03-10T09:00:00+09:00'                        # 오래돼 지워진 뒤 같은 이름이 다시 와도 판 번호가 이어진다
    N.put(L, 'news', [], late)
    assert not N.items(L)
    N.put(L, 'news', [NEWS], late)
    assert N.items(L)[0]['rev'] == 3


def test_table():
    L = ledger()
    N.put(L, 'news', [NEWS], NOW)
    row = lambda now=NOW: next(r for r in N.table(L, '/nowhere', now)['apps'] if r['app'] == 'fund')  # noqa: E731
    assert '한 번도 받지 않음' in row()['gap']
    N.take(L, 'fund', NOW)
    assert row()['took'] == 1 and any('답하지 않은' in g for g in row('2026-12-29T09:00:00+09:00')['gap'])
    N.use(L, 'fund', 'n:1', 1, '반영', '추정', '이유', NOW)
    assert (row()['used'], row()['put']) == (1, 1) and not any('답하지' in g for g in row('2026-12-29T09:00:00+09:00')['gap'])


for k, f in list(globals().items()):
    if k.startswith('test_'):
        f()
        print('통과', k)
