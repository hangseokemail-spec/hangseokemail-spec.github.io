#!/usr/bin/env python3
"""pool.py 시험. python3 core/data/pool.py test"""
import json, os, tempfile
import pool

NOW = '2027-01-02'


def item(i, day='2027-01-01', view='', firms=('NV',), **k):
    return {'id': i, 'day': day, 'kind': '기사', 'h': i, 'firms': list(firms), 'facts': [], 'view': view, 'next': [], **k}


def fact(i, firms=('NV',)):
    return {'id': i, 't': i, 'firms': list(firms), 'when': '오늘', 'src': [{'t': '가', 'u': 'https://a.com'}]}


def hub(tmp, apps, **more):
    for a, d in apps.items():
        pool.put(os.path.join(tmp, 'core/data/apps', a + '.json'), {'app': a, 'name': a, 'at': NOW, 'off': [], **d})
    for p, d in more.items():
        pool.put(os.path.join(tmp, p.replace('__', '/') + '.json'), d)
    return tmp


def run():
    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as led:
        h = hub(t, {'a': {'items': [item('a1', view='좋다', side='up', facts=[fact('a1-x'), fact('a1-y')]), item('a2', day='2026-10-01', view='옛것'), item('a3', view='거둔 것')], 'off': ['a3', 'a1-y']},
                    'b': {'items': [item('b1', view='나쁘다', side={'NV': 'down', 'MU': 'up'}, firms=('NV', 'MU'))], 'used': ['a1', 'a3']}})
        r = pool.find('NV', hub=h, now=NOW)
        assert [v['item'] for v in r['views']] == ['b1', 'a1'] and r['split']          # 지난 것과 거둔 것은 빠지고 갈린 판단은 나란히
        assert [f['id'] for f in r['facts']] == ['a1-x']                                # 거둔 사실도 빠진다
        assert pool.find('MU', hub=h, now=NOW)['views'][0]['side'] == 'up'              # 회사마다 쪽이 다르다
        assert [v['item'] for v in pool.find('NV', hub=h, now=NOW, app='b')['views']] == ['a1']   # 자기가 낸 것은 빼고
        assert len(pool.find('NV', hub=h, now=NOW, old=True)['views']) == 3
        pool.put(os.path.join(led, 'pool/inst.json'), {'app': 'inst', 'name': '기관', 'items': [item('s1', view='비밀')], 'used': ['a1'], 'off': []})
        pub, sec = pool.index(h, led, NOW)
        flat = json.dumps(pub, ensure_ascii=False)
        assert 's1' not in flat and 'inst' not in flat and [x[0] for x in sec['rows']] == ['s1']   # 비공개 앱은 이름도 공개 목록에 없다
        assert pub['fix'] == [{'id': 'a3', 'from': 'a', 'app': 'b'}]                    # 거둔 것을 쓴 앱이 드러난다
        assert dict((x[0], x[-1]) for x in pub['rows'])['a1'] == 1                      # 비공개 앱이 쓴 것은 공개 횟수에 넣지 않는다
        assert pool.find('NV', hub=h, now=NOW, ledger=led)['views'][0]['secret'] in (True, False)
        p = os.path.join(t, 'x.json')
        assert pool.put(p, pub) and not pool.put(p, pub)                                # 달라진 것이 없으면 쓰지 않는다

    L = [{**item(f'u{i}', view='v', side='up'), 'by': '검증된 눈'} for i in range(9)] + [{**item('n', day='2026-12-20', side='down'), 'by': '새 눈'}]
    sc = {'검증된 눈': [40, 30], '새 눈': [3, 3]}
    got = pool.order(L, sc, 5)
    assert len(got) == 5 and 'n' in [x['id'] for x in got]                              # 새 눈과 반대 판단의 자리
    assert pool.rate('새 눈', sc) is None and pool.rate('없는 눈', sc) is None           # 표본이 적으면 순위가 없다
    two = [{**item('가', view='v'), 'by': '못한 눈'}, {**item('나', view='v'), 'by': '잘한 눈'}]
    assert [x['id'] for x in pool.order(two, {'못한 눈': [40, 10], '잘한 눈': [40, 30]}, 0)] == ['나', '가']   # 같은 날이면 잘 맞은 눈이 먼저
    assert [x['id'] for x in pool.order([{**item('o'), 'by': '가'}], {}, 1)] == ['o']

    with tempfile.TemporaryDirectory() as t:
        P = {'projects': [{'id': 'new', 'name': '새 앱', 'tab': 'market'}, {'id': 'game', 'name': '게임', 'tab': 'play'}, {'id': 'hid', 'name': '숨김', 'tab': 'market', 'hidden': True}]}
        h = hub(t, {'a': {'items': [item('a1')]}}, projects=P)
        reg = lambda v: pool.put(os.path.join(t, 'core/data/pool/apps.json'), {'apps': {'new': v}} if v is not None else {'apps': {}})
        reg(None); assert len(pool.check(h, NOW)) == 1                                  # 명부에 없는 새 금융 앱은 걸린다
        reg({'gives': ['a'], 'reads': ['a']}); assert not pool.check(h, NOW)
        reg({'gives': ['a']}); assert '읽는 정보' in pool.check(h, NOW)[0]
        reg({'gives': ['a'], 'wait': {'why': '옮기는 중', 'by': '2027-01-05'}}); assert not pool.check(h, NOW) and pool.check(h, '2027-01-06')   # 미룬 날이 지나면 걸린다
        reg({'gives': ['zz'], 'reads': ['a']}); assert 'zz' in pool.check(h, NOW)[0]    # 적기만 하고 내지 않으면 걸린다
        pool.put(os.path.join(t, 'core/data/apps/a.json'), {'app': 'a', 'items': [item('a1', secret=True), item('a1', facts=[{'id': 'q', 't': 'q'}])]})
        reg({'gives': ['a'], 'reads': ['a']}); assert len(pool.check(h, NOW)) == 3      # 비공개 표지, 겹친 번호, 출처 없는 사실
    print('통과')


if __name__ == '__main__':
    run()
