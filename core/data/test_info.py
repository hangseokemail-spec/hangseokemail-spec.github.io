#!/usr/bin/env python3
"""info.py 시험. python3 core/data/info.py test"""
import json, os, tempfile
import info

NOW = '2027-01-02'


def item(i, day='2027-01-01', view='', firms=('NV',), **k):
    return {'id': i, 'day': day, 'kind': '기사', 'h': i, 'firms': list(firms), 'facts': [], 'view': view, 'next': [], **k}


def fact(i, firms=('NV',), **k):
    return {'id': i, 't': i, 'firms': list(firms), 'when': '오늘', 'src': [{'t': '가', 'u': 'https://a.com'}], **k}


def hub(tmp, apps, **more):
    for a, d in apps.items():
        info.put(os.path.join(tmp, 'core/data/apps', a + '.json'), {'app': a, 'name': a, 'at': NOW, 'off': [], **d})
    for p, d in more.items():
        info.put(os.path.join(tmp, p + '.json'), d)
    return tmp


def V(i, by, side=None, day='2027-01-01'):
    return {**item(i, view='v', side=side, day=day), 'by': by}


def run():
    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as led:
        h = hub(t, {'a': {'items': [item('a1', view='좋다', side='up', facts=[fact('a1-x'), fact('a1-y'), fact('a1-z', num={'kind': '추정'})]), item('a2', day='2026-10-01', view='옛것'), item('a3', view='거둔 것')], 'off': ['a3', 'a1-y']},
                    'b': {'items': [item('b1', view='나쁘다', side={'NV': 'down', 'MU': 'up'}, firms=('NV', 'MU'), facts=[fact('b1-x', ('MU',))]), item('b2', **{'from': ['a3']}), item('b3', **{'from': ['b2', 'a1']}), item('b4', view='쓴 것', **{'from': ['a1']})]},
                    'c': {'items': [{'id': 'c1', 'kind': '기사', 'h': 'x', 'day': '2027-13-40', 'facts': []}, item('c2', facts=[{'t': '번호 없음', 'src': ['말']}]), item('c3', view='새면 안 됨', secret=True), item('c4', facts=[fact('c4-x', secret=True)])]}})
        r = info.find('NV', hub=h, now=NOW)
        assert sorted(v['item'] for v in r['views']) == ['a1', 'b1', 'b4'] and r['sides'] == {'up': 1, 'down': 1, 'mixed': 0}   # 지난 것, 거둔 것, 꼴이 틀린 것, 비공개 표지가 붙은 것은 빠진다
        assert [f['id'] for f in r['facts']] == ['a1-x'] and [f['id'] for f in r['guess']] == ['a1-z']      # 거둔 사실은 빠지고 추정은 사실과 섞이지 않는다
        assert [f['id'] for f in info.find('NV', hub=h, now=NOW, limit=1)['facts']] == ['a1-x']             # 다른 회사의 사실이 자리를 먹지 않는다
        assert info.find('MU', hub=h, now=NOW)['views'][0]['side'] == 'up' and info.find(hub=h, now=NOW)['sides']['mixed'] == 1
        assert sorted(v['item'] for v in info.find('NV', hub=h, now=NOW, app='b')['views']) == ['a1']       # 자기가 낸 것은 빼고
        assert 'a3' not in json.dumps(info.find('NV', hub=h, now=NOW, old=True)) and len(info.find('NV', hub=h, now=NOW, old=True)['views']) == 4   # 지난 것은 볼 수 있어도 거둔 것은 안 나온다
        alone = info.index(h, None, NOW)[0]
        assert [f['id'] for f in alone['fix']] == ['b2', 'b3']                          # 거둔 것을 쓴 것은 한 다리 건너도 빠진다
        assert {x[0]: x[-1] for x in alone['rows']}['a1'] == 1 and [a['bad'] for a in alone['apps'] if a['app'] == 'c'] == [4]
        info.put(os.path.join(led, 'pool/inst.json'), {'app': 'inst', 'name': '기관', 'items': [item('s1', view='비밀'), item('s2', **{'from': ['a3']}), item('s3', **{'from': ['a1']})]})
        os.makedirs(os.path.join(led, 'daily'))
        with open(os.path.join(led, 'daily/견줌.jsonl'), 'w') as f:
            f.write('{"t":"견줌","got":"맞음"}\n{"t":"견줌","got":"늦음"}\n{"t":"견줌","got":"끊어짐"}\n')
        pub, sec = info.index(h, led, NOW)
        assert pub == alone                                                            # 장부를 붙여도 공개 목록은 한 글자도 달라지지 않는다
        assert [x[0] for x in sec['rows']] == ['s3', 's1'] and [f['id'] for f in sec['fix']] == ['s2']      # 비공개 앱이 쓴 거둔 정보는 장부에서 드러난다
        assert info.score(led) == {'Seoks Daily 기사': [2, 1]}                          # 늦음은 세지 않는다
        assert {v['item']: v['secret'] for v in info.find('NV', hub=h, now=NOW, ledger=led)['views']} == {'a1': False, 'b1': False, 'b4': False, 's1': True}
        p = os.path.join(t, 'x.json')
        assert info.put(p, pub) and not info.put(p, pub)                                # 달라진 것이 없으면 쓰지 않는다
        info.put(os.path.join(t, 'radar/kick.json'), {'changes': [{'id': 'k', 'date': NOW, 'title': '변화', 'tag': None, 'so': '그래서', 'win': [{'t': 'NV'}], 'lose': [{'t': 'MU'}, {'t': 'NV'}]}]})
        assert info.find('NV', topic='없음', hub=h, now=NOW)['views'] == [] and {v['item']: v['side'] for v in info.find('NV', hub=h, now=NOW)['views']}[f'kick-k-{NOW}'] == 'mixed'

    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as led:   # 1/2 아스트라 2와 네온이 깬 입력들
        bad = [item('x1', **{'from': [{}]}), item('x2', facts=[fact('x2-x', src=1)]), item('x3', day='9999-12-31'), item('x4', next=['2027-01-10 실적']), item('x5', next=[{'d': NOW, 't': 'x', 'secret': True}]), item('x6', facts=[fact('x6-x', src=[{'u': 'https://'}])])]
        h = hub(t, {'a': {'items': [item('a1', facts=[fact('a1-x')]), *bad], 'off': ['a1']}, 'b': {'items': [item('b1', day='2027-13-40', **{'from': ['a1']}), item('b2', **{'from': ['a1-x']})]}, 'c': {'items': [item('c1', view='v', **{'from': ['b1']})]}})
        info.put(os.path.join(t, 'radar/kick.json'), {'changes': [{'id': 'k', 'date': NOW, 'title': '비밀', 'so': 'x', 'secret': True, 'win': [{'t': 'NV'}]}]})
        assert all(info.faults(x) for x in bad) and info.rows(info.files(h), h, NOW)[0] == []
        info.put(os.path.join(led, 'pool/s.json'), {'app': 's', 'items': [item('s1', facts=[fact('s1-x', secret=False)], next=[{'d': NOW, 't': 'x', 'firms': ['NV'], 'secret': False}])]})
        r = info.find('NV', hub=h, ledger=led, now=NOW)
        assert r['facts'][0]['secret'] and r['next'][0]['secret']                       # 장부에서 온 것은 안에 무어라 적혀 있어도 비공개다

    sc = {'잘한 눈': [40, 36], '못한 눈': [40, 4], '새 눈': [3, 3]}
    got = lambda L, n: [x['id'] for x in info.choose(L, sc, n, 'NV', NOW)]
    assert got([V(f'm{i}', '못한 눈', day=NOW) for i in range(3)] + [V('g', '잘한 눈')], 2)[0] == 'g'          # 하루 늦어도 잘 맞은 눈이 먼저
    assert got([V('o', '잘한 눈', day='2026-09-01'), V('n', '못한 눈', day=NOW)], 0) == ['n', 'o']            # 오래된 성공은 힘이 준다
    L = [V(f'u{i}', '잘한 눈', 'up') for i in range(5)] + [V('y', '새 눈', day='2026-12-20'), V('d', '못한 눈', 'down', '2026-12-25')]
    assert {'y', 'd', 'u4'} <= set(got(L, 5)) and len(got(L, 5)) == 5                   # 새 눈과 반대 판단이 서로를 밀어내지 않는다
    assert set(got([V('x', '잘한 눈', 'mixed'), V('u', '잘한 눈', 'up'), V('d', '못한 눈', 'down')], 2)) == {'u', 'd'}
    assert set(got([V(f'a{i}', '잘한 눈') for i in range(4)] + [V('b', '못한 눈')], 2)) == {'a3', 'b'}         # 한 눈이 자리를 모두 차지하지 않는다
    assert info.rate('새 눈', sc) is None and info.rate('없는 눈', sc) is None           # 표본이 적으면 순위가 없다

    assert got([V('y', '새 눈', day=NOW), V('g', '잘한 눈', day=NOW)], 1) == ['g']       # 한 자리면 잘 맞은 눈
    assert 'z' in got([V(f'y{i}', '새 눈', day=NOW) for i in range(9)] + [V(f'g{i}', '잘한 눈', day=NOW) for i in range(9)] + [V('z', '또 새 눈', day='2026-12-01')], 10)   # 새 눈의 몫도 눈마다 나눈다

    with tempfile.TemporaryDirectory() as t:
        P = {'projects': [{'id': 'new', 'name': '새 앱', 'tab': 'market'}, {'id': 'game', 'name': '게임', 'tab': 'play'}, {'id': 'hid', 'name': '숨김', 'tab': 'market', 'hidden': True}]}
        h = hub(t, {'a': {'items': [item('a1')]}}, projects=P)
        for n, s in (('yes.py', "info.find(firm='NV')"), ('no.py', '# 안 읽음')):
            with open(os.path.join(t, n), 'w') as f:
                f.write(s)
        reg = lambda v: info.put(os.path.join(t, 'core/data/pool/apps.json'), {'apps': {'new': v} if v else {}})
        reg(None); assert len(info.check(h, NOW)) == 1                                  # 명부에 없는 새 금융 앱은 걸린다
        ok = {'gives': ['a'], 'reads': {'a': 'yes.py'}}
        reg(ok); assert not info.check(h, NOW)
        reg({'gives': ['a']}); assert '읽는 정보' in info.check(h, NOW)[0]
        reg({**ok, 'reads': {'a': 'no.py'}}); assert '부르는 줄이 없음' in info.check(h, NOW)[0]                  # 적기만 하고 읽지 않으면 걸린다
        reg({'gives': ['a'], 'wait': {'why': '옮기는 중', 'by': '2027-01-05'}}); assert not info.check(h, NOW) and info.check(h, '2027-01-06')   # 미룬 날이 지나면 걸린다
        reg({**ok, 'gives': ['zz']}); assert 'zz' in info.check(h, NOW)[0]
        hub(t, {'a': {'items': [item('a1', secret=True), item('a2', facts=[{'id': 'q', 't': 'q'}]), item('a3'), item('a4', **{'from': ['soje-1']})]}, 'b': {'items': [item('a3')]}})
        reg(ok); assert len(info.check(h, NOW)) == 4, info.check(h, NOW)                # 비공개 표지, 출처 없는 사실, 다른 앱과 겹친 번호, 공개 창구에 없는 번호

    with tempfile.TemporaryDirectory() as t:
        h = hub(t, {'a': {'items': [item('a1')]}})
        bad = {'무엇': '엘리엇 파동', '결과': '안 통함', '왜': '새 회사에서 사라짐', '자리': 'x', '된것': False}
        assert info.log(bad, t, NOW) and not info.log(bad, t, NOW)                       # 같은 줄은 한 번만
        L, miss = info.done(['엘리엇', '안 통함'], h, t, NOW)
        assert [r['why'] for r in L] == ['새 회사에서 사라짐'] and miss == ['매매 시험', '자료']   # 못 본 곳을 '없다'로 넘기지 않는다
        assert info.done(['엘리엇'], h, None, NOW) == ([], ['해 본 일', '매매 시험', '자료'])
        try:
            info.log({**bad, '왜': ''}, t); raise AssertionError('이유 없는 안 된 일이 적힘')
        except SystemExit:
            pass

    with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as led:   # 1/2 네온의 마지막 확인
        h = hub(t, {'a': {'items': [item('a1', view='v'), item('a2', view='v', by=['A', 'B']), item('a3', view='남음')], 'off': 'a1'}, 'b': {'items': [item('b1', view='v')], 'off': [{'id': 'b1'}]}}, projects={'projects': []})
        assert [v['item'] for v in info.find(hub=h, now=NOW)['views']] == ['a3'] and len(info.check(h, NOW)) == 3
        for bad in (h, os.path.join(h, 'core/data'), info.HUB):
            try:
                info.log({'무엇': 'x', '결과': 'x', '자리': 'x', '된것': True}, bad); raise AssertionError('공개 자리에 적힘')
            except SystemExit:
                pass
        info.log({'무엇': '숫자 날짜', '결과': 'x', '자리': 'x', '된것': True, '날짜': 20270102}, led, NOW)
        assert info.done(['숫자'], h, led, NOW)[0][0]['day'] == NOW and info.done([''], h, led, NOW)[0] == info.done(['secret'], h, led, NOW)[0] == []
    print('통과')


if __name__ == '__main__':
    run()
