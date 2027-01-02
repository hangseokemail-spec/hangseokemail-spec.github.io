#!/usr/bin/env python3
"""python3 core/review/test_pair.py: 고르기, 판정, 급한 고침, 두 번 고침 뒤 멈춤, 가리기, 차례(가짜 깃허브와 가짜 AI, 돈 0)"""
import json, os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ['RUNNER_CACHE'] = tempfile.mkdtemp()
import pair as P  # noqa: E402

F = lambda n, p='', **k: dict({'filename': n, 'patch': p, 'status': 'modified'}, **k)  # noqa: E731
# 고르기
assert not P.pick([F('daily/app.js', '+const a=1'), F('README.md', '+password_hash'), F('core/wealth/test_book.py', '+x'), F('brief/index.html', '+<p>로그인</p>')])
assert P.pick([F('core/server/auth/seoks_auth.py', '+x')]) == {'로그인과 권한': ['core/server/auth/seoks_auth.py']}
assert P.pick([F('a/server.js', "-db.exec('ALTER TABLE t ADD c')")]).get('자료 구조') and '개인 기록' in P.pick([F('app/js/save.js', '+x')])
assert '로그인과 권한' in P.pick([F('core/radar/qa_api.py', '-                if gate is None or not self._authed():')]), '잠금을 없애는 줄(PR 985)'
assert not P.pick([F('a.py', ' ALTER TABLE t')]), '바뀌지 않은 줄은 보지 않음'
# 줄 읽기
assert P.said('- 급한 고침: 로그인이 안 됨', '급한 고침') == '로그인이 안 됨' and not P.said('급한 고침: <이유>\n석스님 확인:', '급한 고침') and not P.said(None, '석스님 확인')
# 가리기
c = P.clean('k="sk-abcdefghijklmnop1234" password = "hunter2222" a@b.com 010-1234-5678 ghp_aaaaaaaaaaaaaaaaaaaaaa tokens: 3')
assert not any(w in c for w in ('hunter2', 'sk-abc', 'a@b', '1234-5678', 'ghp_')) and 'tokens: 3' in c
# 판정
hi = {'where': 'a', 'issue': '기록이 지워짐', 'suggest': 'b', 'severity': 'high', 'confidence': 90}
R = lambda k, its=(), ask=None: {'key': k, 'ai': '아스트라', 'sec': 1, 'summary': '', 'items': list(its), 'ask': ask}  # noqa: E731
st = lambda rs, body='', k='k': P.state({'rounds': rs}, body, k)[0]  # noqa: E731
assert st([]) == 'pending' and st([R('k')]) == 'success' and st([R('k', [hi])]) == 'failure' and st([R('k', [dict(hi, confidence=50)])]) == 'success'
assert st([], '급한 고침: 앱이 안 열림') == 'success' and st([R('k', [hi])], '석스님 확인: 응') == 'success'
assert st([R('k', ask={'what': 'x'})]) == 'failure' and st([R('옛')]) == 'pending', '새로 고친 것은 다시 본다'
three = [R('1', [hi]), R('2', [hi]), R('3', [hi])]
assert P.tries({'rounds': three}) == 3 and st(three, k='4') == 'failure' and P.tries({'rounds': [R('0', [hi]), R('1')]}) == 0
# 차례: 다른 회사 먼저, 많이 남은 쪽 먼저, 막히면 다음
ans = json.dumps({'summary': 's', 'items': [hi], 'ask': None}, ensure_ascii=False)
def boom(t): raise RuntimeError('한도')  # noqa: E704
who = [('claude', '오퍼스', lambda t: ans, 99), ('openai', '아스트라', boom, 50), ('google', '네온', lambda t: '```json\n' + ans + '\n```', 20)]
assert [x[1] for x in P.order(who, 'claude')] == ['아스트라', '네온', '오퍼스']
r, bad = P.look(who, 'claude', 't')
assert r['ai'] == '네온' and not r['same'] and '한도' in bad[0] and P.look([who[1]], 'claude', 't')[0] is None
assert P.look([who[0]], 'claude', 't')[0]['same']
# 공개 저장소의 글에는 빈틈을 적지 않는다
rec = {'repo': 'hub', 'pr': 1, 'title': 't', 'kinds': {'개인 기록': ['a']}, 'rounds': [dict(R('k', [hi]), at='x', cut=[])]}
assert '지워짐' not in P.note(rec, rec['rounds'][0], False) and '지워짐' in P.note(rec, rec['rounds'][0], True) and '지워짐' in P.page(rec)
# main만 합친 푸시는 같은 열쇠
assert P.key([F('a.py', '@@ -1,2 +1,2 @@\n+x')], '') == P.key([F('a.py', '@@ -9,2 +9,2 @@\n+x')], '글만 고침') != P.key([F('a.py', '@@ -1 +1 @@\n+x')], '검토 답: 아님')
assert '\n바뀐줄' in '\n' + P.near('\n'.join(['a'] * 300 + ['바뀐줄'] + ['b'] * 300), '@@ -301,1 +301,1 @@') and len(P.near('\n'.join('x' * 9 for _ in range(999)), '@@ -5 +5 @@').splitlines()) < 100

