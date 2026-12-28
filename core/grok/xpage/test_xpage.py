"""python3 core/grok/xpage/test_xpage.py: 임시 폴더에서 고르기, 막기, 채점, 그록에게 남기기를 끝까지 돌려 본다."""
import copy, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xpage as X

T = tempfile.mkdtemp()
X.HERE, X.INBOX, X.HOLD, X.CALLS, X.ORDERS = T, T + '/in', T + '/hold', T + '/calls.jsonl', T + '/ORDERS.md'
X.alive = lambda u: None
ED = '2026-12-30'


def P(i, who, **k):
    return {'url': f'https://x.com/{who}/status/{i}', 'author': '@' + who, 'posted': '2026-12-29T01:00:00.000Z', 'text': f'we saw 12.5 percent {i}', 'ko': '', 'view': 2, 'kind': '현장', **k}


def I(p, **k):
    return {'title': '병원이 예약 전화를 기계에 맡기기 시작했다', 'say': '간호사 한 명이 병원의 예약 전화 12.5%를 기계가 받는다고 적었다.', 'so': '사람이 하던 일의 자리가 실제로 바뀐 드문 기록이다.', 'who': p['author'], 'role': '병원 간호사', 'kind': '현장',
            'url': p['url'], 'level': '주장', 'check': '병원 발표에서는 같은 숫자를 찾지 못했다.', 'src': [], 'call': {'text': '1월에 병원이 발표한다', 'check_on': '2027-01-20', 'wrong_if': '발표가 없으면'}, **k}


ps = [P(1, 'aa'), P(2, 'bb'), P(3, 'cc'), P(4, 'dd'), P(5, 'ee', watch=True, view=0)]
X.jsave(T + '/in/2026-12-30.json', {'items': ps + [ps[0]]})
X.jsave(T + '/in/2026-12-30-rocketesla.json', {'items': [P(9, 'zz')]})
open(X.ORDERS, 'w').write('판: **옛날**\n<!-- NEXT -->\n- 옛 글\n<!-- /NEXT -->\n끝')
got, _ = X.posts(ED)
assert [x['url'][-1] for x in got] == list('1234'), got
J = [{'fact': '병원 전화의 12.5%를 기계가 받는다', 'url': ps[0]['url'], 'on': '12/29'}, {'fact': '예약 담당 구인 글이 줄었다', 'url': 'https://a.b/c', 'on': '12/20'}]
pg = {'lead': I(ps[0], join=J), 'signals': [I(ps[1]), I(ps[2])], 'split': {'q': '계속 늘까', 'a': {'stand': '는다', 'say': '이유', 'who': '@aa', 'url': ps[0]['url']}, 'b': {'stand': '준다', 'say': '이유', 'who': '@dd', 'url': ps[3]['url']}}, 'to_grok': ['현장 글을 더']}
bad = lambda f: (lambda q: (f(q), X.errors(q, got))[1])(copy.deepcopy(pg))
assert not X.errors(copy.deepcopy(pg), got)
assert bad(lambda q: q['lead'].update(url='https://x.com/no/status/7'))                     # 지어낸 주소
assert bad(lambda q: q['lead'].update(who='@bb'))                                           # 남의 말로 바꿈
assert bad(lambda q: q['lead'].update(level='사실'))                                         # 출처 없는 사실
assert bad(lambda q: q['lead'].update(level='사실', src=[{'name': 'X', 'url': ps[1]['url']}]))  # X를 출처로 댐
assert bad(lambda q: q['split']['b'].update(who='@aa', url=ps[0]['url']))                   # 한 사람이 양쪽
assert bad(lambda q: q['lead'].update(join=J[:1]))                                          # 글 하나만 옮김
assert bad(lambda q: q['lead'].update(join=[J[0], J[0]]))
assert bad(lambda q: q.update(signals=[]))
assert bad(lambda q: q.update(quiet=True))
assert X.put_write(ED, copy.deepcopy(pg), by='아스트라') == []
assert '현장 글을 더' in open(X.ORDERS).read() and '옛' not in open(X.ORDERS).read()
ok = {'rows': [{'at': 'lead', 'ok': True}, {'at': 'signals[0]', 'ok': True}, {'at': 'signals.1', 'ok': True, 'level': '소문'}]}
assert X.put_verify(ED, ok, '아스트라')                                                       # 쓴 AI는 확인 못 함
assert X.put_verify(ED, {'rows': ok['rows'][:1]}, '네온')                                    # 빠뜨린 글이 있으면 안 넣음
assert X.put_verify(ED, ok, '네온') == []
h = X.jload(T + f'/hold/{ED}/x.json')
assert h['signals'][1]['level'] == '소문' and len(X.calls()) == 3 and h['record']['n'] == 0
X.put_judge('2027-01-20', {'rows': [{'id': f'X-{ED}-1', 'result': '맞음', 'src': []}, {'id': f'X-{ED}-2', 'result': '틀림', 'why': '없었다', 'src': [{'name': 'a', 'url': 'https://a.b'}]}]}, '아스트라')
r = {x['id'][-1]: x for x in X.calls()}
assert not r['1'].get('result') and r['1']['check_on'] == '2027-01-27' and r['2']['result'] == '틀림'   # 근거 없는 맞음은 인정하지 않음
assert X.trust()['@bb'] == {'맞음': 0, '틀림': 1, 'n': 1} and X.record('2027-01-20')['n'] == 1
X.put_write(ED, copy.deepcopy(pg), by='아스트라')
X.put_verify(ED, {'rows': [{'at': 'lead', 'block': '틀림'}, {'at': 'signals.0', 'same': True, 'note': '흔한 요약'}, {'at': 'signals.1'}]}, '네온')
assert '보통 AI' in X.jload(T + f'/hold/{ED}/x.json')['cut'][1]['why'] and X.jload(T + f'/hold/{ED}/x.json')['quiet']                                          # 하나만 남으면 쉬는 날 화면
E2 = '2026-12-31'
X.jsave(T + f'/in/{E2}.json', {'items': [P(i, w) for i, w in ((11, 'aa'), (12, 'bb'), (13, 'cc'), (14, 'dd'))]})
q2 = [P(11, 'aa'), P(12, 'bb'), P(13, 'cc'), P(14, 'dd')]
good = {'lead': I(q2[0], join=[{'fact': '병원 전화의 12.5%를 기계가 받는다', 'url': q2[0]['url']}, J[1]]), 'signals': [I(q2[1]), I(q2[2])]}
asked = []
X.codex = lambda q, *a: (asked.append(q), {'rows': []} if '열 개를 골라' in q else copy.deepcopy(good))[1]
X.second = lambda q: ({'rows': [{'at': a, 'block': '과장' if a == 'lead' and len(asked) < 3 else ''} for a in ('lead', 'signals.0', 'signals.1')]}, '네온')
assert X.run(E2, ED) == 0
assert len(asked) == 3 and '과장' in asked[2]                                                 # 보통 AI, 쓰기, 막힌 곳 고치기
h = X.jload(T + f'/hold/{E2}/x.json')
assert not h.get('quiet') and h['lead']['who'] == '@aa' and not h['cut'] and h['verified']['by'] == '네온'
print('통과')