# 한 바퀴: 깃허브 작업이 막고, 서버가 결과를 올리고, 깃허브 작업이 표시한다. 같은 내용은 다시 묻지 않음
import base64, urllib.error  # noqa: E401, E402
calls, asked, P_credit = [], [], P.credit
L, P.HUB, P.HUBNAME = tempfile.mkdtemp(), tempfile.mkdtemp(), 'hub'
os.makedirs(os.path.join(P.HUB, P.DONE))
P.RULES.update(repos=['비공개', 'hub'], since='2026-01-01T00:00:00+09:00')
assert P.repos(L) == ['비공개', 'hub']      # 장부 목록이 없어도 나머지는 본다
os.makedirs(os.path.join(L, P.OUT), exist_ok=True)
json.dump({'repos': ['더', 'hub']}, open(os.path.join(L, P.OUT, '더볼곳.json'), 'w', encoding='utf-8'))
assert P.repos(L) == ['비공개', 'hub', '더']
assert P.nick('hub') == 'hub' and '더' not in P.nick('더')
for bad_ in ('[]', '{"repos": null}', '{"repos": "x"}', '{"repos": [{}]}'):      # 모양이 틀려도 나머지는 본다
    open(os.path.join(L, P.OUT, '더볼곳.json'), 'w').write(bad_)
    assert P.repos(L) == ['비공개', 'hub']
os.remove(os.path.join(L, P.OUT, '더볼곳.json'))
now = P.now().astimezone(P.dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
pr = {'number': 7, 'state': 'open', 'draft': False, 'node_id': 'N', 'title': '저장 고침', 'body': '', 'updated_at': now, 'merged_at': None, 'head': {'sha': 's1'}, 'base': {'repo': {'private': False}}}
FS, server, who_drafted = [F('app/js/save.js', '+a')], [False], ['github-actions[bot]']
no = lambda c: urllib.error.HTTPError('u', c, 'x', {}, None)  # noqa: E731
def gh(path, method='GET', body=None, raw=False):  # noqa: E302
    if '비공개' in path or server[0] and method == 'POST':
        raise no(403)      # 서버 열쇠는 비공개 PR 읽기와 표시, 글, 초안을 못 한다
    if method == 'PUT':
        f = os.path.join(P.HUB, path.split('/contents/')[1])
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'wb').write(base64.b64decode(body['content']))
        return calls.append(('put', path.split('/')[-1]))
    if method == 'POST':
        calls.append((path.split('/')[-2] if 'statuses' in path else re.search(r'(convert|mark)', body['query'])[1] if path == 'graphql' else path.split('/')[-1], body.get('state')))
        if path == 'graphql':
            pr['draft'] = 'convert' in body['query']
        return {}
    if '/contents/core/review/' in path or '/contents/core/b/' in path:
        f = os.path.join(P.HUB, path.split('/contents/')[1])
        if not os.path.exists(f):
            raise no(404)
        return {'sha': 'o', 'content': base64.b64encode(open(f, 'rb').read()).decode()}
    if '/compare/a...b' in path:
        return {'files': [F(P.DONE + '/7.json'), F('core/review/README.md')]}
    return [dict(pr)] if 'pulls?' in path else dict(pr) if re.search(r'/pulls/\d+$', path) else [{'event': 'convert_to_draft', 'actor': {'login': who_drafted[0]}}] if '/events' in path else FS if '/files' in path else [] if '/commits?' in path else {'statuses': []} if path.endswith('/status') else 'x'
P.gh = gh
def go(a, body='{"summary":"s","items":[],"ask":null}'):  # noqa: E302
    P.credit = lambda led: [('openai', '아스트라', lambda t: asked.append(t) or body, 5)]
    calls.clear()
    server[0] = True
    try:
        return P.main([a, L])
    finally:
        server[0] = False
def act(ev):  # noqa: E302
    calls.clear()
    f = os.path.join(L, 'ev.json')
    json.dump(ev, open(f, 'w'))
    os.environ['GITHUB_EVENT_PATH'] = f
    P.main(['gate'])
    return list(calls)
PR, PUSH = {'pull_request': {'number': 7}}, {'before': 'a', 'after': 'b', 'commits': [{'id': 'b'}]}
assert act(PR) == [('statuses', 'pending'), ('convert', None)] and pr['draft'], calls
assert go('todo') == 1 and not calls
go('run', json.dumps({'summary': 's', 'items': [hi], 'ask': None}))
assert calls == [('put', '7.json')] and '지워짐' not in open(os.path.join(P.HUB, P.DONE, '7.json'), encoding='utf-8').read(), calls
assert act(PUSH) == [('comments', None), ('statuses', 'failure')] and pr['draft'], calls
assert go('todo') == 0 and len(asked) == 1 and not calls, '같은 내용은 다시 묻지도 올리지도 않음'
FS[:] = [F('app/js/save.js', '+b')]
pr['head']['sha'] = 's2'
assert act(PR) == [('statuses', 'pending')], '고친 뒤에는 다시 노랑'
go('run')
assert act(PUSH) == [('comments', None), ('statuses', 'success'), ('mark', None)] and not pr['draft'] and len(asked) == 2 and '앞 검토에서 나온 지적' in asked[1]
FS[:] = [F('app/js/save.js', '+c')]
act(PR)
pr['body'] = '급한 고침: 앱이 안 열림'
assert act(PR) == [('statuses', 'success'), ('mark', None)] and not pr['draft'], calls
pr['body'] = ''
act(PR)
who_drafted[0] = '사람'
FS[:] = [F('README.md', '+c')]
assert act(PR) == [] and pr['draft'], '스스로 둔 초안은 풀지 않음'
who_drafted[0] = 'github-actions[bot]'
assert act(PR) == [('mark', None)], '걸리던 줄을 빼면 풀림'
FS[:] = [F('app/js/save.js', '+d')]
pr.update(state='closed', merged_at=now, number=8)
assert go('todo') == 1 and not calls, '이미 올린 것은 표시하지 않고 뒤에 검토'
go('run', json.dumps({'summary': 's', 'items': [hi], 'ask': None}))
assert len(calls) == 1 and '-review-hub-8.md' in calls[0][1], calls
# 오픈AI는 오늘 몫을 다 써도 크레딧이 남았으면 부른다
import types  # noqa: E402
sys.modules['ask_credit'] = C = types.SimpleNamespace(LIST='l.json', purses=lambda *a: {'claude': 9, 'openai': 0}, ask=None, http=lambda *a, **k: {'items': [{'id': 'o', 'usable': True, 'left': left[0]}]})
json.dump({'credits': [{'id': 'o', 'engine': 'openai', 'ok': True}]}, open(os.path.join(L, 'l.json'), 'w'))
for left, want in (([80], ['claude', 'openai']), ([2], ['claude'])):
    assert sorted(x[0] for x in P_credit(L)) == want
print('통과')
